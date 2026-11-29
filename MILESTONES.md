# Project Milestones

## Branching and working principle
- Keep `main` stable; implement one milestone per branch created from current `main`.
- Test locally on the milestone branch. Merge after implementation exit criteria and user verification; clean up branches only after merge is confirmed.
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

## M7 — Deployment and submission — DEPLOYMENT COMPLETE; FINAL SUBMISSION PENDING
- [x] Add Render Blueprint and deployment/submission guide.
- [x] Include the two trained models derived from the synthetic case-study data; dataset, petition PDFs and labels remain excluded from Git.
- [x] Deploy the branch to Render: https://ccms-d8j5.onrender.com
- [x] User confirmed the live upload/classification flow with a synthetic petition. The displayed low department score (0.144) correctly triggered human review.
- [ ] Verify the live `/health` and `/docs` endpoints and exercise at least one non-State petition through the deployed service.
- [ ] Record a Loom <=2:30 covering the four assignment prompts.
- [ ] Submit the deployed URL, repository and Loom link; keep the deployment available through 4 Dec 2026.
**Implementation merge gate:** deployment configuration and trained artifacts are present, and the user has verified a successful live classification. Remaining checklist items are final submission/verification tasks and are not represented as completed.

## M8 — OCR fallback — IMPLEMENTED; LOCAL VERIFICATION PENDING
- [x] Add local Tesseract OCR fallback for scanned/low-text PDFs while retaining native PyMuPDF extraction for normal documents.
- [x] Preserve page numbers and expose OCR diagnostics; OCR failures remain reviewable.
- [x] Add Docker deployment image with Tesseract and English language data for Render.
- [x] Add extraction regression tests for native text, OCR fallback and unavailable OCR.
- [ ] User pulls branch, runs `make check`, and tests a scanned synthetic PDF before merge.

## Deferred improvement log
Record non-blocking issues here. Do not interrupt integration milestones unless a defect blocks the required pipeline.
