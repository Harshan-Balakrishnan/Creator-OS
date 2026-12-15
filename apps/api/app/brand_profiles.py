import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text

from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.db import engine, set_user_context
from app.languages import LanguageCode

router = APIRouter(prefix="/api/v1/workspaces", tags=["brand memory"])


class BrandProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brand_name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    tone_of_voice: dict[str, str] = Field(default_factory=dict)
    visual_identity: dict[str, str] = Field(default_factory=dict)
    preferred_languages: list[LanguageCode] = Field(
        default_factory=lambda: ["en"], min_length=1, max_length=12
    )
    audience_regions: list[str] = Field(default_factory=list, max_length=8)

    niche: str = Field(default="", max_length=300)
    target_audience: str = Field(default="", max_length=1200)
    creator_goals: list[str] = Field(default_factory=list, max_length=8)
    preferred_platforms: list[Literal["facebook", "instagram", "youtube", "tiktok", "linkedin", "x"]] = Field(
        default_factory=lambda: ["facebook"], min_length=1, max_length=6
    )
    content_pillars: list[str] = Field(default_factory=list, max_length=8)
    preferred_formats: list[Literal["text_post", "image_post", "carousel", "video", "reel", "story", "article", "other"]] = Field(
        default_factory=lambda: ["carousel", "reel", "text_post"], min_length=1, max_length=8
    )
    avoid_topics: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("tone_of_voice", "visual_identity")
    @classmethod
    def validate_profile_metadata(cls, value: dict[str, str]) -> dict[str, str]:
        if len(value) > 12:
            raise ValueError("Use no more than 12 profile guidance entries.")
        for key, item in value.items():
            if not key.strip() or len(key) > 40 or len(item) > 500:
                raise ValueError("Profile guidance keys must be 1–40 characters and values at most 500 characters.")
        return value

    @field_validator("preferred_languages")
    @classmethod
    def unique_languages(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Preferred languages must not contain duplicates.")
        return value

    @field_validator("audience_regions")
    @classmethod
    def clean_audience_regions(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value if item.strip()]
        if any(len(item) > 80 for item in cleaned):
            raise ValueError("Audience regions must be at most 80 characters.")
        if len({item.casefold() for item in cleaned}) != len(cleaned):
            raise ValueError("Audience regions must be unique.")
        return cleaned

    @field_validator("niche", "target_audience")
    @classmethod
    def clean_profile_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("creator_goals", "content_pillars", "avoid_topics")
    @classmethod
    def clean_profile_lists(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value if item.strip()]
        if any(len(item) > 160 for item in cleaned):
            raise ValueError("Profile preference entries must be at most 160 characters.")
        if len({item.casefold() for item in cleaned}) != len(cleaned):
            raise ValueError("Profile preference entries must be unique.")
        return cleaned

    @field_validator("preferred_platforms", "preferred_formats")
    @classmethod
    def unique_preference_options(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Preferred options must not contain duplicates.")
        return value


def _profile_payload(row) -> dict:
    return {
        "id": str(row["id"]),
        "brand_name": row["brand_name"],
        "description": row["description"],
        "tone_of_voice": row["tone_of_voice"],
        "visual_identity": row["visual_identity"],
        "preferred_languages": row["preferred_languages"],
        "audience_regions": row["audience_regions"],
        "niche": row["niche"],
        "target_audience": row["target_audience"],
        "creator_goals": row["creator_goals"],
        "preferred_platforms": row["preferred_platforms"],
        "content_pillars": row["content_pillars"],
        "preferred_formats": row["preferred_formats"],
        "avoid_topics": row["avoid_topics"],
        "created_at": row["created_at"].isoformat(),
        "updated_at": row["updated_at"].isoformat(),
    }


async def _require_workspace_access(connection, workspace_id: UUID) -> None:
    result = await connection.execute(
        text("SELECT id FROM app.workspaces WHERE id = :workspace_id"),
        {"workspace_id": workspace_id},
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")


@router.get("/{workspace_id}/brand-profile")
async def get_brand_profile(
    workspace_id: UUID,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _require_workspace_access(connection, workspace_id)
        result = await connection.execute(
            text(
                "SELECT id, brand_name, description, tone_of_voice, visual_identity, "
                "preferred_languages, audience_regions, niche, target_audience, creator_goals, preferred_platforms, "
                "content_pillars, preferred_formats, avoid_topics, created_at, updated_at "
                "FROM app.brand_profiles WHERE workspace_id = :workspace_id"
            ),
            {"workspace_id": workspace_id},
        )
        row = result.mappings().first()

    return {"profile": _profile_payload(row) if row else None}


@router.put("/{workspace_id}/brand-profile")
async def save_brand_profile(
    workspace_id: UUID,
    payload: BrandProfileRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _require_workspace_access(connection, workspace_id)
        result = await connection.execute(
            text(
                "INSERT INTO app.brand_profiles "
                "(workspace_id, brand_name, description, tone_of_voice, visual_identity, preferred_languages, audience_regions, "
                "niche, target_audience, creator_goals, preferred_platforms, content_pillars, preferred_formats, avoid_topics) "
                "VALUES (:workspace_id, :brand_name, :description, CAST(:tone_of_voice AS JSONB), "
                "CAST(:visual_identity AS JSONB), CAST(:preferred_languages AS JSONB), CAST(:audience_regions AS JSONB), "
                ":niche, :target_audience, CAST(:creator_goals AS JSONB), CAST(:preferred_platforms AS JSONB), "
                "CAST(:content_pillars AS JSONB), CAST(:preferred_formats AS JSONB), CAST(:avoid_topics AS JSONB)) "
                "ON CONFLICT (workspace_id) DO UPDATE SET "
                "brand_name = EXCLUDED.brand_name, "
                "description = EXCLUDED.description, "
                "tone_of_voice = EXCLUDED.tone_of_voice, "
                "visual_identity = EXCLUDED.visual_identity, "
                "preferred_languages = EXCLUDED.preferred_languages, audience_regions = EXCLUDED.audience_regions, "
                "niche = EXCLUDED.niche, target_audience = EXCLUDED.target_audience, "
                "creator_goals = EXCLUDED.creator_goals, preferred_platforms = EXCLUDED.preferred_platforms, "
                "content_pillars = EXCLUDED.content_pillars, preferred_formats = EXCLUDED.preferred_formats, "
                "avoid_topics = EXCLUDED.avoid_topics, updated_at = now() "
                "RETURNING id, brand_name, description, tone_of_voice, visual_identity, "
                "preferred_languages, audience_regions, niche, target_audience, creator_goals, preferred_platforms, "
                "content_pillars, preferred_formats, avoid_topics, created_at, updated_at"
            ),
            {
                "workspace_id": workspace_id,
                "brand_name": payload.brand_name,
                "description": payload.description,
                "tone_of_voice": json.dumps(payload.tone_of_voice),
                "visual_identity": json.dumps(payload.visual_identity),
                "preferred_languages": json.dumps(payload.preferred_languages),
                "audience_regions": json.dumps(payload.audience_regions, ensure_ascii=False),
                "niche": payload.niche,
                "target_audience": payload.target_audience,
                "creator_goals": json.dumps(payload.creator_goals, ensure_ascii=False),
                "preferred_platforms": json.dumps(payload.preferred_platforms),
                "content_pillars": json.dumps(payload.content_pillars, ensure_ascii=False),
                "preferred_formats": json.dumps(payload.preferred_formats),
                "avoid_topics": json.dumps(payload.avoid_topics, ensure_ascii=False),
            },
        )
        row = result.mappings().one()

    return {"profile": _profile_payload(row)}
