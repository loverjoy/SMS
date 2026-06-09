from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user, login_required, current_user

from ghana_sms.audit import log_audit
from ghana_sms.auth_utils import (
    clear_login_attempts,
    get_safe_redirect,
    is_login_rate_limited,
    record_failed_login,
)
from ghana_sms.models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        if is_login_rate_limited():
            flash("Too many failed login attempts. Please try again later.", "danger")
            return render_template("auth/login.html"), 429

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and user.is_active and user.check_password(password):
            clear_login_attempts()
            login_user(user)
            log_audit("login", "user", user.id, {"username": user.username})
            return redirect(get_safe_redirect())

        record_failed_login()
        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    log_audit("logout", "user", current_user.id)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
