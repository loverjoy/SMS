"""Ghana-specific constants aligned with GES standards."""

VALID_CLASS_LEVELS = [
    "KG1", "KG2",
    "Primary 1", "Primary 2", "Primary 3", "Primary 4", "Primary 5", "Primary 6",
    "JHS 1", "JHS 2", "JHS 3",
]

VALID_STREAMS = ["A", "B", "C"]
VALID_TERMS = ["Term 1", "Term 2", "Term 3"]
VALID_GENDERS = ["Male", "Female"]
VALID_STUDENT_STATUSES = ["Active", "Graduated", "Transferred", "Withdrawn", "Suspended"]
VALID_ATTENDANCE_STATUSES = ["Present", "Absent", "Late", "Excused"]

GHANA_REGIONS = [
    "Greater Accra", "Ashanti", "Western", "Eastern", "Central", "Northern",
    "Volta", "Upper East", "Upper West", "Bono", "Bono East", "Ahafo",
    "Western North", "Oti", "Savannah", "North East",
]

DEFAULT_SUBJECTS = [
    ("MATH", "Mathematics", VALID_CLASS_LEVELS),
    ("ENG", "English Language", VALID_CLASS_LEVELS),
    ("SCI", "Integrated Science", VALID_CLASS_LEVELS),
    ("SOC", "Social Studies", VALID_CLASS_LEVELS),
    ("TWI", "Twi (Local Language)", VALID_CLASS_LEVELS),
    ("RME", "Religious & Moral Education", VALID_CLASS_LEVELS),
    ("ICT", "ICT", ["Primary 4", "Primary 5", "Primary 6", "JHS 1", "JHS 2", "JHS 3"]),
    ("CC", "Creative Arts", VALID_CLASS_LEVELS),
    ("PE", "Physical Education", VALID_CLASS_LEVELS),
    ("BDT", "Basic Design & Technology", ["JHS 1", "JHS 2", "JHS 3"]),
    ("HOME", "Home Economics", ["JHS 1", "JHS 2", "JHS 3"]),
    ("FREN", "French", ["JHS 1", "JHS 2", "JHS 3"]),
]

FEE_CATEGORIES = [
    "Tuition", "PTA Levy", "ICT Levy", "Sports Levy", "Examination Fee",
    "Library Fee", "Uniform", "Feeding", "Transport", "Other",
]

USER_ROLES = ["admin", "teacher", "accountant", "parent"]


def percentage_to_grade(percentage: float) -> str:
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B"
    if percentage >= 60:
        return "C"
    if percentage >= 50:
        return "D"
    if percentage >= 40:
        return "E"
    return "F"


def grade_description(grade: str) -> str:
    descriptions = {
        "A": "Excellent",
        "B": "Very Good",
        "C": "Good",
        "D": "Credit",
        "E": "Pass",
        "F": "Fail",
    }
    return descriptions.get(grade, "")


def overall_grade_label(percentage: float) -> str:
    grade = percentage_to_grade(percentage)
    return f"{grade} - {grade_description(grade)}"
