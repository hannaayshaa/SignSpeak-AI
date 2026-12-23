"""MediaPipe + OpenCV hand detection and ROI extraction service."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

from backend.services.image_processing import SKELETON_FINGER_GROUPS, render_hand_skeleton_bgr
from config import Config

logger = logging.getLogger(__name__)


@dataclass
class HandDetectionResult:
    """Result returned from detecting and cropping a hand in a frame."""

    hand_detected: bool
    hand_crop_bgr: Optional[np.ndarray] = None
    annotated_crop_bgr: Optional[np.ndarray] = None
    skeleton_bgr: Optional[np.ndarray] = None
    bbox: Optional[dict[str, int]] = None
    message: str = ""


class HandDetectorService:
    """Thread-safe wrapper around MediaPipe HandLandmarker (Tasks API)."""

    def __init__(self, task_model_path: Optional[Path] = None) -> None:
        self.task_model_path = task_model_path or (
            Path(Config.SAVED_MODEL_DIR) / "hand_landmarker.task"
        )
        self._lock = threading.Lock()
        self._landmarker: Optional[vision.HandLandmarker] = None

    def _ensure_landmarker(self) -> vision.HandLandmarker:
        if self._landmarker is None:
            if not self.task_model_path.exists():
                raise FileNotFoundError(
                    f"MediaPipe hand_landmarker.task not found at '{self.task_model_path}'."
                )
            options = vision.HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(self.task_model_path)),
                running_mode=vision.RunningMode.IMAGE,
                num_hands=1,
                min_hand_detection_confidence=0.40,
                min_hand_presence_confidence=0.40,
                min_tracking_confidence=0.40,
            )
            self._landmarker = vision.HandLandmarker.create_from_options(options)
            logger.info("Initialized MediaPipe HandLandmarker from %s", self.task_model_path)
        return self._landmarker

    def detect_and_crop(self, frame_bgr: np.ndarray, padding_ratio: float = 0.18) -> HandDetectionResult:
        """Detect a single hand in `frame_bgr` and return its crop + canonical skeleton."""
        if frame_bgr is None or frame_bgr.size == 0:
            return HandDetectionResult(hand_detected=False, message="Empty input frame.")

        h, w = frame_bgr.shape[:2]
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)

        with self._lock:
            landmarker = self._ensure_landmarker()
            result = landmarker.detect(mp_image)

        if not result.hand_landmarks:
            return HandDetectionResult(hand_detected=False, message="No hand detected.")

        landmarks = result.hand_landmarks[0]
        xs = [int(lm.x * w) for lm in landmarks]
        ys = [int(lm.y * h) for lm in landmarks]

        min_x, max_x = max(0, min(xs)), min(w - 1, max(xs))
        min_y, max_y = max(0, min(ys)), min(h - 1, max(ys))

        box_w = max(1, max_x - min_x)
        box_h = max(1, max_y - min_y)
        side = int(max(box_w, box_h) * (1.0 + padding_ratio * 2.0))
        side = max(side, 64)

        cx = (min_x + max_x) // 2
        cy = (min_y + max_y) // 2
        half = side // 2

        x1 = max(0, cx - half)
        y1 = max(0, cy - half)
        x2 = min(w, x1 + side)
        y2 = min(h, y1 + side)
        if x2 - x1 < side:
            x1 = max(0, x2 - side)
        if y2 - y1 < side:
            y1 = max(0, y2 - side)

        if x2 <= x1 or y2 <= y1:
            return HandDetectionResult(hand_detected=False, message="Invalid hand bounding box.")

        clean_crop = frame_bgr[y1:y2, x1:x2].copy()
        skeleton_bgr = render_hand_skeleton_bgr(
            landmarks,
            img_width=w,
            img_height=h,
            output_size=Config.IMAGE_SIZE,
        )

        # Draw color-coded skeleton landmarks on preview copy for UI feedback
        annotated = clean_crop.copy()
        crop_pts: list[tuple[int, int]] = []
        for lm in landmarks:
            px = int(lm.x * w) - x1
            py = int(lm.y * h) - y1
            crop_pts.append((px, py))

        for edges, color in SKELETON_FINGER_GROUPS:
            for start_idx, end_idx in edges:
                cv2.line(annotated, crop_pts[start_idx], crop_pts[end_idx], color, 2, lineType=cv2.LINE_AA)
        for px, py in crop_pts:
            cv2.circle(annotated, (px, py), 3, (255, 255, 255), -1, lineType=cv2.LINE_AA)

        return HandDetectionResult(
            hand_detected=True,
            hand_crop_bgr=clean_crop,
            annotated_crop_bgr=annotated,
            skeleton_bgr=skeleton_bgr,
            bbox={"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            message="Hand detected.",
        )


_hand_detector: Optional[HandDetectorService] = None


def get_hand_detector() -> HandDetectorService:
    """Return the singleton HandDetectorService instance."""
    global _hand_detector
    if _hand_detector is None:
        _hand_detector = HandDetectorService()
    return _hand_detector
