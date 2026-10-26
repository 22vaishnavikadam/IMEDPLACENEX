from .health import health_bp
from .core import core_bp
from .ai import ai_bp


def register_blueprints(app):
    # Every module's blueprint is added here under the /api prefix.
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(core_bp, url_prefix="/api")
    app.register_blueprint(ai_bp, url_prefix="/api")
