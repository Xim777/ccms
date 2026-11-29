#!/usr/bin/env python3
"""Audit the CCMS case-study data pack without modifying source files.

Usage:
    python scripts/audit_dataset.py data/ccms-ai-case-study
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd
import pymupdf


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        nargs="?",
        type=Path,
        default=Path("data/ccms-ai-case-study"),
        help="Extracted dataset directory (default: data/ccms-ai-case-study)",
    )
    args = parser.parse_args()
    root = args.dataset

    labels_path = root / "labels.csv"
    departments_path = root / "departments.csv"
    pdf_dir = root / "petitions"
    for required in (labels_path, departments_path, pdf_dir):
        if not required.exists():
            parser.error(f"Required dataset path not found: {required}")

    labels = pd.read_csv(labels_path)
    departments = pd.read_csv(departments_path)
    required_label_columns = {
        "file", "court", "party", "department", "labelled_by", "labelled_on"
    }
    if not required_label_columns.issubset(labels.columns):
        parser.error(f"Unexpected labels.csv columns: {list(labels.columns)}")
    if "department" not in departments.columns:
        parser.error("departments.csv must contain a 'department' column")

    pdf_names = {path.name for path in pdf_dir.glob("*.pdf")}
    label_names = set(labels["file"].dropna().astype(str))
    allowed_departments = set(departments["department"].dropna().astype(str))
    state = labels[labels["party"].eq("State")]
    non_state = labels[~labels["party"].eq("State")]
    invalid_state_departments = state[
        state["department"].isna()
        | ~state["department"].astype("string").isin(allowed_departments)
    ]

    print(f"Label rows: {len(labels)}")
    print(f"Unique label filenames: {labels['file'].nunique()}")
    print(f"PDF files: {len(pdf_names)}")
    print(f"Labels without PDF: {len(label_names - pdf_names)}")
    print(f"PDFs without label: {len(pdf_names - label_names)}")
    print(f"Duplicate label filenames: {labels['file'].duplicated().sum()}")
    print(f"Duplicate complete label rows: {labels.duplicated().sum()}")
    print(f"Party distribution:\n{labels['party'].value_counts(dropna=False).to_string()}")
    print(f"Annotator distribution:\n{labels['labelled_by'].value_counts(dropna=False).to_string()}")
    print(f"Department list rows / unique: {len(departments)} / {departments['department'].nunique()}")
    print(f"Non-State rows with department: {non_state['department'].notna().sum()}")
    print(f"State rows with missing/non-canonical department: {len(invalid_state_departments)}")
    print("Non-canonical State department labels:")
    print(
        state.loc[
            state["department"].notna()
            & ~state["department"].astype("string").isin(allowed_departments),
            "department",
        ].value_counts().to_string()
    )

    print("State department label distribution (including null/legacy labels):")
    print(state["department"].value_counts(dropna=False).to_string())
    print("Court distribution:")
    print(labels["court"].value_counts(dropna=False).to_string())

    page_counts: Counter[int] = Counter()
    text_lengths: list[int] = []
    empty_text = 0
    unreadable: list[str] = []
    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        try:
            with pymupdf.open(pdf_path) as document:
                page_text = [page.get_text("text").strip() for page in document]
            page_counts[len(page_text)] += 1
            extracted = "\n".join(page_text)
            text_lengths.append(len(extracted))
            empty_text += not bool(extracted.strip())
        except Exception as exc:  # Report the file; keep auditing remaining PDFs.
            unreadable.append(f"{pdf_path.name}: {exc}")

    print(f"PDF page-count distribution: {dict(sorted(page_counts.items()))}")
    if text_lengths:
        ordered = sorted(text_lengths)
        print(
            "Extracted character count min/median/max: "
            f"{ordered[0]} / {ordered[len(ordered) // 2]} / {ordered[-1]}"
        )
    print(f"PDFs with no extractable text: {empty_text}")
    print(f"PDFs that failed to open/extract: {len(unreadable)}")
    for item in unreadable[:10]:
        print(f"  - {item}")

    # Exit non-zero for broken file mapping or unreadable PDFs, not for known
    # label anomalies that are documented for manual review.
    return 1 if label_names != pdf_names or unreadable else 0


if __name__ == "__main__":
    raise SystemExit(main())
