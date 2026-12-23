"""Prediction history page and API endpoints."""

from __future__ import annotations

import re

from flask import Blueprint, jsonify, render_template, request, session
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required

history_bp = Blueprint("history", __name__)

DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@history_bp.route("/history", methods=["GET"])
@login_required
def history_page():
    return render_template(
        "history.html",
        user_name=session.get("user_name", "User"),
        user_email=session.get("user_email", ""),
    )


@history_bp.route("/api/history", methods=["GET"])
@login_required
def api_get_history():
    user_id = int(session["user_id"])
    search_query = (request.args.get("search") or request.args.get("q") or "").strip()
    date_filter = (request.args.get("date") or "").strip()

    try:
        limit = min(max(int(request.args.get("limit", 100)), 1), 500)
    except ValueError:
        return jsonify({"success": False, "error": "Invalid limit parameter."}), 400

    if date_filter and not DATE_REGEX.match(date_filter):
        return jsonify({"success": False, "error": "Date filter must use YYYY-MM-DD format."}), 400

    where_clauses = ["user_id = %s"]
    params: list[object] = [user_id]

    if search_query:
        like_term = f"%{search_query}%"
        where_clauses.append("(predicted_sign LIKE %s OR recognized_text LIKE %s)")
        params.extend([like_term, like_term])

    if date_filter:
        where_clauses.append("DATE(created_at) = %s")
        params.append(date_filter)

    where_sql = " AND ".join(where_clauses)

    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                f"""
                SELECT id, predicted_sign, confidence, recognized_text, created_at
                FROM prediction_history
                WHERE {where_sql}
                ORDER BY created_at DESC, id DESC
                LIMIT %s
                """,
                tuple(params + [limit]),
            )
            rows = cursor.fetchall()

        records = [
            {
                "id": row["id"],
                "predicted_sign": row["predicted_sign"],
                "confidence": round(float(row["confidence"]), 4),
                "confidence_percent": round(float(row["confidence"]) * 100, 2),
                "recognized_text": row["recognized_text"],
                "created_at": row["created_at"].strftime("%Y-%m-%d %H:%M:%S")
                if hasattr(row["created_at"], "strftime")
                else str(row["created_at"]),
            }
            for row in rows
        ]

        return jsonify({"success": True, "records": records, "count": len(records)}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@history_bp.route("/api/history/<int:record_id>", methods=["DELETE"])
@login_required
def api_delete_history_item(record_id: int):
    user_id = int(session["user_id"])
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                "DELETE FROM prediction_history WHERE id = %s AND user_id = %s",
                (record_id, user_id),
            )
            deleted = cursor.rowcount

        if deleted == 0:
            return jsonify({"success": False, "error": "Record not found."}), 404

        log_user_activity(user_id, "DELETE_HISTORY_ITEM")
        return jsonify({"success": True, "message": "History record deleted."}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@history_bp.route("/api/history/clear", methods=["DELETE"])
@login_required
def api_clear_history():
    user_id = int(session["user_id"])
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("DELETE FROM prediction_history WHERE user_id = %s", (user_id,))
            deleted_count = cursor.rowcount

        log_user_activity(user_id, "CLEAR_HISTORY")
        return (
            jsonify(
                {
                    "success": True,
                    "message": "Prediction history cleared.",
                    "deleted_count": deleted_count,
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
