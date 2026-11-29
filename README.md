# CCMS AI Case Study

Prototype for classifying synthetic Madras High Court petition PDFs and routing State cases to a Tamil Nadu Government department.

## Current status
**M0–M4 integrated into main. M5 confidence/review policy is under development on `milestone-5-confidence-review`.**

## Run locally
1. Pull the current milestone branch (see [branch workflow](docs/branch-workflow.md)).
2. Create the environment and install dependencies: `make setup`.
3. Start the app: `make run`.
4. Open `http://127.0.0.1:8000`; API docs: `http://127.0.0.1:8000/docs`.
5. Run tests: `make check`.

## Dataset and model training
Keep the supplied case-study ZIP and extracted data outside Git. Extract it to
`data/ccms-ai-case-study/` (with `labels.csv`, `departments.csv`, and
`petitions/`). Dataset audit instructions are in [M1 findings](docs/m1-dataset-audit.md).

Train party and department models locally:

```bash
python scripts/train_party_classifier.py data/ccms-ai-case-study
python scripts/train_department_classifier.py data/ccms-ai-case-study
```

Model artifacts and evaluation outputs are local under `artifacts/` and ignored
by Git. Models use extracted petition text only; filenames and label metadata
are excluded. Validation uses text-similarity groups to reduce template leakage.

## Classification API
`POST /api/classify` accepts multipart form field `file` containing a PDF.
The response follows the assignment contract: party, canonical department or
null, confidence score, review flag, page-cited evidence, and reason.

The confidence value is a model score, not a calibrated probability. M5
documents the initial review thresholds and limitations in
[the M5 policy](docs/m5-confidence-review.md). Uploaded PDFs are processed
locally with PyMuPDF; no third-party document extraction service is used.

## Data privacy
Do not commit the dataset, petition PDFs, labels, model artifacts, credentials,
or environment files. The supplied case study data is synthetic, but keep bulk
documents outside Git as instructed.
