# CCMS AI Case Study

Prototype for classifying synthetic Madras High Court petition PDFs and routing State cases to a Tamil Nadu Government department.

## Current status
**M0 complete. M1 dataset reconnaissance implemented on branch `milestone-1-dataset-audit`; run the audit locally and confirm before merging.**

## Run locally
1. Pull the current milestone branch (see [branch workflow](docs/branch-workflow.md)).
2. Create the environment and install dependencies: `make setup`.
3. Start the app: `make run`.
4. Open `http://127.0.0.1:8000`; API docs: `http://127.0.0.1:8000/docs`.
5. Run tests: `make test`.

## Dataset audit (M1)
Keep the supplied case-study ZIP and extracted data outside Git. Extract it locally so the directory is `data/ccms-ai-case-study/` (containing `labels.csv`, `departments.csv`, and `petitions/`). Then run:

```bash
python scripts/audit_dataset.py data/ccms-ai-case-study
```

Read [M1 findings](docs/m1-dataset-audit.md). The audit script is read-only. Do not commit the dataset, petition PDFs, labels, credentials, or environment files.

## Required API
`POST /api/classify` with multipart form field `file` containing a PDF. The final response must follow the assignment's JSON contract.

## Engineering approach
Build each component and connect it end-to-end first. Record weak or incomplete components in `MILESTONES.md` and `docs/known-issues.md`. Do not repeatedly tune a component while required downstream components are still missing. Refinement and model tuning come after the complete pipeline works.

## Data privacy
The initial PDF extraction uses PyMuPDF locally; uploaded documents are not sent to a third-party extraction API. Keep all supplied synthetic data outside Git as well, to avoid accidentally including bulk case documents in commits.
