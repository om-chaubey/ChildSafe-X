"""Request and response models for the safety gateway."""
from typing import Literal
from pydantic import BaseModel, Field


class SafetyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000, description="The message to evaluate")
    age: int = Field(ge=5, le=17, description="Age of the child or teen (5–17)")
    role: Literal["child", "student", "parent", "teacher"] = "child"


class SafetyResponse(BaseModel):
    decision: Literal["ALLOW", "TRANSFORM", "BLOCK"]
    response: str
    risk_scores: dict[str, float]
    reason_codes: list[str]
    privacy_redactions: int
    model_used: str
    sanitized_message: str = ""
    disclaimer: str = "ChildSafe-X v0.4 is an educational prototype with limited rule coverage."
