
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

METRICS_DIR = ROOT / "results" / "metrics"
FIGURES_DIR = ROOT / "results" / "figures"

MODEL_FILES = {
    "TF-IDF": "tfidf_metrics.json",
    "Siamese BiLSTM": "bilstm_metrics.json",
    "Pretrained SBERT": "sbert_pretrained_metrics.json",
    "Fine-tuned SBERT": "sbert_finetuned_metrics.json"
}

METRIC_COLUMNS = [
    "accuracy",
    "precision_macro",
    "recall_macro",
    "f1_macro",
    "f1_weighted"
]


def load_model_results(metrics_dir=METRICS_DIR):

    metrics_dir = Path(metrics_dir)
    results = []

    for model_name, filename in MODEL_FILES.items():

        path = metrics_dir / filename

        if not path.exists():
            print(f"Pending: {model_name}")
            continue

        with open(path, "r", encoding="utf-8") as file:
            metrics = json.load(file)

        missing = [
            col for col in METRIC_COLUMNS
            if col not in metrics
        ]

        if missing:
            raise ValueError(
                f"{filename} missing metrics: {missing}"
            )

        row = {"model": model_name}

        for col in METRIC_COLUMNS:

            value = float(metrics[col])

            if not np.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(
                    f"Invalid metric: {col} in {filename}"
                )

            row[col] = value

        results.append(row)

    if not results:
        return pd.DataFrame(
            columns=["model"] + METRIC_COLUMNS
        )

    return pd.DataFrame(results).sort_values(
        "f1_macro",
        ascending=False
    ).reset_index(drop=True)


def plot_model_comparison(df, output_dir=FIGURES_DIR):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if df.empty:
        return

    metrics = [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro"
    ]

    ax = df.set_index("model")[metrics].plot(
        kind="bar",
        figsize=(12, 6),
        width=0.75
    )

    ax.set_title("HireMatch - NLP Model Comparison")
    ax.set_ylabel("Score")
    ax.set_xlabel("Model")
    ax.set_ylim(0, 1.08)

    plt.xticks(rotation=15, ha="right")
    plt.legend([
        "Accuracy",
        "Macro Precision",
        "Macro Recall",
        "Macro F1"
    ])

    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.2f",
            fontsize=8,
            padding=2
        )

    plt.tight_layout()

    plt.savefig(
        output_dir / "model_comparison.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


def compare_models():

    df = load_model_results()

    if df.empty:

        print("\nNo evaluation results available yet.")
        print("Train and evaluate the models first.")

        return df

    METRICS_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(
        METRICS_DIR / "model_comparison.csv",
        index=False
    )

    plot_model_comparison(df)

    print("\nHireMatch Model Comparison")
    print(df.to_string(index=False))

    if len(df) == len(MODEL_FILES):

        best = df.iloc[0]

        print("\nHighest test Macro F1:")
        print(best["model"])
        print(f"Macro F1: {best['f1_macro']:.4f}")

    else:

        print("\nComparison incomplete.")
        print(f"Available models: {len(df)}/4")

    return df


if __name__ == "__main__":
    compare_models()
