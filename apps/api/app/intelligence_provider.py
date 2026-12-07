import hashlib
import json
import re
from datetime import UTC, datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def _domain(url: str) -> str:
    from urllib.parse import urlparse
    return (urlparse(url).hostname or "").lower()[:255]


def _story_key(title: str) -> str:
    normalised = "".join(char if char.isalnum() or char.isspace() else " " for char in title.casefold())
    normalised = " ".join(normalised.split())
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def search_gdelt(topic: str, language: str, limit: int = 10, region: str = "global") -> list[dict]:
    # GDELT returns article metadata; external article text is not ingested.
    params = urlencode({
        "query": topic if region == "global" else f"{topic} {region}",
        "mode": "ArtList",
        "format": "json",
        "maxrecords": min(max(limit, 1), 20),
        "sort": "DateDesc",
        "sourcelang": {"en": "English", "si": "Sinhala", "ta": "Tamil"}[language],
    })
    request = Request(
        f"https://api.gdeltproject.org/api/v2/doc/doc?{params}",
        headers={"User-Agent": "CreatorOS/0.1 (+https://github.com/Harshan-Balakrishnan/Creator-OS)"},
    )
    with urlopen(request, timeout=12) as response:
        if response.status != 200:
            raise RuntimeError("source_unavailable")
        payload = json.loads(response.read(1_000_000))
    articles = payload.get("articles", [])
    results = []
    for article in articles[:20]:
        url = article.get("url")
        title = re.sub(r"\s+", " ", str(article.get("title", ""))).strip()
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            continue
        if len(title) < 3 or len(title) > 600:
            continue
        date_text = article.get("seendate")
        indexed_at = None
        if isinstance(date_text, str):
            try:
                indexed_at = datetime.strptime(date_text, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
            except ValueError:
                pass
        results.append({
            "title": title,
            "url": url[:2048],
            "domain": _domain(url),
            "story_key": _story_key(title),
            "indexed_at": indexed_at,
        })
    return results
