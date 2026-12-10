"""Shared dataset loading for the hybrid retrieval index and its evaluation."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

# Make repository-root packages importable when scripts run directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import pymupdf

from app.services.pdf_extractor import PageText
from app.services.respondent_extractor import EvidenceSpan, extract_respondent_evidence
from app.services.retrieval import respondent_excerpt

MAPPING_PATH = Path(__file__).resolve().parents[1] / "app" / "data" / "department_label_mapping.json"
CANONICAL_PATH = Path(__file__).resolve().parents[1] / "app" / "data" / "departments.json"


@dataclass
class Record:
    file: str
    text: str
    evidence: list[EvidenceSpan]
    excerpt: str
    strong_evidence: bool
    party: str
    department: str | None  # canonical name; None for Central/Private or a missing State label


def _pages(pdf_path: Path) -> list[PageText]:
    with pymupdf.open(pdf_path) as document:
        return [
            PageText(page_number=index + 1, text=page.get_text("text").strip())
            for index, page in enumerate(document)
        ]


def load_records(dataset: Path) -> list[Record]:
    labels_path = dataset / "labels.csv"
    pdf_dir = dataset / "petitions"
    if not labels_path.is_file() or not pdf_dir.is_dir():
        raise SystemExit(
            f"Expected labels.csv and petitions/ under {dataset}. Extract the supplied ZIP locally."
        )
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    canonical = set(json.loads(CANONICAL_PATH.read_text(encoding="utf-8")))
    frame = pd.read_csv(labels_path)

    records: list[Record] = []
    for row in frame.itertuples(index=False):
        party = str(row.party)
        department = None
        if party == "State" and isinstance(row.department, str) and row.department.strip():
            department = mapping.get(row.department.strip(), row.department.strip())
            if department not in canonical:
                raise SystemExit(f"Unmapped department label {row.department!r} in {row.file}")
        pages = _pages(pdf_dir / str(row.file))
        text = "\n\n".join(page.text for page in pages if page.text).strip()
        evidence = extract_respondent_evidence(pages)
        excerpt, strong = respondent_excerpt(evidence, text)
        records.append(
            Record(
                file=str(row.file),
                text=text,
                evidence=evidence,
                excerpt=excerpt,
                strong_evidence=strong,
                party=party,
                department=department,
            )
        )
    return records
