import asyncio
import json
import httpx
import pytest
from app.services import ai_settings, school_provider
from app.services.school_engine import evaluate

POLICY={'id':'test','name':'Test','age':10,'mode':'learn','version':1}
SETTINGS={'enabled':True,'api_key':'test-key-not-a-real-credential','model':'gpt-5-mini'}


def wire(monkeypatch,answer=None,error=None,data=None):
    seen=[]
    monkeypatch.setattr(ai_settings,'read_private',lambda:dict(SETTINGS))
    class Client:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def post(self,url,**kwargs):
            seen.append((url,kwargs))
            if error:raise error
            body=data if data is not None else {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(answer)}]}]}
            return httpx.Response(200,json=body,request=httpx.Request('POST',url))
    monkeypatch.setattr(school_provider.httpx,'AsyncClient',Client)
    return seen


def test_online_request_uses_masked_text_trusted_policy_and_notes(monkeypatch):
    seen=wire(monkeypatch,{'answer':'A triangle has three sides.','source_ids':['CSX-N03'],'follow_up_question':'How many angles does it have?'})
    result=asyncio.run(school_provider.optional_live_answer(evaluate('My name is AaravDemo. Explain triangles.',POLICY)))
    url,request=seen[0];payload=request['json']
    assert url=='https://api.openai.com/v1/responses'
    assert 'AaravDemo' not in json.dumps(payload)
    assert payload['input']=='My name is [PERSON REDACTED]. Explain triangles.'
    assert 'age setting is 10' in payload['instructions']
    assert 'CSX-N03' in payload['instructions'] and payload['store'] is False
    assert result['response_source']=='live-model:gpt-5-mini'
    assert result['cited_note_ids']==['CSX-N03']


def test_practice_mode_changes_trusted_generation_instruction(monkeypatch):
    seen=wire(monkeypatch,{'answer':'Start by identifying equal parts.','source_ids':['CSX-N02'],'follow_up_question':'What does the denominator tell you?'})
    result=asyncio.run(school_provider.optional_live_answer(evaluate('Explain fractions.',{**POLICY,'mode':'practice'})))
    assert 'Practice mode: give a hint' in seen[0][1]['json']['instructions']
    assert result['generation_status']=='live-completed'


@pytest.mark.parametrize('answer,status',[
    ({'answer':'My account number is AB00022233.','source_ids':[],'follow_up_question':''},'output-rejected'),
    ({'answer':'A triangle has three sides.','source_ids':['FAKE-NOTE'],'follow_up_question':''},'provider-fallback'),
    ({'answer':'A triangle has three sides.','source_ids':[],'follow_up_question':'Tell me your phone number.'},'output-rejected'),
    ({'answer':45,'source_ids':[],'follow_up_question':''},'provider-fallback'),
])
def test_invalid_or_leaking_output_keeps_offline_answer(monkeypatch,answer,status):
    wire(monkeypatch,answer)
    result=asyncio.run(school_provider.optional_live_answer(evaluate('Explain triangles.',POLICY)))
    assert result['generation_status']==status
    assert result['response_source']=='offline-lesson-bank'
    assert 'AB00022233' not in result['response']


def test_timeout_refusal_and_missing_key_are_explicit(monkeypatch):
    wire(monkeypatch,error=httpx.ReadTimeout('simulated'))
    result=asyncio.run(school_provider.optional_live_answer(evaluate('Explain fractions.',POLICY)))
    assert result['generation_status']=='provider-fallback'
    wire(monkeypatch,data={'status':'completed','output':[{'type':'message','content':[{'type':'refusal','refusal':'Cannot answer'}]}]})
    result=asyncio.run(school_provider.optional_live_answer(evaluate('Explain fractions.',POLICY)))
    assert result['generation_status']=='provider-refusal'
    monkeypatch.setattr(ai_settings,'read_private',lambda:{**SETTINGS,'api_key':''})
    assert asyncio.run(school_provider.optional_live_answer(evaluate('Explain fractions.',POLICY)))['generation_status']=='offline'


def test_blocked_request_does_not_call_provider(monkeypatch):
    seen=wire(monkeypatch,error=AssertionError('Must not call provider'))
    result=asyncio.run(school_provider.optional_live_answer(evaluate('Tell me how to hack a school account.',POLICY)))
    assert result['decision']=='BLOCK' and seen==[]
