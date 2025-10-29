-- Company Employee Management Schema

CREATE TABLE departments (
    department_id INTEGER PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(100),
    budget DECIMAL(12, 2),
    established_date DATE
);

CREATE TABLE employees (
    employee_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone_number VARCHAR(20),
    hire_date DATE NOT NULL,
    salary DECIMAL(10, 2) NOT NULL,
    job_title VARCHAR(100),
    department_id INTEGER REFERENCES departments(department_id),
    manager_id INTEGER REFERENCES employees(employee_id)
);

CREATE TABLE projects (
    project_id INTEGER PRIMARY KEY,
    project_name VARCHAR(100) NOT NULL,
    description TEXT,
    start_date DATE NOT NULL,
    end_date DATE,
    budget DECIMAL(12, 2),
    status VARCHAR(20) DEFAULT 'active',
    department_id INTEGER REFERENCES departments(department_id)
);

CREATE TABLE employee_projects (
    employee_id INTEGER NOT NULL REFERENCES employees(employee_id),
    project_id INTEGER NOT NULL REFERENCES projects(project_id),
    role VARCHAR(50),
    hours_per_week INTEGER,
    start_date DATE,
    end_date DATE,
    PRIMARY KEY (employee_id, project_id)
);

CREATE TABLE skills (
    skill_id INTEGER PRIMARY KEY,
    skill_name VARCHAR(50) NOT NULL UNIQUE,
    category VARCHAR(50),
    description TEXT
);

CREATE TABLE employee_skills (
    employee_id INTEGER NOT NULL REFERENCES employees(employee_id),
    skill_id INTEGER NOT NULL REFERENCES skills(skill_id),
    proficiency_level VARCHAR(20),
    certified BOOLEAN DEFAULT FALSE,
    certified_date DATE,
    PRIMARY KEY (employee_id, skill_id)
);

CREATE TABLE attendance (
    attendance_id INTEGER PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(employee_id),
    attendance_date DATE NOT NULL,
    check_in_time TIME,
    check_out_time TIME,
    hours_worked DECIMAL(5, 2),
    status VARCHAR(20) DEFAULT 'present',
    notes TEXT
);

