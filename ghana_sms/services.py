from datetime import date, datetime
from typing import Dict, List, Optional

from sqlalchemy import func, or_

from ghana_sms.constants import (
    DEFAULT_SUBJECTS,
    VALID_CLASS_LEVELS,
    VALID_STREAMS,
    VALID_TERMS,
    overall_grade_label,
)
from ghana_sms.extensions import db
from ghana_sms.models import (
    AcademicYear,
    Assessment,
    Attendance,
    ClassAssignment,
    FeePayment,
    FeeStructure,
    Student,
    Subject,
    Teacher,
    User,
)


class SchoolService:
  """Business logic for Ghana School Management System."""

  @staticmethod
  def get_current_academic_year() -> Optional[AcademicYear]:
    return AcademicYear.query.filter_by(is_current=True).first()

  @staticmethod
  def generate_student_code() -> str:
    year = datetime.now().year
    prefix = f"STU{year}"
    count = Student.query.filter(Student.student_code.like(f"{prefix}%")).count()
    return f"{prefix}{count + 1:04d}"

  @staticmethod
  def generate_teacher_code() -> str:
    count = Teacher.query.count()
    return f"TCH{count + 1:04d}"

  @staticmethod
  def generate_receipt_number() -> str:
    year = datetime.now().year
    prefix = f"RCP{year}"
    count = FeePayment.query.filter(FeePayment.receipt_number.like(f"{prefix}%")).count()
    return f"{prefix}{count + 1:05d}"

  @staticmethod
  def init_default_subjects() -> None:
    if Subject.query.count() > 0:
      return
    for code, name, levels in DEFAULT_SUBJECTS:
      db.session.add(Subject(subject_code=code, name=name, class_levels=levels))
    db.session.commit()

  @staticmethod
  def get_dashboard_stats() -> dict:
    active_students = Student.query.filter_by(status="Active").count()
    total_teachers = Teacher.query.filter_by(status="Active").count()
    current_year = SchoolService.get_current_academic_year()
    year_name = current_year.name if current_year else str(date.today().year)

    today = date.today()
    present_today = Attendance.query.filter_by(attendance_date=today, status="Present").count()
    absent_today = Attendance.query.filter_by(attendance_date=today, status="Absent").count()

    total_fees_collected = (
      db.session.query(func.coalesce(func.sum(FeePayment.amount_paid), 0))
      .filter(FeePayment.academic_year == year_name)
      .scalar()
    )

    class_distribution = (
      db.session.query(Student.class_level, func.count(Student.id))
      .filter(Student.status == "Active")
      .group_by(Student.class_level)
      .all()
    )

    bece_candidates = Student.query.filter_by(status="Active", bece_candidate=True).count()

    return {
      "active_students": active_students,
      "total_students": Student.query.count(),
      "active_teachers": total_teachers,
      "present_today": present_today,
      "absent_today": absent_today,
      "fees_collected": float(total_fees_collected or 0),
      "academic_year": year_name,
      "class_distribution": dict(class_distribution),
      "bece_candidates": bece_candidates,
    }

  @staticmethod
  def search_students(query: str, status: Optional[str] = None) -> List[Student]:
    q = Student.query
    if status:
      q = q.filter_by(status=status)
    if query:
      pattern = f"%{query}%"
      q = q.filter(
        or_(
          Student.name.ilike(pattern),
          Student.student_code.ilike(pattern),
          Student.parent_name.ilike(pattern),
          Student.parent_contact.ilike(pattern),
        )
      )
    return q.order_by(Student.class_level, Student.stream, Student.name).all()

  @staticmethod
  def get_class_students(class_level: str, stream: str, active_only: bool = True) -> List[Student]:
    q = Student.query.filter_by(class_level=class_level, stream=stream)
    if active_only:
      q = q.filter_by(status="Active")
    return q.order_by(Student.name).all()

  @staticmethod
  def promote_students(student_ids: List[int], new_class_level: str) -> int:
    if new_class_level not in VALID_CLASS_LEVELS:
      raise ValueError(f"Invalid class level: {new_class_level}")
    promoted = 0
    for student in Student.query.filter(Student.id.in_(student_ids)).all():
      student.class_level = new_class_level
      if new_class_level == "JHS 3":
        student.bece_candidate = True
      promoted += 1
    db.session.commit()
    return promoted

  @staticmethod
  def get_student_report_card(student_id: int, term: str, academic_year: str) -> dict:
    student = Student.query.get_or_404(student_id)
    assessments = Assessment.query.filter_by(
      student_id=student_id, term=term, academic_year=academic_year
    ).all()

    results = []
    for assessment in assessments:
      subject = Subject.query.filter_by(subject_code=assessment.subject_code).first()
      results.append({
        "subject": subject.name if subject else assessment.subject_code,
        "subject_code": assessment.subject_code,
        "score": assessment.score,
        "max_score": assessment.max_score,
        "percentage": assessment.percentage,
        "grade": assessment.grade,
        "assessment_type": assessment.assessment_type,
      })

    avg = sum(r["percentage"] for r in results) / len(results) if results else 0
    attendance_total = Attendance.query.filter_by(
      student_id=student_id, term=term, academic_year=academic_year
    ).count()
    present = Attendance.query.filter_by(
      student_id=student_id, term=term, academic_year=academic_year, status="Present"
    ).count()
    attendance_rate = round((present / attendance_total) * 100, 1) if attendance_total else None

    return {
      "student": student,
      "term": term,
      "academic_year": academic_year,
      "results": results,
      "average_percentage": round(avg, 1),
      "overall_grade": overall_grade_label(avg),
      "attendance_rate": attendance_rate,
      "days_present": present,
      "days_recorded": attendance_total,
    }

  @staticmethod
  def get_student_fee_balance(student_id: int, academic_year: str, term: Optional[str] = None) -> dict:
    student = Student.query.get_or_404(student_id)
    fee_query = FeeStructure.query.filter_by(academic_year=academic_year)
    if term:
      fee_query = fee_query.filter(
        or_(FeeStructure.term == term, FeeStructure.term.is_(None))
      )

    applicable_fees = [
      f for f in fee_query.all()
      if f.class_level is None or f.class_level == student.class_level
    ]
    total_due = sum(f.amount for f in applicable_fees if f.is_mandatory)

    payment_query = FeePayment.query.filter_by(student_id=student_id, academic_year=academic_year)
    if term:
      payment_query = payment_query.filter_by(term=term)
    total_paid = sum(p.amount_paid for p in payment_query.all())

    return {
      "student": student,
      "total_due": total_due,
      "total_paid": total_paid,
      "balance": max(total_due - total_paid, 0),
      "applicable_fees": applicable_fees,
    }

  @staticmethod
  def record_bulk_attendance(
    class_level: str,
    stream: str,
    attendance_date: date,
    records: Dict[int, str],
    term: str,
    academic_year: str,
    recorded_by: Optional[int] = None,
  ) -> int:
    count = 0
    for student_id, status in records.items():
      existing = Attendance.query.filter_by(
        student_id=student_id, attendance_date=attendance_date
      ).first()
      if existing:
        existing.status = status
        existing.term = term
        existing.academic_year = academic_year
        existing.recorded_by = recorded_by
      else:
        db.session.add(Attendance(
          student_id=student_id,
          attendance_date=attendance_date,
          status=status,
          term=term,
          academic_year=academic_year,
          recorded_by=recorded_by,
        ))
      count += 1
    db.session.commit()
    return count

  @staticmethod
  def get_statistics() -> dict:
    stats = SchoolService.get_dashboard_stats()
    stream_distribution = dict(
      db.session.query(Student.stream, func.count(Student.id))
      .filter(Student.status == "Active")
      .group_by(Student.stream)
      .all()
    )
    subject_distribution = dict(
      db.session.query(Teacher.subject_specialization, func.count(Teacher.id))
      .filter(Teacher.status == "Active")
      .group_by(Teacher.subject_specialization)
      .all()
    )
    stats["stream_distribution"] = stream_distribution
    stats["subject_distribution"] = subject_distribution
    return stats
