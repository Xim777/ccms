# Project Milestones

## Branching and working principle
- Keep `main` stable; implement one milestone per branch created from current `main`.
- Test locally on the milestone branch. Merge only after exit criteria and user verification; clean up branches only after merge is confirmed.
- Integrate the required workflow first. Record non-blocking improvements for M8.

## M0 — Repository and application scaffold — COMPLETE
- [x] Repository structure, local run instructions, app startup, health endpoint, upload page and baseline tests.

## M1 — Dataset reconnaissance — COMPLETE
- [x] Audit 1,500 petition PDFs and labels, distributions, extraction quality and label anomalies.
- [x] Add reproducible audit script and findings report; user ran the audit successfully.

## M2 — PDF ingestion and evidence extraction — COMPLETE
- [x] Validate PDF uploads and 20 MB cap; extract page-preserving text; flag OCR-needed PDFs.
- [x] Add respondent-section evidence heuristic and ingestion/API tests; user ran checks successfully.

## M3 — Party classification baseline — COMPLETE
- [x] TF-IDF + balanced Logistic Regression, similarity-group validation, metadata exclusion and prediction service.
- [x] User trained locally and verified API/tests. Held-out accuracy 95.41%, macro F1 0.94; limitations documented.

## M4 — State department routing — COMPLETE
- [x] Canonical department vocabulary and explicit aliases; text-only State department classifier.
- [x] Exact canonical label for State, null for Central/Private; class-support limitations documented.
- [x] User trained locally, tested and exercised API.

## M5 — Decision, evidence, confidence and review — COMPLETE
- [x] Combine party and State-department scores into API confidence.
- [x] Initial thresholds and human-review rules for low scores, missing respondent evidence and missing State department.
- [x] Return review reason and evidence; document uncalibrated scores/provisional thresholds.
- [x] User ran tests and API checks; PR #5 merged to main.

## M6 — Web UI and API integration — COMPLETE
- [x] Implement officer-facing PDF upload and classification result view.
- [x] Show party, department, model score, review flag, evidence and reason.
- [x] Add review warning, upload/loading states and user-facing error messages.
- [x] Keep `POST /api/classify` independently callable with multipart field `file`.
- [x] User pulled branch, ran checks and exercised UI/API using local model artifacts; final `make check` passed.
**Exit:** officer can submit a supported PDF, understand the result/review warning, and receive actionable errors; API contract remains intact.

## M7 — Deployment and submission — IN PROGRESS
- [x] Add Render Blueprint and deployment/submission guide; update M6 status.
- [ ] Provide trained model artifacts to the host without publishing the dataset or petition PDFs.
- [ ] Deploy and smoke-test public URL; keep it available through 4 Dec 2026.
- [ ] Record a Loom <=2:30 covering the four assignment prompts.
- [ ] Submit deployed URL, repository and Loom.
**Exit:** all assignment deliverables submitted.

## M8 — Final refinement (only after M0–M7)
- [ ] Review deferred issues; improve extraction/OCR, respondent identification, classification and calibration only where evidence supports it.
- [ ] Run regression tests and document limitations/human safeguards.

## Deferred improvement log
Record non-blocking issues here. Do not interrupt integration milestones unless a defect blocks the required pipeline.
