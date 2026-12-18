
import numpy as np
import pandas as pd


def precision_at_k(labels, k):

    labels = np.asarray(labels)
    top_k = labels[:k]

    if len(top_k) == 0:
        return 0.0

    return float(np.mean(top_k == 2))


def recall_at_k(labels, k):

    labels = np.asarray(labels)

    total_relevant = np.sum(labels == 2)

    if total_relevant == 0:
        return 0.0

    retrieved = np.sum(labels[:k] == 2)

    return float(retrieved / total_relevant)


def reciprocal_rank(labels):

    labels = np.asarray(labels)

    relevant = np.where(labels == 2)[0]

    if len(relevant) == 0:
        return 0.0

    return float(1 / (relevant[0] + 1))


def dcg_at_k(labels, k):

    labels = np.asarray(labels, dtype=float)[:k]

    gains = 2 ** labels - 1

    discounts = np.log2(
        np.arange(2, len(labels) + 2)
    )

    return float(np.sum(gains / discounts))


def ndcg_at_k(labels, k):

    labels = np.asarray(labels)

    actual_dcg = dcg_at_k(labels, k)

    ideal_labels = np.sort(labels)[::-1]

    ideal_dcg = dcg_at_k(ideal_labels, k)

    if ideal_dcg == 0:
        return 0.0

    return float(actual_dcg / ideal_dcg)


def evaluate_ranking(df, k=5):

    required = [
        "resume_id",
        "job_id",
        "label",
        "score"
    ]

    if not all(col in df.columns for col in required):
        raise ValueError("Missing ranking columns")

    if df.empty or df[required].isnull().any().any():
        raise ValueError("Empty or incomplete ranking data")

    if not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")

    if not df["label"].isin([0, 1, 2]).all():
        raise ValueError("Invalid relevance labels")

    if not np.isfinite(df["score"].to_numpy()).all():
        raise ValueError("Invalid ranking scores")

    if df.duplicated(["resume_id", "job_id"]).any():
        raise ValueError("Duplicate resume-job pairs")

    results = []

    for resume_id, group in df.groupby("resume_id"):

        ranked = group.sort_values(
            ["score", "job_id"],
            ascending=[False, True]
        )

        labels = ranked["label"].to_numpy()

        results.append({
            "resume_id": resume_id,
            f"precision@{k}": precision_at_k(labels, k),
            f"recall@{k}": recall_at_k(labels, k),
            "mrr": reciprocal_rank(labels),
            f"ndcg@{k}": ndcg_at_k(labels, k)
        })

    details = pd.DataFrame(results)

    summary = {
        "num_resumes": len(details),
        f"precision@{k}": float(
            details[f"precision@{k}"].mean()
        ),
        f"recall@{k}": float(
            details[f"recall@{k}"].mean()
        ),
        "mrr": float(details["mrr"].mean()),
        f"ndcg@{k}": float(
            details[f"ndcg@{k}"].mean()
        )
    }

    return summary, details
