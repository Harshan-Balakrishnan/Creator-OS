from datetime import UTC, datetime

from app.opportunity_scoring import rank_opportunity, repeats_title

NOW = datetime(2026, 12, 20, tzinfo=UTC)


def evidence_for(kind):
    providers = {
        "news_article": ("gdelt_doc", "example.org", "/article"),
        "research_preprint": ("arxiv_api", "arxiv.org", "/abs/2612.12345"),
        "social_aggregate": ("bluesky_public", "bsky.app", "/search?q=example"),
        "official_data": ("worldbank_api", "api.worldbank.org", "/v2/country/LKA/indicator/FP.CPI.TOTL.ZG"),
    }
    provider, domain, path = providers[kind]
    return {
        "provider_key": provider, "evidence_kind": kind, "domain": domain,
        "url": f"https://{domain}{path}", "indexed_at": NOW.isoformat(),
        "metadata": {"data_year": "2024", "value": 2.1, "indicator_id": "FP.CPI.TOTL.ZG",
                     "country_or_region_code": "LKA"},
    }


def assess(kind=None, opportunity_type="timely", **overrides):
    inputs = {
        "relevance": 100,
        "audience_value": 100,
        "originality": 100,
        "freshness": 100,
        "effort": "low",
        "opportunity_type": opportunity_type,
        "evidence": [evidence_for(kind)] if kind else [],
        "now": NOW,
    }
    return rank_opportunity(**(inputs | overrides))


def test_social_popularity_cannot_unlock_timely_priority():
    result = assess("social_aggregate")
    assert result["priority"] == 59
    assert result["components"]["timeliness"] == 0
    assert result["source_type_gate"] == "limited"
    assert result["claim_verification"] == "not_performed"


def test_news_and_preprints_are_leads_not_verified_claims():
    for kind in ("news_article", "research_preprint"):
        result = assess(kind)
        assert result["source_type_gate"] == "type_present"
        assert result["claim_verification"] == "not_performed"


def test_official_historical_data_does_not_establish_current_event():
    assert assess("official_data")["priority"] == 59
    data = assess("official_data", "data_story")
    assert data["priority"] == 90
    assert data["components"]["timeliness"] == 0
    assert assess("news_article", "data_story")["priority"] == 59


def test_evergreen_and_community_questions_can_be_valuable_without_fact_claims():
    for kind in ("evergreen", "community_question"):
        result = assess(opportunity_type=kind)
        assert result["priority"] == 100
        assert result["source_type_gate"] == "not_required_for_ranking"
        assert result["claim_verification"] == "not_performed"


def test_rank_rewards_audience_value_and_originality():
    generic = assess(opportunity_type="evergreen", audience_value=20, originality=20)
    distinctive = assess(opportunity_type="evergreen", freshness=0)
    assert distinctive["priority"] > generic["priority"]
    assert sum(distinctive["weights"].values()) == 100


def test_title_check_detects_lexical_repetition_not_general_topic_similarity():
    assert repeats_title("Four ways to handle uncertainty!", ["Four ways to handle uncertainty"])
    assert repeats_title("Five ways to manage intrusive thoughts today", [
        "Five ways to manage intrusive thoughts",
    ])
    assert not repeats_title("Mental compulsions in everyday life", [
        "How to tolerate uncertainty",
    ])


def test_old_or_unknown_news_cannot_unlock_timely_priority():
    for date in ("2025-12-20T00:00:00Z", None, "2027-01-01T00:00:00Z"):
        record = evidence_for("news_article") | {"indexed_at": date}
        assert assess(evidence=[record])["priority"] == 59
