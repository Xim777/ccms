#!/usr/bin/env python3
"""Compare the original logistic-regression pipeline with the hybrid LLM pipeline.

Usage:
    GEMINI_API_KEY=... python scripts/evaluate_hybrid.py [data/ccms-ai-case-study] --limit 60
    python scripts/evaluate_hybrid.py --no-llm      # free dry run: old pipeline + retrieval only

Both systems are evaluated on the same group-held-out validation split used in
training (similar templates never straddle train and validation). The logistic
regression models and the retrieval index are rebuilt on the training part only,
so no validation petition, or its near-duplicates, can be retrieved.

Outputs (git-ignored): artifacts/hybrid-evaluation.json and
artifacts/hybrid-evaluation-cases.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from hybrid_dataset import CANONICAL_PATH, Record, load_records

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.services.department_classifier import predict_department
from app.services.hybrid_pipeline import classify_hybrid
from app.services.llm_classifier import rate_limiter
from app.services.party_classifier import predict_party
from app.services.retrieval import build_index, neighbor_vote
from app.services.review_policy import decide_review
from scripts.train_party_classifier import build_similarity_groups, grouped_split

SEED = 2026


def lr_pipeline() -> Pipeline:
    """Same configuration as scripts/train_*_classifier.py."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=180000,
                                  sublinear_tf=True, strip_accents="unicode")),
        ("classifier", LogisticRegression(max_iter=3000, class_weight="balanced", random_state=SEED)),
    ])


def stratified_sample(indices: list[int], records: list[Record], limit: int | None) -> list[int]:
    if not limit or limit >= len(indices):
        return list(indices)
    rng = random.Random(SEED)
    by_party: dict[str, list[int]] = defaultdict(list)
    for index in indices:
        by_party[records[index].party].append(index)
    chosen: list[int] = []
    for party, members in sorted(by_party.items()):
        take = max(1, round(limit * len(members) / len(indices)))
        chosen.extend(rng.sample(members, min(take, len(members))))
    return sorted(chosen)


def correctness(record: Record, party: str, department: str | None) -> dict[str, bool | None]:
    party_ok = party == record.party
    if record.party == "State" and record.department is not None:
        department_ok: bool | None = party_ok and department == record.department
    else:
        department_ok = None
    joint_ok = party_ok and (department_ok is not False)
    return {"party_ok": party_ok, "department_ok": department_ok, "joint_ok": joint_ok}


def summarise(rows: list[dict], prefix: str) -> dict:
    n = len(rows)
    flagged = [row for row in rows if row[f"{prefix}_flag"]]
    accepted = [row for row in rows if not row[f"{prefix}_flag"]]
    department_rows = [row for row in rows if row[f"{prefix}_department_ok"] is not None]
    wrong = [row for row in rows if not row[f"{prefix}_joint_ok"]]
    return {
        "cases": n,
        "party_accuracy": sum(row[f"{prefix}_party_ok"] for row in rows) / n,
        "department_accuracy_on_state": (
            sum(bool(row[f"{prefix}_department_ok"]) for row in department_rows) / len(department_rows)
            if department_rows else None
        ),
        "joint_accuracy": sum(row[f"{prefix}_joint_ok"] for row in rows) / n,
        "flag_rate": len(flagged) / n,
        "auto_accepted": len(accepted),
        "auto_accept_precision": (
            sum(row[f"{prefix}_joint_ok"] for row in accepted) / len(accepted) if accepted else None
        ),
        "errors": len(wrong),
        "errors_caught_by_flag": sum(row[f"{prefix}_flag"] for row in wrong),
        "errors_missed_no_flag": sum(not row[f"{prefix}_flag"] for row in wrong),
        "correct_but_flagged": sum(row[f"{prefix}_joint_ok"] for row in flagged),
    }


def signal_report(rows: list[dict]) -> dict:
    names = sorted({name for row in rows for name in row["hybrid_signals"]})
    report = {}
    for name in names:
        fired = [row for row in rows if name in row["hybrid_signals"]]
        # What the flag would look like if this one signal were removed.
        ablated = [
            bool(set(row["hybrid_signals"]) - {name}) or row["ocr_used"] for row in rows
        ]
        report[name] = {
            "fired": len(fired),
            "errors_when_fired": sum(not row["hybrid_joint_ok"] for row in fired),
            "only_signal_on_an_error": sum(
                not row["hybrid_joint_ok"] and set(row["hybrid_signals"]) == {name} for row in rows
            ),
            "flag_rate_without_it": sum(ablated) / len(rows),
            "missed_errors_without_it": sum(
                not row["hybrid_joint_ok"] and not flag for row, flag in zip(rows, ablated)
            ),
        }
    return report


def agreement_report(rows: list[dict]) -> dict:
    buckets: dict[str, list[bool]] = defaultdict(list)
    for row in rows:
        buckets[f"{row['hybrid_confidence']:.2f}"].append(row["hybrid_joint_ok"])
    return {
        score: {"cases": len(values), "joint_accuracy": sum(values) / len(values)}
        for score, values in sorted(buckets.items())
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", nargs="?", type=Path, default=Path("data/ccms-ai-case-study"))
    parser.add_argument("--limit", type=int, default=60, help="validation cases to send to the LLM (0 = all)")
    parser.add_argument("--samples", type=int, default=3, help="LLM runs per petition (1 disables the consistency check)")
    parser.add_argument("--neighbors", type=int, default=5)
    parser.add_argument("--workers", type=int, default=1, help="petitions processed in parallel")
    parser.add_argument("--rpm", type=float, default=10,
                        help="maximum Gemini requests per minute (match your API tier; 0 = no limit)")
    parser.add_argument("--no-llm", action="store_true", help="skip the LLM; evaluate the old pipeline and retrieval only")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    args = parser.parse_args()

    rate_limiter.set_rpm(args.rpm)
    departments = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    print(f"Reading petitions from {args.dataset} ...")
    records = load_records(args.dataset)
    groups = build_similarity_groups([record.text for record in records])
    train_idx, validation_idx = grouped_split([record.party for record in records], groups)
    print(f"Train {len(train_idx)}, validation {len(validation_idx)} (group holdout)")

    print("Training logistic regression on the training split only ...")
    party_model = lr_pipeline().fit([records[i].text for i in train_idx], [records[i].party for i in train_idx])
    state_train = [i for i in train_idx if records[i].party == "State" and records[i].department]
    department_model = lr_pipeline().fit(
        [records[i].text for i in state_train], [records[i].department for i in state_train]
    )
    index = build_index(
        [records[i].excerpt for i in train_idx],
        [records[i].party for i in train_idx],
        [records[i].department for i in train_idx],
        [groups[i] for i in train_idx],
    )

    cases = stratified_sample(validation_idx, records, None if args.no_llm else (args.limit or None))
    print(f"Evaluating {len(cases)} validation petitions{' (no LLM)' if args.no_llm else ''} ...")
    if not args.no_llm:
        calls = len(cases) * args.samples
        minutes = calls / args.rpm if args.rpm else 0
        print(f"About {calls} Gemini calls at up to {args.rpm:g}/min (about {minutes:.0f} min).")
    seen_errors: set[str] = set()

    def evaluate(i: int) -> dict:
        record = records[i]
        row: dict = {"file": record.file, "true_party": record.party, "true_department": record.department,
                     "ocr_used": False}

        party = predict_party(record.text, model=party_model)
        department = predict_department(record.text, model=department_model) if party["party"] == "State" else None
        old = decide_review(
            party_confidence=party["confidence"],
            department_confidence=department["confidence"] if department else None,
            is_state=party["party"] == "State",
            respondent_evidence_found=bool(record.evidence),
        )
        old_department = department["department"] if department else None
        row.update({"old_party": party["party"], "old_department": old_department,
                    "old_confidence": min(party["confidence"], department["confidence"]) if department else party["confidence"],
                    "old_flag": old.needs_review})
        row.update({f"old_{key}": value for key, value in correctness(record, party["party"], old_department).items()})

        neighbors = index.query(record.excerpt, k=args.neighbors, exclude_groups={groups[i]})
        knn_party, _ = neighbor_vote(neighbors, "party")
        knn_department, _ = neighbor_vote([n for n in neighbors if n.party == "State"], "department")
        knn_department = knn_department if knn_party == "State" else None
        row.update({"knn_party": knn_party, "knn_department": knn_department,
                    "top_similarity": neighbors[0].similarity if neighbors else 0.0})
        row.update({f"knn_{key}": value for key, value in correctness(record, knn_party, knn_department).items()})

        if not args.no_llm:
            start = time.perf_counter()
            outcome = classify_hybrid(
                record.text, record.evidence, index=index, party_model=party_model,
                department_model=department_model, departments=departments,
                exclude_groups={groups[i]}, k=args.neighbors, samples=args.samples,
            )
            decision = outcome.decision
            row.update({"hybrid_party": decision.party, "hybrid_department": decision.department,
                        "hybrid_confidence": decision.confidence, "hybrid_flag": decision.needs_review,
                        "hybrid_signals": sorted(decision.signals), "hybrid_reason": decision.reason,
                        "llm_tokens": outcome.llm.total_tokens if outcome.llm else 0,
                        "llm_error": outcome.llm_error or "",
                        "llm_sample_errors": len(outcome.llm.errors) if outcome.llm else 0,
                        "llm_seconds": round(time.perf_counter() - start, 2)})
            row.update({f"hybrid_{key}": value for key, value in
                        correctness(record, decision.party, decision.department).items()})
            if outcome.llm_error and outcome.llm_error not in seen_errors:
                seen_errors.add(outcome.llm_error)
                print(f"  Gemini error on {record.file}: {outcome.llm_error}")
        return row

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        rows = []
        for number, row in enumerate(pool.map(evaluate, cases), start=1):
            rows.append(row)
            if number % 10 == 0 or number == len(cases):
                print(f"  {number}/{len(cases)}")

    knn_rows = [{**row, "knn_flag": False} for row in rows]
    report = {
        "seed": SEED,
        "validation_cases": len(rows),
        "validation_party_counts": dict(Counter(row["true_party"] for row in rows)),
        "old_pipeline": summarise(rows, "old"),
        "retrieval_vote_only": {k: v for k, v in summarise(knn_rows, "knn").items()
                                if k in {"cases", "party_accuracy", "department_accuracy_on_state", "joint_accuracy"}},
    }
    if not args.no_llm:
        llm_rows = [row for row in rows if "llm_unavailable" not in row["hybrid_signals"]]
        report["hybrid_pipeline"] = summarise(rows, "hybrid")
        if llm_rows:
            report["old_pipeline_where_llm_answered"] = summarise(llm_rows, "old")
            report["hybrid_pipeline_where_llm_answered"] = summarise(llm_rows, "hybrid")
        report["hybrid_signals"] = signal_report(rows)
        report["hybrid_accuracy_by_agreement_score"] = agreement_report(rows)
        report["llm"] = {
            "samples_per_petition": args.samples,
            "cases_where_llm_failed": len(rows) - len(llm_rows),
            "llm_error_counts": dict(Counter(row["llm_error"] for row in rows if row["llm_error"])),
            "sampled_runs_that_failed": sum(row["llm_sample_errors"] for row in rows),
            "total_tokens": sum(row["llm_tokens"] for row in rows),
            "mean_tokens_per_petition": sum(row["llm_tokens"] for row in rows) / max(len(llm_rows), 1),
            "mean_seconds_per_petition": sum(row["llm_seconds"] for row in rows) / max(len(rows), 1),
        }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    report_path = args.output_dir / "hybrid-evaluation.json"
    cases_path = args.output_dir / "hybrid-evaluation-cases.csv"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    with cases_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: (";".join(value) if isinstance(value, list) else value) for key, value in row.items()})

    systems = ["old_pipeline"]
    if not args.no_llm:
        systems.append("hybrid_pipeline")
        if "hybrid_pipeline_where_llm_answered" in report:
            systems += ["old_pipeline_where_llm_answered", "hybrid_pipeline_where_llm_answered"]
    metrics = ["party_accuracy", "department_accuracy_on_state", "joint_accuracy", "flag_rate",
               "auto_accept_precision", "errors", "errors_missed_no_flag", "correct_but_flagged"]
    print()
    headers = {"old_pipeline": "old (all)", "hybrid_pipeline": "hybrid (all)",
               "old_pipeline_where_llm_answered": "old (LLM ok)",
               "hybrid_pipeline_where_llm_answered": "hybrid (LLM ok)"}
    print(f"{'metric':34}" + "".join(f"{headers[name]:>18}" for name in systems))
    for metric in metrics:
        cells = []
        for name in systems:
            value = report[name][metric]
            cells.append(f"{value:>18.3f}" if isinstance(value, float) else f"{str(value):>18}")
        print(f"{metric:34}" + "".join(cells))
    print(f"\nRetrieval vote only: {report['retrieval_vote_only']}")
    if not args.no_llm:
        print(f"LLM usage: {report['llm']}")
        if report["llm"]["cases_where_llm_failed"]:
            print("Some Gemini calls failed; see llm_error_counts above. Lower --rpm if they are 429 errors.")
    print(f"\nSaved {report_path} and {cases_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
