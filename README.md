# Ghana School Management System

A comprehensive school management system designed for Ghanaian schools, supporting multiple streams (A, B, C) and classes from KG to JHS 3.

## Features

### Student Management
- **Class Levels**: KG1, KG2, Primary 1-6, JHS 1-3
- **Multiple Streams**: Support for Stream A, B, and C for each class level
- **Student Information**: Name, date of birth, gender, parent details, contact information
- **Status Tracking**: Active, Graduated, Transferred, Withdrawn
- **Unique ID Generation**: Automatic student ID generation (e.g., STU20240001)

### Teacher Management
- Teacher profiles with subject specialization
- Contact information and qualifications
- Class assignments (specific class and stream)
- Unique teacher ID generation (e.g., TCH0001)

### Subject Management
- Pre-configured Ghanaian curriculum subjects:
  - Mathematics
  - English Language
  - Integrated Science
  - Social Studies
  - Twi (Local Language)
  - Religious & Moral Education
  - ICT (Primary 4 onwards)
  - Creative Arts
  - Physical Education
  - Basic Design & Technology (JHS only)
  - Home Economics (JHS only)

### Assessment & Grading
- Record assessment scores for any subject
- Support for three terms (Term 1, Term 2, Term 3)
- Automatic grade calculation (A-F grading system)
- Percentage calculation
- Report card generation per term

### Reporting & Analytics
- Class lists by stream
- Student report cards with grades
- School-wide statistics:
  - Total and active students
  - Distribution by class level
  - Distribution by stream
  - Teachers per subject
- Search functionality (by name or ID)

### Data Persistence
- All data saved to JSON file
- Automatic data loading on startup
- Easy backup and restore

## Installation

No external dependencies required! The system uses only Python standard library modules.

**Requirements:**
- Python 3.6 or higher

## Usage

### Running the Demo

```bash
python3 school_management_system.py --demo
```

This will demonstrate all features with sample data including:
- Creating teachers
- Enrolling students in various classes and streams
- Assigning teachers to classes
- Recording assessments
- Generating report cards
- Displaying statistics

### Programmatic Usage

```python
from school_management_system import SchoolManagementSystem

# Initialize the system
sms = SchoolManagementSystem("my_school_data.json")

# Add a teacher
teacher = sms.add_teacher(
    name="Kwame Mensah",
    subject="Mathematics",
    phone="0244123456",
    email="kwame@email.com",
    qualification="B.Ed"
)

# Add a student
student = sms.add_student(
    name="John Doe",
    date_of_birth="2015-05-15",
    gender="Male",
    class_level="Primary 3",
    stream="A",
    parent_name="Mr. Doe",
    parent_contact="0244000001"
)

# Record an assessment
assessment = sms.record_assessment(
    student_id=student.student_id,
    subject_code="MATH",
    term="Term 1",
    year=2024,
    score=85
)

# Generate a report card
report = sms.get_student_report_card(
    student_id=student.student_id,
    term="Term 1",
    year=2024
)

# Get class list
students_in_class = sms.get_class_list("Primary 3", "A")

# Get all streams for a class
streams = sms.get_all_streams_for_class("Primary 3")

# Search for students
results = sms.search_students("john")

# Get school statistics
stats = sms.get_statistics()
```

## Class Structure

### Valid Class Levels
- **Kindergarten**: KG1, KG2
- **Primary**: Primary 1, Primary 2, Primary 3, Primary 4, Primary 5, Primary 6
- **Junior High**: JHS 1, JHS 2, JHS 3

### Valid Streams
- A
- B
- C

### Valid Terms
- Term 1
- Term 2
- Term 3

### Grading System
| Percentage | Grade | Description |
|------------|-------|-------------|
| 80-100%    | A     | Excellent   |
| 70-79%     | B     | Very Good   |
| 60-69%     | C     | Good        |
| 50-59%     | D     | Credit      |
| 40-49%     | E     | Pass        |
| 0-39%      | F     | Fail        |

## Data Storage

All data is stored in a JSON file (default: `school_data.json`). The file contains:
- Students
- Teachers
- Subjects
- Assessments

The data persists between sessions and can be easily backed up or transferred.

## API Reference

### SchoolManagementSystem Methods

#### Student Operations
- `add_student(name, dob, gender, class_level, stream, parent_name, parent_contact)` - Add new student
- `get_class_list(class_level, stream)` - Get all students in a class/stream
- `get_all_streams_for_class(class_level)` - Get students grouped by stream
- `search_students(query)` - Search by name or ID
- `update_student_status(student_id, status)` - Update student status

#### Teacher Operations
- `add_teacher(name, subject, phone, email, qualification)` - Add new teacher
- `assign_teacher_to_class(teacher_id, class_level, stream)` - Assign teacher to class

#### Assessment Operations
- `record_assessment(student_id, subject_code, term, year, score, max_score)` - Record assessment
- `get_student_report_card(student_id, term, year)` - Generate report card

#### Statistics
- `get_statistics()` - Get comprehensive school statistics

## Example Output

The demo produces output showing:
- Successfully added teachers and students
- Class distributions across streams
- Sample report cards with grades
- School statistics and analytics

## License

This project is open source and available for educational institutions in Ghana.

## Support

For questions or issues, please examine the code comments or run the demo to see examples of all features.
