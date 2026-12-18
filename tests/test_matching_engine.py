
import numpy as np
import pytest

from src.matching_engine import MatchingEngine


class MockSBERT:

    def score_pairs(self, resumes, jobs):

        return np.array([0.82])


def test_skill_analysis():

    result = MatchingEngine.analyze_skills(
        ["Python", "SQL", "Machine Learning"],
        ["Python", "SQL", "Power BI"]
    )

    assert result["matched_skills"] == [
        "python", "sql"
    ]

    assert result["missing_skills"] == [
        "power bi"
    ]

    assert result["skill_coverage"] == pytest.approx(
        2 / 3
    )


def test_sbert_prediction():

    engine = MatchingEngine(
        sbert=MockSBERT(),
        thresholds=(0.3, 0.6)
    )

    result = engine.predict_sbert(
        "AI student",
        "Data scientist"
    )

    assert result["label"] == 2
    assert result["class"] == "Good Fit"


def test_explainable_matching():

    engine = MatchingEngine(
        sbert=MockSBERT(),
        thresholds=(0.3, 0.6)
    )

    result = engine.match(
        resume="AI student with Python and SQL",
        job="Data analyst with Python and Power BI",
        resume_skills=["Python", "SQL"],
        job_skills=["Python", "Power BI"]
    )

    assert result["sbert"]["class"] == "Good Fit"

    assert result["skills"]["missing_skills"] == [
        "power bi"
    ]

    assert "power bi" in result["explanation"]


def test_uncalibrated_prediction():

    engine = MatchingEngine(
        sbert=MockSBERT()
    )

    result = engine.predict_sbert(
        "AI student",
        "Data scientist"
    )

    assert result["label"] is None


def test_invalid_thresholds():

    with pytest.raises(ValueError):

        MatchingEngine(
            thresholds=(0.8, 0.3)
        )


def test_empty_job_skills():

    result = MatchingEngine.analyze_skills(
        ["Python"], []
    )

    assert result["skill_coverage"] is None
