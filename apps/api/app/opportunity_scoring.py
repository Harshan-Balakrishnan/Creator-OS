"""Conservative, versioned editorial ranking; never a fact or reach verifier."""
from collections.abc import Iterable
from datetime import UTC, datetime

from app.content_gap import tokens
from app.source_reliability import assess_evidence

SCORING_VERSION = "opportunity-v2"
TIME_DEPENDENT_TYPES = frozenset({"timely", "industry_shift", "data_story"})


def title_tokens(title: str) -> set[str]:
    return set(tokens(title))


def repeats_title(title: str, history: Iterable[str]) -> bool:
    # Conservative lexical check only; not a semantic or global originality test.
    candidate = title_tokens(title)
    if not candidate:
        return True
    for old in history:
        previous = title_tokens(old)
        if candidate == previous:
            return True
        if min(len(candidate), len(previous)) >= 4:
            if len(candidate & previous) / len(candidate | previous) >= 0.8:
                return True
    return False


def rank_opportunity(
    *,
    relevance: int,
    audience_value: int,
    originality: int,
    freshness: int,
    effort: str,
    opportunity_type: str,
    evidence: list[dict],
    now: datetime | None = None,
) -> dict:
    """Calculate priority from editorial estimates, with source-type limitations.

    Evidence categories are based on accepted workspace references, not model
    confidence or popularity. Their presence does not establish claim support.
    """
    kinds = {item.get("evidence_kind") for item in evidence}
    feasibility = {"low": 100, "medium": 60, "high": 25}[effort]
    time_dependent = opportunity_type in TIME_DEPENDENT_TYPES
    reliability = assess_evidence(evidence, now=now or datetime.now(UTC))
    if opportunity_type == "data_story":
        has_relevant_source_type = reliability["usable_official_observations"] > 0
    else:
        has_relevant_source_type = bool(
            reliability["recent_news_leads"] or reliability["recent_preprint_leads"]
        )
    limited_timely_evidence = time_dependent and not has_relevant_source_type
    # Historical data and social samples cannot establish a current event.
    timing = 0 if limited_timely_evidence else freshness
    if opportunity_type == "data_story":
        # An indicator observation can be useful without being a current trend.
        timing = 0

    components = {
        "relevance": relevance,
        "audience_value": audience_value,
        "originality": originality,
        "timeliness": timing,
        "feasibility": feasibility,
    }
    weights = {
        "relevance": 35,
        "audience_value": 25,
        "originality": 25,
        "timeliness": 10,
        "feasibility": 5,
    }
    raw = round(sum(components[key] * weight for key, weight in weights.items()) / 100)
    priority = min(raw, 59) if limited_timely_evidence else raw

    return {
        "version": SCORING_VERSION,
        "priority": priority,
        "components": components,
        "weights": weights,
        "evidence_kinds": sorted(kind for kind in kinds if isinstance(kind, str)),
        "source_type_gate": "limited" if limited_timely_evidence else (
            "type_present" if time_dependent else "not_required_for_ranking"
        ),
        "claim_verification": "not_performed",
        "source_reliability": reliability,
        "priority_cap": 59 if limited_timely_evidence else None,
    }
