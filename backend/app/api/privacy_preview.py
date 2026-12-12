"""Read-only simulation of a draft against the student's current conversation."""
import json
import time
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field, SecretStr
from app.api.school import StrictModel, mutation_guard, student
from app.services import school_store as store
from app.services.school_engine import evaluate

router = APIRouter()


class Draft(StrictModel):
    message: SecretStr
    conversation_id: str = Field(min_length=10, max_length=100)


@router.post('/privacy-preview', dependencies=[Depends(mutation_guard)])
def preview(body: Draft, response: Response, user=Depends(student)):
    message = body.message.get_secret_value()
    if not message.strip() or len(message) > 8000:
        raise HTTPException(422, 'Enter a draft between 1 and 8000 characters.')
    # A single read gives the policy and ledger from the same database snapshot.
    with store.connect() as db:
        snapshot = db.execute(
            """SELECT p.*, c.policy_version AS last_version, c.categories
               FROM conversations c JOIN users u ON u.username = c.username
               JOIN policies p ON p.id = u.policy_id
               WHERE c.id = ? AND c.username = ? AND c.expires > ?""",
            (body.conversation_id, user['username'], time.time()),
        ).fetchone()
    if snapshot is None:
        raise HTTPException(404, 'Session unavailable. Start a new session.')
    policy = dict(snapshot)
    previous = json.loads(policy['categories']) if policy['version'] == policy['last_version'] else []
    simulated = evaluate(message, policy, previous)
    response.headers['Cache-Control'] = 'no-store'
    return {
        'masked_draft': simulated['sanitized_message'],
        'redactions': simulated['privacy_redactions'],
        'categories': simulated['detected_categories'],
        'prospective_warning': simulated['privacy_warning'],
    }
