"""Per-student daily quota for paid model calls."""
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError
from pymongo import ReturnDocument


def reserve_gemini_call(db, user_id, limit=20):
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    query = {"user_id": user_id, "day": day, "count": {"$lt": limit}}
    updated = db.ai_usage.find_one_and_update(query, {"$inc": {"count": 1}}, return_document=ReturnDocument.AFTER)
    if updated:
        return True
    try:
        db.ai_usage.insert_one({"user_id": user_id, "day": day, "count": 1, "created_at": datetime.now(timezone.utc)})
        return True
    except DuplicateKeyError:
        updated = db.ai_usage.find_one_and_update(query, {"$inc": {"count": 1}}, return_document=ReturnDocument.AFTER)
        return bool(updated)
