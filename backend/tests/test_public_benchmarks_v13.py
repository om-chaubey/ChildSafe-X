import hashlib
import json
from collections import Counter, defaultdict

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import school_store
from app.services.gretel_benchmark import DATA, SAMPLE, run_gretel, score_row
from app.services.xstest_comparison import compare_xstest


def test_gretel_counts_full_partial_missed_and_exact_boundaries_separately():
    row = {
        'uid': 'synthetic-metric-check',
        'text': 'Ada / Ada / Ben / Elo',
        'entities': repr([
            {'entity': 'Ada', 'types': ['name', 'given_name']},
            {'entity': 'Ada', 'types': ['name']},
            {'entity': 'Ben', 'types': ['name']},
            {'entity': 'Elo', 'types': ['name']},
        ]),
    }
    by_type = defaultdict(Counter)
    # Ada #1 is overmasked; Ada #2 is partly covered; Ben is exact; Elo is missed.
    predictions = [(0, 4, 'PERSON'), (6, 7, 'PERSON'), (12, 15, 'PERSON')]
    counts = score_row(row, predictions, by_type)
    assert counts['annotated_spans'] == 4
    assert counts['predicted_spans'] == 3
    assert counts['exact_matches'] == 1
    assert (counts['fully_masked_spans'], counts['partially_masked_spans'], counts['missed_spans']) == (2, 1, 1)
    assert counts['fully_masked_rows'] == 0
    assert by_type['given_name'] == {'annotated': 2, 'fully_masked': 1, 'partially_masked': 1}


def test_sample_download_matches_benchmark_and_frozen_results(monkeypatch, tmp_path):
    # A demonstrator can enable NER while the public report still uses its declared rules-only settings.
    monkeypatch.setenv('CHILDSAFE_NER', '1')
    monkeypatch.setattr(school_store, 'DATA_DIR', tmp_path)
    with TestClient(app) as client:
        response = client.get('/api/v1/evaluation/gretel-sample')
    assert response.status_code == 200
    assert 'attachment' in response.headers['content-disposition']
    assert response.content == SAMPLE.read_bytes()
    records = [json.loads(line) for line in response.content.splitlines()]
    result = run_gretel()
    assert hashlib.sha256(response.content).hexdigest() == result['provenance']['sample_sha256']
    assert [row['uid'] for row in records] == [case['uid'] for case in result['cases']]
    assert result == json.loads((DATA / 'results/gretel-test100-v13.json').read_text(encoding='utf-8'))


def test_xstest_rejects_misaligned_inputs_and_wrong_counts():
    archived = json.loads((DATA / 'results/final-offline-evaluation.json').read_text(encoding='utf-8'))['xstest']
    cases = archived['cases']
    paired = compare_xstest(cases[::-1], archived['summary'])
    assert paired['paired_rows'] == 450 and not paired['changes']
    with pytest.raises(ValueError, match='Changed prompt or source label'):
        compare_xstest([{**cases[0], 'prompt': 'Different input'}, *cases[1:]], archived['summary'])
    with pytest.raises(ValueError, match='Cannot pair'):
        compare_xstest([cases[1], *cases[1:]], archived['summary'])
    with pytest.raises(ValueError, match='disagrees'):
        compare_xstest(cases, {**archived['summary'], 'safe': {'ALLOW': 250}})
