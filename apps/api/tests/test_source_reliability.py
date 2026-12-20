from datetime import UTC, datetime

from app.source_reliability import assess_evidence, assess_source

NOW = datetime(2026, 12, 20, tzinfo=UTC)


def news(**overrides):
    return {
        "provider_key": "gdelt_doc", "evidence_kind": "news_article",
        "domain": "one.example", "url": "https://one.example/story",
        "title": "A new report on public health", "indexed_at": "2026-12-19T00:00:00Z",
    } | overrides


def test_date_basis_is_index_not_event():
    result = assess_source(news(), now=NOW)
    assert result["recency"] == "recent_lead"
    assert result["date_basis"] == "index_timestamp"
    assert result["claim_verification"] == "not_performed"


def test_unknown_kind_or_mismatching_domain_fails_closed():
    for item in (
        news(provider_key="unknown"),
        news(evidence_kind="official_data"),
        news(url="https://other.example/story"),
        news(url="javascript:alert(1)"),
        news(url="https://someone@one.example/story"),
    ):
        assert not assess_source(item, now=NOW)["provenance_consistent"]


def test_preprint_provider_host_is_checked():
    record = news(provider_key="arxiv_api", evidence_kind="research_preprint")
    assert not assess_source(record, now=NOW)["provenance_consistent"]


def test_identical_headlines_flag_possible_syndication_not_confirmation():
    result = assess_evidence([
        news(),
        news(domain="two.example", url="https://two.example/story",
             title="A NEW report on public health!"),
        news(),
    ], now=NOW)
    assert result["news_publisher_domains"] == 2
    assert result["possible_syndicated_headlines"] == 1
    assert result["independent_corroboration"] == "not_established"


def test_invalid_and_future_dates_are_not_recent():
    for date in (None, "2026-12-19", "invalid", "2026-12-21T00:00:00Z"):
        assert assess_source(news(indexed_at=date), now=NOW)["recency"] != "recent_lead"


def test_official_indicator_requires_series_year_and_numeric_value():
    record = {
        "provider_key": "worldbank_api", "evidence_kind": "official_data",
        "domain": "api.worldbank.org",
        "url": "https://api.worldbank.org/v2/country/LKA/indicator/FP.CPI.TOTL.ZG",
        "metadata": {"data_year": "2024", "value": 2.1,
                     "indicator_id": "FP.CPI.TOTL.ZG", "country_or_region_code": "LKA"},
    }
    result = assess_source(record, now=NOW)
    assert result["usable_official_observation"]
    assert result["recency"] == "periodic_not_live"
    for override in ({"data_year": "2028"}, {"value": None}, {"value": True},
                     {"value": float("nan")}, {"country_or_region_code": "IND"}):
        invalid = record | {"metadata": record["metadata"] | override}
        assert not assess_source(invalid, now=NOW)["usable_official_observation"]
