"""Evaluate the saved SignSpeak AI CNN model on dataset/test."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
from tensorflow.keras.utils import to_categorical

from config import Config
from model.train_model import load_image_folder_dataset, save_confusion_matrix_plot

logger = logging.getLogger(__name__)


def evaluate() -> dict[str, object]:
    """Evaluate the saved .keras model against the test dataset."""
    model_path = Path(Config.MODEL_PATH)
    metadata_path = Path(Config.MODEL_METADATA_PATH)

    if not model_path.exists():
        raise FileNotFoundError(f"Saved model not found at {model_path}. Run train_model.py first.")

    metadata = {}
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    image_size = int(metadata.get("image_size", Config.IMAGE_SIZE))
    color_mode = str(metadata.get("color_mode", "rgb"))
    class_names = metadata.get("class_names")

    x_test, y_test, resolved_classes = load_image_folder_dataset(
        Path(Config.TEST_DATASET_DIR),
        image_size=image_size,
        color_mode=color_mode,
        class_names=class_names,
    )
    y_test_cat = to_categorical(y_test, num_classes=len(resolved_classes))

    model = tf.keras.models.load_model(str(model_path))
    test_loss, test_acc = model.evaluate(x_test, y_test_cat, verbose=0)

    y_pred_probs = model.predict(x_test, verbose=0)
    y_pred_idx = np.argmax(y_pred_probs, axis=1)

    report = classification_report(
        y_test,
        y_pred_idx,
        target_names=resolved_classes,
        digits=4,
        zero_division=0,
    )
    cm = confusion_matrix(y_test, y_pred_idx)

    print(f"Evaluated on {len(x_test)} test images across {len(resolved_classes)} classes.")
    print(f"Test Loss:     {test_loss:.4f}")
    print(f"Test Accuracy: {test_acc:.4f} ({test_acc * 100:.2f}%)")
    print("\nClassification Report:\n")
    print(report)

    save_confusion_matrix_plot(cm, resolved_classes, Path(Config.STATIC_IMAGES_DIR) / "confusion_matrix.png")
    (model_path.parent / "classification_report.txt").write_text(report, encoding="utf-8")

    return {
        "test_samples": int(len(x_test)),
        "test_loss": round(float(test_loss), 4),
        "test_accuracy": round(float(test_acc), 4),
        "classes": resolved_classes,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    evaluate()
