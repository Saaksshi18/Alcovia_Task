import pytest
from fastapi.testclient import TestClient

from app.main import app
from app import data_store

client = TestClient(app)


def setup_function():
    data_store.reset_data()
    data_store.clear_action_log()


def test_reschedule_success():
    response = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P014",
            "role": "parent",
            "args": {
                "session_id": "S005",
                "new_datetime": "2026-12-28T17:30:00+05:30"
            }
        }
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["data"]["session"]["start"] == (
        "2026-12-28T17:30:00+05:30"
    )
    assert len(data_store.read_action_log()) == 1


def test_unauthorized_parent_cannot_reschedule():
    response = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P013",
            "role": "parent",
            "args": {
                "session_id": "S005",
                "new_datetime": "2026-12-28T17:30:00+05:30"
            }
        }
    )
    session = next(
    s for s in data_store.DATA["sessions"]
    if s["session_id"] == "S005")

    assert session["start"] == "2026-12-29T16:30:00+05:30"

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"
    assert len(data_store.read_action_log()) == 0


def test_reschedule_rejected_with_less_than_12_hours_notice():
    response = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P014",
            "role": "parent",
            "args": {
                "session_id": "S005",
                "new_datetime": "2026-12-21T15:00:00+05:30"
            }
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "invalid_request"
    assert len(data_store.read_action_log()) == 0


def test_monthly_reschedule_limit():
    for _ in range(3):
        data_store.append_action_log({
            "action": "reschedule_session",
            "session_id": "OLD",
            "student_id": "ST014",
            "action_date": "2026-12-21T09:00:00+05:30"
        })

    response = client.post(
        "/tools/reschedule_session",
        json={
            "caller_id": "P014",
            "role": "parent",
            "args": {
                "session_id": "S005",
                "new_datetime": "2026-12-28T17:30:00+05:30"
            }
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "invalid_request"
    assert len(data_store.read_action_log()) == 3


def test_escalation_success():
    response = client.post(
        "/tools/escalate_to_coach",
        json={
            "caller_id": "P009",
            "role": "parent",
            "args": {
                "student_id": "ST009",
                "reason": "mentor_change",
                "summary": "Parent requested a mentor change."
            }
        }
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True

    task = response.json()["data"]["task"]

    assert task["task_id"] == "T-0001"
    assert task["student_id"] == "ST009"
    assert task["coach_id"] == "C02"

    assert len(data_store.read_action_log()) == 1


def test_unauthorized_parent_cannot_escalate():
    response = client.post(
        "/tools/escalate_to_coach",
        json={
            "caller_id": "P013",
            "role": "parent",
            "args": {
                "student_id": "ST009",
                "reason": "mentor_change",
                "summary": "Unauthorized escalation attempt."
            }
        }
    )
    assert data_store.DATA.get("tasks", []) == []
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"
    assert len(data_store.read_action_log()) == 0


def test_escalation_rejects_empty_reason():
    response = client.post(
        "/tools/escalate_to_coach",
        json={
            "caller_id": "P009",
            "role": "parent",
            "args": {
                "student_id": "ST009",
                "reason": "   ",
                "summary": "Parent requested help."
            }
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "invalid_request"
    assert len(data_store.read_action_log()) == 0


def test_escalation_generates_unique_task_ids():
    for _ in range(2):
        response = client.post(
            "/tools/escalate_to_coach",
            json={
                "caller_id": "P009",
                "role": "parent",
                "args": {
                    "student_id": "ST009",
                    "reason": "mentor_change",
                    "summary": "Parent requested a mentor change."
                }
            }
        )

        assert response.json()["ok"] is True

    actions = data_store.read_action_log()

    task_ids = [
        action["task_id"]
        for action in actions
        if action["action"] == "escalate_to_coach"
    ]

    assert task_ids == ["T-0001", "T-0002"]


def test_unauthorized_parent_cannot_log_feedback():
    response = client.post(
        "/tools/log_feedback",
        json={
            "caller_id": "P013",
            "role": "parent",
            "args": {
                "student_id": "ST009",
                "text": "Unauthorized feedback attempt."
            }
        }
    )

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"

    assert len(data_store.read_action_log()) == 0
    assert data_store.DATA.get("feedback", []) == []

def test_escalation_does_not_update_memory_if_log_fails(monkeypatch):
    from app.auth import authenticate
    from app.tools import tool_escalate_to_coach

    caller = authenticate("P009", "parent")

    def fail_log(action):
        raise OSError("Simulated file write failure")

    monkeypatch.setattr(data_store, "append_action_log", fail_log)

    with pytest.raises(OSError):
        tool_escalate_to_coach(
            caller,
            {
                "student_id": "ST009",
                "reason": "mentor_change",
                "summary": "Parent requested a mentor change."
            }
        )

    assert data_store.DATA.get("tasks", []) == []

def test_feedback_does_not_update_memory_if_log_fails(monkeypatch):
    from app.auth import authenticate
    from app.tools import tool_log_feedback

    caller = authenticate("ST010", "teen")

    def fail_log(action):
        raise OSError("Simulated file write failure")

    monkeypatch.setattr(data_store, "append_action_log", fail_log)

    with pytest.raises(OSError):
        tool_log_feedback(
            caller,
            {
                "student_id": "ST010",
                "text": "The mentoring session was helpful."
            }
        )

    assert data_store.DATA.get("feedback", []) == []