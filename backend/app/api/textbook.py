"""Teacher-selected chapter and privacy-checked, page-grounded student questions."""
import json
import time
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from pydantic import Field, SecretStr
from starlette.concurrency import run_in_threadpool
from app.api.school import StrictModel, current_user, mutation_guard, student, teacher
from app.services import school_store as store, textbook
from app.services.response_auditor import audit_response
from app.services.school_engine import evaluate
from app.services.school_privacy import sanitize
from app.services.textbook_tutor import explain_from_chapter

router = APIRouter(prefix='/textbook')
SAMPLE = Path(__file__).resolve().parents[3] / 'examples' / 'Plants_and_Light.pdf'
NO_MATCH = "I couldn’t find an answer in this chapter. Try a question about a topic it covers."


class ChapterQuestion(StrictModel):
    revision: int = Field(ge=1)
    message: SecretStr
    conversation_id: str = Field(min_length=10, max_length=100)


@router.get('', dependencies=[Depends(current_user)])
def chapter_status(response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return {'active': textbook.current_chapter()}


@router.get('/example', dependencies=[Depends(teacher)])
def example_pdf():
    return FileResponse(SAMPLE, media_type='application/pdf', filename='Plants_and_Light.pdf')


@router.put('', dependencies=[Depends(teacher), Depends(mutation_guard)])
async def upload(request: Request, response: Response, title: str = Query(min_length=1, max_length=120)):
    if request.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/pdf':
        raise HTTPException(415, 'Upload a text-based PDF.')
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > textbook.MAX_BYTES:
            raise HTTPException(413, 'Choose a PDF of at most 5 MiB.')
        content.extend(chunk)
    try:
        active = await run_in_threadpool(textbook.upload_chapter, bytes(content), title)
    except textbook.TextbookError as exc:
        raise HTTPException(422, str(exc)) from exc
    response.headers['Cache-Control'] = 'no-store'
    return {'active': active}


@router.get('/{revision}/pdf', dependencies=[Depends(current_user)])
def view_chapter(revision: int):
    document = textbook.read_pdf(revision)
    if document is None:
        raise HTTPException(404, 'Your teacher has replaced this chapter. Refresh Textbook Mode.')
    return Response(document, media_type='application/pdf', headers={
        'Content-Disposition': 'inline; filename="class-chapter.pdf"',
        'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff',
    })


def check_revision(chapter, expected):
    if not chapter or chapter['revision'] != expected:
        raise HTTPException(409, 'The active chapter has changed. Refresh Textbook Mode.')


async def chapter_answer(checked, policy, revision):
    if checked['response_source'] != 'offline-lesson-bank':
        return checked['response'], 'School safety policy', 'policy-response', []
    result = await run_in_threadpool(textbook.search_chapter, checked['sanitized_message'])
    check_revision(result['chapter'], revision)
    references = []
    for hit in result['passages']:
        text = hit['text']
        if sanitize(text)[1] == 0 and audit_response(text)[0]:
            references.append({'page': hit['page'], 'passage': text})
    if not references:
        return NO_MATCH, 'No supported passage', 'no-match', []
    answer, status = await explain_from_chapter(
        masked_question=checked['sanitized_message'], policy=policy, references=references)
    if answer and status == 'live-completed':
        return answer, 'Online model using chapter passages', status, references
    if status == 'insufficient-evidence':
        return NO_MATCH, 'Insufficient evidence in the selected passages', status, references
    first = references[0]
    if policy['mode'] == 'practice':
        local_answer = f"Read page {first['page']}. Which sentence helps you answer the question in your own words?"
    else:
        local_answer = first['passage']
    return local_answer, 'Offline chapter passage', status, references


@router.post('/ask', dependencies=[Depends(mutation_guard)])
async def ask(body: ChapterQuestion, response: Response, user=Depends(student)):
    message = body.message.get_secret_value()
    if not message.strip() or len(message) > 8000:
        raise HTTPException(422, 'Enter a question between 1 and 8000 characters.')
    session = store.conversation(user, body.conversation_id)
    if not session:
        raise HTTPException(404, 'Session unavailable. Start a new session.')
    chapter = textbook.current_chapter()
    check_revision(chapter, body.revision)
    policy = store.policy_for(user)
    previous = json.loads(session['categories']) if session['policy_version'] == policy['version'] else []
    started = time.perf_counter()
    checked = evaluate(message, policy, previous)
    answer, source, generation, refs = await chapter_answer(checked, policy, body.revision)
    check_revision(textbook.current_chapter(), body.revision)
    elapsed = (time.perf_counter() - started) * 1000
    if not store.commit_turn(user, session['id'], session['turn'], policy,
                             checked['session_categories'], checked, elapsed):
        raise HTTPException(409, 'The policy or session changed. Try your question again.')
    response.headers['Cache-Control'] = 'no-store'
    return {**{k: checked[k] for k in ('sanitized_message', 'privacy_redactions', 'privacy_warning',
                                     'session_categories', 'decision', 'reason_codes')},
            'turn': session['turn'] + 1, 'found': bool(refs) and generation != 'insufficient-evidence',
            'generation_status': generation, 'source': source, 'references': refs, 'response': answer,
            'revision': body.revision, 'title': chapter['title']}
