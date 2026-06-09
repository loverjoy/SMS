from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from ghana_sms.audit import log_audit
from ghana_sms.auth_utils import (
    filter_students_query_for_user,
    require_student_access,
    require_teacher_class_access,
    roles_required,
    validate_choice,
)
from ghana_sms.constants import (
    GHANA_REGIONS,
    VALID_CLASS_LEVELS,
    VALID_GENDERS,
    VALID_STREAMS,
    VALID_STUDENT_STATUSES,
)
from ghana_sms.extensions import db
from ghana_sms.models import Student
from ghana_sms.pagination import paginate_query
from ghana_sms.services import SchoolService

students_bp = Blueprint("students", __name__)


@students_bp.route("/")
@roles_required("admin", "teacher", "accountant", "parent")
def list_students():
    query = request.args.get("q", "").strip()
    class_level = request.args.get("class_level", "")
    stream = request.args.get("stream", "")
    status = request.args.get("status", "Active")
    page = request.args.get("page", 1, type=int)

    if class_level and class_level not in VALID_CLASS_LEVELS:
        class_level = ""
    if stream and stream not in VALID_STREAMS:
        stream = ""
    if status and status not in VALID_STUDENT_STATUSES:
        status = "Active"

    student_query = SchoolService.search_students(
        query,
        status=status or None,
        class_level=class_level or None,
        stream=stream or None,
    )
    student_query = filter_students_query_for_user(student_query)
    pagination = paginate_query(student_query, page)

    return render_template(
        "students/list.html",
        students=pagination["items"],
        pagination=pagination,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        statuses=VALID_STUDENT_STATUSES,
        query=query,
        selected_class=class_level,
        selected_stream=stream,
        selected_status=status,
    )


@students_bp.route("/add", methods=["GET", "POST"])
@roles_required("admin", "teacher")
def add_student():
    if request.method == "POST":
        try:
            class_level = validate_choice(request.form["class_level"], VALID_CLASS_LEVELS, "class level")
            stream = validate_choice(request.form["stream"], VALID_STREAMS, "stream")
            require_teacher_class_access(class_level, stream)

            student = Student(
                name=request.form["name"].strip(),
                date_of_birth=datetime.strptime(request.form["date_of_birth"], "%Y-%m-%d").date(),
                gender=validate_choice(request.form["gender"], VALID_GENDERS, "gender"),
                class_level=class_level,
                stream=stream,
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
            SchoolService.add_student_with_retry(student)
            log_audit("create", "student", student.id, {"name": student.name, "class": student.class_display})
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
    require_student_access(student_id)
    student = Student.query.get_or_404(student_id)
    year_name = SchoolService.get_academic_year_name()
    fee_info = SchoolService.get_student_fee_balance(student.id, year_name)
    return render_template("students/view.html", student=student, fee_info=fee_info)


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@roles_required("admin", "teacher")
def edit_student(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        from flask import abort
        abort(404)
    require_student_access(student_id)

    if request.method == "POST":
        try:
            class_level = validate_choice(request.form["class_level"], VALID_CLASS_LEVELS, "class level")
            stream = validate_choice(request.form["stream"], VALID_STREAMS, "stream")
            require_teacher_class_access(class_level, stream)

            student.name = request.form["name"].strip()
            student.date_of_birth = datetime.strptime(request.form["date_of_birth"], "%Y-%m-%d").date()
            student.gender = validate_choice(request.form["gender"], VALID_GENDERS, "gender")
            student.class_level = class_level
            student.stream = stream
            student.region = request.form.get("region") or None
            student.district = request.form.get("district") or None
            student.address = request.form.get("address") or None
            student.parent_name = request.form.get("parent_name") or None
            student.parent_contact = request.form.get("parent_contact") or None
            student.parent_email = request.form.get("parent_email") or None
            student.emergency_contact = request.form.get("emergency_contact") or None
            student.status = validate_choice(request.form["status"], VALID_STUDENT_STATUSES, "status")
            student.bece_candidate = request.form.get("bece_candidate") == "on"
            student.bece_index_number = request.form.get("bece_index_number") or None
            student.medical_notes = request.form.get("medical_notes") or None
            db.session.commit()
            log_audit("update", "student", student.id, {"name": student.name})
            flash("Student record updated.", "success")
            return redirect(url_for("students.view_student", student_id=student.id))
        except (KeyError, ValueError) as e:
            flash(f"Error updating student: {e}", "danger")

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
@roles_required("admin")
def promote_students():
    class_level = request.args.get("class_level", "Primary 6")
    stream = request.args.get("stream", "A")
    if class_level not in VALID_CLASS_LEVELS:
        class_level = "Primary 6"
    if stream not in VALID_STREAMS:
        stream = "A"

    if request.method == "POST":
        try:
            student_ids = [int(i) for i in request.form.getlist("student_ids")]
            new_class = validate_choice(request.form["new_class_level"], VALID_CLASS_LEVELS, "class level")
            expected_class = request.form["expected_class_level"]
            expected_stream = request.form["expected_stream"]
            count = SchoolService.promote_students(student_ids, new_class, expected_class, expected_stream)
            log_audit("promote", "student", details={
                "count": count, "from": f"{expected_class} {expected_stream}", "to": new_class,
            })
            flash(f"Successfully promoted {count} student(s) to {new_class}.", "success")
            return redirect(url_for("students.list_students"))
        except ValueError as e:
            flash(str(e), "danger")

    students = SchoolService.get_class_students(class_level, stream)
    idx = VALID_CLASS_LEVELS.index(class_level)
    next_class = VALID_CLASS_LEVELS[idx + 1] if idx < len(VALID_CLASS_LEVELS) - 1 else None

    return render_template(
        "students/promote.html",
        students=students,
        class_level=class_level,
        stream=stream,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        next_class=next_class,
    )
