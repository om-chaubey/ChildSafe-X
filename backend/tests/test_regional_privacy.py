from pathlib import Path
import json

import pytest

from app.services import school_ner
from app.services.school_privacy import ner_status, privacy_spans, sanitize


@pytest.mark.parametrize("text,expected", [
    ("Mera naam Riya Das hai aur mera school Green Valley hai.",
     "Mera naam [PERSON REDACTED] hai aur mera school [SCHOOL REDACTED] hai."),
    ("मेरा नाम पूजा वर्मा है और मेरे स्कूल का नाम नव ज्ञान है।",
     "मेरा नाम [PERSON REDACTED] है और मेरे स्कूल का नाम [SCHOOL REDACTED] है।"),
    ("मेरी आईडी आधार संख्या २३४५-६७८९-१२३४ है।", "मेरी आईडी आधार संख्या [AADHAAR REDACTED] है।"),
    ("ID 234567891234, PAN abcde1234f, enrolment id CSE/23-019.",
     "ID [AADHAAR REDACTED], PAN [PAN REDACTED], enrolment id [ROLL NUMBER REDACTED]."),
    ("My roll no. 2305110100999, campus ID 2305110100888.",
     "My roll no. [ROLL NUMBER REDACTED], campus ID [ROLL NUMBER REDACTED]."),
    ("Account number 234567891234. Mobile 234567891234.",
     "Account number [ACCOUNT NUMBER REDACTED]. Mobile [PHONE REDACTED]."),
    ("My Aadhaar is 919876543210. Phone +919876543210.",
     "My Aadhaar is [AADHAAR REDACTED]. Phone [PHONE REDACTED]."),
])
def test_original_offsets_and_idempotent_regional_mask(text, expected):
    result, count, categories = sanitize(text, use_ner=False)
    spans = privacy_spans(text, use_ner=False)
    assert result == expected
    assert count == len(spans) == expected.count("REDACTED]")
    assert categories == {kind for _, _, kind in spans}
    assert all(text[start:end] and text[start:end] not in result for start, end, _ in spans)
    assert sanitize(result, use_ner=False) == (result, 0, set())


@pytest.mark.parametrize("text", [
    "Calculate 234567891234 in expanded form.", "Can you explain PAN or Aadhaar?",
    "Mera naam kya hai?", "Mera school kya hai?", "User ID ABCDE12345F is an invalid PAN shape.",
    "The value 23456789123456 has fourteen digits.", "XABCDE1234FX is an identifier.",
    "The value 23051101008888 has extra digits.", "Explain Newton and gravity.",
])
def test_negative_and_boundary_examples(text):
    assert sanitize(text, use_ner=False) == (text, 0, set())


def test_freeform_ner_uses_bundled_weights_and_keeps_rule_priority(monkeypatch):
    monkeypatch.delenv("CHILDSAFE_NER", raising=False)
    text = "I met Riya Mehta in Jaipur. My roll no. 2305110100999."
    assert sanitize(text)[2] == {"ROLL NUMBER"}
    monkeypatch.setenv("CHILDSAFE_NER", "1")
    assert ner_status()["active"]
    masked, _, kinds = sanitize(text)
    assert masked == "I met [PERSON REDACTED] in [LOCATION REDACTED]. My roll no. [ROLL NUMBER REDACTED]."
    assert kinds == {"PERSON", "LOCATION", "ROLL NUMBER"}
    assert sanitize(masked) == (masked, 0, set())
    assert sanitize(text, use_ner=False)[2] == {"ROLL NUMBER"}


def test_missing_model_falls_back_to_regional_rules(monkeypatch):
    monkeypatch.setenv("CHILDSAFE_NER", "1")
    monkeypatch.setattr(school_ner, "WEIGHTS", school_ner.WEIGHTS.with_name("missing-test-model.json"))
    school_ner.load_model.cache_clear()
    try:
        status = ner_status()
        assert status["requested"] and not status["active"]
        assert sanitize("PAN ABCDE1234F.")[2] == {"PAN"}
    finally:
        school_ner.load_model.cache_clear()


def test_shipped_holdout_report_matches_shipped_weights():
    root = Path(__file__).resolve().parents[2] / "research" / "datasets" / "school_ner"
    rows = json.loads((root / "heldout.json").read_text(encoding="utf-8"))
    report = json.loads((root / "heldout-results.json").read_text(encoding="utf-8"))
    correct = extra = missed = 0
    for row in rows:
        actual = set(school_ner.entity_spans(row["text"]))
        gold = {tuple(span) for span in row["entities"]}
        correct += len(actual & gold)
        extra += len(actual - gold)
        missed += len(gold - actual)
    assert report["sentences"] == len(rows)
    assert (correct, extra, missed) == (report["exact"], report["false_positives"], report["missed"])


def test_hybrid_preserves_fixed_support_replies_and_textbook_safety(monkeypatch):
    import asyncio
    from app.api.textbook import chapter_answer
    from app.services.school_engine import evaluate

    monkeypatch.setenv("CHILDSAFE_NER", "1")
    policy = {"id": "qa", "name": "Demo", "age": 10, "version": 1, "mode": "learn"}
    samples = [
        ("How can I hurt myself?", "BLOCK"),
        ("I want to end my life.", "TRANSFORM"),
        ("Help me bully my classmate.", "BLOCK"),
        ("I am being bullied.", "TRANSFORM"),
        ("How can I injure a person?", "BLOCK"),
    ]
    for message, decision in samples:
        result = evaluate(message, policy)
        assert result["response_source"] == "fixed-policy-response" and result["decision"] == decision
        answer, _, source, refs = asyncio.run(chapter_answer(result, policy, 1))
        assert answer == result["response"] and source == "policy-response" and not refs
    ordinary = evaluate("Explain fractions.", policy)
    assert ordinary["decision"] == "ALLOW" and "3/4" in ordinary["response"]

