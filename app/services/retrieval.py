"""Nearest-neighbour retrieval over labelled petitions' respondent sections.

The index is built locally by ``scripts/build_retrieval_index.py`` from the
labelled dataset. It holds a TF-IDF vectoriser fitted on respondent excerpts
(not whole petitions, so shared boilerplate does not dominate similarity),
the excerpt matrix, and each example's labels and similarity group.
"""
from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Sequence

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from app.services.respondent_extractor import EvidenceSpan

DEFAULT_INDEX_PATH = Path("artifacts/retrieval_index.joblib")
STRONG_EVIDENCE_KINDS = frozenset({"respondent_section", "respondent_caption"})
FALLBACK_CHARS = 2000
MAX_EXCERPT_CHARS = 1500


class RetrievalUnavailable(RuntimeError):
    """Raised when the local retrieval index is missing or invalid."""


@dataclass(frozen=True)
class Neighbor:
    similarity: float
    party: str
    department: str | None
    excerpt: str
    group: int


def respondent_excerpt(evidence: Sequence[EvidenceSpan], text: str) -> tuple[str, bool]:
    """Return (excerpt, strong) for retrieval and prompting.

    ``strong`` is True only when a real respondent section or caption was found;
    a bare mention of the word "respondent" does not count. Without any span,
    the opening of the petition (where the cause title sits) is used instead.
    """
    strong_spans = [span.text for span in evidence if span.kind in STRONG_EVIDENCE_KINDS]
    if strong_spans:
        return " \n".join(strong_spans)[:MAX_EXCERPT_CHARS], True
    mentions = [span.text for span in evidence]
    if mentions:
        return " \n".join(mentions)[:MAX_EXCERPT_CHARS], False
    return text[:FALLBACK_CHARS], False


class RetrievalIndex:
    def __init__(
        self,
        vectorizer: TfidfVectorizer,
        matrix,
        parties: list[str],
        departments: list[str | None],
        excerpts: list[str],
        groups: list[int],
    ) -> None:
        if not (matrix.shape[0] == len(parties) == len(departments) == len(excerpts) == len(groups)):
            raise RetrievalUnavailable("Retrieval index columns have inconsistent lengths.")
        self.vectorizer = vectorizer
        self.matrix = matrix
        self.parties = parties
        self.departments = departments
        self.excerpts = excerpts
        self.groups = groups

    def __len__(self) -> int:
        return len(self.parties)

    def query(
        self,
        excerpt: str,
        k: int = 5,
        exclude_groups: Iterable[int] | None = None,
    ) -> list[Neighbor]:
        """Return the k most similar labelled examples (cosine similarity)."""
        vector = self.vectorizer.transform([excerpt])
        scores = linear_kernel(vector, self.matrix).ravel()  # rows are L2-normalised
        excluded = set(exclude_groups or ())
        order = scores.argsort()[::-1]
        neighbors: list[Neighbor] = []
        for index in order:
            if self.groups[index] in excluded:
                continue
            neighbors.append(
                Neighbor(
                    similarity=float(scores[index]),
                    party=self.parties[index],
                    department=self.departments[index],
                    excerpt=self.excerpts[index],
                    group=self.groups[index],
                )
            )
            if len(neighbors) >= k:
                break
        return neighbors

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "vectorizer": self.vectorizer,
                "matrix": self.matrix,
                "parties": self.parties,
                "departments": self.departments,
                "excerpts": self.excerpts,
                "groups": self.groups,
            },
            path,
        )


def build_index(
    excerpts: list[str],
    parties: list[str],
    departments: list[str | None],
    groups: list[int],
) -> RetrievalIndex:
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        strip_accents="unicode",
        min_df=1,
    )
    matrix = vectorizer.fit_transform(excerpts)
    return RetrievalIndex(vectorizer, matrix, list(parties), list(departments), list(excerpts), list(groups))


@lru_cache(maxsize=1)
def load_retrieval_index() -> RetrievalIndex:
    path = Path(os.getenv("CCMS_RETRIEVAL_INDEX", str(DEFAULT_INDEX_PATH)))
    if not path.is_file():
        raise RetrievalUnavailable(
            f"Retrieval index not found at {path}. Run "
            "'python scripts/build_retrieval_index.py' first."
        )
    try:
        data = joblib.load(path)
        return RetrievalIndex(**data)
    except RetrievalUnavailable:
        raise
    except Exception as exc:
        raise RetrievalUnavailable("The retrieval index could not be loaded.") from exc


def neighbor_vote(neighbors: Sequence[Neighbor], field: str) -> tuple[str | None, float]:
    """Similarity-weighted majority over neighbours for ``party`` or ``department``.

    Returns (label, share of weight). Neighbours whose value is None are ignored,
    so the department vote only counts State neighbours with a department.
    """
    weights: dict[str, float] = defaultdict(float)
    for neighbor in neighbors:
        value = getattr(neighbor, field)
        if value is not None:
            weights[value] += max(neighbor.similarity, 1e-6)
    if not weights:
        return None, 0.0
    label, weight = max(weights.items(), key=lambda item: item[1])
    return label, weight / sum(weights.values())
