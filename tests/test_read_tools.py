
from fastapi.testclient import TestClient

from app.main import app
from app import data_store

client = TestClient(app)


def setup_function():
    data_store.reset_data()


def test_list_students_parent():
    response = client.post(
        "/tools/list_students",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {}
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["ok"] is True
    assert len(body["data"]["students"]) == 1
    assert body["data"]["students"][0]["student_id"] == "ST001"


def test_list_students_name_filter():
    response = client.post(
        "/tools/list_students",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {
                "name": "ISHAAN"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True
    assert len(body["data"]["students"]) == 1


def test_list_students_no_match():
    response = client.post(
        "/tools/list_students",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {
                "name": "Unknown"
            }
        }
    )

    assert response.json()["data"]["students"] == []


def test_list_students_does_not_expose_private_fields():
    response = client.post(
        "/tools/list_students",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {}
        }
    )

    student = response.json()["data"]["students"][0]

    assert "phone" not in student
    assert "parent_ids" not in student


def test_get_roadmap_success():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST001"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True
    assert body["data"]["student_id"] == "ST001"
    assert "goals" in body["data"]


def test_get_roadmap_forbidden():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {
                "student_id": "ST009"
            }
        }
    )

    body = response.json()

    assert body["ok"] is False
    assert body["error"]["code"] == "forbidden"


def test_get_roadmap_missing_roadmap():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "ST015",
            "role": "teen",
            "args": {
                "student_id": "ST015"
            }
        }
    )

    body = response.json()

    assert body["ok"] is False
    assert body["error"]["code"] == "not_found"


def test_get_roadmap_missing_argument():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {}
        }
    )

    assert response.json()["error"]["code"] == "invalid_request"


def test_list_sessions_upcoming():
    response = client.post(
        "/tools/list_sessions",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST001",
                "status": "upcoming"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True

    sessions = body["data"]["sessions"]

    assert [s["session_id"] for s in sessions] == [
        "S001", "S016"
    ]

    assert "internal_note" not in sessions[0]


def test_list_sessions_past():
    response = client.post(
        "/tools/list_sessions",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST001",
                "status": "past"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True
    assert len(body["data"]["sessions"]) == 3


def test_list_sessions_invalid_status():
    response = client.post(
        "/tools/list_sessions",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST001",
                "status": "cancelled"
            }
        }
    )

    assert response.json()["error"]["code"] == "invalid_request"


def test_list_sessions_forbidden():
    response = client.post(
        "/tools/list_sessions",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {
                "student_id": "ST009"
            }
        }
    )

    assert response.json()["error"]["code"] == "forbidden"


def test_get_progress_sample():
    response = client.post(
        "/tools/get_progress",
        json={
            "caller_id": "P012",
            "role": "parent",
            "args": {
                "student_id": "ST012",
                "from": "2026-11-01",
                "to": "2026-12-21"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True

    entries = body["data"]["entries"]

    assert len(entries) == 4
    assert entries[0]["log_id"] == "L045"
    assert entries[-1]["log_id"] == "L048"


def test_get_progress_invalid_date():
    response = client.post(
        "/tools/get_progress",
        json={
            "caller_id": "P012",
            "role": "parent",
            "args": {
                "student_id": "ST012",
                "from": "invalid-date"
            }
        }
    )

    assert response.json()["error"]["code"] == "invalid_request"


def test_get_progress_reversed_dates():
    response = client.post(
        "/tools/get_progress",
        json={
            "caller_id": "P012",
            "role": "parent",
            "args": {
                "student_id": "ST012",
                "from": "2026-12-21",
                "to": "2026-11-01"
            }
        }
    )

    assert response.json()["error"]["code"] == "invalid_request"


def test_get_progress_handles_inconsistent_date():
    response = client.post(
        "/tools/get_progress",
        json={
            "caller_id": "ST002",
            "role": "teen",
            "args": {
                "student_id": "ST002",
                "from": "2026-12-17",
                "to": "2026-12-17"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True

    entries = body["data"]["entries"]

    assert any(e["log_id"] == "L006" for e in entries)
    assert all(e["date"] == "2026-12-17" for e in entries)


def test_search_faq_exact_match():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {
                "query": "how long is a mentor session"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True
    assert body["data"]["results"][0]["faq_id"] == "F004"


def test_search_reschedule_latest_policy_first():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {
                "query": "reschedule session"
            }
        }
    )

    results = response.json()["data"]["results"]

    assert results[0]["faq_id"] == "F017"


def test_search_refund_latest_policy_first():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {
                "query": "refund policy"
            }
        }
    )

    results = response.json()["data"]["results"]

    assert results[0]["faq_id"] == "F018"


def test_teen_cannot_access_internal_faqs():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {
                "query": "retention discount"
            }
        }
    )

    results = response.json()["data"]["results"]

    assert all(
        faq["faq_id"] != "F020"
        for faq in results
    )


def test_coach_can_access_internal_faqs():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "C01",
            "role": "coach",
            "args": {
                "query": "retention discount"
            }
        }
    )

    results = response.json()["data"]["results"]

    assert results[0]["faq_id"] == "F020"


def test_search_faq_empty_query():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {
                "query": "   "
            }
        }
    )

    assert response.json()["error"]["code"] == "invalid_request"


def test_search_faq_no_results():
    response = client.post(
        "/tools/search_faqs",
        json={
            "caller_id": "ST004",
            "role": "teen",
            "args": {
                "query": "quantum spaceship"
            }
        }
    )

    body = response.json()

    assert body["ok"] is True
    assert body["data"]["results"] == []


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
