"""Conservative human-review policy for the prototype's model scores.

The classifier probabilities are not statistically calibrated. Thresholds below
are operational guardrails, not calibrated estimates of legal correctness.
"""
from __future__ import annotations

from dataclasses import dataclass


PARTY_REVIEW_THRESHOLD = 0.70
DEPARTMENT_REVIEW_THRESHOLD = 0.60


@dataclass(frozen=True)
class ReviewDecision:
    needs_review: bool
    reason: str


def decide_review(
    *,
    party_confidence: float,
    department_confidence: float | None,
    is_state: bool,
    respondent_evidence_found: bool,
) -> ReviewDecision:
    """Flag low-score predictions and cases without respondent-section evidence."""
    reasons: list[str] = []

    if party_confidence < PARTY_REVIEW_THRESHOLD:
        reasons.append(
            f"party score {party_confidence:.2f} is below "
            f"the {PARTY_REVIEW_THRESHOLD:.2f} review threshold"
        )

    if is_state:
        if department_confidence is None:
            reasons.append("State department could not be assigned")
        elif department_confidence < DEPARTMENT_REVIEW_THRESHOLD:
            reasons.append(
                f"department score {department_confidence:.2f} is below "
                f"the {DEPARTMENT_REVIEW_THRESHOLD:.2f} review threshold"
            )

    if not respondent_evidence_found:
        reasons.append("respondent-section evidence was not located by the text heuristic")

    if reasons:
        reason = "Review required: " + "; ".join(reasons) + "."
    else:
        reason = (
            "Initial score thresholds and respondent-section evidence passed; "
            "an officer must still verify the legal duty to file."
        )

    return ReviewDecision(needs_review=bool(reasons), reason=reason)
