import pytest

from app.audience_intelligence import (
    AudiencePlan,
    build_audience_assessment,
    clean_reported_questions,
)


def plan(refs):
    return AudiencePlan(
        need="understanding",
        question="What does uncertainty mean in everyday life?",
        desired_outcome="Understand the distinction without seeking certainty.",
        respectful_approach="Explain gently and avoid promising relief.",
        validation_question="Which concept would you like explained next?",
        reported_question_refs=refs,
    )


def test_no_notes_means_hypothesis_not_measured_demand():
    result = build_audience_assessment(plan([1, 5]), reported_questions=[], evidence=[])
    assert result["basis"] == "profile_based_hypothesis"
    assert result["reported_questions_referenced"] == 0
    assert result["audience_demand"] == "not_measured"
    assert result["psychological_traits"] == "not_assessed"


def test_only_valid_distinct_refs_are_counted_and_raw_notes_not_retained():
    questions = ["A specific question supplied by the creator"]
    result = build_audience_assessment(plan([1, 1, 2, 0]), reported_questions=questions, evidence=[])
    assert result["basis"] == "creator_reported_question_hypothesis"
    assert result["reported_questions_referenced"] == 1
    assert questions[0] not in str(result)
    assert "reported_question_refs" not in result


def test_public_aggregate_is_not_audience_question_evidence():
    evidence = [
        {"provider_key": "bluesky_public", "evidence_kind": "social_aggregate", "evidence_id": "a"},
        {"provider_key": "bluesky_public", "evidence_kind": "social_aggregate", "evidence_id": "a"},
        {"provider_key": "unknown", "evidence_kind": "social_aggregate", "evidence_id": "b"},
    ]
    result = build_audience_assessment(plan([]), reported_questions=[], evidence=evidence)
    assert result["public_conversation_refs"] == 1
    assert result["basis"] == "profile_based_hypothesis"
    assert result["audience_demand"] == "not_measured"


def test_reported_questions_are_bounded_and_deduplicated():
    assert clean_reported_questions(["  What   next? ", ""]) == ["What next?"]
    for invalid in (["a"] * 6, ["x" * 301], ["What next?", "what next?"]):
        with pytest.raises(ValueError):
            clean_reported_questions(invalid)


def test_unrecognised_psychological_category_is_rejected():
    data = plan([]).model_dump()
    data["need"] = "diagnosed_anxiety"
    with pytest.raises(ValueError):
        AudiencePlan.model_validate(data)
