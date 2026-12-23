"""Flask application factory for SignSpeak AI."""

from __future__ import annotations

import logging

from flask import Flask, render_template, session

from config import Config


def create_app() -> Flask:
    """Create and configure the Flask application instance."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = Flask(
        __name__,
        template_folder=str(Config.BASE_DIR / "templates"),
        static_folder=str(Config.BASE_DIR / "static"),
    )
    app.config.from_object(Config)

    # Register core blueprints matching SignSpeak AI architecture
    from backend.routes.auth import auth_bp
    from backend.routes.dashboard import dashboard_bp
    from backend.routes.detection import detection_bp
    from backend.routes.history import history_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(detection_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(dashboard_bp)

    @app.context_processor
    def inject_user_context():
        return {
            "is_authenticated": bool(session.get("user_id")),
            "current_user_name": session.get("user_name"),
            "current_user_email": session.get("user_email"),
        }

    @app.route("/", methods=["GET"])
    def index():
        return render_template("index.html")

    @app.route("/about", methods=["GET"])
    def about_page():
        return render_template("about.html")

    return app
