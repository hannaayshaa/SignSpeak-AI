"""Extract clean RGBA character sprites from the user's reference images using MediaPipe ImageSegmenter."""

from __future__ import annotations

from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import requests
from mediapipe.tasks.python import BaseOptions, vision
from PIL import Image

UPLOAD_DIR = Path(
    r"C:/Users/user/.gemini/antigravity/brain/1d31e3e1-b828-4086-8101-b49e4440f2c4/.user_uploaded"
)
MODEL_PATH = Path(__file__).resolve().parent.parent / "model" / "saved_model" / "selfie_segmenter.tflite"
OUT_DIR = Path(__file__).resolve().parent.parent / "static" / "images" / "avatars"


def _ensure_segmenter() -> vision.ImageSegmenter:
    if not MODEL_PATH.exists():
        r = requests.get(
            "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite",
            timeout=30,
        )
        r.raise_for_status()
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        MODEL_PATH.write_bytes(r.content)

    opts = vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=vision.RunningMode.IMAGE,
        output_confidence_masks=True,
    )
    return vision.ImageSegmenter.create_from_options(opts)


def _segment_character(
    segmenter: vision.ImageSegmenter,
    rgb: np.ndarray,
    zero_rects: list[tuple[int, int, int, int]] | None = None,
) -> np.ndarray:
    h, w = rgb.shape[:2]
    mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    res = segmenter.segment(mp_img)

    # Confidence mask index 0 or 1 depending on model output (pick mask whose center is brighter)
    masks = res.confidence_masks
    if len(masks) > 1:
        m0 = masks[0].numpy_view()
        m1 = masks[1].numpy_view()
        cy, cx = h // 2, w // 2
        fg = m1 if m1[cy, cx] >= m0[cy, cx] else m0
    else:
        fg = masks[0].numpy_view()

    fg = np.squeeze(fg).astype(np.float32)
    fg = np.clip(fg, 0.0, 1.0)
    # Tighten confidence threshold slightly for crisp hair/cloth edges
    alpha = np.clip((fg - 0.25) / 0.55, 0.0, 1.0)
    if zero_rects:
        for x1, y1, x2, y2 in zero_rects:
            alpha[max(0, y1):min(h, y2), max(0, x1):min(w, x2)] = 0.0

    # Smooth feather bottom 7% so torso fades naturally
    fade_rows = max(10, int(h * 0.07))
    fade = np.linspace(1.0, 0.0, fade_rows, dtype=np.float32)[:, None]
    alpha[h - fade_rows :, :] *= fade

    alpha_u8 = (alpha * 255.0).astype(np.uint8)
    alpha_u8 = cv2.GaussianBlur(alpha_u8, (3, 3), 0.8)
    return np.dstack([rgb, alpha_u8])


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    segmenter = _ensure_segmenter()

    img1 = np.array(Image.open(UPLOAD_DIR / "media_1797429375952_6b7e31d2.jpg").convert("RGB"))
    img2 = np.array(Image.open(UPLOAD_DIR / "media_1797429386492_ad2688ca.jpg").convert("RGB"))
    img3 = np.array(Image.open(UPLOAD_DIR / "media_1797429396509_c8d18f2c.jpg").convert("RGB"))

    # 1. Avatar One (Blazer, Ref 1 left): zero out top-left speech bubble box cleanly
    c_a1 = img1[22:855, 25:795]
    Image.fromarray(_segment_character(segmenter, c_a1, zero_rects=[(0, 0, 395, 345)]), "RGBA").save(OUT_DIR / "assistant_blazer.png")

    # 2. Avatar One (Polo waving, Ref 2 left): zero out speech bubble & top badge
    c_a2 = img2[75:555, 10:670]
    Image.fromarray(_segment_character(segmenter, c_a2, zero_rects=[(400, 0, 670, 275)]), "RGBA").save(OUT_DIR / "assistant_polo.png")

    # 3. Avatar Two (Two-handed signing, Ref 1 right): clean character
    c_s1 = img1[30:855, 865:1495]
    Image.fromarray(_segment_character(segmenter, c_s1), "RGBA").save(OUT_DIR / "signer_main.png")

    # 4. Avatar Two (Hello gesture, Ref 2 right): clean character
    c_s2 = img2[95:545, 865:1355]
    Image.fromarray(_segment_character(segmenter, c_s2), "RGBA").save(OUT_DIR / "signer_hello.png")

    # 5. Avatar Two (Explaining pose, Ref 3 center-right)
    c_s3 = img3[145:725, 755:1215]
    Image.fromarray(_segment_character(segmenter, c_s3), "RGBA").save(OUT_DIR / "signer_explain.png")

    print("Extracted clean RGBA sprites via MediaPipe selfie_segmenter to", OUT_DIR)


if __name__ == "__main__":
    main()
