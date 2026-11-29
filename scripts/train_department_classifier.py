#!/usr/bin/env python3
"""Train/evaluate M4 State department routing on the local synthetic dataset.

Usage:
    python scripts/train_department_classifier.py [data/ccms-ai-case-study]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

# Make repository-root packages importable when this file is run directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import pandas as pd
import pymupdf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline

from scripts.train_party_classifier import build_similarity_groups

SEED = 2026
VALIDATION_SIZE = 0.20
MAPPING_PATH = Path("app/data/department_label_mapping.json")
CANONICAL_PATH = Path("app/data/departments.json")


def extract_text(pdf_path: Path) -> str:
    with pymupdf.open(pdf_path) as document:
        return "\n\n".join(page.get_text("text") for page in document).strip()


def choose_group_split(labels: list[str], groups: list[int]) -> tuple[list[int], list[int]]:
    """Prefer a group holdout that keeps adequately represented labels in train."""
    import numpy as np

    indices = np.arange(len(labels))
    counts = Counter(labels)
    eligible = {label for label, count in counts.items() if count >= 3}
    target = round(len(labels) * VALIDATION_SIZE)
    best = None

    for seed in range(SEED, SEED + 400):
        splitter = GroupShuffleSplit(n_splits=1, test_size=VALIDATION_SIZE, random_state=seed)
        train, validation = next(splitter.split(indices, labels, groups))
        train_labels = {labels[i] for i in train}
        validation_labels = {labels[i] for i in validation}
        missing_train = len(eligible - train_labels)
        missing_validation = len({label for label, count in counts.items() if count >= 5} - validation_labels)
        score = missing_train * 10000 + missing_validation * 100 + abs(len(validation) - target)
        if best is None or score < best[0]:
            best = (score, train.tolist(), validation.tolist())
        if missing_train == 0 and missing_validation == 0 and abs(len(validation) - target) <= len(labels) * 0.03:
            return train.tolist(), validation.tolist()

    if best is None:
        raise ValueError("Could not construct a group-held-out department split.")
    return best[1], best[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=Path("data/ccms-ai-case-study"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args()

    labels_path = args.dataset / "labels.csv"
    departments_path = args.dataset / "departments.csv"
    pdf_dir = args.dataset / "petitions"
    if not labels_path.is_file() or not departments_path.is_file() or not pdf_dir.is_dir():
        parser.error(f"Expected labels.csv, departments.csv and petitions/ under {args.dataset}")

    labels_frame = pd.read_csv(labels_path)
    departments_frame = pd.read_csv(departments_path)
    if "department" not in departments_frame.columns:
        parser.error("departments.csv must contain a 'department' column")
    canonical = departments_frame["department"].dropna().astype(str).tolist()
    if len(canonical) != 38 or len(set(canonical)) != len(canonical):
        parser.error("Expected 38 unique canonical department names in departments.csv")

    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    if any(target not in set(canonical) for target in mapping.values()):
        parser.error("Department label mapping contains a target outside departments.csv")
    CANONICAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    CANONICAL_PATH.write_text(json.dumps(canonical, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    required = {"file", "party", "department"}
    if not required.issubset(labels_frame.columns):
        parser.error(f"labels.csv must contain {sorted(required)}")
    state = labels_frame[labels_frame["party"].eq("State")].copy()
    state["raw_department"] = state["department"].fillna("").astype(str).str.strip()
    state["department"] = state["raw_department"].replace(mapping)
    state["department"] = state["department"].replace("", pd.NA)
    unsupported = sorted(set(state["department"].dropna()) - set(canonical))
    if unsupported:
        parser.error(f"Unmapped non-canonical department labels: {unsupported}")

    missing_label_rows = int(state["department"].isna().sum())
    state = state[state["department"].notna()].copy()
    filenames = state["file"].astype(str).tolist()
    missing_files = [name for name in filenames if not (pdf_dir / name).is_file()]
    if missing_files:
        parser.error(f"{len(missing_files)} State petition PDFs missing; first: {missing_files[0]}")

    print(f"State rows in source: {len(labels_frame[labels_frame['party'].eq('State')])}")
    print(f"State rows excluded for missing department: {missing_label_rows}")
    print("Legacy labels normalized:")
    for old, count in state["raw_department"].value_counts().items():
        if old in mapping:
            print(f"  {old} -> {mapping[old]} ({count})")

    print(f"Extracting text from {len(filenames)} State PDFs...")
    texts = [extract_text(pdf_dir / name) for name in filenames]
    empty = [name for name, text in zip(filenames, texts) if not text]
    if empty:
        parser.error(f"{len(empty)} PDFs have no extracted text; first: {empty[0]}")

    targets = state["department"].astype(str).tolist()
    print("Building text-only similarity groups for leakage-aware validation...")
    groups = build_similarity_groups(texts)
    train_idx, validation_idx = choose_group_split(targets, groups)
    print(f"Similarity groups: {len(set(groups))}; train: {len(train_idx)}; validation: {len(validation_idx)}")

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2), min_df=2, max_features=180000,
            sublinear_tf=True, strip_accents="unicode"
        )),
        ("classifier", LogisticRegression(
            max_iter=3000, class_weight="balanced", random_state=SEED
        )),
    ])
    model.fit([texts[i] for i in train_idx], [targets[i] for i in train_idx])
    actual = [targets[i] for i in validation_idx]
    predicted = model.predict([texts[i] for i in validation_idx])
    report = classification_report(
        actual, predicted, labels=canonical, output_dict=True, zero_division=0
    )
    accuracy = float(accuracy_score(actual, predicted))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    report_path = args.output_dir / "m4-department-evaluation.json"
    model_path = args.output_dir / "department_classifier.joblib"
    report_data = {
        "seed": SEED,
        "split": "group holdout over connected components of text-only character-ngram similarity",
        "similarity_group_count": len(set(groups)),
        "train_size": len(train_idx),
        "validation_size": len(validation_idx),
        "source_state_rows": int((labels_frame["party"] == "State").sum()),
        "training_rows_after_normalization": len(state),
        "excluded_missing_department": missing_label_rows,
        "normalized_alias_counts": {
            old: int((state["raw_department"] == old).sum()) for old in mapping
        },
        "class_support_full": dict(Counter(targets)),
        "accuracy": accuracy,
        "classification_report": report,
        "validation_errors": [
            {"file": filenames[index], "actual": targets[index], "predicted": str(pred)}
            for index, pred in zip(validation_idx, predicted)
            if pred != targets[index]
        ],
    }
    report_path.write_text(json.dumps(report_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Evaluation is performed on the held-out groups; refit the deployment model
    # on all eligible State examples after metrics have been recorded.
    model.fit(texts, targets)
    joblib.dump(model, model_path)

    print(f"Validation accuracy: {accuracy:.4f}")
    print(classification_report(actual, predicted, labels=canonical, zero_division=0))
    print(f"Saved model: {model_path}")
    print(f"Saved local evaluation report: {report_path}")
    print("Features: extracted petition text only; filename and metadata excluded.")
    print("Rare classes and held-out classes are reported; confidence/review policy is M5.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
