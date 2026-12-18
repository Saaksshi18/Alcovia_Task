
from app import data_store
from app.auth import (
    authenticate,
    can_access_student,
    get_accessible_students,
    AuthError
)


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
