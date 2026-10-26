"""Liveness and MongoDB readiness endpoints."""
from flask import Blueprint, current_app
from pymongo.errors import PyMongoError

from app.db import get_database
from app.utils.responses import error, success

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    return success({"status": "ok", "service": "imedplacenex-flow-api"})


@health_bp.get("/ready")
def readiness():
    if "mongo_db" not in current_app.extensions:
        return error("MongoDB is not configured", 503)
    try:
        get_database().command("ping")
    except PyMongoError:
        current_app.logger.exception("MongoDB readiness check failed")
        return error("MongoDB is unavailable", 503)
    return success({"status": "ready", "database": "connected"})
