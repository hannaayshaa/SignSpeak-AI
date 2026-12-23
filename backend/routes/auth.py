"""Authentication routes and session helpers for SignSpeak AI."""

from __future__ import annotations

import re
from functools import wraps
from typing import Any, Callable

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from mysql.connector import Error as MySQLError
from werkzeug.security import check_password_hash, generate_password_hash

from backend.database.connection import get_db_cursor, log_user_activity

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def login_required(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """Protect page and API routes from unauthenticated access."""

    @wraps(view_func)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not session.get("user_id"):
            if request.path.startswith("/api/") or request.is_json:
                return jsonify({"success": False, "error": "Authentication required."}), 401
            return redirect(url_for("auth.login_page", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def _extract_payload() -> dict[str, Any]:
    """Read JSON body or form body cleanly."""
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form.to_dict()


@auth_bp.route("/login", methods=["GET"])
def login_page():
    if session.get("user_id"):
        return redirect(url_for("dashboard.dashboard_page"))
    return render_template("login.html")


@auth_bp.route("/register", methods=["GET"])
def register_page():
    if session.get("user_id"):
        return redirect(url_for("dashboard.dashboard_page"))
    return render_template("register.html")


@auth_bp.route("/logout", methods=["GET"])
def logout_page():
    user_id = session.get("user_id")
    if user_id:
        log_user_activity(int(user_id), "LOGOUT")
    session.clear()
    return redirect(url_for("index"))


@auth_bp.route("/api/register", methods=["POST"])
def api_register():
    data = _extract_payload()
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    confirm_password = data.get("confirm_password")

    if len(name) < 2 or len(name) > 100:
        return jsonify({"success": False, "error": "Full name must be between 2 and 100 characters."}), 400
    if not email or len(email) > 255 or not EMAIL_REGEX.match(email):
        return jsonify({"success": False, "error": "Please provide a valid email address."}), 400
    if len(password) < 6 or len(password) > 128:
        return jsonify({"success": False, "error": "Password must be between 6 and 128 characters."}), 400
    if confirm_password is not None and password != str(confirm_password):
        return jsonify({"success": False, "error": "Passwords do not match."}), 400

    password_hash = generate_password_hash(password)

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                return jsonify({"success": False, "error": "An account with this email already exists."}), 409

            cursor.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                (name, email, password_hash),
            )
            user_id = cursor.lastrowid

        session.clear()
        session["user_id"] = user_id
        session["user_name"] = name
        session["user_email"] = email
        session.permanent = True

        log_user_activity(int(user_id), "REGISTER")

        return (
            jsonify(
                {
                    "success": True,
                    "message": "Account created successfully.",
                    "user": {"id": user_id, "name": name, "email": email},
                }
            ),
            201,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@auth_bp.route("/api/login", methods=["POST"])
def api_login():
    data = _extract_payload()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"success": False, "error": "Email and password are required."}), 400
    if not EMAIL_REGEX.match(email):
        return jsonify({"success": False, "error": "Invalid email format."}), 400

    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, name, email, password_hash FROM users WHERE email = %s",
                (email,),
            )
            user = cursor.fetchone()

        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"success": False, "error": "Invalid email or password."}), 401

        session.clear()
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]
        session.permanent = True

        log_user_activity(int(user["id"]), "LOGIN")

        return (
            jsonify(
                {
                    "success": True,
                    "message": "Login successful.",
                    "user": {"id": user["id"], "name": user["name"], "email": user["email"]},
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@auth_bp.route("/api/logout", methods=["POST"])
def api_logout():
    user_id = session.get("user_id")
    if user_id:
        log_user_activity(int(user_id), "LOGOUT")
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200
