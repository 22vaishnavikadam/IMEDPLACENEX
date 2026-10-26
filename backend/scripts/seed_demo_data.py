"""Insert a small, repeatable IMEDPLACENEX Flow demo dataset into the configured MongoDB."""
from datetime import datetime, timedelta, timezone
import getpass
import os
import sys

import bcrypt
from bson import ObjectId
from pymongo.errors import PyMongoError

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from app.db import get_database


def oid(value):
    return ObjectId(value)


def seed_once(collection, document):
    """Insert only when the fixed demo ID is absent; preserve user edits on reruns."""
    collection.update_one(
        {"_id": document["_id"]},
        {"$setOnInsert": document},
        upsert=True,
    )


def main():
    password = getpass.getpass("Choose a demo password for both sample students (12+ characters): ")
    if len(password) < 12:
        raise SystemExit("Use a password of at least 12 characters; no data was written.")
    confirmation = getpass.getpass("Confirm demo password: ")
    if password != confirmation:
        raise SystemExit("Passwords did not match; no data was written.")

    app = create_app()
    with app.app_context():
        db = get_database()
        try:
            db.command("ping")
        except PyMongoError as exc:
            raise SystemExit(
                f"Could not reach MongoDB ({type(exc).__name__}). Check the Atlas cluster status, "
                "network/VPN firewall, IP allowlist, and backend/.env connection URI. No demo data was written."
            ) from None

        # Keep the application's uniqueness guarantees even before the first API request.
        db.users.create_index("email", unique=True)
        db.students.create_index("user_id", unique=True)
        db.students.create_index("enrollment_no", unique=True)
        db.applications.create_index([("student_id", 1), ("drive_id", 1)], unique=True)

        student_a, student_b = oid("670000000000000000000001"), oid("670000000000000000000002")
        company_a, company_b = oid("670000000000000000000011"), oid("670000000000000000000012")
        drive_a, drive_b = oid("670000000000000000000021"), oid("670000000000000000000022")
        round_a, round_b = oid("670000000000000000000031"), oid("670000000000000000000032")
        today = datetime.now(timezone.utc)
        password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

        for user_id, email, name, enrollment, cgpa, skills in (
            (student_a, "student1@demo.local", "Aarav Sharma", "DEMO-MCA-001", 8.4, ["Python", "SQL", "Machine Learning"]),
            (student_b, "student2@demo.local", "Diya Patel", "DEMO-MCA-002", 7.6, ["Java", "SQL", "React"]),
        ):
            seed_once(db.users, {
                "_id": user_id, "email": email, "password_hash": password_hash,
                "role": "student", "is_active": True, "created_at": today,
            })
            seed_once(db.students, {
                "_id": oid("68000000000000000000000" + str(1 if user_id == student_a else 2)),
                "user_id": user_id, "name": name, "department": "MCA",
                "enrollment_no": enrollment, "graduation_year": 2027,
                "cgpa": cgpa, "backlogs": 0, "skills": skills,
                "projects": ["Campus placement preparation portal"],
                "interests": ["Software engineering", "Data and AI"],
                "placement_status": "seeking", "created_at": today, "updated_at": today,
            })

        seed_once(db.users, {
            "_id": oid("670000000000000000000099"),
            "email": "tpo@demo.local", "name": "Demo TPO",
            "password_hash": password_hash, "role": "admin", "is_active": True,
            "created_at": today,
        })

        seed_once(db.companies, {
            "_id": company_a, "name": "Northstar Technologies", "location": "Pune",
            "website": "https://example.com", "description": "Sample software and data company.",
        })
        seed_once(db.companies, {
            "_id": company_b, "name": "Blue Oak Systems", "location": "Bengaluru",
            "website": "https://example.org", "description": "Sample product engineering company.",
        })

        for drive_id, company_id, role, package, skills, deadline_days in (
            (drive_a, company_a, "Graduate Software Engineer", 7.5, ["Python", "SQL"], 30),
            (drive_b, company_b, "Junior Web Developer", 6.0, ["React", "JavaScript"], 45),
        ):
            seed_once(db.placement_drives, {
                "_id": drive_id, "company_id": company_id, "created_by": oid("670000000000000000000099"),
                "job_role": role, "description": "Sample drive created for local project demonstration.",
                "package_lpa": package,
                "eligibility": {"min_cgpa": 6.0, "departments": ["MCA"], "graduation_year": 2027,
                                "max_backlogs": 0, "required_skills": skills},
                "deadline": today + timedelta(days=deadline_days),
                "drive_date": today + timedelta(days=deadline_days + 7), "status": "open",
                "created_at": today, "updated_at": today,
            })

        seed_once(db.applications, {
            "_id": oid("670000000000000000000041"), "student_id": student_a,
            "drive_id": drive_a, "status": "shortlisted", "applied_at": today,
        })
        seed_once(db.applications, {
            "_id": oid("670000000000000000000042"), "student_id": student_b,
            "drive_id": drive_b, "status": "applied", "applied_at": today,
        })
        seed_once(db.placement_rounds, {
            "_id": round_a, "drive_id": drive_a, "name": "Technical Interview",
            "type": "technical", "order": 1, "date": today + timedelta(days=10),
            "mode": "online", "status": "scheduled", "created_at": today,
        })
        seed_once(db.round_results, {
            "_id": oid("670000000000000000000051"), "round_id": round_a,
            "drive_id": drive_a, "student_id": student_a,
            "result": "pass", "score": 82, "remarks": "Sample published result.",
            "published": True, "created_at": today,
        })
        seed_once(db.notifications, {
            "_id": oid("670000000000000000000061"), "user_id": student_a,
            "title": "You have been shortlisted", "message": "You are shortlisted for the Graduate Software Engineer drive.",
            "type": "application", "is_read": False, "created_at": today,
        })

        print("Demo data is ready. Seeded records are inserted only once and are preserved on reruns.")
        print("Demo logins (same password entered above):")
        print("  tpo@demo.local (TPO/admin)")
        print("  student1@demo.local")
        print("  student2@demo.local")
        print("For local demonstration only; do not deploy these seeded accounts.")


if __name__ == "__main__":
    main()
