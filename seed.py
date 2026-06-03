import os
import re
from datetime import date, timedelta
from pathlib import Path
import pyodbc

DB_CONNECTION_STRING = os.environ.get(
    'HRMS_DB_CONNECTION_STRING',
    'DRIVER={ODBC Driver 17 for SQL Server};SERVER=.\\SQLEXPRESS;DATABASE=hrms;Trusted_Connection=yes;'
)
SCHEMA_PATH = Path(__file__).parent / 'database' / 'schema.sql'

def get_db():
    return pyodbc.connect(DB_CONNECTION_STRING)

def execute_script(conn, script):
    batches = re.split(r'\nGO\s*\n', script, flags=re.IGNORECASE)
    for batch in batches:
        batch = batch.strip()
        if batch:
            conn.execute(batch)

def seed():
    print("Connecting to SQL Server...")
    master_conn = pyodbc.connect(re.sub(r';DATABASE=[^;]+', ';DATABASE=master', DB_CONNECTION_STRING))
    master_conn.autocommit = True
    db_name = re.search(r'DATABASE=([^;]+)', DB_CONNECTION_STRING).group(1)
    master_conn.execute(f"IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = '{db_name}') CREATE DATABASE [{db_name}]")
    master_conn.close()
    print(f"Database '{db_name}' ready.")

    conn = pyodbc.connect(DB_CONNECTION_STRING)
    conn.autocommit = False
    schema = SCHEMA_PATH.read_text(encoding='utf-8')
    execute_script(conn, schema)
    conn.commit()
    print("Schema created.")

    cursor = conn.cursor()

    # Departments
    depts = [
        ('Engineering', 'Software development and IT operations'),
        ('Human Resources', 'Talent management and company culture'),
        ('Marketing', 'Brand management and lead generation'),
        ('Finance', 'Financial planning and accounting'),
        ('Sales', 'Revenue generation and client relationships'),
        ('Operations', 'Business operations and logistics'),
    ]
    for name, desc in depts:
        try:
            cursor.execute(
                "INSERT INTO departments (name, description) VALUES (?, ?)", name, desc
            )
        except Exception:
            pass

    # Roles
    roles = [
        ('Software Engineer', 'Develops and maintains software', 1, 60000, 120000),
        ('Senior Software Engineer', 'Leads technical projects', 1, 100000, 160000),
        ('HR Coordinator', 'Handles HR operations', 2, 40000, 60000),
        ('Marketing Specialist', 'Executes marketing campaigns', 3, 45000, 75000),
        ('Accountant', 'Manages financial records', 4, 45000, 70000),
        ('Sales Representative', 'Generates sales leads', 5, 35000, 80000),
        ('Operations Manager', 'Oversees daily operations', 6, 60000, 100000),
        ('HR Manager', 'Leads HR department', 2, 70000, 100000),
        ('DevOps Engineer', 'Manages CI/CD and infrastructure', 1, 80000, 140000),
    ]
    for role in roles:
        try:
            cursor.execute(
                "INSERT INTO roles (title, description, department_id, salary_min, salary_max) VALUES (?, ?, ?, ?, ?)",
                role
            )
        except Exception:
            pass

    # Employees
    employees = [
        ('EMP0001', 'John', 'Smith', 'john.smith@company.com', '555-0101', '2020-01-15', 1, 1, None, 95000, 'active'),
        ('EMP0002', 'Jane', 'Doe', 'jane.doe@company.com', '555-0102', '2019-03-20', 2, 8, None, 85000, 'active'),
        ('EMP0003', 'Bob', 'Johnson', 'bob.johnson@company.com', '555-0103', '2021-06-10', 1, 2, 1, 130000, 'active'),
        ('EMP0004', 'Alice', 'Williams', 'alice.williams@company.com', '555-0104', '2022-02-01', 3, 4, None, 55000, 'active'),
        ('EMP0005', 'Charlie', 'Brown', 'charlie.brown@company.com', '555-0105', '2020-09-15', 4, 5, None, 60000, 'active'),
        ('EMP0006', 'Diana', 'Prince', 'diana.prince@company.com', '555-0106', '2023-01-10', 5, 6, None, 50000, 'active'),
        ('EMP0007', 'Edward', 'Norton', 'edward.norton@company.com', '555-0107', '2021-11-20', 6, 7, None, 75000, 'active'),
        ('EMP0008', 'Fiona', 'Apple', 'fiona.apple@company.com', '555-0108', '2022-07-05', 1, 9, 1, 110000, 'active'),
        ('EMP0009', 'George', 'Lucas', 'george.lucas@company.com', '555-0109', '2023-04-01', 2, 3, 2, 45000, 'active'),
        ('EMP0010', 'Helen', 'Mirren', 'helen.mirren@company.com', '555-0110', '2020-12-01', 3, 4, 4, 60000, 'active'),
    ]
    for emp in employees:
        try:
            cursor.execute(
                "INSERT INTO employees (employee_code, first_name, last_name, email, phone, hire_date, department_id, role_id, manager_id, salary, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", emp
            )
        except Exception:
            pass

    # Update department managers
    cursor.execute("UPDATE departments SET manager_id = 1 WHERE id = 1")
    cursor.execute("UPDATE departments SET manager_id = 2 WHERE id = 2")

    # Job Postings
    postings = [
        ('Senior DevOps Engineer', 'Looking for an experienced DevOps engineer', 1, 9,
         '5+ years experience, AWS, Docker, K8s', 'New York', 'open', '2025-01-01', '2025-06-30'),
        ('Marketing Manager', 'Lead our marketing team', 3, 4,
         '7+ years experience in marketing', 'Remote', 'open', '2025-02-01', '2025-05-30'),
        ('Junior Accountant', 'Entry level accounting position', 4, 5,
         'Recent accounting graduate', 'Chicago', 'open', '2025-03-01', '2025-05-15'),
    ]
    for p in postings:
        cursor.execute(
            "INSERT INTO job_postings (title, description, department_id, role_id, requirements, location, status, posted_date, closing_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", p
        )

    # Applications
    apps = [
        (1, 'Tom Hardy', 'tom.hardy@email.com', '555-0201', '10 years in DevOps', 'submitted'),
        (1, 'Sarah Connor', 'sarah.connor@email.com', '555-0202', '8 years cloud infrastructure', 'shortlisted'),
        (2, 'Peter Parker', 'peter.parker@email.com', '555-0203', 'Marketing graduate', 'submitted'),
    ]
    for a in apps:
        cursor.execute(
            "INSERT INTO applications (job_posting_id, candidate_name, candidate_email, candidate_phone, resume_text, status) "
            "VALUES (?, ?, ?, ?, ?, ?)", a
        )

    # Interviews
    try:
        cursor.execute(
            "INSERT INTO interviews (application_id, interviewer_id, interview_date, mode, feedback, rating, result) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            2, 1, '2025-03-15 10:00:00', 'online', 'Strong candidate', 4, 'pass'
        )
    except Exception:
        pass

    # Attendance (last 30 days for each employee)
    today = date.today()
    for emp_id in range(1, 11):
        for day_offset in range(30):
            d = today - timedelta(days=day_offset)
            if d.weekday() >= 5:
                status = 'weekend'
                check_in = None
                check_out = None
            elif day_offset % 7 == 0:
                status = 'absent'
                check_in = None
                check_out = None
            elif day_offset % 5 == 0:
                status = 'late'
                check_in = '09:30'
                check_out = '18:00'
            else:
                status = 'present'
                check_in = '08:45'
                check_out = '17:30'
            try:
                cursor.execute(
                    "INSERT INTO attendance (employee_id, date, check_in, check_out, status) VALUES (?, ?, ?, ?, ?)",
                    emp_id, d.isoformat(), check_in, check_out, status
                )
            except Exception:
                pass

    # Leave Requests
    leaves = [
        (3, 'annual', today.isoformat(), (today + timedelta(days=2)).isoformat(), 'Vacation', 'approved', 1),
        (4, 'sick', (today - timedelta(days=5)).isoformat(), (today - timedelta(days=3)).isoformat(), 'Feeling unwell', 'approved', 2),
        (5, 'personal', (today + timedelta(days=10)).isoformat(), (today + timedelta(days=11)).isoformat(), 'Personal matter', 'pending', None),
    ]
    for l in leaves:
        try:
            cursor.execute(
                "INSERT INTO leave_requests (employee_id, leave_type, start_date, end_date, reason, status, approved_by) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)", l
            )
        except Exception:
            pass

    # Payroll (last 3 months)
    for emp_id in range(1, 11):
        salary_row = cursor.execute("SELECT salary FROM employees WHERE id = ?", emp_id).fetchone()
        if salary_row:
            salary = salary_row[0]
            for m in [1, 2, 3]:
                basic = salary * 0.4
                hra = salary * 0.2
                da_val = salary * 0.1
                ta = 5000
                ma = 3000
                oa = 2000
                total_allowances = hra + da_val + ta + ma + oa
                deductions = salary * 0.05
                gross = basic + total_allowances
                net = gross - deductions
                try:
                    cursor.execute(
                        "INSERT INTO payroll (employee_id, month, year, basic_pay, hra, da, travel_allowance, "
                        "medical_allowance, other_allowances, total_allowances, deductions, gross_pay, net_pay, status) "
                        "VALUES (?, ?, 2025, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'paid')",
                        emp_id, m, basic, hra, da_val, ta, ma, oa, total_allowances, deductions, gross, net
                    )
                except Exception:
                    pass

    # Appraisal Cycles
    try:
        cursor.execute(
            "INSERT INTO appraisal_cycles (name, start_date, end_date, status) VALUES (?, ?, ?, ?)",
            'Q1 2025 Review', '2025-01-01', '2025-03-31', 'completed'
        )
    except Exception:
        pass
    try:
        cursor.execute(
            "INSERT INTO appraisal_cycles (name, start_date, end_date, status) VALUES (?, ?, ?, ?)",
            'Q2 2025 Review', '2025-04-01', '2025-06-30', 'active'
        )
    except Exception:
        pass

    # Appraisals
    appraisals_data = [
        (1, 1, 3, 4.5, 'Excellent performance this quarter', 'completed'),
        (2, 1, 1, 4.0, 'Great leadership', 'completed'),
        (3, 1, 1, 4.2, 'Strong technical contributions', 'completed'),
        (4, 1, 2, 3.8, 'Good marketing results', 'completed'),
    ]
    for a in appraisals_data:
        try:
            cursor.execute(
                "INSERT INTO appraisals (employee_id, cycle_id, reviewer_id, overall_rating, comments, status) "
                "VALUES (?, ?, ?, ?, ?, ?)", a
            )
        except Exception:
            pass

    # KPIs
    kpis_data = [
        (1, 'Code Quality', 1.0, 4.5, 'Clean code'),
        (1, 'Delivery Speed', 1.0, 4.0, 'Met all deadlines'),
        (1, 'Team Collaboration', 1.0, 5.0, 'Excellent teamwork'),
        (2, 'Team Management', 1.0, 4.0, 'Good leadership'),
        (3, 'Technical Skills', 1.0, 4.5, 'Strong architect'),
    ]
    for k in kpis_data:
        cursor.execute(
            "INSERT INTO kpis (appraisal_id, kpi_name, kpi_weight, score, comments) VALUES (?, ?, ?, ?, ?)", k
        )

    # Training Courses
    courses = [
        ('AWS Cloud Practitioner', 'Introduction to AWS cloud services', 'Dr. Cloud', 16, 30, 'active'),
        ('Leadership 101', 'Fundamentals of team leadership', 'Prof. Lead', 8, 25, 'active'),
        ('Advanced Python', 'Deep dive into Python programming', 'Dr. Code', 24, 20, 'active'),
        ('Data Analysis with SQL', 'SQL for data analysis', 'Analyst Pro', 12, 30, 'active'),
    ]
    for c in courses:
        cursor.execute(
            "INSERT INTO training_courses (name, description, instructor, duration_hours, max_participants, status) "
            "VALUES (?, ?, ?, ?, ?, ?)", c
        )

    # Enrollments
    enrollments_data = [
        (3, 1, 'enrolled'),
        (8, 1, 'completed'),
        (1, 2, 'enrolled'),
        (5, 3, 'in_progress'),
        (9, 4, 'enrolled'),
    ]
    for e in enrollments_data:
        try:
            cursor.execute(
                "INSERT INTO enrollments (employee_id, course_id, status) VALUES (?, ?, ?)", e
            )
        except Exception:
            pass

    # Certifications
    certs = [
        (3, 'AWS Solutions Architect', 'Amazon Web Services', '2024-06-15', '2027-06-15'),
        (8, 'Kubernetes Administrator', 'CNCF', '2024-08-01', '2026-08-01'),
        (1, 'PMP Certification', 'PMI', '2023-05-10', '2026-05-10'),
    ]
    for cert in certs:
        cursor.execute(
            "INSERT INTO certifications (employee_id, name, issuing_authority, issue_date, expiry_date) "
            "VALUES (?, ?, ?, ?, ?)", cert
        )

    conn.commit()
    conn.close()
    print("Seed data inserted successfully!")

if __name__ == '__main__':
    seed()
