
import pytest

from app.auth import (
    authenticate,
    can_access_student,
    get_accessible_students,
    AuthError
)


def test_valid_teen():
    caller = authenticate("ST001", "teen")
    assert caller["role"] == "teen"


def test_valid_parent():
    caller = authenticate("P001", "parent")
    assert caller["role"] == "parent"


def test_valid_coach():
    caller = authenticate("C01", "coach")
    assert caller["role"] == "coach"


def test_invalid_identity():
    with pytest.raises(AuthError):
        authenticate("P999", "parent")


def test_role_mismatch():
    with pytest.raises(AuthError):
        authenticate("P001", "teen")


def test_teen_access_own_student():
    caller = authenticate("ST001", "teen")
    assert can_access_student(caller, "ST001") is True


def test_teen_cannot_access_another_student():
    caller = authenticate("ST001", "teen")
    assert can_access_student(caller, "ST002") is False


def test_parent_access_own_child():
    caller = authenticate("P001", "parent")
    assert can_access_student(caller, "ST001") is True


def test_parent_cannot_access_another_family():
    caller = authenticate("P001", "parent")
    assert can_access_student(caller, "ST009") is False


def test_parent_with_multiple_children():
    caller = authenticate("P004", "parent")

    assert can_access_student(caller, "ST005") is True
    assert can_access_student(caller, "ST006") is True


def test_coach_access_assigned_student():
    caller = authenticate("C01", "coach")
    assert can_access_student(caller, "ST012") is True


def test_coach_cannot_access_unassigned_student():
    caller = authenticate("C01", "coach")
    assert can_access_student(caller, "ST014") is False


def test_missing_student():
    caller = authenticate("P001", "parent")

    with pytest.raises(AuthError) as error:
        can_access_student(caller, "ST999")

    assert error.value.code == "not_found"


def test_get_accessible_students_for_parent():
    caller = authenticate("P004", "parent")
    students = get_accessible_students(caller)

    assert {s["student_id"] for s in students} == {
        "ST005", "ST006"
    }
