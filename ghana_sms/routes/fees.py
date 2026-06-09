from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user

from sqlalchemy import func

from ghana_sms.audit import log_audit
from ghana_sms.auth_utils import can_access_payment, roles_required, validate_choice
from ghana_sms.constants import FEE_CATEGORIES, VALID_CLASS_LEVELS, VALID_TERMS
from ghana_sms.extensions import db
from ghana_sms.models import FeePayment, FeeStructure, Student
from ghana_sms.services import SchoolService

fees_bp = Blueprint("fees", __name__)


@fees_bp.route("/")
@roles_required("admin", "accountant")
def fees_home():
    year_name = SchoolService.get_academic_year_name()
    structures = FeeStructure.query.filter_by(academic_year=year_name).order_by(
        FeeStructure.class_level, FeeStructure.term
    ).all()
    recent_payments = FeePayment.query.order_by(FeePayment.payment_date.desc()).limit(10).all()
    total_collected = (
        db.session.query(func.coalesce(func.sum(FeePayment.amount_paid), 0))
        .filter(FeePayment.academic_year == year_name)
        .scalar()
    )
    return render_template(
        "fees/index.html",
        structures=structures,
        recent_payments=recent_payments,
        total_collected=float(total_collected or 0),
        year_name=year_name,
    )


@fees_bp.route("/structure/add", methods=["GET", "POST"])
@roles_required("admin", "accountant")
def add_fee_structure():
    year_name = SchoolService.get_academic_year_name()

    if request.method == "POST":
        try:
            amount = Decimal(request.form["amount"])
        except (InvalidOperation, KeyError):
            flash("Invalid fee amount.", "danger")
            return redirect(url_for("fees.add_fee_structure"))

        class_level = request.form.get("class_level") or None
        if class_level:
            class_level = validate_choice(class_level, VALID_CLASS_LEVELS, "class level")

        term = request.form.get("term") or None
        if term:
            term = validate_choice(term, VALID_TERMS, "term")

        structure = FeeStructure(
            name=request.form["name"].strip(),
            category=validate_choice(request.form["category"], FEE_CATEGORIES, "category"),
            class_level=class_level,
            amount=amount,
            term=term,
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
@roles_required("admin", "accountant")
def record_payment():
    year_name = SchoolService.get_academic_year_name()

    if request.method == "POST":
        student = Student.query.filter_by(student_code=request.form["student_code"].strip()).first()
        if not student:
            flash("Student not found.", "danger")
            return redirect(url_for("fees.record_payment"))

        try:
            amount_paid = Decimal(request.form["amount_paid"])
        except (InvalidOperation, KeyError):
            flash("Invalid payment amount.", "danger")
            return redirect(url_for("fees.record_payment"))

        term = request.form.get("term") or None
        if term:
            term = validate_choice(term, VALID_TERMS, "term")

        payment = FeePayment(
            student_id=student.id,
            fee_structure_id=int(request.form["fee_structure_id"]) if request.form.get("fee_structure_id") else None,
            amount_paid=amount_paid,
            payment_date=date.fromisoformat(request.form.get("payment_date", date.today().isoformat())),
            payment_method=request.form.get("payment_method", "Cash"),
            term=term,
            academic_year=year_name,
            remarks=request.form.get("remarks") or None,
            recorded_by=current_user.id,
        )
        SchoolService.add_payment_with_retry(payment)
        log_audit("payment", "fee_payment", payment.id, {
            "student_code": student.student_code,
            "amount": str(amount_paid),
            "receipt": payment.receipt_number,
        })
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
    if not can_access_payment(payment):
        flash("You do not have permission to view this receipt.", "danger")
        return redirect(url_for("main.dashboard"))
    return render_template("fees/receipt.html", payment=payment)


@fees_bp.route("/balances")
@roles_required("admin", "accountant")
def fee_balances():
    year_name = SchoolService.get_academic_year_name()
    term = request.args.get("term", "Term 1")
    if term not in VALID_TERMS:
        term = "Term 1"
    page = request.args.get("page", 1, type=int)

    all_balances = SchoolService.get_fee_balances_batch(year_name, term)
    total = len(all_balances)
    per_page = 25
    page = max(1, page)
    start = (page - 1) * per_page
    end = start + per_page
    balances = all_balances[start:end]
    total_pages = max(1, (total + per_page - 1) // per_page)
    pagination = {
        "page": page,
        "total_pages": total_pages,
        "total": total,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1,
    }

    return render_template(
        "fees/balances.html",
        balances=balances,
        pagination=pagination,
        term=term,
        year_name=year_name,
        terms=VALID_TERMS,
    )
