"""Prepare background-invariant 64x64 MediaPipe hand-skeleton ASL (A-Z) dataset."""

from __future__ import annotations

import io
import logging
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import numpy as np
import pandas as pd
import requests
from PIL import Image
from sklearn.model_selection import train_test_split

from config import Config

logger = logging.getLogger(__name__)

HF_PARQUET_URL = (
    "https://huggingface.co/datasets/Marxulia/asl_sign_languages_alphabets_v03/"
    "resolve/main/data/train-00000-of-00001.parquet"
)
LABELS = [chr(65 + i) for i in range(26)]  # A-Z

_worker_landmarker = None


def _init_worker(task_model_path: str) -> None:
    global _worker_landmarker
    from mediapipe.tasks.python import BaseOptions, vision

    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=task_model_path),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.30,
        min_hand_presence_confidence=0.30,
        min_tracking_confidence=0.30,
    )
    _worker_landmarker = vision.HandLandmarker.create_from_options(options)


def _process_single_row(task: tuple[int, int, bytes, str, int]) -> Optional[str]:
    import mediapipe as mp
    from backend.services.image_processing import render_hand_skeleton_bgr

    idx, label_idx, img_bytes, out_path_str, image_size = task
    rgb = np.array(Image.open(io.BytesIO(img_bytes)).convert("RGB"))
    h, w = rgb.shape[:2]
    if max(h, w) > 256:
        scale = 256.0 / max(h, w)
        rgb = cv2.resize(rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        h, w = rgb.shape[:2]

    res = _worker_landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not res.hand_landmarks:
        # Border-pad fallback helps when fingers touch the edge of dataset photos
        pad = max(24, int(max(h, w) * 0.20))
        padded = cv2.copyMakeBorder(rgb, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
        ph, pw = padded.shape[:2]
        res = _worker_landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=padded))
        if not res.hand_landmarks:
            return None
        skeleton = render_hand_skeleton_bgr(
            res.hand_landmarks[0], img_width=pw, img_height=ph, output_size=image_size
        )
    else:
        skeleton = render_hand_skeleton_bgr(
            res.hand_landmarks[0], img_width=w, img_height=h, output_size=image_size
        )

    cv2.imwrite(out_path_str, skeleton)
    return LABELS[label_idx]


def download_and_extract_dataset(force: bool = False) -> tuple[Path, Path]:
    """Download ASL A-Z parquet and extract MediaPipe hand-skeleton images into dataset/train and dataset/test."""
    dataset_dir = Path(Config.DATASET_DIR)
    train_dir = Path(Config.TRAIN_DATASET_DIR)
    test_dir = Path(Config.TEST_DATASET_DIR)
    parquet_path = dataset_dir / "asl_alphabet_v03.parquet"
    task_model_path = Path(Config.SAVED_MODEL_DIR) / "hand_landmarker.task"

    if not task_model_path.exists():
        raise FileNotFoundError(f"MediaPipe hand_landmarker.task not found at {task_model_path}")

    marker_file = dataset_dir / ".skeleton_v1_ready"
    if not force and marker_file.exists() and train_dir.exists() and test_dir.exists():
        existing_classes = [p for p in train_dir.iterdir() if p.is_dir()]
        if len(existing_classes) == 26:
            logger.info("MediaPipe hand-skeleton dataset already prepared at %s", dataset_dir)
            return train_dir, test_dir

    dataset_dir.mkdir(parents=True, exist_ok=True)
    if force or not parquet_path.exists():
        logger.info("Downloading ASL Alphabet A-Z dataset (~74 MB)...")
        with requests.get(HF_PARQUET_URL, stream=True, timeout=180) as resp:
            resp.raise_for_status()
            with open(parquet_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)

    for folder in (train_dir, test_dir):
        if folder.exists():
            shutil.rmtree(folder)
        for cls_name in LABELS:
            (folder / cls_name).mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(parquet_path)
    indices = list(range(len(df)))
    train_idx, test_idx = train_test_split(
        indices,
        test_size=0.2,
        random_state=42,
        stratify=df["label"].tolist(),
    )

    tasks: list[tuple[int, int, bytes, str, int]] = []
    for split_indices, split_root in [(train_idx, train_dir), (test_idx, test_dir)]:
        for idx in split_indices:
            row = df.iloc[idx]
            label_idx = int(row["label"])
            cls_name = LABELS[label_idx]
            img_obj = row["image"]
            img_bytes = img_obj["bytes"] if isinstance(img_obj, dict) else img_obj
            out_path = split_root / cls_name / f"{cls_name}_{idx:05d}.png"
            tasks.append((idx, label_idx, img_bytes, str(out_path), Config.IMAGE_SIZE))

    logger.info("Extracting MediaPipe hand skeletons for %d images across 6 workers...", len(tasks))
    detected_total = 0
    with ProcessPoolExecutor(
        max_workers=6,
        initializer=_init_worker,
        initargs=(str(task_model_path),),
    ) as pool:
        for res_cls in pool.map(_process_single_row, tasks, chunksize=64):
            if res_cls is not None:
                detected_total += 1

    marker_file.write_text("ok", encoding="utf-8")
    logger.info(
        "Extracted %d/%d hand skeletons into train/test across 26 classes.",
        detected_total,
        len(tasks),
    )
    return train_dir, test_dir


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    download_and_extract_dataset(force=True)
