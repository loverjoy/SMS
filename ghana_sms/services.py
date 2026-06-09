from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy import case, func, or_
from sqlalchemy.exc import IntegrityError

from ghana_sms.constants import (
    DEFAULT_SUBJECTS,
    VALID_CLASS_LEVELS,
    VALID_STREAMS,
    overall_grade_label,
)
from ghana_sms.extensions import db
from ghana_sms.models import (
    AcademicYear,
    Assessment,
    Attendance,
    FeePayment,
    FeeStructure,
    Student,
    Subject,
    Teacher,
)


class SchoolService:
    """Business logic for Ghana School Management System."""

    @staticmethod
    def get_current_academic_year() -> Optional[AcademicYear]:
        return AcademicYear.query.filter_by(is_current=True).first()

    @staticmethod
    def get_academic_year_name() -> str:
        current_year = SchoolService.get_current_academic_year()
        return current_year.name if current_year else str(date.today().year)

    @staticmethod
    def _next_code(prefix: str, width: int, model, column) -> str:
        latest = (
            db.session.query(column)
            .filter(column.like(f"{prefix}%"))
            .order_by(column.desc())
            .first()
        )
        if latest:
            suffix = latest[0][len(prefix):]
            next_num = int(suffix) + 1
        else:
            next_num = 1
        return f"{prefix}{next_num:0{width}d}"

    @staticmethod
    def generate_student_code() -> str:
        year = datetime.now().year
        prefix = f"STU{year}"
        return SchoolService._next_code(prefix, 4, Student, Student.student_code)

    @staticmethod
    def generate_teacher_code() -> str:
        prefix = "TCH"
        return SchoolService._next_code(prefix, 4, Teacher, Teacher.teacher_code)

    @staticmethod
    def generate_receipt_number() -> str:
        year = datetime.now().year
        prefix = f"RCP{year}"
        return SchoolService._next_code(prefix, 5, FeePayment, FeePayment.receipt_number)

    @staticmethod
    def init_default_subjects() -> None:
        if Subject.query.count() > 0:
            return
        for code, name, levels in DEFAULT_SUBJECTS:
            db.session.add(Subject(subject_code=code, name=name, class_levels=levels))
        db.session.commit()

    @staticmethod
    def get_dashboard_stats() -> dict:
        current_year = SchoolService.get_current_academic_year()
        year_name = current_year.name if current_year else str(date.today().year)
        today = date.today()

        student_stats = db.session.query(
            func.count(Student.id).label("total"),
            func.sum(case((Student.status == "Active", 1), else_=0)).label("active"),
            func.sum(case((Student.bece_candidate == True, 1), else_=0)).label("bece"),  # noqa: E712
        ).one()

        teacher_count = Teacher.query.filter_by(status="Active").count()

        attendance_stats = db.session.query(
            func.sum(case((Attendance.status == "Present", 1), else_=0)).label("present"),
            func.sum(case((Attendance.status == "Absent", 1), else_=0)).label("absent"),
        ).filter(Attendance.attendance_date == today).one()

        total_fees_collected = (
            db.session.query(func.coalesce(func.sum(FeePayment.amount_paid), 0))
            .filter(FeePayment.academic_year == year_name)
            .scalar()
        )

        class_distribution = dict(
            db.session.query(Student.class_level, func.count(Student.id))
            .filter(Student.status == "Active")
            .group_by(Student.class_level)
            .all()
        )

        return {
            "active_students": int(student_stats.active or 0),
            "total_students": int(student_stats.total or 0),
            "active_teachers": teacher_count,
            "present_today": int(attendance_stats.present or 0),
            "absent_today": int(attendance_stats.absent or 0),
            "fees_collected": float(total_fees_collected or 0),
            "academic_year": year_name,
            "class_distribution": class_distribution,
            "bece_candidates": int(student_stats.bece or 0),
        }

    @staticmethod
    def search_students(
        query: str,
        status: Optional[str] = None,
        class_level: Optional[str] = None,
        stream: Optional[str] = None,
    ):
        q = Student.query
        if status:
            q = q.filter_by(status=status)
        if class_level:
            q = q.filter_by(class_level=class_level)
        if stream:
            q = q.filter_by(stream=stream)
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
        return q.order_by(Student.class_level, Student.stream, Student.name)

    @staticmethod
    def get_class_students(class_level: str, stream: str, active_only: bool = True) -> List[Student]:
        q = Student.query.filter_by(class_level=class_level, stream=stream)
        if active_only:
            q = q.filter_by(status="Active")
        return q.order_by(Student.name).all()

    @staticmethod
    def promote_students(student_ids: List[int], new_class_level: str, expected_class: str, expected_stream: str) -> int:
        if new_class_level not in VALID_CLASS_LEVELS:
            raise ValueError(f"Invalid class level: {new_class_level}")

        students = Student.query.filter(
            Student.id.in_(student_ids),
            Student.class_level == expected_class,
            Student.stream == expected_stream,
        ).all()

        if len(students) != len(student_ids):
            raise ValueError("One or more selected students do not belong to the specified class.")

        for student in students:
            student.class_level = new_class_level
            if new_class_level == "JHS 3":
                student.bece_candidate = True

        db.session.commit()
        return len(students)

    @staticmethod
    def get_subject_map() -> Dict[str, str]:
        return {s.subject_code: s.name for s in Subject.query.all()}

    @staticmethod
    def get_student_report_card(student_id: int, term: str, academic_year: str) -> dict:
        student = db.session.get(Student, student_id)
        if not student:
            from flask import abort
            abort(404)

        assessments = Assessment.query.filter_by(
            student_id=student_id, term=term, academic_year=academic_year
        ).all()
        subject_map = SchoolService.get_subject_map()

        results = []
        for assessment in assessments:
            results.append({
                "subject": subject_map.get(assessment.subject_code, assessment.subject_code),
                "subject_code": assessment.subject_code,
                "score": float(assessment.score),
                "max_score": float(assessment.max_score),
                "percentage": assessment.percentage,
                "grade": assessment.grade,
                "assessment_type": assessment.assessment_type,
            })

        avg = sum(r["percentage"] for r in results) / len(results) if results else 0

        attendance_stats = db.session.query(
            func.count(Attendance.id).label("total"),
            func.sum(case((Attendance.status == "Present", 1), else_=0)).label("present"),
        ).filter_by(student_id=student_id, term=term, academic_year=academic_year).one()

        attendance_total = int(attendance_stats.total or 0)
        present = int(attendance_stats.present or 0)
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
        student = db.session.get(Student, student_id)
        if not student:
            from flask import abort
            abort(404)

        fee_query = FeeStructure.query.filter_by(academic_year=academic_year)
        if term:
            fee_query = fee_query.filter(
                or_(FeeStructure.term == term, FeeStructure.term.is_(None))
            )

        applicable_fees = [
            f for f in fee_query.all()
            if f.class_level is None or f.class_level == student.class_level
        ]
        total_due = sum(float(f.amount) for f in applicable_fees if f.is_mandatory)

        payment_query = FeePayment.query.filter_by(student_id=student_id, academic_year=academic_year)
        if term:
            payment_query = payment_query.filter_by(term=term)
        total_paid = sum(float(p.amount_paid) for p in payment_query.all())

        return {
            "student": student,
            "total_due": total_due,
            "total_paid": total_paid,
            "balance": max(total_due - total_paid, 0),
            "applicable_fees": applicable_fees,
        }

    @staticmethod
    def get_fee_balances_batch(academic_year: str, term: Optional[str] = None) -> List[dict]:
        students = Student.query.filter_by(status="Active").order_by(Student.class_level, Student.name).all()
        if not students:
            return []

        fee_query = FeeStructure.query.filter_by(academic_year=academic_year)
        if term:
            fee_query = fee_query.filter(
                or_(FeeStructure.term == term, FeeStructure.term.is_(None))
            )
        all_fees = fee_query.all()

        payment_query = FeePayment.query.filter_by(academic_year=academic_year)
        if term:
            payment_query = payment_query.filter_by(term=term)
        payments_by_student: Dict[int, float] = {}
        for payment in payment_query.all():
            payments_by_student[payment.student_id] = (
                payments_by_student.get(payment.student_id, 0) + float(payment.amount_paid)
            )

        balances = []
        for student in students:
            applicable = [
                f for f in all_fees
                if f.class_level is None or f.class_level == student.class_level
            ]
            total_due = sum(float(f.amount) for f in applicable if f.is_mandatory)
            total_paid = payments_by_student.get(student.id, 0)
            balance = max(total_due - total_paid, 0)
            if balance > 0 or total_paid > 0:
                balances.append({
                    "student": student,
                    "total_due": total_due,
                    "total_paid": total_paid,
                    "balance": balance,
                    "applicable_fees": applicable,
                })
        return balances

    @staticmethod
    def get_attendance_report(class_level: str, stream: str, term: str, academic_year: str) -> List[dict]:
        students = SchoolService.get_class_students(class_level, stream)
        if not students:
            return []

        student_ids = [s.id for s in students]
        rows = db.session.query(
            Attendance.student_id,
            func.count(Attendance.id).label("total"),
            func.sum(case((Attendance.status == "Present", 1), else_=0)).label("present"),
            func.sum(case((Attendance.status == "Absent", 1), else_=0)).label("absent"),
            func.sum(case((Attendance.status == "Late", 1), else_=0)).label("late"),
        ).filter(
            Attendance.student_id.in_(student_ids),
            Attendance.term == term,
            Attendance.academic_year == academic_year,
        ).group_by(Attendance.student_id).all()

        stats_map = {row.student_id: row for row in rows}
        report_data = []
        for student in students:
            row = stats_map.get(student.id)
            total = int(row.total) if row else 0
            present = int(row.present or 0) if row else 0
            absent = int(row.absent or 0) if row else 0
            late = int(row.late or 0) if row else 0
            rate = round((present / total) * 100, 1) if total else 0
            report_data.append({
                "student": student,
                "total": total,
                "present": present,
                "absent": absent,
                "late": late,
                "rate": rate,
            })
        return report_data

    @staticmethod
    def get_attendance_for_date(student_ids: List[int], attendance_date: date) -> Dict[int, str]:
        if not student_ids:
            return {}
        records = Attendance.query.filter(
            Attendance.student_id.in_(student_ids),
            Attendance.attendance_date == attendance_date,
        ).all()
        return {r.student_id: r.status for r in records}

    @staticmethod
    def get_assessments_for_class(
        student_ids: List[int], subject_code: str, term: str, academic_year: str, assessment_type: str = "Exam"
    ) -> Dict[int, Assessment]:
        if not student_ids:
            return {}
        assessments = Assessment.query.filter(
            Assessment.student_id.in_(student_ids),
            Assessment.subject_code == subject_code,
            Assessment.term == term,
            Assessment.academic_year == academic_year,
            Assessment.assessment_type == assessment_type,
        ).all()
        return {a.student_id: a for a in assessments}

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
        valid_student_ids = {
            s.id for s in SchoolService.get_class_students(class_level, stream)
        }
        for student_id in records:
            if student_id not in valid_student_ids:
                raise ValueError("Invalid student submitted for this class.")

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
    def add_student_with_retry(student, max_attempts: int = 3) -> Student:
        for _ in range(max_attempts):
            student.student_code = SchoolService.generate_student_code()
            db.session.add(student)
            try:
                db.session.commit()
                return student
            except IntegrityError:
                db.session.rollback()
        raise RuntimeError("Could not generate a unique student code.")

    @staticmethod
    def add_payment_with_retry(payment, max_attempts: int = 3) -> FeePayment:
        for _ in range(max_attempts):
            payment.receipt_number = SchoolService.generate_receipt_number()
            db.session.add(payment)
            try:
                db.session.commit()
                return payment
            except IntegrityError:
                db.session.rollback()
        raise RuntimeError("Could not generate a unique receipt number.")

    @staticmethod
    def get_statistics() -> dict:
        stats = SchoolService.get_dashboard_stats()
        stats["stream_distribution"] = dict(
            db.session.query(Student.stream, func.count(Student.id))
            .filter(Student.status == "Active")
            .group_by(Student.stream)
            .all()
        )
        stats["subject_distribution"] = dict(
            db.session.query(Teacher.subject_specialization, func.count(Teacher.id))
            .filter(Teacher.status == "Active")
            .group_by(Teacher.subject_specialization)
            .all()
        )
        return stats
