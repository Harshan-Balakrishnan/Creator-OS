import json

from app.intelligence_provider import (
    _story_key,
    search_arxiv,
    search_bluesky,
    search_gdelt,
    search_worldbank,
)


def test_story_key_normalises_case_and_punctuation() -> None:
    assert _story_key("AI: A New Era!") == _story_key("ai a new era")


def test_story_key_preserves_non_latin_letters() -> None:
    assert _story_key("කෘත්‍රිම බුද්ධිය") != _story_key("தமிழ் செயற்கை நுண்ணறிவு")
    assert _story_key("සිංහල පුවත්") != _story_key("தமிழ் செய்திகள்")


def test_gdelt_results_retain_publisher_country_and_language(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.intelligence_provider._http_json",
        lambda *args, **kwargs: {
            "articles": [{
                "title": "A global technology development",
                "url": "https://example.org/story",
                "seendate": "20261208T100000Z",
                "sourcecountry": "Sri Lanka",
                "language": "English",
            }]
        },
    )

    records = search_gdelt("technology", "en", 5, "global")

    assert len(records) == 1
    assert records[0]["provider_key"] == "gdelt_doc"
    assert records[0]["evidence_kind"] == "news_article"
    assert records[0]["source_country"] == "Sri Lanka"
    assert records[0]["source_language"] == "English"

    captured = {}

    def capture_request(url, user_agent):
        captured["url"] = url
        return {"articles": []}

    monkeypatch.setattr("app.intelligence_provider._http_json", capture_request)
    search_gdelt("education", "hi", 1, "global")
    assert "sourcelang=Hindi" in captured["url"]
    search_gdelt("education", "en", 1, "worldwide")
    assert "sourcecountry" not in captured["url"]

    search_gdelt("education", "en", 1, "Sri Lanka")
    assert "sourcecountry%3Asrilanka" in captured["url"]

    search_gdelt("education", "en", 1, "South Asia")
    assert "%22South+Asia%22" in captured["url"] or "%22South%20Asia%22" in captured["url"]


def test_bluesky_search_retains_only_aggregate_sample_metadata(monkeypatch) -> None:
    payload = {
        "posts": [{
            "record": {
                "createdAt": "2026-12-08T10:00:00.000Z",
                "text": "This private sample text must not be retained.",
            },
            "author": {"handle": "private-handle.example"},
            "indexedAt": "2026-12-08T10:01:00.000Z",
        }]
    }

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def read(self, limit):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "app.intelligence_provider.urlopen",
        lambda request, timeout: FakeResponse(),
    )

    records = search_bluesky("small business", "en", 25)

    assert len(records) == 1
    assert records[0]["provider_key"] == "bluesky_public"
    assert records[0]["evidence_kind"] == "social_aggregate"
    assert records[0]["metadata"]["sample_size"] == 1
    assert records[0]["metadata"]["representative_poll"] is False
    assert records[0]["metadata"]["post_text_retained"] is False
    assert records[0]["metadata"]["author_identifiers_retained"] is False
    serialised = json.dumps(records, ensure_ascii=False, default=str)
    assert "private sample text" not in serialised
    assert "private-handle.example" not in serialised


def test_arxiv_search_returns_descriptive_preprint_metadata_only(monkeypatch) -> None:
    xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>https://arxiv.org/abs/2612.01234</id>
        <title>A careful study of multilingual language systems</title>
        <published>2026-12-08T09:00:00Z</published>
        <summary>This abstract is not retained by Creator OS.</summary>
      </entry>
    </feed>"""

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def read(self, limit):
            return xml

    monkeypatch.setattr(
        "app.intelligence_provider.urlopen",
        lambda request, timeout: FakeResponse(),
    )

    records = search_arxiv("multilingual language systems", 5)

    assert len(records) == 1
    assert records[0]["provider_key"] == "arxiv_api"
    assert records[0]["evidence_kind"] == "research_preprint"
    assert records[0]["domain"] == "arxiv.org"
    assert records[0]["metadata"]["peer_review_status"] == "not_verified"
    assert "abstract" not in records[0]


def test_world_bank_source_uses_latest_official_values_and_requested_regions(monkeypatch) -> None:
    payload = [
        {"pages": 1},
        [
            {
                "country": {"value": "World"},
                "countryiso3code": "WLD",
                "date": "2023",
                "value": 4.1,
                "unit": "",
            },
            {
                "country": {"value": "World"},
                "countryiso3code": "WLD",
                "date": "2024",
                "value": 3.2,
                "unit": "",
            },
            {
                "country": {"value": "South Asia"},
                "countryiso3code": "SAS",
                "date": "2024",
                "value": 5.4,
                "unit": "",
            },
            {
                "country": {"value": "Sri Lanka"},
                "countryiso3code": "LKA",
                "date": "2024",
                "value": 2.1,
                "unit": "",
            },
            {
                "country": {"value": "India"},
                "countryiso3code": "IND",
                "date": "2024",
                "value": 4.7,
                "unit": "",
            },
        ],
    ]

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def read(self, limit):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "app.intelligence_provider.urlopen",
        lambda request, timeout: FakeResponse(),
    )

    records = search_worldbank("inflation and cost of living", ["global", "Sri Lanka"], 12)

    assert {record["metadata"]["country_or_region_code"] for record in records} == {"WLD", "SAS", "LKA"}
    assert records[0]["metadata"]["country_or_region_code"] == "LKA"
    assert search_worldbank("inflation", ["unrecognised local market"], 12) == []
    world = next(record for record in records if record["source_country"] == "World")
    assert world["metadata"]["data_year"] == "2024"
    assert world["metadata"]["value"] == 3.2
    assert world["provider_key"] == "worldbank_api"
    assert world["evidence_kind"] == "official_data"
    assert world["metadata"]["latest_available_year_may_lag"] is True


def test_world_bank_source_skips_topics_without_mapped_indicators() -> None:
    assert search_worldbank("creator storytelling", ["global"], 10) == []
