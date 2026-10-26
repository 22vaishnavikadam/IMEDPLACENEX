from flask import Flask
from flask_cors import CORS
from bson.errors import InvalidId
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import Config
from app.db import initialize_mongodb
from app.routes import register_blueprints
from app.utils.responses import error


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
        # Tests without an explicit Mongo config must stay isolated from a developer's .env.
        if test_config.get("TESTING") and "MONGODB_URI" not in test_config and "MONGODB_DATABASE" not in test_config:
            app.config.update(MONGODB_URI=None, MONGODB_DATABASE=None)

    secret = app.config.get("JWT_SECRET", "")
    if not app.config.get("TESTING") and (len(secret) < 32 or secret.startswith("replace-")):
        raise ValueError("Set JWT_SECRET to a unique random value of at least 32 characters in backend/.env")
    if app.config.get("TRUST_PROXY"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    initialize_mongodb(app)

    # Only the React frontend may call the API from a browser
    CORS(app, resources={r"/api/*": {"origins": app.config.get("FRONTEND_ORIGIN", Config.FRONTEND_ORIGIN)}})

    register_blueprints(app)

    try:
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address
        limiter = Limiter(
            key_func=get_remote_address,
            app=app,
            default_limits=["300 per hour"],
            storage_uri=app.config.get("RATELIMIT_STORAGE_URI", "memory://"),
            headers_enabled=True,
        )
        app.extensions["rate_limiter"] = limiter
    except ImportError:
        if not app.config.get("TESTING"):
            raise RuntimeError("Install backend/requirements.txt to enable production rate limiting")
        # Isolated test environments may omit the optional rate-limit package.
        app.logger.warning("Flask-Limiter is missing; request rate limits are disabled")

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return error(e.description, e.code)

    @app.errorhandler(PyMongoError)
    def handle_database_error(e):
        # Keep driver details in logs, but tell the user what action is needed.
        app.logger.exception("MongoDB request failed")
        return error("Database is unavailable. Check the MongoDB connection and try again.", 503)

    @app.errorhandler(InvalidId)
    def handle_invalid_id(e):
        return error("Invalid record ID. Select a company or record from the list and try again.", 400)

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        app.logger.exception(e)  # full details stay in the server log only
        return error("Internal server error", 500)

    return app
