
from fastapi.testclient import TestClient
from app.main import app
from app import data_store

client = TestClient(app)

data_store.reset_data()
data_store.clear_action_log()

response = client.post(
    "/tools/escalate_to_coach",
    json={
        "caller_id": "P009",
        "role": "parent",
        "args": {
            "student_id": "ST009",
            "reason": "mentor_change",
            "summary": (
                "Parent asked to change Vivaan's mentor because "
                "the current session timings clash with football practice. "
                "They prefer weekday evenings after 6 PM."
            )
        }
    }
)

print(response.status_code)
print(response.json())
print(data_store.DATA.get("tasks"))
print(data_store.read_action_log())
