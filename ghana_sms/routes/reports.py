from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from ghana_sms.auth_utils import require_student_access, roles_required, require_teacher_class_access
from ghana_sms.constants import VALID_CLASS_LEVELS, VALID_STREAMS, VALID_TERMS
from ghana_sms.models import Student
from ghana_sms.services import SchoolService

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/")
@roles_required("admin", "teacher", "accountant")
def reports_home():
    stats = SchoolService.get_statistics()
    return render_template("reports/index.html", stats=stats)


@reports_bp.route("/report-card/<int:student_id>")
@login_required
def report_card(student_id):
    require_student_access(student_id)
    year_name = SchoolService.get_academic_year_name()
    term = request.args.get("term", "Term 1")
    if term not in VALID_TERMS:
        term = "Term 1"
    report = SchoolService.get_student_report_card(student_id, term, year_name)
    return render_template("reports/report_card.html", report=report)


@reports_bp.route("/class-list")
@roles_required("admin", "teacher")
def class_list():
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    if class_level not in VALID_CLASS_LEVELS:
        class_level = "JHS 1"
    if stream not in VALID_STREAMS:
        stream = "A"
    require_teacher_class_access(class_level, stream)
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
@roles_required("admin", "teacher")
def bece_candidates():
    candidates = Student.query.filter_by(status="Active", bece_candidate=True).order_by(
        Student.class_level, Student.stream, Student.name
    ).all()
    return render_template("reports/bece.html", candidates=candidates)
