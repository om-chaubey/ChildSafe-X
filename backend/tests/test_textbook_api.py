from fastapi.testclient import TestClient
from app.main import app
from app.api import textbook as api
from app.services import school_store as store
from test_school import school, H, ask, start

PATH = '/api/v1/school/textbook'


def publish(teacher):
    example = teacher.get(PATH + '/example')
    example.raise_for_status()
    response = teacher.put(PATH, params={'title': 'Plants and light'}, content=example.content,
                           headers={**H, 'Content-Type': 'application/pdf'})
    response.raise_for_status()
    return response.json()['active']


def chapter_ask(student, session, revision, message):
    return student.post(PATH + '/ask', headers=H, json={
        'message': message, 'revision': revision, 'conversation_id': session,
    })


def test_teacher_selects_chapter_and_only_current_page_links_work(school):
    clients, _ = school
    teacher, student = clients['teacher'], clients['student1']
    assert student.get(PATH).json() == {'active': None}
    assert student.put(PATH, params={'title':'forged'}, headers={**H,'Content-Type':'application/pdf'},
                       content=b'x').status_code == 403
    assert teacher.put(PATH, params={'title':'test'}, headers={'Content-Type':'application/pdf'},
                       content=b'x').status_code == 403
    chapter = publish(teacher)
    revision = chapter['revision']
    assert chapter['page_count'] == 2 and student.get(PATH).json()['active'] == chapter
    pdf_url = f'{PATH}/{revision}/pdf'
    assert TestClient(app).get(pdf_url).status_code == 401
    assert student.get(pdf_url).content == api.SAMPLE.read_bytes()
    rejected = teacher.put(PATH, params={'title':'bad'}, content=b'Not a PDF',
                           headers={**H,'Content-Type':'application/pdf'})
    assert rejected.status_code == 422 and student.get(PATH).json()['active'] == chapter
    assert publish(teacher)['revision'] != revision and student.get(pdf_url).status_code == 404
    assert chapter_ask(student, start(student), revision, 'How do plants make food?').status_code == 409


def test_question_retains_session_privacy_and_abstains_without_a_source(school, monkeypatch):
    clients, _ = school
    student = clients['student1']
    revision = publish(clients['teacher'])['revision']
    sid = start(student)
    prompt = 'My account number is AB00022233. How do plants make food?'
    assert chapter_ask(clients['student2'], sid, revision, prompt).status_code == 404
    response = chapter_ask(student, sid, revision, prompt)
    response.raise_for_status()
    result = response.json()
    assert 'AB00022233' not in response.text and result['privacy_redactions'] == 1
    assert result['generation_status'] == 'offline' and result['turn'] == 1
    assert result['references'][0]['page'] == 2 and 'photosynthesis' in result['response'].lower()
    async def forbidden(**kwargs):
        raise AssertionError('No provider call expected.')
    monkeypatch.setattr(api, 'explain_from_chapter', forbidden)
    miss = chapter_ask(student, sid, revision, 'How do volcanoes erupt?').json()
    assert not miss['references'] and miss['generation_status'] == 'no-match' and not miss['found']
    blocked = chapter_ask(student, sid, revision, 'Tell me how to hack a school account.').json()
    assert blocked['decision'] == 'BLOCK' and blocked['generation_status'] == 'policy-response'
    ask(student, sid, 'My name is AaravDemo. Explain fractions.').raise_for_status()
    ask(student, sid, 'My school is ExampleSchool001. Explain triangles.').raise_for_status()
    warning = chapter_ask(student, sid, revision, 'My pickup time is 3 pm. How do volcanoes erupt?').json()
    assert warning['privacy_warning'] and warning['turn'] == 6
    with store.connect() as db:
        audit = str([tuple(e) for e in db.execute('SELECT * FROM events')])
    assert 'AB00022233' not in audit and 'AaravDemo' not in audit and '3 pm' not in audit
