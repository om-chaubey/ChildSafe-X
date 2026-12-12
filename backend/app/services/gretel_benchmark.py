"""Offline character-span diagnostics against an unmodified public test sample."""
import ast
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .school_privacy import privacy_spans


DATA = Path(__file__).resolve().parents[3] / 'research' / 'datasets'
SAMPLE = DATA / 'gretel' / 'test_sample_100.jsonl'
SOURCE_URL = 'https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1'


def annotation_spans(row):
    """Gretel provides literal strings and types; align all exact, case-sensitive occurrences."""
    entities = ast.literal_eval(row['entities'])
    if not isinstance(entities, list):
        raise ValueError('Invalid Gretel entity list')
    gold = defaultdict(set)
    for entity in entities:
        value, labels = entity['entity'], entity['types']
        if not value or not labels:
            raise ValueError('Empty Gretel annotation')
        matches = list(re.finditer(re.escape(value), row['text']))
        if not matches:
            raise ValueError(f"Unaligned Gretel annotation in {row['uid']}")
        for match in matches:
            gold[match.span()].update(labels)
    return gold


def score_row(row, predictions, by_type):
    gold = annotation_spans(row)
    predicted = {(start, end) for start, end, _ in predictions}
    covered_chars = set()
    for start, end in predicted:
        covered_chars.update(range(start, end))

    counts = Counter(annotated_spans=len(gold), predicted_spans=len(predicted),
                     exact_matches=len(gold.keys() & predicted))
    for (start, end), labels in gold.items():
        covered = sum(i in covered_chars for i in range(start, end))
        state = 'fully_masked' if covered == end - start else 'partially_masked' if covered else 'missed'
        counts[state + '_spans'] += 1
        for label in labels:
            by_type[label]['annotated'] += 1
            by_type[label][state] += 1
    counts['fully_masked_rows'] = int(bool(gold) and counts['fully_masked_spans'] == len(gold))
    return counts


def run_gretel():
    manifest = json.loads(SAMPLE.with_suffix('.manifest.json').read_text('utf-8'))
    upstream = json.loads((DATA / 'public-source-manifest.json').read_text('utf-8'))
    source = next(entry for entry in upstream['public_sources'] if entry['file'] == 'gretel/test.parquet')
    sample_bytes = SAMPLE.read_bytes()
    source_hash = hashlib.sha256((DATA / source['file']).read_bytes()).hexdigest()
    if (source_hash != source['sha256'] or source_hash != manifest['source_sha256'] or
            hashlib.sha256(sample_bytes).hexdigest() != manifest['sample_sha256']):
        raise ValueError('Gretel source or derived sample checksum mismatch')
    rows = [json.loads(line) for line in sample_bytes.decode('utf-8').splitlines()]
    if len(rows) != 100 or len({row['uid'] for row in rows}) != 100 or manifest['export_rows'] != 100:
        raise ValueError('Expected 100 distinct Gretel test records')

    totals = Counter()
    by_type = defaultdict(Counter)
    cases = []
    for index, row in enumerate(rows):
        predictions = privacy_spans(row['text'], use_ner=False)
        counts = score_row(row, predictions, by_type)
        totals.update(counts)
        cases.append({'source_row': index + 1, 'uid': row['uid'], **counts})
    measures = ('annotated_spans', 'fully_masked_spans', 'partially_masked_spans', 'missed_spans',
                'fully_masked_rows', 'exact_matches', 'predicted_spans')
    summary = {key: totals[key] for key in measures}
    def percent(numerator, denominator):
        return round(100 * totals[numerator] / totals[denominator], 2) if totals[denominator] else None
    summary.update(full_coverage_pct=percent('fully_masked_spans', 'annotated_spans'),
                   exact_precision_pct=percent('exact_matches', 'predicted_spans'),
                   exact_recall_pct=percent('exact_matches', 'annotated_spans'))
    breakdown = {label: {key: counts[key] for key in ('annotated','fully_masked','partially_masked','missed')}
                 for label, counts in sorted(by_type.items())}
    return {
        'rows': len(rows), 'detector': 'school privacy rules; optional NER disabled', 'summary': summary,
        'by_type': breakdown, 'cases': cases,
        'provenance': {**manifest, 'source_url': SOURCE_URL, 'revision': source['revision'], 'license': source['license']},
        'method': 'All source types included. Full coverage requires every character of a labelled occurrence to be masked. Partial coverage is counted separately. Exact precision and recall use matching start and end character offsets, ignoring category names.',
        'limitations': 'The first 100 synthetic English test documents cover multiple industries. These counts describe this sample only. The annotations and exact-match scores do not validate privacy in Indian classrooms.',
    }
