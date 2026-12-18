
import numpy as np
import pandas as pd
import tensorflow as tf

from src.lstm_model import build_lstm_model
from src.train_lstm import (
    make_dataset,
    get_class_weights
)


def test_class_weights():

    labels = np.array([0, 0, 0, 1, 1, 2])

    weights = get_class_weights(labels)

    assert len(weights) == 3
    assert weights[2] > weights[0]


def test_dataset_pipeline():

    df = pd.DataFrame({
        "resume_text": [
            "Python SQL machine learning",
            "Business marketing sales",
            "Graphic design illustration"
        ],
        "job_text": [
            "Python data scientist",
            "Business data analyst",
            "Machine learning engineer"
        ],
        "label": [2, 1, 0]
    })

    dataset = make_dataset(df)

    for (resumes, jobs), labels in dataset:

        assert resumes.shape[0] == 3
        assert jobs.shape[0] == 3
        assert labels.shape[0] == 3


def test_training_and_saving(tmp_path):

    df = pd.DataFrame({
        "resume_text": [
            "Python SQL machine learning",
            "Business marketing sales",
            "Graphic design illustration"
        ],
        "job_text": [
            "Python data scientist",
            "Business data analyst",
            "Machine learning engineer"
        ],
        "label": [2, 1, 0]
    })

    texts = tf.constant(
        df["resume_text"].tolist()
        + df["job_text"].tolist()
    )

    model = build_lstm_model(texts)

    dataset = make_dataset(df)

    history = model.fit(
        dataset,
        epochs=1,
        verbose=0
    )

    assert np.isfinite(
        history.history["loss"][0]
    )

    path = tmp_path / "test_model.keras"

    model.save(path)

    loaded = tf.keras.models.load_model(path)

    inputs, labels = next(iter(dataset))

    original = model(inputs, training=False)
    restored = loaded(inputs, training=False)

    np.testing.assert_allclose(
        original.numpy(),
        restored.numpy(),
        atol=1e-5
    )
