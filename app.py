"""Entry point for running the SignSpeak AI Flask web application."""

from __future__ import annotations

import logging
import os

from backend import create_app
from backend.database.connection import init_database
from backend.services.cnn_model import get_model_service

logger = logging.getLogger(__name__)

app = create_app()


def bootstrap_services() -> None:
    """Initialize database schema and warm up CNN model service on startup."""
    try:
        init_database()
    except Exception as exc:
        logger.warning("Database initialization warning: %s", exc)

    model_service = get_model_service()
    if not model_service.load():
        logger.warning("CNN model not loaded on startup: %s", model_service.get_status().get("error"))


if __name__ == "__main__":
    bootstrap_services()
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="127.0.0.1", port=port, debug=debug, use_reloader=False)
