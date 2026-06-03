# HRMS - Human Resource Management System

A feature-rich web-based Human Resource Management System built with Python Flask and Microsoft SQL Server, designed to streamline HR operations including employee management, attendance, payroll, performance reviews, recruitment, and training.

## Application Preview

![Dashboard](images/Screenshot%202026-06-03%20163327.png)

## Features

- **Dashboard** — Real-time metrics, department-wise statistics, pending leaves, open positions, and today's attendance
- **Employee Management** — Full CRUD operations with photo upload, role/department assignment, and manager hierarchy
- **Department & Role Management** — Create and manage organizational structure
- **Attendance Tracking** — Daily check-in/check-out with status (present, absent, late, half-day)
- **Leave Management** — Request submission with approval/rejection workflow and overlap detection
- **Payroll System** — Monthly payroll generation with automatic salary breakdown (basic, HRA, DA, allowances, deductions); bulk generation for all active employees
- **Performance Management** — Appraisal cycles with KPI-based evaluations and rating system
- **Recruitment** — Job postings, candidate applications, interview scheduling with pass/fail workflow
- **Training & Development** — Course management, employee enrollments, certifications tracking
- **Audit Logging** — Automatic audit trails via database triggers
- **Authentication** — Admin login with session-based security

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python (Flask 3.1) |
| Database | Microsoft SQL Server |
| ORM | pyodbc (raw SQL queries) |
| Frontend | HTML5, CSS3, JavaScript |
| Templating | Jinja2 (Flask) |

## Database Schema

MSSQL database with 16 fully normalized tables, triggers, views, and indexes:

- **Core**: `departments`, `roles`, `employees`
- **Recruitment**: `job_postings`, `applications`, `interviews`
- **Time & Attendance**: `attendance`, `leave_requests`
- **Payroll**: `salary_structures`, `payroll`
- **Performance**: `appraisal_cycles`, `appraisals`, `kpis`
- **Training**: `training_courses`, `enrollments`, `certifications`
- **Audit**: `audit_log`

Key database features:
- Triggers for auto-generated employee codes, audit logging, leave overlap validation, and updated_at timestamps
- Views for dashboard metrics, attendance summaries, payroll reports, and training statistics
- Comprehensive indexing strategy for query performance
- Foreign key relationships with cascading deletes and set-null actions

## Project Structure

```
hrms/
│
├── app.py                          # Flask application entry point (all routes)
├── seed.py                         # Database seeding script
├── requirements.txt                # Python dependencies
├── .gitignore                      # Git ignore rules
│
├── database/
│   └── schema.sql                  # Full MSSQL schema (tables, triggers, views, indexes)
│
├── static/
│   ├── css/
│   │   └── style.css               # Application stylesheet
│   ├── js/
│   │   └── main.js                 # Client-side JavaScript
│   └── uploads/
│       └── employees/              # Employee photo uploads
│
├── templates/
│   ├── base.html                   # Base layout template
│   ├── login.html                  # Admin login page
│   ├── dashboard.html              # Main dashboard
│   │
│   ├── departments/                # Department management views
│   │   ├── list.html
│   │   └── form.html
│   │
│   ├── roles/                      # Role management views
│   │   ├── list.html
│   │   └── form.html
│   │
│   ├── employees/                  # Employee management views
│   │   ├── list.html
│   │   ├── form.html
│   │   └── view.html
│   │
│   ├── attendance/                 # Attendance & leave views
│   │   ├── list.html
│   │   ├── form.html
│   │   ├── leaves.html
│   │   └── leave_form.html
│   │
│   ├── payroll/                    # Payroll management views
│   │   ├── list.html
│   │   └── form.html
│   │
│   ├── performance/                # Performance management views
│   │   ├── dashboard.html
│   │   ├── cycles.html
│   │   ├── cycle_form.html
│   │   ├── appraisals.html
│   │   └── appraisal_form.html
│   │
│   ├── recruitment/                # Recruitment management views
│   │   ├── dashboard.html
│   │   ├── job_postings.html
│   │   ├── job_posting_form.html
│   │   ├── applications.html
│   │   ├── application_form.html
│   │   ├── interviews.html
│   │   └── interview_form.html
│   │
│   ├── training/                   # Training management views
│   │   ├── dashboard.html
│   │   ├── courses.html
│   │   ├── course_form.html
│   │   ├── enrollments.html
│   │   ├── enrollment_form.html
│   │   ├── certifications.html
│   │   └── certification_form.html
│   │
│   └── roles/                      # Role management views
│       ├── list.html
│       └── form.html
│
└── docs/                           # Documentation
    ├── ERD.md
    ├── DATABASE_OVERVIEW.md
    ├── generate_erd.py
    ├── ERD.html
    ├── DB_DIAGRAM.html
    └── COMBINED.html
```

## How to Build & Run

### Requirements

- Python 3.10+
- Microsoft SQL Server (Express or higher)
- ODBC Driver 17 for SQL Server

### Setup

1. **Clone the repository**

```bash
git clone https://github.com/YOUR_USERNAME/hrms.git
cd hrms
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Configure database connection**

The app connects to SQL Server using the default connection string:
```
DRIVER={ODBC Driver 17 for SQL Server};SERVER=.\SQLEXPRESS;DATABASE=hrms;Trusted_Connection=yes;
```

Set a custom connection string via environment variable if needed:
```bash
set HRMS_DB_CONNECTION_STRING=DRIVER={ODBC Driver 17 for SQL Server};SERVER=YOUR_SERVER;DATABASE=hrms;Trusted_Connection=yes;
```

4. **Run the application**

```bash
python app.py
```

The server starts at `http://localhost:5000`.

5. **Initialize the database**

Navigate to `http://localhost:5000/init-db` — this creates the `hrms` database, all tables, triggers, views, and indexes.

6. **(Optional) Seed sample data**

```bash
python seed.py
```

### Login

- **Username**: `admin`
- **Password**: `admin123`

## Database Concepts Demonstrated

| Concept | Where Used |
|---------|------------|
| Database Normalization | 16 tables with proper foreign key relationships |
| Stored Procedures | `SCOPE_IDENTITY()` for auto-generated employee codes |
| Triggers | Audit logging, auto-code generation, leave overlap validation |
| Views | Dashboard metrics, attendance summaries, payroll reports |
| Indexing Strategy | Composite indexes for high-query tables |
| Cascade Operations | Referential integrity with ON DELETE CASCADE / SET NULL |
| Check Constraints | Domain integrity across all entities |
| JSON Export | Audit trail serialization via `FOR JSON PATH` |

## Authors

| Name | 
|------|
| Muhammad Hannan Najeeb |

Built as a Database Systems course project — all SQL schema, triggers, views, and application logic implemented from scratch.
