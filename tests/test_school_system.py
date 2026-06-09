import unittest
from datetime import date

from config import TestConfig
from ghana_sms.app_factory import create_app
from ghana_sms.auth_utils import is_safe_redirect, teacher_can_access_class
from ghana_sms.constants import percentage_to_grade, overall_grade_label
from ghana_sms.extensions import db
from ghana_sms.models import (
    Assessment, AuditLog, ClassAssignment, ParentStudent, Student, Teacher, User,
)
from ghana_sms.rate_limiter import RateLimiter
from ghana_sms.services import SchoolService


class TestGrading(unittest.TestCase):
    def test_percentage_to_grade(self):
        self.assertEqual(percentage_to_grade(85), "A")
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


class TestRateLimiter(unittest.TestCase):
    def test_memory_backend_rate_limiting(self):
        limiter = RateLimiter(redis_url=None)
        self.assertEqual(limiter.backend, "memory")
        key = "test-ip"
        for _ in range(5):
            limiter.record_failure(key)
        self.assertTrue(limiter.is_rate_limited(key))
        limiter.clear(key)
        self.assertFalse(limiter.is_rate_limited(key))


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

    def _create_user(self, username, role, password="testpass", student_id=None, teacher_id=None):
        with self.app.app_context():
            user = User(
                username=username,
                full_name=username.title(),
                role=role,
                student_id=student_id,
                teacher_id=teacher_id,
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id

    def _create_student(self, name="Test Student", class_level="JHS 1", stream="A"):
        with self.app.app_context():
            student = Student(
                student_code=SchoolService.generate_student_code(),
                name=name,
                date_of_birth=date(2012, 1, 1),
                gender="Male",
                class_level=class_level,
                stream=stream,
            )
            db.session.add(student)
            db.session.commit()
            return student.id

    def _create_teacher_with_assignment(self, class_level="JHS 1", stream="A"):
        with self.app.app_context():
            teacher = Teacher(
                teacher_code=SchoolService.generate_teacher_code(),
                name="Test Teacher",
                subject_specialization="Mathematics",
            )
            db.session.add(teacher)
            db.session.flush()
            db.session.add(ClassAssignment(
                teacher_id=teacher.id, class_level=class_level, stream=stream, subject_code="MATH",
            ))
            user = User(username="teacher1", full_name="Test Teacher", role="teacher", teacher_id=teacher.id)
            user.set_password("testpass")
            db.session.add(user)
            db.session.commit()
            return user.id, teacher.id

    def _login(self, username, password="testpass"):
        return self.client.post("/login", data={"username": username, "password": password}, follow_redirects=True)

    def test_parent_multi_child_access(self):
        child_a = self._create_student("Child A", "JHS 1", "A")
        child_b = self._create_student("Child B", "JHS 2", "B")
        child_c = self._create_student("Other Child", "JHS 3", "A")

        with self.app.app_context():
            user = User(username="parent1", full_name="Parent One", role="parent", student_id=child_a)
            user.set_password("testpass")
            db.session.add(user)
            db.session.flush()
            db.session.add(ParentStudent(user_id=user.id, student_id=child_a))
            db.session.add(ParentStudent(user_id=user.id, student_id=child_b))
            db.session.commit()

        self._login("parent1")
        self.assertEqual(self.client.get(f"/students/{child_a}").status_code, 200)
        self.assertEqual(self.client.get(f"/students/{child_b}").status_code, 200)
        self.assertEqual(self.client.get(f"/students/{child_c}").status_code, 403)

    def test_parent_sees_only_linked_children_in_list(self):
        child_a = self._create_student("Child A")
        self._create_student("Other Student")

        with self.app.app_context():
            user = User(username="parent1", full_name="Parent", role="parent")
            user.set_password("testpass")
            db.session.add(user)
            db.session.flush()
            db.session.add(ParentStudent(user_id=user.id, student_id=child_a))
            db.session.commit()

        self._login("parent1")
        response = self.client.get("/students/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Child A", response.data)
        self.assertNotIn(b"Other Student", response.data)

    def test_teacher_scoped_to_assigned_class(self):
        student_a = self._create_student("JHS 1A Student", "JHS 1", "A")
        student_b = self._create_student("JHS 1B Student", "JHS 1", "B")
        self._create_teacher_with_assignment("JHS 1", "A")

        self._login("teacher1")
        self.assertEqual(self.client.get(f"/students/{student_a}").status_code, 200)
        self.assertEqual(self.client.get(f"/students/{student_b}").status_code, 403)

    def test_teacher_cannot_mark_attendance_for_unassigned_class(self):
        self._create_teacher_with_assignment("JHS 1", "A")
        self._login("teacher1")
        response = self.client.get("/attendance/?class_level=JHS+1&stream=B", follow_redirects=False)
        self.assertEqual(response.status_code, 403)

    def test_audit_log_on_login(self):
        self._create_user("testadmin", "admin")
        self._login("testadmin")
        with self.app.app_context():
            logs = AuditLog.query.filter_by(action="login").all()
            self.assertGreaterEqual(len(logs), 1)

    def test_admin_audit_page(self):
        self._create_user("testadmin", "admin")
        self._login("testadmin")
        response = self.client.get("/admin/audit")
        self.assertEqual(response.status_code, 200)

    def test_non_admin_cannot_view_audit_log(self):
        self._create_user("teacher1", "teacher")
        self._login("teacher1")
        response = self.client.get("/admin/audit", follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_promote_students_validates_class_membership(self):
        student_id = self._create_student()
        with self.app.app_context():
            with self.assertRaises(ValueError):
                SchoolService.promote_students([student_id], "JHS 2", "Primary 6", "A")

    def test_deactivated_user_cannot_login(self):
        with self.app.app_context():
            user = User(username="inactive", full_name="Inactive", role="teacher", is_active_user=False)
            user.set_password("testpass")
            db.session.add(user)
            db.session.commit()
        response = self.client.post("/login", data={"username": "inactive", "password": "testpass"})
        self.assertIn(b"Invalid username or password", response.data)

    def test_teacher_can_access_class_helper(self):
        with self.app.app_context():
            teacher = Teacher(teacher_code="TCH9999", name="T", subject_specialization="Math")
            db.session.add(teacher)
            db.session.flush()
            db.session.add(ClassAssignment(teacher_id=teacher.id, class_level="JHS 1", stream="A"))
            user = User(username="t", full_name="T", role="teacher", teacher_id=teacher.id)
            user.set_password("testpass")
            db.session.add(user)
            db.session.commit()

            with self.app.test_request_context():
                from flask_login import login_user
                login_user(user)
                self.assertTrue(teacher_can_access_class("JHS 1", "A"))
                self.assertFalse(teacher_can_access_class("JHS 1", "B"))


if __name__ == "__main__":
    unittest.main()
