
import json
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
import matplotlib.pyplot as plt

from sklearn.utils.class_weight import compute_class_weight

from src.lstm_model import build_lstm_model
from src.evaluation import (
    evaluate_model,
    save_metrics,
    plot_confusion_matrix
)

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "models"
METRICS_DIR = ROOT / "results" / "metrics"
FIGURES_DIR = ROOT / "results" / "figures"

SEED = 42
BATCH_SIZE = 32
EPOCHS = 15

tf.keras.utils.set_random_seed(SEED)


def load_split(filename):

    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Missing dataset: {path}"
        )

    df = pd.read_csv(path)

    required = ["resume_text", "job_text", "label"]

    if not all(col in df.columns for col in required):
        raise ValueError(
            f"{filename} must contain {required}"
        )

    if df[required].isnull().any().any():
        raise ValueError(f"Missing values in {filename}")

    for col in ["resume_text", "job_text"]:
        df[col] = df[col].astype(str).str.strip()

        if df[col].eq("").any():
            raise ValueError(f"Empty text in {filename}")

    if not df["label"].isin([0, 1, 2]).all():
        raise ValueError("Labels must be 0, 1 or 2")

    df["label"] = df["label"].astype(int)

    if df.empty:
        raise ValueError(f"Empty dataset: {filename}")

    print(f"{filename}: {len(df)} samples")

    return df


def make_dataset(df, shuffle=False):

    resumes = tf.constant(
        df["resume_text"].tolist()
    )

    jobs = tf.constant(
        df["job_text"].tolist()
    )

    labels = tf.constant(
        df["label"].tolist(),
        dtype=tf.int32
    )

    dataset = tf.data.Dataset.from_tensor_slices(
        ((resumes, jobs), labels)
    )

    if shuffle:
        dataset = dataset.shuffle(
            min(len(df), 10000),
            seed=SEED
        )

    return dataset.batch(BATCH_SIZE).prefetch(
        tf.data.AUTOTUNE
    )


def get_class_weights(labels):

    classes = np.array([0, 1, 2])

    if set(labels) != set(classes):
        raise ValueError(
            "Training data must contain all three classes"
        )

    weights = compute_class_weight(
        class_weight="balanced",
        classes=classes,
        y=labels
    )

    return {
        int(c): float(w)
        for c, w in zip(classes, weights)
    }


def plot_training_history(history):

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    axes[0].plot(
        history.history["accuracy"],
        label="Training"
    )

    axes[0].plot(
        history.history["val_accuracy"],
        label="Validation"
    )

    axes[0].set_title("BiLSTM Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()

    axes[1].plot(
        history.history["loss"],
        label="Training"
    )

    axes[1].plot(
        history.history["val_loss"],
        label="Validation"
    )

    axes[1].set_title("BiLSTM Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()

    fig.tight_layout()

    fig.savefig(
        FIGURES_DIR / "bilstm_training_history.png",
        dpi=300
    )

    plt.close(fig)


def train(epochs=EPOCHS):

    for folder in [MODEL_DIR, METRICS_DIR, FIGURES_DIR]:
        folder.mkdir(parents=True, exist_ok=True)

    train_df = load_split("train.csv")
    val_df = load_split("validation.csv")
    test_df = load_split("test.csv")

    training_texts = tf.constant(
        train_df["resume_text"].tolist()
        + train_df["job_text"].tolist()
    )

    model = build_lstm_model(training_texts)

    model.summary()

    train_data = make_dataset(train_df, shuffle=True)
    val_data = make_dataset(val_df)
    test_data = make_dataset(test_df)

    class_weights = get_class_weights(
        train_df["label"].to_numpy()
    )

    print("Class weights:", class_weights)

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True
        ),

        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-6
        ),

        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(
                MODEL_DIR / "bilstm_best.keras"
            ),
            monitor="val_loss",
            save_best_only=True
        )
    ]

    history = model.fit(
        train_data,
        validation_data=val_data,
        epochs=epochs,
        class_weight=class_weights,
        callbacks=callbacks
    )

    model = tf.keras.models.load_model(
        MODEL_DIR / "bilstm_best.keras"
    )

    probabilities = model.predict(test_data)

    predictions = np.argmax(
        probabilities, axis=1
    )

    y_true = test_df["label"].to_numpy()

    metrics = evaluate_model(
        y_true,
        predictions,
        "Siamese BiLSTM"
    )

    save_metrics(
        metrics,
        "bilstm_metrics.json"
    )

    plot_confusion_matrix(
        y_true,
        predictions,
        "Siamese BiLSTM"
    )

    plot_training_history(history)

    pd.DataFrame({
        "true_label": y_true,
        "predicted_label": predictions,
        "prob_no_fit": probabilities[:, 0],
        "prob_potential_fit": probabilities[:, 1],
        "prob_good_fit": probabilities[:, 2]
    }).to_csv(
        METRICS_DIR / "bilstm_predictions.csv",
        index=False
    )

    with open(
        METRICS_DIR / "bilstm_history.json", "w"
    ) as file:
        json.dump(
            {
                key: [float(v) for v in values]
                for key, values in history.history.items()
            },
            file,
            indent=4
        )

    print("\nBiLSTM training completed successfully.")

    return model, metrics


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--epochs",
        type=int,
        default=EPOCHS
    )

    args = parser.parse_args()

    train(epochs=args.epochs)
