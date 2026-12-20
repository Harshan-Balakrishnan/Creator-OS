"""Metadata-based evidence assessment, never a claim-verification service."""

import math
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

RELIABILITY_VERSION = "source-reliability-v1"
NEWS_MAX_AGE_DAYS = 14
PREPRINT_MAX_AGE_DAYS = 90

# Connector-specific policy, not a ranking of publishers or a certification.
SOURCE_POLICIES = {
    "gdelt_doc": ("news_article", "news_index_lead", None),
    "bluesky_public": ("social_aggregate", "conversation_signal", "bsky.app"),
    "arxiv_api": ("research_preprint", "unreviewed_research_lead", "arxiv.org"),
    "worldbank_api": ("official_data", "official_periodic_observation", "api.worldbank.org"),
}


def _parse_date(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(value, datetime) or value.utcoffset() is None:
        return None
    return value.astimezone(UTC)


def _url_parts(value):
    if not isinstance(value, str) or not value or any(
        char.isspace() or ord(char) < 32 for char in value
    ):
        return None
    try:
        parts = urlsplit(value)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or "\\" in value
        ):
            return None
        if parts.port is not None and parts.port not in {80, 443}:
            return None
        return parts
    except ValueError:
        return None


def _domain(value):
    return value.casefold().rstrip(".").removeprefix("www.") if isinstance(value, str) else ""


def _headline(value):
    return " ".join(re.findall(r"\w+", str(value or "").casefold()))


def assess_source(item: dict, *, now: datetime) -> dict:
    provider = item.get("provider_key")
    kind = item.get("evidence_kind")
    policy = SOURCE_POLICIES.get(provider) if isinstance(provider, str) else None
    parts = _url_parts(item.get("url"))
    host = _domain(parts.hostname) if parts else ""
    issues = []
    category = "unknown_or_inconsistent"
    if not policy or kind != policy[0]:
        issues.append("unknown_provider_or_kind_mismatch")
    if not parts or host != _domain(item.get("domain")):
        issues.append("invalid_url_or_domain_mismatch")
    if policy and policy[2] and (
        not parts or parts.scheme != "https" or parts.hostname != policy[2]
    ):
        issues.append("unexpected_provider_host")
    provenance_consistent = not issues
    date_basis = "unknown"
    recency = "unknown"
    usable_observation = False
    date = _parse_date(item.get("indexed_at"))
    metadata = item.get("metadata")
    metadata = metadata if isinstance(metadata, dict) else {}
    if provenance_consistent:
        category = policy[1]
        if kind in {"news_article", "research_preprint"}:
            date_basis = "index_timestamp" if kind == "news_article" else "preprint_publication"
            max_age = NEWS_MAX_AGE_DAYS if kind == "news_article" else PREPRINT_MAX_AGE_DAYS
            if date is None:
                issues.append("missing_or_invalid_timestamp")
            elif date > now:
                recency = "future_timestamp"
                issues.append("future_timestamp")
            elif now - date > timedelta(days=max_age):
                recency = "older_lead"
            else:
                recency = "recent_lead"
        elif kind == "official_data":
            date_basis = "observation_year"
            year = metadata.get("data_year")
            value = metadata.get("value")
            valid_year = (
                isinstance(year, str) and len(year) == 4 and year.isascii()
                and year.isdigit() and 1900 <= int(year) <= now.year
            )
            valid_value = (
                isinstance(value, (int, float)) and not isinstance(value, bool)
                and math.isfinite(value)
            )
            indicator = metadata.get("indicator_id")
            country = metadata.get("country_or_region_code")
            expected_path = f"/v2/country/{country}/indicator/{indicator}"
            valid_series = (
                isinstance(indicator, str) and bool(re.fullmatch(r"[A-Z0-9.]+", indicator))
                and isinstance(country, str) and bool(re.fullmatch(r"[A-Z0-9]{3}", country))
                and parts.path == expected_path
            )
            usable_observation = bool(valid_year and valid_value and valid_series)
            if not usable_observation:
                issues.append("incomplete_or_inconsistent_indicator")
            recency = "periodic_not_live"
        else:
            date_basis = "social_sample_timestamp"
            recency = "not_a_trend_measure"
    return {
        "evidence_id": str(item.get("evidence_id") or item.get("id") or ""),
        "category": category,
        "provenance_consistent": provenance_consistent,
        "date_basis": date_basis,
        "recency": recency,
        "usable_official_observation": usable_observation,
        "issues": issues,
        "claim_verification": "not_performed",
    }


def assess_evidence(evidence: list[dict], *, now: datetime) -> dict:
    records = [assess_source(item, now=now) for item in evidence]
    news_domains = set()
    headline_domains: dict[str, set[str]] = {}
    recent_news = recent_preprints = observations = 0
    for item, record in zip(evidence, records, strict=True):
        if not record["provenance_consistent"]:
            continue
        category = record["category"]
        if category == "news_index_lead":
            domain = _domain(item.get("domain"))
            news_domains.add(domain)
            title = _headline(item.get("title"))
            if title:
                headline_domains.setdefault(title, set()).add(domain)
            if record["recency"] == "recent_lead":
                recent_news += 1
        elif category == "unreviewed_research_lead" and record["recency"] == "recent_lead":
            recent_preprints += 1
        elif record["usable_official_observation"]:
            observations += 1

    # Exact normalized headline matching can flag possible syndication.
    # It cannot establish either duplication or independent reporting.
    repeated_headlines = sum(len(domains) > 1 for domains in headline_domains.values())
    return {
        "version": RELIABILITY_VERSION,
        "assessed_at": now.isoformat(),
        "records": records,
        "consistent_records": sum(record["provenance_consistent"] for record in records),
        "inconsistent_records": sum(not record["provenance_consistent"] for record in records),
        "news_publisher_domains": len(news_domains),
        "possible_syndicated_headlines": repeated_headlines,
        "recent_news_leads": recent_news,
        "recent_preprint_leads": recent_preprints,
        "usable_official_observations": observations,
        "claim_verification": "not_performed",
        "independent_corroboration": "not_established",
    }
