import pytest

from app.services.review_policy import (
    DEPARTMENT_REVIEW_THRESHOLD,
    PARTY_REVIEW_THRESHOLD,
    decide_review,
)


def test_high_scores_and_respondent_evidence_do_not_trigger_review():
    decision = decide_review(
        party_confidence=PARTY_REVIEW_THRESHOLD,
        department_confidence=DEPARTMENT_REVIEW_THRESHOLD,
        is_state=True,
        respondent_evidence_found=True,
    )
    assert decision.needs_review is False
    assert "officer must still verify" in decision.reason


def test_low_party_score_triggers_review():
    decision = decide_review(
        party_confidence=PARTY_REVIEW_THRESHOLD - 0.01,
        department_confidence=None,
        is_state=False,
        respondent_evidence_found=True,
    )
    assert decision.needs_review is True
    assert "party score" in decision.reason


def test_low_state_department_score_triggers_review():
    decision = decide_review(
        party_confidence=0.95,
        department_confidence=DEPARTMENT_REVIEW_THRESHOLD - 0.01,
        is_state=True,
        respondent_evidence_found=True,
    )
    assert decision.needs_review is True
    assert "department score" in decision.reason


def test_missing_respondent_evidence_triggers_review_even_at_high_scores():
    decision = decide_review(
        party_confidence=0.99,
        department_confidence=0.99,
        is_state=True,
        respondent_evidence_found=False,
    )
    assert decision.needs_review is True
    assert "respondent-section evidence" in decision.reason


def test_state_without_department_is_reviewed():
    decision = decide_review(
        party_confidence=0.99,
        department_confidence=None,
        is_state=True,
        respondent_evidence_found=True,
    )
    assert decision.needs_review is True
    assert "could not be assigned" in decision.reason


@pytest.mark.parametrize("party", ["Central", "Private"])
def test_non_state_never_uses_department_score(party):
    decision = decide_review(
        party_confidence=0.95,
        department_confidence=None,
        is_state=False,
        respondent_evidence_found=True,
    )
    assert decision.needs_review is False
