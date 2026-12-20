"""Audience-need hypotheses with explicit limits on their evidence basis."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AUDIENCE_NEEDS = (
    "understanding", "practical_action", "decision_support", "clarity",
    "connection", "skill_building", "misconception_correction", "inspiration",
)
AudienceNeed = Literal[
    "understanding", "practical_action", "decision_support", "clarity",
    "connection", "skill_building", "misconception_correction", "inspiration",
]
AUDIENCE_VERSION = "audience-needs-v1"

AUDIENCE_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "need": {"type": "string", "enum": list(AUDIENCE_NEEDS)},
        "question": {"type": "string"},
        "desired_outcome": {"type": "string"},
        "respectful_approach": {"type": "string"},
        "validation_question": {"type": "string"},
        "reported_question_refs": {
            "type": "array", "maxItems": 5,
            "items": {"type": "integer", "minimum": 1, "maximum": 5},
        },
    },
    "required": [
        "need", "question", "desired_outcome", "respectful_approach",
        "validation_question", "reported_question_refs",
    ],
    "additionalProperties": False,
}


class AudiencePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    need: AudienceNeed
    question: str = Field(min_length=5, max_length=400)
    desired_outcome: str = Field(min_length=5, max_length=500)
    respectful_approach: str = Field(min_length=5, max_length=500)
    validation_question: str = Field(min_length=5, max_length=300)
    reported_question_refs: list[int] = Field(max_length=5)


def clean_reported_questions(values: list[str]) -> list[str]:
    cleaned = [" ".join(value.split()) for value in values if value.strip()]
    if len(cleaned) > 5 or any(len(value) > 300 for value in cleaned):
        raise ValueError("Provide up to five anonymised audience questions, each at most 300 characters.")
    if len({value.casefold() for value in cleaned}) != len(cleaned):
        raise ValueError("Audience questions must be unique.")
    return cleaned


def build_audience_assessment(
    plan: AudiencePlan, *, reported_questions: list[str], evidence: list[dict],
) -> dict:
    """References are bounded server-side; none establish representative demand."""
    refs = {ref for ref in plan.reported_question_refs if 1 <= ref <= len(reported_questions)}
    social_refs = {
        str(item["evidence_id"]) for item in evidence
        if item.get("provider_key") == "bluesky_public"
        and item.get("evidence_kind") == "social_aggregate"
        and item.get("evidence_id")
    }
    result = plan.model_dump(exclude={"reported_question_refs"})
    result.update({
        "version": AUDIENCE_VERSION,
        "basis": "creator_reported_question_hypothesis" if refs else "profile_based_hypothesis",
        "reported_questions_referenced": len(refs),
        "public_conversation_refs": len(social_refs),
        "audience_demand": "not_measured",
        "psychological_traits": "not_assessed",
        "limitations": (
            "Suggested audience need, not an observed psychological trait. Creator-reported questions "
            "are unverified qualitative observations; public search aggregates do not identify actual "
            "questions or establish prevalence. Validate with voluntary, non-identifying feedback."
        ),
    })
    return result
