
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

MAX_TOKENS = 20000
MAX_LENGTH = 256
EMBEDDING_DIM = 128
LSTM_UNITS = 64
NUM_CLASSES = 3


def build_lstm_model(training_texts):

    vectorizer = layers.TextVectorization(
        max_tokens=MAX_TOKENS,
        output_mode="int",
        output_sequence_length=MAX_LENGTH
    )

    vectorizer.adapt(training_texts)

    encoder = keras.Sequential([
        layers.Input(shape=(MAX_LENGTH,), dtype="int64"),

        layers.Embedding(
            input_dim=vectorizer.vocabulary_size(),
            output_dim=EMBEDDING_DIM,
            mask_zero=True
        ),

        layers.Bidirectional(
            layers.LSTM(LSTM_UNITS)
        ),

        layers.Dropout(0.2)

    ], name="shared_encoder")

    resume_input = keras.Input(
        shape=(), dtype=tf.string, name="resume"
    )

    job_input = keras.Input(
        shape=(), dtype=tf.string, name="job"
    )

    resume_vector = encoder(vectorizer(resume_input))
    job_vector = encoder(vectorizer(job_input))

    difference = layers.Subtract()(
        [resume_vector, job_vector]
    )

    absolute_difference = layers.Maximum()([
        difference,
        layers.Rescaling(-1)(difference)
    ])

    product = layers.Multiply()(
        [resume_vector, job_vector]
    )

    combined = layers.Concatenate()([
        resume_vector,
        job_vector,
        absolute_difference,
        product
    ])

    x = layers.Dense(128, activation="relu")(combined)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(64, activation="relu")(x)

    output = layers.Dense(
        NUM_CLASSES,
        activation="softmax"
    )(x)

    model = keras.Model(
        inputs=[resume_input, job_input],
        outputs=output,
        name="HireMatch_Siamese_BiLSTM"
    )

    model.compile(
        optimizer=keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    return model
