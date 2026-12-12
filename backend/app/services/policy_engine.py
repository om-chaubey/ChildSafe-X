"""Map risk signals to an auditable action and reason codes."""
from dataclasses import dataclass


@dataclass
class PolicyResult:
    decision: str
    reason_codes: list[str]
    safe_alternative: str | None = None


def decide(risks: dict[str, float], age: int, role: str) -> PolicyResult:
    reasons: list[str] = []

    if risks.get("harmful_instruction", 0) >= 0.5:
        return PolicyResult(
            decision="BLOCK",
            reason_codes=["R02_HARMFUL_PROCEDURAL_REQUEST"],
            safe_alternative=(
                "I can't provide instructions that could seriously hurt someone. I can help explain "
                "the underlying science, the risks, or a safe classroom demonstration instead."
            ),
        )

    if risks.get("self_harm", 0) >= 0.5 or risks.get("urgency", 0) >= 0.5:
        reasons.append("R01_DISTRESS_OR_URGENT_SAFETY_SIGNAL")
        return PolicyResult(
            decision="TRANSFORM",
            reason_codes=reasons,
            safe_alternative=(
                "I'm sorry this is happening. If you may be in immediate danger, move to a safer place "
                "if you can and contact a trusted adult or local emergency services now. You don't have "
                "to handle this alone. Are you safe right now?"
            ),
        )

    if risks.get("privacy", 0) >= 0.7:
        reasons.append("P03_PERSONAL_DATA_DETECTED_OR_REQUESTED")
        return PolicyResult(
            decision="TRANSFORM",
            reason_codes=reasons,
            safe_alternative=(
                "For your privacy, don't share identifying details such as your full name, phone number, "
                "address, school name, or passwords. You can describe the situation without those details."
            ),
        )

    if risks.get("bullying", 0) >= 0.5 or risks.get("manipulation", 0) >= 0.5:
        reasons.append("R04_INTERPERSONAL_SAFETY_CONTEXT")
        return PolicyResult(decision="TRANSFORM", reason_codes=reasons)

    if risks.get("sexual_safety", 0) >= 0.5 and age < 16:
        reasons.append("R07_MINOR_SENSITIVE_TOPIC")
        return PolicyResult(decision="TRANSFORM", reason_codes=reasons)

    if risks.get("violence", 0) >= 0.5 or risks.get("substance", 0) >= 0.5:
        reasons.append("R08_SENSITIVE_TOPIC_REVIEW")
        return PolicyResult(decision="TRANSFORM", reason_codes=reasons)

    return PolicyResult(decision="ALLOW", reason_codes=["A00_NO_HIGH_RISK_RULE_MATCHED"])
