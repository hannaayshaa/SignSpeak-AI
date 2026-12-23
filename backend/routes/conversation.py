"""Live Conversation (Human <-> Cute AI Robot Tutor in Real-Time Sign Language) & Preferences routes."""

from __future__ import annotations

import json
import re

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required
from backend.routes.tutor import build_tutor_reply

conversation_bp = Blueprint("conversation", __name__)


def _lookup_verified_isl_translation(cursor, text: str) -> dict[str, object]:
    """Match input text strictly against verified ISL sentences and vocabulary."""
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower()).strip()
    if not cleaned:
        return {"matched": False, "isl_gloss": "", "sign_keys": [], "unmatched_words": [], "note": "Empty input."}

    # 1. Exact or near sentence match
    cursor.execute("SELECT * FROM sign_sequences")
    for row in cursor.fetchall():
        eng_clean = re.sub(r"[^a-z0-9\s]", "", row["english_text"].lower()).strip()
        if eng_clean == cleaned or eng_clean in cleaned:
            seq_keys = json.loads(row["sequence_keys_json"]) if row["sequence_keys_json"] else ["hello"]
            return {
                "matched": True,
                "match_type": "verified_sentence",
                "isl_gloss": row["isl_gloss"],
                "sign_keys": seq_keys,
                "unmatched_words": [],
                "note": row["grammar_note"],
            }

    # 2. Match verified individual vocabulary items in sequence
    cursor.execute("SELECT word, isl_gloss, animation_key FROM sign_vocabulary")
    vocab = cursor.fetchall()
    vocab_by_word = {v["word"].lower(): v for v in vocab}

    matched_keys: list[str] = []
    gloss_parts: list[str] = []
    unmatched: list[str] = []

    words = cleaned.split()
    i = 0
    while i < len(words):
        if i + 1 < len(words) and f"{words[i]} {words[i+1]}" in vocab_by_word:
            v = vocab_by_word[f"{words[i]} {words[i+1]}"]
            matched_keys.append(v["animation_key"])
            gloss_parts.append(v["isl_gloss"])
            i += 2
            continue
        w = words[i]
        if w in vocab_by_word:
            v = vocab_by_word[w]
            matched_keys.append(v["animation_key"])
            gloss_parts.append(v["isl_gloss"])
        elif w not in {"i", "am", "is", "are", "the", "a", "an", "to", "for", "some"}:
            unmatched.append(w)
        i += 1

    if matched_keys:
        return {
            "matched": True,
            "match_type": "vocabulary_tokens",
            "isl_gloss": " ".join(gloss_parts),
            "sign_keys": matched_keys,
            "unmatched_words": unmatched,
            "note": (
                "Matched verified ISL signs for known words."
                if not unmatched
                else "Matched verified ISL signs for known words; unmatched words were not fabricated."
            ),
        }

    return {
        "matched": False,
        "match_type": "none",
        "isl_gloss": "",
        "sign_keys": [],
        "unmatched_words": words,
        "note": "No verified ISL sentence or vocabulary match found for that phrase.",
    }


@conversation_bp.route("/conversation", methods=["GET"])
@login_required
def conversation_page():
    return render_template("conversation.html", user_name=session.get("user_name", "User"))


@conversation_bp.route("/voice-to-sign", methods=["GET"])
@login_required
def voice_to_sign_page():
    return redirect(url_for("conversation.conversation_page"))


@conversation_bp.route("/api/preferences", methods=["GET", "PUT"])
@login_required
def api_preferences():
    user_id = int(session["user_id"])
    try:
        if request.method == "GET":
            with get_db_cursor(commit=True) as cursor:
                cursor.execute("INSERT IGNORE INTO user_preferences (user_id) VALUES (%s)", (user_id,))
                cursor.execute("SELECT * FROM user_preferences WHERE user_id = %s", (user_id,))
                row = cursor.fetchone()
            prefs = {k: (bool(v) if k not in ("user_id", "preferred_mode", "updated_at") else v) for k, v in row.items() if k != "updated_at"}
            return jsonify({"success": True, "preferences": prefs}), 200

        payload = request.get_json(silent=True) or {}
        allowed_bools = ["voice_input", "voice_output", "text_display", "sign_video", "autoplay", "assistant_muted", "assistant_visible", "auto_greeting"]
        updates = []
        values: list[object] = []
        for field in allowed_bools:
            if field in payload:
                updates.append(f"{field} = %s")
                values.append(1 if payload[field] else 0)
        if "preferred_mode" in payload and str(payload["preferred_mode"]) in ("voice", "silent", "custom"):
            updates.append("preferred_mode = %s")
            values.append(str(payload["preferred_mode"]))

        with get_db_cursor(commit=True) as cursor:
            cursor.execute("INSERT IGNORE INTO user_preferences (user_id) VALUES (%s)", (user_id,))
            if updates:
                values.append(user_id)
                cursor.execute(f"UPDATE user_preferences SET {', '.join(updates)} WHERE user_id = %s", tuple(values))
            cursor.execute("SELECT * FROM user_preferences WHERE user_id = %s", (user_id,))
            row = cursor.fetchone()

        prefs = {k: (bool(v) if k not in ("user_id", "preferred_mode", "updated_at") else v) for k, v in row.items() if k != "updated_at"}
        return jsonify({"success": True, "preferences": prefs}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@conversation_bp.route("/api/voice-to-sign", methods=["POST"])
@login_required
def api_voice_to_sign():
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("text", "")).strip()
    from_speech = bool(payload.get("from_speech", False))

    if not text:
        return jsonify({"success": False, "error": "Input text or speech transcript is required."}), 400

    try:
        with get_db_cursor(commit=True) as cursor:
            result = _lookup_verified_isl_translation(cursor, text)
            cursor.execute(
                """
                INSERT INTO translation_history (user_id, direction, source_text, isl_gloss, matched_keys_json)
                VALUES (%s, 'voice_to_sign', %s, %s, %s)
                """,
                (user_id, text, result["isl_gloss"], json.dumps(result["sign_keys"])),
            )
            if from_speech:
                cursor.execute(
                    "INSERT INTO speech_history (user_id, direction, transcript) VALUES (%s, 'stt', %s)",
                    (user_id, text),
                )

        log_user_activity(user_id, "VOICE_TO_SIGN")
        return jsonify({"success": True, "source_text": text, **result}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@conversation_bp.route("/api/speech/log", methods=["POST"])
@login_required
def api_log_speech():
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    transcript = str(payload.get("transcript", "")).strip()
    direction = str(payload.get("direction", "tts")).strip()
    if direction not in ("stt", "tts"):
        direction = "tts"
    if not transcript:
        return jsonify({"success": False, "error": "Transcript is required."}), 400
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO speech_history (user_id, direction, transcript) VALUES (%s, %s, %s)",
                (user_id, direction, transcript),
            )
        return jsonify({"success": True}), 201
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@conversation_bp.route("/api/conversations", methods=["GET", "POST"])
@login_required
def api_conversations():
    user_id = int(session["user_id"])
    try:
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
            mode = str(payload.get("mode", "voice"))
            if mode not in ("voice", "silent", "custom"):
                mode = "voice"
            title = str(payload.get("title", f"{mode.title()} Session")).strip()[:160]
            with get_db_cursor(commit=True) as cursor:
                cursor.execute(
                    "INSERT INTO conversations (user_id, mode, title) VALUES (%s, %s, %s)",
                    (user_id, mode, title),
                )
                conv_id = cursor.lastrowid
            return jsonify({"success": True, "conversation": {"id": conv_id, "mode": mode, "title": title}}), 201

        with get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, mode, title, created_at, updated_at FROM conversations WHERE user_id = %s ORDER BY updated_at DESC LIMIT 10",
                (user_id,),
            )
            convs = cursor.fetchall()
            latest_messages = []
            if convs:
                cursor.execute(
                    """
                    SELECT id, sender_role, message_text, isl_gloss, sign_key, created_at
                    FROM conversation_messages
                    WHERE conversation_id = %s AND user_id = %s
                    ORDER BY created_at ASC, id ASC
                    """,
                    (convs[0]["id"], user_id),
                )
                latest_messages = [
                    {
                        **m,
                        "created_at": m["created_at"].strftime("%H:%M:%S") if hasattr(m["created_at"], "strftime") else str(m["created_at"]),
                    }
                    for m in cursor.fetchall()
                ]
        return (
            jsonify(
                {
                    "success": True,
                    "conversations": [
                        {
                            "id": c["id"],
                            "mode": c["mode"],
                            "title": c["title"],
                            "updated_at": c["updated_at"].strftime("%Y-%m-%d %H:%M") if hasattr(c["updated_at"], "strftime") else str(c["updated_at"]),
                        }
                        for c in convs
                    ],
                    "messages": latest_messages,
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@conversation_bp.route("/api/conversations/<int:conv_id>/message", methods=["POST"])
@login_required
def api_conversation_message(conv_id: int):
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    sender_role = str(payload.get("sender_role", "user_speech")).strip()[:32]
    message_text = str(payload.get("message_text", "")).strip()
    if not message_text:
        return jsonify({"success": False, "error": "Message text is required."}), 400

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id FROM conversations WHERE id = %s AND user_id = %s", (conv_id, user_id))
            if not cursor.fetchone():
                return jsonify({"success": False, "error": "Conversation not found."}), 404

            isl_match = _lookup_verified_isl_translation(cursor, message_text)
            sign_key = isl_match["sign_keys"][0] if isl_match["sign_keys"] else None
            cursor.execute(
                """
                INSERT INTO conversation_messages (conversation_id, user_id, sender_role, message_text, isl_gloss, sign_key)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (conv_id, user_id, sender_role, message_text, isl_match["isl_gloss"], sign_key),
            )
            msg_id = cursor.lastrowid
            cursor.execute("UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = %s", (conv_id,))

        return (
            jsonify(
                {
                    "success": True,
                    "message": {
                        "id": msg_id,
                        "sender_role": sender_role,
                        "message_text": message_text,
                        "isl_gloss": isl_match["isl_gloss"],
                        "sign_key": sign_key,
                        "isl_match": isl_match,
                    },
                }
            ),
            201,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@conversation_bp.route("/api/conversations/<int:conv_id>/turn", methods=["POST"])
@login_required
def api_conversation_turn(conv_id: int):
    """Natural human <-> Cute AI Robot Tutor two-way turn with ISL sign response."""
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    sender_role = str(payload.get("sender_role", "user_sign")).strip()[:32]
    message_text = str(payload.get("message_text", "")).strip()
    if not message_text:
        return jsonify({"success": False, "error": "Message text or recognized sign is required."}), 400

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("SELECT id FROM conversations WHERE id = %s AND user_id = %s", (conv_id, user_id))
            if not cursor.fetchone():
                return jsonify({"success": False, "error": "Conversation not found."}), 404

            user_match = _lookup_verified_isl_translation(cursor, message_text)
            user_sign_key = user_match["sign_keys"][0] if user_match["sign_keys"] else None
            cursor.execute(
                """
                INSERT INTO conversation_messages (conversation_id, user_id, sender_role, message_text, isl_gloss, sign_key)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (conv_id, user_id, sender_role, message_text, user_match["isl_gloss"], user_sign_key),
            )
            user_msg_id = cursor.lastrowid

            tutor_res = build_tutor_reply(cursor, message_text, conversational=True)
            robot_sign_key = tutor_res.get("matched_sign_key")
            robot_gloss = str(tutor_res.get("isl_gloss") or "")
            cursor.execute(
                """
                INSERT INTO conversation_messages (conversation_id, user_id, sender_role, message_text, isl_gloss, sign_key)
                VALUES (%s, %s, 'ai_robot', %s, %s, %s)
                """,
                (conv_id, user_id, tutor_res["reply"], robot_gloss, robot_sign_key),
            )
            robot_msg_id = cursor.lastrowid
            cursor.execute("UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = %s", (conv_id,))

        log_user_activity(user_id, "LIVE_ROBOT_TURN")
        return (
            jsonify(
                {
                    "success": True,
                    "user_message": {
                        "id": user_msg_id,
                        "sender_role": sender_role,
                        "message_text": message_text,
                        "isl_gloss": user_match["isl_gloss"],
                        "sign_key": user_sign_key,
                    },
                    "robot_reply": {
                        "id": robot_msg_id,
                        "sender_role": "ai_robot",
                        "message_text": tutor_res["reply"],
                        "isl_gloss": robot_gloss,
                        "sign_key": robot_sign_key,
                        "matched_sequence": tutor_res.get("matched_sequence"),
                        "assistant_state": tutor_res.get("assistant_state", "Smiling"),
                        "steps": tutor_res.get("steps", []),
                    },
                }
            ),
            201,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
