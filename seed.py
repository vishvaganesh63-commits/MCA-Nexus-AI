"""Creates the database tables and inserts demo data.  Run:  python seed.py"""
import os
import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()
conn = pymysql.connect(host=os.getenv("DB_HOST", "localhost"), port=int(os.getenv("DB_PORT", "3306")),
                       user=os.getenv("DB_USER", "root"), password=os.getenv("DB_PASSWORD", ""),
                       autocommit=True, charset="utf8mb4")
cur = conn.cursor()
for stmt in open("schema.sql", encoding="utf-8").read().split(";"):
    if stmt.strip():
        cur.execute(stmt)
cur.execute("USE " + os.getenv("DB_NAME", "mca_nexus"))

ROLES = {
    "Python Developer": ("Develop backend applications using Python, Django, Flask and REST APIs. Work with SQL databases, Git and Docker.",
                         ["python", "django", "rest apis", "sql", "git", "docker"]),
    "Data Analyst": ("Analyse data using Python, SQL, Excel and pandas. Build dashboards and visualisations with Power BI.",
                     ["python", "sql", "excel", "pandas", "power bi", "statistics"]),
    "Full Stack Developer": ("Build web applications with HTML, CSS, JavaScript, React and Node.js. Design REST APIs and manage SQL databases.",
                             ["html", "css", "javascript", "react", "node.js", "sql", "git"]),
    "Machine Learning Intern": ("Train and evaluate machine learning models using Python, scikit-learn, NumPy and pandas. Basic statistics required.",
                                ["python", "machine learning", "scikit-learn", "numpy", "pandas", "statistics"]),
}
for title, (desc, skills) in ROLES.items():
    cur.execute("INSERT INTO job_roles (title, description) VALUES (%s,%s)", (title, desc))
    jid = cur.lastrowid
    for s in skills:
        cur.execute("INSERT INTO job_role_skills (job_id, skill) VALUES (%s,%s)", (jid, s))

def add_user(name, email, pw, role):
    cur.execute("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,%s)",
                (name, email, generate_password_hash(pw), role))
    return cur.lastrowid

add_user("Dr. R. Venkatesh", "hod@dsu.edu", "hod123", "hod")

# name, email, reg_no, cgpa, projects, exp_months, communication, skills, resume
STUDENTS = [
    ("Priya S", "priya@dsu.edu", "22MCA045", 8.1, 2, 3, 75,
     ["python", "sql", "html", "css", "git", "pandas"],
     "MCA student. Built a Flask web app and a data analysis project using Python, pandas and SQL. Familiar with Git and HTML/CSS."),
    ("Rahul S", "rahul@dsu.edu", "22MCA031", 6.5, 1, 0, 45,
     ["java", "html"], "Basic Java and HTML knowledge. One college project."),
    ("Sneha K", "sneha@dsu.edu", "22MCA048", 7.2, 2, 2, 60,
     ["python", "django", "sql"], "Python and Django developer with SQL. Built a student portal."),
    ("Arun P", "arun@dsu.edu", "22MCA057", 7.0, 2, 1, 55,
     ["javascript", "html", "css", "react", "sql"], "Frontend projects using React, JavaScript, HTML and CSS."),
    ("Divya R", "divya@dsu.edu", "22MCA063", 8.4, 3, 4, 80,
     ["python", "machine learning", "numpy", "pandas", "scikit-learn", "statistics"],
     "ML projects using scikit-learn, NumPy and pandas. Strong in statistics."),
    ("Karthik V", "karthik@dsu.edu", "22MCA072", 6.9, 1, 0, 50,
     ["python", "excel", "sql"], "Python and Excel basics. Learning SQL."),
]
for name, email, reg, cgpa, proj, exp, comm, skills, resume in STUDENTS:
    uid = add_user(name, email, "student123", "student")
    cur.execute("INSERT INTO student_profiles (user_id,reg_no,year,cgpa,projects_count,experience_months,communication_score) "
                "VALUES (%s,%s,2,%s,%s,%s,%s)", (uid, reg, cgpa, proj, exp, comm))
    for s in skills:
        cur.execute("INSERT INTO student_skills (user_id, skill) VALUES (%s,%s)", (uid, s))
    cur.execute("INSERT INTO resumes (user_id, filename, resume_text) VALUES (%s,%s,%s)", (uid, "demo-resume.txt", resume))

print("Database ready!  HOD: hod@dsu.edu / hod123   Student: priya@dsu.edu / student123")
