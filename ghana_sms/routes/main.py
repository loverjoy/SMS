from flask import Blueprint, render_template
from flask_login import login_required, current_user

from ghana_sms.models import AcademicYear, Student, Teacher
from ghana_sms.services import SchoolService

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    current_year = AcademicYear.query.filter_by(is_current=True).first()

    if current_user.is_parent:
        children = current_user.linked_students()
        child_summaries = []
        year_name = SchoolService.get_academic_year_name()
        for child in children:
            fee_info = SchoolService.get_student_fee_balance(child.id, year_name)
            child_summaries.append({"student": child, "fee_info": fee_info})
        return render_template(
            "dashboard_parent.html",
            children=child_summaries,
            current_year=current_year,
        )

    stats = SchoolService.get_dashboard_stats()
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
