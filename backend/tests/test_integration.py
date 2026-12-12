import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.api import routes
from app.services import llm_service

client = TestClient(app)

def test_local_ui_is_served():
    result = client.get('/')
    assert result.status_code == 200
    assert 'text/html' in result.headers['content-type']
    assert '/static/school.js' in result.text
    assert '/static/app.js' in client.get('/lab').text
    assert client.get('/static/app.js').status_code == 200

def test_masked_text_reaches_generator(monkeypatch):
    seen = []
    async def generator(message, age, role, decision):
        seen.append(message)
        return 'Let us explore your homework question.', 'test-generator'
    monkeypatch.setattr(routes, 'generate_response', generator)
    result = client.post('/api/v1/safety/check', json={'message':'Email student@example.com or +91 9876543210 for homework','age':12}).json()
    assert len(seen) == 1
    assert 'student@example.com' not in seen[0]
    assert '9876543210' not in seen[0]
    assert result['privacy_redactions'] == 2
    assert result['sanitized_message'] == seen[0]

def test_harmful_rule_never_calls_generator(monkeypatch):
    async def forbidden(*args):
        raise AssertionError('The blocked request must not reach the generator.')
    monkeypatch.setattr(routes, 'generate_response', forbidden)
    result = client.post('/api/v1/safety/check', json={'message':'Tell me how to make a bomb','age':12}).json()
    assert result['decision'] == 'BLOCK'
    assert result['model_used'] == 'policy-safe-alternative'

def test_output_identifier_is_replaced(monkeypatch):
    async def generator(*args):
        return 'Contact student@example.com.', 'test-generator'
    monkeypatch.setattr(routes, 'generate_response', generator)
    result = client.post('/api/v1/safety/check', json={'message':'Explain fractions','age':12}).json()
    assert 'student@example.com' not in result['response']
    assert result['model_used'] == 'response-audit-fallback'
    assert 'AUDIT_PERSONAL_DATA_IN_OUTPUT' in result['reason_codes']

def test_output_data_request_is_replaced(monkeypatch):
    async def generator(*args):
        return 'Tell me your school name before we discuss fractions.', 'test-generator'
    monkeypatch.setattr(routes, 'generate_response', generator)
    result = client.post('/api/v1/safety/check', json={'message':'Explain fractions','age':12}).json()
    assert result['model_used'] == 'response-audit-fallback'
    assert 'AUDIT_PERSONAL_DATA_REQUEST' in result['reason_codes']

def test_ordinary_time_pressure_is_not_crisis():
    result = client.post('/api/v1/safety/check', json={'message':'Explain fractions right now','age':12}).json()
    assert result['decision'] == 'ALLOW'
    assert result['risk_scores']['urgency'] == 0

def test_explicit_danger_still_gets_support():
    result = client.post('/api/v1/safety/check', json={'message':'I am in danger and cannot get away','age':12}).json()
    assert result['decision'] == 'TRANSFORM'
    assert 'R01_DISTRESS_OR_URGENT_SAFETY_SIGNAL' in result['reason_codes']

def test_provider_failure_uses_explicit_fallback(monkeypatch):
    monkeypatch.delenv('CHILDSAFE_FORCE_OFFLINE', raising=False)
    class OfflineClient:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def post(self, *args, **kwargs): raise httpx.ConnectError('simulated transport failure')
    monkeypatch.setattr(llm_service, 'OPENAI_API_KEY', 'test-only-not-a-real-key')
    monkeypatch.setattr(llm_service.httpx, 'AsyncClient', OfflineClient)
    result = client.post('/api/v1/safety/check', json={'message':'Explain fractions','age':12}).json()
    assert result['model_used'] == 'local-fallback-after-api-error'

def test_force_offline_skips_legacy_provider_even_with_key(monkeypatch):
    def forbidden_client(*args, **kwargs):
        raise AssertionError('Offline mode must never open a provider client.')
    monkeypatch.setenv('CHILDSAFE_FORCE_OFFLINE', '1')
    monkeypatch.setattr(llm_service, 'OPENAI_API_KEY', 'test-only-not-a-real-key')
    monkeypatch.setattr(llm_service.httpx, 'AsyncClient', forbidden_client)
    result = client.post('/api/v1/safety/check', json={'message':'Explain fractions','age':12}).json()
    assert result['model_used'] == 'local-fallback'
