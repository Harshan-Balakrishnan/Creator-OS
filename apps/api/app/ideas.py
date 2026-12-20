import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text

from app.ai_provider import AIProviderError
from app.audience_intelligence import build_audience_assessment, clean_reported_questions
from app.auth import AuthenticatedUser, get_current_user, require_authenticated_csrf
from app.config import get_settings
from app.content_gap import assess_gap, build_gap_context, normalise
from app.db import engine, set_user_context
from app.idea_provider import IDEA_PROMPT_VERSION, AIIdeaGenerationResult, generate_creator_ideas
from app.opportunity_scoring import rank_opportunity, repeats_title
from app.rate_limit import enforce_rate_limit
from app.regional_intelligence import research_market_context

router = APIRouter(prefix="/api/v1/ideas", tags=["proactive creator ideas"])
settings = get_settings()


class GenerateIdeasRequest(BaseModel):
    workspace_id: UUID
    consent: Literal[True]
    count: int = Field(default=5, ge=3, le=8)
    reported_questions: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("reported_questions")
    @classmethod
    def validate_reported_questions(cls, values: list[str]) -> list[str]:
        return clean_reported_questions(values)


def _normalise(value: str) -> str:
    return normalise(value)


def _summarise_evidence(
    referenced_evidence: list[dict], opportunity_type: str
) -> tuple[str, dict[str, int]]:
    family_counts = dict(Counter(
        evidence.get("source_family") or "unknown"
        for evidence in referenced_evidence
    ))
    evidence_kinds = {evidence.get("evidence_kind") for evidence in referenced_evidence}
    families = set(family_counts)
    if not referenced_evidence:
        # An evergreen topic does not itself count as sourced evidence.
        status = "limited"
    elif len(families) > 1:
        status = "mixed"
    elif "social" in families or "social_aggregate" in evidence_kinds:
        status = "social_signal"
    elif "academic" in families or "research_preprint" in evidence_kinds:
        status = "preprint"
    elif "official_data" in families or "official_data" in evidence_kinds:
        status = "official_data"
    else:
        distinct_news_domains = {
            evidence.get("domain")
            for evidence in referenced_evidence
            if evidence.get("evidence_kind") == "news_article" and evidence.get("domain")
        }
        status = "multi_source" if len(distinct_news_domains) >= 2 else "single_source"
    return status, family_counts


def _idea_payload(row) -> dict:
    return {
        "id": str(row["id"]),
        "generation_batch_id": str(row["generation_batch_id"]),
        "batch_rank": row["batch_rank"],
        "title": row["title"],
        "concept": row["concept"],
        "why_it_fits": row["why_it_fits"],
        "audience_value": row["audience_value"],
        "audience_problem": row["audience_problem"],
        "unique_angle": row["unique_angle"],
        "practical_takeaway": row["practical_takeaway"],
        "risks_and_caveats": row["risks_and_caveats"],
        "regional_relevance": row["regional_relevance"],
        "opportunity_type": row["opportunity_type"],
        "perspective_tags": row["perspective_tags"] or [],
        "content_effort": row["content_effort"],
        "evidence_status": row["evidence_status"],
        "source_family_counts": row["source_family_counts"] or {},
        "content_format": row["content_format"],
        "target_platform": row["target_platform"],
        "language": row["language"],
        "hook": row["hook"],
        "timing_reason": row["timing_reason"],
        "sources": row["sources"] or [],
        "relevance_score": row["relevance_score"],
        "freshness_score": row["freshness_score"],
        "confidence_score": row["confidence_score"],
        "priority_score": row["priority_score"],
        "opportunity_assessment": (row["metadata"] or {}).get("opportunity_assessment"),
        "audience_assessment": (row["metadata"] or {}).get("audience_assessment"),
        "content_gap_assessment": (row["metadata"] or {}).get("content_gap_assessment"),
        "workflow_state": row["workflow_state"],
        "generated_at": row["generated_at"].isoformat(),
        "expires_at": row["expires_at"].isoformat() if row["expires_at"] else None,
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


async def _load_generation_context(connection, workspace_id: UUID) -> tuple[dict, dict, list, list, list]:
    workspace_result = await connection.execute(
        text(
            "SELECT id, name, workspace_type, default_language, timezone "
            "FROM app.workspaces WHERE id = :workspace_id"
        ),
        {"workspace_id": workspace_id},
    )
    workspace_row = workspace_result.mappings().first()
    if workspace_row is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")

    profile_result = await connection.execute(
        text(
            "SELECT brand_name, description, tone_of_voice, visual_identity, preferred_languages, audience_regions, "
            "niche, target_audience, creator_goals, preferred_platforms, content_pillars, "
            "preferred_formats, avoid_topics FROM app.brand_profiles "
            "WHERE workspace_id = :workspace_id"
        ),
        {"workspace_id": workspace_id},
    )
    profile_row = profile_result.mappings().first()
    if profile_row is None or not profile_row["niche"].strip() or not profile_row["target_audience"].strip():
        raise HTTPException(
            status_code=409,
            detail="Complete your creator profile with your niche and target audience before generating personalised ideas.",
        )

    profile = {
        "brand_name": profile_row["brand_name"],
        "description": profile_row["description"] or "",
        "tone_of_voice": profile_row["tone_of_voice"] or {},
        "visual_identity": profile_row["visual_identity"] or {},
        "preferred_languages": profile_row["preferred_languages"] or [workspace_row["default_language"]],
        "audience_regions": profile_row["audience_regions"] or [],
        "niche": profile_row["niche"],
        "target_audience": profile_row["target_audience"],
        "creator_goals": profile_row["creator_goals"] or [],
        "preferred_platforms": profile_row["preferred_platforms"] or ["facebook"],
        "content_pillars": profile_row["content_pillars"] or [],
        "preferred_formats": profile_row["preferred_formats"] or ["carousel", "reel", "text_post"],
        "avoid_topics": profile_row["avoid_topics"] or [],
    }

    briefs_result = await connection.execute(
        text(
            "SELECT topic, objective, content_format, target_platform, language, created_at "
            "FROM app.content_briefs WHERE workspace_id = :workspace_id "
            "ORDER BY created_at DESC LIMIT 12"
        ),
        {"workspace_id": workspace_id},
    )
    recent_content = [
        {
            "type": "brief",
            "topic": row["topic"],
            "objective": row["objective"],
            "format": row["content_format"],
            "platform": row["target_platform"],
            "language": row["language"],
            "created_at": row["created_at"].isoformat(),
        }
        for row in briefs_result.mappings().all()
    ]

    drafts_result = await connection.execute(
        text(
            "SELECT ci.title, ci.content_type, cv.hook, cv.target_platform, cv.language, ci.updated_at "
            "FROM app.content_items ci JOIN app.content_versions cv "
            "ON cv.id = ci.current_version_id AND cv.content_item_id = ci.id "
            "AND cv.workspace_id = ci.workspace_id "
            "WHERE ci.workspace_id = :workspace_id "
            "ORDER BY ci.updated_at DESC LIMIT 12"
        ),
        {"workspace_id": workspace_id},
    )
    recent_content.extend(
        {
            "type": "draft",
            "title": row["title"],
            "format": row["content_type"],
            "hook": row["hook"] or "",
            "platform": row["target_platform"],
            "language": row["language"],
            "updated_at": row["updated_at"].isoformat(),
        }
        for row in drafts_result.mappings().all()
    )

    feedback_result = await connection.execute(
        text(
            "SELECT title, concept, workflow_state, content_format, target_platform, language, generated_at "
            "FROM app.creator_ideas WHERE workspace_id = :workspace_id "
            "ORDER BY generated_at DESC LIMIT 30"
        ),
        {"workspace_id": workspace_id},
    )
    previous_ideas = [
        {
            "title": row["title"],
            "concept": row["concept"],
            "feedback": row["workflow_state"],
            "format": row["content_format"],
            "platform": row["target_platform"],
            "language": row["language"],
            "generated_at": row["generated_at"].isoformat(),
        }
        for row in feedback_result.mappings().all()
    ]

    evidence_result = await connection.execute(
        text(
            "SELECT i.id AS item_id, i.title AS story_title, i.topic, i.source_count, "
            "i.evidence_status, i.last_seen_at, p.display_name AS primary_provider, "
            "p.source_family AS primary_source_family, p.coverage_notes AS primary_coverage_notes, "
            "e.id AS evidence_id, e.title AS evidence_title, e.article_url, e.source_domain, "
            "e.provider_key, e.evidence_kind, e.source_country, e.source_language, e.indexed_at, "
            "e.metadata AS evidence_metadata, ep.display_name AS evidence_provider, "
            "ep.source_family AS evidence_source_family, ep.coverage_notes AS evidence_coverage_notes "
            "FROM app.intelligence_items i "
            "JOIN app.intelligence_source_providers p ON p.provider_key = i.source_provider "
            "LEFT JOIN app.intelligence_evidence e "
            "ON e.item_id = i.id AND e.workspace_id = i.workspace_id "
            "LEFT JOIN app.intelligence_source_providers ep ON ep.provider_key = e.provider_key "
            "WHERE i.workspace_id = :workspace_id AND i.workflow_state <> 'dismissed' "
            "AND i.last_seen_at >= now() - interval '30 days' "
            "ORDER BY i.last_seen_at DESC, e.indexed_at DESC NULLS LAST LIMIT 80"
        ),
        {"workspace_id": workspace_id},
    )
    research_by_item: dict[str, dict] = {}
    for row in evidence_result.mappings().all():
        item_key = str(row["item_id"])
        item = research_by_item.setdefault(
            item_key,
            {
                "item_id": item_key,
                "title": row["story_title"],
                "topic": row["topic"],
                "source_count": row["source_count"],
                "evidence_status": row["evidence_status"],
                "primary_provider": row["primary_provider"],
                "primary_source_family": row["primary_source_family"],
                "primary_coverage_notes": row["primary_coverage_notes"],
                "source_families": [],
                "evidence_kinds": [],
                "evidence": [],
                "limitations": [],
                "last_seen_at": row["last_seen_at"].isoformat(),
            },
        )
        if row["evidence_id"] is not None:
            source_family = row["evidence_source_family"] or "unknown"
            evidence_kind = row["evidence_kind"] or "unknown"
            if source_family not in item["source_families"]:
                item["source_families"].append(source_family)
            if evidence_kind not in item["evidence_kinds"]:
                item["evidence_kinds"].append(evidence_kind)
            limitation = row["evidence_coverage_notes"]
            if limitation and limitation not in item["limitations"]:
                item["limitations"].append(limitation)
            item["evidence"].append(
                {
                    "evidence_id": str(row["evidence_id"]),
                    "title": row["evidence_title"],
                    "url": row["article_url"],
                    "domain": row["source_domain"],
                    "provider_key": row["provider_key"],
                    "provider_name": row["evidence_provider"],
                    "source_family": source_family,
                    "evidence_kind": evidence_kind,
                    "source_country": row["source_country"],
                    "source_language": row["source_language"],
                    "metadata": row["evidence_metadata"] or {},
                    "indexed_at": row["indexed_at"].isoformat() if row["indexed_at"] else None,
                }
            )
    research = research_market_context(
        list(research_by_item.values())[:20], profile["audience_regions"], profile["preferred_languages"],
    )
    workspace = {
        "id": str(workspace_row["id"]),
        "name": workspace_row["name"],
        "workspace_type": workspace_row["workspace_type"],
        "default_language": workspace_row["default_language"],
        "timezone": workspace_row["timezone"],
    }
    return profile, workspace, recent_content, previous_ideas, research


@router.get("")
async def list_creator_ideas(
    workspace_id: UUID,
    limit: int = Query(default=20, ge=1, le=50),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "SELECT i.*, COALESCE(source_data.sources, '[]'::jsonb) AS sources "
                "FROM app.creator_ideas i "
                "LEFT JOIN LATERAL ("
                "  SELECT jsonb_agg(jsonb_build_object("
                "    'id', e.id::text, 'title', e.title, 'url', e.article_url, "
                "    'domain', e.source_domain, 'provider_name', p.display_name, "
                "    'provider_key', e.provider_key, "
                "    'source_family', p.source_family, 'evidence_kind', e.evidence_kind, "
                "    'source_country', e.source_country, 'source_language', e.source_language, "
                "    'metadata', e.metadata, 'indexed_at', e.indexed_at"
                "  ) ORDER BY e.indexed_at DESC NULLS LAST) AS sources "
                "  FROM jsonb_array_elements_text(i.source_refs) AS refs(value) "
                "  JOIN app.intelligence_evidence e ON e.id::text = refs.value "
                "    AND e.workspace_id = i.workspace_id "
                "  JOIN app.intelligence_source_providers p ON p.provider_key = e.provider_key"
                ") source_data ON TRUE "
                "WHERE i.workspace_id = :workspace_id AND i.workflow_state <> 'dismissed' "
                "AND (i.expires_at IS NULL OR i.expires_at > now() OR i.workflow_state IN ('saved','converted')) "
                "ORDER BY i.generated_at DESC, i.priority_score DESC LIMIT :limit"
            ),
            {"workspace_id": workspace_id, "limit": limit},
        )
        rows = result.mappings().all()
    return {"ideas": [_idea_payload(row) for row in rows]}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_personalised_ideas(
    payload: GenerateIdeasRequest,
    request: Request,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    if payload.consent is not True:
        raise HTTPException(status_code=422, detail="Confirm the AI data-sharing notice before generating ideas.")

    api_key = settings.openai_api_key.get_secret_value().strip() if settings.openai_api_key else ""
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Personalised AI ideas are not enabled on this deployment yet.",
        )

    await enforce_rate_limit(
        request, "ai_ideas_hourly", limit=3, window_seconds=3600, identity=user.id
    )
    await enforce_rate_limit(
        request,
        "ai_ideas_daily",
        limit=settings.ai_user_daily_generation_limit,
        window_seconds=86400,
        identity=user.id,
    )

    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        profile, workspace, recent_content, previous_ideas, research = await _load_generation_context(
            connection, payload.workspace_id
        )
        can_edit = await connection.scalar(
            text("SELECT app.can_edit_workspace(:workspace_id)"),
            {"workspace_id": payload.workspace_id},
        )
        if not can_edit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You need workspace editing permission to generate personalised ideas.",
            )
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
                "workspace_id": payload.workspace_id,
                "daily_limit": settings.ai_daily_generation_limit,
            },
        )
        requests_used = reservation.scalar_one_or_none()
        if requests_used is None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="This workspace has reached its daily AI request limit. Please try again after the daily reset.",
            )

    consented_at = datetime.now(UTC).isoformat()
    # Request-scoped notes only; never persist the raw list in idea metadata.
    profile = {**profile, "creator_reported_questions": [
        {"ref": index, "question": question}
        for index, question in enumerate(payload.reported_questions, start=1)
    ]}
    try:
        generated: AIIdeaGenerationResult = await generate_creator_ideas(
            profile=profile,
            workspace=workspace,
            recent_content=recent_content,
            previous_ideas=previous_ideas,
            research=research,
            count=payload.count,
            current_date=datetime.now(UTC).date().isoformat(),
            api_key=api_key,
            model=settings.openai_model,
            max_output_tokens=settings.ai_max_output_tokens,
        )
    except AIProviderError as exc:
        await _mark_generation_failed(payload.workspace_id, user.id)
        errors = {
            "provider_auth_failed": (503, "The AI provider credentials need to be checked by the administrator."),
            "provider_rate_limited": (503, "The AI provider is temporarily rate-limited. Please try again later."),
            "provider_timeout": (504, "Idea generation took too long. Please try again."),
            "provider_unavailable": (502, "The AI provider is temporarily unavailable."),
            "provider_request_rejected": (502, "The AI provider rejected this idea request."),
            "content_refused": (422, "This request could not be processed. Please review your profile and try again."),
            "incomplete_response": (502, "The AI provider returned an incomplete idea set."),
            "invalid_structured_output": (502, "The AI provider returned ideas in an invalid format."),
            "invalid_provider_response": (502, "The AI provider returned an unreadable response."),
            "empty_response": (502, "The AI provider did not return any ideas."),
        }
        code, message = errors.get(exc.code, (502, "Idea generation failed. Please try again."))
        raise HTTPException(status_code=code, detail=message) from exc

    allowed_platforms = set(profile["preferred_platforms"])
    allowed_formats = set(profile["preferred_formats"])
    allowed_languages = set(profile["preferred_languages"])
    evidence_by_id = {
        evidence["evidence_id"]: evidence
        for item in research
        for evidence in item["evidence"]
    }
    valid_source_ids = set(evidence_by_id)
    seen_titles: set[str] = set()
    gap_context = build_gap_context(recent_content, previous_ideas, profile["content_pillars"])
    history_titles = [item["title"] for item in gap_context["history"]]
    batch_history: list[dict] = []
    usable_ideas = []
    for idea in generated.ideas.ideas:
        normalised_title = _normalise(idea.title)
        if (
            normalised_title in seen_titles
            or repeats_title(idea.title, history_titles)
        ):
            continue
        if (
            idea.target_platform not in allowed_platforms
            or idea.content_format not in allowed_formats
            or idea.language not in allowed_languages
        ):
            continue
        gap = assess_gap(
            idea.gap_plan, title=idea.title, concept=idea.concept, unique_angle=idea.unique_angle,
            context=gap_context, batch_history=batch_history, model_originality=idea.originality_score,
        )
        if gap["duplicate"]:
            continue
        seen_titles.add(normalised_title)
        history_titles.append(idea.title)
        batch_history.append({"ref": f"b{len(batch_history) + 1}", "title": idea.title, "angle": idea.concept})
        source_refs = [ref for ref in idea.source_refs if ref in valid_source_ids][:8]
        referenced_evidence = [evidence_by_id[ref] for ref in source_refs]
        evidence_status, family_counts = _summarise_evidence(
            referenced_evidence, idea.opportunity_type
        )
        assessment = rank_opportunity(
            relevance=idea.relevance_score,
            audience_value=idea.audience_value_score,
            originality=gap["adjusted_originality"],
            freshness=idea.freshness_score,
            effort=idea.content_effort,
            opportunity_type=idea.opportunity_type,
            evidence=referenced_evidence,
        )
        priority_score = assessment["priority"]
        audience_assessment = build_audience_assessment(
            idea.audience_plan, reported_questions=payload.reported_questions, evidence=referenced_evidence,
        )
        usable_ideas.append(
            {
                "idea": idea,
                "source_refs": source_refs,
                "source_family_counts": family_counts,
                "evidence_status": evidence_status,
                "priority_score": priority_score,
                "opportunity_assessment": assessment,
                "audience_assessment": audience_assessment,
                "content_gap_assessment": gap,
            }
        )
    if not usable_ideas:
        await _mark_generation_failed(payload.workspace_id, user.id)
        raise HTTPException(
            status_code=502,
            detail="No generated suggestions passed your saved preferences and originality checks. Please review your profile and try again.",
        )

    batch_id = uuid4()
    generated_at = datetime.now(UTC)
    idea_rows = []
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        for rank, entry in enumerate(
            sorted(usable_ideas, key=lambda item: item["priority_score"], reverse=True)[:payload.count],
            start=1,
        ):
            idea = entry["idea"]
            idea_id = uuid4()
            metadata = {
                "opportunity_assessment": entry["opportunity_assessment"],
                "audience_assessment": entry["audience_assessment"],
                "content_gap_assessment": entry["content_gap_assessment"],
                "generation": {
                    "provider": "openai",
                    "model": generated.model,
                    "prompt_version": IDEA_PROMPT_VERSION,
                    "response_id": generated.response_id,
                    "consent_recorded_at": consented_at,
                    "consent_notice_version": "creator-ideas-v2-audience-questions",
                    "generated_at": generated_at.isoformat(),
                    "usage": {
                        "input_tokens": generated.input_tokens,
                        "output_tokens": generated.output_tokens,
                    },
                    "research_context_items": len(research),
                    "recent_content_items": len(recent_content),
                    "previous_ideas_considered": len(previous_ideas),
                }
            }
            await connection.execute(
                text(
                    "INSERT INTO app.creator_ideas "
                    "(id, workspace_id, created_by, generation_batch_id, batch_rank, title, concept, "
                    "why_it_fits, audience_value, audience_problem, unique_angle, practical_takeaway, "
                    "risks_and_caveats, regional_relevance, opportunity_type, perspective_tags, content_effort, "
                    "content_format, target_platform, language, hook, timing_reason, source_refs, "
                    "evidence_status, source_family_counts, relevance_score, freshness_score, confidence_score, "
                    "priority_score, workflow_state, metadata, generated_at, expires_at) "
                    "VALUES (:id, :workspace_id, :created_by, :batch_id, :rank, :title, :concept, "
                    ":why_it_fits, :audience_value, :audience_problem, :unique_angle, :practical_takeaway, "
                    ":risks_and_caveats, :regional_relevance, :opportunity_type, CAST(:perspective_tags AS JSONB), "
                    ":content_effort, :content_format, :target_platform, :language, :hook, :timing_reason, "
                    "CAST(:source_refs AS JSONB), :evidence_status, CAST(:source_family_counts AS JSONB), "
                    ":relevance, :freshness, :confidence, :priority, 'suggested', CAST(:metadata AS JSONB), "
                    ":generated_at, :expires_at)"
                ),
                {
                    "id": idea_id,
                    "workspace_id": payload.workspace_id,
                    "created_by": user.id,
                    "batch_id": batch_id,
                    "rank": rank,
                    "title": idea.title,
                    "concept": idea.concept,
                    "why_it_fits": idea.why_it_fits,
                    "audience_value": idea.audience_value,
                    "audience_problem": idea.audience_problem,
                    "unique_angle": idea.unique_angle,
                    "practical_takeaway": idea.practical_takeaway,
                    "risks_and_caveats": idea.risks_and_caveats,
                    "regional_relevance": idea.regional_relevance,
                    "opportunity_type": idea.opportunity_type,
                    "perspective_tags": json.dumps(idea.perspective_tags, ensure_ascii=False),
                    "content_effort": idea.content_effort,
                    "content_format": idea.content_format,
                    "target_platform": idea.target_platform,
                    "language": idea.language,
                    "hook": idea.hook,
                    "timing_reason": idea.timing_reason,
                    "source_refs": json.dumps(entry["source_refs"]),
                    "evidence_status": entry["evidence_status"],
                    "source_family_counts": json.dumps(entry["source_family_counts"]),
                    "relevance": idea.relevance_score,
                    "freshness": idea.freshness_score,
                    "confidence": idea.confidence_score,
                    "priority": entry["priority_score"],
                    "metadata": json.dumps(metadata, ensure_ascii=False),
                    "generated_at": generated_at,
                    "expires_at": generated_at + timedelta(days=14),
                },
            )
            idea_rows.append(
                {
                    "id": str(idea_id),
                    "batch_rank": rank,
                    "title": idea.title,
                    "concept": idea.concept,
                    "why_it_fits": idea.why_it_fits,
                    "audience_value": idea.audience_value,
                    "audience_problem": idea.audience_problem,
                    "unique_angle": idea.unique_angle,
                    "practical_takeaway": idea.practical_takeaway,
                    "risks_and_caveats": idea.risks_and_caveats,
                    "regional_relevance": idea.regional_relevance,
                    "opportunity_type": idea.opportunity_type,
                    "perspective_tags": idea.perspective_tags,
                    "content_effort": idea.content_effort,
                    "content_format": idea.content_format,
                    "target_platform": idea.target_platform,
                    "language": idea.language,
                    "hook": idea.hook,
                    "timing_reason": idea.timing_reason,
                    "source_refs": entry["source_refs"],
                    "source_family_counts": entry["source_family_counts"],
                    "evidence_status": entry["evidence_status"],
                    "relevance_score": idea.relevance_score,
                    "freshness_score": idea.freshness_score,
                    "confidence_score": idea.confidence_score,
                    "priority_score": entry["priority_score"],
                    "opportunity_assessment": entry["opportunity_assessment"],
                    "audience_assessment": entry["audience_assessment"],
                    "content_gap_assessment": entry["content_gap_assessment"],
                    "workflow_state": "suggested",
                }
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
                "workspace_id": payload.workspace_id,
                "input_tokens": generated.input_tokens,
                "output_tokens": generated.output_tokens,
            },
        )

    return {
        "generation_batch_id": str(batch_id),
        "ideas": idea_rows,
        "usage": {
            "model": generated.model,
            "input_tokens": generated.input_tokens,
            "output_tokens": generated.output_tokens,
            "requests_used_today": requests_used,
            "daily_limit": settings.ai_daily_generation_limit,
            "requests_remaining_today": max(settings.ai_daily_generation_limit - requests_used, 0),
        },
        "message": f"Created {len(idea_rows)} personalised ideas from your profile and workspace history.",
    }


@router.patch("/{idea_id}")
async def update_creator_idea(
    idea_id: UUID,
    workspace_id: UUID,
    state: str = Query(pattern="^(saved|dismissed)$"),
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        result = await connection.execute(
            text(
                "UPDATE app.creator_ideas SET workflow_state = :state, updated_at = now() "
                "WHERE id = :idea_id AND workspace_id = :workspace_id "
                "AND workflow_state IN ('suggested','saved') RETURNING id"
            ),
            {"idea_id": idea_id, "workspace_id": workspace_id, "state": state},
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(status_code=404, detail="Idea not found or no longer available.")
    return {"success": True, "workflow_state": state}


@router.post("/{idea_id}/convert", status_code=status.HTTP_201_CREATED)
async def convert_idea_to_brief(
    idea_id: UUID,
    workspace_id: UUID,
    user: AuthenticatedUser = Depends(require_authenticated_csrf),
) -> dict:
    brief_id = uuid4()
    async with engine.begin() as connection:
        await set_user_context(connection, user.id)
        can_edit = await connection.scalar(
            text("SELECT app.can_edit_workspace(:workspace_id)"),
            {"workspace_id": workspace_id},
        )
        if not can_edit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You need workspace editing permission to use this idea.",
            )
        result = await connection.execute(
            text(
                "SELECT title, concept, audience_value, why_it_fits, content_format, "
                "target_platform, language, workflow_state, audience_problem, unique_angle, "
                "practical_takeaway, risks_and_caveats, regional_relevance, opportunity_type, "
                "perspective_tags, hook, timing_reason, evidence_status, source_refs, expires_at, metadata "
                "FROM app.creator_ideas WHERE id = :idea_id AND workspace_id = :workspace_id "
                "FOR UPDATE"
            ),
            {"idea_id": idea_id, "workspace_id": workspace_id},
        )
        idea = result.mappings().first()
        if idea is None:
            raise HTTPException(status_code=404, detail="Idea not found.")
        if idea["workflow_state"] not in ("suggested", "saved"):
            raise HTTPException(status_code=409, detail="This idea has already been used or dismissed.")
        if idea["expires_at"] and idea["expires_at"] <= datetime.now(UTC) and idea["workflow_state"] == "suggested":
            raise HTTPException(status_code=409, detail="This suggestion has expired. Generate updated ideas.")
        evidence_result = await connection.execute(
            text(
                "SELECT e.id, e.title, e.article_url, e.source_domain, e.evidence_kind, "
                "e.source_country, e.source_language, e.indexed_at "
                "FROM app.intelligence_evidence e "
                "JOIN jsonb_array_elements_text(CAST(:source_refs AS JSONB)) AS refs(value) "
                "ON e.id::text = refs.value "
                "WHERE e.workspace_id = :workspace_id LIMIT 8"
            ),
            {"source_refs": json.dumps(idea["source_refs"] or []), "workspace_id": workspace_id},
        )
        evidence = [
            {
                "id": str(row["id"]),
                "title": row["title"],
                "url": row["article_url"],
                "domain": row["source_domain"],
                "kind": row["evidence_kind"],
                "source_country": row["source_country"],
                "source_language": row["source_language"],
                "indexed_at": row["indexed_at"].isoformat() if row["indexed_at"] else None,
            }
            for row in evidence_result.mappings().all()
        ]
        research_context = {
            "origin_idea_id": str(idea_id),
            "audience_problem": idea["audience_problem"],
            "audience_assessment": (idea["metadata"] or {}).get("audience_assessment"),
            "content_gap_assessment": (idea["metadata"] or {}).get("content_gap_assessment"),
            "unique_angle": idea["unique_angle"],
            "practical_takeaway": idea["practical_takeaway"],
            "risks_and_caveats": idea["risks_and_caveats"],
            "regional_relevance": idea["regional_relevance"],
            "opportunity_type": idea["opportunity_type"],
            "perspective_tags": idea["perspective_tags"] or [],
            "suggested_hook": idea["hook"],
            "timing_reason": idea["timing_reason"],
            "evidence_status": idea["evidence_status"] if evidence else "no_attached_evidence",
            "evidence": evidence,
            "limitations": "Source metadata only; linked articles have not been independently verified. Recheck time-sensitive claims before publication.",
        }
        topic = f"{idea['title']}\n\n{idea['concept']}"
        objective = idea["audience_value"] or idea["why_it_fits"]
        await connection.execute(
            text(
                "INSERT INTO app.content_briefs "
                "(id, workspace_id, created_by, objective, topic, content_format, target_platform, language, creative_direction) "
                "VALUES (:id, :workspace_id, :created_by, :objective, :topic, :content_format, :target_platform, :language, CAST(:creative_direction AS JSONB))"
            ),
            {
                "id": brief_id,
                "workspace_id": workspace_id,
                "created_by": user.id,
                "objective": objective[:500],
                "topic": topic[:2000],
                "creative_direction": json.dumps({"research_context": research_context}, ensure_ascii=False),
                "content_format": idea["content_format"],
                "target_platform": idea["target_platform"],
                "language": idea["language"],
            },
        )
        await connection.execute(
            text(
                "UPDATE app.creator_ideas SET workflow_state = 'converted', updated_at = now() "
                "WHERE id = :idea_id AND workspace_id = :workspace_id"
            ),
            {"idea_id": idea_id, "workspace_id": workspace_id},
        )
    return {
        "brief": {
            "id": str(brief_id),
            "topic": topic,
            "content_format": idea["content_format"],
            "target_platform": idea["target_platform"],
            "language": idea["language"],
            "message": "This idea is now in your saved ideas library. Review it and choose when to generate a draft.",
        }
    }
