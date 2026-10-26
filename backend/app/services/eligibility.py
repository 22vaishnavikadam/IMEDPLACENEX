"""Deterministic placement-drive eligibility checks (no AI involved)."""
from datetime import datetime, timezone


def check_eligibility(student, drive):
    rules = drive.get("eligibility", {})
    reasons, missing = [], []
    if student.get("cgpa", 0) < rules.get("min_cgpa", 0):
        reasons.append("Minimum CGPA not met")
    if rules.get("departments") and student.get("department") not in rules["departments"]:
        reasons.append("Department not eligible")
    if rules.get("graduation_year") and student.get("graduation_year") != rules["graduation_year"]:
        reasons.append("Graduation year not eligible")
    if student.get("backlogs", 0) > rules.get("max_backlogs", 999):
        reasons.append("Backlog criteria not met")
    missing = sorted(set(s.lower() for s in rules.get("required_skills", [])) - set(s.lower() for s in student.get("skills", [])))
    if missing:
        reasons.append("Required skills are missing")
    if drive.get("status") != "open":
        reasons.append("Drive is not open")
    deadline = drive.get("deadline")
    if deadline:
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if deadline < datetime.now(timezone.utc):
            reasons.append("Application deadline has passed")
    return {"eligible": not reasons, "reasons": reasons, "missingSkills": missing}
