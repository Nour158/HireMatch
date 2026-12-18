
import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)

LABELS = [0, 1, 2]
CLASS_NAMES = ["No Fit", "Potential Fit", "Good Fit"]

ROOT = Path(__file__).resolve().parents[1]


def evaluate_model(y_true, y_pred, model_name):

    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    metrics = {
        "model": model_name,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(
            y_true, y_pred, labels=LABELS,
            average="macro", zero_division=0
        )),
        "recall_macro": float(recall_score(
            y_true, y_pred, labels=LABELS,
            average="macro", zero_division=0
        )),
        "f1_macro": float(f1_score(
            y_true, y_pred, labels=LABELS,
            average="macro", zero_division=0
        )),
        "f1_weighted": float(f1_score(
            y_true, y_pred, labels=LABELS,
            average="weighted", zero_division=0
        ))
    }

    print(f"\nModel: {model_name}")

    for key, value in metrics.items():
        if key != "model":
            print(f"{key}: {value:.4f}")

    print("\nClassification Report:")
    print(classification_report(
        y_true,
        y_pred,
        labels=LABELS,
        target_names=CLASS_NAMES,
        zero_division=0
    ))

    return metrics


def save_metrics(metrics, filename):

    folder = ROOT / "results" / "metrics"
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / filename

    with open(path, "w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=4)

    print(f"Metrics saved to {path}")


def plot_confusion_matrix(y_true, y_pred, model_name):

    folder = ROOT / "results" / "figures"
    folder.mkdir(parents=True, exist_ok=True)

    matrix = confusion_matrix(
        y_true, y_pred, labels=LABELS
    )

    fig, ax = plt.subplots(figsize=(7, 6))

    display = ConfusionMatrixDisplay(
        confusion_matrix=matrix,
        display_labels=CLASS_NAMES
    )

    display.plot(ax=ax, cmap="Blues")
    ax.set_title(f"{model_name} - Confusion Matrix")

    fig.tight_layout()

    filename = model_name.lower().replace(" ", "_")

    fig.savefig(
        folder / f"{filename}_confusion_matrix.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)
