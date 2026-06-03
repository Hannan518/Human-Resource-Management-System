import os
import re
from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, g, session
from pathlib import Path
from werkzeug.utils import secure_filename

try:
    import pyodbc
except ImportError:
    pyodbc = None

app = Flask(__name__)
app.secret_key = 'hrms-secret-key-2024'
app.config['UPLOAD_FOLDER'] = Path(__file__).parent / 'static' / 'uploads' / 'employees'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

DB_CONNECTION_STRING = os.environ.get(
    'HRMS_DB_CONNECTION_STRING',
    'DRIVER={ODBC Driver 17 for SQL Server};SERVER=.\\SQLEXPRESS;DATABASE=hrms;Trusted_Connection=yes;'
)
SCHEMA_PATH = Path(__file__).parent / 'database' / 'schema.sql'

def get_db():
    if 'db' not in g:
        if pyodbc is None:
            raise RuntimeError("pyodbc is not installed. Run: pip install pyodbc")
        g.db = pyodbc.connect(DB_CONNECTION_STRING)
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def execute_script(conn, script):
    batches = re.split(r'\nGO\s*\n', script, flags=re.IGNORECASE)
    for batch in batches:
        batch = batch.strip()
        if batch:
            conn.execute(batch)

def init_db():
    conn = pyodbc.connect(re.sub(r';DATABASE=[^;]+', ';DATABASE=master', DB_CONNECTION_STRING))
    conn.autocommit = True
    db_name = re.search(r'DATABASE=([^;]+)', DB_CONNECTION_STRING).group(1)
    conn.execute(f"IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = '{db_name}') CREATE DATABASE [{db_name}]")
    conn.close()
    db = pyodbc.connect(DB_CONNECTION_STRING)
    db.autocommit = False
    execute_script(db, SCHEMA_PATH.read_text(encoding='utf-8'))
    db.commit()
    db.close()

def query_db(sql, args=(), one=False):
    db = get_db()
    cur = db.execute(sql, args)
    columns = [col[0] for col in cur.description]
    rv = [dict(zip(columns, row)) for row in cur.fetchall()]
    db.commit()
    return (rv[0] if rv else None) if one else rv

def execute_db(sql, args=()):
    db = get_db()
    cur = db.cursor()
    cur.execute(sql, args)
    db.commit()
    if sql.strip().upper().startswith('INSERT'):
        cur.execute("SELECT SCOPE_IDENTITY()")
        val = cur.fetchval()
        return int(val) if val else None
    return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_photo(file, employee_id):
    if file and file.filename and allowed_file(file.filename):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f'employee_{employee_id}.{ext}'
        file.save(str(app.config['UPLOAD_FOLDER'] / filename))
        return filename
    return None

@app.before_request
def check_auth():
    allowed_routes = ['login', 'static']
    if request.endpoint not in allowed_routes and 'admin_logged_in' not in session:
        return redirect(url_for('login'))

# ======================== AUTH ========================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    return redirect(url_for('login'))

# ======================== DASHBOARD ========================

@app.route('/')
def dashboard():
    metrics = query_db("SELECT * FROM v_dashboard_metrics", one=True)
    dept_counts = query_db("SELECT * FROM v_employee_count_by_dept")
    dept_salary = query_db("SELECT * FROM v_dept_salary_expenditure")
    recent_employees = query_db(
        "SELECT e.*, d.name AS dept_name, r.title AS role_title "
        "FROM employees e JOIN departments d ON e.department_id = d.id "
        "JOIN roles r ON e.role_id = r.id ORDER BY e.created_at DESC OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY"
    )
    pending_leaves = query_db(
        "SELECT lr.*, e.first_name + ' ' + e.last_name AS emp_name "
        "FROM leave_requests lr JOIN employees e ON lr.employee_id = e.id "
        "WHERE lr.status = 'pending' ORDER BY lr.created_at DESC OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY"
    )
    open_positions = query_db("SELECT TOP 5 * FROM v_open_positions")
    attendance_today = query_db(
        "SELECT a.*, e.first_name + ' ' + e.last_name AS emp_name, e.employee_code "
        "FROM attendance a JOIN employees e ON a.employee_id = e.id "
        "WHERE a.date = CAST(GETDATE() AS DATE)"
    )
    return render_template('dashboard.html', metrics=metrics, dept_counts=dept_counts,
                           dept_salary=dept_salary, recent_employees=recent_employees,
                           pending_leaves=pending_leaves, open_positions=open_positions,
                           attendance_today=attendance_today)

# ======================== DEPARTMENTS ========================

@app.route('/departments')
def list_departments():
    depts = query_db(
        "SELECT d.*, e.first_name + ' ' + e.last_name AS manager_name, "
        "(SELECT COUNT(*) FROM employees WHERE department_id = d.id AND status = 'active') AS emp_count "
        "FROM departments d LEFT JOIN employees e ON d.manager_id = e.id ORDER BY d.name"
    )
    return render_template('departments/list.html', departments=depts)

@app.route('/departments/create', methods=['GET', 'POST'])
def create_department():
    if request.method == 'POST':
        execute_db("INSERT INTO departments (name, description) VALUES (?, ?)",
                   (request.form['name'], request.form['description']))
        flash('Department created', 'success')
        return redirect(url_for('list_departments'))
    return render_template('departments/form.html')

@app.route('/departments/<int:id>/edit', methods=['GET', 'POST'])
def edit_department(id):
    dept = query_db("SELECT * FROM departments WHERE id = ?", (id,), one=True)
    if not dept:
        flash('Department not found', 'danger')
        return redirect(url_for('list_departments'))
    if request.method == 'POST':
        execute_db("UPDATE departments SET name=?, description=? WHERE id=?",
                   (request.form['name'], request.form['description'], id))
        flash('Department updated', 'success')
        return redirect(url_for('list_departments'))
    return render_template('departments/form.html', department=dept)

@app.route('/departments/<int:id>/delete')
def delete_department(id):
    try:
        execute_db("DELETE FROM departments WHERE id=?", (id,))
        flash('Department deleted', 'success')
    except Exception:
        flash('Cannot delete: department has associated records', 'danger')
    return redirect(url_for('list_departments'))

# ======================== ROLES ========================

@app.route('/roles')
def list_roles():
    roles = query_db(
        "SELECT r.*, d.name AS dept_name, "
        "(SELECT COUNT(*) FROM employees WHERE role_id = r.id AND status = 'active') AS emp_count "
        "FROM roles r JOIN departments d ON r.department_id = d.id ORDER BY r.title"
    )
    return render_template('roles/list.html', roles=roles)

@app.route('/roles/create', methods=['GET', 'POST'])
def create_role():
    departments = query_db("SELECT * FROM departments ORDER BY name")
    if request.method == 'POST':
        execute_db("INSERT INTO roles (title, description, department_id, salary_min, salary_max) VALUES (?,?,?,?,?)",
                   (request.form['title'], request.form['description'], request.form['department_id'],
                    request.form.get('salary_min'), request.form.get('salary_max')))
        flash('Role created', 'success')
        return redirect(url_for('list_roles'))
    return render_template('roles/form.html', departments=departments)

@app.route('/roles/<int:id>/edit', methods=['GET', 'POST'])
def edit_role(id):
    role = query_db("SELECT * FROM roles WHERE id = ?", (id,), one=True)
    if not role:
        flash('Role not found', 'danger')
        return redirect(url_for('list_roles'))
    if request.method == 'POST':
        execute_db("UPDATE roles SET title=?, description=?, department_id=?, salary_min=?, salary_max=? WHERE id=?",
                   (request.form['title'], request.form['description'], request.form['department_id'],
                    request.form.get('salary_min'), request.form.get('salary_max'), id))
        flash('Role updated', 'success')
        return redirect(url_for('list_roles'))
    departments = query_db("SELECT * FROM departments ORDER BY name")
    return render_template('roles/form.html', role=role, departments=departments)

@app.route('/roles/<int:id>/delete')
def delete_role(id):
    try:
        execute_db("DELETE FROM roles WHERE id=?", (id,))
        flash('Role deleted', 'success')
    except Exception:
        flash('Cannot delete: role is assigned to employees', 'danger')
    return redirect(url_for('list_roles'))

# ======================== EMPLOYEES ========================

@app.route('/employees')
def list_employees():
    employees = query_db(
        "SELECT e.*, d.name AS dept_name, r.title AS role_title, "
        "m.first_name + ' ' + m.last_name AS manager_name "
        "FROM employees e "
        "JOIN departments d ON e.department_id = d.id "
        "JOIN roles r ON e.role_id = r.id "
        "LEFT JOIN employees m ON e.manager_id = m.id "
        "ORDER BY e.last_name, e.first_name"
    )
    return render_template('employees/list.html', employees=employees)

@app.route('/employees/create', methods=['GET', 'POST'])
def create_employee():
    departments = query_db("SELECT * FROM departments ORDER BY name")
    roles = query_db("SELECT r.*, d.name AS dept_name FROM roles r JOIN departments d ON r.department_id = d.id ORDER BY r.title")
    managers = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    if request.method == 'POST':
        code = request.form.get('employee_code') or None
        eid = execute_db(
            "INSERT INTO employees (employee_code, first_name, last_name, email, phone, hire_date, department_id, role_id, manager_id, salary, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (code, request.form['first_name'], request.form['last_name'], request.form['email'],
             request.form.get('phone'), request.form['hire_date'], request.form['department_id'],
             request.form['role_id'], request.form.get('manager_id') or None,
             request.form.get('salary', 0), request.form.get('status', 'active'))
        )
        if eid:
            photo = save_photo(request.files.get('photo'), eid)
            if photo:
                execute_db("UPDATE employees SET photo=? WHERE id=?", (photo, eid))
        flash('Employee created', 'success')
        return redirect(url_for('list_employees'))
    return render_template('employees/form.html', departments=departments, roles=roles, managers=managers)

@app.route('/employees/<int:id>/edit', methods=['GET', 'POST'])
def edit_employee(id):
    emp = query_db("SELECT * FROM employees WHERE id = ?", (id,), one=True)
    if not emp:
        flash('Employee not found', 'danger')
        return redirect(url_for('list_employees'))
    if request.method == 'POST':
        execute_db(
            "UPDATE employees SET employee_code=?, first_name=?, last_name=?, email=?, phone=?, "
            "hire_date=?, department_id=?, role_id=?, manager_id=?, salary=?, status=? WHERE id=?",
            (request.form['employee_code'], request.form['first_name'], request.form['last_name'],
             request.form['email'], request.form.get('phone'), request.form['hire_date'],
             request.form['department_id'], request.form['role_id'], request.form.get('manager_id') or None,
             request.form.get('salary', 0), request.form.get('status'), id)
        )
        photo = save_photo(request.files.get('photo'), id)
        if photo:
            execute_db("UPDATE employees SET photo=? WHERE id=?", (photo, id))
        flash('Employee updated', 'success')
        return redirect(url_for('list_employees'))
    departments = query_db("SELECT * FROM departments ORDER BY name")
    roles = query_db("SELECT r.*, d.name AS dept_name FROM roles r JOIN departments d ON r.department_id = d.id ORDER BY r.title")
    managers = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' AND id != ? ORDER BY last_name", (id,))
    return render_template('employees/form.html', emp=emp, departments=departments, roles=roles, managers=managers)

@app.route('/employees/<int:id>/view')
def view_employee(id):
    emp = query_db(
        "SELECT e.*, d.name AS dept_name, r.title AS role_title, "
        "m.first_name + ' ' + m.last_name AS manager_name "
        "FROM employees e "
        "JOIN departments d ON e.department_id = d.id "
        "JOIN roles r ON e.role_id = r.id "
        "LEFT JOIN employees m ON e.manager_id = m.id "
        "WHERE e.id = ?", (id,), one=True
    )
    if not emp:
        flash('Employee not found', 'danger')
        return redirect(url_for('list_employees'))
    attendance = query_db("SELECT TOP 30 * FROM attendance WHERE employee_id = ? ORDER BY date DESC", (id,))
    leaves = query_db("SELECT TOP 10 * FROM leave_requests WHERE employee_id = ? ORDER BY created_at DESC", (id,))
    payrolls = query_db("SELECT TOP 12 * FROM payroll WHERE employee_id = ? ORDER BY year DESC, month DESC", (id,))
    certs = query_db("SELECT * FROM certifications WHERE employee_id = ? ORDER BY issue_date DESC", (id,))
    enrollments = query_db(
        "SELECT e.*, tc.name AS course_name FROM enrollments e "
        "JOIN training_courses tc ON e.course_id = tc.id "
        "WHERE e.employee_id = ? ORDER BY e.created_at DESC", (id,)
    )
    return render_template('employees/view.html', emp=emp, attendance=attendance,
                           leaves=leaves, payrolls=payrolls, certs=certs, enrollments=enrollments)

@app.route('/employees/<int:id>/delete')
def delete_employee(id):
    try:
        execute_db("UPDATE employees SET status='terminated' WHERE id=?", (id,))
        flash('Employee terminated', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    return redirect(url_for('list_employees'))

# ======================== RECRUITMENT: JOB POSTINGS ========================

@app.route('/recruitment')
def recruitment_dashboard():
    postings = query_db("SELECT * FROM v_open_positions")
    total_applications = query_db("SELECT COUNT(*) AS cnt FROM applications", one=True)
    hired = query_db("SELECT COUNT(*) AS cnt FROM applications WHERE status='hired'", one=True)
    return render_template('recruitment/dashboard.html', postings=postings, total=total_applications, hired=hired)

@app.route('/recruitment/job-postings')
def list_job_postings():
    postings = query_db(
        "SELECT jp.*, d.name AS dept_name, "
        "(SELECT COUNT(*) FROM applications WHERE job_posting_id = jp.id) AS app_count "
        "FROM job_postings jp JOIN departments d ON jp.department_id = d.id ORDER BY jp.posted_date DESC"
    )
    return render_template('recruitment/job_postings.html', postings=postings)

@app.route('/recruitment/job-postings/create', methods=['GET', 'POST'])
def create_job_posting():
    departments = query_db("SELECT * FROM departments ORDER BY name")
    roles = query_db("SELECT * FROM roles ORDER BY title")
    if request.method == 'POST':
        execute_db(
            "INSERT INTO job_postings (title, description, department_id, role_id, requirements, location, status, closing_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (request.form['title'], request.form.get('description'), request.form['department_id'],
             request.form.get('role_id') or None, request.form.get('requirements'),
             request.form.get('location'), request.form.get('status', 'open'), request.form.get('closing_date'))
        )
        flash('Job posting created', 'success')
        return redirect(url_for('list_job_postings'))
    return render_template('recruitment/job_posting_form.html', departments=departments, roles=roles)

@app.route('/recruitment/job-postings/<int:id>/edit', methods=['GET', 'POST'])
def edit_job_posting(id):
    posting = query_db("SELECT * FROM job_postings WHERE id = ?", (id,), one=True)
    if not posting:
        flash('Not found', 'danger')
        return redirect(url_for('list_job_postings'))
    if request.method == 'POST':
        execute_db(
            "UPDATE job_postings SET title=?, description=?, department_id=?, role_id=?, "
            "requirements=?, location=?, status=?, closing_date=? WHERE id=?",
            (request.form['title'], request.form.get('description'), request.form['department_id'],
             request.form.get('role_id') or None, request.form.get('requirements'),
             request.form.get('location'), request.form.get('status'), request.form.get('closing_date'), id)
        )
        flash('Job posting updated', 'success')
        return redirect(url_for('list_job_postings'))
    departments = query_db("SELECT * FROM departments ORDER BY name")
    roles = query_db("SELECT * FROM roles ORDER BY title")
    return render_template('recruitment/job_posting_form.html', posting=posting, departments=departments, roles=roles)

@app.route('/recruitment/job-postings/<int:id>/delete')
def delete_job_posting(id):
    execute_db("DELETE FROM job_postings WHERE id=?", (id,))
    flash('Job posting deleted', 'success')
    return redirect(url_for('list_job_postings'))

# ======================== RECRUITMENT: APPLICATIONS ========================

@app.route('/recruitment/applications')
def list_applications():
    apps = query_db(
        "SELECT a.*, jp.title AS job_title, d.name AS dept_name "
        "FROM applications a "
        "JOIN job_postings jp ON a.job_posting_id = jp.id "
        "JOIN departments d ON jp.department_id = d.id "
        "ORDER BY a.applied_date DESC"
    )
    return render_template('recruitment/applications.html', applications=apps)

@app.route('/recruitment/applications/create', methods=['GET', 'POST'])
def create_application():
    postings = query_db("SELECT id, title FROM job_postings WHERE status = 'open' ORDER BY title")
    if request.method == 'POST':
        execute_db(
            "INSERT INTO applications (job_posting_id, candidate_name, candidate_email, candidate_phone, resume_text, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (request.form['job_posting_id'], request.form['candidate_name'], request.form['candidate_email'],
             request.form.get('candidate_phone'), request.form.get('resume_text'), request.form.get('status', 'submitted'))
        )
        flash('Application recorded', 'success')
        return redirect(url_for('list_applications'))
    return render_template('recruitment/application_form.html', postings=postings)

@app.route('/recruitment/applications/<int:id>/edit', methods=['GET', 'POST'])
def edit_application(id):
    app = query_db("SELECT * FROM applications WHERE id = ?", (id,), one=True)
    if not app:
        flash('Not found', 'danger')
        return redirect(url_for('list_applications'))
    if request.method == 'POST':
        execute_db(
            "UPDATE applications SET job_posting_id=?, candidate_name=?, candidate_email=?, "
            "candidate_phone=?, resume_text=?, status=? WHERE id=?",
            (request.form['job_posting_id'], request.form['candidate_name'], request.form['candidate_email'],
             request.form.get('candidate_phone'), request.form.get('resume_text'), request.form.get('status'), id)
        )
        flash('Application updated', 'success')
        return redirect(url_for('list_applications'))
    postings = query_db("SELECT id, title FROM job_postings ORDER BY title")
    return render_template('recruitment/application_form.html', app=app, postings=postings)

@app.route('/recruitment/applications/<int:id>/delete')
def delete_application(id):
    try:
        execute_db("DELETE FROM applications WHERE id=?", (id,))
        flash('Application deleted', 'success')
    except Exception:
        flash('Cannot delete: interview records exist', 'danger')
    return redirect(url_for('list_applications'))

# ======================== RECRUITMENT: INTERVIEWS ========================

@app.route('/recruitment/interviews')
def list_interviews():
    interviews = query_db(
        "SELECT i.*, a.candidate_name, a.candidate_email, jp.title AS job_title, "
        "e.first_name + ' ' + e.last_name AS interviewer_name "
        "FROM interviews i "
        "JOIN applications a ON i.application_id = a.id "
        "JOIN job_postings jp ON a.job_posting_id = jp.id "
        "LEFT JOIN employees e ON i.interviewer_id = e.id "
        "ORDER BY i.interview_date DESC"
    )
    return render_template('recruitment/interviews.html', interviews=interviews)

@app.route('/recruitment/interviews/create', methods=['GET', 'POST'])
def create_interview():
    applications = query_db(
        "SELECT a.id, a.candidate_name, jp.title AS job_title FROM applications a "
        "JOIN job_postings jp ON a.job_posting_id = jp.id "
        "WHERE a.status NOT IN ('rejected', 'hired') ORDER BY a.candidate_name"
    )
    employees = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    if request.method == 'POST':
        execute_db(
            "INSERT INTO interviews (application_id, interviewer_id, interview_date, mode, feedback, rating, result) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (request.form['application_id'], request.form.get('interviewer_id') or None,
             request.form['interview_date'], request.form.get('mode', 'in_person'),
             request.form.get('feedback'), request.form.get('rating') or None,
             request.form.get('result'))
        )
        flash('Interview scheduled', 'success')
        return redirect(url_for('list_interviews'))
    return render_template('recruitment/interview_form.html', applications=applications, employees=employees)

@app.route('/recruitment/interviews/<int:id>/edit', methods=['GET', 'POST'])
def edit_interview(id):
    interview = query_db("SELECT * FROM interviews WHERE id = ?", (id,), one=True)
    if not interview:
        flash('Not found', 'danger')
        return redirect(url_for('list_interviews'))
    if request.method == 'POST':
        execute_db(
            "UPDATE interviews SET application_id=?, interviewer_id=?, interview_date=?, "
            "mode=?, feedback=?, rating=?, result=? WHERE id=?",
            (request.form['application_id'], request.form.get('interviewer_id') or None,
             request.form['interview_date'], request.form.get('mode'),
             request.form.get('feedback'), request.form.get('rating') or None,
             request.form.get('result'), id)
        )
        flash('Interview updated', 'success')
        return redirect(url_for('list_interviews'))
    applications = query_db(
        "SELECT a.id, a.candidate_name, jp.title AS job_title FROM applications a "
        "JOIN job_postings jp ON a.job_posting_id = jp.id ORDER BY a.candidate_name"
    )
    employees = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    return render_template('recruitment/interview_form.html', interview=interview, applications=applications, employees=employees)

@app.route('/recruitment/interviews/<int:id>/delete')
def delete_interview(id):
    execute_db("DELETE FROM interviews WHERE id=?", (id,))
    flash('Interview deleted', 'success')
    return redirect(url_for('list_interviews'))

# ======================== ATTENDANCE ========================

@app.route('/attendance')
def list_attendance():
    records = query_db(
        "SELECT a.*, e.first_name + ' ' + e.last_name AS emp_name, e.employee_code "
        "FROM attendance a JOIN employees e ON a.employee_id = e.id "
        "ORDER BY a.date DESC, a.check_in DESC OFFSET 0 ROWS FETCH NEXT 50 ROWS ONLY"
    )
    return render_template('attendance/list.html', records=records)

@app.route('/attendance/create', methods=['GET', 'POST'])
def create_attendance():
    employees = query_db("SELECT id, employee_code, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    if request.method == 'POST':
        eid = int(request.form['employee_id'])
        dt = request.form['date']
        existing = query_db("SELECT 1 FROM attendance WHERE employee_id = ? AND date = ?", (eid, dt), one=True)
        if existing:
            execute_db(
                "UPDATE attendance SET check_in=?, check_out=?, status=?, notes=? WHERE employee_id=? AND date=?",
                (request.form.get('check_in'), request.form.get('check_out'),
                 request.form.get('status', 'present'), request.form.get('notes'), eid, dt)
            )
            flash('Attendance updated', 'success')
        else:
            try:
                execute_db(
                    "INSERT INTO attendance (employee_id, date, check_in, check_out, status, notes) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (eid, dt, request.form.get('check_in'), request.form.get('check_out'),
                     request.form.get('status', 'present'), request.form.get('notes'))
                )
                flash('Attendance recorded', 'success')
            except Exception as e:
                flash(f'Error: {e}', 'danger')
        return redirect(url_for('list_attendance'))
    return render_template('attendance/form.html', employees=employees)

@app.route('/attendance/<int:id>/edit', methods=['GET', 'POST'])
def edit_attendance(id):
    record = query_db("SELECT * FROM attendance WHERE id = ?", (id,), one=True)
    if not record:
        flash('Record not found', 'danger')
        return redirect(url_for('list_attendance'))
    if request.method == 'POST':
        execute_db(
            "UPDATE attendance SET check_in=?, check_out=?, status=?, notes=? WHERE id=?",
            (request.form.get('check_in'), request.form.get('check_out'),
             request.form.get('status'), request.form.get('notes'), id)
        )
        flash('Attendance updated', 'success')
        return redirect(url_for('list_attendance'))
    return render_template('attendance/form.html', record=record)

@app.route('/attendance/<int:id>/delete')
def delete_attendance(id):
    execute_db("DELETE FROM attendance WHERE id=?", (id,))
    flash('Attendance deleted', 'success')
    return redirect(url_for('list_attendance'))

# ======================== LEAVE REQUESTS ========================

@app.route('/leaves')
def list_leaves():
    leaves = query_db(
        "SELECT lr.*, e.first_name + ' ' + e.last_name AS emp_name, e.employee_code, "
        "app.first_name + ' ' + app.last_name AS approver_name "
        "FROM leave_requests lr "
        "JOIN employees e ON lr.employee_id = e.id "
        "LEFT JOIN employees app ON lr.approved_by = app.id "
        "ORDER BY lr.created_at DESC"
    )
    return render_template('attendance/leaves.html', leaves=leaves)

@app.route('/leaves/create', methods=['GET', 'POST'])
def create_leave():
    employees = query_db("SELECT id, employee_code, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    if request.method == 'POST':
        try:
            execute_db(
                "INSERT INTO leave_requests (employee_id, leave_type, start_date, end_date, reason, status) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (request.form['employee_id'], request.form['leave_type'], request.form['start_date'],
                 request.form['end_date'], request.form.get('reason'), request.form.get('status', 'pending'))
            )
            flash('Leave request submitted', 'success')
        except Exception as e:
            flash(f'Error: {e}', 'danger')
        return redirect(url_for('list_leaves'))
    return render_template('attendance/leave_form.html', employees=employees)

@app.route('/leaves/<int:id>/approve')
def approve_leave(id):
    execute_db("UPDATE leave_requests SET status='approved', approved_at=GETDATE() WHERE id=?", (id,))
    flash('Leave approved', 'success')
    return redirect(url_for('list_leaves'))

@app.route('/leaves/<int:id>/reject')
def reject_leave(id):
    execute_db("UPDATE leave_requests SET status='rejected', approved_at=GETDATE() WHERE id=?", (id,))
    flash('Leave rejected', 'success')
    return redirect(url_for('list_leaves'))

@app.route('/leaves/<int:id>/delete')
def delete_leave(id):
    execute_db("DELETE FROM leave_requests WHERE id=?", (id,))
    flash('Leave deleted', 'success')
    return redirect(url_for('list_leaves'))

# ======================== PAYROLL ========================

@app.route('/payroll')
def list_payroll():
    payrolls = query_db(
        "SELECT p.*, e.first_name + ' ' + e.last_name AS emp_name, e.employee_code, d.name AS dept_name "
        "FROM payroll p "
        "JOIN employees e ON p.employee_id = e.id "
        "JOIN departments d ON e.department_id = d.id "
        "ORDER BY p.year DESC, p.month DESC, e.last_name"
    )
    return render_template('payroll/list.html', payrolls=payrolls)

@app.route('/payroll/create', methods=['GET', 'POST'])
def create_payroll():
    employees = query_db("SELECT id, employee_code, first_name + ' ' + last_name AS name, salary FROM employees WHERE status = 'active' ORDER BY last_name")
    if request.method == 'POST':
        emp = query_db("SELECT * FROM employees WHERE id = ?", (request.form['employee_id'],), one=True)
        basic = float(request.form.get('basic_pay', emp['salary'] * 0.4))
        hra = float(request.form.get('hra', emp['salary'] * 0.2))
        da_val = float(request.form.get('da', emp['salary'] * 0.1))
        ta = float(request.form.get('travel_allowance', 0))
        ma = float(request.form.get('medical_allowance', 0))
        oa = float(request.form.get('other_allowances', 0))
        total_allowances = hra + da_val + ta + ma + oa
        deductions = float(request.form.get('deductions', emp['salary'] * 0.05))
        gross = basic + total_allowances
        net = gross - deductions
        try:
            execute_db(
                "INSERT INTO payroll (employee_id, month, year, basic_pay, hra, da, travel_allowance, "
                "medical_allowance, other_allowances, total_allowances, deductions, gross_pay, net_pay, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (request.form['employee_id'], request.form['month'], request.form['year'],
                 basic, hra, da_val, ta, ma, oa, total_allowances, deductions, gross, net,
                 request.form.get('status', 'generated'))
            )
            flash('Payroll record created', 'success')
        except Exception:
            flash('Payroll already exists for this employee/month/year', 'danger')
        return redirect(url_for('list_payroll'))
    return render_template('payroll/form.html', employees=employees)

@app.route('/payroll/<int:id>/edit', methods=['GET', 'POST'])
def edit_payroll(id):
    pr = query_db("SELECT * FROM payroll WHERE id = ?", (id,), one=True)
    if not pr:
        flash('Not found', 'danger')
        return redirect(url_for('list_payroll'))
    if request.method == 'POST':
        basic = float(request.form['basic_pay'])
        hra = float(request.form.get('hra', 0))
        da_val = float(request.form.get('da', 0))
        ta = float(request.form.get('travel_allowance', 0))
        ma = float(request.form.get('medical_allowance', 0))
        oa = float(request.form.get('other_allowances', 0))
        total_allowances = hra + da_val + ta + ma + oa
        deductions = float(request.form.get('deductions', 0))
        gross = basic + total_allowances
        net = gross - deductions
        execute_db(
            "UPDATE payroll SET basic_pay=?, hra=?, da=?, travel_allowance=?, medical_allowance=?, "
            "other_allowances=?, total_allowances=?, deductions=?, gross_pay=?, net_pay=?, status=? WHERE id=?",
            (basic, hra, da_val, ta, ma, oa, total_allowances, deductions, gross, net,
             request.form.get('status'), id)
        )
        flash('Payroll updated', 'success')
        return redirect(url_for('list_payroll'))
    return render_template('payroll/form.html', pr=pr)

@app.route('/payroll/<int:id>/approve')
def approve_payroll(id):
    execute_db("UPDATE payroll SET status='approved' WHERE id=?", (id,))
    flash('Payroll approved', 'success')
    return redirect(url_for('list_payroll'))

@app.route('/payroll/<int:id>/mark-paid')
def mark_paid(id):
    execute_db("UPDATE payroll SET status='paid', paid_date=CAST(GETDATE() AS DATE) WHERE id=?", (id,))
    flash('Payroll marked as paid', 'success')
    return redirect(url_for('list_payroll'))

@app.route('/payroll/generate-all', methods=['POST'])
def generate_all_payroll():
    month = request.form['month']
    year = request.form['year']
    employees = query_db("SELECT * FROM employees WHERE status = 'active'")
    count = 0
    for emp in employees:
        basic = emp['salary'] * 0.4
        hra = emp['salary'] * 0.2
        da_val = emp['salary'] * 0.1
        total_allowances = hra + da_val
        deductions = emp['salary'] * 0.05
        gross = basic + total_allowances
        net = gross - deductions
        try:
            execute_db(
                "INSERT INTO payroll (employee_id, month, year, basic_pay, hra, da, "
                "total_allowances, deductions, gross_pay, net_pay, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'generated')",
                (emp['id'], month, year, basic, hra, da_val, total_allowances, deductions, gross, net)
            )
            count += 1
        except:
            pass
    flash(f'Payroll generated for {count} employees', 'success')
    return redirect(url_for('list_payroll'))

# ======================== PERFORMANCE: APPRAISAL CYCLES ========================

@app.route('/performance')
def performance_dashboard():
    cycles = query_db("SELECT * FROM appraisal_cycles ORDER BY start_date DESC")
    return render_template('performance/dashboard.html', cycles=cycles)

@app.route('/performance/cycles')
def list_cycles():
    cycles = query_db(
        "SELECT ac.*, (SELECT COUNT(*) FROM appraisals WHERE cycle_id = ac.id) AS total_reviews, "
        "(SELECT COUNT(*) FROM appraisals WHERE cycle_id = ac.id AND status = 'completed') AS completed "
        "FROM appraisal_cycles ac ORDER BY ac.start_date DESC"
    )
    return render_template('performance/cycles.html', cycles=cycles)

@app.route('/performance/cycles/create', methods=['GET', 'POST'])
def create_cycle():
    if request.method == 'POST':
        execute_db(
            "INSERT INTO appraisal_cycles (name, start_date, end_date, status) VALUES (?, ?, ?, ?)",
            (request.form['name'], request.form['start_date'], request.form['end_date'],
             request.form.get('status', 'planned'))
        )
        flash('Appraisal cycle created', 'success')
        return redirect(url_for('list_cycles'))
    return render_template('performance/cycle_form.html')

# ======================== PERFORMANCE: APPRAISALS ========================

@app.route('/performance/appraisals')
def list_appraisals():
    appraisals = query_db(
        "SELECT a.*, e.first_name + ' ' + e.last_name AS emp_name, "
        "r.first_name + ' ' + r.last_name AS reviewer_name, "
        "ac.name AS cycle_name "
        "FROM appraisals a "
        "JOIN employees e ON a.employee_id = e.id "
        "JOIN employees r ON a.reviewer_id = r.id "
        "JOIN appraisal_cycles ac ON a.cycle_id = ac.id "
        "ORDER BY ac.start_date DESC, e.last_name"
    )
    return render_template('performance/appraisals.html', appraisals=appraisals)

@app.route('/performance/appraisals/create', methods=['GET', 'POST'])
def create_appraisal():
    employees = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    cycles = query_db("SELECT id, name FROM appraisal_cycles WHERE status IN ('planned', 'active') ORDER BY start_date DESC")
    if request.method == 'POST':
        execute_db(
            "INSERT INTO appraisals (employee_id, cycle_id, reviewer_id, status) VALUES (?, ?, ?, ?)",
            (request.form['employee_id'], request.form['cycle_id'],
             request.form['reviewer_id'], request.form.get('status', 'pending'))
        )
        flash('Appraisal created', 'success')
        return redirect(url_for('list_appraisals'))
    return render_template('performance/appraisal_form.html', employees=employees, cycles=cycles)

@app.route('/performance/appraisals/<int:id>/edit', methods=['GET', 'POST'])
def edit_appraisal(id):
    appraisal = query_db("SELECT * FROM appraisals WHERE id = ?", (id,), one=True)
    if not appraisal:
        flash('Not found', 'danger')
        return redirect(url_for('list_appraisals'))
    if request.method == 'POST':
        execute_db(
            "UPDATE appraisals SET overall_rating=?, comments=?, status=? WHERE id=?",
            (request.form.get('overall_rating'), request.form.get('comments'),
             request.form.get('status'), id)
        )
        flash('Appraisal updated', 'success')
        return redirect(url_for('list_appraisals'))
    kpis = query_db("SELECT * FROM kpis WHERE appraisal_id = ?", (id,))
    employees = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    cycles = query_db("SELECT id, name FROM appraisal_cycles ORDER BY start_date DESC")
    return render_template('performance/appraisal_form.html', appraisal=appraisal, kpis=kpis, employees=employees, cycles=cycles)

@app.route('/performance/appraisals/<int:id>/add-kpi', methods=['POST'])
def add_kpi(id):
    execute_db(
        "INSERT INTO kpis (appraisal_id, kpi_name, kpi_weight, score, comments) VALUES (?, ?, ?, ?, ?)",
        (id, request.form['kpi_name'], request.form.get('kpi_weight', 1),
         request.form.get('score'), request.form.get('comments'))
    )
    flash('KPI added', 'success')
    return redirect(url_for('edit_appraisal', id=id))

@app.route('/performance/kpis/<int:id>/delete')
def delete_kpi(id):
    kpi = query_db("SELECT appraisal_id FROM kpis WHERE id=?", (id,), one=True)
    if kpi:
        execute_db("DELETE FROM kpis WHERE id=?", (id,))
    return redirect(url_for('edit_appraisal', id=kpi['appraisal_id']))

# ======================== TRAINING: COURSES ========================

@app.route('/training')
def training_dashboard():
    courses = query_db("SELECT * FROM training_courses ORDER BY name")
    stats = query_db("SELECT * FROM v_training_stats")
    return render_template('training/dashboard.html', courses=courses, stats=stats)

@app.route('/training/courses')
def list_courses():
    courses = query_db(
        "SELECT tc.*, (SELECT COUNT(*) FROM enrollments WHERE course_id = tc.id) AS enrolled_count "
        "FROM training_courses tc ORDER BY tc.name"
    )
    return render_template('training/courses.html', courses=courses)

@app.route('/training/courses/create', methods=['GET', 'POST'])
def create_course():
    if request.method == 'POST':
        execute_db(
            "INSERT INTO training_courses (name, description, instructor, duration_hours, max_participants, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (request.form['name'], request.form.get('description'), request.form.get('instructor'),
             request.form['duration_hours'], request.form.get('max_participants', 30),
             request.form.get('status', 'active'))
        )
        flash('Course created', 'success')
        return redirect(url_for('list_courses'))
    return render_template('training/course_form.html')

@app.route('/training/courses/<int:id>/edit', methods=['GET', 'POST'])
def edit_course(id):
    course = query_db("SELECT * FROM training_courses WHERE id = ?", (id,), one=True)
    if not course:
        flash('Not found', 'danger')
        return redirect(url_for('list_courses'))
    if request.method == 'POST':
        execute_db(
            "UPDATE training_courses SET name=?, description=?, instructor=?, duration_hours=?, "
            "max_participants=?, status=? WHERE id=?",
            (request.form['name'], request.form.get('description'), request.form.get('instructor'),
             request.form.get('duration_hours'), request.form.get('max_participants'),
             request.form.get('status'), id)
        )
        flash('Course updated', 'success')
        return redirect(url_for('list_courses'))
    return render_template('training/course_form.html', course=course)

@app.route('/training/courses/<int:id>/delete')
def delete_course(id):
    execute_db("DELETE FROM training_courses WHERE id=?", (id,))
    flash('Course deleted', 'success')
    return redirect(url_for('list_courses'))

# ======================== TRAINING: ENROLLMENTS ========================

@app.route('/training/enrollments')
def list_enrollments():
    enrollments = query_db(
        "SELECT e.*, tc.name AS course_name, emp.first_name + ' ' + emp.last_name AS emp_name "
        "FROM enrollments e "
        "JOIN training_courses tc ON e.course_id = tc.id "
        "JOIN employees emp ON e.employee_id = emp.id "
        "ORDER BY e.enrollment_date DESC"
    )
    return render_template('training/enrollments.html', enrollments=enrollments)

@app.route('/training/enrollments/create', methods=['GET', 'POST'])
def create_enrollment():
    employees = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    courses = query_db("SELECT id, name FROM training_courses WHERE status = 'active' ORDER BY name")
    if request.method == 'POST':
        try:
            execute_db(
                "INSERT INTO enrollments (employee_id, course_id, status) VALUES (?, ?, ?)",
                (request.form['employee_id'], request.form['course_id'], request.form.get('status', 'enrolled'))
            )
            flash('Enrollment created', 'success')
        except Exception:
            flash('Employee already enrolled in this course', 'danger')
        return redirect(url_for('list_enrollments'))
    return render_template('training/enrollment_form.html', employees=employees, courses=courses)

@app.route('/training/enrollments/<int:id>/edit', methods=['GET', 'POST'])
def edit_enrollment(id):
    enrollment = query_db("SELECT * FROM enrollments WHERE id = ?", (id,), one=True)
    if not enrollment:
        flash('Not found', 'danger')
        return redirect(url_for('list_enrollments'))
    if request.method == 'POST':
        execute_db(
            "UPDATE enrollments SET status=?, completion_date=?, score=? WHERE id=?",
            (request.form.get('status'), request.form.get('completion_date') or None,
             request.form.get('score') or None, id)
        )
        flash('Enrollment updated', 'success')
        return redirect(url_for('list_enrollments'))
    return render_template('training/enrollment_form.html', enrollment=enrollment)

@app.route('/training/enrollments/<int:id>/delete')
def delete_enrollment(id):
    execute_db("DELETE FROM enrollments WHERE id=?", (id,))
    flash('Enrollment deleted', 'success')
    return redirect(url_for('list_enrollments'))

# ======================== TRAINING: CERTIFICATIONS ========================

@app.route('/training/certifications')
def list_certifications():
    certs = query_db(
        "SELECT c.*, e.first_name + ' ' + e.last_name AS emp_name "
        "FROM certifications c JOIN employees e ON c.employee_id = e.id ORDER BY c.issue_date DESC"
    )
    return render_template('training/certifications.html', certifications=certs)

@app.route('/training/certifications/create', methods=['GET', 'POST'])
def create_certification():
    employees = query_db("SELECT id, first_name + ' ' + last_name AS name FROM employees WHERE status = 'active' ORDER BY last_name")
    if request.method == 'POST':
        execute_db(
            "INSERT INTO certifications (employee_id, name, issuing_authority, issue_date, expiry_date, credential_url) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (request.form['employee_id'], request.form['name'], request.form.get('issuing_authority'),
             request.form['issue_date'], request.form.get('expiry_date') or None,
             request.form.get('credential_url'))
        )
        flash('Certification recorded', 'success')
        return redirect(url_for('list_certifications'))
    return render_template('training/certification_form.html', employees=employees)

@app.route('/training/certifications/<int:id>/delete')
def delete_certification(id):
    execute_db("DELETE FROM certifications WHERE id=?", (id,))
    flash('Certification deleted', 'success')
    return redirect(url_for('list_certifications'))

# ======================== INITIALIZATION ========================

@app.route('/init-db')
def init_database():
    try:
        init_db()
        flash('Database initialized successfully!', 'success')
    except Exception as e:
        flash(f'Database initialization failed: {e}', 'danger')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
