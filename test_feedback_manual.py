
from fastapi.testclient import TestClient
from app.main import app
from app import data_store

client = TestClient(app)

data_store.reset_data()
data_store.clear_action_log()

response = client.post(
    "/tools/log_feedback",
    json={
        "caller_id": "P010",
        "role": "parent",
        "args": {
            "student_id": "ST010",
            "text": "The mentoring sessions have been helpful. We would appreciate more practice exercises."
        }
    }
)

print(response.status_code)
print(response.json())
print(data_store.DATA.get("feedback"))
print(data_store.read_action_log())
