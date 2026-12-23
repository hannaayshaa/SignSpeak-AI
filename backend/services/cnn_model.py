"""CNN model loading and prediction service for SignSpeak AI."""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any, Optional

import numpy as np

from backend.services.image_processing import prepare_batch_for_inference
from config import Config

logger = logging.getLogger(__name__)


class ModelNotLoadedError(RuntimeError):
    """Raised when inference is requested but the trained CNN model is unavailable."""


class CNNModelService:
    """Thread-safe lazy loader and inference wrapper for the trained Keras CNN."""

    def __init__(self, model_path: str, metadata_path: str) -> None:
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)
        self._lock = threading.Lock()
        self._model: Any = None
        self._metadata: dict[str, Any] = {}
        self._load_error: Optional[str] = None
        self._attempted_load = False

    def _load_metadata(self) -> dict[str, Any]:
        if self.metadata_path.exists():
            try:
                return json.loads(self.metadata_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed to read model metadata: %s", exc)
        return {}

    def load(self, force: bool = False) -> bool:
        """Load the .keras model and its metadata from disk."""
        with self._lock:
            if self._model is not None and not force:
                return True
            if self._attempted_load and not force and self._model is None and not self.model_path.exists():
                return False

            self._attempted_load = True
            self._metadata = self._load_metadata()

            if not self.model_path.exists():
                self._model = None
                self._load_error = (
                    f"Trained model file not found at '{self.model_path}'. "
                    "Run 'python model/train_model.py' to train and save the model."
                )
                return False

            try:
                import tensorflow as tf

                self._model = tf.keras.models.load_model(str(self.model_path))
                self._load_error = None
                logger.info("Loaded CNN model from %s", self.model_path)
                return True
            except Exception as exc:
                self._model = None
                self._load_error = f"Failed to load CNN model: {exc}"
                logger.exception("Error loading CNN model from %s", self.model_path)
                return False

    def is_loaded(self) -> bool:
        if self._model is None:
            self.load()
        return self._model is not None

    def uses_skeleton_input(self) -> bool:
        """Return True when the loaded model was trained on MediaPipe skeleton canvases."""
        if not self._metadata:
            self._metadata = self._load_metadata()
        return self._metadata.get("input_representation") == "mediapipe_skeleton"

    def get_status(self) -> dict[str, Any]:
        """Return actual model readiness and training/evaluation metrics."""
        loaded = self.is_loaded()
        meta = self._metadata or self._load_metadata()
        return {
            "loaded": loaded,
            "model_path": str(self.model_path),
            "model_exists": self.model_path.exists(),
            "error": self._load_error,
            "architecture": meta.get("architecture", "Custom CNN (Conv2D + MaxPooling2D + Dense + Dropout)"),
            "image_size": meta.get("image_size", Config.IMAGE_SIZE),
            "color_mode": meta.get("color_mode", "rgb"),
            "classes": meta.get("class_names", []),
            "num_classes": len(meta.get("class_names", [])),
            "dataset_name": meta.get("dataset_name"),
            "train_accuracy": meta.get("train_accuracy"),
            "val_accuracy": meta.get("val_accuracy"),
            "test_accuracy": meta.get("test_accuracy"),
            "test_loss": meta.get("test_loss"),
            "epochs_trained": meta.get("epochs_trained"),
            "trained_at": meta.get("trained_at"),
            "confidence_threshold": Config.CONFIDENCE_THRESHOLD,
        }

    def predict(self, hand_bgr: np.ndarray, top_k: int = 3) -> dict[str, Any]:
        """Run CNN classification on a cropped BGR hand ROI."""
        if not self.is_loaded():
            raise ModelNotLoadedError(self._load_error or "CNN model is not loaded.")

        meta = self._metadata
        image_size = int(meta.get("image_size", Config.IMAGE_SIZE))
        color_mode = str(meta.get("color_mode", "rgb"))
        class_names: list[str] = list(meta.get("class_names", []))

        batch = prepare_batch_for_inference(
            hand_bgr,
            target_size=(image_size, image_size),
            color_mode=color_mode,
        )

        with self._lock:
            probs = self._model.predict(batch, verbose=0)[0]

        probs = np.asarray(probs, dtype=np.float32)
        if not class_names or len(class_names) != len(probs):
            class_names = [chr(65 + i) if i < 26 else f"CLASS_{i}" for i in range(len(probs))]

        top_indices = np.argsort(probs)[::-1][: max(1, min(top_k, len(probs)))]
        best_idx = int(top_indices[0])
        best_label = class_names[best_idx]
        best_conf = float(probs[best_idx])

        top_predictions = [
            {
                "sign": class_names[int(idx)],
                "confidence": round(float(probs[int(idx)]), 4),
                "confidence_percent": round(float(probs[int(idx)]) * 100, 2),
            }
            for idx in top_indices
        ]

        return {
            "predicted_sign": best_label,
            "confidence": round(best_conf, 4),
            "confidence_percent": round(best_conf * 100, 2),
            "top_predictions": top_predictions,
        }


_model_service: Optional[CNNModelService] = None


def get_model_service() -> CNNModelService:
    """Return the singleton CNNModelService instance."""
    global _model_service
    if _model_service is None:
        _model_service = CNNModelService(Config.MODEL_PATH, Config.MODEL_METADATA_PATH)
    return _model_service
