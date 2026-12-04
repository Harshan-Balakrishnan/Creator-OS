from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.auth import AuthenticatedUser, require_authenticated_csrf
from app.db import engine, set_user_context

router = APIRouter(prefix="/api/v1/content", tags=["content"])


class CreateBriefRequest(BaseModel):
    workspace_id: UUID
    objective: str = Field(min_length=3, max_length=500)
    topic: str = Field(min_length=3, max_length=2000)
    content_format: Literal["text_post", "image_post", "carousel", "video", "reel", "story", "article", "other"] = "text_post"
    target_platform: Literal["facebook", "instagram", "youtube", "tiktok", "linkedin", "x"] = "facebook"
    language: Literal["en", "si", "ta"] = "en"


@router.post("/briefs", status_code=status.HTTP_201_CREATED)
async def create_brief(
    payload: CreateBriefRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    brief_id = UUID(int=0)
    from uuid import uuid4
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
