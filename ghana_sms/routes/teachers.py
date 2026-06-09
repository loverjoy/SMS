from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_

from ghana_sms.auth_utils import roles_required, validate_choice
from ghana_sms.constants import VALID_CLASS_LEVELS, VALID_STREAMS
from ghana_sms.extensions import db
from ghana_sms.models import ClassAssignment, Subject, Teacher
from ghana_sms.services import SchoolService

teachers_bp = Blueprint("teachers", __name__)


@teachers_bp.route("/")
@roles_required("admin", "teacher")
def list_teachers():
    query = request.args.get("q", "")
    teachers = Teacher.query
    if query:
        pattern = f"%{query}%"
        teachers = teachers.filter(
            or_(
                Teacher.name.ilike(pattern),
                Teacher.teacher_code.ilike(pattern),
                Teacher.subject_specialization.ilike(pattern),
            )
        )
    teachers = teachers.order_by(Teacher.name).all()
    return render_template("teachers/list.html", teachers=teachers, query=query)


@teachers_bp.route("/add", methods=["GET", "POST"])
@roles_required("admin")
def add_teacher():
    subjects = Subject.query.order_by(Subject.name).all()
    subject_names = [s.name for s in subjects]

    if request.method == "POST":
        teacher = Teacher(
            teacher_code=SchoolService.generate_teacher_code(),
            name=request.form["name"].strip(),
            subject_specialization=request.form["subject_specialization"],
            phone=request.form.get("phone") or None,
            email=request.form.get("email") or None,
            qualification=request.form.get("qualification") or None,
            staff_id=request.form.get("staff_id") or None,
        )
        db.session.add(teacher)
        db.session.commit()
        flash(f"Teacher {teacher.name} added successfully.", "success")
        return redirect(url_for("teachers.view_teacher", teacher_id=teacher.id))

    return render_template("teachers/form.html", teacher=None, subjects=subject_names)


@teachers_bp.route("/<int:teacher_id>")
@roles_required("admin", "teacher")
def view_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    return render_template("teachers/view.html", teacher=teacher)


@teachers_bp.route("/<int:teacher_id>/assign", methods=["GET", "POST"])
@roles_required("admin")
def assign_class(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    subjects = Subject.query.order_by(Subject.name).all()

    if request.method == "POST":
        assignment = ClassAssignment(
            teacher_id=teacher.id,
            class_level=validate_choice(request.form["class_level"], VALID_CLASS_LEVELS, "class level"),
            stream=validate_choice(request.form["stream"], VALID_STREAMS, "stream"),
            subject_code=request.form.get("subject_code") or None,
            is_class_teacher=request.form.get("is_class_teacher") == "on",
        )
        db.session.add(assignment)
        db.session.commit()
        flash("Class assignment added.", "success")
        return redirect(url_for("teachers.view_teacher", teacher_id=teacher.id))

    return render_template(
        "teachers/assign.html",
        teacher=teacher,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        subjects=subjects,
    )
