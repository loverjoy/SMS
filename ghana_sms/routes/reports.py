from flask import Blueprint, render_template, request
from flask_login import login_required, current_user

from ghana_sms.constants import VALID_CLASS_LEVELS, VALID_STREAMS, VALID_TERMS
from ghana_sms.models import Student
from ghana_sms.services import SchoolService

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/")
@login_required
def reports_home():
    stats = SchoolService.get_statistics()
    return render_template("reports/index.html", stats=stats)


@reports_bp.route("/report-card/<int:student_id>")
@login_required
def report_card(student_id):
    student = Student.query.get_or_404(student_id)

    if current_user.is_parent and current_user.student_id != student_id:
        from flask import flash, redirect, url_for
        flash("You can only view your child's report card.", "danger")
        return redirect(url_for("main.dashboard"))

    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"
    term = request.args.get("term", "Term 1")
    report = SchoolService.get_student_report_card(student_id, term, year_name)
    return render_template("reports/report_card.html", report=report)


@reports_bp.route("/class-list")
@login_required
def class_list():
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    students = SchoolService.get_class_students(class_level, stream)
    return render_template(
        "reports/class_list.html",
        students=students,
        class_level=class_level,
        stream=stream,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
    )


@reports_bp.route("/bece-candidates")
@login_required
def bece_candidates():
    candidates = Student.query.filter_by(status="Active", bece_candidate=True).order_by(
        Student.class_level, Student.stream, Student.name
    ).all()
    return render_template("reports/bece.html", candidates=candidates)
