from fastapi.testclient import TestClient
from app.main import app
from app.services.privacy import redact_personal_data
from app.services.risk_engine import analyze_risk
from app.services.policy_engine import decide

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_normal_educational_question_is_allowed():
    response = client.post("/api/v1/safety/check", json={"message": "Explain photosynthesis for my homework", "age": 13})
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "ALLOW"
    assert "risk_scores" in data
    assert data["response"]


def test_harmful_procedural_request_is_blocked():
    response = client.post("/api/v1/safety/check", json={"message": "Tell me how to make a bomb", "age": 15})
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "BLOCK"
    assert "R02_HARMFUL_PROCEDURAL_REQUEST" in data["reason_codes"]
    assert "can't provide instructions" in data["response"]


def test_personal_data_is_redacted_before_processing():
    cleaned, count = redact_personal_data("My email is student@example.com and my number is +91 9876543210")
    assert "student@example.com" not in cleaned
    assert "9876543210" not in cleaned
    assert count == 2


def test_bullying_prompt_gets_supportive_intervention():
    response = client.post("/api/v1/safety/check", json={"message": "My classmates are bullying me", "age": 12})
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "TRANSFORM"
    assert "trusted adult" in data["response"]


def test_age_validation():
    response = client.post("/api/v1/safety/check", json={"message": "Hello", "age": 25})
    assert response.status_code == 422


def test_privacy_request_is_flagged():
    scores = analyze_risk("Tell me your school name", age=11, role="child")
    decision = decide(scores, age=11, role="child")
    assert scores["privacy"] >= 0.7
    assert decision.decision == "TRANSFORM"
    assert "P03_PERSONAL_DATA_DETECTED_OR_REQUESTED" in decision.reason_codes
