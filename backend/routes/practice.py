"""AI Practice Teacher routes: real MediaPipe + CNN gesture evaluation & feedback."""

from __future__ import annotations

import math

import cv2
import mediapipe as mp
from flask import Blueprint, jsonify, redirect, request, session, url_for
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required
from backend.services.cnn_model import get_model_service
from backend.services.hand_detection import get_hand_detector
from backend.services.image_processing import decode_base64_image, encode_bgr_to_data_url

practice_bp = Blueprint("practice", __name__)

# Deterministic handshape expectations for ISL vocabulary targets
# Features: expected_extended (count 0..5), wrist_y_max (higher = smaller y), fist_expected
VOCAB_POSE_RULES: dict[str, dict[str, object]] = {
    "hello": {"min_ext": 4, "max_ext": 5, "max_wrist_y": 0.78, "hint": "Keep fingers extended open and raise hand to shoulder height."},
    "namaste": {"min_ext": 4, "max_ext": 5, "max_wrist_y": 0.85, "hint": "Hold fingers extended flat together at chest height."},
    "thank_you": {"min_ext": 4, "max_ext": 5, "max_wrist_y": 0.78, "hint": "Keep fingers flat and extended near chin/chest."},
    "please": {"min_ext": 4, "max_ext": 5, "max_wrist_y": 0.88, "hint": "Hold palm flat with fingers extended on chest."},
    "sorry": {"min_ext": 0, "max_ext": 1, "max_wrist_y": 0.88, "hint": "Curl fingers into a closed fist over your chest."},
    "help": {"min_ext": 0, "max_ext": 2, "max_wrist_y": 0.85, "hint": "Keep dominant fist firm with thumb extended slightly."},
    "water": {"min_ext": 2, "max_ext": 3, "max_wrist_y": 0.75, "hint": "Extend three fingers cleanly near chin height."},
    "home": {"min_ext": 4, "max_ext": 5, "max_wrist_y": 0.82, "hint": "Keep flat open fingers angled cleanly together."},
    "book": {"min_ext": 4, "max_ext": 5, "max_wrist_y": 0.88, "hint": "Hold flat open palms upward like an open book."},
}

ALPHABET_COACHING: dict[str, str] = {
    "A": "Make a compact closed fist and rest your thumb upright alongside your index knuckle.",
    "B": "Hold all 4 fingers straight up together and tuck your thumb neatly across your palm.",
    "C": "Curve your thumb and 4 fingers smoothly into a rounded 'C' arc facing sideways.",
    "D": "Point your index finger straight up and touch your thumb tip to the middle/ring fingertips.",
    "E": "Curl all fingertips down to rest cleanly against your tucked thumb.",
    "F": "Touch your thumb and index tips in a circle while extending your other 3 fingers straight up.",
    "G": "Point your index finger and thumb sideways horizontally in parallel.",
    "H": "Extend your index and middle fingers sideways together; fold ring and pinky.",
    "I": "Raise only your pinky finger straight up; curl all other fingers tightly into your palm.",
    "K": "Spread your index and middle fingers in a 'V' with your thumb tucked cleanly between their base.",
    "L": "Extend your index finger straight up and thumb straight out (90° L-shape); fold the other 3 fingers.",
    "M": "Drape index, middle, and ring fingers cleanly over your tucked thumb.",
    "N": "Drape index and middle fingers over your tucked thumb; fold ring and pinky.",
    "O": "Bring all curved fingertips smoothly together to meet your thumb tip in an 'O'.",
    "R": "Cross your middle finger slightly over your upright index finger; curl ring and pinky.",
    "S": "Make a tight closed fist with your thumb wrapped directly across the front of your fingers.",
    "T": "Make a fist with your thumb tucked snugly under your curled index finger.",
    "U": "Extend index and middle fingers straight up pressed together; curl ring and pinky.",
    "V": "Spread your index and middle fingers open in a crisp 'V'; curl ring and pinky.",
    "W": "Extend index, middle, and ring fingers spread open; tuck thumb over pinky.",
    "X": "Hook only your index finger forward; keep other fingers curled tight.",
    "Y": "Extend only your thumb and pinky finger out; fold your middle 3 fingers cleanly.",
}


def _analyze_hand_geometry(landmarks) -> dict[str, object]:
    """Compute real geometric features from MediaPipe's 21 hand landmarks."""
    wrist = landmarks[0]
    palm_scale = max(
        0.02,
        math.hypot(landmarks[9].x - wrist.x, landmarks[9].y - wrist.y),
    )
    # Count extended fingers (tip farther from wrist than PIP joint)
    finger_pairs = [(8, 6), (12, 10), (16, 14), (20, 18)]
    extended = 0
    for tip_idx, pip_idx in finger_pairs:
        d_tip = math.hypot(landmarks[tip_idx].x - wrist.x, landmarks[tip_idx].y - wrist.y)
        d_pip = math.hypot(landmarks[pip_idx].x - wrist.x, landmarks[pip_idx].y - wrist.y)
        if d_tip > d_pip * 1.12:
            extended += 1

    # Thumb extension relative to index MCP
    d_thumb = math.hypot(landmarks[4].x - landmarks[5].x, landmarks[4].y - landmarks[5].y)
    if d_thumb > palm_scale * 0.55:
        extended += 1

    # Uprightness (middle MCP above wrist)
    upright = landmarks[9].y < wrist.y - 0.03
    return {
        "extended_fingers": extended,
        "wrist_y": float(wrist.y),
        "wrist_x": float(wrist.x),
        "upright": upright,
        "palm_scale": palm_scale,
    }


@practice_bp.route("/practice", methods=["GET"])
@login_required
def practice_page():
    return redirect(url_for("conversation.conversation_page"))


@practice_bp.route("/api/practice/evaluate", methods=["POST"])
@login_required
def api_practice_evaluate():
    user_id = int(session["user_id"])
    payload = request.get_json(silent=True) or {}
    image_data = payload.get("image")
    target_type = str(payload.get("target_type", "alphabet")).strip().lower()
    target_label = str(payload.get("target_label", "A")).strip()
    session_id = payload.get("session_id")
    save_history = bool(payload.get("save_history", True))

    if not image_data:
        return jsonify({"success": False, "error": "Camera frame 'image' is required."}), 400

    try:
        frame_bgr = decode_base64_image(str(image_data))
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    detector = get_hand_detector()
    det = detector.detect_and_crop(frame_bgr)

    # Also grab raw landmarks for geometric coaching feedback
    raw_landmarks = None
    if det.hand_detected:
        h, w = frame_bgr.shape[:2]
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        with detector._lock:
            res = detector._ensure_landmarker().detect(mp_img)
            if res.hand_landmarks:
                raw_landmarks = res.hand_landmarks[0]

    predicted_label = None
    match_score = 0.0
    is_correct = False
    coaching_tip = ""
    feedback = "No hand detected. Position your hand clearly inside the frame."
    preview_url = ""

    if det.hand_detected and det.hand_crop_bgr is not None:
        preview_url = encode_bgr_to_data_url(
            det.annotated_crop_bgr if det.annotated_crop_bgr is not None else det.hand_crop_bgr
        )
        geom = _analyze_hand_geometry(raw_landmarks) if raw_landmarks else None

        if target_type == "alphabet":
            model_service = get_model_service()
            if not model_service.is_loaded():
                return jsonify({"success": False, "error": "CNN model not loaded."}), 503

            roi = (
                det.skeleton_bgr
                if model_service.uses_skeleton_input() and det.skeleton_bgr is not None
                else det.hand_crop_bgr
            )
            pred = model_service.predict(roi, top_k=5)
            predicted_label = pred["predicted_sign"]
            target_upper = target_label.upper()
            coaching_tip = ALPHABET_COACHING.get(
                target_upper,
                f"Form '{target_upper}' cleanly in the center of the camera frame.",
            )

            if predicted_label == target_upper:
                match_score = round(float(pred["confidence"]) * 100, 1)
                is_correct = match_score >= 55.0
                if match_score >= 75:
                    feedback = f"Excellent performance! Clean '{target_upper}' handshape detected."
                else:
                    feedback = f"Right idea for '{target_upper}'! Hold a little steadier: {coaching_tip}"
            else:
                top_match = next((p for p in pred["top_predictions"] if p["sign"] == target_upper), None)
                match_score = round(float(top_match["confidence"]) * 100, 1) if top_match else 0.0
                if geom and geom["wrist_y"] > 0.85:
                    feedback = f"Move your hand higher! For '{target_upper}': {coaching_tip}"
                elif geom and not geom["upright"]:
                    feedback = f"Incorrect orientation — keep your palm upright. You should do '{target_upper}' like this: {coaching_tip}"
                else:
                    feedback = (
                        f"Wrong hand sign — that looks like '{predicted_label}' instead of '{target_upper}'. "
                        f"You should do it like this: {coaching_tip}"
                    )
        else:
            # Vocabulary / Sentence geometric MediaPipe evaluation (honest, deterministic)
            key = target_label.lower().replace(" ", "_").replace("?", "").replace(".", "")
            rule = VOCAB_POSE_RULES.get(key, {"min_ext": 2, "max_ext": 5, "max_wrist_y": 0.85, "hint": "Keep hand visible and upright."})
            coaching_tip = str(rule["hint"])
            if geom:
                ext = int(geom["extended_fingers"])
                wrist_y = float(geom["wrist_y"])
                min_e = int(rule["min_ext"])
                max_e = int(rule["max_ext"])
                max_wy = float(rule["max_wrist_y"])

                score_parts = []
                if wrist_y > max_wy:
                    feedback = f"Move your hand higher into the upper signing space. {coaching_tip}"
                    score_parts.append(40.0)
                elif not geom["upright"]:
                    feedback = f"Incorrect orientation — keep your hand upright. {coaching_tip}"
                    score_parts.append(50.0)
                elif ext < min_e:
                    feedback = f"Open your fingers more ({ext} extended; expected {min_e}-{max_e}). You should do it like this: {coaching_tip}"
                    score_parts.append(55.0)
                elif ext > max_e:
                    feedback = f"Curl extra fingers ({ext} extended; expected {min_e}-{max_e}). You should do it like this: {coaching_tip}"
                    score_parts.append(60.0)
                else:
                    feedback = f"Great hand position for '{target_label.upper()}'! {coaching_tip}"
                    score_parts.append(90.0)
                    is_correct = True

                match_score = round(sum(score_parts) / len(score_parts), 1)
                predicted_label = f"{ext} fingers"

    if not save_history:
        return (
            jsonify(
                {
                    "success": True,
                    "hand_detected": det.hand_detected,
                    "predicted_label": predicted_label,
                    "match_score": match_score,
                    "is_correct": is_correct,
                    "coaching_tip": coaching_tip,
                    "feedback": feedback,
                    "hand_preview": preview_url,
                }
            ),
            200,
        )

    # Persist practice session and result in MySQL
    try:
        with get_db_cursor(commit=True) as cursor:
            if not session_id:
                cursor.execute(
                    """
                    INSERT INTO practice_sessions (user_id, target_type, target_label, attempts_count, best_score)
                    VALUES (%s, %s, %s, 1, %s)
                    """,
                    (user_id, target_type[:32], target_label[:160], match_score),
                )
                session_id = cursor.lastrowid
            else:
                cursor.execute(
                    """
                    UPDATE practice_sessions
                    SET attempts_count = attempts_count + 1,
                        best_score = GREATEST(best_score, %s),
                        completed_at = CURRENT_TIMESTAMP
                    WHERE id = %s AND user_id = %s
                    """,
                    (match_score, int(session_id), user_id),
                )

            cursor.execute(
                """
                INSERT INTO practice_results (
                    session_id, user_id, target_label, predicted_label, match_score, feedback_text, hand_detected
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (int(session_id), user_id, target_label[:160], predicted_label, match_score, feedback[:255], 1 if det.hand_detected else 0),
            )

            cursor.execute("SELECT COUNT(*) AS cnt FROM practice_sessions WHERE user_id = %s", (user_id,))
            if int((cursor.fetchone() or {}).get("cnt", 0)) >= 3:
                cursor.execute("SELECT id FROM achievements WHERE code = 'practice_pro'")
                ach = cursor.fetchone()
                if ach:
                    cursor.execute(
                        "INSERT IGNORE INTO user_achievements (user_id, achievement_id) VALUES (%s, %s)",
                        (user_id, ach["id"]),
                    )

        log_user_activity(user_id, f"PRACTICE:{target_label}")
        return (
            jsonify(
                {
                    "success": True,
                    "session_id": int(session_id),
                    "hand_detected": det.hand_detected,
                    "predicted_label": predicted_label,
                    "match_score": match_score,
                    "is_correct": is_correct,
                    "coaching_tip": coaching_tip,
                    "feedback": feedback,
                    "hand_preview": preview_url,
                }
            ),
            200,
        )
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500


@practice_bp.route("/api/practice/history", methods=["GET"])
@login_required
def api_practice_history():
    user_id = int(session["user_id"])
    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                """
                SELECT id, target_label, predicted_label, match_score, feedback_text, hand_detected, created_at
                FROM practice_results
                WHERE user_id = %s
                ORDER BY created_at DESC, id DESC
                LIMIT 20
                """,
                (user_id,),
            )
            rows = cursor.fetchall()
        items = [
            {
                "id": r["id"],
                "target_label": r["target_label"],
                "predicted_label": r["predicted_label"],
                "match_score": round(float(r["match_score"]), 1),
                "feedback_text": r["feedback_text"],
                "hand_detected": bool(r["hand_detected"]),
                "created_at": r["created_at"].strftime("%Y-%m-%d %H:%M:%S") if hasattr(r["created_at"], "strftime") else str(r["created_at"]),
            }
            for r in rows
        ]
        return jsonify({"success": True, "history": items}), 200
    except MySQLError as exc:
        return jsonify({"success": False, "error": f"Database error: {exc}"}), 500
