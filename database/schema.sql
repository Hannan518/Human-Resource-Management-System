-- ============================================================
-- HUMAN RESOURCE MANAGEMENT SYSTEM - MSSQL Database Schema
-- ============================================================

-- ============================================================
-- 1. DEPARTMENTS
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='departments' AND xtype='U')
CREATE TABLE departments (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX),
    manager_id INT,
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_departments_name UNIQUE (name)
);

-- ============================================================
-- 2. ROLES
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='roles' AND xtype='U')
CREATE TABLE roles (
    id INT IDENTITY(1,1) PRIMARY KEY,
    title NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX),
    department_id INT NOT NULL,
    salary_min FLOAT,
    salary_max FLOAT,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_roles_department FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE CASCADE
);

-- ============================================================
-- 3. EMPLOYEES
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='employees' AND xtype='U')
CREATE TABLE employees (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_code NVARCHAR(20) NOT NULL,
    first_name NVARCHAR(100) NOT NULL,
    last_name NVARCHAR(100) NOT NULL,
    email NVARCHAR(255) NOT NULL,
    phone NVARCHAR(20),
    hire_date DATE NOT NULL,
    department_id INT NOT NULL,
    role_id INT NOT NULL,
    manager_id INT,
    salary FLOAT NOT NULL DEFAULT 0,
    status NVARCHAR(20) NOT NULL DEFAULT 'active',
    photo NVARCHAR(500),
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_employees_code UNIQUE (employee_code),
    CONSTRAINT uq_employees_email UNIQUE (email),
    CONSTRAINT ck_employees_status CHECK (status IN ('active', 'inactive', 'terminated', 'on_leave')),
    CONSTRAINT fk_employees_department FOREIGN KEY (department_id) REFERENCES departments(id),
    CONSTRAINT fk_employees_role FOREIGN KEY (role_id) REFERENCES roles(id),
    CONSTRAINT fk_employees_manager FOREIGN KEY (manager_id) REFERENCES employees(id) ON DELETE NO ACTION
);

-- ============================================================
-- 4. JOB POSTINGS (Recruitment)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='job_postings' AND xtype='U')
CREATE TABLE job_postings (
    id INT IDENTITY(1,1) PRIMARY KEY,
    title NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX),
    department_id INT NOT NULL,
    role_id INT,
    requirements NVARCHAR(MAX),
    location NVARCHAR(255),
    status NVARCHAR(20) NOT NULL DEFAULT 'open',
    posted_date DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    closing_date DATE,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_job_status CHECK (status IN ('open', 'closed', 'filled', 'cancelled')),
    CONSTRAINT fk_job_department FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE NO ACTION,
    CONSTRAINT fk_job_role FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE SET NULL
);

-- ============================================================
-- 5. APPLICATIONS (Recruitment)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='applications' AND xtype='U')
CREATE TABLE applications (
    id INT IDENTITY(1,1) PRIMARY KEY,
    job_posting_id INT NOT NULL,
    candidate_name NVARCHAR(255) NOT NULL,
    candidate_email NVARCHAR(255) NOT NULL,
    candidate_phone NVARCHAR(20),
    resume_text NVARCHAR(MAX),
    status NVARCHAR(20) NOT NULL DEFAULT 'submitted',
    applied_date DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_app_status CHECK (status IN ('submitted', 'screened', 'shortlisted', 'rejected', 'hired')),
    CONSTRAINT fk_app_job FOREIGN KEY (job_posting_id) REFERENCES job_postings(id) ON DELETE CASCADE
);

-- ============================================================
-- 6. INTERVIEWS (Recruitment)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='interviews' AND xtype='U')
CREATE TABLE interviews (
    id INT IDENTITY(1,1) PRIMARY KEY,
    application_id INT NOT NULL,
    interviewer_id INT,
    interview_date DATETIME2 NOT NULL,
    mode NVARCHAR(20) DEFAULT 'in_person',
    feedback NVARCHAR(MAX),
    rating INT,
    result NVARCHAR(10),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_interview_application UNIQUE (application_id),
    CONSTRAINT ck_interview_mode CHECK (mode IN ('in_person', 'online', 'phone')),
    CONSTRAINT ck_interview_rating CHECK (rating >= 1 AND rating <= 5),
    CONSTRAINT ck_interview_result CHECK (result IN ('pass', 'fail', 'hold')),
    CONSTRAINT fk_interview_application FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE,
    CONSTRAINT fk_interview_employee FOREIGN KEY (interviewer_id) REFERENCES employees(id) ON DELETE SET NULL
);

-- ============================================================
-- 7. ATTENDANCE
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='attendance' AND xtype='U')
CREATE TABLE attendance (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    date DATE NOT NULL,
    check_in TIME,
    check_out TIME,
    status NVARCHAR(20) NOT NULL DEFAULT 'present',
    notes NVARCHAR(MAX),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_attendance_employee_date UNIQUE (employee_id, date),
    CONSTRAINT ck_attendance_status CHECK (status IN ('present', 'absent', 'late', 'half_day', 'holiday', 'weekend')),
    CONSTRAINT fk_attendance_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- ============================================================
-- 8. LEAVE REQUESTS
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='leave_requests' AND xtype='U')
CREATE TABLE leave_requests (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    leave_type NVARCHAR(20) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    reason NVARCHAR(MAX),
    status NVARCHAR(20) NOT NULL DEFAULT 'pending',
    approved_by INT,
    approved_at DATETIME2,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_leave_type CHECK (leave_type IN ('annual', 'sick', 'personal', 'maternity', 'paternity', 'other')),
    CONSTRAINT ck_leave_status CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
    CONSTRAINT ck_leave_dates CHECK (end_date >= start_date),
    CONSTRAINT fk_leave_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    CONSTRAINT fk_leave_approved_by FOREIGN KEY (approved_by) REFERENCES employees(id) ON DELETE NO ACTION
);

-- ============================================================
-- 9. SALARY STRUCTURES (Payroll)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='salary_structures' AND xtype='U')
CREATE TABLE salary_structures (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    basic_percent FLOAT NOT NULL DEFAULT 40,
    hra_percent FLOAT NOT NULL DEFAULT 20,
    da_percent FLOAT NOT NULL DEFAULT 10,
    travel_allowance FLOAT DEFAULT 0,
    medical_allowance FLOAT DEFAULT 0,
    other_allowances FLOAT DEFAULT 0,
    deduction_percent FLOAT DEFAULT 5,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_salary_structure_name UNIQUE (name)
);

-- ============================================================
-- 10. PAYROLL
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='payroll' AND xtype='U')
CREATE TABLE payroll (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    month INT NOT NULL,
    year INT NOT NULL,
    basic_pay FLOAT NOT NULL,
    hra FLOAT DEFAULT 0,
    da FLOAT DEFAULT 0,
    travel_allowance FLOAT DEFAULT 0,
    medical_allowance FLOAT DEFAULT 0,
    other_allowances FLOAT DEFAULT 0,
    total_allowances FLOAT DEFAULT 0,
    deductions FLOAT DEFAULT 0,
    gross_pay FLOAT NOT NULL,
    net_pay FLOAT NOT NULL,
    status NVARCHAR(20) NOT NULL DEFAULT 'generated',
    generated_date DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    paid_date DATE,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_payroll_employee_month_year UNIQUE (employee_id, month, year),
    CONSTRAINT ck_payroll_month CHECK (month >= 1 AND month <= 12),
    CONSTRAINT ck_payroll_status CHECK (status IN ('generated', 'approved', 'paid')),
    CONSTRAINT fk_payroll_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- ============================================================
-- 11. APPRAISAL CYCLES (Performance)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='appraisal_cycles' AND xtype='U')
CREATE TABLE appraisal_cycles (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status NVARCHAR(20) NOT NULL DEFAULT 'planned',
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_cycle_status CHECK (status IN ('planned', 'active', 'completed', 'cancelled')),
    CONSTRAINT ck_cycle_dates CHECK (end_date > start_date)
);

-- ============================================================
-- 12. APPRAISALS (Performance)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='appraisals' AND xtype='U')
CREATE TABLE appraisals (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    cycle_id INT NOT NULL,
    reviewer_id INT NOT NULL,
    overall_rating FLOAT,
    comments NVARCHAR(MAX),
    status NVARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_appraisal_employee_cycle UNIQUE (employee_id, cycle_id),
    CONSTRAINT ck_appraisal_rating CHECK (overall_rating >= 0 AND overall_rating <= 5),
    CONSTRAINT ck_appraisal_status CHECK (status IN ('pending', 'in_progress', 'completed')),
    CONSTRAINT fk_appraisal_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    CONSTRAINT fk_appraisal_cycle FOREIGN KEY (cycle_id) REFERENCES appraisal_cycles(id) ON DELETE CASCADE,
    CONSTRAINT fk_appraisal_reviewer FOREIGN KEY (reviewer_id) REFERENCES employees(id)
);

-- ============================================================
-- 13. KPIs (Performance)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='kpis' AND xtype='U')
CREATE TABLE kpis (
    id INT IDENTITY(1,1) PRIMARY KEY,
    appraisal_id INT NOT NULL,
    kpi_name NVARCHAR(255) NOT NULL,
    kpi_weight FLOAT NOT NULL DEFAULT 1.0,
    score FLOAT,
    comments NVARCHAR(MAX),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_kpi_weight CHECK (kpi_weight > 0),
    CONSTRAINT ck_kpi_score CHECK (score >= 0 AND score <= 5),
    CONSTRAINT fk_kpi_appraisal FOREIGN KEY (appraisal_id) REFERENCES appraisals(id) ON DELETE CASCADE
);

-- ============================================================
-- 14. TRAINING COURSES
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='training_courses' AND xtype='U')
CREATE TABLE training_courses (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX),
    instructor NVARCHAR(255),
    duration_hours FLOAT NOT NULL,
    max_participants INT DEFAULT 30,
    status NVARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_course_status CHECK (status IN ('active', 'inactive', 'completed'))
);

-- ============================================================
-- 15. ENROLLMENTS (Training)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='enrollments' AND xtype='U')
CREATE TABLE enrollments (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    course_id INT NOT NULL,
    enrollment_date DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    completion_date DATE,
    status NVARCHAR(20) NOT NULL DEFAULT 'enrolled',
    score FLOAT,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT uq_enrollment_employee_course UNIQUE (employee_id, course_id),
    CONSTRAINT ck_enrollment_status CHECK (status IN ('enrolled', 'in_progress', 'completed', 'dropped')),
    CONSTRAINT ck_enrollment_score CHECK (score >= 0 AND score <= 100),
    CONSTRAINT fk_enrollment_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    CONSTRAINT fk_enrollment_course FOREIGN KEY (course_id) REFERENCES training_courses(id) ON DELETE CASCADE
);

-- ============================================================
-- 16. CERTIFICATIONS
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='certifications' AND xtype='U')
CREATE TABLE certifications (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL,
    name NVARCHAR(255) NOT NULL,
    issuing_authority NVARCHAR(255),
    issue_date DATE NOT NULL,
    expiry_date DATE,
    credential_url NVARCHAR(500),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_cert_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- ============================================================
-- 17. AUDIT LOG
-- ============================================================
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='audit_log' AND xtype='U')
CREATE TABLE audit_log (
    id INT IDENTITY(1,1) PRIMARY KEY,
    table_name NVARCHAR(255) NOT NULL,
    record_id INT NOT NULL,
    action NVARCHAR(20) NOT NULL,
    old_values NVARCHAR(MAX),
    new_values NVARCHAR(MAX),
    changed_by NVARCHAR(255) DEFAULT 'system',
    changed_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT ck_audit_action CHECK (action IN ('INSERT', 'UPDATE', 'DELETE'))
);

GO

-- ============================================================
-- INDEXES
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_employees_department')
    CREATE INDEX idx_employees_department ON employees(department_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_employees_role')
    CREATE INDEX idx_employees_role ON employees(role_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_employees_manager')
    CREATE INDEX idx_employees_manager ON employees(manager_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_employees_status')
    CREATE INDEX idx_employees_status ON employees(status);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_employees_hire_date')
    CREATE INDEX idx_employees_hire_date ON employees(hire_date);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_attendance_employee')
    CREATE INDEX idx_attendance_employee ON attendance(employee_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_attendance_date')
    CREATE INDEX idx_attendance_date ON attendance(date);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_attendance_emp_date')
    CREATE INDEX idx_attendance_emp_date ON attendance(employee_id, date);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_attendance_status')
    CREATE INDEX idx_attendance_status ON attendance(status);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_leave_employee')
    CREATE INDEX idx_leave_employee ON leave_requests(employee_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_leave_status')
    CREATE INDEX idx_leave_status ON leave_requests(status);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_leave_dates')
    CREATE INDEX idx_leave_dates ON leave_requests(start_date, end_date);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_payroll_employee')
    CREATE INDEX idx_payroll_employee ON payroll(employee_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_payroll_month_year')
    CREATE INDEX idx_payroll_month_year ON payroll(month, year);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_payroll_status')
    CREATE INDEX idx_payroll_status ON payroll(status);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_job_postings_status')
    CREATE INDEX idx_job_postings_status ON job_postings(status);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_job_postings_department')
    CREATE INDEX idx_job_postings_department ON job_postings(department_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_applications_job')
    CREATE INDEX idx_applications_job ON applications(job_posting_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_applications_status')
    CREATE INDEX idx_applications_status ON applications(status);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_interviews_application')
    CREATE INDEX idx_interviews_application ON interviews(application_id);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_appraisals_employee')
    CREATE INDEX idx_appraisals_employee ON appraisals(employee_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_appraisals_cycle')
    CREATE INDEX idx_appraisals_cycle ON appraisals(cycle_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_appraisals_status')
    CREATE INDEX idx_appraisals_status ON appraisals(status);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_kpis_appraisal')
    CREATE INDEX idx_kpis_appraisal ON kpis(appraisal_id);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_enrollments_employee')
    CREATE INDEX idx_enrollments_employee ON enrollments(employee_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_enrollments_course')
    CREATE INDEX idx_enrollments_course ON enrollments(course_id);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_enrollments_status')
    CREATE INDEX idx_enrollments_status ON enrollments(status);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_certifications_employee')
    CREATE INDEX idx_certifications_employee ON certifications(employee_id);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_audit_table')
    CREATE INDEX idx_audit_table ON audit_log(table_name);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_audit_time')
    CREATE INDEX idx_audit_time ON audit_log(changed_at);

IF NOT EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('employees') AND name = 'photo')
    ALTER TABLE employees ADD photo NVARCHAR(500);

GO

-- ============================================================
-- TRIGGERS
-- ============================================================

-- Trigger: Update employee's updated_at on change
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_employees_update')
    DROP TRIGGER trg_employees_update;
GO
CREATE TRIGGER trg_employees_update
ON employees
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE e SET updated_at = GETDATE()
    FROM employees e
    INNER JOIN inserted i ON e.id = i.id;
END;
GO

-- Trigger: Update department's updated_at on change
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_departments_update')
    DROP TRIGGER trg_departments_update;
GO
CREATE TRIGGER trg_departments_update
ON departments
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE d SET updated_at = GETDATE()
    FROM departments d
    INNER JOIN inserted i ON d.id = i.id;
END;
GO

-- Trigger: Update appraisals updated_at
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_appraisals_update')
    DROP TRIGGER trg_appraisals_update;
GO
CREATE TRIGGER trg_appraisals_update
ON appraisals
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE a SET updated_at = GETDATE()
    FROM appraisals a
    INNER JOIN inserted i ON a.id = i.id;
END;
GO

-- Trigger: Audit INSERT on employees
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_audit_employee_insert')
    DROP TRIGGER trg_audit_employee_insert;
GO
CREATE TRIGGER trg_audit_employee_insert
ON employees
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
    SELECT 'employees', id, 'INSERT',
        (SELECT employee_code, first_name, last_name, email FROM inserted WHERE id = i.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER),
        'system'
    FROM inserted i;
END;
GO

-- Trigger: Audit UPDATE on employees
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_audit_employee_update')
    DROP TRIGGER trg_audit_employee_update;
GO
CREATE TRIGGER trg_audit_employee_update
ON employees
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
    SELECT 'employees', d.id, 'UPDATE',
        (SELECT salary, status, department_id, role_id FROM deleted WHERE id = d.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER),
        (SELECT salary, status, department_id, role_id FROM inserted WHERE id = d.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER),
        'system'
    FROM deleted d;
END;
GO

-- Trigger: Audit DELETE on employees
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_audit_employee_delete')
    DROP TRIGGER trg_audit_employee_delete;
GO
CREATE TRIGGER trg_audit_employee_delete
ON employees
AFTER DELETE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
    SELECT 'employees', id, 'DELETE',
        (SELECT employee_code, first_name, last_name, email FROM deleted WHERE id = d.id FOR JSON PATH, WITHOUT_ARRAY_WRAPPER),
        'system'
    FROM deleted d;
END;
GO

-- Trigger: Auto-generate employee_code on insert
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_employee_generate_code')
    DROP TRIGGER trg_employee_generate_code;
GO
CREATE TRIGGER trg_employee_generate_code
ON employees
INSTEAD OF INSERT
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO employees (employee_code, first_name, last_name, email, phone, hire_date, department_id, role_id, manager_id, salary, status, photo)
    SELECT
        CASE WHEN i.employee_code IS NULL THEN 'EMP' + RIGHT('0000' + CAST((SELECT ISNULL(MAX(id), 0) + 1 FROM employees) AS VARCHAR(4)), 4)
             ELSE i.employee_code END,
        i.first_name, i.last_name, i.email, i.phone, i.hire_date, i.department_id, i.role_id, i.manager_id, i.salary, i.status, i.photo
    FROM inserted i;
END;
GO

-- Trigger: Validate leave request dates (no overlap)
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_leave_no_overlap')
    DROP TRIGGER trg_leave_no_overlap;
GO
CREATE TRIGGER trg_leave_no_overlap
ON leave_requests
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1
        FROM leave_requests lr
        INNER JOIN inserted i ON lr.employee_id = i.employee_id AND lr.id <> i.id
        WHERE lr.status IN ('pending', 'approved')
        AND i.start_date <= lr.end_date
        AND i.end_date >= lr.start_date
    )
    BEGIN
        RAISERROR('Leave request overlaps with existing leave', 16, 1);
        ROLLBACK;
    END;
END;
GO

-- Trigger: Auto-mark application as hired when interview passes
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_application_hired_on_interview')
    DROP TRIGGER trg_application_hired_on_interview;
GO
CREATE TRIGGER trg_application_hired_on_interview
ON interviews
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE a SET status = 'hired'
    FROM applications a
    INNER JOIN inserted i ON a.id = i.application_id
    WHERE i.result = 'pass';
END;
GO

-- ============================================================
-- VIEWS
-- ============================================================

-- Get employee count by department
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_employee_count_by_dept')
    DROP VIEW v_employee_count_by_dept;
GO
CREATE VIEW v_employee_count_by_dept AS
SELECT d.id, d.name AS department, COUNT(e.id) AS employee_count
FROM departments d
LEFT JOIN employees e ON e.department_id = d.id AND e.status = 'active'
GROUP BY d.id, d.name;
GO

-- Get monthly attendance summary
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_monthly_attendance')
    DROP VIEW v_monthly_attendance;
GO
CREATE VIEW v_monthly_attendance AS
SELECT e.id AS employee_id, e.first_name + ' ' + e.last_name AS employee_name,
       FORMAT(a.date, 'yyyy-MM') AS month,
       COUNT(CASE WHEN a.status = 'present' THEN 1 END) AS days_present,
       COUNT(CASE WHEN a.status = 'absent' THEN 1 END) AS days_absent,
       COUNT(CASE WHEN a.status = 'late' THEN 1 END) AS days_late,
       COUNT(CASE WHEN a.status = 'half_day' THEN 1 END) AS half_days,
       COUNT(*) AS total_days
FROM employees e
JOIN attendance a ON a.employee_id = e.id
GROUP BY e.id, e.first_name, e.last_name, FORMAT(a.date, 'yyyy-MM');
GO

-- Get payroll summary by department
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_payroll_summary')
    DROP VIEW v_payroll_summary;
GO
CREATE VIEW v_payroll_summary AS
SELECT d.id AS department_id, d.name AS department,
       p.month, p.year,
       COUNT(p.id) AS employee_count,
       SUM(p.gross_pay) AS total_gross,
       SUM(p.deductions) AS total_deductions,
       SUM(p.net_pay) AS total_net
FROM payroll p
JOIN employees e ON e.id = p.employee_id
JOIN departments d ON d.id = e.department_id
GROUP BY d.id, d.name, p.month, p.year;
GO

-- Open job postings view
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_open_positions')
    DROP VIEW v_open_positions;
GO
CREATE VIEW v_open_positions AS
SELECT jp.id, jp.title, d.name AS department,
       jp.posted_date, jp.closing_date,
       (SELECT COUNT(*) FROM applications a WHERE a.job_posting_id = jp.id) AS applications_count
FROM job_postings jp
JOIN departments d ON d.id = jp.department_id
WHERE jp.status = 'open';
GO

-- Employee leave balance view
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_leave_balance')
    DROP VIEW v_leave_balance;
GO
CREATE VIEW v_leave_balance AS
SELECT e.id AS employee_id, e.first_name + ' ' + e.last_name AS employee_name,
       lt.leave_type,
       ISNULL(SUM(CASE WHEN lr.status = 'approved' THEN (DATEDIFF(day, lr.start_date, lr.end_date) + 1) ELSE 0 END), 0) AS days_taken
FROM employees e
CROSS JOIN (SELECT DISTINCT leave_type FROM leave_requests) lt
LEFT JOIN leave_requests lr ON lr.employee_id = e.id AND lr.leave_type = lt.leave_type
GROUP BY e.id, e.first_name, e.last_name, lt.leave_type;
GO

-- Dashboard metrics view
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_dashboard_metrics')
    DROP VIEW v_dashboard_metrics;
GO
CREATE VIEW v_dashboard_metrics AS
SELECT
    (SELECT COUNT(*) FROM employees WHERE status = 'active') AS total_active_employees,
    (SELECT COUNT(*) FROM job_postings WHERE status = 'open') AS open_positions,
    (SELECT COUNT(*) FROM leave_requests WHERE status = 'pending') AS pending_leaves,
    (SELECT COUNT(*) FROM applications WHERE status = 'submitted') AS new_applications,
    (SELECT COUNT(*) FROM enrollments WHERE status = 'enrolled') AS active_training_enrollments,
    (SELECT COUNT(*) FROM appraisals WHERE status = 'pending') AS pending_appraisals,
    (SELECT COUNT(*) FROM payroll WHERE status = 'generated') AS payrolls_to_approve,
    (SELECT ISNULL(SUM(net_pay), 0) FROM payroll WHERE status = 'paid' AND month = MONTH(GETDATE()) AND year = YEAR(GETDATE())) AS current_month_payroll_total;
GO

-- Department-wise salary expenditure
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_dept_salary_expenditure')
    DROP VIEW v_dept_salary_expenditure;
GO
CREATE VIEW v_dept_salary_expenditure AS
SELECT d.id, d.name, COUNT(e.id) AS emp_count,
       SUM(e.salary) AS total_salary_expenditure,
       ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments d
JOIN employees e ON e.department_id = d.id AND e.status = 'active'
GROUP BY d.id, d.name;
GO

-- Training completion rates
IF EXISTS (SELECT * FROM sys.views WHERE name = 'v_training_stats')
    DROP VIEW v_training_stats;
GO
CREATE VIEW v_training_stats AS
SELECT tc.id, tc.name AS course_name,
       COUNT(e.id) AS total_enrolled,
       SUM(CASE WHEN e.status = 'completed' THEN 1 ELSE 0 END) AS completed,
       SUM(CASE WHEN e.status = 'enrolled' THEN 1 ELSE 0 END) AS enrolled,
       SUM(CASE WHEN e.status = 'dropped' THEN 1 ELSE 0 END) AS dropped,
       ROUND(CAST(SUM(CASE WHEN e.status = 'completed' THEN 1 ELSE 0 END) AS FLOAT) / NULLIF(COUNT(e.id), 0) * 100, 1) AS completion_rate
FROM training_courses tc
LEFT JOIN enrollments e ON e.course_id = tc.id
GROUP BY tc.id, tc.name;
GO
