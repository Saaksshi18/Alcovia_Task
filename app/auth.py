#authentication and authorization layer which will validate the user and check the access of the request they gonna ask

from app import data_store

class AuthError(Exception):
    """Raised when caller identity or permissions are invalid"""

    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__(message)

def authenticate(caller_id, role):
    """ Verify that the caller exists and their role matches with the identity stored in the dataset"""

    if not isinstance(caller_id, str) or not caller_id.strip():
        raise AuthError(
            "forbidden",
            "Invalid caller identity."
        )
    caller_id = caller_id.strip()

    if role not in ["teen", "parent", "coach"]:
        raise AuthError(
            "forbidden",
            "invalid caller role."
        )

    data = data_store.DATA
    collection = {
        "teen": ("students", "student_id"),
        "parent": ("parents", "parent_id"),
        "coach": ("coaches", "coach_id")
    }

    collection_name, id_field = collection[role]

    caller = next((
        record for record in data[collection_name]
        if record[id_field] == caller_id
    ), None )

    if caller is None:
        raise AuthError(
            "forbidden",
            "Caller identity could not be verified."
        )

    return {
        "caller_id": caller_id,
        "role": role,
        "record": caller
    }


def can_access_student(caller, student_id):
    """
    Check whether the authenticated caller can access
    the requested student's information.
    """

    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError(
            "invalid_request",
            "A valid student_id is required."
        )

    student_id = student_id.strip()

    data = data_store.DATA

    # Verify student exists
    student = next(
        (
            s for s in data["students"]
            if s["student_id"] == student_id
        ),
        None
    )

    if student is None:
        raise AuthError(
            "not_found",
            "Student not found."
        )

    role = caller["role"]
    caller_id = caller["caller_id"]

    # Teen: only their own records
    if role == "teen":
        return caller_id == student_id

    # Parent: only linked children
    if role == "parent":
        return caller_id in student["parent_ids"]

    # Coach: only assigned students
    if role == "coach":
        return (
            caller_id == student["coach_id"]
            and student_id in caller["record"]["student_ids"]
        )

    return False


def get_accessible_students(caller):
    """
    Return all students accessible to the caller.
    """

    data = data_store.DATA

    if caller["role"] == "teen":
        student_ids = [caller["caller_id"]]

    elif caller["role"] == "parent":
        student_ids = caller["record"]["student_ids"]

    elif caller["role"] == "coach":
        student_ids = caller["record"]["student_ids"]

    else:
        return []

    return [
        student for student in data["students"]
        if student["student_id"] in student_ids
    ]

    