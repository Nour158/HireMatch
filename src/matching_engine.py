
import numpy as np

CLASS_NAMES = {
    0: "No Fit",
    1: "Potential Fit",
    2: "Good Fit"
}


class MatchingEngine:

    def __init__(
        self,
        sbert=None,
        bilstm=None,
        thresholds=None
    ):

        self.sbert = sbert
        self.bilstm = bilstm
        self.thresholds = thresholds

        if thresholds is not None:
            t1, t2 = thresholds

            if not -1 <= t1 < t2 <= 1:
                raise ValueError("Invalid thresholds")

    def predict_sbert(self, resume, job):

        if self.sbert is None:
            raise ValueError("SBERT model not loaded")

        score = float(
            self.sbert.score_pairs(
                [resume], [job]
            )[0]
        )

        label = None

        if self.thresholds is not None:

            t1, t2 = self.thresholds

            if score < t1:
                label = 0
            elif score < t2:
                label = 1
            else:
                label = 2

        return {
            "similarity": score,
            "label": label,
            "class": CLASS_NAMES.get(label)
        }

    def predict_bilstm(self, resume, job):

        if self.bilstm is None:
            raise ValueError("BiLSTM model not loaded")

        import tensorflow as tf

        probabilities = self.bilstm(
            [
                tf.constant([resume]),
                tf.constant([job])
            ],
            training=False
        ).numpy()[0]

        label = int(np.argmax(probabilities))

        return {
            "label": label,
            "class": CLASS_NAMES[label],
            "probabilities": {
                CLASS_NAMES[i]: float(p)
                for i, p in enumerate(probabilities)
            }
        }

    @staticmethod
    def analyze_skills(resume_skills, job_skills):

        resume_set = {
            str(skill).strip().lower()
            for skill in resume_skills
            if str(skill).strip()
        }

        job_set = {
            str(skill).strip().lower()
            for skill in job_skills
            if str(skill).strip()
        }

        matched = sorted(resume_set & job_set)
        missing = sorted(job_set - resume_set)
        additional = sorted(resume_set - job_set)

        coverage = (
            len(matched) / len(job_set)
            if job_set else None
        )

        return {
            "matched_skills": matched,
            "missing_skills": missing,
            "additional_skills": additional,
            "skill_coverage": coverage
        }

    @staticmethod
    def explain(result):

        parts = []

        if "sbert" in result:

            score = result["sbert"]["similarity"]

            parts.append(
                f"Semantic similarity is {score:.3f}."
            )

            match_class = result["sbert"]["class"]

            if match_class is not None:
                parts.append(
                    f"SBERT predicts {match_class}."
                )

        if "bilstm" in result:

            match_class = result["bilstm"]["class"]

            parts.append(
                f"BiLSTM predicts {match_class}."
            )

        if "skills" in result:

            skills = result["skills"]

            matched = skills["matched_skills"]
            missing = skills["missing_skills"]

            if matched:
                parts.append(
                    "Matched skills: "
                    + ", ".join(matched) + "."
                )

            if missing:
                parts.append(
                    "Skills to develop: "
                    + ", ".join(missing) + "."
                )

            coverage = skills["skill_coverage"]

            if coverage is not None:
                parts.append(
                    f"Extracted skill coverage: "
                    f"{coverage:.1%}."
                )

        parts.append(
            "This recommendation supports career "
            "exploration and is not a hiring decision."
        )

        return " ".join(parts)

    def match(
        self,
        resume,
        job,
        resume_skills=None,
        job_skills=None
    ):

        if not resume.strip() or not job.strip():
            raise ValueError(
                "Resume and job text cannot be empty"
            )

        if self.sbert is None and self.bilstm is None:
            raise ValueError("No matching model loaded")

        result = {}

        if self.sbert is not None:

            result["sbert"] = self.predict_sbert(
                resume, job
            )

        if self.bilstm is not None:

            result["bilstm"] = self.predict_bilstm(
                resume, job
            )

        if (
            resume_skills is not None
            and job_skills is not None
        ):

            result["skills"] = self.analyze_skills(
                resume_skills,
                job_skills
            )

        result["explanation"] = self.explain(result)

        return result

    def rank_jobs(self, resume, jobs, top_k=5):

        if self.sbert is None:
            raise ValueError("SBERT model not loaded")

        return self.sbert.rank_jobs(
            resume,
            jobs,
            top_k=top_k
        )
