from datetime import date

from ghana_sms.constants import VALID_CLASS_LEVELS, VALID_STREAMS
from ghana_sms.extensions import db
from ghana_sms.models import (
    AcademicYear,
    Assessment,
    Attendance,
    ClassAssignment,
    FeePayment,
    FeeStructure,
    ParentStudent,
    Student,
    Teacher,
    User,
)
from ghana_sms.services import SchoolService


def seed_database() -> None:
    SchoolService.init_default_subjects()

    if User.query.filter_by(username="admin").first():
        return

    admin = User(
        username="admin",
        email="admin@school.edu.gh",
        full_name="System Administrator",
        role="admin",
        phone="0244000000",
    )
    admin.set_password("admin123")
    db.session.add(admin)

    accountant = User(
        username="accountant",
        email="bursar@school.edu.gh",
        full_name="Ama Bonsu",
        role="accountant",
        phone="0244111222",
    )
    accountant.set_password("accountant123")
    db.session.add(accountant)

    academic_year = AcademicYear(
        name="2025/2026",
        start_date=date(2025, 9, 1),
        end_date=date(2026, 7, 31),
        is_current=True,
        term1_start=date(2025, 9, 1),
        term1_end=date(2025, 12, 15),
        term2_start=date(2026, 1, 6),
        term2_end=date(2026, 4, 10),
        term3_start=date(2026, 4, 28),
        term3_end=date(2026, 7, 31),
    )
    db.session.add(academic_year)
    db.session.flush()

    teachers_data = [
        ("Kwame Mensah", "Mathematics", "0244123456", "kwame@school.edu.gh", "B.Ed Mathematics"),
        ("Akosua Osei", "English Language", "0244234567", "akosua@school.edu.gh", "M.A English"),
        ("Kofi Asante", "Integrated Science", "0244345678", "kofi@school.edu.gh", "B.Sc Science"),
        ("Ama Darko", "Social Studies", "0244456789", "ama@school.edu.gh", "B.A Social Studies"),
        ("Yaw Boateng", "ICT", "0244567890", "yaw@school.edu.gh", "B.Tech ICT"),
        ("Efua Adjei", "Twi (Local Language)", "0244678901", "efua@school.edu.gh", "B.Ed Twi"),
    ]

    teacher_users = []
    for name, subject, phone, email, qual in teachers_data:
        teacher = Teacher(
            teacher_code=SchoolService.generate_teacher_code(),
            name=name,
            subject_specialization=subject,
            phone=phone,
            email=email,
            qualification=qual,
        )
        db.session.add(teacher)
        db.session.flush()

        username = name.split()[0].lower()
        user = User(
            username=username,
            email=email,
            full_name=name,
            role="teacher",
            phone=phone,
            teacher_id=teacher.id,
        )
        user.set_password("teacher123")
        db.session.add(user)
        teacher_users.append((teacher, user))

    db.session.add(ClassAssignment(
        teacher_id=teacher_users[0][0].id, class_level="JHS 1", stream="A",
        subject_code="MATH", is_class_teacher=True,
    ))
    db.session.add(ClassAssignment(
        teacher_id=teacher_users[1][0].id, class_level="JHS 1", stream="A", subject_code="ENG",
    ))

    students_data = [
        ("John Doe", "2018-05-15", "Male", "KG1", "A", "Mr. Doe", "0244000001", "Greater Accra"),
        ("Mary Smith", "2018-06-20", "Female", "KG1", "A", "Mrs. Smith", "0244000002", "Ashanti"),
        ("Peter Johnson", "2018-07-10", "Male", "KG1", "B", "Mr. Johnson", "0244000003", "Western"),
        ("Grace Brown", "2018-08-05", "Female", "KG1", "B", "Mrs. Brown", "0244000004", "Eastern"),
        ("Michael Wilson", "2017-03-12", "Male", "Primary 1", "A", "Mr. Wilson", "0244000005", "Central"),
        ("Sarah Taylor", "2017-04-18", "Female", "Primary 1", "A", "Mrs. Taylor", "0244000006", "Northern"),
        ("David Anderson", "2017-05-22", "Male", "Primary 1", "B", "Mr. Anderson", "0244000007", "Volta"),
        ("Emily Thomas", "2017-06-30", "Female", "Primary 1", "C", "Mrs. Thomas", "0244000008", "Bono"),
        ("James Martin", "2013-01-15", "Male", "Primary 6", "A", "Mr. Martin", "0244000009", "Greater Accra"),
        ("Patricia Garcia", "2013-02-20", "Female", "Primary 6", "A", "Mrs. Garcia", "0244000010", "Ashanti"),
        ("Robert Martinez", "2013-03-25", "Male", "Primary 6", "B", "Mr. Martinez", "0244000011", "Western"),
        ("Linda Robinson", "2013-04-10", "Female", "Primary 6", "C", "Mrs. Robinson", "0244000012", "Eastern"),
        ("William Clark", "2012-05-15", "Male", "JHS 1", "A", "Mr. Clark", "0244000013", "Greater Accra"),
        ("Elizabeth Rodriguez", "2012-06-20", "Female", "JHS 1", "A", "Mrs. Rodriguez", "0244000014", "Ashanti"),
        ("Charles Lewis", "2012-07-25", "Male", "JHS 1", "B", "Mr. Lewis", "0244000015", "Central"),
        ("Barbara Lee", "2012-08-30", "Female", "JHS 1", "C", "Mrs. Lee", "0244000016", "Northern"),
        ("Joseph Walker", "2010-09-05", "Male", "JHS 3", "A", "Mr. Walker", "0244000017", "Greater Accra"),
        ("Susan Hall", "2010-10-10", "Female", "JHS 3", "A", "Mrs. Hall", "0244000018", "Ashanti"),
        ("Thomas Allen", "2010-11-15", "Male", "JHS 3", "B", "Mr. Allen", "0244000019", "Western"),
        ("Jessica Young", "2010-12-20", "Female", "JHS 3", "C", "Mrs. Young", "0244000020", "Eastern"),
    ]

    jhs_students = []
    for name, dob, gender, cls, stream, parent, contact, region in students_data:
        student = Student(
            student_code=SchoolService.generate_student_code(),
            name=name,
            date_of_birth=date.fromisoformat(dob),
            gender=gender,
            class_level=cls,
            stream=stream,
            parent_name=parent,
            parent_contact=contact,
            region=region,
            bece_candidate=(cls == "JHS 3"),
        )
        db.session.add(student)
        db.session.flush()
        if cls.startswith("JHS"):
            jhs_students.append(student)

    parent_user = User(
        username="parent",
        email="parent@email.com",
        full_name="Mr. Clark",
        role="parent",
        phone="0244000013",
        student_id=jhs_students[0].id if jhs_students else None,
    )
    parent_user.set_password("parent123")
    db.session.add(parent_user)
    db.session.flush()

    if jhs_students:
        for child in jhs_students[:2]:
            db.session.add(ParentStudent(
                user_id=parent_user.id,
                student_id=child.id,
                relationship_type="Parent",
            ))

    for cls in VALID_CLASS_LEVELS:
        for term in ["Term 1", "Term 2", "Term 3"]:
            db.session.add(FeeStructure(
                name=f"{cls} Tuition - {term}",
                category="Tuition",
                class_level=cls,
                amount=350.0 if "JHS" in cls else 250.0,
                term=term,
                academic_year="2025/2026",
                is_mandatory=True,
            ))
    db.session.add(FeeStructure(
        name="PTA Levy", category="PTA Levy", class_level=None,
        amount=50.0, term=None, academic_year="2025/2026", is_mandatory=True,
    ))

    for student in jhs_students[:4]:
        for subject_code, score in [("MATH", 78), ("ENG", 72), ("SCI", 85), ("SOC", 68)]:
            db.session.add(Assessment(
                student_id=student.id,
                subject_code=subject_code,
                term="Term 1",
                academic_year="2025/2026",
                score=score,
                assessment_type="Exam",
            ))

    today = date.today()
    for student in jhs_students[:6]:
        db.session.add(Attendance(
            student_id=student.id,
            attendance_date=today,
            status="Present",
            term="Term 2",
            academic_year="2025/2026",
        ))

    for student in jhs_students[:2]:
        db.session.add(FeePayment(
            student_id=student.id,
            amount_paid=400.0,
            payment_method="Mobile Money",
            receipt_number=SchoolService.generate_receipt_number(),
            term="Term 1",
            academic_year="2025/2026",
            remarks="Term 1 tuition payment",
        ))

    db.session.commit()
