
import json

from src.compare_models import (
    load_model_results,
    plot_model_comparison
)


def test_empty_results(tmp_path):

    df = load_model_results(tmp_path)

    assert df.empty


def test_model_comparison(tmp_path):

    metrics = {
        "accuracy": 0.8,
        "precision_macro": 0.8,
        "recall_macro": 0.8,
        "f1_macro": 0.8,
        "f1_weighted": 0.8
    }

    with open(
        tmp_path / "tfidf_metrics.json", "w"
    ) as file:

        json.dump(metrics, file)

    metrics["f1_macro"] = 0.9

    with open(
        tmp_path / "bilstm_metrics.json", "w"
    ) as file:

        json.dump(metrics, file)

    df = load_model_results(tmp_path)

    assert len(df) == 2

    assert df.iloc[0]["model"] == "Siamese BiLSTM"

    assert df.iloc[0]["f1_macro"] == 0.9


def test_comparison_plot(tmp_path):

    metrics = {
        "accuracy": 0.8,
        "precision_macro": 0.8,
        "recall_macro": 0.8,
        "f1_macro": 0.8,
        "f1_weighted": 0.8
    }

    with open(
        tmp_path / "tfidf_metrics.json", "w"
    ) as file:

        json.dump(metrics, file)

    df = load_model_results(tmp_path)

    plot_model_comparison(df, tmp_path)

    assert (
        tmp_path / "model_comparison.png"
    ).exists()
