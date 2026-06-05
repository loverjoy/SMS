from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from ghana_sms.constants import FEE_CATEGORIES, VALID_CLASS_LEVELS, VALID_TERMS
from ghana_sms.extensions import db
from ghana_sms.models import FeePayment, FeeStructure, Student
from ghana_sms.services import SchoolService

fees_bp = Blueprint("fees", __name__)


@fees_bp.route("/")
@login_required
def fees_home():
    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"
    structures = FeeStructure.query.filter_by(academic_year=year_name).order_by(
        FeeStructure.class_level, FeeStructure.term
    ).all()
    recent_payments = FeePayment.query.order_by(FeePayment.payment_date.desc()).limit(10).all()
    total_collected = sum(p.amount_paid for p in FeePayment.query.filter_by(academic_year=year_name).all())
    return render_template(
        "fees/index.html",
        structures=structures,
        recent_payments=recent_payments,
        total_collected=total_collected,
        year_name=year_name,
    )


@fees_bp.route("/structure/add", methods=["GET", "POST"])
@login_required
def add_fee_structure():
    if not (current_user.is_admin or current_user.is_accountant):
        flash("You do not have permission to manage fee structures.", "danger")
        return redirect(url_for("fees.fees_home"))

    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"

    if request.method == "POST":
        structure = FeeStructure(
            name=request.form["name"].strip(),
            category=request.form["category"],
            class_level=request.form.get("class_level") or None,
            amount=float(request.form["amount"]),
            term=request.form.get("term") or None,
            academic_year=year_name,
            is_mandatory=request.form.get("is_mandatory") == "on",
            description=request.form.get("description") or None,
        )
        db.session.add(structure)
        db.session.commit()
        flash("Fee structure added.", "success")
        return redirect(url_for("fees.fees_home"))

    return render_template(
        "fees/structure_form.html",
        class_levels=VALID_CLASS_LEVELS,
        categories=FEE_CATEGORIES,
        terms=VALID_TERMS,
        year_name=year_name,
    )


@fees_bp.route("/payment", methods=["GET", "POST"])
@login_required
def record_payment():
    if not (current_user.is_admin or current_user.is_accountant):
        flash("You do not have permission to record payments.", "danger")
        return redirect(url_for("fees.fees_home"))

    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"

    if request.method == "POST":
        student = Student.query.filter_by(student_code=request.form["student_code"]).first()
        if not student:
            flash("Student not found.", "danger")
            return redirect(url_for("fees.record_payment"))

        payment = FeePayment(
            student_id=student.id,
            fee_structure_id=int(request.form["fee_structure_id"]) if request.form.get("fee_structure_id") else None,
            amount_paid=float(request.form["amount_paid"]),
            payment_date=date.fromisoformat(request.form.get("payment_date", date.today().isoformat())),
            payment_method=request.form.get("payment_method", "Cash"),
            receipt_number=SchoolService.generate_receipt_number(),
            term=request.form.get("term") or None,
            academic_year=year_name,
            remarks=request.form.get("remarks") or None,
            recorded_by=current_user.id,
        )
        db.session.add(payment)
        db.session.commit()
        flash(f"Payment recorded. Receipt: {payment.receipt_number}", "success")
        return redirect(url_for("fees.receipt", payment_id=payment.id))

    structures = FeeStructure.query.filter_by(academic_year=year_name).all()
    return render_template(
        "fees/payment_form.html",
        structures=structures,
        terms=VALID_TERMS,
        year_name=year_name,
        today=date.today().isoformat(),
    )


@fees_bp.route("/receipt/<int:payment_id>")
@login_required
def receipt(payment_id):
    payment = FeePayment.query.get_or_404(payment_id)
    return render_template("fees/receipt.html", payment=payment)


@fees_bp.route("/balances")
@login_required
def fee_balances():
    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else "2025/2026"
    term = request.args.get("term", "Term 1")
    students = Student.query.filter_by(status="Active").order_by(Student.class_level, Student.name).all()
    balances = []
    for student in students:
        info = SchoolService.get_student_fee_balance(student.id, year_name, term)
        if info["balance"] > 0 or info["total_paid"] > 0:
            balances.append(info)
    return render_template("fees/balances.html", balances=balances, term=term, year_name=year_name, terms=VALID_TERMS)
