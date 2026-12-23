"""Application configuration for SignSpeak AI."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Central configuration loaded from environment variables."""

    BASE_DIR = BASE_DIR
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")

    # Flask session settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days

    # MySQL settings
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "signspeak_db")

    # Model & inference settings
    MODEL_PATH = str((BASE_DIR / os.getenv("MODEL_PATH", "model/saved_model/sign_language_model.keras")).resolve())
    MODEL_METADATA_PATH = str(
        (BASE_DIR / os.getenv("MODEL_METADATA_PATH", "model/saved_model/model_metadata.json")).resolve()
    )
    DATASET_DIR = str((BASE_DIR / "dataset").resolve())
    TRAIN_DATASET_DIR = str((BASE_DIR / "dataset" / "train").resolve())
    TEST_DATASET_DIR = str((BASE_DIR / "dataset" / "test").resolve())
    SAVED_MODEL_DIR = str((BASE_DIR / "model" / "saved_model").resolve())
    STATIC_IMAGES_DIR = str((BASE_DIR / "static" / "images").resolve())

    IMAGE_SIZE = int(os.getenv("IMAGE_SIZE", "64"))
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.60"))
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB max frame payload
