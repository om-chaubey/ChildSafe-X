"""Regenerate the bundled local school English person/location BIO model."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import re

from app.services.school_ner import MODEL, WEIGHTS, TOKEN, features, predict, entity_spans

SEED = 119
DATA = Path(__file__).resolve().parents[1] / "research" / "datasets" / "school_ner"
TRAIN_FIRST = "Anaya Kabir Tara Rohan Diya Ishaan Zoya Nikhil Raman Mira".split()
TRAIN_LAST = "Patel Das Rao Malik Iyer Kapoor Verma Shah Bose".split()
TRAIN_PLACES = ["Pune", "Patna", "Chennai", "Mumbai", "Surat", "New Delhi", "Navi Mumbai",
                "Kota", "Bengaluru", "Greater Noida", "Salt Lake", "North Goa", "Lake Gardens"]
TEST_NAMES = ["Ira Sethi", "Dev Menon", "Leela", "Aditi Kulkarni", "Tanu", "Vinay Gill"]
TEST_PLACES = ["Mathura", "Jaipur", "New Town", "Indore", "Dehradun", "Mount Abu"]

TRAIN_TEMPLATES = [
    "{p} walked to the library.", "Yesterday {p} met my teacher.", "Please welcome {p}.",
    "I met {p} in {l}.", "{p} moved to {l}.", "My classmate {p} lives in {l}.",
    "I saw {p} after class.", "On Friday, {p} arrived from {l}.",
    "We travelled to {l} with {p}.", "They live in {l}.", "We visited {l} last week.",
    "A letter from {l} reached {p}.", "{l} is where my cousin lives.", "The bus stops near {l}.",
    "In {l}, {p} helped on the trip.", "{p} and I prepared a chart.", "Our teammate is {p}.",
    "The student, {p}, joined our club.", "A pupil called {p} attended class in {l}.",
    "I will visit {l} on Sunday.", "Send the homework to {p}.", "Our class reached {l}.",
    "My cousin {p} sent me a letter.", "My teacher {p} drew this on the board.",
    "Do you know {p}?", "Several friends invited {p} over.", "We listened while {p} sang.",
    "Please ask {p} about the worksheet.", "The library hired {p} this week.",
    "A good friend of mine is {p}.", "{p} shared some notes with the group.",
    "Until yesterday, {p} stayed at {l}.", "Our trip ended at {l} on Thursday.",
    "We plan a visit to {l} next spring.", "Please meet me near {l} station.",
    "The parcel was sent from {l} by post.", "They left for {l} this morning.",
]
TRAIN_NEGATIVE = [
    "Explain Newton and gravity.", "Explain Newton's laws in simple language.", "Explain Solar Energy.",
    "What is the Water Cycle?", "Learn about the Indian Constitution.", "Teach me about Light and Sound.",
    "How does Public Key Encryption work?", "Triangles have three sides.", "Friday is a school day.",
    "The Earth rotates.", "On Sunday our family went for a walk.", "English is a language.",
    "I study Geometry in school.", "The school is in the village.", "My teacher moved to the library.",
    "They travelled to school on Monday.", "We visited the Science Museum.", "My friend needs help.",
    "I have an idea.", "My school is near the park.", "Explain fractions now.", "Thank you for helping.",
    "Can we meet on Tuesday?", "Photosynthesis makes sugars.", "Show me how to calculate Area and Perimeter.",
    "Define Potential Energy.", "India is a country.", "Explain the Pythagorean Theorem.", "Write the answer in English.",
    "The group is called Science Club.", "My classmate won a Physics Award.", "Our project is about Water Conservation.",
    "Our class explored Solar Energy.", "What is the Earth's Water Cycle?", "Read the section on Sound Waves.",
    "Yesterday the class learned about Gravity.", "Our team prepared for Sports Day.", "Let's visit the library.",
]
TEST_TEMPLATES = [
    "{p} brought notes for the class.", "A class leader named {p} lives near {l}.",
    "Our group spoke with {p} after lunch.", "Last month {p} relocated to {l}.",
    "My pen friend writes from {l}.", "{p} took a train from {l}.",
    "The train goes to {l} tomorrow.", "We found {p} outside the library in {l}.",
]
TEST_NEGATIVE = [
    "Show how Photosynthesis works.", "Describe the Law of Gravity.", "We learned about Light yesterday.",
    "My friend brought paper to school.", "The teacher revised Algebra on Thursday.",
    "What is the area of a Square?", "The class discussed Heat and Temperature.", "Can you explain a Rainbow?",
]


def example(template, name, place):
    values = {"p": (name, "PERSON"), "l": (place, "LOCATION")}
    text = ""
    spans = []
    previous = 0
    for match in re.finditer(r"\{([pl])\}", template):
        text += template[previous:match.start()]
        value, kind = values[match.group(1)]
        start = len(text)
        text += value
        spans.append((start, len(text), kind))
        previous = match.end()
    return text + template[previous:], spans


def corpus():
    rng = random.Random(SEED)
    train = []
    for template in TRAIN_TEMPLATES:
        for j in range(15):
            name = rng.choice(TRAIN_FIRST)
            if j % 3:
                name += " " + rng.choice(TRAIN_LAST)
            train.append(example(template, name, rng.choice(TRAIN_PLACES)))
    train.extend((text, []) for text in TRAIN_NEGATIVE)
    # Both the names/locations and the templates change in the held-out set.
    test = [example(template, name, TEST_PLACES[(idx + offset) % len(TEST_PLACES)])
            for offset, template in enumerate(TEST_TEMPLATES) for idx, name in enumerate(TEST_NAMES)]
    test.extend((text, []) for text in TEST_NEGATIVE)
    return train, test


def token_labels(text, spans):
    words = []
    labels = []
    for token in TOKEN.finditer(text):
        tag = "O"
        for start, end, kind in spans:
            if start <= token.start() < end:
                tag = ("B-" if token.start() == start else "I-") + kind
                break
        words.append(token.group())
        labels.append(tag)
    return words, labels


def train_model(rows):
    rng = random.Random(SEED)
    weights = defaultdict(Counter)
    totals = Counter()
    last_step = Counter()
    step = 0
    training = [token_labels(*row) for row in rows]
    for _ in range(12):
        rng.shuffle(training)
        for words, gold in training:
            previous = "O"
            for i, expected in enumerate(gold):
                step += 1
                active = features(words, i, previous)
                guessed = predict(weights, active, previous)
                if guessed != expected:
                    for feat in active:
                        for tag, change in ((expected, 1), (guessed, -1)):
                            key = (feat, tag)
                            totals[key] += weights[feat][tag] * (step - last_step[key])
                            last_step[key] = step
                            weights[feat][tag] += change
                previous = guessed
    result = {}
    for feat, values in weights.items():
        average = {}
        for tag, weight in values.items():
            key = feat, tag
            score = round((totals[key] + weight * (step - last_step[key])) / step, 4)
            if score:
                average[tag] = score
        if average:
            result[feat] = average
    return result


def evaluate(rows, weights):
    counts = Counter()
    for text, spans in rows:
        found, expected = set(entity_spans(text, weights)), set(spans)
        counts.update({"exact": len(found & expected), "false_positives": len(found - expected),
                       "missed": len(expected - found)})
    return {"sentences": len(rows), **counts}


def write_json(path, data):
    path.write_text(json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    train, heldout = corpus()
    weights = train_model(train)
    write_json(WEIGHTS, {"model": MODEL, "weights": weights})
    DATA.mkdir(parents=True, exist_ok=True)
    write_json(DATA / "heldout.json", [{"text": text, "entities": spans} for text, spans in heldout])
    result = {"model": MODEL, "seed": SEED, "training_sentences": len(train), **evaluate(heldout, weights)}
    write_json(DATA / "heldout-results.json", result)
    print(json.dumps(result))

