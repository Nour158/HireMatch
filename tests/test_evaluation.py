
import pytest
from src.evaluation import evaluate_model


def test_perfect_predictions():

    y_true = [0, 1, 2, 0, 1, 2]
    y_pred = [0, 1, 2, 0, 1, 2]

    metrics = evaluate_model(
        y_true, y_pred, "Test Model"
    )

    assert metrics["accuracy"] == 1.0
    assert metrics["f1_macro"] == 1.0


def test_imperfect_predictions():

    y_true = [0, 1, 2, 0, 1, 2]
    y_pred = [0, 1, 2, 1, 2, 2]

    metrics = evaluate_model(
        y_true, y_pred, "Test Model"
    )

    assert metrics["accuracy"] == pytest.approx(4 / 6)
    assert 0 <= metrics["f1_macro"] < 1
