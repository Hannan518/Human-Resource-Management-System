# HRMS Database — Architecture & Concepts

## Where Triggers, Views, Indexes, and Stored Procedures Apply

---

## 1. TRIGGERS

Triggers are **automatic SQL procedures** that fire when data is modified in a table. They enforce business rules without requiring application-level code changes.

| Trigger Name | Table | When It Fires | What It Does | UI / Backend Mapping |
|---|---|---|---|---|
| `trg_employees_update` | employees | AFTER UPDATE | Sets `updated_at = GETDATE()` automatically | Any time an employee is edited via **Edit Employee** → `app.py:edit_employee()` |
| `trg_departments_update` | departments | AFTER UPDATE | Sets `updated_at = GETDATE()` automatically | Any time a department is edited → `edit_department()` |
| `trg_appraisals_update` | appraisals | AFTER UPDATE | Sets `updated_at = GETDATE()` automatically | When a performance review is updated → `edit_appraisal()` |
| `trg_audit_employee_insert` | employees | AFTER INSERT | Logs new employee data into `audit_log` with JSON snapshot | Creating an employee → `create_employee()` |
| `trg_audit_employee_update` | employees | AFTER UPDATE | Logs old vs new salary/status/department/role into `audit_log` | Editing an employee → `edit_employee()` |
| `trg_audit_employee_delete` | employees | AFTER DELETE | Logs deleted employee info into `audit_log` | When an employee is terminated → `delete_employee()` (sets status to 'terminated' — not a DELETE, so this trigger doesn't fire here; it's for hard deletes) |
| `trg_employee_generate_code` | employees | AFTER INSERT | Auto-generates `employee_code = 'EMP0001'` if no code provided | Creating an employee without entering a code → `create_employee()` |
| `trg_leave_no_overlap` | leave_requests | AFTER INSERT | Prevents overlapping leave dates for the same employee | Submitting a leave request → `create_leave()`. If dates overlap, RAISERROR fires and the insert is rolled back |
| `trg_application_hired_on_interview` | interviews | AFTER UPDATE | Auto-updates application status to 'hired' when interview result = 'pass' | An interviewer marks an interview as "pass" → `edit_interview()` |

### How it works end-to-end (example):
1. **UI**: User fills the "Edit Employee" form and clicks Update
2. **Backend**: `app.py:edit_employee()` runs `UPDATE employees SET ... WHERE id=?`
3. **Trigger**: `trg_employees_update` automatically sets `updated_at = GETDATE()`
4. **Trigger**: `trg_audit_employee_update` writes old and new values to `audit_log`
5. **Result**: The employee profile page shows the updated data, and an audit trail exists

---

## 2. VIEWS

Views are **virtual tables** that present a customized query result. They simplify complex JOINs and aggregate queries for the application layer.

| View Name | What It Returns | Used In (UI Page) | Backend Route (app.py) |
|---|---|---|---|
| `v_dashboard_metrics` | KPI counts: active employees, open positions, pending leaves, etc. | **Dashboard** — the 6 metric cards at the top | `dashboard()` → `SELECT * FROM v_dashboard_metrics` |
| `v_employee_count_by_dept` | Department name + employee count | **Dashboard** — "Employees by Department" bar chart | `dashboard()` → `SELECT * FROM v_employee_count_by_dept` |
| `v_dept_salary_expenditure` | Department name + total salary spend + avg salary | **Dashboard** — "Salary Expenditure by Department" doughnut chart | `dashboard()` → `SELECT * FROM v_dept_salary_expenditure` |
| `v_open_positions` | Open job postings with application counts | **Dashboard** — "Open Positions" table + **Recruitment Overview** | `dashboard()`, `recruitment_dashboard()` → `SELECT * FROM v_open_positions` |
| `v_monthly_attendance` | Per-employee monthly attendance summary (present/absent/late/half-day counts) | *(Not directly used in current UI — available for reporting)* | Not queried yet |
| `v_payroll_summary` | Payroll totals grouped by department and month | *(Not directly used — available for future payroll reports)* | Not queried yet |
| `v_leave_balance` | Days taken per leave type per employee | *(Not directly used — available for leave balance reporting)* | Not queried yet |
| `v_training_stats` | Course-wise enrollment, completion, and dropout rates | **Training Dashboard** — statistics display | `training_dashboard()` → `SELECT * FROM v_training_stats` |

### How it works end-to-end (example):
1. **UI**: Dashboard page loads the "Employees by Department" Chart.js bar chart
2. **Frontend**: Template renders `const deptLabels = {{ dept_counts | map(attribute='department') | list | tojson }}`
3. **Backend**: `dashboard()` calls `query_db("SELECT * FROM v_employee_count_by_dept")`
4. **View**: Executes the underlying JOIN + GROUP BY query across `departments` and `employees` tables
5. **Database**: Returns pre-joined, pre-aggregated data — the app doesn't need to write complex SQL

---

## 3. INDEXES

Indexes **speed up data retrieval** at the cost of slightly slower writes. They're created on columns used in WHERE clauses, JOINs, and ORDER BY.

| Index Name | Table | Column(s) | Which Queries It Speeds Up |
|---|---|---|---|
| `idx_employees_department` | employees | department_id | Filtering employees by department in list/view pages |
| `idx_employees_role` | employees | role_id | Filtering employees by role |
| `idx_employees_manager` | employees | manager_id | Finding direct reports under a manager |
| `idx_employees_status` | employees | status | Dashboard KPI: "active employees" count |
| `idx_employees_hire_date` | employees | hire_date | Sorting employees by hire date |
| `idx_attendance_employee` | attendance | employee_id | Employee view page: loading recent attendance |
| `idx_attendance_date` | attendance | date | Dashboard: today's attendance |
| `idx_attendance_emp_date` | attendance | employee_id, date | Unique check + upsert for attendance records |
| `idx_leave_employee` | leave_requests | employee_id | Employee view: loading leave history |
| `idx_leave_status` | leave_requests | status | Dashboard: pending leaves count |
| `idx_leave_dates` | leave_requests | start_date, end_date | Leave overlap validation trigger |
| `idx_payroll_employee` | payroll | employee_id | Employee view: loading payroll history |
| `idx_payroll_month_year` | payroll | month, year | Payroll list page: sorting by period |
| `idx_payroll_status` | payroll | status | Dashboard: payrolls-to-approve count |
| `idx_job_postings_status` | job_postings | status | Dashboard: open positions count |
| `idx_applications_job` | applications | job_posting_id | Recruitment: applications per posting |
| `idx_applications_status` | applications | status | Recruitment dashboard: application counts by status |
| `idx_interviews_application` | interviews | application_id | Unique constraint on application FK |
| `idx_appraisals_employee` | appraisals | employee_id | Employee view: appraisal history |
| `idx_appraisals_cycle` | appraisals | cycle_id | Performance: filtering appraisals by cycle |
| `idx_enrollments_employee` | enrollments | employee_id | Employee view: training enrollments |
| `idx_enrollments_course` | enrollments | course_id | Course detail: enrolled employees |
| `idx_certifications_employee` | certifications | employee_id | Employee view: certifications |

### UI impact:
- **Every page load** uses multiple indexes. For example, loading the **Employee List** page uses `idx_employees_status` (filter active), `idx_employees_department` (JOIN departments), etc.
- Without indexes, each query would do a full table scan, which becomes slow as data grows.

---

## 4. STORED PROCEDURES

MSSQL has native stored procedures, but **this application does not use them**. Instead, all database logic is implemented in **two layers**:

### Why no stored procedures?
1. **SQLite heritage** — SQLite has limited stored procedure support, so the original design put logic in Python
2. **Maintainability** — Business logic in application code is easier to version control, test, and debug

### How the application compensates:
| Stored Procedure Pattern | Application Equivalent | Location |
|---|---|---|
| `sp_generate_payroll_all` | Python loop in Flask route | `app.py:generate_all_payroll()` — iterates active employees, calculates salary components, and inserts payroll records |
| `sp_calculate_payroll_totals` | Python arithmetic in route | `app.py:create_payroll()` — computes basic_pay, HRA, DA, allowances, deductions, gross, and net |
| Data validation | SQL CHECK constraints + triggers | `schema.sql` — e.g., `ck_leave_dates CHECK (end_date >= start_date)` |
| Audit logging | MSSQL triggers | `trg_audit_employee_*` triggers in `schema.sql` |

### If you want to add stored procedures:
You can add them to `schema.sql` and call them via `cursor.execute("EXEC sp_name ?", args)` in `app.py`.

---

## 5. HOW THE LAYERS CONNECT

```
Browser (HTML + Chart.js)
       │
       ▼
Flask App (app.py) — Routes handle HTTP requests
       │
       ▼
query_db() / execute_db() — Wrapper functions using pyodbc
       │
       ▼
MSSQL Database
  ├── Tables (16) — Store data
  ├── Views (8) — Simplify queries for dashboard/reports
  ├── Triggers (9) — Enforce rules & audit automatically
  └── Indexes (25+) — Speed up lookups
```

### Example: What happens when you click "Departments" in the sidebar:

1. **Browser**: GET `/departments`
2. **Flask Route**: `list_departments()` in `app.py:76`
3. **Python**: Calls `query_db("SELECT d.*, e.first_name + ' ' + e.last_name AS manager_name, (SELECT COUNT(*) FROM employees WHERE department_id = d.id AND status = 'active') AS emp_count FROM departments d LEFT JOIN employees e ON d.manager_id = e.id ORDER BY d.name")`
4. **pyodbc**: Sends the SQL to MSSQL via ODBC driver
5. **MSSQL**: Optimizer uses indexes to join `departments` and `employees`, runs the subquery
6. **Result**: List of `pyodbc.Row` objects returned to Flask
7. **Template**: `departments/list.html` renders `<table>` rows with Jinja2
8. **Browser**: User sees the department list with employee counts
