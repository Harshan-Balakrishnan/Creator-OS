import json
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text

from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.db import engine, set_user_context
from app.languages import LanguageCode
from app.regional_intelligence import market_coverage
from app.source_reliability import assess_evidence

router = APIRouter(prefix="/api/v1/intelligence", tags=["global intelligence"])

ResearchLanguage = LanguageCode


class WatchSettingsRequest(BaseModel):
    workspace_id: UUID
    enabled: bool = False
    topics: list[str] = Field(default_factory=list, max_length=5)
    regions: list[str] = Field(
        default_factory=lambda: ["global"],
        max_length=10,
        description="Country names filter GDELT publisher country; broad regions are context terms only. This does not locate story events and other sources may not support geography.",
    )
    languages: list[ResearchLanguage] = Field(
        default_factory=lambda: ["en", "si", "ta"], min_length=1, max_length=12
    )
    cadence_minutes: Literal[60, 360, 720, 1440] = 360
    autonomy_mode: Literal["manual", "research"] = "manual"
    max_items_per_day: int = Field(default=30, ge=10, le=100)

    @field_validator("topics")
    @classmethod
    def clean_topics(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if any(len(value) > 100 for value in cleaned):
            raise ValueError("Each topic must be at most 100 characters.")
        if len({value.casefold() for value in cleaned}) != len(cleaned):
            raise ValueError("Topics must be unique.")
        return cleaned

    @field_validator("regions")
    @classmethod
    def clean_regions(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip().lower() for value in values if value.strip()]
        if not cleaned or any(len(value) > 80 for value in cleaned):
            raise ValueError("Choose at least one valid region.")
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("Regions must be unique.")
        return cleaned

    @field_validator("languages")
    @classmethod
    def unique_languages(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("Research languages must be unique.")
        return values


async def _workspace(connection, workspace_id: UUID) -> None:
    found = await connection.execute(
        text("SELECT id FROM app.workspaces WHERE id=:id"), {"id": workspace_id}
    )
    if found.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")


def _settings(row) -> dict:
    return {
        "workspace_id": str(row["workspace_id"]),
        "enabled": row["enabled"],
        "topics": row["topics"],
        "regions": row["regions"],
        "languages": row["languages"],
        "cadence_minutes": row["cadence_minutes"],
        "autonomy_mode": row["autonomy_mode"],
        "max_items_per_day": row["max_items_per_day"],
        "next_check_at": row["next_check_at"].isoformat() if row["next_check_at"] else None,
        "last_checked_at": row["last_checked_at"].isoformat() if row["last_checked_at"] else None,
        "last_status": row["last_status"],
    }


@router.get("/settings")
async def get_settings(workspace_id: UUID, user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, workspace_id)
        result = await connection.execute(
            text("SELECT * FROM app.intelligence_watch_settings WHERE workspace_id=:id"),
            {"id": workspace_id},
        )
        row = result.mappings().first()
    return {"settings": _settings(row) if row else None}


@router.put("/settings")
async def save_settings(
    payload: WatchSettingsRequest,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    if payload.enabled and not payload.topics:
        raise HTTPException(status_code=422, detail="Add at least one topic before enabling monitoring.")
    now = datetime.now(UTC)
    next_check = now if payload.enabled and payload.autonomy_mode == "research" else None
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, payload.workspace_id)
        result = await connection.execute(
            text("""
                INSERT INTO app.intelligence_watch_settings
                (workspace_id, created_by, enabled, topics, regions, languages,
                 cadence_minutes, autonomy_mode, max_items_per_day, next_check_at,
                 last_status, updated_at)
                VALUES (:workspace_id, :user_id, :enabled, CAST(:topics AS JSONB),
                 CAST(:regions AS JSONB), CAST(:languages AS JSONB), :cadence,
                 :autonomy, :daily_limit, :next_check, :status, now())
                ON CONFLICT (workspace_id) DO UPDATE SET
                  enabled=EXCLUDED.enabled, topics=EXCLUDED.topics, regions=EXCLUDED.regions,
                  languages=EXCLUDED.languages, cadence_minutes=EXCLUDED.cadence_minutes,
                  autonomy_mode=EXCLUDED.autonomy_mode, max_items_per_day=EXCLUDED.max_items_per_day,
                  next_check_at=EXCLUDED.next_check_at,
                  last_status=CASE WHEN EXCLUDED.enabled THEN 'idle' ELSE 'paused' END,
                  last_error_code=NULL, updated_at=now()
                RETURNING *
            """),
            {
                "workspace_id": payload.workspace_id, "user_id": user.id,
                "enabled": payload.enabled, "topics": json.dumps(payload.topics),
                "regions": json.dumps(payload.regions),
                "languages": json.dumps(payload.languages),
                "cadence": payload.cadence_minutes, "autonomy": payload.autonomy_mode,
                "daily_limit": payload.max_items_per_day, "next_check": next_check,
                "status": "idle" if payload.enabled else "paused",
            },
        )
        row = result.mappings().one()
    return {"settings": _settings(row)}


@router.post("/scan", status_code=202)
async def request_scan(
    workspace_id: UUID,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, workspace_id)
        result = await connection.execute(
            text("SELECT topics, enabled FROM app.intelligence_watch_settings WHERE workspace_id=:id"),
            {"id": workspace_id},
        )
        row = result.mappings().first()
        if not row or not row["topics"]:
            raise HTTPException(status_code=409, detail="Add at least one topic before starting a scan.")
        run_id = uuid4()
        await connection.execute(
            text("""
                INSERT INTO app.intelligence_runs
                (id, workspace_id, created_by, trigger_type, status)
                VALUES (:id, :workspace_id, :user_id, 'manual', 'queued')
            """),
            {"id": run_id, "workspace_id": workspace_id, "user_id": user.id},
        )
    from app.tasks import scan_workspace_task
    scan_workspace_task.delay(str(run_id), str(workspace_id), str(user.id))
    return {"run_id": str(run_id), "status": "queued"}


@router.get("/items")
async def list_items(
    workspace_id: UUID,
    limit: int = 30,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 50.")
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, workspace_id)
        result = await connection.execute(
            text("""
                SELECT i.id, i.title, i.topic, i.source_count, i.evidence_status,
                       i.relevance_score, i.workflow_state, i.first_seen_at, i.last_seen_at,
                       p.display_name AS provider_name,p.source_family,p.provider_type,
                       COALESCE((
                         SELECT array_agg(DISTINCT epf.source_family ORDER BY epf.source_family)
                         FROM app.intelligence_evidence ef
                         JOIN app.intelligence_source_providers epf ON epf.provider_key=ef.provider_key
                         WHERE ef.item_id=i.id AND ef.workspace_id=i.workspace_id
                       ), ARRAY[p.source_family]) AS source_families,
                       (SELECT jsonb_agg(jsonb_build_object(
                           'id',e.id::text,'title',e.title,'url',e.article_url,'domain',e.source_domain,
                           'provider_key',e.provider_key,'evidence_kind',e.evidence_kind,
                           'source_country',e.source_country,'source_language',e.source_language,
                           'indexed_at',e.indexed_at,'metadata',e.metadata,
                           'source_family',ep.source_family,'provider_name',ep.display_name
                       ) ORDER BY e.last_seen_at DESC)
                        FROM app.intelligence_evidence e
                        JOIN app.intelligence_source_providers ep ON ep.provider_key=e.provider_key
                        WHERE e.item_id=i.id AND e.workspace_id=i.workspace_id) AS evidence
                FROM app.intelligence_items i
                JOIN app.intelligence_source_providers p ON p.provider_key=i.source_provider
                WHERE i.workspace_id=:workspace_id AND i.workflow_state <> 'dismissed'
                ORDER BY i.last_seen_at DESC LIMIT :limit
            """),
            {"workspace_id": workspace_id, "limit": limit},
        )
        rows = result.mappings().all()
    return {"items": [{
        "id": str(row["id"]), "title": row["title"], "topic": row["topic"],
        "source_count": row["source_count"], "evidence_status": row["evidence_status"],
        "relevance_score": row["relevance_score"], "workflow_state": row["workflow_state"],
        "first_seen_at": row["first_seen_at"].isoformat(),
        "last_seen_at": row["last_seen_at"].isoformat(),
        "provider_name": row["provider_name"], "source_family": row["source_family"],
        "provider_type": row["provider_type"], "source_families": row["source_families"],
        "evidence": row["evidence"] or [],
        "source_reliability": assess_evidence(row["evidence"] or [], now=datetime.now(UTC)),
    } for row in rows]}


@router.patch("/items/{item_id}")
async def update_item(
    item_id: UUID,
    workspace_id: UUID,
    state: Literal["saved", "dismissed"],
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, workspace_id)
        result = await connection.execute(
            text("""
                UPDATE app.intelligence_items SET workflow_state=:state, updated_at=now()
                WHERE id=:id AND workspace_id=:workspace_id RETURNING id
            """),
            {"id": item_id, "workspace_id": workspace_id, "state": state},
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(status_code=404, detail="Intelligence item not found.")
    return {"success": True, "state": state}


@router.get("/runs")
async def list_runs(
    workspace_id: UUID,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, workspace_id)
        result = await connection.execute(
            text("""
                SELECT id, trigger_type, status, topics_checked, articles_seen, new_items,
                       providers_checked,source_failures,social_samples,academic_records,official_data_records,
                       error_code, started_at, completed_at
                FROM app.intelligence_runs WHERE workspace_id=:id
                ORDER BY started_at DESC LIMIT 10
            """),
            {"id": workspace_id},
        )
        rows = result.mappings().all()
    return {"runs": [{
        "id": str(row["id"]), "trigger_type": row["trigger_type"], "status": row["status"],
        "topics_checked": row["topics_checked"], "articles_seen": row["articles_seen"],
        "new_items": row["new_items"], "providers_checked": row["providers_checked"],
        "source_failures": row["source_failures"], "social_samples": row["social_samples"],
        "academic_records": row["academic_records"], "official_data_records": row["official_data_records"],
        "error_code": row["error_code"],
        "started_at": row["started_at"].isoformat(),
        "completed_at": row["completed_at"].isoformat() if row["completed_at"] else None,
    } for row in rows]}


@router.get("/coverage")
async def get_research_coverage(
    workspace_id: UUID,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Report observed workspace evidence coverage without implying exhaustive global reach."""
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        await _workspace(connection, workspace_id)
        profile_result = await connection.execute(
            text("SELECT audience_regions, preferred_languages FROM app.brand_profiles WHERE workspace_id=:workspace_id"),
            {"workspace_id": workspace_id},
        )
        profile = profile_result.mappings().first()
        watch_result = await connection.execute(
            text("SELECT regions, languages FROM app.intelligence_watch_settings WHERE workspace_id=:workspace_id"),
            {"workspace_id": workspace_id},
        )
        watch = watch_result.mappings().first()
        regional_result = await connection.execute(
            text("""
                SELECT provider_key, source_country, source_language, COUNT(*)::int AS records
                FROM app.intelligence_evidence
                WHERE workspace_id=:workspace_id
                  AND last_seen_at >= now() - interval '30 days'
                GROUP BY provider_key, source_country, source_language
            """),
            {"workspace_id": workspace_id},
        )
        regional_records = [dict(row) for row in regional_result.mappings().all()]
        provider_result = await connection.execute(
            text("""
                SELECT p.provider_key, p.display_name, p.source_family,
                       COUNT(*)::int AS record_count,
                       COUNT(DISTINCT NULLIF(BTRIM(e.source_country), ''))::int AS country_count,
                       COUNT(DISTINCT NULLIF(BTRIM(e.source_language), ''))::int AS language_count,
                       COUNT(*) FILTER (
                         WHERE NULLIF(BTRIM(e.source_country), '') IS NULL
                       )::int AS unknown_geography_records,
                       COUNT(*) FILTER (
                         WHERE NULLIF(BTRIM(e.source_language), '') IS NULL
                       )::int AS unknown_language_records,
                       MAX(e.indexed_at) AS latest_indexed_at
                FROM app.intelligence_evidence e
                JOIN app.intelligence_source_providers p
                  ON p.provider_key = e.provider_key
                WHERE e.workspace_id = :workspace_id
                GROUP BY p.provider_key, p.display_name, p.source_family
                ORDER BY COUNT(*) DESC, p.display_name
            """),
            {"workspace_id": workspace_id},
        )
        country_result = await connection.execute(
            text("""
                SELECT BTRIM(source_country) AS country, COUNT(*)::int AS record_count
                FROM app.intelligence_evidence
                WHERE workspace_id = :workspace_id
                  AND NULLIF(BTRIM(source_country), '') IS NOT NULL
                GROUP BY BTRIM(source_country)
                ORDER BY COUNT(*) DESC, BTRIM(source_country)
                LIMIT 25
            """),
            {"workspace_id": workspace_id},
        )
        language_result = await connection.execute(
            text("""
                SELECT BTRIM(source_language) AS language, COUNT(*)::int AS record_count
                FROM app.intelligence_evidence
                WHERE workspace_id = :workspace_id
                  AND NULLIF(BTRIM(source_language), '') IS NOT NULL
                GROUP BY BTRIM(source_language)
                ORDER BY COUNT(*) DESC, BTRIM(source_language)
                LIMIT 22
            """),
            {"workspace_id": workspace_id},
        )
        providers = provider_result.mappings().all()
        countries = country_result.mappings().all()
        languages = language_result.mappings().all()

    provider_coverage = [
        {
            "provider_key": row["provider_key"],
            "provider_name": row["display_name"],
            "source_family": row["source_family"],
            "records": row["record_count"],
            "countries_observed": row["country_count"],
            "languages_observed": row["language_count"],
            "unknown_geography_records": row["unknown_geography_records"],
            "unknown_language_records": row["unknown_language_records"],
            "latest_indexed_at": row["latest_indexed_at"].isoformat() if row["latest_indexed_at"] else None,
        }
        for row in providers
    ]
    return {
        "total_records": sum(row["record_count"] for row in providers),
        "unknown_geography_records": sum(row["unknown_geography_records"] for row in providers),
        "unknown_language_records": sum(row["unknown_language_records"] for row in providers),
        "provider_coverage": provider_coverage,
        "country_coverage": [
            {"country": row["country"], "records": row["record_count"]}
            for row in countries
        ],
        "language_coverage": [
            {"language": row["language"], "records": row["record_count"]}
            for row in languages
        ],
        "audience_market_coverage": market_coverage(
            profile["audience_regions"] if profile else [],
            profile["preferred_languages"] if profile else [], regional_records,
        ),
        "research_scope_coverage": market_coverage(
            watch["regions"] if watch else [], watch["languages"] if watch else [], regional_records,
        ),
        "market_coverage_window_days": 30,
        "coverage_note": (
            "These are observed evidence records in this workspace, not proof of exhaustive worldwide coverage. "
            "Country metadata may be absent or publisher-based; social samples may have unknown geography; "
            "language labels can differ by provider; and source volume is not audience demand."
        ),
    }
