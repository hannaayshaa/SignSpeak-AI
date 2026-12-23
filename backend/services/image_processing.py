"""Shared image decoding, encoding, and CNN preprocessing utilities.

Both model training and real-time webcam inference call `preprocess_image_array`
so preprocessing stays identical between training and prediction.
"""

from __future__ import annotations

import base64
import binascii
from io import BytesIO
from typing import Sequence, Tuple

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

# Color-coded BGR finger connections so the CNN distinguishes finger poses clearly
SKELETON_FINGER_GROUPS: list[tuple[list[tuple[int, int]], tuple[int, int, int]]] = [
    ([(0, 1), (0, 5), (0, 17), (5, 9), (9, 13), (13, 17)], (210, 210, 210)),  # Palm
    ([(1, 2), (2, 3), (3, 4)], (255, 220, 40)),      # Thumb (Cyan)
    ([(5, 6), (6, 7), (7, 8)], (60, 240, 80)),       # Index (Green)
    ([(9, 10), (10, 11), (11, 12)], (40, 220, 255)), # Middle (Yellow)
    ([(13, 14), (14, 15), (15, 16)], (40, 130, 255)),# Ring (Orange)
    ([(17, 18), (18, 19), (19, 20)], (230, 80, 255)),# Pinky (Magenta)
]
FINGERTIP_INDICES = {4, 8, 12, 16, 20}


def render_hand_skeleton_bgr(
    landmarks: Sequence[object],
    img_width: int,
    img_height: int,
    output_size: int = 64,
    padding_ratio: float = 0.14,
) -> np.ndarray:
    """Render 21 normalized MediaPipe landmarks onto a canonical square BGR canvas.

    Preserves true spatial aspect ratio, centers the hand, and draws color-coded
    finger bones and highlighted fingertips so both training and live webcam
    inference are invariant to background clutter, lighting, and skin tone.
    """
    pts_px = np.array(
        [[float(lm.x) * img_width, float(lm.y) * img_height] for lm in landmarks],
        dtype=np.float32,
    )
    min_xy = pts_px.min(axis=0)
    max_xy = pts_px.max(axis=0)
    span = max(float(max_xy[0] - min_xy[0]), float(max_xy[1] - min_xy[1]), 1.0)
    center = (min_xy + max_xy) * 0.5

    canvas_dim = 128
    usable = canvas_dim * (1.0 - 2.0 * padding_ratio)
    scale = usable / span

    mapped = (pts_px - center) * scale + (canvas_dim * 0.5)
    canvas = np.zeros((canvas_dim, canvas_dim, 3), dtype=np.uint8)

    for edges, color in SKELETON_FINGER_GROUPS:
        for i, j in edges:
            p1 = (int(round(mapped[i, 0])), int(round(mapped[i, 1])))
            p2 = (int(round(mapped[j, 0])), int(round(mapped[j, 1])))
            cv2.line(canvas, p1, p2, color, 3, lineType=cv2.LINE_AA)

    for idx in range(len(mapped)):
        pt = (int(round(mapped[idx, 0])), int(round(mapped[idx, 1])))
        if idx in FINGERTIP_INDICES:
            cv2.circle(canvas, pt, 4, (255, 255, 255), -1, lineType=cv2.LINE_AA)
        elif idx == 0:
            cv2.circle(canvas, pt, 4, (255, 190, 190), -1, lineType=cv2.LINE_AA)
        else:
            cv2.circle(canvas, pt, 2, (240, 240, 240), -1, lineType=cv2.LINE_AA)

    if output_size == canvas_dim:
        return canvas
    return cv2.resize(canvas, (output_size, output_size), interpolation=cv2.INTER_AREA)


def decode_base64_image(image_data: str) -> np.ndarray:
    """Decode a base64 image string (or data URL) into an OpenCV BGR ndarray."""
    if not image_data or not isinstance(image_data, str):
        raise ValueError("Image payload is missing or invalid.")

    payload = image_data.strip()
    if "," in payload and payload.startswith("data:"):
        _, payload = payload.split(",", 1)

    if not payload:
        raise ValueError("Base64 image data is empty.")

    try:
        raw_bytes = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Invalid base64 image encoding.") from exc

    if not raw_bytes:
        raise ValueError("Decoded image bytes are empty.")

    np_buffer = np.frombuffer(raw_bytes, dtype=np.uint8)
    frame_bgr = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if frame_bgr is not None and frame_bgr.size > 0:
        return frame_bgr

    # Fallback via Pillow for formats OpenCV imdecode may miss
    try:
        pil_img = Image.open(BytesIO(raw_bytes)).convert("RGB")
        rgb_arr = np.array(pil_img)
        return cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("Could not decode image bytes into a valid image.") from exc


def encode_bgr_to_data_url(image_bgr: np.ndarray, quality: int = 85) -> str:
    """Encode an OpenCV BGR image into a JPEG data URL for frontend preview."""
    if image_bgr is None or image_bgr.size == 0:
        return ""
    ok, buffer = cv2.imencode(".jpg", image_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        return ""
    b64_str = base64.b64encode(buffer.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64_str}"


def preprocess_image_array(
    image_bgr: np.ndarray,
    target_size: Tuple[int, int] = (64, 64),
    color_mode: str = "rgb",
) -> np.ndarray:
    """Preprocess an OpenCV BGR image for CNN training or prediction.

    Steps:
    1. Convert BGR to target channel format ('rgb' or 'grayscale').
    2. Resize to `target_size` (64x64 by default).
    3. Normalize pixel values to [0.0, 1.0] as float32.
    """
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Cannot preprocess an empty image.")

    mode = color_mode.lower().strip()
    if mode == "grayscale":
        if image_bgr.ndim == 3 and image_bgr.shape[2] == 3:
            converted = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        else:
            converted = image_bgr
        resized = cv2.resize(converted, target_size, interpolation=cv2.INTER_AREA)
        normalized = resized.astype("float32") / 255.0
        return np.expand_dims(normalized, axis=-1)

    if image_bgr.ndim == 2:
        converted = cv2.cvtColor(image_bgr, cv2.COLOR_GRAY2RGB)
    elif image_bgr.shape[2] == 4:
        converted = cv2.cvtColor(image_bgr, cv2.COLOR_BGRA2RGB)
    else:
        converted = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    resized = cv2.resize(converted, target_size, interpolation=cv2.INTER_AREA)
    return resized.astype("float32") / 255.0


def prepare_batch_for_inference(
    image_bgr: np.ndarray,
    target_size: Tuple[int, int] = (64, 64),
    color_mode: str = "rgb",
) -> np.ndarray:
    """Return a 4D tensor (1, H, W, C) ready for Keras model.predict."""
    processed = preprocess_image_array(image_bgr, target_size=target_size, color_mode=color_mode)
    return np.expand_dims(processed, axis=0)
