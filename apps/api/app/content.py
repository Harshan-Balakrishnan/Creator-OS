import json
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import text

from app.ai_provider import (
    PROMPT_VERSION,
    AIProviderError,
    generate_content_draft,
)
from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.config import get_settings
from app.db import engine, set_user_context
from app.languages import LanguageCode
from app.rate_limit import enforce_rate_limit

router = APIRouter(prefix="/api/v1/content", tags=["content"])
settings = get_settings()


class CreateBriefRequest(BaseModel):
    workspace_id: UUID
    objective: str = Field(min_length=3, max_length=500)
    topic: str = Field(min_length=3, max_length=2000)
    content_format: Literal["text_post", "image_post", "carousel", "video", "reel", "story", "article", "other"] = "text_post"
    target_platform: Literal["facebook", "instagram", "youtube", "tiktok", "linkedin", "x"] = "facebook"
    language: LanguageCode = "en"


class GenerateDraftRequest(BaseModel):
    consent: Literal[True]


class UpdateDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=2, max_length=160)
    hook: str | None = Field(default=None, max_length=300)
    caption: str | None = Field(default=None, max_length=4000)
    body: str | None = Field(default=None, max_length=8000)
    call_to_action: str | None = Field(default=None, max_length=600)
    hashtags: list[str] | None = Field(default=None, max_length=15)
    script: str | None = Field(default=None, max_length=8000)

    @field_validator("hashtags")
    @classmethod
    def validate_hashtags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        normalized = [tag.strip() for tag in value]
        if any(not tag or len(tag) > 80 for tag in normalized):
            raise ValueError("Each hashtag must contain 1–80 characters.")
        if len({tag.casefold() for tag in normalized}) != len(normalized):
            raise ValueError("Hashtags must not contain duplicates.")
        return normalized

    @model_validator(mode="after")
    def reject_explicit_nulls(self):
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")
        return self


def _brief_payload(row) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "objective": row["objective"],
        "topic": row["topic"],
        "content_format": row["content_format"],
        "target_platform": row["target_platform"],
        "language": row["language"],
        "status": row["status"],
        "created_at": row["created_at"].isoformat(),
    }


def _content_item_payload(row) -> dict[str, Any]:
    metadata = row["metadata"] or {}
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "content_type": row["content_type"],
        "status": row["status"],
        "version_id": str(row["version_id"]),
        "version_number": row["version_number"],
        "language": row["language"],
        "target_platform": row["target_platform"],
        "hook": row["hook"] or "",
        "caption": row["caption"] or "",
        "body": row["body"] or "",
        "call_to_action": row["call_to_action"] or "",
        "hashtags": row["hashtags"] or [],
        "script": row["script"] or "",
        "metadata": metadata,
        "created_at": row["created_at"].isoformat(),
    }


async def _mark_generation_failed(workspace_id: UUID, user_id: str) -> None:
    async with engine.begin() as connection:
        await set_user_context(connection, user_id)
        await connection.execute(
            text(
                "UPDATE app.ai_generation_usage_daily "
                "SET failed_requests = failed_requests + 1, updated_at = now() "
                "WHERE workspace_id = :workspace_id "
                "AND usage_date = (timezone('UTC', now()))::date"
            ),
            {"workspace_id": workspace_id},
        )


@router.get("/briefs")
async def list_briefs(
    workspace_id: UUID,
    limit: int = Query(default=25, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "SELECT id, objective, topic, content_format, target_platform, language, status, created_at "
                "FROM app.content_briefs WHERE workspace_id = :workspace_id "
                "ORDER BY created_at DESC, id DESC LIMIT :limit OFFSET :offset"
            ),
            {"workspace_id": workspace_id, "limit": limit, "offset": offset},
        )
        rows = result.mappings().all()

    return {
        "briefs": [_brief_payload(row) for row in rows],
        "limit": limit,
        "offset": offset,
    }


@router.post("/briefs", status_code=status.HTTP_201_CREATED)
async def create_brief(
    payload: CreateBriefRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    brief_id = uuid4()

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "INSERT INTO app.content_briefs "
                "(id, workspace_id, created_by, objective, topic, content_format, target_platform, language) "
                "VALUES (:id, :workspace_id, :created_by, :objective, :topic, :content_format, :target_platform, :language) "
                "RETURNING id, objective, topic, content_format, target_platform, language, status, created_at"
            ),
            {
                "id": brief_id,
                "workspace_id": payload.workspace_id,
                "created_by": user.id,
                "objective": payload.objective,
                "topic": payload.topic,
                "content_format": payload.content_format,
                "target_platform": payload.target_platform,
                "language": payload.language,
            },
        )
        row = result.mappings().one()

    return {
        "brief": {
            "id": str(row["id"]),
            "objective": row["objective"],
            "topic": row["topic"],
            "content_format": row["content_format"],
            "target_platform": row["target_platform"],
            "language": row["language"],
            "status": row["status"],
            "created_at": row["created_at"].isoformat(),
            "message": "Your idea has been saved as a private content brief.",
        }
    }


@router.get("/items")
async def list_content_items(
    workspace_id: UUID,
    limit: int = Query(default=25, ge=1, le=50),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "SELECT ci.id, ci.title, ci.content_type, ci.status, ci.created_at, "
                "cv.id AS version_id, cv.version_number, cv.language, cv.target_platform, "
                "cv.hook, cv.caption, cv.body, cv.call_to_action, cv.hashtags, cv.script, cv.metadata "
                "FROM app.content_items ci "
                "JOIN app.content_versions cv "
                "ON cv.id = ci.current_version_id "
                "AND cv.content_item_id = ci.id "
                "AND cv.workspace_id = ci.workspace_id "
                "WHERE ci.workspace_id = :workspace_id "
                "ORDER BY ci.updated_at DESC, ci.id DESC LIMIT :limit"
            ),
            {"workspace_id": workspace_id, "limit": limit},
        )
        rows = result.mappings().all()

    return {"items": [_content_item_payload(row) for row in rows]}


@router.post("/briefs/{brief_id}/generate", status_code=status.HTTP_201_CREATED)
async def generate_brief_draft(
    brief_id: UUID,
    payload: GenerateDraftRequest,
    request: Request,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    api_key = (
        settings.openai_api_key.get_secret_value().strip()
        if settings.openai_api_key
        else ""
    )
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI drafting is not enabled on this deployment yet.",
        )

    await enforce_rate_limit(
        request,
        "ai_generate_hourly",
        limit=5,
        window_seconds=3600,
        identity=user.id,
    )
    await enforce_rate_limit(
        request,
        "ai_generate_daily",
        limit=settings.ai_user_daily_generation_limit,
        window_seconds=86400,
        identity=user.id,
    )

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        brief_result = await connection.execute(
            text(
                "SELECT id, workspace_id, objective, topic, content_format, target_platform, "
                "language, creative_direction "
                "FROM app.content_briefs WHERE id = :brief_id"
            ),
            {"brief_id": brief_id},
        )
        brief_row = brief_result.mappings().first()
        if brief_row is None:
            raise HTTPException(status_code=404, detail="Content brief not found.")

        workspace_id = brief_row["workspace_id"]
        can_edit = await connection.scalar(
            text("SELECT app.can_edit_workspace(:workspace_id)"),
            {"workspace_id": workspace_id},
        )
        if not can_edit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You need workspace editing permission to generate a draft.",
            )

        profile_result = await connection.execute(
            text(
                "SELECT brand_name, description, tone_of_voice, visual_identity, preferred_languages "
                "FROM app.brand_profiles WHERE workspace_id = :workspace_id"
            ),
            {"workspace_id": workspace_id},
        )
        profile_row = profile_result.mappings().first()

    brief = {
        "id": str(brief_row["id"]),
        "objective": brief_row["objective"],
        "topic": brief_row["topic"],
        "content_format": brief_row["content_format"],
        "target_platform": brief_row["target_platform"],
        "language": brief_row["language"],
        "creative_direction": brief_row["creative_direction"] or {},
    }
    brand_profile = (
        {
            "brand_name": profile_row["brand_name"],
            "description": profile_row["description"],
            "tone_of_voice": profile_row["tone_of_voice"] or {},
            "visual_identity": profile_row["visual_identity"] or {},
            "preferred_languages": profile_row["preferred_languages"] or [],
        }
        if profile_row
        else None
    )

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        reservation = await connection.execute(
            text(
                "INSERT INTO app.ai_generation_usage_daily "
                "(workspace_id, usage_date, request_count) "
                "VALUES (:workspace_id, (timezone('UTC', now()))::date, 1) "
                "ON CONFLICT (workspace_id, usage_date) DO UPDATE SET "
                "request_count = app.ai_generation_usage_daily.request_count + 1, "
                "last_request_at = now(), updated_at = now() "
                "WHERE app.ai_generation_usage_daily.request_count < :daily_limit "
                "RETURNING request_count"
            ),
            {
                "workspace_id": workspace_id,
                "daily_limit": settings.ai_daily_generation_limit,
            },
        )
        requests_used = reservation.scalar_one_or_none()
        if requests_used is None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="This workspace has reached its daily AI draft limit. Please try again after the daily reset.",
            )

    consented_at = datetime.now(UTC).isoformat()
    try:
        generated = await generate_content_draft(
            brief=brief,
            brand_profile=brand_profile,
            api_key=api_key,
            model=settings.openai_model,
            max_output_tokens=settings.ai_max_output_tokens,
        )
    except AIProviderError as exc:
        await _mark_generation_failed(workspace_id, user.id)
        errors = {
            "provider_auth_failed": (503, "The AI provider credentials need to be checked by the administrator."),
            "provider_rate_limited": (503, "The AI provider is temporarily rate-limited. Please try again later."),
            "provider_timeout": (504, "AI drafting took too long. Please try again."),
            "provider_unavailable": (502, "The AI provider is temporarily unavailable."),
            "provider_request_rejected": (502, "The AI provider rejected this draft request."),
            "content_refused": (422, "This request could not be drafted. Please revise the idea and try again."),
            "incomplete_response": (502, "The AI provider returned an incomplete draft. Please try again."),
            "invalid_structured_output": (502, "The AI provider returned a draft in an invalid format."),
            "invalid_provider_response": (502, "The AI provider returned an unreadable response."),
            "empty_response": (502, "The AI provider did not return a draft."),
        }
        code, message = errors.get(exc.code, (502, "AI drafting failed. Please try again."))
        raise HTTPException(status_code=code, detail=message) from exc

    draft = generated.draft
    item_id = uuid4()
    version_id = uuid4()
    generated_at = datetime.now(UTC).isoformat()
    metadata = {
        "generation": {
            "provider": "openai",
            "model": generated.model,
            "prompt_version": PROMPT_VERSION,
            "response_id": generated.response_id,
            "consent_recorded_at": consented_at,
            "consent_notice_version": "openai-draft-v1",
            "generated_at": generated_at,
            "usage": {
                "input_tokens": generated.input_tokens,
                "output_tokens": generated.output_tokens,
            },
        },
        "alternative_hooks": draft.alternative_hooks,
        "carousel_slides": [slide.model_dump() for slide in draft.carousel_slides],
        "fact_check_notes": draft.fact_check_notes,
        "creative_direction": draft.creative_direction,
    }

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await connection.execute(
            text(
                "INSERT INTO app.content_items "
                "(id, workspace_id, brief_id, title, content_type, status, created_by) "
                "VALUES (:id, :workspace_id, :brief_id, :title, :content_type, 'draft', :created_by)"
            ),
            {
                "id": item_id,
                "workspace_id": workspace_id,
                "brief_id": brief_id,
                "title": draft.title,
                "content_type": brief["content_format"],
                "created_by": user.id,
            },
        )
        await connection.execute(
            text(
                "INSERT INTO app.content_versions "
                "(id, workspace_id, content_item_id, version_number, title, language, target_platform, "
                "hook, caption, body, call_to_action, hashtags, script, metadata, created_by) "
                "VALUES (:id, :workspace_id, :content_item_id, 1, :title, :language, :target_platform, "
                ":hook, :caption, :body, :call_to_action, CAST(:hashtags AS JSONB), :script, "
                "CAST(:metadata AS JSONB), :created_by)"
            ),
            {
                "id": version_id,
                "workspace_id": workspace_id,
                "content_item_id": item_id,
                "title": draft.title,
                "language": brief["language"],
                "target_platform": brief["target_platform"],
                "hook": draft.hook,
                "caption": draft.caption,
                "body": draft.body,
                "call_to_action": draft.call_to_action,
                "hashtags": json.dumps(draft.hashtags, ensure_ascii=False),
                "script": draft.script,
                "metadata": json.dumps(metadata, ensure_ascii=False),
                "created_by": user.id,
            },
        )
        await connection.execute(
            text(
                "UPDATE app.content_items SET current_version_id = :version_id, updated_at = now() "
                "WHERE id = :item_id AND workspace_id = :workspace_id"
            ),
            {"version_id": version_id, "item_id": item_id, "workspace_id": workspace_id},
        )
        await connection.execute(
            text(
                "UPDATE app.ai_generation_usage_daily SET "
                "successful_requests = successful_requests + 1, "
                "input_tokens = input_tokens + :input_tokens, "
                "output_tokens = output_tokens + :output_tokens, updated_at = now() "
                "WHERE workspace_id = :workspace_id "
                "AND usage_date = (timezone('UTC', now()))::date"
            ),
            {
                "workspace_id": workspace_id,
                "input_tokens": generated.input_tokens,
                "output_tokens": generated.output_tokens,
            },
        )

    return {
        "item": {
            "id": str(item_id),
            "title": draft.title,
            "content_type": brief["content_format"],
            "status": "draft",
        },
        "version": {"id": str(version_id), "version_number": 1},
        "draft": draft.model_dump(),
        "usage": {
            "model": generated.model,
            "input_tokens": generated.input_tokens,
            "output_tokens": generated.output_tokens,
            "requests_used_today": requests_used,
            "daily_limit": settings.ai_daily_generation_limit,
            "requests_remaining_today": max(
                settings.ai_daily_generation_limit - requests_used,
                0,
            ),
        },
    }


@router.get("/items/{item_id}/versions")
async def list_content_versions(
    item_id: UUID,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "SELECT cv.id, cv.version_number, cv.title, cv.language, cv.target_platform, "
                "cv.hook, cv.caption, cv.body, cv.call_to_action, cv.hashtags, cv.script, "
                "cv.metadata, cv.created_at "
                "FROM app.content_versions cv "
                "JOIN app.content_items ci ON ci.id = cv.content_item_id "
                "AND ci.workspace_id = cv.workspace_id "
                "WHERE ci.id = :item_id "
                "ORDER BY cv.version_number DESC"
            ),
            {"item_id": item_id},
        )
        rows = result.mappings().all()
        if not rows:
            raise HTTPException(status_code=404, detail="Content item not found.")

    return {
        "versions": [
            {
                "id": str(row["id"]),
                "version_number": row["version_number"],
                "title": row["title"] or "",
                "language": row["language"],
                "target_platform": row["target_platform"],
                "hook": row["hook"] or "",
                "caption": row["caption"] or "",
                "body": row["body"] or "",
                "call_to_action": row["call_to_action"] or "",
                "hashtags": row["hashtags"] or [],
                "script": row["script"] or "",
                "metadata": row["metadata"] or {},
                "created_at": row["created_at"].isoformat(),
            }
            for row in rows
        ]
    }


@router.patch("/items/{item_id}")
async def update_content_draft(
    item_id: UUID,
    payload: UpdateDraftRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "SELECT ci.workspace_id, ci.status, cv.id AS version_id, cv.version_number, "
                "cv.title, cv.language, cv.target_platform, cv.hook, cv.caption, cv.body, "
                "cv.call_to_action, cv.hashtags, cv.script, cv.metadata "
                "FROM app.content_items ci "
                "JOIN app.content_versions cv ON cv.id = ci.current_version_id "
                "AND cv.content_item_id = ci.id AND cv.workspace_id = ci.workspace_id "
                "WHERE ci.id = :item_id FOR UPDATE OF ci"
            ),
            {"item_id": item_id},
        )
        current = result.mappings().first()
        if current is None:
            raise HTTPException(status_code=404, detail="Content item not found.")
        if current["status"] != "draft":
            raise HTTPException(
                status_code=409,
                detail="Only private drafts can be edited. Approved or published content is locked.",
            )

        workspace_id = current["workspace_id"]
        can_edit = await connection.scalar(
            text("SELECT app.can_edit_workspace(:workspace_id)"),
            {"workspace_id": workspace_id},
        )
        if not can_edit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You need workspace editing permission to edit this draft.",
            )

        merged = {
            "title": current["title"] or "",
            "hook": current["hook"] or "",
            "caption": current["caption"] or "",
            "body": current["body"] or "",
            "call_to_action": current["call_to_action"] or "",
            "hashtags": current["hashtags"] or [],
            "script": current["script"] or "",
        }
        merged.update(changes)
        version_id = uuid4()
        next_version = current["version_number"] + 1
        metadata = current["metadata"] or {}
        metadata = dict(metadata)
        metadata["revision"] = {
            "type": "user_edit",
            "based_on_version": current["version_number"],
            "saved_at": datetime.now(UTC).isoformat(),
        }

        await connection.execute(
            text(
                "INSERT INTO app.content_versions "
                "(id, workspace_id, content_item_id, version_number, title, language, target_platform, "
                "hook, caption, body, call_to_action, hashtags, script, metadata, created_by) "
                "VALUES (:id, :workspace_id, :item_id, :version_number, :title, :language, :target_platform, "
                ":hook, :caption, :body, :call_to_action, CAST(:hashtags AS JSONB), :script, "
                "CAST(:metadata AS JSONB), :created_by)"
            ),
            {
                "id": version_id,
                "workspace_id": workspace_id,
                "item_id": item_id,
                "version_number": next_version,
                **{key: merged[key] for key in ("title", "hook", "caption", "body", "call_to_action", "script")},
                "language": current["language"],
                "target_platform": current["target_platform"],
                "hashtags": json.dumps(merged["hashtags"], ensure_ascii=False),
                "metadata": json.dumps(metadata, ensure_ascii=False),
                "created_by": user.id,
            },
        )
        await connection.execute(
            text(
                "UPDATE app.content_items SET title = :title, current_version_id = :version_id, updated_at = now() "
                "WHERE id = :item_id AND workspace_id = :workspace_id"
            ),
            {
                "title": merged["title"],
                "version_id": version_id,
                "item_id": item_id,
                "workspace_id": workspace_id,
            },
        )

    return {
        "item": {"id": str(item_id), "title": merged["title"], "status": "draft"},
        "version": {"id": str(version_id), "version_number": next_version},
        "message": "Your edits have been saved as a new version. Previous versions remain available.",
    }
