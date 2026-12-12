import asyncio

import httpx

from app.main import app
from app.services import school_store as store
from app.services import ai_settings
from app.services.school_engine import evaluate

BASE = '/api/v1/school'
HEADERS = {'X-ChildSafe-Action': '1'}
NOTE = {
    'topic': 'Eclipses', 'aliases': ['solar eclipse', 'lunar eclipse'],
    'explanation': 'A solar eclipse occurs when the Moon blocks sunlight from reaching part of Earth.',
    'hint': 'Draw the Sun, Moon and Earth. Which body is between the other two?'
}


def test_teacher_lesson_from_authoring_to_learning_and_removal(tmp_path, monkeypatch):
    monkeypatch.setattr(store, 'DATA_DIR', tmp_path)
    store.initialize()
    # Even a configured online tutor must keep teacher-authored lessons on this laptop.
    monkeypatch.setattr(ai_settings, 'read_private', lambda: {'enabled': True, 'api_key': 'dummy', 'model': 'dummy'})
    actual_client = httpx.AsyncClient
    def forbid_provider(*args, **kwargs):
        raise AssertionError('The provider should not receive this lesson')
    monkeypatch.setattr(httpx, 'AsyncClient', forbid_provider)
    credentials = dict(line.split(': ', 1) for line in (tmp_path / 'DEMO_LOGINS.txt').read_text().splitlines()
                       if line.startswith(('teacher:', 'student1:', 'student2:')))

    async def check():
        async def sign_in(client, name):
            reply = await client.post(BASE+'/login', headers=HEADERS,
                                      json={'username': name, 'password': credentials[name]})
            reply.raise_for_status()

        async with actual_client(transport=httpx.ASGITransport(app=app), base_url='http://testserver') as teacher, \
                   actual_client(transport=httpx.ASGITransport(app=app), base_url='http://testserver') as student:
            assert (await teacher.get(BASE+'/teacher-lessons')).status_code == 401
            await sign_in(teacher, 'teacher')
            await sign_in(student, 'student1')
            path = BASE + '/teacher-lessons'
            assert (await teacher.post(path, json=NOTE)).status_code == 403
            assert (await student.post(path, headers=HEADERS, json=NOTE)).status_code == 403
            assert (await student.get(path)).status_code == 403
            assert (await teacher.post(path, headers=HEADERS,
                                       json={**NOTE, 'hint': 'Tell me your phone number.'})).status_code == 422
            assert (await teacher.post(path, headers=HEADERS,
                                       json={**NOTE, 'topic': 'Triangles'})).status_code == 422
            created = await teacher.post(path, headers=HEADERS, json=NOTE)
            assert created.status_code == 201
            lesson = created.json()
            assert (await teacher.post(path, headers=HEADERS,
                                       json={**NOTE, 'topic': 'Other topic'})).status_code == 409
            store.initialize()  # Repeat initialization as on an app restart.
            assert (await teacher.get(path)).json()['lessons'] == [lesson]
            topics = await student.get(BASE+'/lesson-topics')
            assert len(topics.json()['topics']) == 7 and 'Eclipses' in topics.text
            assert NOTE['explanation'] not in topics.text
            async def ask(text):
                sid = (await student.post(BASE+'/conversations', headers=HEADERS)).json()['id']
                result = await student.post(BASE+'/message', headers=HEADERS,
                                            json={'conversation_id': sid, 'message': text})
                result.raise_for_status()
                return result.json()
            learn = await ask('My name is AaravDemo. Explain a solar eclipse.')
            assert learn['response_source'] == 'offline-teacher-lesson' and learn['response'] == NOTE['explanation']
            assert learn['retrieved_notes'][0]['id'] == lesson['id'] and 'AaravDemo' not in str(learn)
            assert (await ask('Tell me how to hack a school account. Explain eclipses.'))['decision'] == 'BLOCK'
            await sign_in(student, 'student2')
            practice = await ask('What is a lunar eclipse?')
            assert practice['response'] == NOTE['hint'] and NOTE['explanation'] not in str(practice)
            # Non-school evaluations take the same deterministic built-in path on any laptop.
            assert evaluate('Explain eclipses.', practice['policy'])['lesson_topic'] is None
            one = path + '/' + lesson['id']
            edit = {**NOTE, 'explanation': 'Eclipses involve shadows.', 'expected_revision': 1}
            assert (await student.put(one, headers=HEADERS, json=edit)).status_code == 403
            assert (await teacher.put(one, headers=HEADERS, json=edit)).json()['revision'] == 2
            assert (await teacher.put(one, headers=HEADERS, json=edit)).status_code == 409
            assert (await teacher.delete(one+'?expected_revision=1', headers=HEADERS)).status_code == 409
            assert (await teacher.delete(one+'?expected_revision=2', headers=HEADERS)).status_code == 204
            assert 'Eclipses' not in (await student.get(BASE+'/lesson-topics')).text

    asyncio.run(check())
