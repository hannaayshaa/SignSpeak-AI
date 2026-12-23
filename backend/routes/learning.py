"""Learning Academy, ISL Vocabulary, Sentence Learning, and Video Library routes."""

from __future__ import annotations

import json

from flask import Blueprint, jsonify, render_template, request, session
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required

learning_bp = Blueprint("learning", __name__)


def _award_badge_if_eligible(cursor, user_id: int, code: str) -> None:
    cursor.execute("SELECT id FROM achievements WHERE code = %s", (code,))
    ach = cursor.fetchone()
    if ach:
        cursor.execute(
            "INSERT IGNORE INTO user_achievements (user_id, achievement_id) VALUES (%s, %s)",
            (user_id, ach["id"]),
        )


@learning_bp.route("/academy", methods=["GET"])
@login_required
def academy_page():
    return render_template("academy.html", user_name=session.get("user_name", "User"))


@learning_bp.route("/vocabulary", methods=["GET"])
@login_required
def vocabulary_page():
    return render_template("vocabulary.html", user_name=session.get("user_name", "User"))


@learning_bp.route("/sentences", methods=["GET"])
@login_required
def sentences_page():
    return render_template("sentences.html", user_name=session.get("user_name", "User"))


@learning_bp.route("/api/academy/courses", methods=["GET"])
@login_required
def api_academy_courses():
    user_id = int(session["user_id"])
    level_filter = (request.args.get("level") or "").strip()

    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM courses ORDER BY sort_order ASC")
            courses = cursor.fetchall()

            sql = """
                SELECT l.*, lv.video_url, lv.webm_url, lv.duration_sec, lv.verified_source,
                       up.status AS user_status
                FROM lessons l
                LEFT JOIN lesson_videos lv ON lv.lesson_id = l.id
                LEFT JOIN user_progress up
                    ON up.item_id = l.id AND up.item_type = 'lesson' AND up.user_id = %s
            """
            params: list[object] = [user_id]
            if level_filter:
                sql += " WHERE l.level = %s"
                params.append(level_filter)
            sql += " ORDER BY l.course_id ASC, l.sort_order ASC"

            cursor.execute(sql, tuple(params))
            lesson_rows = cursor.fetchall()

        lessons_by_course: dict[int, list[dict[str, object]]] = {}
        for r in lesson_rows:
            item = {
                "id": r["id"],
                "course_id": r["course_id"],
                "slug": r["slug"],
                "title": r["title"],
                "level": r["level"],
                "category": r["category"],
                "explanation": r["explanation"],
                "objectives": json.loads(r["objectives_json"]),
                "steps": json.loads(r["steps_json"]),
                "sign_key": r["sign_key"],
                "video_url": r["video_url"] or f"/static/videos/{r['sign_key']}.mp4",
                "webm_url": r["webm_url"] or f"/static/videos/{r['sign_key']}.webm",
                "duration_sec": r["duration_sec"] or 3.0,
                "verified_source": r["verified_source"] or "ISLRTC ISL Reference Guidelines",
                "completed": r["user_status"] == "completed",
            }
            lessons_by_course.setdefault(r["course_id"], []).append(item)

        payload = []
        for c in courses:
            c_lessons = lessons_by_course.get(c["id"], [])
            if level_filter and not c_lessons:
                continue
            done_cnt = sum(1 for l in c_lessons if l["completed"])
            payload.append(
                {
                    "id": c["id"],
                    "slug": c["slug"],
                    "title": c["title"],
                    "level": c["level"],
                    "description": c["description"],
                    "lessons": c_lessons,
                    "completed_count": done_cnt,
                    "total_count": len(c_lessons),
                }
            )

        return jsonify({"success": True, "courses": payload}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/academy/lessons/<int:lesson_id>/complete", methods=["POST"])
@login_required
def api_complete_lesson(lesson_id: int):
    user_id = int(session["user_id"])
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id, title FROM lessons WHERE id = %s", (lesson_id,))
            lesson = cursor.fetchone()
            if not lesson:
                return jsonify({"success": False, "error": "Lesson not found."}), 404

            cursor.execute(
                """
                INSERT INTO user_progress (user_id, item_type, item_id, status, completed_at)
                VALUES (%s, 'lesson', %s, 'completed', CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE status = 'completed', completed_at = CURRENT_TIMESTAMP
                """,
                (user_id, lesson_id),
            )
            _award_badge_if_eligible(cursor, user_id, "first_lesson")

        log_user_activity(user_id, f"LESSON_COMPLETE:{lesson_id}")
        return jsonify({"success": True, "message": f"Completed '{lesson['title']}'."}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/vocabulary", methods=["GET"])
@login_required
def api_get_vocabulary():
    user_id = int(session["user_id"])
    category = (request.args.get("category") or "").strip()
    difficulty = (request.args.get("difficulty") or "").strip()
    search = (request.args.get("search") or "").strip()
    favorites_only = request.args.get("favorites") == "1"

    where = ["1=1"]
    params: list[object] = [user_id]
    if category:
        where.append("sv.category = %s")
        params.append(category)
    if difficulty:
        where.append("sv.difficulty = %s")
        params.append(difficulty)
    if search:
        like = f"%{search}%"
        where.append("(sv.word LIKE %s OR sv.isl_meaning LIKE %s OR sv.isl_gloss LIKE %s)")
        params.extend([like, like, like])
    if favorites_only:
        where.append("up.is_favorite = 1")

    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                f"""
                SELECT sv.*, up.status AS learned_status, COALESCE(up.is_favorite, 0) AS is_favorite,
                       up.last_accessed, svl.mp4_url, svl.webm_url
                FROM sign_vocabulary sv
                LEFT JOIN user_progress up
                    ON up.item_id = sv.id AND up.item_type = 'vocabulary' AND up.user_id = %s
                LEFT JOIN sign_video_library svl ON svl.sign_key = sv.animation_key
                WHERE {' AND '.join(where)}
                ORDER BY sv.is_word_of_day DESC, sv.word ASC
                """,
                tuple(params),
            )
            rows = cursor.fetchall()

            cursor.execute("SELECT DISTINCT category FROM sign_vocabulary ORDER BY category ASC")
            categories = [r["category"] for r in cursor.fetchall()]

        items = [
            {
                "id": r["id"],
                "word": r["word"],
                "category": r["category"],
                "difficulty": r["difficulty"],
                "isl_meaning": r["isl_meaning"],
                "isl_gloss": r["isl_gloss"],
                "explanation": r["explanation"],
                "steps": json.loads(r["steps_json"]),
                "animation_key": r["animation_key"],
                "video_url": r["mp4_url"] or r["video_url"],
                "webm_url": r["webm_url"],
                "is_word_of_day": bool(r["is_word_of_day"]),
                "is_favorite": bool(r["is_favorite"]),
                "learned": r["learned_status"] == "completed",
                "last_accessed": r["last_accessed"].strftime("%Y-%m-%d %H:%M") if r["last_accessed"] else None,
            }
            for r in rows
        ]
        word_of_day = next((i for i in items if i["is_word_of_day"]), items[0] if items else None)
        recently_learned = [i for i in items if i["learned"]][:5]

        return (
            jsonify(
                {
                    "success": True,
                    "vocabulary": items,
                    "categories": categories,
                    "word_of_day": word_of_day,
                    "recently_learned": recently_learned,
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/vocabulary/<int:vocab_id>/toggle-favorite", methods=["POST"])
@login_required
def api_toggle_vocab_favorite(vocab_id: int):
    user_id = int(session["user_id"])
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id FROM sign_vocabulary WHERE id = %s", (vocab_id,))
            if not cursor.fetchone():
                return jsonify({"success": False, "error": "Vocabulary item not found."}), 404

            cursor.execute(
                "SELECT is_favorite FROM user_progress WHERE user_id = %s AND item_type = 'vocabulary' AND item_id = %s",
                (user_id, vocab_id),
            )
            row = cursor.fetchone()
            new_fav = 0 if (row and row["is_favorite"]) else 1

            cursor.execute(
                """
                INSERT INTO user_progress (user_id, item_type, item_id, status, is_favorite)
                VALUES (%s, 'vocabulary', %s, 'in_progress', %s)
                ON DUPLICATE KEY UPDATE is_favorite = %s
                """,
                (user_id, vocab_id, new_fav, new_fav),
            )
        return jsonify({"success": True, "is_favorite": bool(new_fav)}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/vocabulary/<int:vocab_id>/learn", methods=["POST"])
@login_required
def api_mark_vocab_learned(vocab_id: int):
    user_id = int(session["user_id"])
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id, word FROM sign_vocabulary WHERE id = %s", (vocab_id,))
            word_row = cursor.fetchone()
            if not word_row:
                return jsonify({"success": False, "error": "Vocabulary word not found."}), 404

            cursor.execute(
                """
                INSERT INTO user_progress (user_id, item_type, item_id, status, completed_at)
                VALUES (%s, 'vocabulary', %s, 'completed', CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE status = 'completed', completed_at = CURRENT_TIMESTAMP
                """,
                (user_id, vocab_id),
            )

            cursor.execute(
                "SELECT COUNT(*) AS cnt FROM user_progress WHERE user_id = %s AND item_type = 'vocabulary' AND status = 'completed'",
                (user_id,),
            )
            if int((cursor.fetchone() or {}).get("cnt", 0)) >= 5:
                _award_badge_if_eligible(cursor, user_id, "vocab_builder")

        log_user_activity(user_id, f"VOCAB_LEARNED:{word_row['word']}")
        return jsonify({"success": True, "message": f"Marked '{word_row['word']}' as learned."}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/sentences", methods=["GET"])
@login_required
def api_get_sentences():
    user_id = int(session["user_id"])
    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                """
                SELECT ss.*, up.status AS learned_status, svl.mp4_url, svl.webm_url
                FROM sign_sequences ss
                LEFT JOIN user_progress up
                    ON up.item_id = ss.id AND up.item_type = 'sentence' AND up.user_id = %s
                LEFT JOIN sign_video_library svl
                    ON svl.sign_key = REPLACE(ss.slug, '-', '_')
                ORDER BY ss.id ASC
                """,
                (user_id,),
            )
            rows = cursor.fetchall()

        sentences = [
            {
                "id": r["id"],
                "slug": r["slug"],
                "animation_key": json.loads(r["sequence_keys_json"])[0] if r["sequence_keys_json"] else "hello",
                "english_text": r["english_text"],
                "isl_gloss": r["isl_gloss"],
                "grammar_note": r["grammar_note"],
                "explanation": r["explanation"],
                "steps": json.loads(r["steps_json"]),
                "sequence_keys": json.loads(r["sequence_keys_json"]),
                "video_url": r["mp4_url"] or r["video_url"],
                "webm_url": r["webm_url"],
                "difficulty": r["difficulty"],
                "learned": r["learned_status"] == "completed",
            }
            for r in rows
        ]
        return jsonify({"success": True, "sentences": sentences}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/sentences/<int:seq_id>/complete", methods=["POST"])
@login_required
def api_complete_sentence(seq_id: int):
    user_id = int(session["user_id"])
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id, english_text FROM sign_sequences WHERE id = %s", (seq_id,))
            row = cursor.fetchone()
            if not row:
                return jsonify({"success": False, "error": "Sentence not found."}), 404

            cursor.execute(
                """
                INSERT INTO user_progress (user_id, item_type, item_id, status, completed_at)
                VALUES (%s, 'sentence', %s, 'completed', CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE status = 'completed', completed_at = CURRENT_TIMESTAMP
                """,
                (user_id, seq_id),
            )
        log_user_activity(user_id, f"SENTENCE_LEARNED:{seq_id}")
        return jsonify({"success": True, "message": "Sentence marked completed."}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@learning_bp.route("/api/videos/<sign_key>", methods=["GET"])
@login_required
def api_get_video(sign_key: str):
    clean_key = sign_key.strip().lower().replace("-", "_")
    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM sign_video_library WHERE sign_key = %s", (clean_key,))
            vid = cursor.fetchone()
        if not vid:
            return jsonify({"success": False, "error": f"No verified video found for '{clean_key}'."}), 404
        return jsonify({"success": True, "video": vid}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
