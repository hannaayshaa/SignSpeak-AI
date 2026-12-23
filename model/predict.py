"""Standalone prediction script for SignSpeak AI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2

from backend.services.cnn_model import get_model_service
from backend.services.hand_detection import get_hand_detector


def predict_image_file(image_path: str, use_hand_detector: bool = True) -> dict[str, object]:
    """Run sign prediction on an image file on disk."""
    img_bgr = cv2.imread(image_path)
    if img_bgr is None:
        raise FileNotFoundError(f"Could not read image at '{image_path}'")

    roi_bgr = img_bgr
    hand_detected = True

    model_service = get_model_service()
    if use_hand_detector:
        det = get_hand_detector().detect_and_crop(img_bgr)
        hand_detected = det.hand_detected
        if not hand_detected or det.hand_crop_bgr is None:
            return {"hand_detected": False, "message": det.message}
        roi_bgr = (
            det.skeleton_bgr
            if model_service.uses_skeleton_input() and det.skeleton_bgr is not None
            else det.hand_crop_bgr
        )

    result = model_service.predict(roi_bgr)
    result["hand_detected"] = hand_detected
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Predict sign language alphabet from an image file")
    parser.add_argument("image_path", help="Path to input image")
    parser.add_argument("--no-crop", action="store_true", help="Skip MediaPipe hand crop")
    args = parser.parse_args()

    output = predict_image_file(args.image_path, use_hand_detector=not args.no_crop)
    print(json.dumps(output, indent=2))
