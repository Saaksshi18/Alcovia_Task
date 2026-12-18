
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