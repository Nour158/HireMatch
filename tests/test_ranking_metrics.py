
import pytest
import pandas as pd

from src.ranking_metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    ndcg_at_k,
    evaluate_ranking
)


def test_perfect_ranking():

    labels = [2, 2, 1, 0]

    assert precision_at_k(labels, 2) == 1.0
    assert recall_at_k(labels, 2) == 1.0
    assert reciprocal_rank(labels) == 1.0
    assert ndcg_at_k(labels, 4) == pytest.approx(1.0)


def test_imperfect_ranking():

    labels = [0, 2, 0, 2]

    assert precision_at_k(labels, 2) == 0.5
    assert recall_at_k(labels, 2) == 0.5
    assert reciprocal_rank(labels) == 0.5
    assert 0 < ndcg_at_k(labels, 4) < 1


def test_no_relevant_jobs():

    labels = [0, 0, 0]

    assert precision_at_k(labels, 3) == 0.0
    assert recall_at_k(labels, 3) == 0.0
    assert reciprocal_rank(labels) == 0.0
    assert ndcg_at_k(labels, 3) == 0.0


def test_graded_relevance():

    labels = [2, 1, 0]

    assert ndcg_at_k(labels, 3) == pytest.approx(1.0)

    assert ndcg_at_k([0, 1, 2], 3) < 1.0


def test_grouped_ranking():

    df = pd.DataFrame({
        "resume_id": [1, 1, 1, 2, 2, 2],
        "job_id": [1, 2, 3, 1, 2, 3],
        "label": [2, 1, 0, 0, 2, 1],
        "score": [0.9, 0.6, 0.2, 0.2, 0.9, 0.6]
    })

    summary, details = evaluate_ranking(df, k=1)

    assert summary["num_resumes"] == 2
    assert summary["precision@1"] == 1.0
    assert summary["recall@1"] == 1.0
    assert summary["mrr"] == 1.0
    assert len(details) == 2


def test_duplicate_pairs():

    df = pd.DataFrame({
        "resume_id": [1, 1],
        "job_id": [1, 1],
        "label": [2, 2],
        "score": [0.9, 0.8]
    })

    with pytest.raises(ValueError):
        evaluate_ranking(df)
