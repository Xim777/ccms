# Project Milestones

## Branching and working principle
- `main` is the stable, integrated branch. Do not make milestone implementation commits directly on `main`.
- Each milestone gets a dedicated branch created from the current `main`.
- Develop and test the milestone on its branch. Merge only after its exit criteria and local verification pass; then delete the branch before starting the next milestone.
- **First make every component work together; then improve weak components.** Record deferred issues and revisit them in M8 unless they block integration.

## M0 — Repository and application scaffold — COMPLETE
- [x] Establish repository structure and local run instructions
- [x] Verify app starts locally
- [x] Verify health endpoint and upload page
- [x] Add basic automated tests
**Exit:** satisfied; baseline tests passed and user confirmed M0 complete.

## M1 — Dataset reconnaissance — COMPLETE
- [x] Read dataset README and validate CSV schemas
- [x] Confirm all 1,500 label rows map to PDFs
- [x] Analyse party and department distributions
- [x] Inspect representative PDFs (text-based vs scanned, length, respondent section)
- [x] Record label/data quality findings
- [x] Add reproducible audit script and findings report
- [x] User ran the audit locally; PDF mapping/extraction checks passed
**Exit:** satisfied. User ran the script locally; it completed with the expected data-quality findings.

## M2 — PDF ingestion and evidence extraction — COMPLETE
- [x] Accept PDF uploads and validate file type/size (20 MB cap)
- [x] Extract text locally with PyMuPDF, preserving page boundaries
- [x] Detect low-text/scanned documents and mark OCR-needed
- [x] Identify respondent/evidence text spans using a conservative first-pass heuristic
- [x] Add tests using synthetic PDFs and API requests
- [x] User ran `make check`; all tests passed
- [x] PR #2 merged into main
**Exit:** extraction component works independently and through the web/API flow.

## M3 — Party classification baseline — COMPLETE
- [x] Add TF-IDF + balanced Logistic Regression training pipeline
- [x] Add text-similarity grouping and group-held-out validation split
- [x] Exclude filename and label metadata from model features
- [x] Add model loading/prediction component with probability output
- [x] Connect party prediction to `/api/classify` (interim M3 response)
- [x] Add API integration test and training/evaluation report output
- [x] User trained model locally and ran `make check` (13 tests passed)
- [x] Reviewed validation metrics, confusion matrix and 14 errors
- [x] Tested classification through PDF upload/API
- [x] PR #3 merged into main
**Exit:** satisfied. Validation accuracy 95.41%, macro F1 0.94 on synthetic held-out data; limitations documented.

## M4 — State department routing — COMPLETE
- [x] Inspect canonical department vocabulary and audit State labels, missing values, and legacy labels
- [x] Add explicit label aliases; fail training on unmapped labels rather than inventing canonical names
- [x] Train a text-only State department classifier with similarity-group holdout evaluation
- [x] Return exact canonical department labels for State; return null for Central/Private
- [x] Integrate department routing with party classification
- [x] Record class support, per-label metrics, and rare-class limitations
- [x] User trained locally, ran `make check` (17 tests passed), and exercised the API
- [x] PR #4 merged into main
**Exit:** satisfied; model artifacts and dataset remain local/ignored.

## M5 — Decision, evidence, confidence and review — IN PROGRESS
- [x] Combine party and State-department scores into the API confidence field
- [x] Add initial party/department thresholds and human-review rules
- [x] Flag missing respondent-section evidence and missing State department
- [x] Return reason text describing review triggers; preserve exact response fields
- [x] Document that model scores are not calibrated probabilities and thresholds are provisional
- [x] Add policy and API contract tests
- [ ] User run `make check`, verify local API responses and review decisions
- [ ] User approve merge after local validation
**Exit:** response includes the assignment's fields, safely flags uncertainty, and does not treat model output as a legal determination.

## M5 — Decision, evidence, confidence and review
- [ ] Integrate evidence extraction with predictions
- [ ] Add confidence estimate and review rules
- [ ] Handle unreadable, ambiguous, and out-of-scope PDFs safely
- [ ] Validate exact API response schema
**Exit:** complete required response is produced for each supported PDF.

## M6 — Web UI and API integration
- [ ] Upload page displays party, department, confidence, review flag, evidence, reason
- [ ] API accepts multipart field `file` at `/api/classify`
- [ ] Test API independently of UI
- [ ] Add useful errors and loading states
**Exit:** officer can use the prototype and API consumers can call it.

## M7 — Deployment and submission
- [ ] Deploy and smoke-test public URL
- [ ] Verify deployment remains available through 4 Dec 2026
- [ ] Prepare 2:30-minute Loom covering the four required questions
- [ ] Submit deployment, repository, and Loom links
**Exit:** all assignment deliverables submitted.

## M8 — Final refinement (only after M0–M7)
- [ ] Review issues logged during earlier milestones
- [ ] Improve extraction/OCR, respondent identification, classification, and calibration where evidence supports it
- [ ] Re-run regression tests and validation metrics
- [ ] Document known limitations and human-review safeguards

## Deferred improvement log
Add issues here during implementation; do not interrupt the integration milestones unless a defect blocks the pipeline.
