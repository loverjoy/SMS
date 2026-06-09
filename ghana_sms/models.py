from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from sqlalchemy import Numeric, Index

from ghana_sms.extensions import db
from ghana_sms.constants import percentage_to_grade


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="teacher")
    phone = db.Column(db.String(20), nullable=True)
    is_active_user = db.Column(db.Boolean, default=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id"), nullable=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=True)  # legacy single-child link

    teacher = db.relationship("Teacher", back_populates="user_account", uselist=False)
    student = db.relationship("Student", back_populates="parent_user", uselist=False, foreign_keys=[student_id])
    parent_links = db.relationship("ParentStudent", back_populates="parent", cascade="all, delete-orphan")

    def linked_student_ids(self) -> list:
        if not self.is_parent:
            return []
        ids = [link.student_id for link in self.parent_links]
        if self.student_id and self.student_id not in ids:
            ids.append(self.student_id)
        return ids

    def linked_students(self):
        ids = self.linked_student_ids()
        if not ids:
            return []
        return Student.query.filter(Student.id.in_(ids)).order_by(Student.name).all()

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_teacher(self) -> bool:
        return self.role == "teacher"

    @property
    def is_accountant(self) -> bool:
        return self.role == "accountant"

    @property
    def is_parent(self) -> bool:
        return self.role == "parent"

    @property
    def is_active(self) -> bool:
        return bool(self.is_active_user)


class AcademicYear(TimestampMixin, db.Model):
    __tablename__ = "academic_years"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False, unique=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_current = db.Column(db.Boolean, default=False)
    term1_start = db.Column(db.Date, nullable=True)
    term1_end = db.Column(db.Date, nullable=True)
    term2_start = db.Column(db.Date, nullable=True)
    term2_end = db.Column(db.Date, nullable=True)
    term3_start = db.Column(db.Date, nullable=True)
    term3_end = db.Column(db.Date, nullable=True)


class Subject(TimestampMixin, db.Model):
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    subject_code = db.Column(db.String(10), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    class_levels = db.Column(db.JSON, nullable=False, default=list)


class Teacher(TimestampMixin, db.Model):
    __tablename__ = "teachers"

    id = db.Column(db.Integer, primary_key=True)
    teacher_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    subject_specialization = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    qualification = db.Column(db.String(100), nullable=True)
    staff_id = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), default="Active")
    hire_date = db.Column(db.Date, default=date.today)

    user_account = db.relationship("User", back_populates="teacher", uselist=False)
    class_assignments = db.relationship("ClassAssignment", back_populates="teacher", cascade="all, delete-orphan")


class ClassAssignment(TimestampMixin, db.Model):
    __tablename__ = "class_assignments"

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id"), nullable=False)
    class_level = db.Column(db.String(20), nullable=False)
    stream = db.Column(db.String(5), nullable=False)
    subject_code = db.Column(db.String(10), nullable=True)
    is_class_teacher = db.Column(db.Boolean, default=False)

    teacher = db.relationship("Teacher", back_populates="class_assignments")

    __table_args__ = (
        db.UniqueConstraint("teacher_id", "class_level", "stream", "subject_code", name="uq_teacher_class_subject"),
    )


class Student(TimestampMixin, db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    student_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    class_level = db.Column(db.String(20), nullable=False, index=True)
    stream = db.Column(db.String(5), nullable=False, index=True)
    region = db.Column(db.String(50), nullable=True)
    district = db.Column(db.String(80), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    parent_name = db.Column(db.String(150), nullable=True)
    parent_contact = db.Column(db.String(20), nullable=True)
    parent_email = db.Column(db.String(120), nullable=True)
    emergency_contact = db.Column(db.String(20), nullable=True)
    enrollment_date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20), default="Active", index=True)
    bece_candidate = db.Column(db.Boolean, default=False)
    bece_index_number = db.Column(db.String(30), nullable=True)
    medical_notes = db.Column(db.Text, nullable=True)

    parent_user = db.relationship(
        "User", back_populates="student", uselist=False, foreign_keys="User.student_id"
    )
    parent_links = db.relationship("ParentStudent", back_populates="student", cascade="all, delete-orphan")
    assessments = db.relationship("Assessment", back_populates="student", cascade="all, delete-orphan")
    attendance_records = db.relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    fee_payments = db.relationship("FeePayment", back_populates="student", cascade="all, delete-orphan")

    @property
    def age(self) -> int:
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    @property
    def class_display(self) -> str:
        return f"{self.class_level} - Stream {self.stream}"


class Assessment(TimestampMixin, db.Model):
    __tablename__ = "assessments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    subject_code = db.Column(db.String(10), nullable=False)
    term = db.Column(db.String(10), nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    assessment_type = db.Column(db.String(30), default="Exam")
    score = db.Column(db.Float, nullable=False)
    max_score = db.Column(db.Float, default=100)
    date_recorded = db.Column(db.Date, default=date.today)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    remarks = db.Column(db.String(255), nullable=True)

    student = db.relationship("Student", back_populates="assessments")

    __table_args__ = (
        db.UniqueConstraint(
            "student_id", "subject_code", "term", "academic_year", "assessment_type",
            name="uq_assessment_student_subject_term",
        ),
        Index("ix_assessment_student_term", "student_id", "academic_year", "term"),
    )

    @property
    def percentage(self) -> float:
        if not self.max_score:
            return 0.0
        return round((self.score / self.max_score) * 100, 1)

    @property
    def grade(self) -> str:
        return percentage_to_grade(self.percentage)


class Attendance(TimestampMixin, db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    attendance_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)
    term = db.Column(db.String(10), nullable=True)
    academic_year = db.Column(db.String(20), nullable=True)
    remarks = db.Column(db.String(255), nullable=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    student = db.relationship("Student", back_populates="attendance_records")

    __table_args__ = (
        db.UniqueConstraint("student_id", "attendance_date", name="uq_student_attendance_date"),
        Index("ix_attendance_student_term", "student_id", "academic_year", "term"),
    )


class FeeStructure(TimestampMixin, db.Model):
    __tablename__ = "fee_structures"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    class_level = db.Column(db.String(20), nullable=True)
    amount = db.Column(Numeric(10, 2), nullable=False)
    term = db.Column(db.String(10), nullable=True)
    academic_year = db.Column(db.String(20), nullable=False)
    is_mandatory = db.Column(db.Boolean, default=True)
    description = db.Column(db.String(255), nullable=True)


class FeePayment(TimestampMixin, db.Model):
    __tablename__ = "fee_payments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    fee_structure_id = db.Column(db.Integer, db.ForeignKey("fee_structures.id"), nullable=True)
    amount_paid = db.Column(Numeric(10, 2), nullable=False)
    payment_date = db.Column(db.Date, default=date.today)
    payment_method = db.Column(db.String(30), default="Cash")
    receipt_number = db.Column(db.String(30), unique=True, nullable=False)
    term = db.Column(db.String(10), nullable=True)
    academic_year = db.Column(db.String(20), nullable=False)
    remarks = db.Column(db.String(255), nullable=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    student = db.relationship("Student", back_populates="fee_payments")
    fee_structure = db.relationship("FeeStructure")

    __table_args__ = (
        Index("ix_fee_payment_year_student", "academic_year", "student_id"),
    )


class ParentStudent(TimestampMixin, db.Model):
    """Links parent/guardian accounts to one or more students."""

    __tablename__ = "parent_students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    relationship_type = db.Column(db.String(30), default="Parent")

    parent = db.relationship("User", back_populates="parent_links")
    student = db.relationship("Student", back_populates="parent_links")

    __table_args__ = (
        db.UniqueConstraint("user_id", "student_id", name="uq_parent_student"),
    )


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    action = db.Column(db.String(50), nullable=False, index=True)
    entity_type = db.Column(db.String(50), nullable=False, index=True)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    user = db.relationship("User")
