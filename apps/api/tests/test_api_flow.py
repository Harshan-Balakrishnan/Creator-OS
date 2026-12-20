import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import content as content_module
from app import ideas as ideas_module
from app.ai_provider import AIGenerationResult, GeneratedDraft
from app.idea_provider import AIIdeaGenerationResult, CreatorIdea, GeneratedIdeas
from app.main import app

RUN_API_INTEGRATION = os.getenv("RUN_API_INTEGRATION") == "1"
pytestmark = pytest.mark.skipif(
    not RUN_API_INTEGRATION,
    reason="Set RUN_API_INTEGRATION=1 with PostgreSQL and Redis services to run API flow tests.",
)


def test_register_workspace_create_brief_and_logout(monkeypatch: pytest.MonkeyPatch) -> None:
    email = f"creator-{uuid4().hex}@example.com"
    password = "Test-strong-password-2026!"

    with TestClient(app, base_url="http://localhost:8000") as client:
        csrf_response = client.get("/api/v1/auth/csrf")
        assert csrf_response.status_code == 200
        csrf_token = csrf_response.json()["csrf_token"]

        registration_payload = {
            "email": email,
            "display_name": "Test Creator",
            "password": password,
        }
        rejected_csrf = client.post(
            "/api/v1/auth/register",
            headers={"X-CSRF-Token": "not-the-csrf-token"},
            json=registration_payload,
        )
        assert rejected_csrf.status_code == 403

        register_response = client.post(
            "/api/v1/auth/register",
            headers={"X-CSRF-Token": csrf_token},
            json=registration_payload,
        )
        assert register_response.status_code == 201, register_response.text
        assert register_response.json()["user"]["email"] == email

        me_response = client.get("/api/v1/auth/me")
        assert me_response.status_code == 200

        workspace_response = client.post(
            "/api/v1/workspaces",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={
                "name": "Test Creator Space",
                "organisation_type": "individual",
                "default_language": "es",
                "timezone": "Asia/Colombo",
            },
        )
        assert workspace_response.status_code == 201
        workspace_id = workspace_response.json()["workspace"]["id"]
        assert workspace_response.json()["workspace"]["default_language"] == "es"

        brand_payload = {
            "brand_name": "Test Creator Studio",
            "description": "A friendly local creative business.",
            "tone_of_voice": {
                "personality": "Warm, clear and helpful",
                "avoid": "Pressure tactics and exaggerated claims",
            },
            "visual_identity": {
                "palette": "Forest green and warm cream",
            },
            "preferred_languages": ["en", "si", "ta", "es"],
            "audience_regions": ["Sri Lanka", "South Asia"],
            "niche": "Practical small-business education",
            "target_audience": "First-time Sri Lankan business owners",
            "creator_goals": ["education", "community"],
            "preferred_platforms": ["facebook", "instagram"],
            "content_pillars": ["business basics", "customer service"],
            "preferred_formats": ["carousel", "reel", "text_post"],
            "avoid_topics": ["political persuasion"],
        }
        brand_save = client.put(
            f"/api/v1/workspaces/{workspace_id}/brand-profile",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json=brand_payload,
        )
        assert brand_save.status_code == 200, brand_save.text
        assert brand_save.json()["profile"]["brand_name"] == "Test Creator Studio"

        invalid_brand = client.put(
            f"/api/v1/workspaces/{workspace_id}/brand-profile",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={**brand_payload, "preferred_languages": ["en", "en"]},
        )
        assert invalid_brand.status_code == 422

        brand_read = client.get(f"/api/v1/workspaces/{workspace_id}/brand-profile")
        assert brand_read.status_code == 200
        assert brand_read.json()["profile"]["tone_of_voice"]["personality"] == "Warm, clear and helpful"

        updated_brand_payload = {
            **brand_payload,
            "brand_name": "Updated Creator Studio",
        }
        brand_update = client.put(
            f"/api/v1/workspaces/{workspace_id}/brand-profile",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json=updated_brand_payload,
        )
        assert brand_update.status_code == 200, brand_update.text
        assert brand_update.json()["profile"]["brand_name"] == "Updated Creator Studio"
        assert brand_update.json()["profile"]["niche"] == "Practical small-business education"
        assert brand_update.json()["profile"]["preferred_platforms"] == ["facebook", "instagram"]
        assert brand_update.json()["profile"]["preferred_languages"] == ["en", "si", "ta", "es"]
        assert brand_update.json()["profile"]["audience_regions"] == ["Sri Lanka", "South Asia"]

        missing_idea_consent = client.post(
            "/api/v1/ideas/generate",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"workspace_id": workspace_id, "consent": False, "count": 5},
        )
        assert missing_idea_consent.status_code == 422

        async def fake_generate_creator_ideas(**kwargs):
            assert kwargs["profile"]["creator_reported_questions"] == [{"ref": 1, "question": "What should I prepare before opening?"}]
            assert kwargs["profile"]["niche"] == "Practical small-business education"
            assert kwargs["profile"]["target_audience"] == "First-time Sri Lankan business owners"
            return AIIdeaGenerationResult(
                ideas=GeneratedIdeas(ideas=[
                    CreatorIdea(
                        title="A first-time business owner's opening checklist",
                        concept="Create a simple checklist that helps a first-time owner prepare before opening a small business.",
                        why_it_fits="The creator teaches practical business basics to a beginner audience.",
                        audience_value="The audience gets a short sequence they can save and use.",
                        audience_problem="First-time owners are unsure what to prepare.",
                        audience_plan={
                          "need": "practical_action",
                          "question": "What should I prepare before opening?",
                          "desired_outcome": "Identify useful preparation steps.",
                          "respectful_approach": "Offer a practical checklist without pressure.",
                          "validation_question": "Which checklist topic would be most useful?",
                          "reported_question_refs": [
                            1
                          ]
                        },
                        gap_plan={"relation": "insufficient_history", "history_refs": [], "pillar_ref": "p1", "difference": "A practical first opening checklist for beginners."},
                        unique_angle="A simple local-first checklist with a clear sequence.",
                        practical_takeaway="A checklist the audience can save and complete.",
                        opportunity_type="evergreen",
                        risks_and_caveats="Licensing rules vary by location; check official requirements.",
                        regional_relevance="Use Sri Lankan examples for the selected audience.",
                        perspective_tags=["audience", "creator_fit", "geography"],
                        content_effort="low",
                        content_format="carousel",
                        target_platform="facebook",
                        language="es",
                        hook="Opening your first business? Check these five things first.",
                        timing_reason="Evergreen educational idea based on the saved profile.",
                        source_refs=["not-a-real-evidence-id"],
                        relevance_score=94,
                        freshness_score=62,
                        confidence_score=91,
                        audience_value_score=88,
                        originality_score=80,
                    )
                ]),
                response_id="resp_test_creator_ideas",
                model=kwargs["model"],
                input_tokens=350,
                output_tokens=480,
            )

        monkeypatch.setattr(ideas_module.settings, "openai_api_key", SecretStr("test-key"))
        monkeypatch.setattr(ideas_module.settings, "ai_daily_generation_limit", 2)
        monkeypatch.setattr(content_module.settings, "ai_daily_generation_limit", 2)
        monkeypatch.setattr(ideas_module, "generate_creator_ideas", fake_generate_creator_ideas)

        idea_generation = client.post(
            "/api/v1/ideas/generate",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"workspace_id": workspace_id, "consent": True, "count": 5,
                  "reported_questions": ["What should I prepare before opening?"]},
        )
        assert idea_generation.status_code == 201, idea_generation.text
        assert len(idea_generation.json()["ideas"]) == 1
        assert idea_generation.json()["ideas"][0]["target_platform"] == "facebook"
        assert idea_generation.json()["ideas"][0]["language"] == "es"
        assert idea_generation.json()["ideas"][0]["priority_score"] > 0
        assessment = idea_generation.json()["ideas"][0]["opportunity_assessment"]
        assert assessment["version"] == "opportunity-v2"
        assert assessment["source_reliability"]["consistent_records"] == 0
        assert assessment["source_reliability"]["claim_verification"] == "not_performed"
        assert assessment["evidence_kinds"] == []
        assert assessment["claim_verification"] == "not_performed"
        assert assessment["components"]["originality"] == 80
        gap = idea_generation.json()["ideas"][0]["content_gap_assessment"]
        assert gap["global_originality"] == "not_verified"
        assert gap["pillar"] == "business basics"
        assert gap["adjusted_originality"] == 80
        assert idea_generation.json()["ideas"][0]["source_refs"] == []
        assert idea_generation.json()["ideas"][0]["evidence_status"] == "limited"
        assert idea_generation.json()["ideas"][0]["audience_problem"]
        assert idea_generation.json()["ideas"][0]["perspective_tags"] == ["audience", "creator_fit", "geography"]
        audience = idea_generation.json()["ideas"][0]["audience_assessment"]
        assert audience["basis"] == "creator_reported_question_hypothesis"
        assert audience["reported_questions_referenced"] == 1
        assert audience["audience_demand"] == "not_measured"
        assert audience["psychological_traits"] == "not_assessed"
        creator_idea_id = idea_generation.json()["ideas"][0]["id"]

        idea_list = client.get(f"/api/v1/ideas?workspace_id={workspace_id}")
        assert idea_list.status_code == 200
        assert len(idea_list.json()["ideas"]) == 1
        assert idea_list.json()["ideas"][0]["workflow_state"] == "suggested"
        assert idea_list.json()["ideas"][0]["sources"] == []
        assert idea_list.json()["ideas"][0]["opportunity_assessment"] == assessment
        assert idea_list.json()["ideas"][0]["audience_assessment"] == audience
        assert idea_list.json()["ideas"][0]["content_gap_assessment"] == gap

        save_idea = client.patch(
            f"/api/v1/ideas/{creator_idea_id}?workspace_id={workspace_id}&state=saved",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert save_idea.status_code == 200
        assert save_idea.json()["workflow_state"] == "saved"

        convert_idea = client.post(
            f"/api/v1/ideas/{creator_idea_id}/convert?workspace_id={workspace_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert convert_idea.status_code == 201, convert_idea.text
        converted_brief_id = convert_idea.json()["brief"]["id"]
        assert convert_idea.json()["brief"]["target_platform"] == "facebook"

        duplicate_conversion = client.post(
            f"/api/v1/ideas/{creator_idea_id}/convert?workspace_id={workspace_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert duplicate_conversion.status_code == 409

        workspaces_response = client.get("/api/v1/workspaces")
        assert workspaces_response.status_code == 200
        assert len(workspaces_response.json()["workspaces"]) == 1

        brief_response = client.post(
            "/api/v1/content/briefs",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={
                "workspace_id": workspace_id,
                "objective": "Prepare an engaging Facebook post",
                "topic": "A new product launch for our community",
                "content_format": "text_post",
                "target_platform": "facebook",
                "language": "es",
            },
        )
        assert brief_response.status_code == 201
        assert brief_response.json()["brief"]["status"] == "draft"
        assert brief_response.json()["brief"]["language"] == "es"
        brief_id = brief_response.json()["brief"]["id"]

        planned_date = "2026-12-18"
        plan_response = client.patch(
            f"/api/v1/editorial/calendar/briefs/{brief_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={
                "workspace_id": workspace_id,
                "planned_date": planned_date,
                "planning_status": "planned",
                "planning_notes": "Prepare the launch draft and review the visuals.",
            },
        )
        assert plan_response.status_code == 200, plan_response.text
        assert plan_response.json()["item"]["planned_date"] == planned_date
        assert plan_response.json()["item"]["planning_status"] == "planned"

        calendar_response = client.get(
            f"/api/v1/editorial/calendar?workspace_id={workspace_id}&start_date=2026-12-15&end_date=2026-12-31"
        )
        assert calendar_response.status_code == 200
        assert any(item["id"] == brief_id for item in calendar_response.json()["items"])
        assert "not publishing approval" in calendar_response.json()["publishing_note"]

        async def fake_generate_content_draft(**kwargs):
            return AIGenerationResult(
                draft=GeneratedDraft(
                    title="A thoughtful community launch",
                    hook="Something useful is coming to our community.",
                    caption="We are preparing something new for our community.",
                    body="More details will be shared soon.",
                    call_to_action="Follow this page for the announcement.",
                    hashtags=["#Community"],
                    script="",
                    carousel_slides=[],
                    alternative_hooks=["A new chapter is nearly here."],
                    fact_check_notes=[],
                    creative_direction="Warm and authentic product photography.",
                ),
                response_id="resp_test_creator_os",
                model=kwargs["model"],
                input_tokens=120,
                output_tokens=240,
            )

        monkeypatch.setattr(content_module.settings, "openai_api_key", SecretStr("test-key"))
        monkeypatch.setattr(content_module.settings, "ai_daily_generation_limit", 2)
        monkeypatch.setattr(content_module, "generate_content_draft", fake_generate_content_draft)

        missing_consent = client.post(
            f"/api/v1/content/briefs/{brief_id}/generate",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"consent": False},
        )
        assert missing_consent.status_code == 422

        generation_response = client.post(
            f"/api/v1/content/briefs/{brief_id}/generate",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"consent": True},
        )
        assert generation_response.status_code == 201, generation_response.text
        assert generation_response.json()["item"]["status"] == "draft"
        assert generation_response.json()["usage"]["requests_remaining_today"] == 0

        generated_items = client.get(
            f"/api/v1/content/items?workspace_id={workspace_id}"
        )
        assert generated_items.status_code == 200
        assert len(generated_items.json()["items"]) == 1
        assert generated_items.json()["items"][0]["caption"] == (
            "We are preparing something new for our community."
        )
        assert generated_items.json()["items"][0]["metadata"]["generation"]["provider"] == "openai"
        assert generated_items.json()["items"][0]["metadata"]["generation"]["consent_recorded_at"]
        content_item_id = generated_items.json()["items"][0]["id"]

        quality_response = client.post(
            f"/api/v1/editorial/content/{content_item_id}/assess?workspace_id={workspace_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert quality_response.status_code == 200, quality_response.text
        assert quality_response.json()["version_number"] == 1
        assert quality_response.json()["human_review_required"] is True
        assert quality_response.json()["factual_accuracy"] == "not_verified"
        assert quality_response.json()["result"] == "needs_review"

        edit_response = client.patch(
            f"/api/v1/content/items/{content_item_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={
                "title": "A carefully edited community launch",
                "caption": "Our edited caption is clearer and more useful.",
            },
        )
        assert edit_response.status_code == 200, edit_response.text
        assert edit_response.json()["version"]["version_number"] == 2

        second_quality = client.post(
            f"/api/v1/editorial/content/{content_item_id}/assess?workspace_id={workspace_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert second_quality.status_code == 200
        assert second_quality.json()["version_number"] == 2

        quality_history = client.get(
            f"/api/v1/editorial/content/{content_item_id}/assessments?workspace_id={workspace_id}"
        )
        assert quality_history.status_code == 200
        assert [item["version_number"] for item in quality_history.json()["assessments"]] == [2, 1]

        version_response = client.get(
            f"/api/v1/content/items/{content_item_id}/versions"
        )
        assert version_response.status_code == 200
        assert [version["version_number"] for version in version_response.json()["versions"]] == [2, 1]
        assert version_response.json()["versions"][0]["caption"] == (
            "Our edited caption is clearer and more useful."
        )
        assert version_response.json()["versions"][1]["caption"] == (
            "We are preparing something new for our community."
        )

        empty_edit = client.patch(
            f"/api/v1/content/items/{content_item_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={},
        )
        assert empty_edit.status_code == 422

        null_edit = client.patch(
            f"/api/v1/content/items/{content_item_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"caption": None},
        )
        assert null_edit.status_code == 422

        invalid_hashtags = client.patch(
            f"/api/v1/content/items/{content_item_id}",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"hashtags": ["#Creator", "#creator"]},
        )
        assert invalid_hashtags.status_code == 422

        quota_response = client.post(
            f"/api/v1/content/briefs/{brief_id}/generate",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={"consent": True},
        )
        assert quota_response.status_code == 429

        brief_list_response = client.get(
            f"/api/v1/content/briefs?workspace_id={workspace_id}"
        )
        assert brief_list_response.status_code == 200
        assert len(brief_list_response.json()["briefs"]) == 2
        assert any(brief["id"] == converted_brief_id for brief in brief_list_response.json()["briefs"])
        assert any(brief["topic"] == "A new product launch for our community" for brief in brief_list_response.json()["briefs"])

        watch_save = client.put(
            "/api/v1/intelligence/settings",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={
                "workspace_id": workspace_id,
                "enabled": True,
                "topics": ["Artificial intelligence", "Small business"],
                "regions": ["global", "Sri Lanka"],
                "languages": ["en", "si", "ta", "hi", "ar", "fr"],
                "cadence_minutes": 360,
                "autonomy_mode": "research",
                "max_items_per_day": 30,
            },
        )
        assert watch_save.status_code == 200, watch_save.text
        assert watch_save.json()["settings"]["enabled"] is True
        assert watch_save.json()["settings"]["autonomy_mode"] == "research"
        assert watch_save.json()["settings"]["languages"] == ["en", "si", "ta", "hi", "ar", "fr"]

        watch_read = client.get(f"/api/v1/intelligence/settings?workspace_id={workspace_id}")
        assert watch_read.status_code == 200
        assert watch_read.json()["settings"]["topics"] == ["Artificial intelligence", "Small business"]

        watch_items = client.get(f"/api/v1/intelligence/items?workspace_id={workspace_id}")
        assert watch_items.status_code == 200
        assert watch_items.json()["items"] == []

        watch_coverage = client.get(f"/api/v1/intelligence/coverage?workspace_id={workspace_id}")
        assert watch_coverage.status_code == 200
        assert watch_coverage.json()["total_records"] == 0
        assert watch_coverage.json()["country_coverage"] == []
        assert watch_coverage.json()["market_coverage_window_days"] == 30
        scope = watch_coverage.json()["research_scope_coverage"]
        assert scope["markets"][0]["status"] == "global_scope"
        assert scope["markets"][1]["status"] == "no_matching_metadata"
        assert len(scope["languages"]) == 6
        assert "not proof of exhaustive worldwide coverage" in watch_coverage.json()["coverage_note"]

        logout_response = client.post(
            "/api/v1/auth/logout",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert logout_response.status_code == 200
        assert logout_response.json()["success"] is True
        assert client.get("/api/v1/auth/me").status_code == 401

        login_csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
        login_response = client.post(
            "/api/v1/auth/login",
            headers={"X-CSRF-Token": login_csrf},
            json={"email": email, "password": password},
        )
        assert login_response.status_code == 200, login_response.text
        assert client.get("/api/v1/auth/me").status_code == 200

        second_logout = client.post(
            "/api/v1/auth/logout",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
        )
        assert second_logout.status_code == 200
        assert client.get("/api/v1/auth/me").status_code == 401

        second_email = f"another-creator-{uuid4().hex}@example.com"
        second_csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
        second_registration = client.post(
            "/api/v1/auth/register",
            headers={"X-CSRF-Token": second_csrf},
            json={
                "email": second_email,
                "display_name": "Another Creator",
                "password": password,
            },
        )
        assert second_registration.status_code == 201, second_registration.text

        foreign_brand = client.get(f"/api/v1/workspaces/{workspace_id}/brand-profile")
        assert foreign_brand.status_code == 404
        foreign_briefs = client.get(
            f"/api/v1/content/briefs?workspace_id={workspace_id}"
        )
        assert foreign_briefs.status_code == 200
        assert foreign_briefs.json()["briefs"] == []
        foreign_ideas = client.get(f"/api/v1/ideas?workspace_id={workspace_id}")
        assert foreign_ideas.status_code == 200
        assert foreign_ideas.json()["ideas"] == []
