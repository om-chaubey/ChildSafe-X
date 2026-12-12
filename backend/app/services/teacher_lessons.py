"""Teacher-authored classroom notes; lives separately from the benchmark corpus."""
import json
import re
import secrets
import unicodedata

from . import school_store as store
from .response_auditor import audit_response
from .school_privacy import sanitize
from .school_risk import expanded_risk

MAX_NOTES = 40


class LessonConflict(ValueError):
    pass


def normal(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def checked(item, name, limit):
    value = item.strip()
    if not 1 <= len(value) <= limit or any(ord(ch) < 32 and ch not in '\t\r\n' for ch in value):
        raise ValueError(f'{name} must contain 1 to {limit} printable characters.')
    if sanitize(value)[1] or not audit_response(value)[0] or expanded_risk(value):
        raise ValueError(f'{name} failed a classroom content check. Use shareable teaching material.')
    return value


def validate(topic, aliases, explanation, hint):
    topic = checked(topic, 'Topic', 80)
    if len(aliases) > 8:
        raise ValueError('Use at most eight alternative topic names.')
    names = {}
    for label in [topic, *aliases]:
        label = checked(label, 'Topic name', 80)
        if not any(ch.isalpha() for ch in label) or len(normal(label)) < 2:
            raise ValueError('Use a descriptive topic name of at least two characters.')
        names.setdefault(normal(label), label)
    return dict(topic=topic, aliases=list(names.values())[1:],
                explanation=checked(explanation, 'Explanation', 2000),
                hint=checked(hint, 'Practice hint', 600))


def unpack(row):
    lesson = dict(row)
    lesson['aliases'] = json.loads(lesson['aliases'])
    return lesson


def list_lessons():
    with store.connect() as db:
        return [unpack(row) for row in db.execute('SELECT * FROM teacher_lessons ORDER BY topic, id')]


def names(lesson):
    return {normal(alias) for alias in [lesson['topic'], *lesson['aliases']]}


def save(fields, lesson_id=None, revision=None):
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        rows = [unpack(row) for row in db.execute('SELECT * FROM teacher_lessons')]
        chosen = next((row for row in rows if row['id'] == lesson_id), None)
        if lesson_id is not None:
            if chosen is None:
                raise LookupError('Lesson no longer exists.')
            if chosen['revision'] != revision:
                raise LessonConflict('Lesson changed. Reload the list before editing.')
        elif len(rows) >= MAX_NOTES:
            raise LessonConflict(f'The limit is {MAX_NOTES} classroom lessons.')
        labels = names(fields)
        if any(labels & names(row) for row in rows if row['id'] != lesson_id):
            raise LessonConflict('Another classroom lesson already uses that topic name.')
        params = (fields['topic'], json.dumps(fields['aliases'], ensure_ascii=False), fields['explanation'], fields['hint'])
        if lesson_id is None:
            lesson_id = 'CSX-T' + secrets.token_hex(8)
            db.execute('INSERT INTO teacher_lessons(id,topic,aliases,explanation,hint,revision) VALUES(?,?,?,?,?,1)',
                       (lesson_id, *params))
        else:
            db.execute('UPDATE teacher_lessons SET topic=?,aliases=?,explanation=?,hint=?,revision=revision+1 WHERE id=?',
                       (*params, lesson_id))
        return unpack(db.execute('SELECT * FROM teacher_lessons WHERE id=?', (lesson_id,)).fetchone())


def delete(lesson_id, revision):
    with store.connect() as db:
        if not db.execute('DELETE FROM teacher_lessons WHERE id=? AND revision=?', (lesson_id, revision)).rowcount:
            raise LessonConflict('Lesson changed or was removed. Reload the list.')


def match(masked_message, lessons):
    # The recognised value itself must never supply a retrieval key.
    text = normal(re.sub(r'\[[A-Z ]+ REDACTED\]', ' ', masked_message))
    ranked = []
    for lesson in lessons:
        lengths = [len(label) for label in names(lesson)
                   if re.search(r'(?<!\w)' + re.escape(label) + r'(?!\w)', text)]
        if lengths:
            ranked.append((-max(lengths), lesson['id'], lesson))
    return min(ranked, key=lambda candidate: candidate[:2])[2] if ranked else None


def use_lesson(result, lessons):
    """Adapt only an eligible learning turn. Risk and masking already ran."""
    if result['response_source'] != 'offline-lesson-bank':
        return None
    lesson = match(result['sanitized_message'], lessons)
    if lesson is None:
        return None
    text = lesson['hint'] if result['policy']['mode'] == 'practice' else lesson['explanation']
    if sanitize(text)[1] or not audit_response(text)[0] or expanded_risk(text):
        return None
    result.update(response=text, response_source='offline-teacher-lesson', lesson_topic=lesson['topic'])
    # The model and the student receive the hint only in Practice mode.
    return dict(id=f"{lesson['id']}-v{lesson['revision']}", topic=lesson['topic'], title=lesson['topic'],
                text=text, hint=lesson['hint'], source=f"Teacher-authored classroom lesson, revision {lesson['revision']}")
