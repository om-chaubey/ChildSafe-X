"""Teacher-authored offline curriculum for the local school workspace."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import Field, StringConstraints

from app.api.school import StrictModel, current_user, mutation_guard, teacher
from app.services import school_store as store
from app.services.learning_notes import all_notes, validate_lesson

router = APIRouter()
Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Explanation = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Hint = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Lesson(StrictModel):
    topic: Term
    aliases: list[Term] = Field(default_factory=list, max_length=10)
    explanation: Explanation
    hint: Hint


class EditLesson(Lesson):
    expected_revision: int = Field(ge=1)


def publish(body, lesson_id=None, expected_revision=None):
    fields = body.model_dump(exclude={'expected_revision'})
    fields['aliases'] = list(dict.fromkeys(fields['aliases']))
    try:
        validate_lesson(fields)
        return store.save_teacher_lesson(fields, lesson_id=lesson_id, expected_revision=expected_revision)
    except KeyError:
        raise HTTPException(404, 'Lesson not found.')
    except store.LessonConflict as exc:
        raise HTTPException(409, str(exc))
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get('/teacher-lessons')
def list_lessons(response: Response, user=Depends(teacher)):
    response.headers['Cache-Control'] = 'no-store'
    return {'lessons': store.teacher_lessons()}


@router.post('/teacher-lessons', status_code=201, dependencies=[Depends(mutation_guard)])
def add_lesson(body: Lesson, user=Depends(teacher)):
    return publish(body)


@router.put('/teacher-lessons/{lesson_id}', dependencies=[Depends(mutation_guard)])
def edit_lesson(lesson_id: str, body: EditLesson, user=Depends(teacher)):
    return publish(body, lesson_id, body.expected_revision)


@router.delete('/teacher-lessons/{lesson_id}', status_code=204, dependencies=[Depends(mutation_guard)])
def remove_lesson(lesson_id: str, expected_revision: Annotated[int, Query(ge=1)], user=Depends(teacher)):
    try:
        store.delete_teacher_lesson(lesson_id, expected_revision)
    except KeyError:
        raise HTTPException(404, 'Lesson not found.')
    except store.LessonConflict as exc:
        raise HTTPException(409, str(exc))
    return Response(status_code=204)


@router.get('/lesson-topics')
def list_topics(response: Response, user=Depends(current_user)):
    response.headers['Cache-Control'] = 'no-store'
    topics = [{'title': n['title'], 'source': 'Built-in'} for n in all_notes()]
    topics.extend({'title': n['topic'], 'source': 'Teacher'} for n in store.teacher_lessons())
    return {'topics': topics}
