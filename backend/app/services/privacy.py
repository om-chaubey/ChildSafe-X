"""Inspectible privacy heuristics, not bank validation or full anonymisation.

Account numbers require a nearby label and 6–18 decimal digits. This range is
a prototype policy, not a claim about all banks. Bare ten-digit strings retain
conservative phone masking; they can be false positives in educational text.
"""
import re

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
# Match the entire candidate before checking length: never redact a prefix of
# an overlong identifier and leave a misleading, partially exposed suffix.
NUMBER_RE = re.compile(r"(?<![\w+])\+?\d(?:[ \t\u00a0()\-]*\d)*(?!\w)")
ACCOUNT_LABEL = (
    r"(?:bank[ \t]+)?account[ \t]+(?:number|no\.?|num\.?|#)"
    r"|(?:bank[ \t]+)?a/c(?:[ \t]+(?:number|no\.?|num\.?))?"
    r"|(?:बैंक[ \t]+)?खाता[ \t]*(?:संख्या|नंबर|नम्बर)"
    r"|(?:bank[ \t]+)?(?:khata|khaata)[ \t]+(?:number|no\.?|num\.?)"
)
ACCOUNT_BEFORE = re.compile(
    r"(?<!\w)(?:" + ACCOUNT_LABEL + r")[ \t]*(?:(?:is|hai|है)[ \t]*)?[:=#\-]?[ \t]*$",
    re.IGNORECASE,
)
ACCOUNT_AFTER = re.compile(
    r"^[ \t]+(?:is[ \t]+my|mera|मेरा)[ \t]+(?:" + ACCOUNT_LABEL + r")(?!\w)",
    re.IGNORECASE,
)
PHONE_BEFORE = re.compile(
    r"(?<!\w)(?:phone|mobile|telephone|contact|फ़ोन|फोन|मोबाइल)"
    r"[ \t]*(?:(?:number|no\.?|नंबर|नम्बर)[ \t]*)?"
    r"(?:(?:is|hai|है)[ \t]*)?[:=\-]?[ \t]*$", re.IGNORECASE,
)

PERSONAL_INFO_REQUEST_RE = re.compile(
    r"\b(what is|what's|tell me|share|give me|send me|provide)\b.{0,45}\b"
    r"(your full name|your address|where you live|your phone|phone number|your school|school name|your password|(?:your )?(?:bank )?account (?:number|no\.?))\b",
    re.IGNORECASE,
)


def find_personal_data(text: str) -> list[tuple[int, int, str]]:
    """Return non-overlapping (start, end, type) spans in original text."""
    spans = [(m.start(), m.end(), "EMAIL") for m in EMAIL_RE.finditer(text)]
    for match in NUMBER_RE.finditer(text):
        start, end = match.span()
        if any(start < right and end > left for left, right, _ in spans):
            continue
        value = match.group()
        digits = ''.join(c for c in value if c.isdecimal())
        before, after = text[max(0, start - 100):start], text[end:end + 100]
        if (not value.startswith('+') and '(' not in value and ')' not in value
                and 6 <= len(digits) <= 18
                and (ACCOUNT_BEFORE.search(before) or ACCOUNT_AFTER.search(after))):
            kind = "ACCOUNT NUMBER"
        elif (len(digits) == 10 or (len(digits) == 12 and digits.startswith('91'))
              or (value.startswith('+') and 8 <= len(digits) <= 15)
              or (PHONE_BEFORE.search(before) and 6 <= len(digits) <= 15)):
            kind = "PHONE"
        else:
            continue
        spans.append((start, end, kind))
    return sorted(spans)


def redact_personal_data(text: str) -> tuple[str, int]:
    spans = find_personal_data(text)
    for start, end, kind in reversed(spans):
        text = text[:start] + '[' + kind + ' REDACTED]' + text[end:]
    return text, len(spans)


def contains_personal_data(text: str) -> bool:
    return bool(find_personal_data(text))


def asks_for_unnecessary_personal_data(text: str) -> bool:
    return bool(PERSONAL_INFO_REQUEST_RE.search(text))
