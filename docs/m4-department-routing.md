# M4 — State department routing

The authoritative output vocabulary is the 38-name list copied from the supplied
`departments.csv` into `app/data/departments.json`. The ZIP and petition PDFs
remain local and are not committed.

## Label normalization

The training script applies the explicit aliases in
`app/data/department_label_mapping.json`. The original `labels.csv` is never
modified. State rows with no department are excluded from department training
and counted in the report. Any unmapped label outside the canonical vocabulary
stops training rather than becoming a model class.

## Train and evaluate

After extracting the supplied ZIP to `data/ccms-ai-case-study/`:

```bash
.venv/bin/python scripts/train_department_classifier.py
```

The script:
- uses only extracted PDF text as features (not filename, court, party, department,
  annotator, or label date);
- holds out connected groups of similar text templates for validation;
- reports per-department precision, recall, F1, and support;
- saves the held-out report locally to `artifacts/m4-department-evaluation.json`;
- refits on all eligible State rows and saves
  `artifacts/department_classifier.joblib` for local app inference.

Rare classes may have too few examples for dependable prediction. M4 exposes the
model probability; M5 will establish the final review/confidence policy.
