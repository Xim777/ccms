"""End-to-end hybrid classification: retrieve, ask the LLM, cross-check, decide review."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Sequence

from app.services.department_classifier import canonical_departments, predict_department
from app.services.hybrid_policy import HybridDecision, decide_hybrid
from app.services.llm_classifier import Generator, LLMResult, LLMUnavailable, classify_with_llm
from app.services.party_classifier import predict_party
from app.services.respondent_extractor import EvidenceSpan
from app.services.retrieval import Neighbor, RetrievalIndex, load_retrieval_index, respondent_excerpt

DEFAULT_NEIGHBORS = 5


@dataclass
class HybridOutcome:
    decision: HybridDecision
    neighbors: list[Neighbor]
    llm: LLMResult | None
    lr_party: str
    lr_department: str | None
    llm_error: str | None = None


def classify_hybrid(
    text: str,
    evidence: Sequence[EvidenceSpan],
    *,
    index: RetrievalIndex | None = None,
    generator: Generator | None = None,
    party_model: Any | None = None,
    department_model: Any | None = None,
    departments: Sequence[str] | None = None,
    exclude_groups: Iterable[int] | None = None,
    k: int = DEFAULT_NEIGHBORS,
    samples: int | None = None,
) -> HybridOutcome:
    active_index = index or load_retrieval_index()
    department_list = sorted(departments or canonical_departments())

    excerpt, strong = respondent_excerpt(evidence, text)
    neighbors = active_index.query(excerpt, k=k, exclude_groups=exclude_groups)

    lr_party = predict_party(text, model=party_model)["party"]
    lr_department = predict_department(text, model=department_model)["department"]

    llm: LLMResult | None = None
    llm_error: str | None = None
    try:
        llm = classify_with_llm(
            text, neighbors, department_list, generator=generator, samples=samples
        )
    except LLMUnavailable as exc:
        llm_error = str(exc)

    decision = decide_hybrid(
        llm=llm,
        llm_error=llm_error,
        lr_party=lr_party,
        lr_department=lr_department,
        neighbors=neighbors,
        strong_evidence=strong,
        petition_text=text,
    )
    return HybridOutcome(
        decision=decision,
        neighbors=neighbors,
        llm=llm,
        lr_party=lr_party,
        lr_department=lr_department,
        llm_error=llm_error,
    )
