
from app import data_store
from app.auth import (
    authenticate,
    can_access_student,
    get_accessible_students,
    AuthError
)
from datetime import date
from app.utils import parse_datetime, get_app_now, parse_progress_date
import re


def tool_search_faqs(caller, args):
    """Search FAQs while respecting audience restrictions."""

    validate_args(
        args,
        required_fields=["query"]
    )

    query = args["query"]

    if not isinstance(query, str) or not query.strip():
        raise AuthError(
            "invalid_request",
            "A non-empty search query is required."
        )

    # Words that add little meaning to a search
    stop_words = {
        "a", "an", "the", "is", "are", "am",
        "how", "what", "when", "where", "why",
        "do", "does", "can", "i", "my", "me",
        "to", "of", "for", "in", "on", "and",
        "it", "be", "with"
    }

    def tokenize(text):
        words = re.findall(r"[a-z0-9]+", text.casefold())
        return set(words) - stop_words

    query_tokens = tokenize(query)

    if not query_tokens:
        raise AuthError(
            "invalid_request",
            "Please provide a meaningful search query."
        )

    normalized_query = " ".join(query.casefold().split())

    matches = []

    for faq in data_store.DATA["faqs"]:

        # Internal FAQs are available to coaches only
        if (
            faq["audience"] == "internal"
            and caller["role"] != "coach"
        ):
            continue

        question_tokens = tokenize(faq["question"])
        answer_tokens = tokenize(faq["answer"])

        # Give question matches greater importance
        question_matches = len(query_tokens & question_tokens)
        answer_matches = len(query_tokens & answer_tokens)

        score = (question_matches * 3) + answer_matches

        if score == 0:
            continue

        # Boost exact or near-exact question matches
        normalized_question = " ".join(
            faq["question"].casefold().split()
        )

        if normalized_query in normalized_question:
            score += 10

        matches.append({
            "score": score,
            "faq": faq
        })

    # Rank by relevance first, then newest FAQ first
    matches.sort(
    key=lambda item: (
        item["score"],
        item["faq"]["updated_at"],
        item["faq"]["faq_id"]
    ),
    reverse=True
)
    results = []

    for item in matches:
        faq = item["faq"]

        results.append({
            "faq_id": faq["faq_id"],
            "question": faq["question"],
            "answer": faq["answer"],
            "updated_at": faq["updated_at"]
        })

    return {
        "results": results
    }

def tool_list_sessions(caller, args):
    """Retrieve a student's sessions."""

    validate_args(
        args,
        required_fields=["student_id"],
        optional_fields=["status"]
    )

    student_id = args["student_id"]

    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError(
            "invalid_request",
            "student_id must be a non-empty string."
        )

    student_id = student_id.strip()

    status_filter = args.get("status")

    if status_filter not in (None, "upcoming", "past"):
        raise AuthError(
            "invalid_request",
            "Status must be upcoming, past, or omitted."
        )

    allowed = can_access_student(caller, student_id)

    if not allowed:
        raise AuthError(
            "forbidden",
            "You are not authorized to access this student."
        )

    now = get_app_now()

    # Remove identical duplicate records.
    unique_sessions = {}

    for session in data_store.DATA["sessions"]:
        sid = session["session_id"]

        if sid not in unique_sessions:
            unique_sessions[sid] = session
        elif unique_sessions[sid] != session:
            raise AuthError(
                "invalid_request",
                f"Conflicting records found for session {sid}."
            )

    sessions = [
        session for session in unique_sessions.values()
        if session["student_id"] == student_id
    ]

    if status_filter == "upcoming":
        sessions = [
            s for s in sessions
            if (
                parse_datetime(s["start"]) > now
                and s["status"] == "scheduled"
            )
        ]

    elif status_filter == "past":
        sessions = [
            s for s in sessions
            if parse_datetime(s["start"]) <= now
        ]

    # Earliest session first
    sessions.sort(
        key=lambda s: parse_datetime(s["start"])
    )

    result = []

    for session in sessions:
        result.append({
            "session_id": session["session_id"],
            "student_id": session["student_id"],
            "type": session["type"],
            "mentor_name": session["mentor_name"],
            "start": session["start"],
            "duration_min": session["duration_min"],
            "status": session["status"],
            "summary": session["summary_for_family"] or None
        })

    return {
        "sessions": result
    }

def validate_args(args, required_fields, optional_fields=None):
    """Validate required and unexpected tool arguments."""

    if not isinstance(args, dict):
        raise AuthError(
            "invalid_request",
            "Tool arguments must be a JSON object."
        )

    optional_fields = optional_fields or []

    missing = [
        field for field in required_fields
        if field not in args
    ]

    if missing:
        raise AuthError(
            "invalid_request",
            f"Missing required argument: {', '.join(missing)}."
        )

    allowed = set(required_fields + optional_fields)
    unexpected = set(args.keys()) - allowed

    if unexpected:
        raise AuthError(
            "invalid_request",
            f"Unexpected arguments: {', '.join(sorted(unexpected))}."
        )


def tool_list_students(caller, args):
    """
    Return students accessible to the authenticated caller.
    Optional argument: name.
    """

    validate_args(
        args,
        required_fields=[],
        optional_fields=["name"]
    )

    name = args.get("name")

    if name is not None and not isinstance(name, str):
        raise AuthError(
            "invalid_request",
            "Name must be a string."
        )

    students = get_accessible_students(caller)

    # Case-insensitive name search
    if name and name.strip():
        search_name = name.strip().casefold()

        students = [
            student for student in students
            if search_name in student["name"].strip().casefold()
        ]

    # Return only permitted fields
    result = [
        {
            "student_id": student["student_id"],
            "name": student["name"].strip().title(),
            "grade": student["grade"],
            "coach_id": student["coach_id"],
            "status": student["status"]
        }
        for student in students
    ]

    return {
        "students": result
    }


def tool_get_progress(caller, args):
    """Retrieve student progress within an optional date range."""

    validate_args(
        args,
        required_fields=["student_id"],
        optional_fields=["from", "to"]
    )

    student_id = args["student_id"]

    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError(
            "invalid_request",
            "student_id must be a non-empty string."
        )

    student_id = student_id.strip()

    # Validate access
    allowed = can_access_student(caller, student_id)

    if not allowed:
        raise AuthError(
            "forbidden",
            "You are not authorized to access this student."
        )

    # Validate optional date filters
    try:
        from_date = (
            date.fromisoformat(args["from"])
            if args.get("from") else None
        )

        to_date = (
            date.fromisoformat(args["to"])
            if args.get("to") else None
        )

    except (ValueError, TypeError):
        raise AuthError(
            "invalid_request",
            "Dates must use YYYY-MM-DD format."
        )

    if from_date and to_date and from_date > to_date:
        raise AuthError(
            "invalid_request",
            "'from' date cannot be later than 'to' date."
        )

    entries = []

    for log in data_store.DATA["progress_logs"]:

        if log["student_id"].strip().upper() != student_id.upper():
            continue

        log_date = parse_progress_date(log["date"])

        if from_date and log_date < from_date:
            continue

        if to_date and log_date > to_date:
            continue

        entries.append({
            "log_id": log["log_id"],
            "student_id": log["student_id"],
            "date": log_date.isoformat(),
            "text": log["text"]
        })

    entries.sort(
        key=lambda entry: entry["date"]
    )

    return {
        "entries": entries
    }


def tool_get_roadmap(caller, args):
    """
    Retrieve the roadmap for an authorized student.
    """

    validate_args(
        args,
        required_fields=["student_id"]
    )

    student_id = args["student_id"]

    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError(
            "invalid_request",
            "student_id must be a non-empty string."
        )

    student_id = student_id.strip()

    # Check existence and authorization
    allowed = can_access_student(caller, student_id)

    if not allowed:
        raise AuthError(
            "forbidden",
            "You are not authorized to access this student."
        )

    # Retrieve the student's roadmap
    roadmap = next(
        (
            item for item in data_store.DATA["roadmaps"]
            if item["student_id"] == student_id
        ),
        None
    )

    if roadmap is None:
        raise AuthError(
            "not_found",
            "Roadmap not found for this student."
        )

    return roadmap


def tool_reschedule_session(caller, args):
    """Reschedule an upcoming session after authorization and policy checks."""
    from datetime import datetime
    from app.utils import get_app_now, parse_datetime

    validate_args(args, ["session_id", "new_datetime"])

    session_id = args["session_id"]
    new_datetime = args["new_datetime"]

    if not isinstance(session_id, str) or not session_id.strip():
        raise AuthError("invalid_request", "A valid session_id is required.")

    if not isinstance(new_datetime, str):
        raise AuthError("invalid_request", "new_datetime must be an ISO datetime.")

    try:
        new_start = parse_datetime(new_datetime)
    except (ValueError, TypeError):
        raise AuthError(
            "invalid_request",
            "new_datetime must be a valid timezone-aware ISO datetime."
        )

    now = get_app_now()

    if new_start <= now:
        raise AuthError("invalid_request", "The new session time must be in the future.")

    if (new_start - now).total_seconds() < 12 * 60 * 60:
        raise AuthError(
            "invalid_request",
            "Sessions must be rescheduled at least 12 hours in advance."
        )

    # Find the requested session.
    sessions = data_store.DATA["sessions"]
    matches = [s for s in sessions if s["session_id"] == session_id]

    if not matches:
        raise AuthError("not_found", "Session not found.")

    # Reject ambiguous duplicate IDs if their records differ.
    session = matches[0]
    if any(item != session for item in matches[1:]):
        raise AuthError("invalid_request", "This session has conflicting duplicate records.")

    # Check whether the caller is allowed to access this student.
    student_id = session["student_id"]

    if not can_access_student(caller, student_id):
        raise AuthError("forbidden", "You cannot reschedule this student's session.")

    if session["status"] != "scheduled":
        raise AuthError("invalid_request", "Only scheduled sessions can be rescheduled.")

    old_start = parse_datetime(session["start"])

    if old_start <= now:
        raise AuthError("invalid_request", "A past session cannot be rescheduled.")

    # Check the monthly rescheduling limit.
    action_history = data_store.read_action_log()
    current_month = now.strftime("%Y-%m")

    monthly_reschedules = [
        action for action in action_history
        if action.get("action") == "reschedule_session"
        and action.get("student_id") == student_id
        and action.get("action_date", "").startswith(current_month)
    ]

    if len(monthly_reschedules) >= 3:
        raise AuthError(
            "invalid_request",
            "This student has already used the monthly rescheduling limit."
        )

    # Prevent overlapping scheduled sessions for this student.
    for other in sessions:
        if other["session_id"] == session_id:
            continue

        if other["student_id"] != student_id or other["status"] != "scheduled":
            continue

        other_start = parse_datetime(other["start"])
        other_end = other_start.timestamp() + other["duration_min"] * 60
        new_end = new_start.timestamp() + session["duration_min"] * 60

        if new_start.timestamp() < other_end and other_start.timestamp() < new_end:
            raise AuthError(
                "invalid_request",
                "The student already has another session at that time."
            )

    # Save the action only after every validation succeeds.
    action = {
        "action": "reschedule_session",
        "session_id": session_id,
        "student_id": student_id,
        "old_datetime": session["start"],
        "new_datetime": new_datetime,
        "action_date": now.isoformat()
    }

    data_store.append_action_log(action)

    # Update in-memory session state so later calls see the new time.
    session["start"] = new_datetime

    return {
        "session": {
            "session_id": session["session_id"],
            "student_id": session["student_id"],
            "type": session["type"],
            "mentor_name": session["mentor_name"],
            "start": session["start"],
            "duration_min": session["duration_min"],
            "status": session["status"],
            "summary": session.get("summary_for_family") or None
        }
    }


def tool_escalate_to_coach(caller, args):
    """Create an escalation task for the student's assigned coach."""

    validate_args(
        args,
        ["student_id", "reason", "summary"]
    )

    student_id = args["student_id"]
    reason = args["reason"]
    summary = args["summary"]
    
    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError(
            "invalid_request",
            "A valid student_id is required."
        )

    student_id = student_id.strip()

    # Validate input fields.
    if not isinstance(reason, str) or not reason.strip():
        raise AuthError("invalid_request", "A valid reason is required.")

    if not isinstance(summary, str) or not summary.strip():
        raise AuthError("invalid_request", "A valid summary is required.")

    # Verify that the caller can access this student.
    if not can_access_student(caller, student_id):
        raise AuthError(
            "forbidden",
            "You cannot create an escalation for this student."
        )

    # Find the student's assigned coach.
    student = next(
        s for s in data_store.DATA["students"]
        if s["student_id"] == student_id
    )

    coach_id = student["coach_id"]

    # Generate a unique sequential task ID.
    history = data_store.read_action_log()

    existing_ids = [
        int(action["task_id"].split("-")[1])
        for action in history
        if action.get("action") == "escalate_to_coach"
        and action.get("task_id", "").startswith("T-")
        and action["task_id"].split("-")[1].isdigit()
    ]

    next_id = max(existing_ids, default=0) + 1
    task_id = f"T-{next_id:04d}"

    task = {
        "task_id": task_id,
        "student_id": student_id,
        "coach_id": coach_id,
        "reason": reason.strip()
    }

    # Persist the successful action first.
    data_store.append_action_log({
        "action": "escalate_to_coach",
        **task,
        "summary": summary.strip(),
        "caller_id": caller["caller_id"],
        "caller_role": caller["role"],
        "action_date": data_store.get_current_time()
    })

    # Update memory only after successful persistence.
    data_store.DATA.setdefault("tasks", []).append(task.copy())

    return {"task": task}


def tool_log_feedback(caller, args):
    """Record feedback submitted by an authorized user."""

    validate_args(args, ["student_id", "text"])

    student_id = args["student_id"]
    feedback_text = args["text"]

    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError(
            "invalid_request",
            "A valid student_id is required."
        )

    if not isinstance(feedback_text, str) or not feedback_text.strip():
        raise AuthError(
            "invalid_request",
            "Feedback text cannot be empty."
        )

    student_id = student_id.strip()

    # Verify that the caller can access this student.
    if not can_access_student(caller, student_id):
        raise AuthError(
            "forbidden",
            "You cannot submit feedback for this student."
        )

    # Generate a unique feedback ID.
    history = data_store.read_action_log()

    existing_ids = [
        int(action["feedback_id"].split("-")[1])
        for action in history
        if action.get("action") == "log_feedback"
        and action.get("feedback_id", "").startswith("F-")
        and action["feedback_id"].split("-")[1].isdigit()
    ]

    next_id = max(existing_ids, default=0) + 1
    feedback_id = f"F-{next_id:04d}"

    feedback = {
        "feedback_id": feedback_id,
        "student_id": student_id,
        "text": feedback_text.strip()
    }

    # Store feedback in application state.
    #data_store.DATA.setdefault("feedback", []).append(feedback.copy())

    # Persist the successful action.
    data_store.append_action_log({
        "action": "log_feedback",
        **feedback,
        "caller_id": caller["caller_id"],
        "caller_role": caller["role"],
        "action_date": data_store.get_current_time()
    })

    data_store.DATA.setdefault("feedback", []).append(feedback.copy())

    return {
        "feedback": {
            "feedback_id": feedback_id,
            "student_id": student_id
        }
    }

