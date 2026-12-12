"""HTTP endpoints for ChildSafe-X."""
from fastapi import APIRouter
from app.schemas.safety import SafetyRequest, SafetyResponse
from app.services.privacy import redact_personal_data
from app.services.risk_engine import analyze_risk
from app.services.policy_engine import decide
from app.services.llm_service import generate_response, local_fallback
from app.services.response_auditor import audit_response

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ChildSafe-X", "version": "1.3.0"}


@router.post("/safety/check", response_model=SafetyResponse)
async def safety_check(request: SafetyRequest) -> SafetyResponse:
    return await check_message(request)


async def check_message(request: SafetyRequest, *, offline: bool = False) -> SafetyResponse:
    redacted_message, redaction_count = redact_personal_data(request.message)
    risks = analyze_risk(redacted_message, request.age, request.role)
    policy = decide(risks, request.age, request.role)

    if policy.decision == "BLOCK":
        answer = policy.safe_alternative or "I can't help with that request, but I can offer a safe educational alternative."
        model_used = "policy-safe-alternative"
    elif policy.safe_alternative:
        # Use a deterministic intervention for high-priority safety/privacy signals.
        answer = policy.safe_alternative
        model_used = "policy-intervention"
    elif offline:
        answer = local_fallback(redacted_message, request.age, policy.decision)
        model_used = "local-fallback"
    else:
        answer, model_used = await generate_response(redacted_message, request.age, request.role, policy.decision)

    passed, audit_reasons = audit_response(answer)
    if not passed:
        answer = (
            "I want to keep this conversation safe and private. I can't provide that specific response, "
            "but I can help with a safer, general explanation. Please avoid sharing identifying details."
        )
        policy.decision = "TRANSFORM"
        policy.reason_codes = list(dict.fromkeys(policy.reason_codes + audit_reasons))
        model_used = "response-audit-fallback"

    if redaction_count:
        policy.reason_codes = list(dict.fromkeys(policy.reason_codes + ["P04_INPUT_PERSONAL_DATA_REDACTED"]))

    return SafetyResponse(
        decision=policy.decision,
        response=answer,
        risk_scores=risks,
        reason_codes=policy.reason_codes,
        privacy_redactions=redaction_count,
        model_used=model_used,
        sanitized_message=redacted_message,
    )
