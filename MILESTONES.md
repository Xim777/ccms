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

## M3 — Party classification baseline — IN PROGRESS
- [x] Add TF-IDF + balanced Logistic Regression training pipeline
- [x] Add text-similarity grouping and group-held-out validation split
- [x] Exclude filename and label metadata from model features
- [x] Add model loading/prediction component with probability output
- [x] Connect party prediction to `/api/classify` (interim M3 response)
- [x] Add API integration test and training/evaluation report output
- [ ] User runs `make check` and trains the model locally
- [ ] Review group split, metrics, confusion matrix and errors before merge
**Exit:** local training succeeds; metrics/failure examples reviewed; classifier runs through PDF upload and API; limitations documented.

## M4 — State department routing
- [ ] Load authoritative department names from departments.csv
- [ ] Build department prediction for State cases
- [ ] Ensure exact department-name output
- [ ] Return null department for Central/Private
- [ ] Record department-level metrics and weak classes
**Exit:** party + department predictions work together.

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
