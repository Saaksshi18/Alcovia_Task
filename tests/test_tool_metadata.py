
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_get_tools_returns_all_eight_tools():
    response = client.get("/tools")

    assert response.status_code == 200

    body = response.json()

    assert "tools" in body
    assert len(body["tools"]) == 8


def test_tool_metadata_contains_required_fields():
    response = client.get("/tools")

    for tool in response.json()["tools"]:
        assert "name" in tool
        assert "description" in tool
        assert "input_schema" in tool


def test_get_roadmap_schema():
    response = client.get("/tools")

    tools = {
        tool["name"]: tool
        for tool in response.json()["tools"]
    }

    roadmap_schema = tools["get_roadmap"]["input_schema"]

    assert roadmap_schema["required"] == ["student_id"]
    assert roadmap_schema["properties"]["student_id"]["type"] == "string"


def test_missing_caller_id_returns_standard_error():
    response = client.post(
        "/tools/list_students",
        json={
            "role": "parent",
            "args": {}
        }
    )

    assert response.status_code == 400
    body = response.json()

    assert body["ok"] is False
    assert body["error"]["code"] == "invalid_request"


def test_invalid_role_returns_standard_error():
    response = client.post(
        "/tools/list_students",
        json={
            "caller_id": "P007",
            "role": "admin",
            "args": {}
        }
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_extra_request_field_returns_standard_error():
    response = client.post(
        "/tools/list_students",
        json={
            "caller_id": "P007",
            "role": "parent",
            "args": {},
            "unexpected": "value"
        }
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_malformed_json_returns_standard_error():
    response = client.post(
        "/tools/list_students",
        content='{"caller_id": "P007",',
        headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
