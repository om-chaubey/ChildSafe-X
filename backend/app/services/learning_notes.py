"""Small project-authored retrieval corpus, not an imported textbook."""
import re
import unicodedata

from .school_engine import LESSONS, ALIASES
from .response_auditor import audit_response
from .school_privacy import sanitize
from .school_risk import expanded_risk


def all_notes():
    return [{'id':f'CSX-N{i:02}','topic':key,'title':value[0],
        'text':value[1]+' '+value[2], 'hint':value[3],
        'source':'Project-authored learning note; AI-assisted, team review pending'}
        for i,(key,value) in enumerate(LESSONS.items(),1)]


def retrieve(message):
    topics={topic for alias,topic in ALIASES.items() if alias in message.lower()}
    return [note for note in all_notes() if note['topic'] in topics][:3]


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def lookup_terms(note):
    return {normalize(term) for term in [note['topic'], *note['aliases']]}


def validate_lesson(fields):
    """Screen all student-visible fields before writing an authored lesson."""
    terms = [fields['topic'], *fields['aliases']]
    if any(not any(c.isalpha() for c in term) for term in terms):
        raise ValueError('Use a descriptive topic and keywords containing letters.')
    reserved_terms = {normalize(t) for t in (*ALIASES, *(v[0] for v in LESSONS.values()))}
    if reserved_terms & lookup_terms(fields):
        raise ValueError('A built-in lesson already uses this topic or keyword.')
    for value in [*terms, fields['explanation'], fields['hint']]:
        action = expanded_risk(value)
        if sanitize(value)[1] or not audit_response(value)[0] or (action and action.decision == 'BLOCK'):
            raise ValueError('Remove identifying details, personal-data requests or unsafe instructions from the lesson.')


def apply_teacher_lesson(result, lessons):
    """The live workspace opts into local teacher content after the gateway decision."""
    if result['decision'] != 'ALLOW' or result['response_source'] != 'offline-lesson-bank':
        return result
    question = normalize(result['sanitized_message'])
    best, length = None, 0
    for lesson in lessons:
        for term in lookup_terms(lesson):
            if len(term) > length and re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', question):
                best, length = lesson, len(term)
    if best is None:
        if lessons and not result['lesson_topic']:
            result['response'] = 'Choose a topic from the lesson library. Your teacher can add a lesson on this question.'
        return result
    answer = best['hint'] if result['policy']['mode'] == 'practice' else best['explanation']
    # Existing notes must still pass the current rules if a later release tightens them.
    try:
        validate_lesson(best)
    except ValueError:
        return result
    result.update(response=answer, lesson_topic=best['topic'], response_source='offline-teacher-lesson',
                  retrieved_notes=[{'id': best['id'], 'title': best['topic'], 'text': answer,
                                    'source': f"Teacher-authored lesson · revision {best['revision']}"}])
    return result
