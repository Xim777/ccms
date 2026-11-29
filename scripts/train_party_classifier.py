#!/usr/bin/env python3
"""Train and evaluate the M3 party baseline using the local synthetic dataset.

Usage:
    python scripts/train_party_classifier.py [data/ccms-ai-case-study]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import joblib
import pandas as pd
import pymupdf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PARTIES = ("State", "Central", "Private")
SIMILARITY_THRESHOLD = 0.80
VALIDATION_SIZE = 0.20
SEED = 2026


def extract_text(pdf_path: Path) -> str:
    with pymupdf.open(pdf_path) as document:
        return "\n\n".join(page.get_text("text") for page in document).strip()


def build_similarity_groups(texts: list[str]) -> list[int]:
    """Cluster near-template documents using character n-gram text similarity.

    The grouping features are used only to keep similar documents together in
    validation; they are not supplied to the party classifier.
    """
    grouper = TfidfVectorizer(
        analyzer="char",
        ngram_range=(3, 5),
        min_df=2,
        max_features=50000,
        sublinear_tf=True,
    )
    matrix = grouper.fit_transform(texts)
    similarities = cosine_similarity(matrix, dense_output=False).tocoo()

    parent = list(range(len(texts)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for left, right, score in zip(similarities.row, similarities.col, similarities.data):
        if left < right and score >= SIMILARITY_THRESHOLD:
            root_left, root_right = find(int(left)), find(int(right))
            if root_left != root_right:
                parent[root_right] = root_left

    roots = [find(i) for i in range(len(texts))]
    remap: dict[int, int] = {}
    return [remap.setdefault(root, len(remap)) for root in roots]


def grouped_split(labels: list[str], groups: list[int]) -> tuple[list[int], list[int]]:
    """Choose a deterministic group holdout with all party classes on both sides."""
    import numpy as np

    indices = np.arange(len(labels))
    target_size = round(len(labels) * VALIDATION_SIZE)
    best: tuple[float, list[int], list[int]] | None = None

    for seed in range(SEED, SEED + 300):
        splitter = GroupShuffleSplit(
            n_splits=1, test_size=VALIDATION_SIZE, random_state=seed
        )
        train_idx, validation_idx = next(splitter.split(indices, labels, groups))
        train_classes = set(labels[i] for i in train_idx)
        validation_classes = set(labels[i] for i in validation_idx)
        missing = (set(PARTIES) - train_classes) | (set(PARTIES) - validation_classes)
        score = len(missing) * len(labels) + abs(len(validation_idx) - target_size)
        if best is None or score < best[0]:
            best = (score, train_idx.tolist(), validation_idx.tolist())
        if not missing and abs(len(validation_idx) - target_size) <= len(labels) * 0.03:
            return train_idx.tolist(), validation_idx.tolist()

    assert best is not None
    if best[0] >= len(labels):
        raise ValueError(
            "Could not create a group-held-out split containing every party class "
            "in both sets. Review similarity grouping or dataset class coverage."
        )
    return best[1], best[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        nargs="?",
        type=Path,
        default=Path("data/ccms-ai-case-study"),
        help="Extracted dataset directory",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args()

    labels_path = args.dataset / "labels.csv"
    pdf_dir = args.dataset / "petitions"
    if not labels_path.is_file() or not pdf_dir.is_dir():
        parser.error(
            f"Expected labels.csv and petitions/ under {args.dataset}. "
            "Extract the supplied ZIP locally; do not commit it."
        )

    labels_frame = pd.read_csv(labels_path)
    required = {"file", "party"}
    if not required.issubset(labels_frame.columns):
        parser.error(f"labels.csv must contain {sorted(required)}")
    if labels_frame["file"].isna().any() or labels_frame["file"].duplicated().any():
        parser.error("labels.csv contains missing or duplicate filenames")
    if not set(labels_frame["party"].dropna()).issubset(set(PARTIES)):
        parser.error("Party labels must be State, Central, or Private")
    if labels_frame["party"].isna().any():
        parser.error("Party labels contain missing values")

    filenames = labels_frame["file"].astype(str).tolist()
    missing_files = [name for name in filenames if not (pdf_dir / name).is_file()]
    if missing_files:
        parser.error(f"{len(missing_files)} labelled PDFs are missing; first: {missing_files[0]}")

    print(f"Extracting text from {len(filenames)} local PDFs...")
    texts = [extract_text(pdf_dir / name) for name in filenames]
    empty = [name for name, text in zip(filenames, texts) if not text]
    if empty:
        parser.error(f"{len(empty)} PDFs have no extractable text; first: {empty[0]}")

    party_labels = labels_frame["party"].astype(str).tolist()
    print("Grouping similar text templates for validation (filename excluded)...")
    groups = build_similarity_groups(texts)
    print(f"Similarity groups: {len(set(groups))}; threshold: {SIMILARITY_THRESHOLD:.2f}")
    train_idx, validation_idx = grouped_split(party_labels, groups)
    print(f"Train: {len(train_idx)}; validation: {len(validation_idx)}")

    # Filename, court, department, annotator and label date are deliberately
    # excluded. Only the extracted petition text is a model feature.
    model = Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=2,
                    max_features=180000,
                    sublinear_tf=True,
                    strip_accents="unicode",
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                    random_state=SEED,
                ),
            ),
        ]
    )
    model.fit([texts[i] for i in train_idx], [party_labels[i] for i in train_idx])
    actual = [party_labels[i] for i in validation_idx]
    predicted = model.predict([texts[i] for i in validation_idx])
    report = classification_report(
        actual, predicted, labels=list(PARTIES), output_dict=True, zero_division=0
    )
    matrix = confusion_matrix(actual, predicted, labels=list(PARTIES)).tolist()
    accuracy = float(accuracy_score(actual, predicted))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    model_path = args.output_dir / "party_classifier.joblib"
    report_path = args.output_dir / "m3-party-evaluation.json"
    joblib.dump(model, model_path)
    report_data = {
        "seed": SEED,
        "split": "GroupShuffleSplit over connected components of text-only character-ngram cosine similarity",
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "group_count": len(set(groups)),
        "train_size": len(train_idx),
        "validation_size": len(validation_idx),
        "accuracy": accuracy,
        "classification_report": report,
        "confusion_matrix": matrix,
        "confusion_matrix_labels": list(PARTIES),
        "validation_errors": [
            {
                "file": filenames[index],
                "actual": party_labels[index],
                "predicted": str(pred),
                "confidence": float(max(prob)),
            }
            for index, pred, prob in zip(
                validation_idx,
                predicted,
                model.predict_proba([texts[i] for i in validation_idx]),
            )
            if pred != party_labels[index]
        ],
    }
    report_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

    print(f"Validation accuracy: {accuracy:.4f}")
    print(classification_report(actual, predicted, labels=list(PARTIES), zero_division=0))
    print(f"Saved model: {model_path}")
    print(f"Saved local evaluation report: {report_path}")
    print("Model features: extracted PDF text only; filenames/metadata excluded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
