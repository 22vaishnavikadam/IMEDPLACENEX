"""Authenticated placement management API. Business rules stay in small helpers."""
from datetime import datetime, timedelta, timezone
from functools import wraps
import re

from bson import ObjectId
from flask import Blueprint, current_app, g, request
from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError

from app.db import get_database
from app.services.eligibility import check_eligibility as eligibility
from app.services.notifications import create_notification
from app.utils.responses import error, success

core_bp = Blueprint("core", __name__)


def now():
    return datetime.now(timezone.utc)


def public(doc):
    if not doc:
        return doc
    return {("id" if k == "_id" else k): (str(v) if isinstance(v, ObjectId) else v)
            for k, v in doc.items() if k != "password_hash"}


def token_for(user):
    import jwt
    secret = current_app.config.get("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET must be configured before authentication is enabled")
    payload = {"sub": str(user["_id"]), "role": user["role"],
               "exp": now() + timedelta(hours=current_app.config.get("JWT_EXPIRY_HOURS", 8))}
    return jwt.encode(payload, secret, algorithm="HS256")


def auth_required(role=None):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            token = header.removeprefix("Bearer ").strip()
            try:
                import jwt
                payload = jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])
                user = get_database().users.find_one({"_id": ObjectId(payload["sub"]), "is_active": True})
            except Exception:
                return error("A valid login is required", 401)
            if not user:
                return error("Account is unavailable", 401)
            if role and user["role"] != role:
                return error("You do not have access to this resource", 403)
            g.user = user
            return fn(*args, **kwargs)
        return wrapped
    return decorate


def clean_str(value, label, required=False, limit=300):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{label} is required")
    if len(value) > limit:
        raise ValueError(f"{label} must be {limit} characters or fewer")
    return value


def body_json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("A JSON object is required")
    return data


def record_error(exc):
    return error(str(exc), 400)


def clean_string_list(value, label, limit=100):
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError(f"{label} must be a list of text values")
    cleaned = [item.strip()[:150] for item in value if item.strip()]
    if len(cleaned) > limit:
        raise ValueError(f"{label} cannot contain more than {limit} values")
    return list(dict.fromkeys(cleaned))


def eligibility_rules(value):
    if not isinstance(value, dict):
        raise ValueError("Eligibility criteria must be an object")
    min_cgpa = float(value.get("min_cgpa", 0))
    max_backlogs = int(value.get("max_backlogs", 0))
    graduation_year = int(value["graduation_year"]) if value.get("graduation_year") else None
    if not 0 <= min_cgpa <= 10:
        raise ValueError("Minimum CGPA must be between 0 and 10")
    if max_backlogs < 0:
        raise ValueError("Maximum backlogs cannot be negative")
    if graduation_year is not None and not 1900 <= graduation_year <= 2200:
        raise ValueError("Graduation year is out of range")
    return {
        "min_cgpa": min_cgpa,
        "departments": clean_string_list(value.get("departments", []), "Departments"),
        "graduation_year": graduation_year,
        "max_backlogs": max_backlogs,
        "required_skills": clean_string_list(value.get("required_skills", []), "Required skills"),
    }


@core_bp.before_request
def ensure_indexes():
    # A cheap one-time-per-app hook; MongoDB makes repeated create_index calls safe.
    if current_app.extensions.get("core_indexes_ready") or "mongo_db" not in current_app.extensions:
        return
    db = get_database()
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.students.create_index([("user_id", ASCENDING)], unique=True)
    db.students.create_index([("enrollment_no", ASCENDING)], unique=True)
    db.applications.create_index([("student_id", ASCENDING), ("drive_id", ASCENDING)], unique=True)
    db.notifications.create_index([("user_id", ASCENDING), ("created_at", -1)])
    db.round_results.create_index([("round_id", ASCENDING), ("student_id", ASCENDING)], unique=True)
    db.ai_usage.create_index([("user_id", ASCENDING), ("day", ASCENDING)], unique=True)
    db.ai_usage.create_index("created_at", expireAfterSeconds=45 * 24 * 60 * 60)
    current_app.extensions["core_indexes_ready"] = True


@core_bp.post("/auth/register")
def register():
    try:
        data = body_json()
        email = clean_str(data.get("email"), "Email", True, 254).lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise ValueError("Enter a valid email address")
        password = clean_str(data.get("password"), "Password", True, 128)
        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters")
        name = clean_str(data.get("name"), "Name", True, 120)
        department = clean_str(data.get("department"), "Department", True, 100)
        enrollment = clean_str(data.get("enrollment_no"), "Enrollment number", True, 60)
        year = int(data.get("graduation_year"))
        if not 1900 <= year <= 2200:
            raise ValueError("Graduation year is out of range")
        import bcrypt
        user = {"email": email, "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt()),
                "role": "student", "is_active": True, "created_at": now()}
        db = get_database()
        if db.students.find_one({"enrollment_no": enrollment}):
            return error("An account with that enrollment number already exists", 409)
        result = db.users.insert_one(user)
        student = {"user_id": result.inserted_id, "name": name, "department": department,
                   "enrollment_no": enrollment, "graduation_year": year, "cgpa": 0,
                   "backlogs": 0, "skills": [], "projects": [], "interests": [],
                   "placement_status": "seeking", "created_at": now(), "updated_at": now()}
        try:
            db.students.insert_one(student)
        except DuplicateKeyError:
            db.users.delete_one({"_id": result.inserted_id})
            raise
        user["_id"] = result.inserted_id
        return success({"token": token_for(user), "user": public(user), "profile": public(student)}, 201)
    except DuplicateKeyError:
        return error("An account with that email or enrollment number already exists", 409)
    except (ValueError, TypeError) as exc:
        return record_error(exc)


@core_bp.post("/auth/login")
def login():
    try:
        data = body_json()
        email = clean_str(data.get("email"), "Email", True).lower()
        password = clean_str(data.get("password"), "Password", True, 128)
        import bcrypt
        user = get_database().users.find_one({"email": email, "is_active": True})
        if not user or not bcrypt.checkpw(password.encode(), user["password_hash"]):
            return error("Email or password is incorrect", 401)
        profile = get_database().students.find_one({"user_id": user["_id"]}) if user["role"] == "student" else None
        return success({"token": token_for(user), "user": public(user), "profile": public(profile)})
    except (ValueError, TypeError) as exc:
        return record_error(exc)


@core_bp.get("/auth/me")
@auth_required()
def me():
    user = public(g.user)
    profile = get_database().students.find_one({"user_id": g.user["_id"]}) if g.user["role"] == "student" else None
    return success({"user": user, "profile": public(profile)})


@core_bp.route("/student/profile", methods=["GET", "PUT"])
@auth_required("student")
def student_profile():
    db = get_database()
    profile = db.students.find_one({"user_id": g.user["_id"]})
    if request.method == "GET":
        return success(public(profile))
    try:
        data = body_json()
        fields = ("name", "department", "phone", "linkedin", "github")
        updates = {key: clean_str(data.get(key, profile.get(key, "")), key, key in ("name", "department"), 200) for key in fields}
        for key in ("cgpa", "backlogs", "graduation_year"):
            if key in data:
                updates[key] = float(data[key]) if key == "cgpa" else int(data[key])
        if not 0 <= float(updates.get("cgpa", profile.get("cgpa", 0))) <= 10:
            raise ValueError("CGPA must be between 0 and 10")
        if int(updates.get("backlogs", profile.get("backlogs", 0))) < 0:
            raise ValueError("Backlogs cannot be negative")
        if not 1900 <= int(updates.get("graduation_year", profile.get("graduation_year", 2026))) <= 2200:
            raise ValueError("Graduation year is out of range")
        for key in ("skills", "projects", "interests"):
            if key in data:
                if not isinstance(data[key], list) or any(not isinstance(v, str) for v in data[key]):
                    raise ValueError(f"{key} must be a list of text values")
                updates[key] = [v.strip()[:200] for v in data[key] if v.strip()][:100]
        updates["updated_at"] = now()
        db.students.update_one({"_id": profile["_id"]}, {"$set": updates})
        return success(public(db.students.find_one({"_id": profile["_id"]})))
    except (ValueError, TypeError) as exc:
        return record_error(exc)


@core_bp.get("/student/drives")
@auth_required("student")
def student_drives():
    student = get_database().students.find_one({"user_id": g.user["_id"]})
    rows = []
    for drive in get_database().placement_drives.find({"status": {"$in": ["open", "closed"]}}).sort("deadline", 1):
        company = get_database().companies.find_one({"_id": drive.get("company_id")})
        item = public(drive)
        item["company"] = company.get("name", "Company") if company else "Company"
        item["eligibility_check"] = eligibility(student, drive)
        rows.append(item)
    return success(rows)


@core_bp.get("/admin/students")
@auth_required("admin")
def admin_students():
    return success([public(s) for s in get_database().students.find().sort("name", 1)])


@core_bp.route("/admin/companies", methods=["GET", "POST"])
@auth_required("admin")
def companies():
    db = get_database()
    if request.method == "GET": return success([public(c) for c in db.companies.find().sort("name", 1)])
    try:
        data = body_json()
        company = {"name": clean_str(data.get("name"), "Name", True, 150),
                   "website": clean_str(data.get("website"), "Website", limit=300),
                   "location": clean_str(data.get("location"), "Location", limit=150),
                   "description": clean_str(data.get("description"), "Description", limit=2000), "created_at": now()}
        result = db.companies.insert_one(company)
        company["_id"] = result.inserted_id
        return success(public(company), 201)
    except ValueError as exc: return record_error(exc)


@core_bp.route("/admin/companies/<company_id>", methods=["PATCH", "DELETE"])
@auth_required("admin")
def company_detail(company_id):
    db = get_database()
    try:
        oid = ObjectId(company_id)
        company = db.companies.find_one({"_id": oid})
        if not company: return error("Company was not found", 404)
        if request.method == "DELETE":
            if db.placement_drives.count_documents({"company_id": oid}):
                return error("Company is linked to placement drives and cannot be deleted", 409)
            db.companies.delete_one({"_id": oid})
            return success({"deleted": True, "id": company_id})
        data = body_json()
        updates = {}
        for key, limit in (("name", 150), ("website", 300), ("location", 150), ("description", 2000)):
            if key in data:
                updates[key] = clean_str(data[key], key.title(), key == "name", limit)
        if updates: db.companies.update_one({"_id": oid}, {"$set": {**updates, "updated_at": now()}})
        return success(public(db.companies.find_one({"_id": oid})))
    except (ValueError, TypeError) as exc: return record_error(exc)


@core_bp.route("/admin/drives", methods=["GET", "POST"])
@auth_required("admin")
def drives():
    db = get_database()
    if request.method == "GET": return success([public(d) for d in db.placement_drives.find().sort("created_at", -1)])
    try:
        data = body_json()
        company_id = ObjectId(data["company_id"])
        if not db.companies.find_one({"_id": company_id}): raise ValueError("Company was not found")
        rules = eligibility_rules(data.get("eligibility", {}))
        package = float(data.get("package_lpa", 0))
        if package < 0: raise ValueError("Package cannot be negative")
        deadline = datetime.fromisoformat(data["deadline"])
        deadline = deadline.replace(tzinfo=timezone.utc) if deadline.tzinfo is None else deadline.astimezone(timezone.utc)
        drive_date = datetime.fromisoformat(data["drive_date"]) if data.get("drive_date") else None
        if drive_date and drive_date.tzinfo is None: drive_date = drive_date.replace(tzinfo=timezone.utc)
        if drive_date and drive_date.tzinfo: drive_date = drive_date.astimezone(timezone.utc)
        drive = {"company_id": company_id, "created_by": g.user["_id"],
                 "job_role": clean_str(data.get("job_role"), "Job role", True, 150),
                 "description": clean_str(data.get("description"), "Description", limit=5000),
                 "package_lpa": package,
                 "eligibility": rules,
                 "deadline": deadline,
                 "drive_date": drive_date,
                 "status": data.get("status", "draft"), "created_at": now()}
        if drive["status"] not in ("draft", "open", "closed", "completed"): raise ValueError("Invalid drive status")
        result = db.placement_drives.insert_one(drive)
        drive["_id"] = result.inserted_id
        return success(public(drive), 201)
    except (ValueError, TypeError, KeyError) as exc: return record_error(exc)


@core_bp.route("/admin/drives/<drive_id>", methods=["PATCH", "DELETE"])
@auth_required("admin")
def drive_detail(drive_id):
    db = get_database()
    try:
        oid = ObjectId(drive_id)
        drive = db.placement_drives.find_one({"_id": oid})
        if not drive: return error("Drive was not found", 404)
        if request.method == "DELETE":
            if db.applications.count_documents({"drive_id": oid}) or db.placement_rounds.count_documents({"drive_id": oid}):
                return error("Drive has applications or rounds and cannot be deleted", 409)
            db.placement_drives.delete_one({"_id": oid})
            return success({"deleted": True, "id": drive_id})
        data = body_json()
        updates = {}
        if "company_id" in data:
            company_id = ObjectId(data["company_id"])
            if not db.companies.find_one({"_id": company_id}): raise ValueError("Company was not found")
            updates["company_id"] = company_id
        if "job_role" in data: updates["job_role"] = clean_str(data["job_role"], "Job role", True, 150)
        if "description" in data: updates["description"] = clean_str(data["description"], "Description", limit=5000)
        if "package_lpa" in data:
            updates["package_lpa"] = float(data["package_lpa"])
            if updates["package_lpa"] < 0: raise ValueError("Package cannot be negative")
        if "status" in data:
            if data["status"] not in ("draft", "open", "closed", "completed"): raise ValueError("Invalid drive status")
            updates["status"] = data["status"]
        if "deadline" in data:
            deadline = datetime.fromisoformat(data["deadline"])
            updates["deadline"] = deadline.replace(tzinfo=timezone.utc) if deadline.tzinfo is None else deadline.astimezone(timezone.utc)
        if "eligibility" in data:
            rules = data["eligibility"]
            updates["eligibility"] = eligibility_rules(rules)
        if updates: db.placement_drives.update_one({"_id": oid}, {"$set": {**updates, "updated_at": now()}})
        return success(public(db.placement_drives.find_one({"_id": oid})))
    except (ValueError, TypeError, KeyError) as exc: return record_error(exc)


@core_bp.route("/student/applications", methods=["GET", "POST"])
@auth_required("student")
def student_applications():
    db = get_database()
    student = db.students.find_one({"user_id": g.user["_id"]})
    if request.method == "GET":
        rows = []
        for app in db.applications.find({"student_id": student["_id"]}).sort("applied_at", -1):
            item = public(app); drive = db.placement_drives.find_one({"_id": app["drive_id"]})
            item["drive"] = public(drive); item["company"] = public(db.companies.find_one({"_id": drive["company_id"]})) if drive else None
            rows.append(item)
        return success(rows)
    try:
        drive_id = ObjectId(body_json().get("drive_id", ""))
        drive = db.placement_drives.find_one({"_id": drive_id})
        if not drive: return error("Drive was not found", 404)
        check = eligibility(student, drive)
        if not check["eligible"]: return error({"message": "You are not eligible to apply", **check}, 400)
        app = {"student_id": student["_id"], "drive_id": drive_id, "status": "applied", "applied_at": now()}
        result = db.applications.insert_one(app); app["_id"] = result.inserted_id
        create_notification(db, g.user["_id"], "Application submitted", f"Your application for {drive['job_role']} was submitted.", "application")
        return success(public(app), 201)
    except DuplicateKeyError: return error("You have already applied to this drive", 409)
    except (ValueError, TypeError) as exc: return record_error(exc)


@core_bp.route("/admin/applications", methods=["GET", "PATCH"])
@auth_required("admin")
def admin_applications():
    db = get_database()
    if request.method == "GET":
        rows = []
        for app in db.applications.find().sort("applied_at", -1):
            item = public(app); item["student"] = public(db.students.find_one({"_id": app["student_id"]})); item["drive"] = public(db.placement_drives.find_one({"_id": app["drive_id"]})); rows.append(item)
        return success(rows)
    try:
        data = body_json(); app_id = ObjectId(data.get("application_id", "")); status = data.get("status")
        if status not in ("shortlisted", "rejected", "selected", "applied"): raise ValueError("Invalid application status")
        app = db.applications.find_one({"_id": app_id})
        if not app: return error("Application was not found", 404)
        db.applications.update_one({"_id": app_id}, {"$set": {"status": status}})
        student = db.students.find_one({"_id": app["student_id"]})
        if status == "selected":
            drive = db.placement_drives.find_one({"_id": app["drive_id"]})
            if drive:
                db.placement_history.update_one(
                    {"student_id": app["student_id"], "drive_id": app["drive_id"]},
                    {"$set": {"student_id": app["student_id"], "drive_id": app["drive_id"],
                              "company_id": drive["company_id"], "job_role": drive["job_role"],
                              "package_lpa": drive.get("package_lpa", 0), "placement_year": now().year}},
                    upsert=True,
                )
                db.students.update_one({"_id": app["student_id"]}, {"$set": {"placement_status": "placed"}})
        else:
            db.placement_history.delete_one({"student_id": app["student_id"], "drive_id": app["drive_id"]})
            still_selected = db.applications.count_documents({"student_id": app["student_id"], "status": "selected"})
            if not still_selected:
                db.students.update_one({"_id": app["student_id"]}, {"$set": {"placement_status": "seeking"}})
        create_notification(db, student["user_id"], "Application update", f"Your application status is now {status}.", "application")
        return success({"id": str(app_id), "status": status})
    except (ValueError, TypeError) as exc: return record_error(exc)


@core_bp.route("/admin/rounds", methods=["GET", "POST"])
@auth_required("admin")
def rounds():
    db = get_database()
    if request.method == "GET": return success([public(r) for r in db.placement_rounds.find().sort([("drive_id", 1), ("order", 1)])])
    try:
        data = body_json(); drive_id = ObjectId(data.get("drive_id", ""))
        if not db.placement_drives.find_one({"_id": drive_id}): raise ValueError("Drive was not found")
        order = int(data.get("order", 1))
        if order < 1: raise ValueError("Round order must be at least 1")
        round_date = datetime.fromisoformat(data["date"]) if data.get("date") else None
        if round_date and round_date.tzinfo is None: round_date = round_date.replace(tzinfo=timezone.utc)
        if round_date and round_date.tzinfo: round_date = round_date.astimezone(timezone.utc)
        round_doc = {"drive_id": drive_id, "name": clean_str(data.get("name"), "Name", True, 150), "type": clean_str(data.get("type"), "Type", True, 80), "order": order, "date": round_date, "mode": clean_str(data.get("mode"), "Mode", limit=100), "status": "scheduled", "created_at": now()}
        res = db.placement_rounds.insert_one(round_doc); round_doc["_id"] = res.inserted_id
        return success(public(round_doc), 201)
    except (ValueError, TypeError, KeyError) as exc: return record_error(exc)


@core_bp.route("/admin/results", methods=["GET", "POST"])
@auth_required("admin")
def results():
    db = get_database()
    if request.method == "GET": return success([public(r) for r in db.round_results.find().sort("created_at", -1)])
    try:
        data = body_json(); round_id = ObjectId(data.get("round_id", "")); student_id = ObjectId(data.get("student_id", ""))
        round_doc = db.placement_rounds.find_one({"_id": round_id})
        if not round_doc: raise ValueError("Round was not found")
        drive_id = ObjectId(data.get("drive_id", ""))
        if round_doc["drive_id"] != drive_id: raise ValueError("Round does not belong to this drive")
        if not db.students.find_one({"_id": student_id}): raise ValueError("Student was not found")
        if not db.applications.find_one({"student_id": student_id, "drive_id": drive_id}): raise ValueError("Student has not applied to this drive")
        outcome = data.get("result")
        if outcome not in ("pass", "fail", "pending"): raise ValueError("Result must be pass, fail, or pending")
        score = float(data.get("score", 0))
        if not 0 <= score <= 100: raise ValueError("Score must be between 0 and 100")
        published = data.get("published", False)
        if not isinstance(published, bool): raise ValueError("Published must be true or false")
        doc = {"round_id": round_id, "drive_id": drive_id, "student_id": student_id, "result": outcome, "score": score, "remarks": clean_str(data.get("remarks"), "Remarks", limit=1000), "published": published, "created_at": now()}
        previous = db.round_results.find_one({"round_id": round_id, "student_id": student_id})
        db.round_results.update_one({"round_id": round_id, "student_id": student_id}, {"$set": doc}, upsert=True)
        saved = db.round_results.find_one({"round_id": round_id, "student_id": student_id})
        if published and (not previous or not previous.get("published")):
            student = db.students.find_one({"_id": student_id})
            create_notification(db, student["user_id"], "Placement round result published", f"A result for your {round_doc['name']} round is now available.", "result")
        return success(public(saved), 201)
    except (ValueError, TypeError, KeyError) as exc: return record_error(exc)


@core_bp.get("/student/results")
@auth_required("student")
def student_results():
    student = get_database().students.find_one({"user_id": g.user["_id"]})
    return success([public(r) for r in get_database().round_results.find({"student_id": student["_id"], "published": True}).sort("created_at", -1)])


@core_bp.get("/student/rounds")
@auth_required("student")
def student_rounds():
    db = get_database()
    student = db.students.find_one({"user_id": g.user["_id"]})
    drive_ids = [app["drive_id"] for app in db.applications.find({"student_id": student["_id"]})]
    rounds_out = []
    for row in db.placement_rounds.find({"drive_id": {"$in": drive_ids}}).sort("order", 1):
        item = public(row)
        result = db.round_results.find_one({"round_id": row["_id"], "student_id": student["_id"], "published": True})
        item["result"] = public(result)
        drive = db.placement_drives.find_one({"_id": row["drive_id"]})
        item["job_role"] = drive.get("job_role") if drive else None
        rounds_out.append(item)
    return success(rounds_out)


@core_bp.route("/student/notifications", methods=["GET", "PATCH"])
@auth_required("student")
def student_notifications():
    db = get_database()
    if request.method == "GET": return success([public(n) for n in db.notifications.find({"user_id": g.user["_id"]}).sort("created_at", -1).limit(100)])
    try:
        nid = ObjectId(body_json().get("id", "")); db.notifications.update_one({"_id": nid, "user_id": g.user["_id"]}, {"$set": {"is_read": True}}); return success({"id": str(nid), "is_read": True})
    except (ValueError, TypeError) as exc: return record_error(exc)


@core_bp.get("/admin/analytics")
@auth_required("admin")
def analytics():
    db = get_database()
    return success({"students": db.students.count_documents({}), "companies": db.companies.count_documents({}), "drives": db.placement_drives.count_documents({}), "applications": db.applications.count_documents({}), "shortlisted": db.applications.count_documents({"status": "shortlisted"}), "placed": db.applications.count_documents({"status": "selected"})})


@core_bp.get("/admin/history")
@auth_required("admin")
def placement_history():
    db = get_database()
    rows = []
    for history in db.placement_history.find().sort("placement_year", -1):
        row = public(history)
        student = db.students.find_one({"_id": history["student_id"]})
        company = db.companies.find_one({"_id": history["company_id"]})
        row["student_name"] = student.get("name") if student else None
        row["company_name"] = company.get("name") if company else None
        rows.append(row)
    return success(rows)


@core_bp.route("/admin/notifications", methods=["GET", "POST"])
@auth_required("admin")
def admin_notifications():
    db = get_database()
    if request.method == "GET":
        return success([public(n) for n in db.notifications.find().sort("created_at", -1).limit(200)])
    try:
        data = body_json()
        title = clean_str(data.get("title"), "Title", True, 150)
        message = clean_str(data.get("message"), "Message", True, 2000)
        target = data.get("student_id")
        if target:
            student = db.students.find_one({"_id": ObjectId(target)})
            if not student: return error("Student was not found", 404)
            user_ids = [student["user_id"]]
        else:
            user_ids = [user["_id"] for user in db.users.find({"role": "student", "is_active": True}, {"_id": 1})]
        for uid in user_ids:
            create_notification(db, uid, title, message, "admin")
        return success({"sent": len(user_ids)}, 201)
    except (ValueError, TypeError) as exc:
        return record_error(exc)
