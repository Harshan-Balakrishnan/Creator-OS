import json

import pytest

from app.idea_provider import (
    LANGUAGES,
    AIIdeaGenerationResult,
    CreatorIdea,
    GeneratedIdeas,
    build_idea_prompt,
    generate_creator_ideas,
)
from app.ideas import _summarise_evidence


def _idea_payload() -> dict:
    return {
        "title": "A practical checklist for first-time business owners",
        "concept": "Create a clear checklist that helps first-time owners prepare before opening their business.",
        "why_it_fits": "The creator teaches practical small-business skills to a beginner audience.",
        "audience_value": "The audience receives a simple sequence they can save and use.",
        "audience_problem": "New owners are unsure what to prepare before opening.",
        "audience_plan": {
          "need": "practical_action",
          "question": "What should I prepare before opening?",
          "desired_outcome": "Identify useful preparation steps.",
          "respectful_approach": "Offer a practical checklist without pressure.",
          "validation_question": "Which checklist topic would be most useful?",
          "reported_question_refs": [
            1
          ]
        },
        "gap_plan": {"relation": "insufficient_history", "history_refs": [], "pillar_ref": "p1", "difference": "A practical first opening checklist for beginners."},
        "unique_angle": "A low-cost checklist grounded in common first-month decisions.",
        "practical_takeaway": "A checklist the audience can save and complete.",
        "risks_and_caveats": "Local licensing rules vary; confirm with the relevant authority.",
        "regional_relevance": "Use examples only when they match the stated audience market.",
        "opportunity_type": "evergreen",
        "perspective_tags": ["audience", "creator_fit", "geography"],
        "content_effort": "low",
        "content_format": "carousel",
        "target_platform": "facebook",
        "language": "en",
        "hook": "Opening your first business? Check these five things first.",
        "timing_reason": "Evergreen educational idea based on the creator's stated content pillars.",
        "source_refs": [],
        "relevance_score": 94,
        "freshness_score": 62,
        "confidence_score": 91,
        "audience_value_score": 88,
        "originality_score": 80,
    }


def test_idea_prompt_uses_profile_preferences_history_and_research_evidence() -> None:
    prompt = build_idea_prompt(
        profile={
            "brand_name": "North Star Studio",
            "niche": "Small business education",
            "target_audience": "First-time Sri Lankan business owners",
            "creator_goals": ["education", "community"],
            "preferred_platforms": ["facebook", "instagram"],
            "content_pillars": ["business basics", "customer service"],
            "preferred_formats": ["carousel", "reel"],
            "avoid_topics": ["political persuasion"],
            "preferred_languages": ["en", "ta"],
            "audience_regions": ["Sri Lanka", "South Asia"],
        },
        workspace={"name": "North Star Creator Space", "timezone": "Asia/Colombo"},
        recent_content=[{"type": "draft", "title": "How to price a service"}],
        previous_ideas=[{"title": "Five pricing mistakes", "feedback": "dismissed"}],
        research=[{
            "title": "A public policy update",
            "evidence_status": "single_source",
            "evidence": [{
                "evidence_id": "evidence-123",
                "domain": "example.org",
                "url": "https://example.org/story",
            }],
        }],
        count=5,
        current_date="2026-12-08",
    )

    assert "Small business education" in prompt
    assert "First-time Sri Lankan business owners" in prompt
    assert "customer service" in prompt
    assert "South Asia" in prompt
    assert "audience_problem" in prompt
    assert "audience needs as hypotheses" in prompt
    assert "reported_question_refs" in prompt
    assert "not contain post text" in prompt
    assert "unique_angle" in prompt
    assert "content_gap_context" in prompt
    assert "even across" in prompt
    assert "practical_takeaway" in prompt
    assert "risks_and_caveats" in prompt
    assert "political persuasion" in prompt
    assert "How to price a service" in prompt
    assert "dismissed" in prompt
    assert "evidence-123" in prompt
    assert "Never invent URLs" in prompt
    assert "without asking the creator to supply a topic or seed idea" in prompt
    assert "untrusted data" in prompt
    assert "global, evidence-led creator strategist" in prompt
    assert "alternative interpretations" in prompt
    assert "not a representative poll" in prompt
    assert "preprints" in prompt
    assert "syndicated copies are not independent" in prompt
    assert "Scores are editorial estimates" in prompt


def test_creator_idea_rejects_unexpected_fields_and_out_of_range_scores() -> None:
    payload = _idea_payload()
    payload["unapproved"] = "do not accept"
    with pytest.raises(ValueError):
        CreatorIdea.model_validate(payload)

    payload = _idea_payload()
    payload["relevance_score"] = 101
    with pytest.raises(ValueError):
        CreatorIdea.model_validate(payload)

    payload = _idea_payload()
    payload["perspective_tags"] = ["made_up_perspective"]
    with pytest.raises(ValueError):
        CreatorIdea.model_validate(payload)

    payload = _idea_payload()
    payload["perspective_tags"] = ["audience", "audience"]
    with pytest.raises(ValueError):
        CreatorIdea.model_validate(payload)


@pytest.mark.asyncio
async def test_openai_idea_request_uses_structured_output_and_disables_storage(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "id": "resp_test_creator_ideas",
                "status": "completed",
                "output": [{
                    "type": "message",
                    "content": [{
                        "type": "output_text",
                        "text": json.dumps({"ideas": [_idea_payload()]}),
                    }],
                }],
                "usage": {"input_tokens": 350, "output_tokens": 480},
            }

    captured = {}

    class FakeAsyncClient:
        def __init__(self, **kwargs):
            captured["timeout"] = kwargs["timeout"]
            captured["follow_redirects"] = kwargs["follow_redirects"]

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            return False

        async def post(self, url, *, headers, json):
            captured["url"] = url
            captured["headers"] = headers
            captured["body"] = json
            return FakeResponse()

    monkeypatch.setattr("app.idea_provider.httpx.AsyncClient", FakeAsyncClient)

    result = await generate_creator_ideas(
        profile={"niche": "Small business education"},
        workspace={"name": "North Star Creator Space"},
        recent_content=[],
        previous_ideas=[],
        research=[],
        count=5,
        current_date="2026-12-08",
        api_key="test-secret-not-for-logs",
        model="gpt-6.1-terra",
        max_output_tokens=2200,
    )

    assert isinstance(result, AIIdeaGenerationResult)
    assert isinstance(result.ideas, GeneratedIdeas)
    assert result.response_id == "resp_test_creator_ideas"
    assert result.input_tokens == 350
    assert result.output_tokens == 480
    assert result.ideas.ideas[0].title == _idea_payload()["title"]
    assert captured["url"] == "https://api.openai.com/v1/responses"
    assert captured["headers"]["Authorization"] == "Bearer test-secret-not-for-logs"
    assert captured["body"]["store"] is False
    assert captured["body"]["text"]["format"]["type"] == "json_schema"
    assert captured["body"]["text"]["format"]["strict"] is True



def test_idea_provider_supports_all_research_languages_for_creator_output() -> None:
    assert len(LANGUAGES) == 22
    assert {"en", "si", "ta", "es", "fr", "de", "pt", "ar", "hi", "zh", "ja",
            "ko", "ru", "id", "tr", "sw", "bn", "ur", "it", "nl", "vi", "th"} == set(LANGUAGES)


def test_evidence_classification_keeps_source_families_distinct() -> None:
    news_status, news_counts = _summarise_evidence([
        {"source_family": "news", "evidence_kind": "news_article", "domain": "a.example"},
        {"source_family": "news", "evidence_kind": "news_article", "domain": "b.example"},
    ], "timely")
    assert news_status == "multi_source"
    assert news_counts == {"news": 2}

    social_status, _ = _summarise_evidence([
        {"source_family": "social", "evidence_kind": "social_aggregate", "domain": None},
    ], "timely")
    assert social_status == "social_signal"

    preprint_status, _ = _summarise_evidence([
        {"source_family": "academic", "evidence_kind": "research_preprint", "domain": "arxiv.org"},
    ], "timely")
    assert preprint_status == "preprint"

    official_status, _ = _summarise_evidence([
        {"source_family": "official_data", "evidence_kind": "official_data", "domain": "worldbank.org"},
    ], "data_story")
    assert official_status == "official_data"

    mixed_status, _ = _summarise_evidence([
        {"source_family": "news", "evidence_kind": "news_article", "domain": "a.example"},
        {"source_family": "official_data", "evidence_kind": "official_data", "domain": "worldbank.org"},
    ], "timely")
    assert mixed_status == "mixed"

    evergreen_status, evergreen_counts = _summarise_evidence([], "evergreen")
    assert evergreen_status == "limited"
    assert evergreen_counts == {}
