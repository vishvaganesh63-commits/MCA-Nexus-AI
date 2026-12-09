"""AI logic: skill extraction, TF-IDF + cosine similarity, weighted readiness score."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

EXTRA_SKILLS = {"git", "html", "css", "javascript", "java", "c++", "linux", "flask"}


def extract_skills(text, vocab):
    """NLP-lite skill extraction: whole-word match of known skills in resume text."""
    t = text.lower()
    found = set()
    for s in set(vocab) | EXTRA_SKILLS:
        if re.search(r"(?<![a-z0-9+])" + re.escape(s.lower()) + r"(?![a-z0-9+])", t):
            found.add(s.lower())
    return found


def tfidf_similarity(resume_text, jd_text):
    if not resume_text.strip() or not jd_text.strip():
        return 0.0
    vec = TfidfVectorizer(stop_words="english")
    m = vec.fit_transform([resume_text, jd_text])
    return float(cosine_similarity(m[0], m[1])[0][0])


def risk_label(score):
    return "Low Risk" if score >= 70 else "Medium Risk" if score >= 55 else "High Risk"


def match_role(resume_text, have, role):
    """Score = 70% skill coverage + 30% TF-IDF cosine similarity (scaled)."""
    req = {s.lower() for s in role["skills"]}
    have = {s.lower() for s in have}
    matched = sorted(req & have)
    missing = sorted(req - have)
    coverage = len(matched) / len(req) if req else 0
    sim = tfidf_similarity(resume_text, role["description"] + " " + " ".join(req))
    score = round(100 * (0.7 * coverage + 0.3 * min(1.0, sim * 2)))
    return {
        "job_id": role["id"], "title": role["title"], "score": score,
        "risk": risk_label(score), "matched": matched, "missing": missing,
        "extra": len(have - req), "required": len(req),
    }


def readiness(profile, matches):
    """Weighted placement readiness score (0-100)."""
    technical = round(sum(m["score"] for m in matches) / len(matches)) if matches else 0
    projects = min(100, int(profile["projects_count"]) * 25)
    experience = min(100, int(profile["experience_months"]) * 100 // 6)
    communication = int(profile["communication_score"])
    academics = min(100, round(float(profile["cgpa"]) * 10))
    overall = round(0.30 * technical + 0.20 * projects + 0.15 * experience
                    + 0.15 * communication + 0.20 * academics)
    status = "Ready" if overall >= 70 else "At Risk" if overall >= 50 else "Not Ready"
    return {
        "overall": overall, "status": status,
        "components": {"Technical Skills": technical, "Projects": projects,
                       "Experience": experience, "Communication": communication,
                       "Academics": academics},
    }


def suggestions(best, profile):
    tips = []
    for s in best["missing"][:3]:
        tips.append(f"Add a project or certificate showing {s.title()} to your resume.")
    if int(profile["projects_count"]) < 3:
        tips.append("Build 2-3 real projects and link your GitHub repository.")
    tips.append("Include quantifiable achievements (e.g. 'Built a web app used by 200 students').")
    tips.append(f"Use keywords from the {best['title']} job description in your resume.")
    return tips


def roadmap(best):
    steps = [f"Learn {s.title()} (2 weeks)" for s in best["missing"][:4]]
    steps.append("Build 2-3 real projects (3 weeks)")
    steps.append("Practice mock interviews and aptitude (2 weeks)")
    return steps
