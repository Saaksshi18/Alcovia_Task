
from fastapi.testclient import TestClient
from app.main import app
from app import data_store

client = TestClient(app)


def test_reset_returns_success():
    response = client.post("/reset")

    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_reset_clears_action_log():
    data_store.append_action_log({
        "action": "test_action",
        "student_id": "ST001"
    })

    assert len(data_store.read_action_log()) == 1

    response = client.post("/reset")

    assert response.json()["ok"] is True
    assert data_store.read_action_log() == []

def test_reset_restores_original_data():
    original_students = data_store.load_json("students")

    data_store.DATA["students"][0]["name"] = "Modified Name"
    data_store.DATA.setdefault("feedback", []).append({
        "feedback_id": "F-TEST"
    })

    response = client.post("/reset")

    assert response.json()["ok"] is True
    assert data_store.DATA["students"] == original_students
    assert "feedback" not in data_store.DATA