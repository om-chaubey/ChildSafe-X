import csv
import io
import json
import time
from urllib.parse import urlparse
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from app.services import school_store as store
from app.services.school_engine import evaluate
from app.services.school_provider import optional_live_answer
from app.services import ai_settings
from app.services.learning_notes import all_notes, apply_teacher_lesson

router=APIRouter()
COOKIE='childsafe_session'


class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid')


class Login(StrictModel):
    username:str=Field(min_length=1,max_length=32,pattern=r'^[A-Za-z0-9_-]+$')
    password:str=Field(min_length=1,max_length=128)


class Message(StrictModel):
    message:str=Field(min_length=1,max_length=8000)
    conversation_id:str=Field(min_length=10,max_length=100)


class PolicyEdit(StrictModel):
    age:int=Field(ge=5,le=17)
    mode:Literal['learn','practice']
    expected_version:int=Field(ge=1)


class AISettings(StrictModel):
    enabled:bool
    model:str='gpt-5-mini'
    api_key:SecretStr=SecretStr('')


def mutation_guard(request:Request):
    if request.headers.get('x-childsafe-action')!='1':
        raise HTTPException(403,'Use the school workspace to submit this action.')
    origin=request.headers.get('origin')
    if origin and urlparse(origin).netloc!=request.headers.get('host'):
        raise HTTPException(403,'Cross-site action rejected.')


def current_user(request:Request):
    user=store.user_for_token(request.cookies.get(COOKIE,''))
    if not user:raise HTTPException(401,'Sign in to the school workspace.')
    return user


def teacher(user=Depends(current_user)):
    if user['role']!='teacher':raise HTTPException(403,'Teacher access required.')
    return user


def student(user=Depends(current_user)):
    if user['role']!='student':raise HTTPException(403,'Use a student account for the learning workspace.')
    return user


@router.post('/login',dependencies=[Depends(mutation_guard)])
def sign_in(body:Login,response:Response,request:Request):
    token,error=store.login(body.username,body.password)
    if error:raise HTTPException(429 if error=='locked' else 401,'Too many attempts. Retry in five minutes.' if error=='locked' else 'Incorrect username or password.')
    response.set_cookie(COOKIE,token,max_age=store.LOGIN_SECONDS,httponly=True,samesite='strict',secure=request.url.scheme=='https',path='/')
    return {'signed_in':True}


@router.post('/logout',dependencies=[Depends(mutation_guard)])
def sign_out(request:Request,response:Response):
    store.logout(request.cookies.get(COOKIE,''))
    response.delete_cookie(COOKIE,path='/')
    return {'signed_out':True}


@router.get('/me')
def me(user=Depends(current_user)):
    from app.services.school_privacy import ner_status
    return {**user,'policy':store.policy_for(user) if user['role']=='student' else None,'ai':ai_settings.status(),
            'privacy_ner':ner_status()}


@router.get('/ai-settings')
def get_ai_settings(user=Depends(teacher)):
    return ai_settings.status()


@router.put('/ai-settings',dependencies=[Depends(mutation_guard)])
def set_ai_settings(body:AISettings,user=Depends(teacher)):
    try:return ai_settings.save(body.enabled,body.model,body.api_key.get_secret_value())
    except ValueError as error:raise HTTPException(400,str(error))


@router.get('/learning-notes')
def learning_notes(user=Depends(current_user)):
    return {'notes':all_notes(),'retrieval':'Topic aliases over six project-authored notes. No embedding model or imported textbook.'}


@router.post('/ai-test',dependencies=[Depends(mutation_guard)])
async def ai_test(user=Depends(teacher)):
    policy={'id':'connection-test','name':'Teacher connection test','age':16,'mode':'learn','version':1}
    result=await optional_live_answer(evaluate('Explain photosynthesis in two sentences.',policy))
    return {'live_verified':result['generation_status']=='live-completed','generation_status':result['generation_status'],
            'response':result['response'],'response_source':result['response_source'],'reason_codes':result['reason_codes']}


@router.get('/policies')
def policies(user=Depends(teacher)):
    with store.connect() as db:
        return {'policies':[dict(r) for r in db.execute('SELECT * FROM policies ORDER BY id')],
                'students':[dict(r) for r in db.execute("SELECT username,policy_id FROM users WHERE role='student'")]}


@router.put('/policies/{policy_id}',dependencies=[Depends(mutation_guard)])
def update_policy(policy_id:str,body:PolicyEdit,user=Depends(teacher)):
    with store.connect() as db:
        count=db.execute('UPDATE policies SET age=?,mode=?,version=version+1,updated=? WHERE id=? AND version=?',
            (body.age,body.mode,time.time(),policy_id,body.expected_version)).rowcount
        if not count:raise HTTPException(409,'Policy changed or was not found. Refresh and try again.')
    return {'updated':True,'version':body.expected_version+1}


@router.post('/conversations',dependencies=[Depends(mutation_guard)])
def new_conversation(user=Depends(student)):
    return store.conversation(user)


@router.delete('/conversations/{conversation_id}',dependencies=[Depends(mutation_guard)])
def reset_conversation(conversation_id:str,user=Depends(student)):
    with store.connect() as db:
        if not db.execute('DELETE FROM conversations WHERE id=? AND username=?',(conversation_id,user['username'])).rowcount:
            raise HTTPException(404,'Session not found or expired.')
    return {'reset':True}


@router.post('/message',dependencies=[Depends(mutation_guard)])
async def message(body:Message,user=Depends(student)):
    if not body.message.strip():raise HTTPException(422,'Enter a learning question.')
    session=store.conversation(user,body.conversation_id)
    if not session:raise HTTPException(404,'Session not found or expired. Start a new session.')
    policy=store.policy_for(user)
    categories=json.loads(session['categories']) if policy['version']==session['policy_version'] else []
    started=time.perf_counter()
    result=evaluate(body.message,policy,categories)
    if result['decision']=='ALLOW' and result['response_source']=='offline-lesson-bank':
        result=apply_teacher_lesson(result,store.teacher_lessons())
    result=await optional_live_answer(result)
    elapsed=(time.perf_counter()-started)*1000
    if not store.commit_turn(user,session['id'],session['turn'],policy,result['session_categories'],result,elapsed):
        raise HTTPException(409,'The policy or session changed during this request. Please retry.')
    return {**result,'conversation_id':session['id'],'turn':session['turn']+1,'expires':session['expires'],'elapsed_ms':round(elapsed,2)}


@router.get('/audit')
def audit(response:Response,user=Depends(teacher)):
    response.headers['Cache-Control']='no-store'
    with store.connect() as db:
        db.execute('DELETE FROM events WHERE created<?',(time.time()-7*86400,))
        rows=[dict(r) for r in db.execute('SELECT username,decision,categories,reasons,policy_version,redactions,elapsed_ms,created,id FROM events ORDER BY id DESC LIMIT 100')]
    for row in rows:
        row['categories']=json.loads(row['categories']);row['reasons']=json.loads(row['reasons'])
    return {'events':rows,'retention':'Up to seven days; latest 100 shown. No message or identifier values are stored.'}


EXPORT_FIELDS=('decision','categories','reason_codes','policy_version','redactions')


@router.get('/audit/export')
def export_audit(format:Literal['csv','json'], user=Depends(teacher)):
    """Read fresh metadata. The download cannot contain chat text, IDs or usernames."""
    with store.connect() as db:
        rows=[dict(row) for row in db.execute(
            'SELECT decision,categories,reasons AS reason_codes,policy_version,redactions FROM events '
            'WHERE created>=? ORDER BY id DESC LIMIT 100',(time.time()-7*86400,))]
    for row in rows:
        for key in ('categories','reason_codes'):
            row[key]=json.loads(row[key])
    if format=='csv':
        buf=io.StringIO(newline='')
        writer=csv.DictWriter(buf,fieldnames=EXPORT_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, 'categories':'|'.join(row['categories']),
                             'reason_codes':'|'.join(row['reason_codes'])})
        body=buf.getvalue().encode('utf-8-sig')
    else:
        body=json.dumps({'events':rows,'limit':100,'retention_days':7},indent=2).encode('utf-8')
    return Response(body,media_type='text/csv' if format=='csv' else 'application/json',
                    headers={'Content-Disposition':f'attachment; filename="ChildSafe-X_Audit.{format}"',
                             'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
