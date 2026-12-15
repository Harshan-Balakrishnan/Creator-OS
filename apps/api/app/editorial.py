import json
import re
from datetime import date
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text

from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.db import engine, set_user_context
from app.languages import SUPPORTED_LANGUAGE_CODES

router = APIRouter(prefix="/api/v1/editorial", tags=["editorial planning and quality"])

PlanningStatus = Literal["backlog", "planned", "in_progress", "ready", "completed", "cancelled"]


class PlanBriefRequest(BaseModel):
    workspace_id: UUID
    planned_date: date | None = None
    planning_status: PlanningStatus = "backlog"
    planning_notes: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def validate_planning_state(self):
        if self.planning_status in {"planned", "in_progress", "ready"} and self.planned_date is None:
            raise ValueError("Choose a planned date for planned, in-progress or ready content.")
        return self


def evaluate_draft_quality(draft: dict) -> dict:
    """Deterministic editorial readiness checks; never claims to verify factual truth."""
    title = str(draft.get("title") or "").strip()
    hook = str(draft.get("hook") or "").strip()
    caption = str(draft.get("caption") or "").strip()
    body = str(draft.get("body") or "").strip()
    script = str(draft.get("script") or "").strip()
    call_to_action = str(draft.get("call_to_action") or "").strip()
    content_format = str(draft.get("content_format") or "text_post")
    target_audience = str(draft.get("target_audience") or "").strip()
    objective = str(draft.get("objective") or "").strip()
    language = str(draft.get("language") or "")
    hashtags = draft.get("hashtags") or []
    metadata = draft.get("metadata") or {}
    fact_notes = metadata.get("fact_check_notes") or []
    slides = metadata.get("carousel_slides") or []

    checks: list[dict] = []

    def add(check_id: str, state: str, message: str) -> None:
        checks.append({"id": check_id, "status": state, "message": message})

    required_missing = []
    if not title:
        required_missing.append("title")
    if not (caption or body or script):
        required_missing.append("main_content")
    if content_format in {"video", "reel"} and not script:
        required_missing.append("video_script")
    if required_missing:
        add("required_content", "fail", "Missing required content: " + ", ".join(required_missing) + ".")
    else:
        add("required_content", "pass", "The draft has a title and main content for its selected format.")

    if hook:
        add("opening_hook", "pass", "An opening hook is present.")
    else:
        add("opening_hook", "needs_review", "Add or review an opening hook so the audience understands why to continue.")

    if call_to_action:
        add("call_to_action", "pass", "A call to action is present.")
    else:
        add("call_to_action", "needs_review", "Consider whether a clear, non-coercive call to action would help the audience take the next step.")

    if target_audience and objective:
        add("audience_alignment", "pass", "The saved audience and content objective are available for human alignment review.")
    else:
        add("audience_alignment", "needs_review", "Complete the audience profile and objective before judging audience fit.")

    if content_format == "carousel":
        if len(slides) >= 3:
            add("carousel_structure", "pass", f"The carousel contains {len(slides)} slides.")
        else:
            add("carousel_structure", "needs_review", "Review the carousel sequence; at least three distinct slides are recommended for this check.")
    elif content_format in {"video", "reel"}:
        add("video_structure", "pass" if script else "fail", "A script is present." if script else "A video or reel needs a script.")
    else:
        add("format_structure", "pass", "The draft has a main text field for its selected format.")

    if hashtags and len({str(tag).casefold() for tag in hashtags}) != len(hashtags):
        add("hashtag_uniqueness", "needs_review", "Duplicate hashtags were detected.")
    else:
        add("hashtag_uniqueness", "pass", "No duplicate hashtags were detected.")

    if language not in SUPPORTED_LANGUAGE_CODES:
        add("language_code", "fail", "The draft language is not in the supported language catalogue.")
    else:
        add("language_code", "pass", f"The draft is labelled with supported language code {language}.")

    factual_pattern = re.compile(
        r"(?i)(\b\d+(?:[.,]\d+)?\s?%|\b(?:19|20)\d{2}\b|[$£€]\s?\d|"
        r"\b(?:LKR|USD|EUR|GBP|Rs\.?)\s?\d|\b(?:best|first|largest|smallest|always|never|guaranteed|proven)\b)"
    )
    draft_text = " ".join((title, hook, caption, body, script))
    factual_claims_detected = bool(factual_pattern.search(draft_text))
    if factual_claims_detected:
        add(
            "factual_claims",
            "needs_review",
            "Potential statistics, dates, prices or strong factual claims were detected. Verify each against current primary sources; this check does not fact-check them.",
        )
    elif fact_notes:
        add("factual_claims", "needs_review", "The draft contains fact-check notes that require human resolution.")
    else:
        add("factual_claims", "needs_review", "Automated checks cannot establish factual accuracy. Review factual statements and add primary sources where needed.")

    high_impact_pattern = re.compile(
        r"(?i)\b(?:diagnos(?:e|is|ed)|treatment|medication|invest(?:ment|ing)|"
        r"tax advice|legal advice|lawsuit|election result|vote for)\b"
    )
    if high_impact_pattern.search(draft_text):
        add(
            "high_impact_topic",
            "needs_review",
            "A potentially high-impact medical, financial, legal or political topic was detected. Require specialist and policy review before publication.",
        )

    if content_format == "carousel" and any(not str(slide.get("visual_direction") or "").strip() for slide in slides):
        add("visual_accessibility", "needs_review", "Some carousel slides lack visual direction. Add meaningful descriptions and later provide suitable alt text for actual media.")
    else:
        add("visual_accessibility", "pass", "No missing carousel visual-direction fields were detected.")

    add(
        "media_rights",
        "needs_review",
        "Asset ownership, licences, releases and usage rights are not verified by this check.",
    )
    add(
        "platform_policy",
        "needs_review",
        "Live platform-specific rules, disclosure requirements and format limits are not checked here.",
    )

    dimensions = {
        "completeness": 100 if not required_missing else max(0, 100 - 35 * len(required_missing)),
        "audience_alignment": 100 if target_audience and objective else 50,
        "format_structure": 100 if (
            (content_format == "carousel" and len(slides) >= 3)
            or (content_format in {"video", "reel"} and bool(script))
            or content_format not in {"carousel", "video", "reel"}
        ) else 50,
        "evidence_readiness": 35 if factual_claims_detected else 55,
        "accessibility_readiness": 100 if not any(
            item["id"] == "visual_accessibility" and item["status"] != "pass" for item in checks
        ) else 60,
    }
    weights = {
        "completeness": 0.30,
        "audience_alignment": 0.20,
        "format_structure": 0.20,
        "evidence_readiness": 0.20,
        "accessibility_readiness": 0.10,
    }
    score = round(sum(dimensions[key] * weight for key, weight in weights.items()))
    has_failure = any(item["status"] == "fail" for item in checks)
    has_warning = any(item["status"] == "needs_review" for item in checks)
    result = "fail" if has_failure else "needs_review" if has_warning else "pass"
    return {
        "result": result,
        "score": score,
        "score_type": "heuristic_editorial_readiness_not_truth_or_performance",
        "dimensions": dimensions,
        "checks": checks,
        "human_review_required": True,
        "factual_accuracy": "not_verified",
        "language_fluency": "not_independently_assessed",
        "summary": (
            "Required content is missing."
            if has_failure
            else "Structural checks completed. Human review is still required for factual accuracy, language quality, rights and platform policy."
        ),
    }


@router.get("/calendar")
async def get_editorial_calendar(
    workspace_id: UUID,
    start_date: date,
    end_date: date,
    include_backlog: bool = True,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    if end_date < start_date:
        raise HTTPException(status_code=422, detail="End date must be on or after start date.")
    if (end_date - start_date).days > 92:
        raise HTTPException(status_code=422, detail="Calendar range cannot exceed 93 days.")
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        rows = await connection.execute(
            text("""
                SELECT b.id, b.objective, b.topic, b.content_format, b.target_platform,
                       b.language, b.planned_date, b.planning_status, b.planning_notes,
                       b.created_at, ci.id AS content_item_id, ci.title AS draft_title,
                       ci.status AS draft_status
                FROM app.content_briefs b
                LEFT JOIN LATERAL (
                    SELECT i.id, i.title, i.status
                    FROM app.content_items i
                    WHERE i.brief_id = b.id AND i.workspace_id = b.workspace_id
                    ORDER BY i.updated_at DESC
                    LIMIT 1
                ) ci ON TRUE
                WHERE b.workspace_id = :workspace_id
                  AND (
                    b.planned_date BETWEEN :start_date AND :end_date
                    OR (:include_backlog AND b.planning_status = 'backlog')
                  )
                ORDER BY b.planned_date NULLS FIRST, b.created_at DESC
                LIMIT 200
            """),
            {
                "workspace_id": workspace_id,
                "start_date": start_date,
                "end_date": end_date,
                "include_backlog": include_backlog,
            },
        )
        items = rows.mappings().all()
    return {
        "items": [
            {
                "id": str(row["id"]),
                "objective": row["objective"],
                "topic": row["topic"],
                "content_format": row["content_format"],
                "target_platform": row["target_platform"],
                "language": row["language"],
                "planned_date": row["planned_date"].isoformat() if row["planned_date"] else None,
                "planning_status": row["planning_status"],
                "planning_notes": row["planning_notes"],
                "created_at": row["created_at"].isoformat(),
                "content_item_id": str(row["content_item_id"]) if row["content_item_id"] else None,
                "draft_title": row["draft_title"],
                "draft_status": row["draft_status"],
            }
            for row in items
        ],
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "publishing_note": "Editorial planning is not publishing approval. No content is scheduled or published by this calendar.",
    }


@router.patch("/calendar/briefs/{brief_id}")
async def update_calendar_brief(
    brief_id: UUID,
    payload: PlanBriefRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        can_edit = await connection.scalar(
            text("SELECT app.can_edit_workspace(:workspace_id)"),
            {"workspace_id": payload.workspace_id},
        )
        if not can_edit:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace editing permission is required.")
        result = await connection.execute(
            text("""
                UPDATE app.content_briefs
                SET planned_date = :planned_date,
                    planning_status = :planning_status,
                    planning_notes = :planning_notes
                WHERE id = :brief_id AND workspace_id = :workspace_id
                RETURNING id, planned_date, planning_status, planning_notes
            """),
            {
                "brief_id": brief_id,
                "workspace_id": payload.workspace_id,
                "planned_date": payload.planned_date,
                "planning_status": payload.planning_status,
                "planning_notes": payload.planning_notes.strip(),
            },
        )
        row = result.mappings().first()
        if row is None:
            raise HTTPException(status_code=404, detail="Content brief not found.")
    return {
        "item": {
            "id": str(row["id"]),
            "planned_date": row["planned_date"].isoformat() if row["planned_date"] else None,
            "planning_status": row["planning_status"],
            "planning_notes": row["planning_notes"],
        }
    }


@router.post("/content/{content_item_id}/assess")
async def assess_content_item(
    content_item_id: UUID,
    workspace_id: UUID,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        can_edit = await connection.scalar(
            text("SELECT app.can_edit_workspace(:workspace_id)"),
            {"workspace_id": workspace_id},
        )
        if not can_edit:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace editing permission is required.")
        result = await connection.execute(
            text("""
                SELECT ci.id, ci.workspace_id, ci.brief_id, ci.current_version_id,
                       cv.version_number, cv.title, cv.language, cv.target_platform,
                       cv.hook, cv.caption, cv.body, cv.call_to_action, cv.hashtags,
                       cv.script, cv.metadata, ci.content_type,
                       b.objective, bp.target_audience
                FROM app.content_items ci
                JOIN app.content_versions cv
                  ON cv.id = ci.current_version_id
                 AND cv.content_item_id = ci.id
                 AND cv.workspace_id = ci.workspace_id
                LEFT JOIN app.content_briefs b
                  ON b.id = ci.brief_id AND b.workspace_id = ci.workspace_id
                LEFT JOIN app.brand_profiles bp
                  ON bp.workspace_id = ci.workspace_id
                WHERE ci.id = :content_item_id AND ci.workspace_id = :workspace_id
                FOR SHARE OF ci
            """),
            {"content_item_id": content_item_id, "workspace_id": workspace_id},
        )
        row = result.mappings().first()
        if row is None:
            raise HTTPException(status_code=404, detail="Content draft not found.")
        draft = {
            "title": row["title"],
            "language": row["language"],
            "target_platform": row["target_platform"],
            "hook": row["hook"],
            "caption": row["caption"],
            "body": row["body"],
            "call_to_action": row["call_to_action"],
            "hashtags": row["hashtags"] or [],
            "script": row["script"],
            "metadata": row["metadata"] or {},
            "content_format": row["content_type"],
            "objective": row["objective"] or "",
            "target_audience": row["target_audience"] or "",
        }
        assessment = evaluate_draft_quality(draft)
        assessment_id = uuid4()
        await connection.execute(
            text("""
                INSERT INTO app.quality_assessments
                (id, workspace_id, content_item_id, content_version_id,
                 assessment_type, result, findings, summary, assessment_source, assessed_by)
                VALUES (:id, :workspace_id, :content_item_id, :content_version_id,
                        'pre_publish_editorial_v1', :result, CAST(:findings AS JSONB),
                        :summary, 'automated', NULL)
            """),
            {
                "id": assessment_id,
                "workspace_id": workspace_id,
                "content_item_id": content_item_id,
                "content_version_id": row["current_version_id"],
                "result": assessment["result"],
                "findings": json.dumps(assessment, ensure_ascii=False),
                "summary": assessment["summary"],
            },
        )
    return {
        "assessment_id": str(assessment_id),
        "content_item_id": str(content_item_id),
        "content_version_id": str(row["current_version_id"]),
        "version_number": row["version_number"],
        **assessment,
    }


@router.get("/content/{content_item_id}/assessments")
async def list_content_assessments(
    content_item_id: UUID,
    workspace_id: UUID,
    limit: int = Query(default=10, ge=1, le=30),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text("""
                SELECT qa.id, qa.content_version_id, cv.version_number,
                       qa.result, qa.findings, qa.summary, qa.assessed_at
                FROM app.quality_assessments qa
                JOIN app.content_versions cv
                  ON cv.id = qa.content_version_id
                 AND cv.content_item_id = qa.content_item_id
                 AND cv.workspace_id = qa.workspace_id
                WHERE qa.content_item_id = :content_item_id
                  AND qa.workspace_id = :workspace_id
                  AND qa.assessment_type = 'pre_publish_editorial_v1'
                ORDER BY qa.assessed_at DESC
                LIMIT :limit
            """),
            {"content_item_id": content_item_id, "workspace_id": workspace_id, "limit": limit},
        )
        rows = result.mappings().all()
    return {
        "assessments": [
            {
                "id": str(row["id"]),
                "content_version_id": str(row["content_version_id"]),
                "version_number": row["version_number"],
                "result": row["result"],
                "findings": row["findings"],
                "summary": row["summary"],
                "assessed_at": row["assessed_at"].isoformat(),
            }
            for row in rows
        ]
    }
