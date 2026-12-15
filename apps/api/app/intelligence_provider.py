# ruff: noqa: I001
import hashlib
import json
import re
from datetime import UTC, datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen


GDELT_LANGUAGE_NAMES = {
    "en": "English", "si": "Sinhala", "ta": "Tamil", "es": "Spanish",
    "fr": "French", "de": "German", "pt": "Portuguese", "ar": "Arabic",
    "hi": "Hindi", "zh": "Chinese", "ja": "Japanese", "ko": "Korean",
    "ru": "Russian", "id": "Indonesian", "tr": "Turkish", "sw": "Swahili",
    "bn": "Bengali", "ur": "Urdu", "it": "Italian", "nl": "Dutch",
    "vi": "Vietnamese", "th": "Thai",
}


def _domain(url: str) -> str:
    from urllib.parse import urlparse
    return (urlparse(url).hostname or "").lower()[:255]


def _story_key(title: str) -> str:
    normalised = "".join(char if char.isalnum() or char.isspace() else " " for char in title.casefold())
    normalised = " ".join(normalised.split())
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def _http_json(url: str, user_agent: str) -> dict:
    request = Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError("source_unavailable")
        payload = json.loads(response.read(1_500_000))
    if not isinstance(payload, dict):
        raise RuntimeError("invalid_source_response")
    return payload


BROAD_REGION_CONTEXTS = {
    "africa", "asia", "europe", "north america", "south america", "oceania",
    "middle east", "south asia", "southeast asia", "east asia", "central asia",
    "latin america", "central america", "caribbean",
}


def _gdelt_region_query(topic: str, region: str) -> tuple[str, str, str | None]:
    cleaned_region = " ".join(region.casefold().split())
    if not cleaned_region or cleaned_region == "global":
        return topic, "global_unfiltered", None
    if cleaned_region in BROAD_REGION_CONTEXTS:
        return f'{topic} "{region.strip()}"', "region_query_context_only", None
    country_slug = re.sub(r"[^a-z0-9]", "", cleaned_region)
    if not country_slug:
        return topic, "region_unrecognised_not_applied", None
    return f"{topic} sourcecountry:{country_slug}", "publisher_country_filter", country_slug


def search_gdelt(topic: str, language: str, limit: int = 10, region: str = "global") -> list[dict]:
    # GDELT returns news-index metadata; article text is not ingested.
    query, geography_mode, country_filter = _gdelt_region_query(topic, region)
    params = urlencode({
        "query": query,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": min(max(limit, 1), 20),
        "sort": "DateDesc",
        "sourcelang": GDELT_LANGUAGE_NAMES[language],
    })
    payload = _http_json(
        f"https://api.gdeltproject.org/api/v2/doc/doc?{params}",
        "CreatorOS/0.2 (+https://github.com/Harshan-Balakrishnan/Creator-OS)",
    )
    results = []
    for article in payload.get("articles", [])[:20]:
        url = article.get("url")
        title = re.sub(r"\s+", " ", str(article.get("title", ""))).strip()
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            continue
        if len(title) < 3 or len(title) > 600:
            continue
        indexed_at = None
        date_text = article.get("seendate")
        if isinstance(date_text, str):
            try:
                indexed_at = datetime.strptime(date_text, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
            except ValueError:
                pass
        results.append({
            "provider_key": "gdelt_doc",
            "evidence_kind": "news_article",
            "title": title,
            "url": url[:2048],
            "domain": _domain(url),
            "story_key": _story_key(title),
            "indexed_at": indexed_at,
            "source_country": str(article.get("sourcecountry") or "")[:80] or None,
            "source_language": str(article.get("language") or language)[:12],
            "metadata": {
                "signal_type": "news_index_result",
                "region_query": region,
                "geography_mode": geography_mode,
                "sourcecountry_filter": country_filter,
                "publisher_country_is_reported_metadata": True,
                "story_location_is_not_verified": True,
            },
        })
    return results


def search_bluesky(topic: str, language: str, limit: int = 100) -> list[dict]:
    # Store only aggregate sample metadata, never post text, handles or author identifiers.
    params = urlencode({
        "q": topic,
        "sort": "latest",
        "limit": min(max(limit, 1), 100),
        "lang": language,
    })
    payload = _http_json(
        f"https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts?{params}",
        "CreatorOS/0.2 (+https://github.com/Harshan-Balakrishnan/Creator-OS)",
    )
    posts = payload.get("posts", [])
    if not isinstance(posts, list) or not posts:
        return []
    post_dates = []
    for post in posts:
        record = post.get("record") if isinstance(post, dict) else None
        date_text = record.get("createdAt") if isinstance(record, dict) else None
        if not date_text and isinstance(post, dict):
            date_text = post.get("indexedAt")
        if isinstance(date_text, str):
            try:
                post_dates.append(datetime.fromisoformat(date_text.replace("Z", "+00:00")))
            except ValueError:
                pass
    query_url = "https://bsky.app/search?" + urlencode({"q": topic})
    sample_size = min(len(posts), 100)
    social_key = _story_key(f"bluesky-public-discussion|{topic}|{language}")
    return [{
        "provider_key": "bluesky_public",
        "evidence_kind": "social_aggregate",
        "title": f"Public Bluesky discussion sample for: {topic}"[:600],
        "url": query_url[:2048],
        "domain": "bsky.app",
        "story_key": social_key,
        "indexed_at": max(post_dates) if post_dates else datetime.now(UTC),
        "source_country": None,
        "source_language": language,
        "metadata": {
            "signal_type": "public_social_discussion_sample",
            "sample_size": sample_size,
            "oldest_sample_post_at": min(post_dates).isoformat() if post_dates else None,
            "newest_sample_post_at": max(post_dates).isoformat() if post_dates else None,
            "geographic_coverage": "unknown_global_public_sample",
            "representative_poll": False,
            "post_text_retained": False,
            "author_identifiers_retained": False,
            "interpretation": "A bounded public search sample, not total platform volume or a representative measure of public opinion.",
        },
    }]


def search_arxiv(topic: str, limit: int = 5) -> list[dict]:
    # arXiv metadata is sampled once per topic per scan; papers are preprints unless independently verified.
    query = f'all:"{topic}"'
    params = urlencode({
        "search_query": query,
        "start": 0,
        "max_results": min(max(limit, 1), 10),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    request = Request(
        f"https://export.arxiv.org/api/query?{params}",
        headers={
            "User-Agent": "CreatorOS/0.2 (+https://github.com/Harshan-Balakrishnan/Creator-OS)",
            "Accept": "application/atom+xml",
        },
    )
    with urlopen(request, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError("source_unavailable")
        xml_payload = response.read(1_500_000)
    xml_text = xml_payload.decode("utf-8", errors="replace")

    def atom_text(entry: str, tag: str) -> str:
        match = re.search(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", entry, flags=re.DOTALL)
        if not match:
            return ""
        raw_text = re.sub(r"<[^>]+>", "", match.group(1))
        return (raw_text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&#39;', "'")).strip()

    results = []
    entries = re.findall(r"<entry(?:\s[^>]*)?>(.*?)</entry>", xml_text, flags=re.DOTALL)
    for entry in entries[:10]:
        title = re.sub(r"\s+", " ", atom_text(entry, "title")).strip()
        article_url = atom_text(entry, "id")
        published = atom_text(entry, "published")
        if not title or len(title) > 600 or not article_url.startswith("https://arxiv.org/abs/"):
            continue
        indexed_at = None
        if published:
            try:
                indexed_at = datetime.fromisoformat(published.replace("Z", "+00:00"))
            except ValueError:
                pass
        results.append({
            "provider_key": "arxiv_api",
            "evidence_kind": "research_preprint",
            "title": title,
            "url": article_url[:2048],
            "domain": "arxiv.org",
            "story_key": _story_key(title),
            "indexed_at": indexed_at,
            "source_country": None,
            "source_language": "en",
            "metadata": {
                "signal_type": "academic_preprint",
                "peer_review_status": "not_verified",
                "interpretation": "A research discovery, not proof of an established or peer-reviewed result.",
            },
        })
    return results


WORLD_BANK_INDICATORS = [
    (("gdp", "economic growth", "growth rate", "economy"), "NY.GDP.MKTP.KD.ZG", "GDP growth (annual %)"),
    (("inflation", "consumer prices", "cost of living", "price growth"), "FP.CPI.TOTL.ZG", "Inflation, consumer prices (annual %)"),
    (("unemployment", "employment", "jobs", "labour market", "labor market"), "SL.UEM.TOTL.ZS", "Unemployment (% of labour force)"),
    (("population", "demographics", "demographic"), "SP.POP.TOTL", "Population, total"),
    (("poverty", "income inequality", "low income"), "SI.POV.DDAY", "Poverty headcount ratio at $3.00 a day (2021 PPP)"),
    (("education", "school", "enrolment", "enrollment", "literacy"), "SE.PRM.ENRR", "School enrollment, primary (% gross)"),
    (("health", "life expectancy", "longevity"), "SP.DYN.LE00.IN", "Life expectancy at birth, total (years)"),
    (("internet", "digital access", "connectivity", "broadband"), "IT.NET.USER.ZS", "Individuals using the Internet (% of population)"),
    (("renewable energy", "renewables", "clean energy"), "EG.FEC.RNEW.ZS", "Renewable energy consumption (% of total final energy consumption)"),
    (("carbon emissions", "co2", "climate emissions"), "EN.ATM.CO2E.PC", "CO2 emissions (metric tons per capita)"),
    (("trade", "exports", "imports", "globalisation", "globalization"), "NE.TRD.GNFS.ZS", "Trade (% of GDP)"),
]

WORLD_BANK_REGION_CODES = {"WLD", "EAS", "ECS", "LCN", "MEA", "NAC", "SAS", "SSF"}


def search_worldbank(topic: str, regions: list[str], limit: int = 12) -> list[dict]:
    # The World Bank API provides official but often lagged indicator series, not breaking news.
    topic_normalised = topic.casefold()
    matches = [
        (indicator_id, indicator_name)
        for keywords, indicator_id, indicator_name in WORLD_BANK_INDICATORS
        if any(keyword in topic_normalised for keyword in keywords)
    ][:2]
    if not matches:
        return []

    region_queries = [region.casefold() for region in regions]
    include_global = any(region in {"global", "world", "worldwide"} for region in region_queries)
    results = []
    for indicator_id, indicator_name in matches:
        def fetch_page(page: int, current_indicator_id: str = indicator_id) -> tuple[dict, list]:
            params = urlencode({
                "format": "json",
                "date": "2020:2026",
                "per_page": 1000,
                "page": page,
            })
            url = f"https://api.worldbank.org/v2/country/all/indicator/{current_indicator_id}?{params}"
            request = Request(
                url,
                headers={
                    "User-Agent": "CreatorOS/0.3 (+https://github.com/Harshan-Balakrishnan/Creator-OS)",
                    "Accept": "application/json",
                },
            )
            with urlopen(request, timeout=20) as response:
                if response.status != 200:
                    raise RuntimeError("source_unavailable")
                response_payload = json.loads(response.read(2_000_000))
            if not isinstance(response_payload, list) or len(response_payload) < 2:
                return {}, []
            metadata = response_payload[0] if isinstance(response_payload[0], dict) else {}
            observations = response_payload[1] if isinstance(response_payload[1], list) else []
            return metadata, observations

        page_metadata, first_page = fetch_page(1)
        try:
            page_count = min(max(int(page_metadata.get("pages") or 1), 1), 3)
        except (TypeError, ValueError):
            page_count = 1
        observations = list(first_page)
        for page in range(2, page_count + 1):
            _, next_page = fetch_page(page)
            observations.extend(next_page)

        latest_by_country: dict[str, dict] = {}
        for observation in observations:
            if not isinstance(observation, dict) or observation.get("value") is None:
                continue
            country = observation.get("country") or {}
            country_code = str(observation.get("countryiso3code") or "").upper()
            country_name = str(country.get("value") or "")
            year = str(observation.get("date") or "")
            if not country_code or not country_name or not year.isdigit():
                continue
            previous = latest_by_country.get(country_code)
            if previous is None or int(year) > int(previous["date"]):
                latest_by_country[country_code] = observation

        selected = []
        if include_global:
            selected.extend(
                observation for code, observation in latest_by_country.items()
                if code in WORLD_BANK_REGION_CODES
            )
        for region in region_queries:
            for code, observation in latest_by_country.items():
                country = observation.get("country") or {}
                country_name = str(country.get("value") or "").casefold()
                if region in {code.casefold(), country_name} or (
                    len(region) >= 4 and region in country_name
                ):
                    selected.append(observation)
        if not selected:
            world = latest_by_country.get("WLD")
            if world:
                selected.append(world)

        seen_codes = set()
        for observation in selected:
            if len(results) >= limit:
                return results
            country = observation.get("country") or {}
            country_code = str(observation.get("countryiso3code") or "").upper()
            if country_code in seen_codes:
                continue
            seen_codes.add(country_code)
            country_name = str(country.get("value") or country_code)
            year = str(observation.get("date") or "")
            value = observation.get("value")
            unit = str(observation.get("unit") or "")
            title = f"World Bank data: {indicator_name} — {country_name}, {year}: {value}"
            record_url = (
                f"https://api.worldbank.org/v2/country/{country_code}/indicator/{indicator_id}"
                f"?format=json&date=2020%3A2026"
            )
            results.append({
                "provider_key": "worldbank_api",
                "evidence_kind": "official_data",
                "title": title[:600],
                "url": record_url[:2048],
                "domain": "api.worldbank.org",
                "story_key": _story_key(f"worldbank|{indicator_id}|{country_code}|{year}"),
                "indexed_at": None,
                "source_country": country_name[:80],
                "source_language": "en",
                "metadata": {
                    "signal_type": "official_indicator_observation",
                    "indicator_id": indicator_id,
                    "indicator_name": indicator_name,
                    "country_or_region_code": country_code,
                    "country_or_region_name": country_name,
                    "data_year": year,
                    "value": value,
                    "unit": unit,
                    "frequency": "annual_or_periodic",
                    "latest_available_year_may_lag": True,
                    "interpretation": "Official historical indicator data, not a real-time measurement or breaking-news signal. Check the linked series for definitions, revisions and methodology.",
                },
            })
    return results
