from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.db import engine, set_user_context
from app.languages import LanguageCode

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    organisation_type: Literal["individual", "business", "agency"]
    default_language: LanguageCode = "en"
    timezone: str = Field(default="UTC", min_length=1, max_length=64)


@router.get("")
async def list_workspaces(user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "SELECT id, organisation_id, name, workspace_type, "
                "default_language, timezone, created_at "
                "FROM app.workspaces ORDER BY created_at"
            )
        )
        rows = result.mappings().all()

    return {
        "workspaces": [
            {
                "id": str(row["id"]),
                "organisation_id": str(row["organisation_id"]),
                "name": row["name"],
                "workspace_type": row["workspace_type"],
                "default_language": row["default_language"],
                "timezone": row["timezone"],
                "created_at": row["created_at"].isoformat(),
            }
            for row in rows
        ]
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: CreateWorkspaceRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    try:
        ZoneInfo(payload.timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Choose a valid time zone.") from exc

    workspace_type = {
        "individual": "creator",
        "business": "brand",
        "agency": "agency",
    }[payload.organisation_type]
    organisation_id = uuid4()
    workspace_id = uuid4()

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await connection.execute(
            text(
                "INSERT INTO app.organisations "
                "(id, name, organisation_type, created_by) "
                "VALUES (:id, :name, :organisation_type, :created_by)"
            ),
            {
                "id": organisation_id,
                "name": payload.name,
                "organisation_type": payload.organisation_type,
                "created_by": user.id,
            },
        )
        await connection.execute(
            text(
                "INSERT INTO app.workspaces "
                "(id, organisation_id, name, workspace_type, default_language, timezone, created_by) "
                "VALUES (:id, :organisation_id, :name, :workspace_type, :language, :timezone, :created_by)"
            ),
            {
                "id": workspace_id,
                "organisation_id": organisation_id,
                "name": payload.name,
                "workspace_type": workspace_type,
                "language": payload.default_language,
                "timezone": payload.timezone,
                "created_by": user.id,
            },
        )
        await connection.execute(
            text(
                "INSERT INTO app.workspace_memberships "
                "(workspace_id, user_id, role, status, joined_at) "
                "VALUES (:workspace_id, :user_id, 'owner', 'active', now())"
            ),
            {"workspace_id": workspace_id, "user_id": user.id},
        )

    return {
        "workspace": {
            "id": str(workspace_id),
            "organisation_id": str(organisation_id),
            "name": payload.name,
            "workspace_type": workspace_type,
            "default_language": payload.default_language,
            "timezone": payload.timezone,
        }
    }
