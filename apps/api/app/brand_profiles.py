import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text

from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.db import engine, set_user_context

router = APIRouter(prefix="/api/v1/workspaces", tags=["brand memory"])


class BrandProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brand_name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    tone_of_voice: dict[str, str] = Field(default_factory=dict)
    visual_identity: dict[str, str] = Field(default_factory=dict)
    preferred_languages: list[Literal["en", "si", "ta"]] = Field(
        default_factory=lambda: ["en"], min_length=1, max_length=3
    )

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


def _profile_payload(row) -> dict:
    return {
        "id": str(row["id"]),
        "brand_name": row["brand_name"],
        "description": row["description"],
        "tone_of_voice": row["tone_of_voice"],
        "visual_identity": row["visual_identity"],
        "preferred_languages": row["preferred_languages"],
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
                "preferred_languages, created_at, updated_at "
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
                "(workspace_id, brand_name, description, tone_of_voice, visual_identity, preferred_languages) "
                "VALUES (:workspace_id, :brand_name, :description, CAST(:tone_of_voice AS JSONB), "
                "CAST(:visual_identity AS JSONB), CAST(:preferred_languages AS JSONB)) "
                "ON CONFLICT (workspace_id) DO UPDATE SET "
                "brand_name = EXCLUDED.brand_name, "
                "description = EXCLUDED.description, "
                "tone_of_voice = EXCLUDED.tone_of_voice, "
                "visual_identity = EXCLUDED.visual_identity, "
                "preferred_languages = EXCLUDED.preferred_languages, "
                "updated_at = now() "
                "RETURNING id, brand_name, description, tone_of_voice, visual_identity, "
                "preferred_languages, created_at, updated_at"
            ),
            {
                "workspace_id": workspace_id,
                "brand_name": payload.brand_name,
                "description": payload.description,
                "tone_of_voice": json.dumps(payload.tone_of_voice),
                "visual_identity": json.dumps(payload.visual_identity),
                "preferred_languages": json.dumps(payload.preferred_languages),
            },
        )
        row = result.mappings().one()

    return {"profile": _profile_payload(row)}
