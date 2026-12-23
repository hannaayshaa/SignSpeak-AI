"""Dashboard page and statistics API endpoints."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template, session
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor
from backend.routes.auth import login_required
from backend.services.cnn_model import get_model_service

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard_page():
    return render_template(
        "dashboard.html",
        user_name=session.get("user_name", "User"),
        user_email=session.get("user_email", ""),
    )


@dashboard_bp.route("/api/dashboard/stats", methods=["GET"])
@login_required
def api_dashboard_stats():
    user_id = int(session["user_id"])
    model_status = get_model_service().get_status()

    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS total_predictions,
                    COALESCE(AVG(confidence), 0) AS avg_confidence
                FROM prediction_history
                WHERE user_id = %s
                """,
                (user_id,),
            )
            summary = cursor.fetchone() or {"total_predictions": 0, "avg_confidence": 0.0}

            cursor.execute(
                """
                SELECT predicted_sign, COUNT(*) AS sign_count
                FROM prediction_history
                WHERE user_id = %s
                GROUP BY predicted_sign
                ORDER BY sign_count DESC
                LIMIT 1
                """,
                (user_id,),
            )
            top_row = cursor.fetchone()

            cursor.execute(
                """
                SELECT id, predicted_sign, confidence, recognized_text, created_at
                FROM prediction_history
                WHERE user_id = %s
                ORDER BY created_at DESC, id DESC
                LIMIT 6
                """,
                (user_id,),
            )
            recent_predictions = cursor.fetchall()

            cursor.execute(
                """
                SELECT id, activity_type, activity_time
                FROM user_activity
                WHERE user_id = %s
                ORDER BY activity_time DESC, id DESC
                LIMIT 8
                """,
                (user_id,),
            )
            recent_activity = cursor.fetchall()

            cursor.execute(
                """
                SELECT DATE(created_at) AS day_date, COUNT(*) AS day_count
                FROM prediction_history
                WHERE user_id = %s AND created_at >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)
                GROUP BY DATE(created_at)
                ORDER BY day_date ASC
                """,
                (user_id,),
            )
            daily_counts = cursor.fetchall()

        formatted_predictions = [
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
            for row in recent_predictions
        ]

        formatted_activity = [
            {
                "id": row["id"],
                "activity_type": row["activity_type"],
                "activity_time": row["activity_time"].strftime("%Y-%m-%d %H:%M:%S")
                if hasattr(row["activity_time"], "strftime")
                else str(row["activity_time"]),
            }
            for row in recent_activity
        ]

        formatted_daily = [
            {
                "date": row["day_date"].strftime("%Y-%m-%d")
                if hasattr(row["day_date"], "strftime")
                else str(row["day_date"]),
                "count": int(row["day_count"]),
            }
            for row in daily_counts
        ]

        return (
            jsonify(
                {
                    "success": True,
                    "user": {
                        "id": user_id,
                        "name": session.get("user_name", "User"),
                        "email": session.get("user_email", ""),
                    },
                    "stats": {
                        "total_predictions": int(summary["total_predictions"]),
                        "avg_confidence_percent": round(float(summary["avg_confidence"]) * 100, 2),
                        "top_sign": top_row["predicted_sign"] if top_row else None,
                        "top_sign_count": int(top_row["sign_count"]) if top_row else 0,
                    },
                    "recent_predictions": formatted_predictions,
                    "recent_activity": formatted_activity,
                    "daily_activity": formatted_daily,
                    "model_info": model_status,
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
