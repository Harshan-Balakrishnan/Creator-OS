"""Bounded research rotation and market metadata, not audience measurement."""

from dataclasses import dataclass

MAX_SCAN_QUERIES = 24
GLOBAL_LABELS = {"global", "world", "worldwide"}
MARKET_ALIASES = {
    "sri lanka": {"sri lanka", "lka"},
    "united kingdom": {"united kingdom", "uk", "gbr"},
    "united states": {"united states", "usa", "us", "united states of america"},
    "india": {"india", "ind"},
    "south asia": {"south asia", "sas"},
}
LANGUAGE_LABELS = dict(zip(
    ("english", "sinhala", "tamil", "spanish", "french", "german", "portuguese",
     "arabic", "hindi", "chinese", "japanese", "korean", "russian", "indonesian",
     "turkish", "swahili", "bengali", "urdu", "italian", "dutch", "vietnamese", "thai"),
    ("en", "si", "ta", "es", "fr", "de", "pt", "ar", "hi", "zh", "ja", "ko",
     "ru", "id", "tr", "sw", "bn", "ur", "it", "nl", "vi", "th"),
    strict=True,
))


def normalise_label(value: str) -> str:
    return " ".join(value.casefold().split())


def market_key(value: str) -> str:
    label = normalise_label(value)
    if label in GLOBAL_LABELS or label == "wld":
        return "global"
    return next((key for key, aliases in MARKET_ALIASES.items() if label in aliases), label)


def language_key(value: str) -> str:
    label = normalise_label(value)
    return LANGUAGE_LABELS.get(label, label)


@dataclass(frozen=True)
class ResearchQuery:
    provider: str
    topic: str
    region: str | None = None
    language: str | None = None


def _rotate(values: list, offset: int) -> list:
    if not values:
        return []
    start = offset % len(values)
    return values[start:] + values[:start]


def build_scan_plan(
    topics: list[str], regions: list[str], languages: list[str], *, sequence: int,
    max_queries: int = MAX_SCAN_QUERIES,
) -> list[ResearchQuery]:
    """Interleave providers and topics; rotate every configured region/language.

    This is a bounded sampling plan, not a guarantee of complete coverage.
    """
    topics = _rotate(topics[:5], sequence)
    regions = regions[:10]
    languages = languages[:12]
    # Rotate the full cross-product, rather than rotating both axes together.
    pairs = _rotate([(r, lang) for r in regions for lang in languages], sequence)
    social_languages = _rotate(languages, sequence)
    providers = _rotate(["gdelt_doc", "bluesky_public", "worldbank_api", "arxiv_api"], sequence)
    queues = []
    for topic in topics:
        per_provider = {
            "gdelt_doc": [ResearchQuery("gdelt_doc", topic, r, lang) for r, lang in pairs],
            "bluesky_public": [ResearchQuery("bluesky_public", topic, language=lang)
                               for lang in social_languages],
            "worldbank_api": [ResearchQuery("worldbank_api", topic)],
            "arxiv_api": [ResearchQuery("arxiv_api", topic, language="en")] if "en" in languages else [],
        }
        queues.append([per_provider[key] for key in providers])
    plan = []
    for depth in range(max((len(q) for group in queues for q in group), default=0)):
        for group in queues:
            for queue in group:
                if depth < len(queue):
                    plan.append(queue[depth])
                    if len(plan) >= max_queries:
                        return plan
    return plan


def market_coverage(markets: list[str], languages: list[str], records: list[dict]) -> dict:
    """Match only observed publisher labels and indicator geographies.

    Neither a publisher location nor a search language establishes audience reach.
    """
    market_rows = []
    for label in markets:
        key = market_key(label)
        # Global is an unfiltered research scope, never a local audience match.
        news = official = 0
        if key != "global":
            for record in records:
                country = market_key(record.get("source_country") or "")
                if country != key:
                    continue
                if record.get("provider_key") == "gdelt_doc":
                    news += record.get("records", 1)
                elif record.get("provider_key") == "worldbank_api":
                    official += record.get("records", 1)
        market_rows.append({
            "market": label,
            "publisher_records": news,
            "indicator_records": official,
            "status": "global_scope" if key == "global" else (
                "metadata_observed" if news or official else "no_matching_metadata"
            ),
        })
    language_rows = []
    for label in languages:
        matches = [
            record for record in records
            if language_key(record.get("source_language") or "") == language_key(label)
        ]
        language_rows.append({
            "language": label,
            "records": sum(record.get("records", 1) for record in matches),
        })
    return {
        "markets": market_rows,
        "languages": language_rows,
        "note": "Publisher location, indicator geography and source language are metadata, not event location, audience reach or demand. Missing metadata is not proof of no activity.",
    }


def research_market_context(research: list[dict], markets: list[str], languages: list[str]) -> list[dict]:
    """Annotate each discovery without inferring geographic audience demand."""
    for item in research:
        item["market_context"] = market_coverage(markets, languages, item.get("evidence", []))
    return research
