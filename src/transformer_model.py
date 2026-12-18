
import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class SBERTMatcher:

    def __init__(self, model_name=MODEL_NAME, device=None):

        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(
            model_name,
            device=device
        )

    def encode(self, texts, batch_size=32):

        return self.model.encode(
            list(texts),
            batch_size=batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=True
        )

    def score_pairs(self, resumes, jobs, batch_size=32):

        if len(resumes) != len(jobs):
            raise ValueError(
                "Resumes and jobs must have equal lengths"
            )

        resume_vectors = self.encode(
            resumes, batch_size
        )

        job_vectors = self.encode(
            jobs, batch_size
        )

        scores = np.sum(
            resume_vectors * job_vectors,
            axis=1
        )

        return np.clip(scores, -1.0, 1.0)

    def rank_jobs(self, resume, jobs, top_k=5):

        resume_vector = self.encode([resume])[0]

        job_vectors = self.encode(jobs)

        scores = job_vectors @ resume_vector

        indices = np.argsort(scores)[::-1][:top_k]

        return [
            {
                "job_index": int(i),
                "job_text": jobs[i],
                "similarity": float(scores[i])
            }
            for i in indices
        ]

    def save(self, path):

        self.model.save(str(path))
