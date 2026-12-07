from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.db import engine, set_user_context

router = APIRouter(prefix="/api/v1/content", tags=["content"])


class CreateBriefRequest(BaseModel):
    workspace_id: UUID
    objective: str = Field(min_length=3, max_length=500)
    topic: str = Field(min_length=3, max_length=2000)
    content_format: Literal["text_post", "image_post", "carousel", "video", "reel", "story", "article", "other"] = "text_post"
    target_platform: Literal["facebook", "instagram", "youtube", "tiktok", "linkedin", "x"] = "facebook"
    language: Literal["en", "si", "ta"] = "en"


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
        "briefs": [
            {
                "id": str(row["id"]),
                "objective": row["objective"],
                "topic": row["topic"],
                "content_format": row["content_format"],
                "target_platform": row["target_platform"],
                "language": row["language"],
                "status": row["status"],
                "created_at": row["created_at"].isoformat(),
            }
            for row in rows
        ],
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
                "RETURNING id, status, created_at"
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
            "status": row["status"],
            "created_at": row["created_at"].isoformat(),
            "message": "Your idea has been saved as a content brief. AI generation will be connected in a later milestone.",
        }
    }
