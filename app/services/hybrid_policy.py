"""Review policy for the hybrid (retrieval + LLM) classifier.

The review flag is computed here from independent agreement signals. The LLM's
own ``needs_review`` is only one of them, so a single confident model cannot
approve its own mistake. Thresholds are starting points; tune them with
``scripts/evaluate_hybrid.py`` on the grouped holdout.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Sequence

from app.services.llm_classifier import LLMResult
from app.services.retrieval import Neighbor, neighbor_vote

# Below this cosine similarity the petition is unlike anything labelled.
SIMILARITY_FLOOR = 0.30
# Below this weighted share, the retrieved petitions disagree among themselves.
NEIGHBOR_MAJORITY_FLOOR = 0.60


@dataclass
class HybridDecision:
    party: str
    department: str | None
    confidence: float
    needs_review: bool
    reason: str
    evidence_quote: str = ""
    signals: dict[str, bool] = field(default_factory=dict)


def _normalise(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def quote_in_text(quote: str, text: str) -> bool:
    """True if the quote appears in the petition, ignoring case, spacing and punctuation."""
    needle = _normalise(quote)
    return bool(needle) and needle in _normalise(text)


def decide_hybrid(
    *,
    llm: LLMResult | None,
    llm_error: str | None,
    lr_party: str,
    lr_department: str | None,
    neighbors: Sequence[Neighbor],
    strong_evidence: bool,
    petition_text: str,
) -> HybridDecision:
    """Combine LLM, nearest-neighbour and logistic-regression votes.

    The LLM's deterministic vote is the prediction. Each check that fails adds a
    named signal and a reason. ``confidence`` is the share of independent votes
    (LLM samples, neighbour majority, logistic regression) that match the final
    label. It is an agreement score, not a calibrated probability.
    """
    signals: dict[str, bool] = {}
    reasons: list[str] = []

    def fire(name: str, reason: str) -> None:
        signals[name] = True
        reasons.append(reason)

    knn_party, knn_party_share = neighbor_vote(neighbors, "party")
    top_similarity = neighbors[0].similarity if neighbors else 0.0

    if llm is None:
        party, department, quote = lr_party, (lr_department if lr_party == "State" else None), ""
        fire("llm_unavailable", f"the LLM was unavailable ({llm_error or 'unknown error'}), so the logistic regression result is shown")
        votes = [(lr_party, department)]
    else:
        primary = llm.primary
        party, department, quote = primary.party, primary.department, primary.evidence
        votes = [(vote.party, vote.department) for vote in llm.votes]
        if primary.needs_review:
            fire("llm_self_flag", "the LLM marked the evidence as insufficient or ambiguous")
        if any(vote != votes[0] for vote in votes[1:]):
            fire("llm_inconsistent", f"repeated LLM runs disagreed ({len(set(votes))} different answers in {len(votes)} runs)")
        if not quote_in_text(quote, petition_text):
            fire("evidence_not_found", "the LLM's evidence quote was not found word for word in the petition")
        if lr_party != party:
            fire("lr_party_disagrees", f"the logistic regression model predicted {lr_party}")
        elif party == "State" and lr_department is not None and lr_department != department:
            fire("lr_department_disagrees", f"the logistic regression model suggested {lr_department}")

    if party == "State" and department is None:
        fire("department_missing", "the party is State but no department was assigned")

    if not neighbors or top_similarity < SIMILARITY_FLOOR:
        fire("unfamiliar_petition", f"no similar labelled petition was found (best similarity {top_similarity:.2f})")
    else:
        if knn_party_share < NEIGHBOR_MAJORITY_FLOOR:
            fire("neighbors_disagree", "the most similar labelled petitions disagree on the party")
        if knn_party is not None and knn_party != party:
            fire("neighbors_party_disagrees", f"most similar labelled petitions are {knn_party}")
        elif party == "State":
            state_neighbors = [n for n in neighbors if n.party == "State"]
            knn_department, _ = neighbor_vote(state_neighbors, "department")
            if knn_department is not None and knn_department != department:
                fire("neighbors_department_disagrees", f"most similar State petitions are routed to {knn_department}")

    if not strong_evidence:
        fire("weak_respondent_evidence", "no respondent section or cause-title caption was located")

    final = (party, department)
    independent_votes = list(votes)
    if knn_party is not None:
        if knn_party == "State":
            knn_department, _ = neighbor_vote([n for n in neighbors if n.party == "State"], "department")
            independent_votes.append(("State", knn_department))
        else:
            independent_votes.append((knn_party, None))
    if llm is not None:
        independent_votes.append((lr_party, lr_department if lr_party == "State" else None))
    confidence = sum(vote == final for vote in independent_votes) / len(independent_votes)

    if reasons:
        reason = "Review required: " + "; ".join(reasons) + "."
    else:
        reason = (
            "The LLM, the similar labelled petitions and the logistic regression model agree, "
            "and the evidence was found in the petition; an officer must still verify the legal duty to file."
        )
    return HybridDecision(
        party=party,
        department=department,
        confidence=round(confidence, 4),
        needs_review=bool(reasons),
        reason=reason,
        evidence_quote=quote,
        signals=signals,
    )
