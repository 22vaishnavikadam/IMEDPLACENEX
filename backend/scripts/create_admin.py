"""Create the initial TPO/admin account from private environment variables."""
import os
import sys

import bcrypt
from pymongo.errors import DuplicateKeyError

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from app.db import get_database


def main():
    email = os.getenv("TPO_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("TPO_ADMIN_PASSWORD", "")
    name = os.getenv("TPO_ADMIN_NAME", "TPO Administrator").strip()
    if not email or len(password) < 12:
        raise SystemExit("Set TPO_ADMIN_EMAIL and TPO_ADMIN_PASSWORD (at least 12 characters) before running this script.")
    app = create_app()
    with app.app_context():
        db = get_database()
        if db.users.find_one({"email": email}):
            raise SystemExit("An account with that email already exists; no changes were made.")
        db.users.insert_one({"email": email, "name": name, "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt()), "role": "admin", "is_active": True})
        print(f"Created admin account for {email}")


if __name__ == "__main__":
    main()
