"""A read-only, offline comparison of two saved classroom policies."""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field, SecretStr

from app.api.school import StrictModel, mutation_guard, teacher
from app.services import school_store as store
from app.services.school_engine import evaluate


router = APIRouter()


class ComparisonRequest(StrictModel):
    first_policy_id: str = Field(min_length=1, max_length=100)
    second_policy_id: str = Field(min_length=1, max_length=100)
    message: SecretStr


@router.post("/policy-compare", dependencies=[Depends(teacher), Depends(mutation_guard)])
def compare_policies(body: ComparisonRequest, response: Response):
    message = body.message.get_secret_value()
    if not message.strip() or len(message) > 8000:
        raise HTTPException(422, "Enter a question between 1 and 8000 characters.")
    ids = (body.first_policy_id, body.second_policy_id)
    if ids[0] == ids[1]:
        raise HTTPException(422, "Choose two different classroom policies.")

    # One query gives both settings from the same database snapshot.
    with store.connect() as db:
        rows = db.execute(
            "SELECT id, name, age, mode, version FROM policies WHERE id IN (?, ?)", ids
        ).fetchall()
    if len(rows) != 2:
        raise HTTPException(404, "A selected policy was not found. Reopen the comparison.")
    policies = {row["id"]: dict(row) for row in rows}
    results = []
    for policy_id in ids:
        result = evaluate(message, policies[policy_id])
        results.append({field: result[field] for field in (
            "policy", "sanitized_message", "decision", "response", "response_source",
            "privacy_redactions", "detected_categories", "reason_codes"
        )})
    response.headers["Cache-Control"] = "no-store"
    return {"results": results}
