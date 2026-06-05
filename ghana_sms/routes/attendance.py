from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from ghana_sms.constants import VALID_ATTENDANCE_STATUSES, VALID_CLASS_LEVELS, VALID_STREAMS, VALID_TERMS
from ghana_sms.models import Attendance
from ghana_sms.services import SchoolService

attendance_bp = Blueprint("attendance", __name__)


@attendance_bp.route("/", methods=["GET", "POST"])
@login_required
def mark_attendance():
    if not (current_user.is_admin or current_user.is_teacher):
        flash("You do not have permission to mark attendance.", "danger")
        return redirect(url_for("main.dashboard"))

    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    term = request.args.get("term", "Term 2")
    attendance_date = request.args.get("date", date.today().isoformat())

    students = SchoolService.get_class_students(class_level, stream)

    if request.method == "POST":
        records = {}
        for student in students:
            status = request.form.get(f"status_{student.id}", "Present")
            records[student.id] = status
        SchoolService.record_bulk_attendance(
            class_level, stream, date.fromisoformat(attendance_date),
            records, term, year_name, current_user.id,
        )
        flash(f"Attendance recorded for {len(records)} students.", "success")
        return redirect(url_for(
            "attendance.mark_attendance",
            class_level=class_level, stream=stream, term=term, date=attendance_date,
        ))

    existing = {}
    for student in students:
        record = Attendance.query.filter_by(
            student_id=student.id, attendance_date=date.fromisoformat(attendance_date)
        ).first()
        if record:
            existing[student.id] = record.status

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
        attendance_date=attendance_date,
        existing=existing,
    )


@attendance_bp.route("/report")
@login_required
def attendance_report():
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    term = request.args.get("term", "Term 2")
    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"

    students = SchoolService.get_class_students(class_level, stream)
    report_data = []
    for student in students:
        total = Attendance.query.filter_by(
            student_id=student.id, term=term, academic_year=year_name
        ).count()
        present = Attendance.query.filter_by(
            student_id=student.id, term=term, academic_year=year_name, status="Present"
        ).count()
        absent = Attendance.query.filter_by(
            student_id=student.id, term=term, academic_year=year_name, status="Absent"
        ).count()
        late = Attendance.query.filter_by(
            student_id=student.id, term=term, academic_year=year_name, status="Late"
        ).count()
        rate = round((present / total) * 100, 1) if total else 0
        report_data.append({
            "student": student,
            "total": total,
            "present": present,
            "absent": absent,
            "late": late,
            "rate": rate,
        })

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
