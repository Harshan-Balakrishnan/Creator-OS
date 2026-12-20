"""Content-gap assessment over a bounded, workspace-local history sample."""

import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

GAP_VERSION = "content-gap-v1"
RELATIONS = ("new_angle", "follow_up", "repeated_angle", "insufficient_history")
GapRelation = Literal["new_angle", "follow_up", "repeated_angle", "insufficient_history"]
GAP_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "relation": {"type": "string", "enum": list(RELATIONS)},
        "history_refs": {"type": "array", "maxItems": 3, "items": {"type": "string"}},
        "pillar_ref": {"type": "string"},
        "difference": {"type": "string"},
    },
    "required": ["relation", "history_refs", "pillar_ref", "difference"],
    "additionalProperties": False,
}


class GapPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    relation: GapRelation
    history_refs: list[str] = Field(max_length=3)
    pillar_ref: str = Field(max_length=12)
    difference: str = Field(min_length=5, max_length=500)


def tokens(value: str) -> list[str]:
    # Retain combining marks and joiners used in Indic scripts.
    text = unicodedata.normalize("NFC", value.casefold())
    return "".join(
        char if char.isalnum() or unicodedata.category(char).startswith("M")
        or char in "\u200c\u200d" else " " for char in text
    ).split()


def normalise(value: str) -> str:
    return " ".join(tokens(value))


def build_gap_context(recent: list[dict], previous: list[dict], pillars: list[str]) -> dict:
    history = []
    for index, item in enumerate(recent[:24], start=1):
        topic = item.get("title") or item.get("topic") or ""
        title, _, details = topic.partition("\n\n")
        history.append({
            "ref": f"c{index}", "title": title[:500],
            "angle": (details or item.get("hook") or item.get("objective") or "")[:1200],
            "language": item.get("language"), "kind": item.get("type") or "content",
        })
    for index, item in enumerate(previous[:30], start=1):
        history.append({
            "ref": f"i{index}", "title": item.get("title", "")[:500],
            "angle": item.get("concept", "")[:1200], "language": item.get("language"),
            "kind": "suggestion", "feedback": item.get("feedback"),
        })
    return {
        "history": history,
        "pillars": [{"ref": f"p{i}", "label": pillar} for i, pillar in enumerate(pillars[:8], 1)],
        "scope": "recent workspace briefs, drafts and suggestions; not the public web",
    }


def text_overlap(left: str, right: str) -> float:
    a, b = tokens(left), tokens(right)
    if min(len(a), len(b)) < 5:
        return 0.0
    # Compare ordered three-word phrases; shared topic words alone are insufficient.
    aa = set(zip(a, a[1:], a[2:], strict=False))
    bb = set(zip(b, b[1:], b[2:], strict=False))
    return len(aa & bb) / min(len(aa), len(bb))


def assess_gap(
    plan: GapPlan, *, title: str, concept: str, unique_angle: str,
    context: dict, batch_history: list[dict], model_originality: int,
) -> dict:
    history = context["history"]
    all_records = history + batch_history
    known = {item["ref"]: item for item in history}
    refs = [known[ref] for ref in dict.fromkeys(plan.history_refs) if ref in known]
    invalid_refs = len(set(plan.history_refs) - known.keys())
    pillars = {item["ref"]: item["label"] for item in context["pillars"]}
    exact = False
    overlap = 0.0
    closest = None
    for item in all_records:
        if normalise(title) and normalise(title) == normalise(item["title"]):
            exact = True
            closest = item
            break
        similarity = max(
            text_overlap(concept, item["angle"]),
            text_overlap(unique_angle, item["angle"]),
            text_overlap(title, item["title"]),
        )
        if similarity > overlap:
            overlap = similarity
            closest = item
    relation = plan.relation
    if not history:
        relation = "insufficient_history"
    elif invalid_refs or (relation in {"follow_up", "repeated_angle"} and not refs):
        relation = "insufficient_history"
    duplicate = exact or (relation == "repeated_angle" and bool(refs))
    cap = 100
    if duplicate:
        cap = 0
    elif overlap >= 0.65:
        cap = 35
    elif relation == "insufficient_history":
        cap = 80
    return {
        "version": GAP_VERSION,
        "relation": relation,
        "difference": plan.difference,
        "pillar": pillars.get(plan.pillar_ref),
        "history_sample_size": len(history),
        "matched_history": [{"ref": item["ref"], "title": item["title"]} for item in refs],
        "invalid_reference_count": invalid_refs,
        "lexical_overlap": round(overlap, 3),
        "closest_lexical_title": closest["title"] if closest else None,
        "duplicate": duplicate,
        "originality_cap": cap,
        "adjusted_originality": min(model_originality, cap),
        "global_originality": "not_verified",
        "limitations": (
            "Model-assisted semantic comparison and ordered phrase overlap against a bounded workspace "
            "sample. No independent plagiarism, full-library or worldwide uniqueness verification."
        ),
    }
