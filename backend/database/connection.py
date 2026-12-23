"""MySQL database connection pool and initialization helpers."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Optional

import mysql.connector
from mysql.connector import Error as MySQLError
from mysql.connector.pooling import MySQLConnectionPool

from config import Config

logger = logging.getLogger(__name__)

_pool: Optional[MySQLConnectionPool] = None


def _get_base_connection(database: Optional[str] = None):
    """Create a direct MySQL connection (used for bootstrap/schema initialization)."""
    kwargs: dict[str, Any] = {
        "host": Config.MYSQL_HOST,
        "port": Config.MYSQL_PORT,
        "user": Config.MYSQL_USER,
        "password": Config.MYSQL_PASSWORD,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
        "autocommit": False,
    }
    if database:
        kwargs["database"] = database
    return mysql.connector.connect(**kwargs)


def init_database() -> None:
    """Ensure the signspeak_db database and required tables exist."""
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    sql_script = schema_path.read_text(encoding="utf-8")

    conn = None
    cursor = None
    try:
        conn = _get_base_connection()
        cursor = conn.cursor()
        # Execute statements one by one for reliable cross-driver compatibility
        statements = [stmt.strip() for stmt in sql_script.split(";") if stmt.strip()]
        for statement in statements:
            cursor.execute(statement)
        conn.commit()
        logger.info("Database '%s' and schema verified.", Config.MYSQL_DATABASE)
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_pool() -> MySQLConnectionPool:
    """Return the singleton MySQL connection pool, initializing it if needed."""
    global _pool
    if _pool is None:
        _pool = MySQLConnectionPool(
            pool_name="signspeak_pool",
            pool_size=8,
            pool_reset_session=True,
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
            autocommit=False,
        )
    return _pool


@contextmanager
def get_db_cursor(dictionary: bool = True, commit: bool = False) -> Generator[Any, None, None]:
    """Context manager yielding a MySQL cursor with automatic commit/rollback."""
    conn = None
    cursor = None
    try:
        conn = get_pool().get_connection()
        cursor = conn.cursor(dictionary=dictionary)
        yield cursor
        if commit:
            conn.commit()
    except MySQLError:
        if conn is not None:
            try:
                conn.rollback()
            except MySQLError:
                pass
        raise
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except MySQLError:
                pass
        if conn is not None:
            try:
                conn.close()
            except MySQLError:
                pass


def check_database_health() -> tuple[bool, str]:
    """Check whether MySQL is reachable and the target database responds."""
    try:
        with get_db_cursor(dictionary=False) as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True, "Connected"
    except MySQLError as exc:
        return False, str(exc)


def log_user_activity(user_id: int, activity_type: str) -> None:
    """Record a user activity event in user_activity."""
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO user_activity (user_id, activity_type) VALUES (%s, %s)",
                (user_id, activity_type[:64]),
            )
    except MySQLError as exc:
        logger.warning("Failed to record user activity '%s': %s", activity_type, exc)
