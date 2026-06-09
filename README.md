# Ghana School Management System

A comprehensive, GES-aligned school management platform for Ghanaian basic schools — from KG1 through JHS 3. Built with Flask, SQLAlchemy, and a modern web interface.

![Ghana School Management System](https://img.shields.io/badge/GES-Aligned-green) ![Python](https://img.shields.io/badge/Python-3.8+-blue) ![Flask](https://img.shields.io/badge/Flask-3.0-lightgrey)

## Features

### Student Management
- Enrollment with Ghana region/district support
- Class levels: **KG1, KG2, Primary 1–6, JHS 1–3**
- Multi-stream support: **Stream A, B, C**
- Student promotion between class levels
- Status tracking: Active, Graduated, Transferred, Withdrawn, Suspended
- BECE candidate registration and index number tracking
- Parent/guardian contact management

### Teacher & Staff Management
- Teacher profiles with subject specialization and qualifications
- Class and subject assignments
- Class teacher designation

### Academic Management
- GES curriculum subjects pre-configured
- Three-term academic year (Term 1, Term 2, Term 3)
- Assessment recording (Exams, Class Tests, Projects)
- Automatic A–F grade calculation
- Printable report cards with attendance summary

### Attendance
- Daily attendance marking (Present, Absent, Late, Excused)
- Class/stream attendance reports
- Attendance rate tracking per student

### Fee Management (GHS)
- Configurable fee structures by class and term
- Fee categories: Tuition, PTA Levy, ICT Levy, Sports, etc.
- Payment recording (Cash, Mobile Money, Bank Transfer, Cheque)
- Printable receipts
- Outstanding balance reports

### Reports & Analytics
- Dashboard with real-time school statistics
- Class lists (printable)
- BECE candidate lists
- School-wide analytics by class, stream, and subject

### Security & Access Control
- Role-based authentication: **Admin, Teacher, Accountant, Parent**
- Parents can view their child's report card
- Secure password hashing

## Quick Start (Local)

### Requirements
- Python 3.8 or higher
- pip

### One-command start (Mac / Linux)

```bash
git clone https://github.com/loverjoy/SMS.git
cd SMS
chmod +x run_local.sh
./run_local.sh
```

Then open **http://127.0.0.1:5000** in your browser.

### Manual setup

```bash
git clone https://github.com/loverjoy/SMS.git
cd SMS
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

Open **http://127.0.0.1:5000** (or http://localhost:5000).

> **Note:** The Cloud Agent runs the app in a remote workspace. `localhost` in your browser only works when **you** start the server on your own machine using the steps above.

### Troubleshooting `ERR_CONNECTION_REFUSED`

1. Make sure `python3 app.py` is running in a terminal (you should see `Running on http://0.0.0.0:5000`).
2. Use **http://127.0.0.1:5000** instead of localhost if needed.
3. Check nothing else is using port 5000: `lsof -i :5000` (Mac/Linux) or `netstat -ano | findstr 5000` (Windows).
4. Try a different port: `PORT=8080 python3 app.py` then open http://127.0.0.1:8080

### Demo Accounts

| Role       | Username     | Password        |
|------------|--------------|-----------------|
| Admin      | `admin`      | `admin123`      |
| Teacher    | `kwame`      | `teacher123`    |
| Accountant | `accountant` | `accountant123` |
| Parent     | `parent`     | `parent123`     |

## CLI Demo (Legacy)

The original command-line demo is still available:

```bash
python3 school_management_system.py --demo
```

## Project Structure

```
├── app.py                      # Web application entry point
├── config.py                   # Application configuration
├── requirements.txt            # Python dependencies
├── school_management_system.py # Legacy CLI/API module
├── ghana_sms/
│   ├── app_factory.py          # Flask application factory
│   ├── constants.py            # GES constants and grading
│   ├── models.py               # SQLAlchemy database models
│   ├── services.py             # Business logic layer
│   ├── seed.py                 # Demo data seeder
│   └── routes/                 # Web route blueprints
├── templates/                  # Jinja2 HTML templates
├── static/css/                 # Stylesheets
└── tests/                      # Unit tests
```

## GES Curriculum Subjects

| Code | Subject                      | Levels                          |
|------|------------------------------|---------------------------------|
| MATH | Mathematics                  | All                             |
| ENG  | English Language             | All                             |
| SCI  | Integrated Science           | All                             |
| SOC  | Social Studies               | All                             |
| TWI  | Twi (Local Language)         | All                             |
| RME  | Religious & Moral Education  | All                             |
| ICT  | ICT                          | Primary 4+ and JHS              |
| CC   | Creative Arts                | All                             |
| PE   | Physical Education           | All                             |
| BDT  | Basic Design & Technology    | JHS only                        |
| HOME | Home Economics               | JHS only                        |
| FREN | French                       | JHS only                        |

## Grading System

| Percentage | Grade | Description |
|------------|-------|-------------|
| 80–100%    | A     | Excellent   |
| 70–79%     | B     | Very Good   |
| 60–69%     | C     | Good        |
| 50–59%     | D     | Credit      |
| 40–49%     | E     | Pass        |
| 0–39%      | F     | Fail        |

## Running Tests

```bash
python3 -m unittest tests.test_school_system -v
```

## Security

The application includes:

- **CSRF protection** on all POST forms (Flask-WTF)
- **Role-based access control** with `@roles_required()` decorators
- **Teacher class scoping** — teachers only access assigned classes
- **Multi-child parent accounts** via `parent_students` link table
- **Audit logging** for logins, student changes, payments, and promotions
- **Redis-backed rate limiting** (falls back to in-memory when Redis is unavailable)
- **Safe redirect validation** on login
- **Session cookie hardening** (`HttpOnly`, `SameSite`, secure in production)
- **Decimal money fields** to avoid floating-point rounding errors

## Database Migrations

Schema changes are managed with Flask-Migrate (Alembic):

```bash
export FLASK_APP=manage.py

# Generate a migration after model changes
FLASK_SKIP_DB_INIT=1 python3 -m flask db migrate -m "Describe change"

# Apply migrations
python3 -m flask db upgrade
```

Production auto-applies migrations when `AUTO_MIGRATE=true` (default in `ProductionConfig`).

## PostgreSQL & Redis (Production)

Start local PostgreSQL and Redis with Docker:

```bash
docker compose up -d
export DATABASE_URL="postgresql://ghana_sms:ghana_sms@localhost:5432/ghana_sms"
export REDIS_URL="redis://localhost:6379/0"
export FLASK_APP=manage.py
python3 -m flask db upgrade
python3 app.py
```

### Production deployment

Set these environment variables before going live:

```bash
export SECRET_KEY="your-long-random-secret"
export DATABASE_URL="postgresql://user:pass@host:5432/ghana_sms"
export REDIS_URL="redis://host:6379/0"
export SEED_DEMO_DATA=false
export SHOW_DEMO_CREDENTIALS=false
export AUTO_MIGRATE=true
```

Use `ProductionConfig` by passing it to `create_app(ProductionConfig)`.

### Deploy to Cloudflare

Run the Flask app on **Cloudflare Containers** (Gunicorn in Docker + Worker router). See **[docs/DEPLOY_CLOUDFLARE.md](docs/DEPLOY_CLOUDFLARE.md)** for full steps.

Quick start (requires Docker, Workers Paid plan, and PostgreSQL):

```bash
npm install
npx wrangler login
npx wrangler secret put SECRET_KEY
npx wrangler secret put DATABASE_URL
npm run deploy
```

## Configuration

Environment variables (optional):

| Variable                | Default                        | Description                         |
|-------------------------|--------------------------------|-------------------------------------|
| `SECRET_KEY`            | (dev key)                      | Flask session secret                |
| `DATABASE_URL`          | `sqlite:///ghana_school.db`    | Database connection (PostgreSQL recommended) |
| `REDIS_URL`             | (empty)                        | Redis URL for persistent rate limiting |
| `SCHOOL_NAME`           | Accra Model Basic School       | School display name                 |
| `SCHOOL_MOTTO`          | Excellence Through Discipline  | School motto                        |
| `PORT`                  | 5000                           | Server port                         |
| `SEED_DEMO_DATA`        | `true`                         | Seed demo users/data on start       |
| `SHOW_DEMO_CREDENTIALS` | `true`                         | Show demo passwords on login        |
| `AUTO_MIGRATE`          | `false`                        | Run `flask db upgrade` on startup   |
| `FLASK_SKIP_DB_INIT`    | —                              | Set to `1` when generating migrations |

## API Usage (Programmatic)

```python
from school_management_system import SchoolManagementSystem

sms = SchoolManagementSystem("my_school_data.json")
student = sms.add_student(
    name="John Doe",
    date_of_birth="2015-05-15",
    gender="Male",
    class_level="Primary 3",
    stream="A",
    parent_name="Mr. Doe",
    parent_contact="0244000001",
)
report = sms.get_student_report_card(student.student_id, "Term 1", 2024)
```

## License

Open source — available for educational institutions in Ghana.
