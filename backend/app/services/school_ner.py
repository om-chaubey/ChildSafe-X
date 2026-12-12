"""Local, optional English BIO tagger. All inference stays in this process."""
from functools import lru_cache
from pathlib import Path
import json
import os
import re

MODEL = "childsafe-school-en-perceptron-v1"
WEIGHTS = Path(__file__).with_name("school_ner_weights.json")
TOKEN = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*|[^\s\w]", re.UNICODE)
TAGS = ("O", "B-PERSON", "I-PERSON", "B-LOCATION", "I-LOCATION")
COMMON_STARTERS = frozenset(
    "a an the this that these those i you it its we they he she my our your if as for in to by "
    "on or from do does how what who why when where please tell ask try choose avoid never".split()
)
PERSON_ACTION = re.compile(r"^[ \t]+(?:lives?|moved|walked|arrived|told|said|asked|joined|helped|"
                           r"met|visited|sent|travelled|wrote|works?|shared|studies|spoke)\b", re.I)


def shape(word):
    if word.istitle():
        return "title"
    if word.isupper():
        return "upper"
    if word.islower():
        return "lower"
    if word.isdecimal():
        return "digits"
    return "other"


def features(words, index, previous_tag):
    word = words[index]
    before = words[index - 1] if index else "<START>"
    after = words[index + 1] if index + 1 < len(words) else "<END>"
    return (
        "bias", "word=" + word.lower(), "shape=" + shape(word),
        "left=" + before.lower(), "right=" + after.lower(),
        "left-shape=" + shape(before), "right-shape=" + shape(after),
        "previous=" + previous_tag, "prev-and-shape=" + previous_tag + ":" + shape(word),
        "left-and-shape=" + before.lower() + ":" + shape(word),
        "right-and-shape=" + after.lower() + ":" + shape(word),
        "shapes=" + ":".join((shape(before), shape(word), shape(after))),
        "prev-and-next-shape=" + previous_tag + ":" + shape(after),
        "at-start=" + str(index == 0),
    )


def predict(weights, active_features, prev):
    scores = dict.fromkeys(TAGS, 0)
    for feature in active_features:
        for tag, weight in weights.get(feature, {}).items():
            scores[tag] += weight
    # BIO inside-tags must continue an entity of the same type.
    allowed = (t for t in TAGS if not t.startswith("I-") or prev[2:] == t[2:])
    return max(allowed, key=scores.__getitem__)


@lru_cache(maxsize=1)
def load_model():
    try:
        data = json.loads(WEIGHTS.read_text(encoding="utf-8"))
        if data["model"] == MODEL and data["weights"] and all(
            isinstance(row, dict) and all(tag in TAGS and isinstance(w, (int,float)) for tag,w in row.items())
            for row in data["weights"].values()
        ):
            return data["weights"]
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        pass
    return None


def enabled():
    return os.getenv("CHILDSAFE_NER", "").strip().lower() in {"1", "true", "yes", "on"}


def ner_status():
    requested = enabled()
    active = requested and load_model() is not None
    detail = ("Local school English tagger loaded." if active else
              "Weights unavailable; using regional rules only." if requested else
              "Rule masking is active. Set CHILDSAFE_NER=1 before starting the server to enable the local tagger.")
    return {"requested": requested, "active": active, "model": MODEL, "detail": detail}


def entity_spans(text, weights=None):
    if weights is None:
        weights = load_model()
    if weights is None:
        return []
    matches = list(TOKEN.finditer(text))
    words = [m.group() for m in matches]
    spans = []
    previous = "O"
    for i, match in enumerate(matches):
        tag = predict(weights, features(words, i, previous), previous)
        # The training set covers capitalized names written in Latin script.
        # Leave Hindi disclosures to the explicit Hindi rules.
        word = match.group()
        if not re.match(r"[A-Z]", word) or len(word) == 1 or word.lower() in COMMON_STARTERS:
            tag = "O"
        if tag != "O":
            kind = tag[2:]
            if tag.startswith("I-") and spans and re.fullmatch(r"[ \t]+", text[spans[-1][1]:match.start()]):
                spans[-1] = (spans[-1][0], match.end(), kind)
            else:
                spans.append((match.start(), match.end(), kind))
        previous = tag
    # Every new English sentence or PDF heading starts with a capital. A lone
    # capitalized word in that position has weak evidence of being a name.
    selected = []
    for start, end, kind in spans:
        before = text[:start].rstrip(" \t")
        at_boundary = not before or before[-1] in ".!?।\r\n"
        single_word = not re.search(r"[ \t]", text[start:end])
        if at_boundary and single_word and not PERSON_ACTION.match(text[end:]):
            continue
        selected.append((start, end, kind))
    return selected
