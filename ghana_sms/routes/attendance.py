from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ghana_sms.auth_utils import roles_required, require_teacher_class_access
from ghana_sms.constants import (
    VALID_ATTENDANCE_STATUSES,
    VALID_CLASS_LEVELS,
    VALID_STREAMS,
    VALID_TERMS,
)
from ghana_sms.services import SchoolService

attendance_bp = Blueprint("attendance", __name__)


@attendance_bp.route("/", methods=["GET", "POST"])
@roles_required("admin", "teacher")
def mark_attendance():
    year_name = SchoolService.get_academic_year_name()
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    term = request.args.get("term", "Term 2")
    attendance_date_str = request.args.get("date", date.today().isoformat())

    if class_level not in VALID_CLASS_LEVELS:
        class_level = "JHS 1"
    if stream not in VALID_STREAMS:
        stream = "A"
    if term not in VALID_TERMS:
        term = "Term 2"

    try:
        attendance_date = date.fromisoformat(attendance_date_str)
    except ValueError:
        attendance_date = date.today()
        attendance_date_str = attendance_date.isoformat()

    require_teacher_class_access(class_level, stream)

    students = SchoolService.get_class_students(class_level, stream)
    student_ids = [s.id for s in students]

    if request.method == "POST":
        records = {}
        for student in students:
            status = request.form.get(f"status_{student.id}", "Present")
            if status not in VALID_ATTENDANCE_STATUSES:
                status = "Present"
            records[student.id] = status
        try:
            SchoolService.record_bulk_attendance(
                class_level, stream, attendance_date,
                records, term, year_name, current_user.id,
            )
            flash(f"Attendance recorded for {len(records)} students.", "success")
        except ValueError as e:
            flash(str(e), "danger")
        return redirect(url_for(
            "attendance.mark_attendance",
            class_level=class_level, stream=stream, term=term, date=attendance_date_str,
        ))

    existing = SchoolService.get_attendance_for_date(student_ids, attendance_date)

    return render_template(
        "attendance/mark.html",
        students=students,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        terms=VALID_TERMS,
        statuses=VALID_ATTENDANCE_STATUSES,
        class_level=class_level,
        stream=stream,
        term=term,
        attendance_date=attendance_date_str,
        existing=existing,
    )


@attendance_bp.route("/report")
@roles_required("admin", "teacher")
def attendance_report():
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    term = request.args.get("term", "Term 2")
    year_name = SchoolService.get_academic_year_name()

    if class_level not in VALID_CLASS_LEVELS:
        class_level = "JHS 1"
    if stream not in VALID_STREAMS:
        stream = "A"
    if term not in VALID_TERMS:
        term = "Term 2"

    require_teacher_class_access(class_level, stream)
    report_data = SchoolService.get_attendance_report(class_level, stream, term, year_name)

    return render_template(
        "attendance/report.html",
        report_data=report_data,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        terms=VALID_TERMS,
        class_level=class_level,
        stream=stream,
        term=term,
        year_name=year_name,
    )
