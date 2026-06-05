from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from ghana_sms.constants import GHANA_REGIONS, VALID_CLASS_LEVELS, VALID_GENDERS, VALID_STREAMS, VALID_STUDENT_STATUSES
from ghana_sms.extensions import db
from ghana_sms.models import Student
from ghana_sms.services import SchoolService

students_bp = Blueprint("students", __name__)


def _admin_or_teacher_required():
    if not (current_user.is_admin or current_user.is_teacher):
        flash("You do not have permission to perform this action.", "danger")
        return False
    return True


@students_bp.route("/")
@login_required
def list_students():
    query = request.args.get("q", "")
    class_level = request.args.get("class_level", "")
    stream = request.args.get("stream", "")
    status = request.args.get("status", "Active")

    students = SchoolService.search_students(query, status=status or None)
    if class_level:
        students = [s for s in students if s.class_level == class_level]
    if stream:
        students = [s for s in students if s.stream == stream]

    return render_template(
        "students/list.html",
        students=students,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        statuses=VALID_STUDENT_STATUSES,
        query=query,
        selected_class=class_level,
        selected_stream=stream,
        selected_status=status,
    )


@students_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_student():
    if not _admin_or_teacher_required():
        return redirect(url_for("students.list_students"))

    if request.method == "POST":
        try:
            student = Student(
                student_code=SchoolService.generate_student_code(),
                name=request.form["name"].strip(),
                date_of_birth=datetime.strptime(request.form["date_of_birth"], "%Y-%m-%d").date(),
                gender=request.form["gender"],
                class_level=request.form["class_level"],
                stream=request.form["stream"],
                region=request.form.get("region") or None,
                district=request.form.get("district") or None,
                address=request.form.get("address") or None,
                parent_name=request.form.get("parent_name") or None,
                parent_contact=request.form.get("parent_contact") or None,
                parent_email=request.form.get("parent_email") or None,
                emergency_contact=request.form.get("emergency_contact") or None,
                bece_candidate=request.form.get("bece_candidate") == "on",
                bece_index_number=request.form.get("bece_index_number") or None,
                medical_notes=request.form.get("medical_notes") or None,
            )
            db.session.add(student)
            db.session.commit()
            flash(f"Student {student.name} enrolled successfully.", "success")
            return redirect(url_for("students.view_student", student_id=student.id))
        except (KeyError, ValueError) as e:
            flash(f"Error enrolling student: {e}", "danger")

    return render_template(
        "students/form.html",
        student=None,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        genders=VALID_GENDERS,
        regions=GHANA_REGIONS,
    )


@students_bp.route("/<int:student_id>")
@login_required
def view_student(student_id):
    student = Student.query.get_or_404(student_id)
    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"
    fee_info = SchoolService.get_student_fee_balance(student.id, year_name)
    return render_template("students/view.html", student=student, fee_info=fee_info)


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    if not _admin_or_teacher_required():
        return redirect(url_for("students.view_student", student_id=student_id))

    student = Student.query.get_or_404(student_id)

    if request.method == "POST":
        student.name = request.form["name"].strip()
        student.date_of_birth = datetime.strptime(request.form["date_of_birth"], "%Y-%m-%d").date()
        student.gender = request.form["gender"]
        student.class_level = request.form["class_level"]
        student.stream = request.form["stream"]
        student.region = request.form.get("region") or None
        student.district = request.form.get("district") or None
        student.address = request.form.get("address") or None
        student.parent_name = request.form.get("parent_name") or None
        student.parent_contact = request.form.get("parent_contact") or None
        student.parent_email = request.form.get("parent_email") or None
        student.emergency_contact = request.form.get("emergency_contact") or None
        student.status = request.form["status"]
        student.bece_candidate = request.form.get("bece_candidate") == "on"
        student.bece_index_number = request.form.get("bece_index_number") or None
        student.medical_notes = request.form.get("medical_notes") or None
        db.session.commit()
        flash("Student record updated.", "success")
        return redirect(url_for("students.view_student", student_id=student.id))

    return render_template(
        "students/form.html",
        student=student,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        genders=VALID_GENDERS,
        regions=GHANA_REGIONS,
        statuses=VALID_STUDENT_STATUSES,
    )


@students_bp.route("/promote", methods=["GET", "POST"])
@login_required
def promote_students():
    if not current_user.is_admin:
        flash("Only administrators can promote students.", "danger")
        return redirect(url_for("students.list_students"))

    if request.method == "POST":
        student_ids = [int(i) for i in request.form.getlist("student_ids")]
        new_class = request.form["new_class_level"]
        count = SchoolService.promote_students(student_ids, new_class)
        flash(f"Successfully promoted {count} student(s) to {new_class}.", "success")
        return redirect(url_for("students.list_students"))

    class_level = request.args.get("class_level", "Primary 6")
    stream = request.args.get("stream", "A")
    students = SchoolService.get_class_students(class_level, stream)
    idx = VALID_CLASS_LEVELS.index(class_level) if class_level in VALID_CLASS_LEVELS else -1
    next_class = VALID_CLASS_LEVELS[idx + 1] if idx >= 0 and idx < len(VALID_CLASS_LEVELS) - 1 else None

    return render_template(
        "students/promote.html",
        students=students,
        class_level=class_level,
        stream=stream,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        next_class=next_class,
    )
