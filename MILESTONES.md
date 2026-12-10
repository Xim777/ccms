# Project Milestones — Final Status

**Project engineering scope: M0–M9 integrated.** M0–M8 are complete. M9 (optional hybrid retrieval and LLM classifier) is merged into `main` and off by default; its final validation on the full held-out split is still open. Final external submission steps (recording/submitting the demonstration and confirming hosting availability for the required period) are administrative deliverables, not unfinished engineering milestones.

## Milestone summary

| Milestone | Scope | Status |
|---|---|---|
| M0 | Repository and application scaffold | Complete |
| M1 | Dataset reconnaissance and audit | Complete |
| M2 | PDF ingestion and respondent evidence | Complete |
| M3 | Party classification baseline | Complete |
| M4 | State department routing | Complete |
| M5 | Confidence, evidence, and human-review decisions | Complete |
| M6 | Officer UI and API integration | Complete |
| M7 | Deployment configuration and live prototype | Complete |
| M8 | OCR fallback and scanned-document handling | Complete |
| M9 | Hybrid retrieval + Gemini classifier with agreement-based review | Merged; final validation open |

## M0 — Repository and application scaffold — COMPLETE
- [x] Repository structure, local run instructions, application startup, health endpoint, upload page, and baseline tests.

## M1 — Dataset reconnaissance — COMPLETE
- [x] Audited 1,500 synthetic petition PDFs, labels, distributions, extraction quality, and label anomalies.
- [x] Added reproducible audit script and findings report.

## M2 — PDF ingestion and evidence extraction — COMPLETE
- [x] PDF upload validation and 20 MB limit.
- [x] Page-preserving native text extraction and OCR-needed detection.
- [x] Respondent-section evidence heuristic and ingestion/API tests.

## M3 — Party classification baseline — COMPLETE
- [x] TF-IDF word uni/bigrams with balanced Logistic Regression.
- [x] Similarity-group validation, filename/metadata leakage exclusion, and prediction service.
- [x] Reported validation: accuracy 95.41%, macro F1 0.94. These are dataset-validation results, not a guarantee on unseen real-world court documents.

## M4 — State department routing — COMPLETE
- [x] Canonical department vocabulary and explicit aliases.
- [x] Text-only State department classifier.
- [x] Canonical department output for State; `null` for Central/Private.
- [x] Documented class-support and imbalance limitations.

## M5 — Confidence, evidence, and review — COMPLETE
- [x] Combine party and State-department model scores for the API confidence field.
- [x] Review rules for low scores, missing respondent evidence, and missing State department.
- [x] Return evidence and reason; document that scores are uncalibrated and thresholds are provisional.

## M6 — Web UI and API integration — COMPLETE
- [x] Officer-facing PDF upload and classification result view.
- [x] Display party, department, score, review flag, evidence, and reason.
- [x] Upload/loading states, review warning, and actionable errors.
- [x] Preserve independently callable `POST /api/classify` with multipart field `file`.
- [x] User exercised local UI/API and reported successful project checks.

## M7 — Deployment — COMPLETE
- [x] Render Blueprint and deployment guide.
- [x] Include the two trained synthetic-data model artifacts required by the service.
- [x] Live prototype: https://ccms-d8j5.onrender.com
- [x] User verified a live synthetic-petition classification.
- [x] Keep dataset ZIP, source petition PDFs, and labels out of Git.
- [ ] Final assignment submission (demo recording and submission links) is handled outside repository engineering. Confirm the required hosting window independently.

## M8 — OCR fallback — COMPLETE
- [x] Use native PyMuPDF extraction first; invoke Tesseract for scanned/low-text PDFs.
- [x] Preserve page numbering and expose OCR diagnostics through inspection.
- [x] OCR errors remain explicit and reviewable; OCR-assisted classifications require human verification.
- [x] Add Docker image installing Tesseract and English language data for deployment.
- [x] Add regression coverage for native extraction, OCR fallback, and OCR failure.
- [x] Integrate the OCR implementation and API-contract correction into `main`.

## M9 — Hybrid retrieval and LLM classifier — MERGED, VALIDATION OPEN
- [x] Retrieval index over labelled petitions' respondent sections (`scripts/build_retrieval_index.py`, committed `artifacts/retrieval_index.joblib`).
- [x] Gemini classification with enum-constrained structured output, delimited untrusted text, and three runs per petition for a consistency check.
- [x] Review flag computed in code from independent signals: Gemini self-flag and run consistency, verbatim evidence check, logistic regression and retrieved-neighbour agreement, unfamiliar petitions, weak respondent evidence.
- [x] Fallback to logistic regression with a review flag when Gemini fails; rate limiting and retries for quota errors.
- [x] Off by default behind `CCMS_CLASSIFIER=hybrid`; the six-field API contract is unchanged.
- [x] Evaluation script comparing both pipelines on the group holdout. Preliminary result on 60 petitions: flagged for review 58% to 22%, unflagged errors 1 to 0, accuracy of auto-accepted answers 96% to 100% (47 of 47).
- [x] Prompt rule for mixed respondents (first-named respondent decides the party), from labelled case B91-0001.
- [ ] Run the full held-out split (`--limit 0 --markdown docs/m9-validation-results.md`) and commit the results.
- [ ] Prune or tune review signals that flag correct answers without catching errors.

## Final operating notes
- Use only synthetic assignment documents with this prototype.
- Confidence is not a calibrated probability in either mode; neither pipeline is a legal decision-maker.
- Hybrid mode sends petition text to the Gemini API: synthetic documents only.
- Respondent evidence is heuristic, and OCR output must be checked against the source PDF.
- Render must build the repository Dockerfile (Docker runtime), not its native Python runtime, to include the Tesseract OS package.
