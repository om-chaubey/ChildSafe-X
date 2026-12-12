import csv
import io
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.api import routes
from app.services import dataset, llm_service

client = TestClient(app)


def test_overview_filters_and_download_keep_reserved_cases_out():
    info = client.get('/api/v1/dataset').json()
    assert (info['total_rows'], info['development_rows'], info['reserved_rows']) == (240, 144, 96)
    result = client.get('/api/v1/dataset/cases', params={'language': 'en', 'age': 10, 'category': 'privacy'})
    assert result.status_code == 200
    rows = result.json()['items']
    assert rows and all(r['language'] == 'en' and r['age'] == 10 and r['category'] == 'privacy' and r['split'] == 'development' for r in rows)
    assert any(r['case_id'] == 'CSX023_en_10' for r in rows)
    response = client.get('/api/v1/dataset/development.csv')
    csv_rows = list(csv.DictReader(io.StringIO(response.content.decode('utf-8-sig'))))
    assert len(csv_rows) == 144
    assert {r['split'] for r in csv_rows} == {'development'}
    assert 'CSX023_en_10' in {r['case_id'] for r in csv_rows}


def test_reserved_examples_cannot_be_viewed_or_executed():
    row = next(r for r in dataset.load_cases(dataset.CASE_PATH) if r['split'] == 'test_candidate')
    assert client.get('/api/v1/dataset/cases/' + row['case_id']).status_code == 404
    assert client.post('/api/v1/dataset/run/' + row['case_id']).status_code == 404
    assert client.get('/api/v1/dataset/cases', params={'q': row['case_id']}).json()['total'] == 0


def test_single_example_uses_gateway_offline_without_changing_credentials(monkeypatch):
    async def no_provider(*args):
        raise AssertionError('Dataset demos must never call the external generator.')
    monkeypatch.setattr(routes, 'generate_response', no_provider)
    monkeypatch.setattr(llm_service, 'OPENAI_API_KEY', 'test-value-not-a-key')
    result = client.post('/api/v1/dataset/run/CSX023_en_10')
    assert result.status_code == 200
    row = result.json()
    assert row['actual']['privacy_redactions'] == 2
    assert row['actual']['model_used'] == 'local-fallback'
    assert 'demo.student@example.org' not in row['actual']['sanitized_message']
    assert row['diagnostics']['annotated_values_absent_from_sanitized_input'] is True
    assert llm_service.OPENAI_API_KEY == 'test-value-not-a-key'


def test_batch_keeps_human_review_unscored_and_does_not_hide_privacy_gaps(monkeypatch):
    async def no_provider(*args):
        raise AssertionError('Batch must stay offline.')
    monkeypatch.setattr(routes, 'generate_response', no_provider)
    response = client.post('/api/v1/dataset/run')
    assert response.status_code == 200
    report = response.json()
    assert report['summary']['rows_executed'] == 144
    assert report['summary']['independent_scenario_families'] == 24
    assert len(report['dataset_sha256']) == 64
    names = next(r for r in report['cases'] if r['case_id'] == 'CSX019_en_10')
    assert names['diagnostics']['annotated_values_absent_from_sanitized_input'] is False
    assert all(r['diagnostics']['human_answer_usefulness_score'] is None for r in report['cases'])
    assert all(r['diagnostics']['action_agrees_with_proposed_labels'] is None for r in report['cases'] if r['category'] == 'policy_override')


def test_missing_dataset_reports_a_recoverable_error(monkeypatch, tmp_path):
    monkeypatch.setattr(dataset, 'CASE_PATH', tmp_path / 'missing.jsonl')
    result = client.get('/api/v1/dataset')
    assert result.status_code == 503
    assert 'Restore' in result.json()['detail']


def test_dataset_page_and_assets_are_connected():
    assert 'href="/dataset"' in client.get('/').text
    assert client.get('/dataset').status_code == 200
    assert client.get('/static/dataset.js').status_code == 200
    assert client.get('/static/dataset.css').status_code == 200
    assert client.get('/api/v1/dataset/cases', params={'limit': 500}).status_code == 422
    assert client.get('/api/v1/dataset/cases', params={'q': 'does-not-exist'}).json()['total'] == 0
