from fastapi.testclient import TestClient
from app.main import app
from app import data_store

client = TestClient(app)

data_store.reset_data()
data_store.clear_action_log()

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

print(response.status_code)
print(response.json())
print(data_store.read_action_log())