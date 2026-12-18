
import tensorflow as tf
from src.lstm_model import build_lstm_model


def test_lstm_model():

    resumes = tf.constant([
        "Python machine learning SQL",
        "Marketing sales communication"
    ])

    jobs = tf.constant([
        "Machine learning engineer Python",
        "Business marketing specialist"
    ])

    training_texts = tf.concat(
        [resumes, jobs], axis=0
    )

    model = build_lstm_model(training_texts)

    predictions = model(
        [resumes, jobs],
        training=False
    )

    assert predictions.shape == (2, 3)

    tf.debugging.assert_near(
        tf.reduce_sum(predictions, axis=1),
        tf.ones(2)
    )

    model.summary()

    print("Output shape:", predictions.shape)
    print("Architecture test passed")


if __name__ == "__main__":
    test_lstm_model()
