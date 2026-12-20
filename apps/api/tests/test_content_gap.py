from app.content_gap import GapPlan, assess_gap, build_gap_context, normalise, text_overlap


def plan(relation="new_angle", refs=None):
    return GapPlan(
        relation=relation, history_refs=refs or [], pillar_ref="p1",
        difference="Explain a specific practical distinction for the audience.",
    )


def assess(context, candidate=None, title="A different subject", concept="An entirely fresh explanation"):
    return assess_gap(
        candidate or plan(), title=title, concept=concept, unique_angle="A useful alternative",
        context=context, batch_history=[], model_originality=99,
    )


def test_empty_history_cannot_claim_global_novelty():
    result = assess(build_gap_context([], [], ["Education"]))
    assert result["relation"] == "insufficient_history"
    assert result["adjusted_originality"] == 80
    assert result["global_originality"] == "not_verified"


def test_brief_title_and_indic_marks_preserved():
    context = build_gap_context([{"topic": "A specific title\n\nA long concept"}], [], [])
    assert context["history"][0]["title"] == "A specific title"
    assert assess(context, title="A specific title")["duplicate"]
    assert normalise("கல்") != normalise("கால்")


def test_cross_language_model_reference_is_bounded():
    context = build_gap_context([], [{"title": "புதிய தலைப்பு", "concept": "Tamil concept"}], ["Education"])
    result = assess(context, plan("repeated_angle", ["i1"]))
    assert result["duplicate"]
    assert result["matched_history"][0]["title"] == "புதிய தலைப்பு"
    invalid = assess(context, plan("repeated_angle", ["i999"]))
    assert not invalid["duplicate"]
    assert invalid["relation"] == "insufficient_history"
    assert invalid["invalid_reference_count"] == 1


def test_related_topic_can_be_a_distinct_follow_up():
    context = build_gap_context([], [{"title": "Intrusive thoughts", "concept": "Define intrusive thoughts"}], ["Education"])
    result = assess(context, plan("follow_up", ["i1"]), title="Responding to mental compulsions")
    assert not result["duplicate"]
    assert result["relation"] == "follow_up"
    assert result["pillar"] == "Education"


def test_repeated_long_phrases_cap_originality():
    text = "Explain how to recognise repeated mental checking in everyday situations"
    context = build_gap_context([], [{"title": "Earlier idea", "concept": text}], [])
    result = assess(context, concept=text)
    assert result["lexical_overlap"] == 1.0
    assert result["adjusted_originality"] == 35
    assert text_overlap("short phrase", "short phrase") == 0.0
