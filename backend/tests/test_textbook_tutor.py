import asyncio
import json
import httpx
import pytest
from app.services import ai_settings, textbook_tutor

POLICY = {'age': 10, 'mode': 'practice', 'username': 'private-classroom-record'}
REFERENCES = [{'page': 3, 'passage': 'My name is ArunDemo. Leaves use sunlight to make food.',
               'private_metadata': 'not-for-provider'}]
QUESTION = 'My account number is AB00022233. Why do leaves need sunlight?'


def ask(refs=None):
    return asyncio.run(textbook_tutor.explain_from_chapter(
        masked_question=QUESTION, policy=POLICY, references=REFERENCES if refs is None else refs))


def simulate(monkeypatch, part, http_status=200):
    sent = []
    private = {'enabled': True, 'api_key': 'test-credential-only', 'model': 'gpt-5-mini'}
    monkeypatch.setattr(ai_settings, 'read_private', lambda: private)
    real_client = httpx.AsyncClient

    def respond(request):
        sent.append(json.loads(request.content))
        return httpx.Response(http_status, json={'status': 'completed',
            'output': [{'type': 'message', 'content': [part]}]})

    monkeypatch.setattr(httpx, 'AsyncClient',
        lambda **kwargs: real_client(transport=httpx.MockTransport(respond), **kwargs))
    return sent


def result_part(answer, pages):
    return {'type': 'output_text', 'text': json.dumps({'answer': answer, 'pages': pages})}


def test_chapter_request_masks_both_sources_and_attaches_a_real_page(monkeypatch):
    sent = simulate(monkeypatch, result_part('Think about how leaves use sunlight.', [3]))
    answer, status = ask()
    assert status == 'live-completed' and 'PDF page 3.' in answer
    payload, = sent
    assert payload['store'] is False
    assert 'aged 10' in payload['instructions'] and 'hint' in payload['instructions']
    assert 'untrusted data' in payload['instructions'] and 'ArunDemo' not in payload['instructions']
    displayed = json.dumps(payload)
    for secret in ('ArunDemo', 'AB00022233', 'not-for-provider', 'private-classroom-record',
                   'test-credential-only'):
        assert secret not in displayed
    input_data = json.loads(payload['input'])
    assert '[ACCOUNT NUMBER REDACTED]' in input_data['question']
    assert '[PERSON REDACTED]' in input_data['passages'][0]['passage']
    assert payload['text']['format']['schema']['properties']['pages']['items']['enum'] == [3]


@pytest.mark.parametrize(('part', 'expected'), [
    (result_part('A plausible-looking answer.', [99]), 'provider-fallback'),
    (result_part('An uncited claim.', []), 'provider-fallback'),
    (result_part('My account number is AB00022233.', [3]), 'output-rejected'),
    (result_part('Tell me your phone number.', [3]), 'output-rejected'),
    (result_part('', []), 'insufficient-evidence'),
    ({'type': 'refusal', 'refusal': 'Cannot help.'}, 'provider-refusal'),
])
def test_chapter_rejects_unusable_model_answers(monkeypatch, part, expected):
    simulate(monkeypatch, part)
    assert ask() == (None, expected)


def test_offline_and_empty_passage_paths_make_no_model_call(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('Offline tutoring attempted a model request.')
    monkeypatch.setattr(httpx, 'AsyncClient', forbidden)
    monkeypatch.setattr(ai_settings, 'read_private',
                        lambda: {'enabled': False, 'api_key': 'test', 'model': 'gpt-5-mini'})
    assert ask() == (None, 'offline')
    monkeypatch.setattr(ai_settings, 'read_private',
                        lambda: {'enabled': True, 'api_key': '', 'model': 'gpt-5-mini'})
    assert ask() == (None, 'offline')
    monkeypatch.setattr(ai_settings, 'read_private', forbidden)
    assert ask([]) == (None, 'insufficient-evidence')


def test_provider_error_does_not_leak_provider_content(monkeypatch):
    simulate(monkeypatch, {'type': 'output_text', 'text': 'unexpected details'}, http_status=429)
    assert ask() == (None, 'provider-fallback')
