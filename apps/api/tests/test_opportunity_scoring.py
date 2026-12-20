from app.opportunity_scoring import rank_opportunity, repeats_title


def assess(kind=None, opportunity_type="timely", **overrides):
    inputs = {
        "relevance": 100,
        "audience_value": 100,
        "originality": 100,
        "freshness": 100,
        "effort": "low",
        "opportunity_type": opportunity_type,
        "evidence": [{"evidence_kind": kind}] if kind else [],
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
