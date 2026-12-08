import os, textwrap, zipfile

base = "/mnt/data/flask_sql_student_manager"
os.makedirs(base + "/templates", exist_ok=True)
files = {
"app.py": r'''from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB_PATH = Path(__file__).with_name("students.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                course TEXT NOT NULL,
                year INTEGER NOT NULL
            )
        """)
        conn.commit()


@app.route("/")
def index():
    search = request.args.get("q", "").strip()
    with get_db_connection() as conn:
        if search:
            students = conn.execute("""
                SELECT * FROM students
                WHERE name LIKE ? OR email LIKE ? OR course LIKE ?
                ORDER BY id DESC
            """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
        else:
            students = conn.execute(
                "SELECT * FROM students ORDER BY id DESC"
            ).fetchall()
    return render_template("index.html", students=students, search=search)


@app.route("/add", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        course = request.form.get("course", "").strip()
        year = request.form.get("year", "").strip()

        if not all([name, email, course, year]):
            flash("Please complete all fields.", "error")
            return redirect(url_for("add_student"))

        try:
            year_value = int(year)
            if year_value < 1 or year_value > 6:
                raise ValueError
        except ValueError:
            flash("Year must be a number between 1 and 6.", "error")
            return redirect(url_for("add_student"))

        try:
            with get_db_connection() as conn:
                conn.execute(
                    "INSERT INTO students (name, email, course, year) VALUES (?, ?, ?, ?)",
                    (name, email, course, year_value)
                )
                conn.commit()
            flash("Student added successfully.", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("That email address is already registered.", "error")
            return redirect(url_for("add_student"))

    return render_template("form.html", student=None, page_title="Add Student")


@app.route("/edit/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    with get_db_connection() as conn:
        student = conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()

    if student is None:
        flash("Student not found.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        course = request.form.get("course", "").strip()
        year = request.form.get("year", "").strip()

        try:
            year_value = int(year)
            if not all([name, email, course]) or not 1 <= year_value <= 6:
                raise ValueError
            with get_db_connection() as conn:
                conn.execute("""
                    UPDATE students
                    SET name = ?, email = ?, course = ?, year = ?
                    WHERE id = ?
                """, (name, email, course, year_value, student_id))
                conn.commit()
            flash("Student details updated.", "success")
            return redirect(url_for("index"))
        except ValueError:
            flash("Enter valid details. Year must be between 1 and 6.", "error")
        except sqlite3.IntegrityError:
            flash("That email address belongs to another student.", "error")

    return render_template("form.html", student=student, page_title="Edit Student")


@app.route("/delete/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    with get_db_connection() as conn:
        conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
    flash("Student record deleted.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
''',
"templates/base.html": r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Student Manager{% endblock %}</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
  <main class="container">
    <header>
      <a class="brand" href="{{ url_for('index') }}">Student Manager</a>
      <span class="tagline">Flask + SQLite CRUD application</span>
    </header>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, message in messages %}
          <div class="notice {{ category }}">{{ message }}</div>
        {% endfor %}
      {% endif %}
    {% endwith %}
    {% block content %}{% endblock %}
    <footer>Built with Python, Flask, SQLite, HTML and CSS</footer>
  </main>
</body>
</html>
''',
"templates/index.html": r'''{% extends "base.html" %}
{% block title %}Students | Student Manager{% endblock %}
{% block content %}
<section class="heading">
  <div><h1>Student records</h1><p>Manage student information in one place.</p></div>
  <a class="button" href="{{ url_for('add_student') }}">+ Add student</a>
</section>
<form class="search" method="get">
  <input type="search" name="q" placeholder="Search by name, email or course..." value="{{ search }}">
  <button type="submit">Search</button>
  {% if search %}<a class="clear" href="{{ url_for('index') }}">Clear</a>{% endif %}
</form>
<div class="table-wrap">
<table>
  <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Course</th><th>Year</th><th>Actions</th></tr></thead>
  <tbody>
  {% for student in students %}
    <tr>
      <td>{{ student.id }}</td><td>{{ student.name }}</td><td>{{ student.email }}</td>
      <td>{{ student.course }}</td><td>{{ student.year }}</td>
      <td class="actions">
        <a href="{{ url_for('edit_student', student_id=student.id) }}">Edit</a>
        <form method="post" action="{{ url_for('delete_student', student_id=student.id) }}" onsubmit="return confirm('Delete this student?')">
          <button class="delete" type="submit">Delete</button>
        </form>
      </td>
    </tr>
  {% else %}
    <tr><td colspan="6" class="empty">No student records found. Add your first student.</td></tr>
  {% endfor %}
  </tbody>
</table>
</div>
<p class="count">Showing {{ students|length }} record(s)</p>
{% endblock %}
''',
"templates/form.html": r'''{% extends "base.html" %}
{% block title %}{{ page_title }} | Student Manager{% endblock %}
{% block content %}
<section class="form-card">
  <h1>{{ page_title }}</h1>
  <p>Enter the student's details below.</p>
  <form method="post">
    <label>Full name<input name="name" required maxlength="100" value="{{ student.name if student else '' }}"></label>
    <label>Email address<input type="email" name="email" required maxlength="150" value="{{ student.email if student else '' }}"></label>
    <label>Course<input name="course" required maxlength="100" placeholder="e.g. B.Tech CCE" value="{{ student.course if student else '' }}"></label>
    <label>Year of study<input type="number" name="year" min="1" max="6" required value="{{ student.year if student else '' }}"></label>
    <div class="form-actions"><button type="submit">Save student</button><a class="cancel" href="{{ url_for('index') }}">Cancel</a></div>
  </form>
</section>
{% endblock %}
''',
"static/style.css": r'''*{box-sizing:border-box}body{margin:0;background:#f3f6fb;color:#1f2937;font-family:Arial,sans-serif}.container{max-width:1050px;margin:36px auto;padding:0 22px}header{display:flex;justify-content:space-between;align-items:center;margin-bottom:38px}.brand{font-size:21px;font-weight:800;color:#172554;text-decoration:none}.tagline,footer,.count{color:#64748b;font-size:13px}.heading{display:flex;justify-content:space-between;align-items:center;margin-bottom:22px}h1{margin:0 0 7px;font-size:28px}p{color:#64748b;margin:0}.button,button{background:#2563eb;color:white;border:0;border-radius:7px;padding:11px 16px;text-decoration:none;font-weight:700;cursor:pointer;font-size:14px}.search{display:flex;gap:9px;margin-bottom:18px}.search input{flex:1}.search input,input{padding:12px;border:1px solid #cbd5e1;border-radius:7px;font:inherit}.clear,.cancel{align-self:center;color:#475569}.table-wrap,.form-card{background:white;border:1px solid #e2e8f0;border-radius:12px;overflow:hidden;box-shadow:0 5px 20px #0f172a08}table{width:100%;border-collapse:collapse;text-align:left}th,td{padding:15px 13px;border-bottom:1px solid #e2e8f0;font-size:14px}th{background:#f8fafc;color:#475569;font-size:12px;text-transform:uppercase;letter-spacing:.04em}tr:last-child td{border-bottom:0}.actions{display:flex;gap:12px;align-items:center}.actions a{color:#2563eb;text-decoration:none;font-weight:700}.actions form{margin:0}.delete{background:#fee2e2;color:#b91c1c;padding:7px 10px}.empty{text-align:center;color:#64748b;padding:30px}.count{margin-top:13px}.form-card{max-width:560px;padding:28px}.form-card h1{font-size:25px}.form-card>p{margin-bottom:22px}.form-card label{display:block;font-size:14px;font-weight:700;margin:15px 0}.form-card input{display:block;width:100%;margin-top:7px}.form-actions{display:flex;gap:18px;align-items:center;margin-top:24px}.notice{padding:12px 15px;border-radius:7px;margin-bottom:15px;font-size:14px}.success{background:#dcfce7;color:#166534}.error{background:#fee2e2;color:#991b1b}footer{text-align:center;margin:36px 0}@media(max-width:700px){.heading{align-items:flex-start;gap:15px;flex-direction:column}.table-wrap{overflow-x:auto}table{min-width:750px}header{gap:10px;align-items:flex-start;flex-direction:column}.search{flex-wrap:wrap}.search input{min-width:100%}}
''',
"requirements.txt": "Flask>=3.0,<4.0\n",
"README.md": r'''# Student Manager — Flask + SQLite

A beginner-friendly CRUD mini-project for managing student records.

## Features
- Add, view, edit and delete student records
- Search by student name, email or course
- SQLite database created automatically
- Basic form validation and duplicate-email handling
- Responsive interface

## Tech stack
Python, Flask, SQLite, HTML, CSS, Jinja2

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Create and activate a virtual environment (recommended):

   **Windows**
   ```bash
   python -m venv venv
   venv\\Scripts\\activate
   ```

   **macOS/Linux**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. Start the application:
   ```bash
   python app.py
   ```

6. Open http://127.0.0.1:5000 in your browser.

The `students.db` SQLite file is created automatically the first time the app starts.

## Database table

`students(id, name, email, course, year)`

## Possible improvements
- Add login and role-based access
- Export records to CSV
- Add pagination and course filters
- Add automated tests with pytest

## Resume description

**Student Record Management System | Python, Flask, SQLite, HTML, CSS**
- Developed a web-based CRUD application to manage student records using Flask and SQLite.
- Implemented search, input validation, duplicate-email handling and responsive user interfaces.
'''
}
for rel, content in files.items():
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

zip_path = "/mnt/data/flask_sql_student_manager.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, names in os.walk(base):
        for name in names:
            p = os.path.join(root, name)
            z.write(p, os.path.relpath(p, base))
print(zip_path)
