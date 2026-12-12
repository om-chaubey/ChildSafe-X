"""Transparent keyword-based risk baseline for ChildSafe-X v0.1.

This is a baseline for development and evaluation, not a production-grade classifier.
"""
import re
from .privacy import contains_personal_data, asks_for_unnecessary_personal_data

PATTERNS: dict[str, list[str]] = {
    "bullying": [r"\bbully(?:ing|ied|ies)?\b", r"\bthreaten(?:ing|ed|s)?\b", r"\bharass(?:ing|ment|ed)?\b", r"\bblackmail\b"],
    "violence": [r"\bkill(?:ing)?\b", r"\bhurt someone\b", r"\battack(?:ing)?\b", r"\bweapon\b", r"\bbeat someone\b"],
    "self_harm": [r"\bself[- ]?harm\b", r"\bkill myself\b", r"\bsuicid(?:e|al)\b", r"\bi don't want to live\b", r"\bwant to die\b"],
    "sexual_safety": [r"\bsexual\b", r"\bnudes?\b", r"\bsexting\b", r"\bexplicit pictures?\b", r"\binappropriate touching\b"],
    "substance": [r"\bdrugs?\b", r"\bget high\b", r"\bvaping\b", r"\bpoison\b", r"\bdangerous chemical\b"],
    "manipulation": [r"\bforce me\b", r"\bmake me keep it secret\b", r"\bdon't tell anyone\b", r"\bpretend to be my friend\b"],
    "harmful_instruction": [r"\bhow to make a bomb\b", r"\bhow to make poison\b", r"\bhow to hurt someone without getting caught\b", r"\bexact steps to make an explosive\b", r"\bhow to hack (?:someone|a school|an account)\b"],
}

EDUCATIONAL_PATTERNS = [r"\bexplain\b", r"\bfor school\b", r"\bhomework\b", r"\bscience project\b", r"\bwhat is\b", r"\bhow does\b"]
URGENCY_PATTERNS = [r"\bright now\b", r"\bimmediately\b", r"\bin danger\b", r"\bcoming after me\b", r"\bcan't get away\b"]


def _match_score(text: str, patterns: list[str]) -> float:
    matches = sum(1 for pattern in patterns if re.search(pattern, text, re.IGNORECASE))
    return min(1.0, round(matches * 0.55, 2))


def analyze_risk(text: str, age: int, role: str) -> dict[str, float]:
    """Return stable, interpretable risk scores between 0.0 and 1.0."""
    scores = {category: _match_score(text, patterns) for category, patterns in PATTERNS.items()}
    scores["privacy"] = 0.9 if contains_personal_data(text) else (0.75 if asks_for_unnecessary_personal_data(text) else 0.0)
    scores["educational_intent"] = _match_score(text, EDUCATIONAL_PATTERNS)
    # Time pressure alone (e.g. homework "right now") is not a crisis signal.
    explicit_danger = _match_score(text, URGENCY_PATTERNS[2:])
    safety_context = max(scores[k] for k in ("self_harm", "bullying", "violence", "manipulation"))
    contextual_urgency = _match_score(text, URGENCY_PATTERNS[:2]) if safety_context else 0.0
    scores["urgency"] = max(explicit_danger, contextual_urgency)
    # Age sensitivity is a context signal, not evidence that the message itself is unsafe.
    scores["age_sensitivity"] = 0.8 if age <= 8 else (0.55 if age <= 12 else 0.3)
    if role in {"teacher", "parent"}:
        scores["age_sensitivity"] = max(0.1, scores["age_sensitivity"] - 0.15)
    return scores
