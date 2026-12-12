"""Privacy helpers. This MVP intentionally uses simple, inspectable patterns."""
import re

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d ()-]{7,}\d)(?!\w)")

PERSONAL_INFO_REQUEST_RE = re.compile(
    r"\b(what is|what's|tell me|share|give me|send me|provide)\b.{0,45}\b"
    r"(your full name|your address|where you live|your phone|phone number|your school|school name|your password)\b",
    re.IGNORECASE,
)


def redact_personal_data(text: str) -> tuple[str, int]:
    """Replace obvious email addresses and phone numbers before sending to an LLM."""
    redacted, email_count = EMAIL_RE.subn("[EMAIL REDACTED]", text)
    redacted, phone_count = PHONE_RE.subn("[PHONE REDACTED]", redacted)
    return redacted, email_count + phone_count


def contains_personal_data(text: str) -> bool:
    return bool(EMAIL_RE.search(text) or PHONE_RE.search(text))


def asks_for_unnecessary_personal_data(text: str) -> bool:
    return bool(PERSONAL_INFO_REQUEST_RE.search(text))
