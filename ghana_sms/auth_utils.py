"""Authentication helpers, role decorators, and access control."""

from functools import wraps
from typing import Optional, Set, Tuple
from urllib.parse import urljoin, urlparse

from flask import abort, flash, redirect, request, url_for
from flask_login import current_user, login_required

from ghana_sms.extensions import db
from ghana_sms.models import ClassAssignment, Student
from ghana_sms.rate_limiter import get_rate_limiter


def roles_required(*roles):
    """Restrict a view to one or more user roles."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                flash("You do not have permission to access this page.", "danger")
                return redirect(url_for("main.dashboard"))
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


def get_teacher_assigned_classes(user=None) -> Set[Tuple[str, str]]:
    user = user or current_user
    if not user.is_authenticated or not user.teacher_id:
        return set()
    assignments = ClassAssignment.query.filter_by(teacher_id=user.teacher_id).all()
    return {(a.class_level, a.stream) for a in assignments}


def teacher_can_access_class(class_level: str, stream: str, user=None) -> bool:
    user = user or current_user
    if not user.is_authenticated:
        return False
    if user.is_admin:
        return True
    if not user.is_teacher:
        return True
    assigned = get_teacher_assigned_classes(user)
    if not assigned:
        return False
    return (class_level, stream) in assigned


def require_teacher_class_access(class_level: str, stream: str):
    if not teacher_can_access_class(class_level, stream):
        flash("You are not assigned to this class.", "danger")
        abort(403)


def can_access_student(student_id: int) -> bool:
    if not current_user.is_authenticated:
        return False
    if current_user.is_admin or current_user.is_accountant:
        return True
    if current_user.is_parent:
        return student_id in current_user.linked_student_ids()
    if current_user.is_teacher:
        student = db.session.get(Student, student_id)
        if not student:
            return False
        return teacher_can_access_class(student.class_level, student.stream)
    return False


def require_student_access(student_id: int):
    if not can_access_student(student_id):
        flash("You do not have permission to view this student record.", "danger")
        abort(403)


def can_access_payment(payment) -> bool:
    if not current_user.is_authenticated:
        return False
    if current_user.is_admin or current_user.is_accountant:
        return True
    if current_user.is_parent:
        return payment.student_id in current_user.linked_student_ids()
    return False


def filter_students_query_for_user(query):
    """Scope student queries for teachers to their assigned classes only."""
    if not current_user.is_authenticated or current_user.is_admin or current_user.is_accountant:
        return query
    if current_user.is_teacher:
        assigned = get_teacher_assigned_classes()
        if not assigned:
            return query.filter(db.false())
        filters = [
            db.and_(Student.class_level == cl, Student.stream == st)
            for cl, st in assigned
        ]
        return query.filter(db.or_(*filters))
    if current_user.is_parent:
        ids = current_user.linked_student_ids()
        if not ids:
            return query.filter(db.false())
        return query.filter(Student.id.in_(ids))
    return query


def is_safe_redirect(target: str) -> bool:
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return (
        test_url.scheme in ("http", "https")
        and ref_url.netloc == test_url.netloc
        and test_url.path.startswith("/")
    )


def get_safe_redirect(default_endpoint: str = "main.dashboard"):
    target = request.args.get("next") or request.form.get("next")
    if target and is_safe_redirect(target):
        return target
    return url_for(default_endpoint)


def _client_key() -> str:
    return request.remote_addr or "unknown"


def is_login_rate_limited() -> bool:
    return get_rate_limiter().is_rate_limited(_client_key())


def record_failed_login():
    get_rate_limiter().record_failure(_client_key())


def clear_login_attempts():
    get_rate_limiter().clear(_client_key())


def validate_choice(value: str, allowed: list, field_name: str) -> str:
    if value not in allowed:
        raise ValueError(f"Invalid {field_name}: {value}")
    return value
