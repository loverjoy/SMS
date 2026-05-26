#!/usr/bin/env python3
"""
Ghana School Management System
Supports multiple streams (A, B, C) and classes from KG to JHS 3
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional


class Student:
    """Represents a student in the school"""
    
    def __init__(self, student_id: str, name: str, date_of_birth: str, 
                 gender: str, class_level: str, stream: str, 
                 parent_name: str = "", parent_contact: str = ""):
        self.student_id = student_id
        self.name = name
        self.date_of_birth = date_of_birth
        self.gender = gender
        self.class_level = class_level
        self.stream = stream
        self.parent_name = parent_name
        self.parent_contact = parent_contact
        self.enrollment_date = datetime.now().strftime("%Y-%m-%d")
        self.status = "Active"
    
    def to_dict(self) -> dict:
        return {
            "student_id": self.student_id,
            "name": self.name,
            "date_of_birth": self.date_of_birth,
            "gender": self.gender,
            "class_level": self.class_level,
            "stream": self.stream,
            "parent_name": self.parent_name,
            "parent_contact": self.parent_contact,
            "enrollment_date": self.enrollment_date,
            "status": self.status
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        student = cls(
            data["student_id"], data["name"], data["date_of_birth"],
            data["gender"], data["class_level"], data["stream"],
            data.get("parent_name", ""), data.get("parent_contact", "")
        )
        student.enrollment_date = data.get("enrollment_date", "")
        student.status = data.get("status", "Active")
        return student
    
    def __str__(self):
        return f"{self.student_id} - {self.name} ({self.class_level}{self.stream})"


class Teacher:
    """Represents a teacher in the school"""
    
    def __init__(self, teacher_id: str, name: str, subject: str,
                 phone: str = "", email: str = "", qualification: str = ""):
        self.teacher_id = teacher_id
        self.name = name
        self.subject = subject
        self.phone = phone
        self.email = email
        self.qualification = qualification
        self.status = "Active"
        self.assigned_classes: List[str] = []
    
    def to_dict(self) -> dict:
        return {
            "teacher_id": self.teacher_id,
            "name": self.name,
            "subject": self.subject,
            "phone": self.phone,
            "email": self.email,
            "qualification": self.qualification,
            "status": self.status,
            "assigned_classes": self.assigned_classes
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        teacher = cls(
            data["teacher_id"], data["name"], data["subject"],
            data.get("phone", ""), data.get("email", ""), 
            data.get("qualification", "")
        )
        teacher.status = data.get("status", "Active")
        teacher.assigned_classes = data.get("assigned_classes", [])
        return teacher
    
    def __str__(self):
        return f"{self.teacher_id} - {self.name} ({self.subject})"


class Subject:
    """Represents a subject in the curriculum"""
    
    def __init__(self, subject_code: str, name: str, class_levels: List[str]):
        self.subject_code = subject_code
        self.name = name
        self.class_levels = class_levels
    
    def to_dict(self) -> dict:
        return {
            "subject_code": self.subject_code,
            "name": self.name,
            "class_levels": self.class_levels
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls(data["subject_code"], data["name"], data["class_levels"])


class Assessment:
    """Represents an assessment/exam result"""
    
    def __init__(self, assessment_id: str, student_id: str, subject_code: str,
                 term: str, year: int, score: float, max_score: float = 100):
        self.assessment_id = assessment_id
        self.student_id = student_id
        self.subject_code = subject_code
        self.term = term  # Term 1, Term 2, Term 3
        self.year = year
        self.score = score
        self.max_score = max_score
        self.date_recorded = datetime.now().strftime("%Y-%m-%d")
    
    def get_percentage(self) -> float:
        if self.max_score == 0:
            return 0
        return (self.score / self.max_score) * 100
    
    def get_grade(self) -> str:
        percentage = self.get_percentage()
        if percentage >= 80:
            return "A"
        elif percentage >= 70:
            return "B"
        elif percentage >= 60:
            return "C"
        elif percentage >= 50:
            return "D"
        elif percentage >= 40:
            return "E"
        else:
            return "F"
    
    def to_dict(self) -> dict:
        return {
            "assessment_id": self.assessment_id,
            "student_id": self.student_id,
            "subject_code": self.subject_code,
            "term": self.term,
            "year": self.year,
            "score": self.score,
            "max_score": self.max_score,
            "date_recorded": self.date_recorded
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        assessment = cls(
            data["assessment_id"], data["student_id"], data["subject_code"],
            data["term"], data["year"], data["score"], data.get("max_score", 100)
        )
        assessment.date_recorded = data.get("date_recorded", "")
        return assessment


class SchoolManagementSystem:
    """Main school management system"""
    
    VALID_CLASS_LEVELS = [
        "KG1", "KG2",
        "Primary 1", "Primary 2", "Primary 3", "Primary 4", "Primary 5", "Primary 6",
        "JHS 1", "JHS 2", "JHS 3"
    ]
    
    VALID_STREAMS = ["A", "B", "C"]
    
    VALID_TERMS = ["Term 1", "Term 2", "Term 3"]
    
    DEFAULT_SUBJECTS = [
        Subject("MATH", "Mathematics", VALID_CLASS_LEVELS),
        Subject("ENG", "English Language", VALID_CLASS_LEVELS),
        Subject("SCI", "Integrated Science", VALID_CLASS_LEVELS),
        Subject("SOC", "Social Studies", VALID_CLASS_LEVELS),
        Subject("TWI", "Twi (Local Language)", VALID_CLASS_LEVELS),
        Subject("RME", "Religious & Moral Education", VALID_CLASS_LEVELS),
        Subject("ICT", "ICT", ["Primary 4", "Primary 5", "Primary 6", "JHS 1", "JHS 2", "JHS 3"]),
        Subject("CC", "Creative Arts", VALID_CLASS_LEVELS),
        Subject("PE", "Physical Education", VALID_CLASS_LEVELS),
        Subject("BDT", "Basic Design & Technology", ["JHS 1", "JHS 2", "JHS 3"]),
        Subject("HOME", "Home Economics", ["JHS 1", "JHS 2", "JHS 3"]),
    ]
    
    def __init__(self, data_file: str = "school_data.json"):
        self.data_file = data_file
        self.students: Dict[str, Student] = {}
        self.teachers: Dict[str, Teacher] = {}
        self.subjects: Dict[str, Subject] = {}
        self.assessments: Dict[str, Assessment] = {}
        self.load_data()
        
        # Initialize default subjects if none exist
        if not self.subjects:
            for subject in self.DEFAULT_SUBJECTS:
                self.subjects[subject.subject_code] = subject
    
    def generate_student_id(self) -> str:
        """Generate unique student ID"""
        year = datetime.now().year
        count = len([s for s in self.students.values() if s.student_id.startswith(f"STU{year}")]) + 1
        return f"STU{year}{count:04d}"
    
    def generate_teacher_id(self) -> str:
        """Generate unique teacher ID"""
        count = len(self.teachers) + 1
        return f"TCH{count:04d}"
    
    def generate_assessment_id(self) -> str:
        """Generate unique assessment ID"""
        count = len(self.assessments) + 1
        return f"ASM{count:06d}"
    
    def add_student(self, name: str, date_of_birth: str, gender: str,
                   class_level: str, stream: str, parent_name: str = "",
                   parent_contact: str = "") -> Student:
        """Add a new student to the system"""
        if class_level not in self.VALID_CLASS_LEVELS:
            raise ValueError(f"Invalid class level. Must be one of: {self.VALID_CLASS_LEVELS}")
        if stream not in self.VALID_STREAMS:
            raise ValueError(f"Invalid stream. Must be one of: {self.VALID_STREAMS}")
        
        student_id = self.generate_student_id()
        student = Student(
            student_id, name, date_of_birth, gender, class_level, stream,
            parent_name, parent_contact
        )
        self.students[student_id] = student
        self.save_data()
        return student
    
    def add_teacher(self, name: str, subject: str, phone: str = "",
                   email: str = "", qualification: str = "") -> Teacher:
        """Add a new teacher to the system"""
        teacher_id = self.generate_teacher_id()
        teacher = Teacher(teacher_id, name, subject, phone, email, qualification)
        self.teachers[teacher_id] = teacher
        self.save_data()
        return teacher
    
    def assign_teacher_to_class(self, teacher_id: str, class_level: str, 
                                stream: str) -> bool:
        """Assign a teacher to a specific class and stream"""
        if teacher_id not in self.teachers:
            raise ValueError("Teacher not found")
        
        class_stream = f"{class_level} - Stream {stream}"
        teacher = self.teachers[teacher_id]
        
        if class_stream not in teacher.assigned_classes:
            teacher.assigned_classes.append(class_stream)
            self.save_data()
        return True
    
    def record_assessment(self, student_id: str, subject_code: str,
                         term: str, year: int, score: float,
                         max_score: float = 100) -> Assessment:
        """Record an assessment result for a student"""
        if student_id not in self.students:
            raise ValueError("Student not found")
        if subject_code not in self.subjects:
            raise ValueError("Subject not found")
        if term not in self.VALID_TERMS:
            raise ValueError(f"Invalid term. Must be one of: {self.VALID_TERMS}")
        
        assessment_id = self.generate_assessment_id()
        assessment = Assessment(
            assessment_id, student_id, subject_code, term, year, score, max_score
        )
        self.assessments[assessment_id] = assessment
        self.save_data()
        return assessment
    
    def get_student_report_card(self, student_id: str, term: str, 
                               year: int) -> dict:
        """Generate a report card for a student"""
        if student_id not in self.students:
            raise ValueError("Student not found")
        
        student = self.students[student_id]
        results = []
        
        for assessment in self.assessments.values():
            if (assessment.student_id == student_id and 
                assessment.term == term and 
                assessment.year == year):
                results.append({
                    "subject": self.subjects[assessment.subject_code].name,
                    "subject_code": assessment.subject_code,
                    "score": assessment.score,
                    "max_score": assessment.max_score,
                    "percentage": assessment.get_percentage(),
                    "grade": assessment.get_grade()
                })
        
        # Calculate overall performance
        if results:
            avg_percentage = sum(r["percentage"] for r in results) / len(results)
        else:
            avg_percentage = 0
        
        return {
            "student": student.to_dict(),
            "term": term,
            "year": year,
            "results": results,
            "average_percentage": avg_percentage,
            "overall_grade": self._percentage_to_grade(avg_percentage)
        }
    
    def _percentage_to_grade(self, percentage: float) -> str:
        """Convert percentage to overall grade"""
        if percentage >= 80:
            return "A - Excellent"
        elif percentage >= 70:
            return "B - Very Good"
        elif percentage >= 60:
            return "C - Good"
        elif percentage >= 50:
            return "D - Credit"
        elif percentage >= 40:
            return "E - Pass"
        else:
            return "F - Fail"
    
    def get_class_list(self, class_level: str, stream: str) -> List[Student]:
        """Get all students in a specific class and stream"""
        return [
            student for student in self.students.values()
            if student.class_level == class_level and student.stream == stream
        ]
    
    def get_all_streams_for_class(self, class_level: str) -> Dict[str, List[Student]]:
        """Get all students grouped by stream for a class level"""
        streams = {}
        for stream in self.VALID_STREAMS:
            students = self.get_class_list(class_level, stream)
            if students:
                streams[stream] = students
        return streams
    
    def search_students(self, query: str) -> List[Student]:
        """Search students by name or ID"""
        query = query.lower()
        return [
            student for student in self.students.values()
            if query in student.name.lower() or query in student.student_id.lower()
        ]
    
    def update_student_status(self, student_id: str, status: str) -> bool:
        """Update student status (Active, Graduated, Transferred, Withdrawn)"""
        if student_id not in self.students:
            raise ValueError("Student not found")
        
        valid_statuses = ["Active", "Graduated", "Transferred", "Withdrawn"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")
        
        self.students[student_id].status = status
        self.save_data()
        return True
    
    def save_data(self):
        """Save all data to JSON file"""
        data = {
            "students": {k: v.to_dict() for k, v in self.students.items()},
            "teachers": {k: v.to_dict() for k, v in self.teachers.items()},
            "subjects": {k: v.to_dict() for k, v in self.subjects.items()},
            "assessments": {k: v.to_dict() for k, v in self.assessments.items()}
        }
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_data(self):
        """Load all data from JSON file"""
        if not os.path.exists(self.data_file):
            return
        
        try:
            with open(self.data_file, 'r') as f:
                data = json.load(f)
            
            self.students = {
                k: Student.from_dict(v) for k, v in data.get("students", {}).items()
            }
            self.teachers = {
                k: Teacher.from_dict(v) for k, v in data.get("teachers", {}).items()
            }
            self.subjects = {
                k: Subject.from_dict(v) for k, v in data.get("subjects", {}).items()
            }
            self.assessments = {
                k: Assessment.from_dict(v) for k, v in data.get("assessments", {}).items()
            }
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error loading data: {e}")
    
    def get_statistics(self) -> dict:
        """Get school statistics"""
        total_students = len(self.students)
        active_students = len([s for s in self.students.values() if s.status == "Active"])
        
        # Students per class
        class_distribution = {}
        for class_level in self.VALID_CLASS_LEVELS:
            count = len([s for s in self.students.values() 
                        if s.class_level == class_level and s.status == "Active"])
            if count > 0:
                class_distribution[class_level] = count
        
        # Students per stream
        stream_distribution = {stream: 0 for stream in self.VALID_STREAMS}
        for student in self.students.values():
            if student.status == "Active":
                stream_distribution[student.stream] += 1
        
        # Teachers per subject
        subject_distribution = {}
        for teacher in self.teachers.values():
            if teacher.status == "Active":
                subject = teacher.subject
                subject_distribution[subject] = subject_distribution.get(subject, 0) + 1
        
        return {
            "total_students": total_students,
            "active_students": active_students,
            "total_teachers": len(self.teachers),
            "active_teachers": len([t for t in self.teachers.values() if t.status == "Active"]),
            "class_distribution": class_distribution,
            "stream_distribution": stream_distribution,
            "subject_distribution": subject_distribution
        }


def demo():
    """Demonstrate the school management system"""
    print("=" * 60)
    print("GHANA SCHOOL MANAGEMENT SYSTEM")
    print("=" * 60)
    
    # Initialize the system
    sms = SchoolManagementSystem("demo_school_data.json")
    
    # Add some teachers
    print("\n--- Adding Teachers ---")
    teachers = [
        ("Kwame Mensah", "Mathematics", "0244123456", "kwame@email.com", "B.Ed"),
        ("Akosua Osei", "English Language", "0244234567", "akosua@email.com", "M.A"),
        ("Kofi Asante", "Integrated Science", "0244345678", "kofi@email.com", "B.Sc"),
        ("Ama Darko", "Social Studies", "0244456789", "ama@email.com", "B.A"),
        ("Yaw Boateng", "ICT", "0244567890", "yaw@email.com", "B.Tech"),
    ]
    
    for name, subject, phone, email, qual in teachers:
        teacher = sms.add_teacher(name, subject, phone, email, qual)
        print(f"Added: {teacher}")
    
    # Add students to different classes and streams
    print("\n--- Adding Students ---")
    students_data = [
        # KG1 Stream A
        ("John Doe", "2018-05-15", "Male", "KG1", "A", "Mr. Doe", "0244000001"),
        ("Mary Smith", "2018-06-20", "Female", "KG1", "A", "Mrs. Smith", "0244000002"),
        # KG1 Stream B
        ("Peter Johnson", "2018-07-10", "Male", "KG1", "B", "Mr. Johnson", "0244000003"),
        ("Grace Brown", "2018-08-05", "Female", "KG1", "B", "Mrs. Brown", "0244000004"),
        
        # Primary 1 Stream A
        ("Michael Wilson", "2017-03-12", "Male", "Primary 1", "A", "Mr. Wilson", "0244000005"),
        ("Sarah Taylor", "2017-04-18", "Female", "Primary 1", "A", "Mrs. Taylor", "0244000006"),
        # Primary 1 Stream B
        ("David Anderson", "2017-05-22", "Male", "Primary 1", "B", "Mr. Anderson", "0244000007"),
        # Primary 1 Stream C
        ("Emily Thomas", "2017-06-30", "Female", "Primary 1", "C", "Mrs. Thomas", "0244000008"),
        
        # Primary 6 Stream A
        ("James Martin", "2013-01-15", "Male", "Primary 6", "A", "Mr. Martin", "0244000009"),
        ("Patricia Garcia", "2013-02-20", "Female", "Primary 6", "A", "Mrs. Garcia", "0244000010"),
        # Primary 6 Stream B
        ("Robert Martinez", "2013-03-25", "Male", "Primary 6", "B", "Mr. Martinez", "0244000011"),
        # Primary 6 Stream C
        ("Linda Robinson", "2013-04-10", "Female", "Primary 6", "C", "Mrs. Robinson", "0244000012"),
        
        # JHS 1 Stream A
        ("William Clark", "2012-05-15", "Male", "JHS 1", "A", "Mr. Clark", "0244000013"),
        ("Elizabeth Rodriguez", "2012-06-20", "Female", "JHS 1", "A", "Mrs. Rodriguez", "0244000014"),
        # JHS 1 Stream B
        ("Charles Lewis", "2012-07-25", "Male", "JHS 1", "B", "Mr. Lewis", "0244000015"),
        # JHS 1 Stream C
        ("Barbara Lee", "2012-08-30", "Female", "JHS 1", "C", "Mrs. Lee", "0244000016"),
        
        # JHS 3 Stream A (Graduating class)
        ("Joseph Walker", "2010-09-05", "Male", "JHS 3", "A", "Mr. Walker", "0244000017"),
        ("Susan Hall", "2010-10-10", "Female", "JHS 3", "A", "Mrs. Hall", "0244000018"),
        # JHS 3 Stream B
        ("Thomas Allen", "2010-11-15", "Male", "JHS 3", "B", "Mr. Allen", "0244000019"),
        # JHS 3 Stream C
        ("Jessica Young", "2010-12-20", "Female", "JHS 3", "C", "Mrs. Young", "0244000020"),
    ]
    
    for name, dob, gender, class_level, stream, parent, contact in students_data:
        student = sms.add_student(name, dob, gender, class_level, stream, parent, contact)
        print(f"Added: {student}")
    
    # Assign teachers to classes
    print("\n--- Assigning Teachers to Classes ---")
    sms.assign_teacher_to_class("TCH0001", "JHS 1", "A")  # Math teacher to JHS 1A
    sms.assign_teacher_to_class("TCH0002", "JHS 1", "A")  # English teacher to JHS 1A
    sms.assign_teacher_to_class("TCH0003", "Primary 6", "B")  # Science teacher to P6B
    print("Teachers assigned to classes successfully!")
    
    # Record some assessments
    print("\n--- Recording Assessments ---")
    jhs1a_students = [s for s in sms.students.values() 
                      if s.class_level == "JHS 1" and s.stream == "A"]
    
    for student in jhs1a_students[:2]:  # First 2 students
        # Math scores
        sms.record_assessment(student.student_id, "MATH", "Term 1", 2024, 75)
        sms.record_assessment(student.student_id, "MATH", "Term 2", 2024, 82)
        
        # English scores
        sms.record_assessment(student.student_id, "ENG", "Term 1", 2024, 68)
        sms.record_assessment(student.student_id, "ENG", "Term 2", 2024, 71)
        
        # Science scores
        sms.record_assessment(student.student_id, "SCI", "Term 1", 2024, 79)
        sms.record_assessment(student.student_id, "SCI", "Term 2", 2024, 85)
        
        print(f"Recorded assessments for {student.name}")
    
    # Display class lists
    print("\n--- Class Lists by Stream ---")
    for class_level in ["KG1", "Primary 1", "Primary 6", "JHS 1", "JHS 3"]:
        print(f"\n{class_level}:")
        streams = sms.get_all_streams_for_class(class_level)
        for stream, students in streams.items():
            print(f"  Stream {stream}: {len(students)} students")
            for student in students[:3]:  # Show first 3
                print(f"    - {student.name} ({student.student_id})")
            if len(students) > 3:
                print(f"    ... and {len(students) - 3} more")
    
    # Generate report card
    print("\n--- Sample Report Card ---")
    if jhs1a_students:
        student = jhs1a_students[0]
        report = sms.get_student_report_card(student.student_id, "Term 2", 2024)
        print(f"Student: {report['student']['name']}")
        print(f"Class: {report['student']['class_level']}{report['student']['stream']}")
        print(f"Term: {report['term']} {report['year']}")
        print(f"\nResults:")
        for result in report['results']:
            print(f"  {result['subject']}: {result['score']}/{result['max_score']} "
                  f"({result['percentage']:.1f}%) - Grade: {result['grade']}")
        print(f"\nAverage: {report['average_percentage']:.1f}%")
        print(f"Overall: {report['overall_grade']}")
    
    # Display statistics
    print("\n--- School Statistics ---")
    stats = sms.get_statistics()
    print(f"Total Students: {stats['total_students']}")
    print(f"Active Students: {stats['active_students']}")
    print(f"Total Teachers: {stats['total_teachers']}")
    print(f"\nStudents by Class:")
    for class_level, count in stats['class_distribution'].items():
        print(f"  {class_level}: {count}")
    print(f"\nStudents by Stream:")
    for stream, count in stats['stream_distribution'].items():
        print(f"  Stream {stream}: {count}")
    print(f"\nTeachers by Subject:")
    for subject, count in stats['subject_distribution'].items():
        print(f"  {subject}: {count}")
    
    # Search functionality
    print("\n--- Search Demo ---")
    search_results = sms.search_students("john")
    print(f"Search results for 'john': {len(search_results)} found")
    for student in search_results:
        print(f"  - {student.name} ({student.class_level}{student.stream})")
    
    print("\n" + "=" * 60)
    print("Demo completed successfully!")
    print(f"Data saved to: {sms.data_file}")
    print("=" * 60)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        demo()
    else:
        print("Ghana School Management System")
        print("Usage: python school_management_system.py --demo")
        print("\nFeatures:")
        print("  - Manage students (KG1 to JHS 3)")
        print("  - Support for multiple streams (A, B, C)")
        print("  - Teacher management")
        print("  - Subject management")
        print("  - Assessment recording")
        print("  - Report card generation")
        print("  - Search functionality")
        print("  - Statistics and analytics")
        print("\nRun with --demo flag to see a demonstration")
