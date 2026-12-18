
import pytest
from app import data_store


def setup_function():
    """Start every test with clean original data and an empty action log."""
    data_store.clear_action_log()
    data_store.reset_data()


def teardown_function():
    """Clean up after every test."""
    data_store.clear_action_log()
    data_store.reset_data()


def test_reschedule_survives_replay():
    """A rescheduled session should retain its new date after replay."""

    action = {
        "action": "reschedule_session",
        "session_id": "S005",
        "student_id": "ST014",
        "old_datetime": "2026-12-29T16:30:00+05:30",
        "new_datetime": "2026-12-28T17:30:00+05:30",
        "action_date": "2026-12-21T10:00:00+05:30"
    }

    data_store.append_action_log(action)

    data_store.replay_action_log()

    session = next(
        s for s in data_store.DATA["sessions"]
        if s["session_id"] == "S005"
    )

    assert session["start"] == "2026-12-28T17:30:00+05:30"


def test_escalation_survives_replay():
    """An escalated task should be restored after replay."""

    action = {
        "action": "escalate_to_coach",
        "task_id": "T-0001",
        "student_id": "ST009",
        "coach_id": "C001",
        "reason": "mentor_change",
        "summary": "Student requested a mentor change.",
        "caller_id": "P009",
        "caller_role": "parent",
        "action_date": "2026-12-21T10:00:00+05:30"
    }

    data_store.append_action_log(action)

    data_store.replay_action_log()

    tasks = data_store.DATA.get("tasks", [])

    assert len(tasks) == 1
    assert tasks[0]["task_id"] == "T-0001"
    assert tasks[0]["student_id"] == "ST009"
    assert tasks[0]["coach_id"] == "C001"


def test_feedback_survives_replay():
    """Logged feedback should be restored after replay."""

    action = {
        "action": "log_feedback",
        "feedback_id": "F-0001",
        "student_id": "ST010",
        "text": "The mentoring session was helpful.",
        "caller_id": "ST010",
        "caller_role": "teen",
        "action_date": "2026-12-21T10:00:00+05:30"
    }

    data_store.append_action_log(action)

    data_store.replay_action_log()

    feedback = data_store.DATA.get("feedback", [])

    assert len(feedback) == 1
    assert feedback[0]["feedback_id"] == "F-0001"
    assert feedback[0]["student_id"] == "ST010"
    assert feedback[0]["text"] == "The mentoring session was helpful."


def test_replay_does_not_duplicate_tasks_or_feedback():
    """Replaying the same action log twice should not create duplicates."""

    actions = [
        {
            "action": "escalate_to_coach",
            "task_id": "T-0001",
            "student_id": "ST009",
            "coach_id": "C001",
            "reason": "mentor_change",
            "summary": "Mentor change requested.",
            "caller_id": "P009",
            "caller_role": "parent",
            "action_date": "2026-12-21T10:00:00+05:30"
        },
        {
            "action": "log_feedback",
            "feedback_id": "F-0001",
            "student_id": "ST010",
            "text": "Good session.",
            "caller_id": "ST010",
            "caller_role": "teen",
            "action_date": "2026-12-21T10:00:00+05:30"
        }
    ]

    for action in actions:
        data_store.append_action_log(action)

    data_store.replay_action_log()
    data_store.replay_action_log()

    assert len(data_store.DATA.get("tasks", [])) == 1
    assert len(data_store.DATA.get("feedback", [])) == 1


def test_latest_reschedule_wins_after_replay():
    """When a session is rescheduled multiple times, the latest action wins."""

    actions = [
        {
            "action": "reschedule_session",
            "session_id": "S005",
            "student_id": "ST014",
            "old_datetime": "2026-12-29T16:30:00+05:30",
            "new_datetime": "2026-12-28T17:30:00+05:30",
            "action_date": "2026-12-21T10:00:00+05:30"
        },
        {
            "action": "reschedule_session",
            "session_id": "S005",
            "student_id": "ST014",
            "old_datetime": "2026-12-28T17:30:00+05:30",
            "new_datetime": "2026-12-27T15:00:00+05:30",
            "action_date": "2026-12-21T10:00:00+05:30"
        }
    ]

    for action in actions:
        data_store.append_action_log(action)

    data_store.replay_action_log()

    session = next(
        s for s in data_store.DATA["sessions"]
        if s["session_id"] == "S005"
    )

    assert session["start"] == "2026-12-27T15:00:00+05:30"
