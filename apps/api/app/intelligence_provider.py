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


def search_gdelt(topic: str, language: str, limit: int = 10, region: str = "global") -> list[dict]:
    # GDELT returns news-index metadata; article text is not ingested.
    params = urlencode({
        "query": topic if region == "global" else f"{topic} {region}",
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
                "publisher_country_is_reported_metadata": True,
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
