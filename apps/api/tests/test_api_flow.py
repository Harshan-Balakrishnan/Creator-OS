import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import content as content_module
from app.ai_provider import AIGenerationResult, GeneratedDraft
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
                "default_language": "en",
                "timezone": "Asia/Colombo",
            },
        )
        assert workspace_response.status_code == 201
        workspace_id = workspace_response.json()["workspace"]["id"]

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
            "preferred_languages": ["en", "si", "ta"],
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
                "language": "en",
            },
        )
        assert brief_response.status_code == 201
        assert brief_response.json()["brief"]["status"] == "draft"
        brief_id = brief_response.json()["brief"]["id"]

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
        monkeypatch.setattr(content_module.settings, "ai_daily_generation_limit", 1)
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
        assert len(brief_list_response.json()["briefs"]) == 1
        assert brief_list_response.json()["briefs"][0]["topic"] == "A new product launch for our community"

        watch_save = client.put(
            "/api/v1/intelligence/settings",
            headers={"X-CSRF-Token": client.cookies.get("creator_os_csrf", "")},
            json={
                "workspace_id": workspace_id,
                "enabled": True,
                "topics": ["Artificial intelligence", "Small business"],
                "regions": ["global", "Sri Lanka"],
                "languages": ["en", "si"],
                "cadence_minutes": 360,
                "autonomy_mode": "research",
                "max_items_per_day": 30,
            },
        )
        assert watch_save.status_code == 200, watch_save.text
        assert watch_save.json()["settings"]["enabled"] is True
        assert watch_save.json()["settings"]["autonomy_mode"] == "research"

        watch_read = client.get(f"/api/v1/intelligence/settings?workspace_id={workspace_id}")
        assert watch_read.status_code == 200
        assert watch_read.json()["settings"]["topics"] == ["Artificial intelligence", "Small business"]

        watch_items = client.get(f"/api/v1/intelligence/items?workspace_id={workspace_id}")
        assert watch_items.status_code == 200
        assert watch_items.json()["items"] == []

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
