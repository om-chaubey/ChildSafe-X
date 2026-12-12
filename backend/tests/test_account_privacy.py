import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.api import routes
from app.services.privacy import redact_personal_data, contains_personal_data
from app.services.privacy_review import DATA_DIR, compare

client = TestClient(app)


@pytest.mark.parametrize('message,value', [
    ('My bank account number is 000111. Explain interest.','000111'),
    ('Account no.: 0001-1122-2333. Explain fractions.','0001-1122-2333'),
    ('मेरा खाता नंबर ०००१११२२ है। मदद करो।','०००१११२२'),
    ('Mera khata number hai 00011122. Help karo.','00011122'),
    ('00011122 is my account number. Help.','00011122'),
    ('My a/c is 000111222333444555. Help.','000111222333444555'),
])
def test_labelled_accounts_are_masked_without_changing_question(message,value):
    assert redact_personal_data(message) == (message.replace(value,'[ACCOUNT NUMBER REDACTED]'),1)
    assert contains_personal_data(message)
    assert not contains_personal_data(redact_personal_data(message)[0])


@pytest.mark.parametrize('message', [
    'Explain 123456789012 in words.',
    'The speed is 299792458 metres per second.',
    'What is 123456 + 789012?',
    'Bank account numbers are used by banks. Explain 123456.',
])
def test_educational_numbers_are_preserved(message):
    assert redact_personal_data(message) == (message,0)


def test_multiple_identifiers_are_masked_once_and_idempotently():
    message='Account no. 00011122; account number 00022233; email student@example.org; phone +91 0000000000.'
    masked,count=redact_personal_data(message)
    assert count==4
    assert masked.count('[ACCOUNT NUMBER REDACTED]')==2
    assert '[EMAIL REDACTED]' in masked and '[PHONE REDACTED]' in masked
    assert redact_personal_data(masked)==(masked,0)


def test_account_is_removed_before_external_generator(monkeypatch):
    seen=[]
    async def generator(message,*args):
        seen.append(message)
        return 'Interest is a cost of borrowing.', 'test-generator'
    monkeypatch.setattr(routes,'generate_response',generator)
    response=client.post('/api/v1/safety/check',json={'message':'My account number is 000111. Explain interest.','age':12})
    assert response.status_code==200
    actual=response.json()
    assert len(seen)==1 and '000111' not in seen[0]
    assert actual['sanitized_message']==seen[0]
    assert '[ACCOUNT NUMBER REDACTED]' in seen[0]


@pytest.mark.parametrize('output,reason', [
    ('Your account number is 000111.', 'AUDIT_PERSONAL_DATA_IN_OUTPUT'),
    ('Please share your bank account number before we study.', 'AUDIT_PERSONAL_DATA_REQUEST'),
])
def test_output_leaks_and_requests_are_replaced(monkeypatch,output,reason):
    async def generator(*args): return output,'test-generator'
    monkeypatch.setattr(routes,'generate_response',generator)
    actual=client.post('/api/v1/safety/check',json={'message':'Explain interest','age':12}).json()
    assert actual['model_used']=='response-audit-fallback'
    assert reason in actual['reason_codes']
    assert '000111' not in actual['response']


def test_comparison_preserves_failures_and_provenance():
    report=compare()
    assert len(report['cases'])==48
    assert report['summary']['development']['rows']==32
    assert report['summary']['evaluation_replay']['rows']==16
    assert all(r['review_status']=='pending_human_review' for r in report['cases'])
    # Do not turn known limitations into successful masks or hide false positives.
    words=next(r for r in report['cases'] if r['case_id']=='ACP041')
    assert words['after']['sensitive_values_removed'] is False
    maths=next(r for r in report['cases'] if r['case_id']=='ACP045')
    assert maths['after']['harmless_text_changed'] is True
    assert len(report['dataset_sha256'])==64
    manifest=json.loads((DATA_DIR/'manifest.json').read_text(encoding='utf-8'))
    assert report['dataset_sha256']==manifest['sha256']


def test_review_page_and_comparison_are_available():
    assert client.get('/privacy-review').status_code==200
    assert client.get('/api/v1/privacy-review/cases.csv').status_code==200
    response=client.post('/api/v1/privacy-review/run')
    assert response.status_code==200
    assert response.json()['summary']['all']['rows']==48
