#!/usr/bin/env python3
"""Build the hybrid classifier's retrieval index from the local labelled dataset.

Usage:
    python scripts/build_retrieval_index.py [data/ccms-ai-case-study]

Writes artifacts/retrieval_index.joblib (git-ignored). The index stores each
labelled petition's respondent excerpt, party, canonical department and
similarity group. Filenames and other metadata are not stored.
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from hybrid_dataset import load_records

from app.services.retrieval import build_index
from scripts.train_party_classifier import build_similarity_groups


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=Path("data/ccms-ai-case-study"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/retrieval_index.joblib"))
    args = parser.parse_args()

    print(f"Reading petitions from {args.dataset} ...")
    records = load_records(args.dataset)
    print("Grouping similar templates ...")
    groups = build_similarity_groups([record.text for record in records])
    index = build_index(
        [record.excerpt for record in records],
        [record.party for record in records],
        [record.department for record in records],
        groups,
    )
    index.save(args.output)

    strong = sum(record.strong_evidence for record in records)
    print(f"Indexed {len(index)} petitions in {len(set(groups))} similarity groups.")
    print(f"Respondent section or caption found for {strong} of {len(records)} petitions.")
    print(f"Party counts: {dict(Counter(record.party for record in records))}")
    print(f"Saved {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
