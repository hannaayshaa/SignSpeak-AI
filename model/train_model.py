"""Train the SignSpeak AI CNN on background-invariant 64x64 MediaPipe hand skeletons."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.utils import to_categorical

from backend.services.image_processing import preprocess_image_array
from config import Config
from model.download_dataset import download_and_extract_dataset

logger = logging.getLogger(__name__)


def load_image_folder_dataset(
    folder_path: Path,
    image_size: int = 64,
    color_mode: str = "rgb",
    class_names: list[str] | None = None,
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Load and preprocess images from class-named subdirectories."""
    if not folder_path.exists():
        raise FileNotFoundError(f"Dataset folder not found: {folder_path}")

    if class_names is None:
        class_names = sorted([p.name for p in folder_path.iterdir() if p.is_dir()])

    if not class_names:
        raise ValueError(f"No class subdirectories found in {folder_path}")

    label_to_idx = {name: idx for idx, name in enumerate(class_names)}
    images: list[np.ndarray] = []
    labels: list[int] = []

    valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    for cls_name in class_names:
        cls_dir = folder_path / cls_name
        if not cls_dir.exists():
            continue
        for img_path in sorted(cls_dir.iterdir()):
            if img_path.suffix.lower() not in valid_exts:
                continue
            img_bgr = cv2.imread(str(img_path))
            if img_bgr is None:
                continue
            processed = preprocess_image_array(
                img_bgr,
                target_size=(image_size, image_size),
                color_mode=color_mode,
            )
            images.append(processed)
            labels.append(label_to_idx[cls_name])

    if not images:
        raise ValueError(f"No valid images found inside {folder_path}")

    x_arr = np.asarray(images, dtype=np.float32)
    y_arr = np.asarray(labels, dtype=np.int32)
    return x_arr, y_arr, class_names


def add_left_right_hand_flips(
    x_arr: np.ndarray,
    y_arr: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Include horizontally mirrored skeletons so left/right hands and mirrored webcams match."""
    flipped = x_arr[:, :, ::-1, :].copy()
    x_out = np.concatenate([x_arr, flipped], axis=0)
    y_out = np.concatenate([y_arr, y_arr], axis=0)
    rng = np.random.default_rng(42)
    perm = rng.permutation(len(x_out))
    return x_out[perm], y_out[perm]


def build_cnn_model(input_shape: tuple[int, int, int], num_classes: int) -> tf.keras.Model:
    """Construct the multi-layer CNN architecture for hand-skeleton sign classification."""
    model = models.Sequential(
        [
            layers.Input(shape=input_shape),
            layers.Conv2D(32, (3, 3), activation="relu", padding="same"),
            layers.BatchNormalization(),
            layers.MaxPooling2D((2, 2)),
            layers.Conv2D(64, (3, 3), activation="relu", padding="same"),
            layers.BatchNormalization(),
            layers.MaxPooling2D((2, 2)),
            layers.Conv2D(128, (3, 3), activation="relu", padding="same"),
            layers.BatchNormalization(),
            layers.MaxPooling2D((2, 2)),
            layers.Dropout(0.25),
            layers.Flatten(),
            layers.Dense(256, activation="relu"),
            layers.Dropout(0.40),
            layers.Dense(num_classes, activation="softmax"),
        ],
        name="SignSpeak_Skeleton_CNN",
    )

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def save_training_curves(history: tf.keras.callbacks.History, output_path: Path) -> None:
    """Plot and save training vs validation accuracy and loss curves."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    hist = history.history
    epochs_range = range(1, len(hist["accuracy"]) + 1)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.patch.set_facecolor("#0d1426")

    for ax in axes:
        ax.set_facecolor("#121c33")
        ax.tick_params(colors="#cbd5e1")
        for spine in ax.spines.values():
            spine.set_color("#334155")

    axes[0].plot(epochs_range, hist["accuracy"], label="Train Accuracy", color="#38bdf8", linewidth=2)
    axes[0].plot(epochs_range, hist["val_accuracy"], label="Validation Accuracy", color="#a855f7", linewidth=2)
    axes[0].set_title("Model Accuracy", color="#f8fafc", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Epoch", color="#cbd5e1")
    axes[0].set_ylabel("Accuracy", color="#cbd5e1")
    axes[0].legend(facecolor="#0d1426", edgecolor="#334155", labelcolor="#f8fafc")
    axes[0].grid(alpha=0.15)

    axes[1].plot(epochs_range, hist["loss"], label="Train Loss", color="#38bdf8", linewidth=2)
    axes[1].plot(epochs_range, hist["val_loss"], label="Validation Loss", color="#f59e0b", linewidth=2)
    axes[1].set_title("Model Loss", color="#f8fafc", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Epoch", color="#cbd5e1")
    axes[1].set_ylabel("Loss", color="#cbd5e1")
    axes[1].legend(facecolor="#0d1426", edgecolor="#334155", labelcolor="#f8fafc")
    axes[1].grid(alpha=0.15)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def save_confusion_matrix_plot(
    cm: np.ndarray,
    class_names: list[str],
    output_path: Path,
) -> None:
    """Render and save a clear confusion matrix heatmap."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(12, 10))
    fig.patch.set_facecolor("#0d1426")
    ax.set_facecolor("#121c33")

    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(colors="#cbd5e1")

    tick_marks = np.arange(len(class_names))
    ax.set_xticks(tick_marks)
    ax.set_yticks(tick_marks)
    ax.set_xticklabels(class_names, color="#f8fafc", fontsize=9)
    ax.set_yticklabels(class_names, color="#f8fafc", fontsize=9)
    ax.set_title("Test Set Confusion Matrix", color="#f8fafc", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Predicted Label", color="#cbd5e1", fontsize=11)
    ax.set_ylabel("True Label", color="#cbd5e1", fontsize=11)

    thresh = cm.max() / 2.0 if cm.size else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = cm[i, j]
            if val > 0:
                ax.text(
                    j,
                    i,
                    str(val),
                    ha="center",
                    va="center",
                    color="white" if val > thresh else "#0f172a",
                    fontsize=7,
                )

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def train(epochs: int = 25, batch_size: int = 64) -> dict[str, object]:
    """Run dataset loading, training, validation, and test evaluation."""
    tf.random.set_seed(42)
    np.random.seed(42)

    train_dir, test_dir = download_and_extract_dataset(force=False)

    image_size = Config.IMAGE_SIZE
    color_mode = "rgb"

    logger.info("Loading hand-skeleton training dataset from %s...", train_dir)
    x_full_train, y_full_train, class_names = load_image_folder_dataset(
        train_dir, image_size=image_size, color_mode=color_mode
    )
    logger.info("Loading hand-skeleton test dataset from %s...", test_dir)
    x_test, y_test, _ = load_image_folder_dataset(
        test_dir, image_size=image_size, color_mode=color_mode, class_names=class_names
    )

    x_train, x_val, y_train_idx, y_val_idx = train_test_split(
        x_full_train,
        y_full_train,
        test_size=0.15,
        random_state=42,
        stratify=y_full_train,
    )

    # Include mirrored left/right skeletons for both training and validation
    x_train_aug, y_train_aug_idx = add_left_right_hand_flips(x_train, y_train_idx)

    num_classes = len(class_names)
    y_train_cat = to_categorical(y_train_aug_idx, num_classes=num_classes)
    y_val_cat = to_categorical(y_val_idx, num_classes=num_classes)
    y_test_cat = to_categorical(y_test, num_classes=num_classes)

    logger.info(
        "Dataset split — Train (L/R augmented): %d (from %d), Validation: %d, Test: %d, Classes: %d",
        len(x_train_aug),
        len(x_train),
        len(x_val),
        len(x_test),
        num_classes,
    )

    model_path = Path(Config.MODEL_PATH)
    model_path.parent.mkdir(parents=True, exist_ok=True)

    model = build_cnn_model(input_shape=(image_size, image_size, 3), num_classes=num_classes)
    model.summary()

    callbacks = [
        EarlyStopping(monitor="val_accuracy", patience=6, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3, min_lr=1e-5, verbose=1),
        ModelCheckpoint(str(model_path), monitor="val_accuracy", save_best_only=True, verbose=1),
    ]

    history = model.fit(
        x_train_aug,
        y_train_cat,
        validation_data=(x_val, y_val_cat),
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks,
        verbose=2,
    )

    best_model = tf.keras.models.load_model(str(model_path))
    test_loss, test_acc = best_model.evaluate(x_test, y_test_cat, verbose=0)

    y_pred_probs = best_model.predict(x_test, verbose=0)
    y_pred_idx = np.argmax(y_pred_probs, axis=1)

    report_str = classification_report(
        y_test,
        y_pred_idx,
        target_names=class_names,
        digits=4,
        zero_division=0,
    )
    cm = confusion_matrix(y_test, y_pred_idx)

    print("\n=== Test Set Evaluation ===")
    print(f"Test Loss:     {test_loss:.4f}")
    print(f"Test Accuracy: {test_acc:.4f} ({test_acc * 100:.2f}%)")
    print("\n=== Classification Report ===")
    print(report_str)

    static_images_dir = Path(Config.STATIC_IMAGES_DIR)
    save_training_curves(history, static_images_dir / "training_curves.png")
    save_confusion_matrix_plot(cm, class_names, static_images_dir / "confusion_matrix.png")

    report_path = model_path.parent / "classification_report.txt"
    report_path.write_text(report_str, encoding="utf-8")

    best_epoch_idx = int(np.argmax(history.history["val_accuracy"]))
    metadata = {
        "dataset_name": "ASL Alphabet A-Z (MediaPipe 21-Keypoint Hand Skeleton)",
        "input_representation": "mediapipe_skeleton",
        "architecture": "3-Block Conv2D + BatchNorm + MaxPooling2D + Flatten + Dense(256) + Dropout + Softmax",
        "image_size": image_size,
        "color_mode": color_mode,
        "class_names": class_names,
        "num_classes": num_classes,
        "train_samples": int(len(x_train_aug)),
        "val_samples": int(len(x_val)),
        "test_samples": int(len(x_test)),
        "epochs_trained": len(history.history["accuracy"]),
        "best_epoch": best_epoch_idx + 1,
        "train_accuracy": round(float(history.history["accuracy"][best_epoch_idx]), 4),
        "val_accuracy": round(float(history.history["val_accuracy"][best_epoch_idx]), 4),
        "test_accuracy": round(float(test_acc), 4),
        "test_loss": round(float(test_loss), 4),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    metadata_path = Path(Config.MODEL_METADATA_PATH)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("Saved model to %s and metadata to %s", model_path, metadata_path)
    return metadata


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Train SignSpeak AI CNN model")
    parser.add_argument("--epochs", type=int, default=25, help="Maximum training epochs")
    parser.add_argument("--batch-size", type=int, default=64, help="Training batch size")
    args = parser.parse_args()
    train(epochs=args.epochs, batch_size=args.batch_size)
