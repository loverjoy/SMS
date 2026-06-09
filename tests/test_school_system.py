import unittest
from datetime import date

from config import TestConfig
from ghana_sms.app_factory import create_app
from ghana_sms.auth_utils import is_safe_redirect
from ghana_sms.constants import percentage_to_grade, overall_grade_label
from ghana_sms.extensions import db
from ghana_sms.models import Student, Assessment, User, FeePayment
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


class TestAuthUtils(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

    def test_safe_redirect_rejects_external_url(self):
        with self.app.test_request_context("/login?next=https://evil.com"):
            self.assertFalse(is_safe_redirect("https://evil.com"))

    def test_safe_redirect_allows_internal_path(self):
        with self.app.test_request_context("/login"):
            self.assertTrue(is_safe_redirect("/dashboard"))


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

    def _create_user(self, username, role, password="testpass", student_id=None):
        with self.app.app_context():
            user = User(username=username, full_name=username.title(), role=role, student_id=student_id)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id

    def _create_student(self, name="Test Student"):
        with self.app.app_context():
            student = Student(
                student_code=SchoolService.generate_student_code(),
                name=name,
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

    def _login(self, username, password="testpass"):
        return self.client.post("/login", data={"username": username, "password": password}, follow_redirects=True)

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

            results = SchoolService.search_students("kwame").all()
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

    def test_promote_students_validates_class_membership(self):
        student_id = self._create_student()
        with self.app.app_context():
            with self.assertRaises(ValueError):
                SchoolService.promote_students([student_id], "JHS 2", "Primary 6", "A")

    def test_promote_students_success(self):
        student_id = self._create_student()
        with self.app.app_context():
            count = SchoolService.promote_students([student_id], "JHS 2", "JHS 1", "A")
            self.assertEqual(count, 1)
            student = db.session.get(Student, student_id)
            self.assertEqual(student.class_level, "JHS 2")

    def test_admin_can_access_students_list(self):
        self._create_user("testadmin", "admin")
        self._login("testadmin")
        response = self.client.get("/students/")
        self.assertEqual(response.status_code, 200)

    def test_parent_cannot_access_students_list(self):
        student_id = self._create_student()
        self._create_user("parentuser", "parent", student_id=student_id)
        self._login("parentuser")
        response = self.client.get("/students/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_parent_cannot_view_other_student(self):
        student_a = self._create_student("Student A")
        student_b = self._create_student("Student B")
        self._create_user("parentuser", "parent", student_id=student_a)
        self._login("parentuser")
        response = self.client.get(f"/students/{student_b}", follow_redirects=False)
        self.assertEqual(response.status_code, 403)

    def test_parent_can_view_own_child(self):
        student_id = self._create_student()
        self._create_user("parentuser", "parent", student_id=student_id)
        self._login("parentuser")
        response = self.client.get(f"/students/{student_id}")
        self.assertEqual(response.status_code, 200)

    def test_parent_cannot_access_fee_balances(self):
        self._create_user("parentuser", "parent")
        self._login("parentuser")
        response = self.client.get("/fees/balances", follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_deactivated_user_cannot_login(self):
        with self.app.app_context():
            user = User(username="inactive", full_name="Inactive", role="teacher", is_active_user=False)
            user.set_password("testpass")
            db.session.add(user)
            db.session.commit()
        response = self.client.post("/login", data={"username": "inactive", "password": "testpass"})
        self.assertIn(b"Invalid username or password", response.data)

    def test_user_is_active_property(self):
        with self.app.app_context():
            user = User(username="active", full_name="Active", role="teacher", is_active_user=True)
            user.set_password("testpass")
            db.session.add(user)
            db.session.commit()
            self.assertTrue(user.is_active)


if __name__ == "__main__":
    unittest.main()
