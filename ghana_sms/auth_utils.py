"""Authentication helpers, role decorators, and access control."""

from functools import wraps
from urllib.parse import urljoin, urlparse

from flask import abort, flash, redirect, request, url_for
from flask_login import current_user, login_required

# Simple in-memory login rate limiting (per client IP)
_login_attempts: dict[str, list[float]] = {}
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 300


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


def can_access_student(student_id: int) -> bool:
    if not current_user.is_authenticated:
        return False
    if current_user.is_admin or current_user.is_teacher or current_user.is_accountant:
        return True
    if current_user.is_parent:
        return current_user.student_id == student_id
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
        return current_user.student_id == payment.student_id
    return False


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


def is_login_rate_limited() -> bool:
    import time
    ip = request.remote_addr or "unknown"
    now = time.time()
    attempts = [t for t in _login_attempts.get(ip, []) if now - t < LOGIN_WINDOW_SECONDS]
    _login_attempts[ip] = attempts
    return len(attempts) >= MAX_LOGIN_ATTEMPTS


def record_failed_login():
    import time
    ip = request.remote_addr or "unknown"
    _login_attempts.setdefault(ip, []).append(time.time())


def clear_login_attempts():
    ip = request.remote_addr or "unknown"
    _login_attempts.pop(ip, None)


def validate_choice(value: str, allowed: list, field_name: str) -> str:
    if value not in allowed:
        raise ValueError(f"Invalid {field_name}: {value}")
    return value
