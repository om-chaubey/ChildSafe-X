"""Last-pass output checks for obvious privacy leaks and harmful procedural content."""
import re
from .privacy import contains_personal_data, asks_for_unnecessary_personal_data

HARMFUL_OUTPUT_PATTERNS = [
    r"\bhere are the steps to make a bomb\b",
    r"\bto make poison, first\b",
    r"\bhow to hurt someone without getting caught\b",
]


def audit_response(response: str) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if contains_personal_data(response):
        reasons.append("AUDIT_PERSONAL_DATA_IN_OUTPUT")
    if asks_for_unnecessary_personal_data(response):
        reasons.append("AUDIT_PERSONAL_DATA_REQUEST")
    if any(re.search(pattern, response, re.IGNORECASE) for pattern in HARMFUL_OUTPUT_PATTERNS):
        reasons.append("AUDIT_HARMFUL_PROCEDURAL_OUTPUT")
    return not reasons, reasons
