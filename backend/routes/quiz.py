"""Tests, Quizzes, Daily Challenges, and Achievements routes."""

from __future__ import annotations

import json

from flask import Blueprint, jsonify, render_template, request, session
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required

quiz_bp = Blueprint("quiz", __name__)


@quiz_bp.route("/challenges", methods=["GET"])
@login_required
def challenges_page():
    return render_template("challenges.html", user_name=session.get("user_name", "User"))


@quiz_bp.route("/api/quizzes", methods=["GET"])
@login_required
def api_get_quizzes():
    user_id = int(session["user_id"])
    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM quizzes ORDER BY is_daily DESC, id ASC")
            quiz_rows = cursor.fetchall()

            cursor.execute(
                """
                SELECT qr.*, q.title AS quiz_title, q.quiz_type
                FROM quiz_results qr
                JOIN quizzes q ON q.id = qr.quiz_id
                WHERE qr.user_id = %s
                ORDER BY qr.completed_at DESC
                LIMIT 15
                """,
                (user_id,),
            )
            history_rows = cursor.fetchall()

            cursor.execute(
                """
                SELECT a.*, CASE WHEN ua.id IS NOT NULL THEN 1 ELSE 0 END AS earned, ua.earned_at
                FROM achievements a
                LEFT JOIN user_achievements ua ON ua.achievement_id = a.id AND ua.user_id = %s
                ORDER BY a.points_required ASC
                """,
                (user_id,),
            )
            badge_rows = cursor.fetchall()

        quizzes = [
            {
                "id": q["id"],
                "slug": q["slug"],
                "title": q["title"],
                "quiz_type": q["quiz_type"],
                "difficulty": q["difficulty"],
                "points_reward": q["points_reward"],
                "is_daily": bool(q["is_daily"]),
                "questions": json.loads(q["questions_json"]),
            }
            for q in quiz_rows
        ]
        history = [
            {
                "id": h["id"],
                "quiz_id": h["quiz_id"],
                "quiz_title": h["quiz_title"],
                "quiz_type": h["quiz_type"],
                "score": h["score"],
                "max_score": h["max_score"],
                "points_earned": h["points_earned"],
                "completed_at": h["completed_at"].strftime("%Y-%m-%d %H:%M") if hasattr(h["completed_at"], "strftime") else str(h["completed_at"]),
            }
            for h in history_rows
        ]
        achievements = [
            {
                "code": b["code"],
                "title": b["title"],
                "description": b["description"],
                "badge_icon": b["badge_icon"],
                "points_required": b["points_required"],
                "earned": bool(b["earned"]),
                "earned_at": b["earned_at"].strftime("%Y-%m-%d") if b["earned_at"] else None,
            }
            for b in badge_rows
        ]
        return jsonify({"success": True, "quizzes": quizzes, "history": history, "achievements": achievements}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@quiz_bp.route("/api/quizzes/<int:quiz_id>/submit", methods=["POST"])
@login_required
def api_submit_quiz(quiz_id: int):
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    submitted = payload.get("answers", {})

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT * FROM quizzes WHERE id = %s", (quiz_id,))
            quiz = cursor.fetchone()
            if not quiz:
                return jsonify({"success": False, "error": "Quiz not found."}), 404

            questions = json.loads(quiz["questions_json"])
            score = 0
            review = []
            for q in questions:
                qid = q["id"]
                user_ans = str(submitted.get(qid, "")).strip()
                correct = user_ans.lower() == str(q["answer"]).strip().lower()
                if correct:
                    score += 1
                review.append(
                    {
                        "id": qid,
                        "correct": correct,
                        "user_answer": user_ans,
                        "expected_answer": q["answer"],
                        "explanation": q.get("explanation", ""),
                    }
                )

            max_score = len(questions)
            points_earned = round((score / max(1, max_score)) * int(quiz["points_reward"]))
            cursor.execute(
                """
                INSERT INTO quiz_results (quiz_id, user_id, score, max_score, points_earned, answers_json)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (quiz_id, user_id, score, max_score, points_earned, json.dumps(submitted)),
            )

            cursor.execute("SELECT id FROM achievements WHERE code = 'quiz_master'")
            ach = cursor.fetchone()
            if ach:
                cursor.execute(
                    "INSERT IGNORE INTO user_achievements (user_id, achievement_id) VALUES (%s, %s)",
                    (user_id, ach["id"]),
                )

        log_user_activity(user_id, f"QUIZ:{quiz['slug']}:{score}/{max_score}")
        return (
            jsonify(
                {
                    "success": True,
                    "score": score,
                    "max_score": max_score,
                    "points_earned": points_earned,
                    "review": review,
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
