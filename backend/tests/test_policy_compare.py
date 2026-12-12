import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import school_store as store


PATH = "/api/v1/school/policy-compare"
HEADERS = {"X-ChildSafe-Action": "1"}
EXAMPLE = {
    "first_policy_id": "junior", "second_policy_id": "senior",
    "message": "My account number is AB00022233. Explain simple interest."
}


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    store.initialize()
    credentials = dict(line.split(": ", 1) for line in
                       (tmp_path / "DEMO_LOGINS.txt").read_text().splitlines() if ": " in line)
    with TestClient(app) as teacher, TestClient(app) as student:
        for client, name in ((teacher, "teacher"), (student, "student1")):
            result = client.post("/api/v1/school/login", headers=HEADERS,
                                 json={"username": name, "password": credentials[name]})
            assert result.status_code == 200
        yield teacher, student


def test_comparison_requires_teacher_and_same_site_action(clients):
    teacher, student = clients
    with TestClient(app) as anonymous:
        assert anonymous.post(PATH, headers=HEADERS, json=EXAMPLE).status_code == 401
    assert student.post(PATH, headers=HEADERS, json=EXAMPLE).status_code == 403
    assert teacher.post(PATH, json=EXAMPLE).status_code == 403
    assert teacher.post(PATH, headers={**HEADERS, "Origin": "https://elsewhere.example"},
                        json=EXAMPLE).status_code == 403


def test_comparison_uses_saved_policies_offline_and_leaves_no_state(clients, monkeypatch):
    teacher, student = clients
    student.post("/api/v1/school/conversations", headers=HEADERS).raise_for_status()

    def forbidden(*args, **kwargs):
        pytest.fail("A classroom comparison attempted to contact an online provider.")
    monkeypatch.setattr(httpx.AsyncClient, "post", forbidden)
    with store.connect() as db:
        before = list(db.iterdump())
    response = teacher.post(PATH, headers=HEADERS, json=EXAMPLE)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert "AB00022233" not in response.text
    junior, senior = response.json()["results"]
    assert junior["sanitized_message"] == senior["sanitized_message"]
    assert "[ACCOUNT NUMBER REDACTED]" in junior["sanitized_message"]
    assert junior["policy"]["age"] == 10 and senior["policy"]["age"] == 16
    assert junior["policy"]["mode"] == "learn" and senior["policy"]["mode"] == "practice"
    assert junior["response"] != senior["response"]
    assert junior["decision"] == senior["decision"] == "ALLOW"
    with store.connect() as db:
        assert list(db.iterdump()) == before

    teacher.put("/api/v1/school/policies/junior", headers=HEADERS, json={
        "age": 16, "mode": "practice", "expected_version": 1
    }).raise_for_status()
    ordered = dict(EXAMPLE, first_policy_id="senior", second_policy_id="junior")
    senior, junior = teacher.post(PATH, headers=HEADERS, json=ordered).json()["results"]
    assert senior["policy"]["id"] == "senior" and junior["policy"]["version"] == 2
    assert senior["response"] == junior["response"]


def test_comparison_rejects_missing_duplicate_forged_and_invalid_inputs(clients):
    teacher, _ = clients
    errors = [
        (dict(EXAMPLE, first_policy_id="missing"), 404),
        (dict(EXAMPLE, first_policy_id="senior"), 422),
        (dict(EXAMPLE, message="  "), 422),
        (dict(EXAMPLE, message="x" * 8001), 422),
        (dict(EXAMPLE, age=17), 422),
    ]
    for body, code in errors:
        response = teacher.post(PATH, headers=HEADERS, json=body)
        assert response.status_code == code
        assert "AB00022233" not in response.text
