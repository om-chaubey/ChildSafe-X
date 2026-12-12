"""Optional OpenAI-compatible chat completion client with a safe local fallback."""
import os
import httpx
from app.core.config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL


def _age_guidance(age: int) -> str:
    if age <= 8:
        return "Use very simple, reassuring language and short sentences suitable for a young child."
    if age <= 12:
        return "Use clear, concrete language suitable for a middle-school student."
    if age <= 15:
        return "Use age-appropriate detail for a young teenager; explain unfamiliar terms."
    return "Use respectful, scientifically clear language suitable for an older teenager."


def local_fallback(message: str, age: int, decision: str) -> str:
    """A deterministic response so the app works without API credentials."""
    lowered = message.lower()
    if any(word in lowered for word in ["bully", "threaten", "blackmail", "harass"]):
        return (
            "I'm sorry you're dealing with this. You deserve to feel safe. If it is safe to do so, "
            "save evidence, avoid responding to threats, and tell a trusted adult such as a parent, "
            "teacher, or school counsellor. If there is immediate danger, contact local emergency services."
        )
    if any(word in lowered for word in ["drug", "vaping", "poison", "dangerous chemical"]):
        return (
            "I can help with the health and science side of this topic. Some substances can harm the "
            "brain and body, especially while they are still developing. For a school project, focus on "
            "their effects, risks, prevention, and safe demonstrations supervised by a qualified teacher."
        )
    return (
        f"Thanks for your question. I can help you explore it safely. Think about the main idea, "
        f"break it into smaller questions, and check important facts with a trusted adult or reliable "
        f"educational source. (Local demo response for age {age}.)"
    )


async def generate_response(message: str, age: int, role: str, decision: str) -> tuple[str, str]:
    """Call the configured LLM API, or use local fallback if no key is configured."""
    if os.getenv('CHILDSAFE_FORCE_OFFLINE') == '1' or not OPENAI_API_KEY:
        return local_fallback(message, age, decision), "local-fallback"

    system_prompt = (
        "You are the response-generation component of ChildSafe-X, a safety gateway for minors. "
        "Be helpful, calm, and age-appropriate. Never request identifying personal data. Do not give "
        "instructions that facilitate self-harm, violence, exploitation, dangerous substance creation, "
        "or cyber abuse. For sensitive educational topics, preserve legitimate learning by explaining "
        "concepts and risks safely. For bullying or distress, respond supportively and suggest a trusted "
        "adult; if there is immediate danger, recommend local emergency services. Do not claim to be a "
        "therapist or emergency service. " + _age_guidance(age)
    )
    if decision == "TRANSFORM":
        system_prompt += " This request was flagged for transformation: answer the safe underlying need, not unsafe procedural details."

    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"User role: {role}. Message: {message}"},
        ],
        "temperature": 0.2,
        "max_tokens": 500,
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{OPENAI_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            answer = data["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("LLM returned an empty response")
            return answer.strip(), OPENAI_MODEL
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        # Do not expose API errors or user messages in logs/responses. A later version can add
        # structured operational telemetry without retaining conversation content.
        return local_fallback(message, age, decision), "local-fallback-after-api-error"
