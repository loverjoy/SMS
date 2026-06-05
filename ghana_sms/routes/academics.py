from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from ghana_sms.constants import VALID_CLASS_LEVELS, VALID_STREAMS, VALID_TERMS
from ghana_sms.extensions import db
from ghana_sms.models import Assessment, Student, Subject
from ghana_sms.services import SchoolService

academics_bp = Blueprint("academics", __name__)


@academics_bp.route("/")
@login_required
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
@login_required
def record_assessments():
    if not (current_user.is_admin or current_user.is_teacher):
        flash("You do not have permission to record assessments.", "danger")
        return redirect(url_for("academics.academics_home"))

    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"
    class_level = request.args.get("class_level", "JHS 1")
    stream = request.args.get("stream", "A")
    term = request.args.get("term", "Term 1")
    subject_code = request.args.get("subject_code", "MATH")

    students = SchoolService.get_class_students(class_level, stream)
    subjects = Subject.query.order_by(Subject.name).all()

    if request.method == "POST":
        count = 0
        for student in students:
            score_key = f"score_{student.id}"
            if score_key in request.form and request.form[score_key]:
                score = float(request.form[score_key])
                existing = Assessment.query.filter_by(
                    student_id=student.id,
                    subject_code=subject_code,
                    term=term,
                    academic_year=year_name,
                    assessment_type=request.form.get("assessment_type", "Exam"),
                ).first()
                if existing:
                    existing.score = score
                    existing.max_score = float(request.form.get("max_score", 100))
                else:
                    db.session.add(Assessment(
                        student_id=student.id,
                        subject_code=subject_code,
                        term=term,
                        academic_year=year_name,
                        score=score,
                        max_score=float(request.form.get("max_score", 100)),
                        assessment_type=request.form.get("assessment_type", "Exam"),
                        recorded_by=current_user.id,
                    ))
                count += 1
        db.session.commit()
        flash(f"Recorded assessments for {count} student(s).", "success")
        return redirect(url_for(
            "academics.record_assessments",
            class_level=class_level, stream=stream, term=term, subject_code=subject_code,
        ))

    existing_scores = {}
    for student in students:
        assessment = Assessment.query.filter_by(
            student_id=student.id,
            subject_code=subject_code,
            term=term,
            academic_year=year_name,
        ).first()
        if assessment:
            existing_scores[student.id] = assessment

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
    )
