from flask import Blueprint, render_template
from flask_login import login_required

from ghana_sms.models import AcademicYear, Student, Teacher
from ghana_sms.services import SchoolService

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    stats = SchoolService.get_dashboard_stats()
    current_year = AcademicYear.query.filter_by(is_current=True).first()
    recent_students = Student.query.filter_by(status="Active").order_by(
        Student.created_at.desc()
    ).limit(5).all()
    teachers = Teacher.query.filter_by(status="Active").limit(5).all()
    return render_template(
        "dashboard.html",
        stats=stats,
        current_year=current_year,
        recent_students=recent_students,
        teachers=teachers,
    )
