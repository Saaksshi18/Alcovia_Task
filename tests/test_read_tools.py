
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
