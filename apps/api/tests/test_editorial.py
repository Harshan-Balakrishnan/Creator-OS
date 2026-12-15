import pytest
from pydantic import ValidationError

from app.editorial import PlanBriefRequest, evaluate_draft_quality


def test_quality_check_flags_claims_and_never_claims_fact_verification() -> None:
    assessment = evaluate_draft_quality({
        "title": "A growth story",
        "hook": "See what changed.",
        "caption": "The market grew by 42% in 2026.",
        "body": "This is a sample statement.",
        "language": "en",
        "content_format": "text_post",
        "target_audience": "Small business owners",
        "objective": "Explain a market change",
        "metadata": {},
    })

    assert assessment["result"] == "needs_review"
    assert assessment["human_review_required"] is True
    assert assessment["factual_accuracy"] == "not_verified"
    claim_check = next(item for item in assessment["checks"] if item["id"] == "factual_claims")
    assert claim_check["status"] == "needs_review"
    assert "does not fact-check" in claim_check["message"]
    check_ids = {item["id"] for item in assessment["checks"]}
    assert {"call_to_action", "media_rights", "platform_policy"} <= check_ids


def test_quality_check_fails_video_without_a_script() -> None:
    assessment = evaluate_draft_quality({
        "title": "A short video",
        "hook": "Watch this.",
        "caption": "A short caption.",
        "body": "",
        "script": "",
        "language": "ta",
        "content_format": "reel",
        "metadata": {},
    })

    assert assessment["result"] == "fail"
    required = next(item for item in assessment["checks"] if item["id"] == "required_content")
    assert required["status"] == "fail"
    assert assessment["language_fluency"] == "not_independently_assessed"


def test_calendar_requires_a_date_for_scheduled_editorial_states() -> None:
    with pytest.raises(ValidationError):
        PlanBriefRequest.model_validate({
            "workspace_id": "00000000-0000-0000-0000-000000000001",
            "planning_status": "planned",
        })


def test_backlog_can_exist_without_a_calendar_date() -> None:
    payload = PlanBriefRequest.model_validate({
        "workspace_id": "00000000-0000-0000-0000-000000000001",
        "planning_status": "backlog",
    })
    assert payload.planned_date is None
