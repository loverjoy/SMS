import unittest
from datetime import date

from config import TestConfig
from ghana_sms.app_factory import create_app
from ghana_sms.constants import percentage_to_grade, overall_grade_label
from ghana_sms.extensions import db
from ghana_sms.models import Student, Assessment, User
from ghana_sms.services import SchoolService


class TestGrading(unittest.TestCase):
    def test_percentage_to_grade(self):
        self.assertEqual(percentage_to_grade(85), "A")
        self.assertEqual(percentage_to_grade(75), "B")
        self.assertEqual(percentage_to_grade(65), "C")
        self.assertEqual(percentage_to_grade(55), "D")
        self.assertEqual(percentage_to_grade(45), "E")
        self.assertEqual(percentage_to_grade(30), "F")

    def test_overall_grade_label(self):
        self.assertIn("Excellent", overall_grade_label(90))


class TestSchoolSystem(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

        with self.app.app_context():
            db.drop_all()
            db.create_all()
            SchoolService.init_default_subjects()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _create_student(self):
        with self.app.app_context():
            student = Student(
                student_code=SchoolService.generate_student_code(),
                name="Test Student",
                date_of_birth=date(2012, 1, 1),
                gender="Male",
                class_level="JHS 1",
                stream="A",
                parent_name="Test Parent",
                parent_contact="0244000000",
            )
            db.session.add(student)
            db.session.commit()
            return student.id

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Ghana School Management System", response.data)

    def test_login_page(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)

    def test_dashboard_requires_login(self):
        response = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_add_and_search_student(self):
        with self.app.app_context():
            student = Student(
                student_code=SchoolService.generate_student_code(),
                name="Kwame Asante",
                date_of_birth=date(2013, 5, 15),
                gender="Male",
                class_level="Primary 6",
                stream="B",
            )
            db.session.add(student)
            db.session.commit()

            results = SchoolService.search_students("kwame")
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].name, "Kwame Asante")

    def test_report_card_generation(self):
        student_id = self._create_student()
        with self.app.app_context():
            db.session.add(Assessment(
                student_id=student_id,
                subject_code="MATH",
                term="Term 1",
                academic_year="2025/2026",
                score=78,
            ))
            db.session.commit()

            report = SchoolService.get_student_report_card(student_id, "Term 1", "2025/2026")
            self.assertEqual(report["average_percentage"], 78.0)
            self.assertEqual(len(report["results"]), 1)

    def test_promote_students(self):
        student_id = self._create_student()
        with self.app.app_context():
            count = SchoolService.promote_students([student_id], "JHS 2")
            self.assertEqual(count, 1)
            student = Student.query.get(student_id)
            self.assertEqual(student.class_level, "JHS 2")

    def test_admin_login_and_students_page(self):
        with self.app.app_context():
            admin = User(
                username="testadmin",
                full_name="Test Admin",
                role="admin",
            )
            admin.set_password("testpass")
            db.session.add(admin)
            db.session.commit()

        self.client.post("/login", data={"username": "testadmin", "password": "testpass"})
        response = self.client.get("/students/")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
