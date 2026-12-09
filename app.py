import io
import os
from functools import wraps

from dotenv import load_dotenv
from flask import (Flask, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for, flash)
from werkzeug.security import check_password_hash

load_dotenv()
import db      # noqa: E402
import matching  # noqa: E402

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-me")
app.teardown_appcontext(db.close_db)


def login_required(role):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **k):
            if "uid" not in session:
                return redirect(url_for("login"))
            if session["role"] != role:
                return redirect(url_for("home"))
            return f(*a, **k)
        return wrapper
    return deco


def load_roles():
    roles = db.query("SELECT * FROM job_roles ORDER BY id")
    for r in roles:
        r["skills"] = [x["skill"] for x in db.query(
            "SELECT skill FROM job_role_skills WHERE job_id=%s", (r["id"],))]
    return roles


def analyze(uid, roles):
    p = db.query("SELECT u.name, p.* FROM users u JOIN student_profiles p "
                 "ON p.user_id=u.id WHERE u.id=%s", (uid,), one=True)
    declared = {x["skill"].lower() for x in db.query(
        "SELECT skill FROM student_skills WHERE user_id=%s", (uid,))}
    res = db.query("SELECT filename, resume_text FROM resumes WHERE user_id=%s "
                   "ORDER BY id DESC LIMIT 1", (uid,), one=True)
    text = res["resume_text"] if res else ""
    vocab = {s for r in roles for s in r["skills"]}
    have = declared | matching.extract_skills(text, vocab)
    ms = sorted((matching.match_role(text, have, r) for r in roles),
                key=lambda m: -m["score"])
    return {"profile": p, "matches": ms, "have": sorted(have),
            "readiness": matching.readiness(p, ms), "resume": res}


# ---------- auth ----------
@app.route("/")
def home():
    if "uid" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("hod" if session["role"] == "hod" else "student"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db.query("SELECT * FROM users WHERE email=%s",
                     (request.form["email"].strip().lower(),), one=True)
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.update(uid=u["id"], role=u["role"], name=u["name"])
            return redirect(url_for("home"))
        flash("Invalid email or password")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- student ----------
@app.route("/student")
@login_required("student")
def student():
    return render_template("student.html")


@app.route("/api/student/summary")
@login_required("student")
def student_summary():
    a = analyze(session["uid"], load_roles())
    best = a["matches"][0] if a["matches"] else None
    return jsonify({
        "name": a["profile"]["name"], "reg_no": a["profile"]["reg_no"],
        "readiness": a["readiness"], "matches": a["matches"][:4], "best": best,
        "suggestions": matching.suggestions(best, a["profile"]) if best else [],
        "resume": a["resume"]["filename"] if a["resume"] else None,
    })


@app.route("/api/student/roadmap")
@login_required("student")
def student_roadmap():
    a = analyze(session["uid"], load_roles())
    return jsonify({"role": a["matches"][0]["title"],
                    "steps": matching.roadmap(a["matches"][0])})


@app.route("/student/resume", methods=["POST"])
@login_required("student")
def upload_resume():
    text, name = request.form.get("resume_text", "").strip(), "pasted-text"
    f = request.files.get("file")
    if f and f.filename:
        name = f.filename
        if name.lower().endswith(".pdf"):
            from pypdf import PdfReader
            text = "\n".join(pg.extract_text() or "" for pg in PdfReader(io.BytesIO(f.read())).pages)
        else:
            text = f.read().decode("utf-8", errors="ignore")
    if text:
        db.execute("INSERT INTO resumes (user_id, filename, resume_text) VALUES (%s,%s,%s)",
                   (session["uid"], name, text))
    return redirect(url_for("student"))


# ---------- HOD ----------
@app.route("/hod")
@login_required("hod")
def hod():
    return render_template("hod.html")


@app.route("/api/hod/summary")
@login_required("hod")
def hod_summary():
    roles = load_roles()
    students = db.query("SELECT id FROM users WHERE role='student'")
    rows, dist = [], {"Ready": 0, "At Risk": 0, "Not Ready": 0}
    for s in students:
        a = analyze(s["id"], roles)
        r = a["readiness"]
        dist[r["status"]] += 1
        rows.append({"reg_no": a["profile"]["reg_no"], "name": a["profile"]["name"],
                     "role": a["matches"][0]["title"], "match": a["matches"][0]["score"],
                     "overall": r["overall"], "status": r["status"]})
    demand = {}
    for r in roles:
        for sk in r["skills"]:
            demand[sk] = demand.get(sk, 0) + 1
    top_skills = sorted(((k, round(100 * v / max(1, len(roles)))) for k, v in demand.items()),
                        key=lambda x: -x[1])[:6]
    role_avg = []
    for r in roles:
        sc = [analyze(s["id"], roles)["matches"] for s in students]
        vals = [m["score"] for ms in sc for m in ms if m["job_id"] == r["id"]]
        role_avg.append({"title": r["title"], "avg": round(sum(vals) / len(vals)) if vals else 0})
    rows.sort(key=lambda x: x["overall"])
    return jsonify({
        "total": len(students), "dist": dist, "top_skills": top_skills,
        "role_avg": role_avg, "at_risk": rows[:10],
        "jobs": [{"id": r["id"], "title": r["title"], "skills": r["skills"]} for r in roles],
    })


@app.route("/hod/jobs", methods=["POST"])
@login_required("hod")
def add_job():
    title = request.form["title"].strip()
    desc = request.form["description"].strip()
    skills = [s.strip().lower() for s in request.form["skills"].split(",") if s.strip()]
    if title and skills:
        jid = db.execute("INSERT INTO job_roles (title, description) VALUES (%s,%s)", (title, desc))
        for s in skills:
            db.execute("INSERT INTO job_role_skills (job_id, skill) VALUES (%s,%s)", (jid, s))
    return redirect(url_for("hod"))


# ---------- PWA ----------
@app.route("/sw.js")
def sw():
    resp = send_from_directory("static", "sw.js", mimetype="application/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    return resp


if __name__ == "__main__":
    app.run(debug=True)
