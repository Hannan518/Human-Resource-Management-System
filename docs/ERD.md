# HRMS Database ER Diagram

## How to view
- **VS Code**: Install "Markdown Preview Mermaid Support" extension, then preview this file
- **Browser**: Paste the diagram block into https://mermaid.live
- **GitHub**: This file renders natively on GitHub

```mermaid
erDiagram
    departments {
        int id PK
        nvarchar name "UNIQUE"
        nvarchar description
        int manager_id FK
        datetime2 created_at
        datetime2 updated_at
    }

    roles {
        int id PK
        nvarchar title
        nvarchar description
        int department_id FK
        float salary_min
        float salary_max
        datetime2 created_at
    }

    employees {
        int id PK
        nvarchar employee_code "UNIQUE"
        nvarchar first_name
        nvarchar last_name
        nvarchar email "UNIQUE"
        nvarchar phone
        date hire_date
        int department_id FK
        int role_id FK
        int manager_id FK
        float salary
        nvarchar status
        nvarchar photo
        datetime2 created_at
        datetime2 updated_at
    }

    job_postings {
        int id PK
        nvarchar title
        nvarchar description
        int department_id FK
        int role_id FK
        nvarchar requirements
        nvarchar location
        nvarchar status
        date posted_date
        date closing_date
        datetime2 created_at
    }

    applications {
        int id PK
        int job_posting_id FK
        nvarchar candidate_name
        nvarchar candidate_email
        nvarchar candidate_phone
        nvarchar resume_text
        nvarchar status
        date applied_date
        datetime2 created_at
    }

    interviews {
        int id PK
        int application_id FK "UNIQUE"
        int interviewer_id FK
        datetime2 interview_date
        nvarchar mode
        nvarchar feedback
        int rating
        nvarchar result
        datetime2 created_at
    }

    attendance {
        int id PK
        int employee_id FK
        date date
        time check_in
        time check_out
        nvarchar status
        nvarchar notes
        datetime2 created_at
    }

    leave_requests {
        int id PK
        int employee_id FK
        nvarchar leave_type
        date start_date
        date end_date
        nvarchar reason
        nvarchar status
        int approved_by FK
        datetime2 approved_at
        datetime2 created_at
    }

    salary_structures {
        int id PK
        nvarchar name "UNIQUE"
        float basic_percent
        float hra_percent
        float da_percent
        float travel_allowance
        float medical_allowance
        float other_allowances
        float deduction_percent
        datetime2 created_at
    }

    payroll {
        int id PK
        int employee_id FK
        int month
        int year
        float basic_pay
        float hra
        float da
        float travel_allowance
        float medical_allowance
        float other_allowances
        float total_allowances
        float deductions
        float gross_pay
        float net_pay
        nvarchar status
        date generated_date
        date paid_date
        datetime2 created_at
    }

    appraisal_cycles {
        int id PK
        nvarchar name
        date start_date
        date end_date
        nvarchar status
        datetime2 created_at
    }

    appraisals {
        int id PK
        int employee_id FK
        int cycle_id FK
        int reviewer_id FK
        float overall_rating
        nvarchar comments
        nvarchar status
        datetime2 created_at
        datetime2 updated_at
    }

    kpis {
        int id PK
        int appraisal_id FK
        nvarchar kpi_name
        float kpi_weight
        float score
        nvarchar comments
        datetime2 created_at
    }

    training_courses {
        int id PK
        nvarchar name
        nvarchar description
        nvarchar instructor
        float duration_hours
        int max_participants
        nvarchar status
        datetime2 created_at
    }

    enrollments {
        int id PK
        int employee_id FK
        int course_id FK
        date enrollment_date
        date completion_date
        nvarchar status
        float score
        datetime2 created_at
    }

    certifications {
        int id PK
        int employee_id FK
        nvarchar name
        nvarchar issuing_authority
        date issue_date
        date expiry_date
        nvarchar credential_url
        datetime2 created_at
    }

    audit_log {
        int id PK
        nvarchar table_name
        int record_id
        nvarchar action
        nvarchar old_values
        nvarchar new_values
        nvarchar changed_by
        datetime2 changed_at
    }

    %% === RELATIONSHIPS ===

    %% Organization Structure
    departments ||--o{ roles : "has"
    departments ||--o{ employees : "employs"
    departments ||--o{ job_postings : "posts"
    employees |o--|| departments : "belongs to"
    employees |o--|| roles : "has role"
    employees |o--o{ employees : "manages"
    departments |o--o| employees : "managed by"

    %% Recruitment
    roles ||--o{ job_postings : "linked to"
    job_postings ||--o{ applications : "receives"
    applications ||--o| interviews : "scheduled as"
    employees |o--o{ interviews : "conducted by"

    %% Attendance & Leave
    employees ||--o{ attendance : "has"
    employees ||--o{ leave_requests : "requests"
    employees |o--o{ leave_requests : "approved by"
    leave_requests |o--|| employees : "requested by"

    %% Payroll
    employees ||--o{ payroll : "receives"

    %% Performance
    appraisal_cycles ||--o{ appraisals : "contains"
    employees ||--o{ appraisals : "evaluated in"
    employees |o--o{ appraisals : "reviewed by"
    appraisals ||--o{ kpis : "measures"

    %% Training
    training_courses ||--o{ enrollments : "enrolled in"
    employees ||--o{ enrollments : "participates"
    employees ||--o{ certifications : "holds"
```

## Legend

| Symbol | Meaning |
|--------|---------|
| `||--o{` | One to Many (with FK) |
| `|o--o{` | Zero or One to Many |
| `||--|` | One to One |
| PK | Primary Key |
| FK | Foreign Key |
| UNIQUE | Unique Constraint |
