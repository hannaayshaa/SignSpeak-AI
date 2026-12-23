"""Real-time sign language detection page and prediction API endpoints."""

from __future__ import annotations

import logging

from flask import Blueprint, jsonify, render_template, request, session
from mysql.connector import Error as MySQLError

from backend.database.connection import get_db_cursor, log_user_activity
from backend.routes.auth import login_required
from backend.services.cnn_model import ModelNotLoadedError, get_model_service
from backend.services.hand_detection import get_hand_detector
from backend.services.image_processing import decode_base64_image, encode_bgr_to_data_url
from config import Config

logger = logging.getLogger(__name__)

detection_bp = Blueprint("detection", __name__)


@detection_bp.route("/detection", methods=["GET"])
@login_required
def detection_page():
    return render_template(
        "detection.html",
        user_name=session.get("user_name", "User"),
        user_email=session.get("user_email", ""),
        confidence_threshold=Config.CONFIDENCE_THRESHOLD,
    )


@detection_bp.route("/api/model-status", methods=["GET"])
def api_model_status():
    status = get_model_service().get_status()
    return jsonify({"success": True, "model": status}), 200


@detection_bp.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not payload.get("image"):
        return jsonify({"success": False, "error": "JSON payload with 'image' is required."}), 400

    model_service = get_model_service()
    if not model_service.is_loaded():
        status = model_service.get_status()
        return (
            jsonify(
                {
                    "success": False,
                    "error": status.get("error") or "Trained CNN model is missing.",
                    "model_loaded": False,
                }
            ),
            503,
        )

    try:
        frame_bgr = decode_base64_image(str(payload["image"]))
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    bypass_hand_crop = bool(payload.get("bypass_hand_crop", False))
    save_history = payload.get("save_history", True)
    recognized_text = str(payload.get("recognized_text", "") or "").strip()

    try:
        threshold = float(payload.get("confidence_threshold", Config.CONFIDENCE_THRESHOLD))
        threshold = max(0.1, min(threshold, 0.99))
    except (TypeError, ValueError):
        threshold = Config.CONFIDENCE_THRESHOLD

    hand_preview_url = ""
    hand_bbox = None

    if bypass_hand_crop:
        hand_roi_bgr = frame_bgr
        hand_preview_url = encode_bgr_to_data_url(frame_bgr)
        hand_detected = True
    else:
        detector = get_hand_detector()
        detection_result = detector.detect_and_crop(frame_bgr)
        hand_detected = detection_result.hand_detected
        if not hand_detected or detection_result.hand_crop_bgr is None:
            return (
                jsonify(
                    {
                        "success": True,
                        "hand_detected": False,
                        "confident": False,
                        "status": "no_hand",
                        "message": "No hand detected. Position your hand clearly in front of the camera.",
                        "predicted_sign": None,
                        "confidence": 0.0,
                        "confidence_percent": 0.0,
                        "hand_preview": "",
                    }
                ),
                200,
            )

        hand_roi_bgr = (
            detection_result.skeleton_bgr
            if model_service.uses_skeleton_input() and detection_result.skeleton_bgr is not None
            else detection_result.hand_crop_bgr
        )
        hand_bbox = detection_result.bbox
        preview_img = (
            detection_result.annotated_crop_bgr
            if detection_result.annotated_crop_bgr is not None
            else detection_result.hand_crop_bgr
        )
        hand_preview_url = encode_bgr_to_data_url(preview_img)

    try:
        prediction = model_service.predict(hand_roi_bgr)
    except ModelNotLoadedError as exc:
        return jsonify({"success": False, "error": str(exc), "model_loaded": False}), 503
    except Exception as exc:
        logger.exception("Prediction inference failed")
        return jsonify({"success": False, "error": f"Prediction failed: {exc}"}), 500

    confident = prediction["confidence"] >= threshold
    status_label = "predicted" if confident else "low_confidence"
    message = (
        f"Recognized '{prediction['predicted_sign']}'"
        if confident
        else "Low confidence prediction. Hold the gesture steady."
    )

    saved_id = None
    if confident and bool(save_history):
        user_id = int(session["user_id"])
        text_to_store = recognized_text if recognized_text else prediction["predicted_sign"]
        try:
            with get_db_cursor(commit=True) as cursor:
                cursor.execute(
                    """
                    INSERT INTO prediction_history (user_id, predicted_sign, confidence, recognized_text)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (user_id, prediction["predicted_sign"], prediction["confidence"], text_to_store),
                )
                saved_id = cursor.lastrowid
            log_user_activity(user_id, f"PREDICT:{prediction['predicted_sign']}")
        except MySQLError as exc:
            logger.warning("Failed to save prediction history: %s", exc)

    return (
        jsonify(
            {
                "success": True,
                "hand_detected": hand_detected,
                "confident": confident,
                "status": status_label,
                "message": message,
                "predicted_sign": prediction["predicted_sign"],
                "confidence": prediction["confidence"],
                "confidence_percent": prediction["confidence_percent"],
                "top_predictions": prediction["top_predictions"],
                "threshold": threshold,
                "bbox": hand_bbox,
                "hand_preview": hand_preview_url,
                "saved_record_id": saved_id,
            }
        ),
        200,
    )
