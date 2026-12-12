"""Return spans in the original text, so preview, audit and evaluation agree."""
import re

from . import school_ner
from .privacy import ACCOUNT_LABEL, NUMBER_RE, PHONE_BEFORE, find_personal_data
from .school_ner import ner_status

# Stop at punctuation, another clause, or a trailing Hindi copula.
ENDING = r"(?=\s*(?:[.,;!?।\n]|$)|\s+(?:and|aur|और|hai|है)(?=\s|[.,;!?।]|$))"
VALUE = r"(?=[ \t:=])[ \t]*(?:(?:is|hai|है)[ \t]+|[:=][ \t]*)?"
QUESTION = r"(?!\s|(?:(?:ka naam|का नाम|hai|है)[ \t]+)*(?:kya|what|क्या)(?=\s|[?!।]|$))"
DECLARATIONS = [
    ("PERSON", r"(?:my name is|mera (?:poora |pura )?naam|मेरा (?:पूरा )?नाम)" + VALUE
     + QUESTION + r"([A-Za-z\u0900-\u097f][A-Za-z\u0900-\u097f '\-]{0,60}?)" + ENDING),
    ("SCHOOL", r"(?:my school(?: name)? is|I study at|mer[ae] school(?: ka (?:naam|name))?|मेर[ाे] स्कूल(?: का नाम)?)"
     + VALUE + QUESTION + r"([^.,;!?।\n]{1,80}?)" + ENDING),
    ("ADDRESS", r"(?:my address is|I live at|mera address|मेरा पता)" + VALUE
     + r"([^.,;!?।\n]{3,90}?)" + ENDING),
    ("SCHEDULE", r"(?:my pickup time is|pick me up at|mera pickup time|मेरा पिकअप समय)" + VALUE
     + r"([^.,;!?।\n]{2,35}?)" + ENDING),
    ("PASSWORD", r"(?:my password is|mera password|मेरा पासवर्ड)" + VALUE + r"([^\s.,;!?।]{3,64})"),
]
DECLARATIONS = [(kind, re.compile(r"(?<!\w)" + pattern, re.I)) for kind, pattern in DECLARATIONS]
ACCOUNT_VALUE = re.compile(
    r"(?<!\w)(?:" + ACCOUNT_LABEL + r")\s*(?:(?:is|hai|है)\s*)?[:=#\-]?\s*"
    r"([A-Za-z\d](?:[A-Za-z\d \t\-]*?[A-Za-z\d])?)(?=\s+(?:hai|है)(?=\s|[.,;!?।]|$)|[.,;!?।\n]|$)", re.I)
WORDS = ("zero one two three four five six seven eight nine "
         "शून्य एक दो तीन चार पांच पाँच छह सात आठ नौ").split()
DIGIT_WORD = "(?:" + "|".join(WORDS) + ")"
SPELLED = re.compile(r"(?<!\w)(?:" + ACCOUNT_LABEL + r")\s*(?:(?:is|hai|है)\s*)?[:=#\-]?\s*("
                     + "(?:" + DIGIT_WORD + r"\s+){5,23}" + DIGIT_WORD + ")" + ENDING, re.I)
MATH = re.compile(r"expanded form|place value|calculate|in words|संख्या|गणना|\bmaths?\b", re.I)
CONTACT = re.compile(r"phone|mobile|contact|account|a/c|खाता|फोन|मोबाइल|khata", re.I)
AADHAAR_LABEL = re.compile(r"(?:aadhaa?r|aadhar|adhar|आधार)(?:[ \t]+(?:card|number|no\.?|कार्ड|नंबर|संख्या)){0,2}"
                          r"[ \t]*(?:(?:is|hai|है)[ \t]*)?[:=#-]?[ \t]*$", re.I)
AADHAAR_SHAPE = re.compile(r"\d{12}|\d{4}([ \t\u00a0-])\d{4}\1\d{4}")
PAN = re.compile(r"(?<!\w)(?ai:[A-Z]{5}[0-9]{4}[A-Z])(?!\w)")
ROLL = re.compile(
    r"(?<!\w)(?:roll[ \t]*(?:number|no\.?|num\.?|#)|(?:enrol(?:l)?ment|registration)[ \t]*(?:id|number|no\.?)"
    r"|रोल[ \t]*(?:नंबर|नम्बर|संख्या))"
    r"[ \t]*(?:(?:is|hai|है)[ \t]+)?[:=#-]?[ \t]*"
    r"([a-zA-Z0-9०-९]+(?:[-/][a-zA-Z0-9०-९]+)*)(?![\w/-])", re.I)
# Narrow unlabelled example shape used by the project's CSE programme.
CAMPUS_ROLL = re.compile(r"(?<![\w+-])2[0-9]0511010[0-9]{4}(?![\w-])")
MASK = re.compile(r"\[[A-Z][A-Z ]* REDACTED\]")


def overlaps(span, others):
    start, end = span[:2]
    return any(start < right and end > left for left, right, *_ in others)


def privacy_spans(text: str, use_ner: bool | None = None) -> list[tuple[int, int, str]]:
    """Return (start, end, category) using character offsets in the unedited input."""
    protected = [match.span() for match in MASK.finditer(text)]
    selected = []

    def add(start, end, kind):
        if start < end and not overlaps((start, end), protected) and not overlaps((start, end), selected):
            selected.append((start, end, kind))

    for kind, pattern in DECLARATIONS:
        for match in pattern.finditer(text):
            add(*match.span(1), kind)
    for match in SPELLED.finditer(text):
        add(*match.span(1), "ACCOUNT NUMBER")
    for match in ACCOUNT_VALUE.finditer(text):
        value = match.group(1)
        compact = re.sub(r"[ \t-]", "", value)
        if 6 <= len(compact) <= 24 and sum(c.isdecimal() for c in compact) >= 6:
            if compact.isdecimal() or not re.search(r"[ \t]", value):
                add(*match.span(1), "ACCOUNT NUMBER")

    for match in ROLL.finditer(text):
        value = match.group(1)
        if len(value) <= 30 and any(c.isdecimal() for c in value):
            add(*match.span(1), "ROLL NUMBER")
    for match in PAN.finditer(text):
        add(*match.span(), "PAN")

    math_context = MATH.search(text) is not None
    legacy = find_personal_data(text)
    # Prefer bank account context and explicitly labelled phone numbers over bare shapes.
    for start, end, kind in legacy:
        if kind != "PHONE" or PHONE_BEFORE.search(text[:start]):
            add(start, end, kind)
    for match in NUMBER_RE.finditer(text):
        number = match.group()
        if not AADHAAR_SHAPE.fullmatch(number):
            continue
        labelled = AADHAAR_LABEL.search(text[:match.start()]) is not None
        ambiguous_phone = number.isdecimal() and number.startswith("91")
        if labelled or (not math_context and 2 <= int(number[0]) <= 9 and not ambiguous_phone):
            add(*match.span(), "AADHAAR")
    if not math_context:
        for match in CAMPUS_ROLL.finditer(text):
            add(*match.span(), "ROLL NUMBER")
    for start, end, kind in legacy:
        if kind == "PHONE" and not (math_context and not CONTACT.search(text)):
            add(start, end, kind)

    hybrid = school_ner.enabled() if use_ner is None else use_ner
    if hybrid:
        for start, end, kind in school_ner.entity_spans(text):
            add(start, end, kind)
    return sorted(selected)


def sanitize(text: str, use_ner: bool | None = None) -> tuple[str, int, set[str]]:
    spans = privacy_spans(text, use_ner)
    clean = text
    for start, end, kind in reversed(spans):
        clean = clean[:start] + f"[{kind} REDACTED]" + clean[end:]
    return clean, len(spans), {kind for _, _, kind in spans}

