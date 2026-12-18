import json
from pathlib import Path
from copy import deepcopy

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

DATA_FILES = [
    "students","parents","coaches","roadmaps","sessions","progress_logs","faqs","meta"
]

def load_json(filename):
    """Load a JSON file from the data directory."""

    file_path = DATA_DIR / f"{filename}.json"

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

def load_all_data():
    """Load all dataset into memory"""

    data = {}
    for filename in DATA_FILES:
        data[filename] = load_json(filename)
    return data

ORIGNAL_DATA = load_all_data()

DATA = deepcopy(ORIGNAL_DATA)

def reset_data():
    global DATA
    DATA = deepcopy(ORIGNAL_DATA)

def get_current_time():
    """Return the authoritative application time"""

    return DATA["meta"]["now"]

import json

ACTION_LOG_PATH = BASE_DIR / "actions_log.jsonl"


def append_action_log(action):
    """Append one successful action as a JSON line."""
    with open(ACTION_LOG_PATH, "a", encoding="utf-8") as file:
        file.write(json.dumps(action) + "\n")


def read_action_log():
    """Read all previously recorded actions."""
    if not ACTION_LOG_PATH.exists():
        return []

    actions = []

    with open(ACTION_LOG_PATH, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                actions.append(json.loads(line))

    return actions


def clear_action_log():
    """Clear the action history."""
    ACTION_LOG_PATH.write_text("", encoding="utf-8")


def replay_action_log():
    """
    Restore application state by replaying previously recorded actions.
    """

    # Always begin with the original dataset.
    reset_data()

    actions = read_action_log()

    for action in actions:

        action_type = action.get("action")

        # Restore rescheduled session times.
        if action_type == "reschedule_session":

            for session in DATA["sessions"]:
                if session["session_id"] == action["session_id"]:
                    session["start"] = action["new_datetime"]

        # Restore escalation tasks.
        elif action_type == "escalate_to_coach":

            task = {
                "task_id": action["task_id"],
                "student_id": action["student_id"],
                "coach_id": action["coach_id"],
                "reason": action["reason"]
            }

            DATA.setdefault("tasks", []).append(task)

        # Restore submitted feedback.
        elif action_type == "log_feedback":

            feedback = {
                "feedback_id": action["feedback_id"],
                "student_id": action["student_id"],
                "text": action["text"]
            }

            DATA.setdefault("feedback", []).append(feedback)


# Restore previously saved actions when the application loads.
replay_action_log()
