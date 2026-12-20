from app.regional_intelligence import build_scan_plan, market_coverage, research_market_context


def test_plan_rotates_beyond_first_three_languages_and_first_market():
    languages = ["en", "si", "ta", "hi", "ar", "fr"]
    regions = ["global", "Sri Lanka", "India"]
    visited = set()
    for sequence in range(len(languages) * len(regions)):
        plan = build_scan_plan(["technology"], regions, languages, sequence=sequence)
        assert len(plan) <= 24
        assert len(plan) == len(set(plan))
        visited.update((query.region, query.language) for query in plan if query.provider == "gdelt_doc")
    assert visited == {(r, lang) for r in regions for lang in languages}


def test_first_round_includes_all_enabled_provider_families():
    plan = build_scan_plan(["health", "education"], ["global"], ["en", "ta"], sequence=0)
    assert {query.provider for query in plan[:4]} == {
        "gdelt_doc", "bluesky_public", "worldbank_api", "arxiv_api",
    }
    assert {query.topic for query in plan[:8]} == {"health", "education"}
    assert not any(query.provider == "arxiv_api" for query in build_scan_plan(
        ["health"], ["global"], ["ta"], sequence=0,
    ))


def test_market_matching_distinguishes_source_geography_and_language():
    records = [
        {"provider_key": "gdelt_doc", "source_country": "Sri Lanka", "source_language": "Tamil", "records": 3},
        {"provider_key": "worldbank_api", "source_country": "Sri Lanka", "source_language": "en", "records": 2},
        {"provider_key": "bluesky_public", "source_country": None, "source_language": "ta", "records": 4},
    ]
    result = market_coverage(["LKA", "India", "global"], ["ta", "en", "si"], records)
    assert result["markets"][0]["publisher_records"] == 3
    assert result["markets"][0]["indicator_records"] == 2
    assert result["markets"][1]["status"] == "no_matching_metadata"
    assert result["markets"][2]["status"] == "global_scope"
    assert [row["records"] for row in result["languages"]] == [7, 2, 0]


def test_research_context_never_infers_audience_geography_from_social_sample():
    research = [{"evidence": [{"provider_key": "bluesky_public", "source_country": None,
                              "source_language": "ta"}]}]
    result = research_market_context(research, ["Sri Lanka"], ["ta"])[0]["market_context"]
    assert result["markets"][0]["status"] == "no_matching_metadata"
    assert result["languages"][0]["records"] == 1
