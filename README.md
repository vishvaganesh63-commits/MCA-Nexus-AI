# MCA Nexus AI
AI-Powered Placement Readiness and Resume Matching System (Flask + MySQL + Tailwind + Chart.js, installable as a PWA app).

## Features
- Role-based login: Student and HOD
- Placement readiness score (weighted: technical 30%, projects 20%, academics 20%, experience 15%, communication 15%)
- Resume vs Job Description matching (skill coverage 70% + TF-IDF cosine similarity 30%)
- Skill gap analysis, AI resume suggestions, learning roadmap
- HOD dashboard: readiness distribution, in-demand skills, role-wise match, at-risk students, job role management
- Installable as an app (manifest.json + service worker)

## Setup (Windows)
1. Install Python 3.10+ and MySQL Server (you already did MySQL).
2. Open this folder in VS Code terminal and run:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and put YOUR MySQL root password in `DB_PASSWORD`.
4. Create database and demo data (this also resets all tables):
   ```
   python seed.py
   ```
5. Run the app:
   ```
   python app.py
   ```
6. Open http://127.0.0.1:5000 in the browser.

## Demo logins
| Role    | Email           | Password   |
|---------|-----------------|------------|
| HOD     | hod@dsu.edu     | hod123     |
| Student | priya@dsu.edu   | student123 |

Other students: rahul@, sneha@, arun@, divya@, karthik@dsu.edu (password `student123`).

## Install as an app
Open the site in Chrome or Edge, then click the "Install" icon in the address bar.

## Project structure
```
app.py          Flask routes and APIs
db.py           MySQL connection helper
matching.py     TF-IDF matching, skill extraction, readiness scoring
schema.sql      MySQL tables
seed.py         Creates tables + demo data
templates/      login, student dashboard, HOD dashboard
static/         PWA manifest, service worker, icons
```

## Check data in MySQL Workbench
Connect to Local instance, then run:
```sql
USE mca_nexus;
SELECT * FROM users;
SELECT * FROM job_roles;
```
