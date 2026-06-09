from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from ghana_sms.auth_utils import roles_required, require_teacher_class_access
from ghana_sms.constants import VALID_CLASS_LEVELS, VALID_STREAMS, VALID_TERMS
from ghana_sms.extensions import db
from ghana_sms.models import Assessment, Subject
from ghana_sms.services import SchoolService

academics_bp = Blueprint("academics", __name__)


@academics_bp.route("/")
@roles_required("admin", "teacher")
def academics_home():
    subjects = Subject.query.order_by(Subject.name).all()
    current_year = SchoolService.get_current_academic_year()
    return render_template(
        "academics/index.html",
        subjects=subjects,
        current_year=current_year,
        terms=VALID_TERMS,
    )


@academics_bp.route("/assessments", methods=["GET", "POST"])
@roles_required("admin", "teacher")
def record_assessments():
    year_name = SchoolService.get_academic_year_name()
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    term = request.args.get("term", "Term 1")
    subject_code = request.args.get("subject_code", "MATH")

    if class_level not in VALID_CLASS_LEVELS:
        class_level = "JHS 1"
    if stream not in VALID_STREAMS:
        stream = "A"
    if term not in VALID_TERMS:
        term = "Term 1"

    require_teacher_class_access(class_level, stream)

    students = SchoolService.get_class_students(class_level, stream)
    subjects = Subject.query.order_by(Subject.name).all()
    student_ids = [s.id for s in students]
    assessment_type = request.form.get("assessment_type", "Exam") if request.method == "POST" else "Exam"

    if request.method == "POST":
        assessment_type = request.form.get("assessment_type", "Exam")
        try:
            max_score = float(request.form.get("max_score", 100))
        except ValueError:
            flash("Invalid max score.", "danger")
            return redirect(request.url)

        count = 0
        for student in students:
            score_key = f"score_{student.id}"
            if score_key in request.form and request.form[score_key]:
                try:
                    score = float(request.form[score_key])
                except ValueError:
                    continue
                existing = Assessment.query.filter_by(
                    student_id=student.id,
                    subject_code=subject_code,
                    term=term,
                    academic_year=year_name,
                    assessment_type=assessment_type,
                ).first()
                if existing:
                    existing.score = score
                    existing.max_score = max_score
                    existing.recorded_by = current_user.id
                else:
                    db.session.add(Assessment(
                        student_id=student.id,
                        subject_code=subject_code,
                        term=term,
                        academic_year=year_name,
                        score=score,
                        max_score=max_score,
                        assessment_type=assessment_type,
                        recorded_by=current_user.id,
                    ))
                count += 1
        db.session.commit()
        flash(f"Recorded assessments for {count} student(s).", "success")
        return redirect(url_for(
            "academics.record_assessments",
            class_level=class_level, stream=stream, term=term, subject_code=subject_code,
        ))

    existing_scores = SchoolService.get_assessments_for_class(
        student_ids, subject_code, term, year_name, assessment_type
    )

    return render_template(
        "academics/assessments.html",
        students=students,
        subjects=subjects,
        class_levels=VALID_CLASS_LEVELS,
        streams=VALID_STREAMS,
        terms=VALID_TERMS,
        class_level=class_level,
        stream=stream,
        term=term,
        subject_code=subject_code,
        year_name=year_name,
        existing_scores=existing_scores,
        assessment_type=assessment_type,
    )
