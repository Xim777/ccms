# Project Milestones

## Working principle
**First make every component work together; then improve weak components.** Do not block downstream integration on early model accuracy. Record issues and revisit them in the final refinement milestone.

## M0 — Repository and application scaffold
- [x] Establish repository structure and local run instructions
- [ ] Verify app starts locally
- [ ] Verify health endpoint and upload page
- [ ] Add basic automated tests
**Exit:** app starts and its basic routes/tests work.

## M1 — Dataset reconnaissance
- [ ] Read dataset README and validate CSV schemas
- [ ] Confirm all 1,500 label rows map to PDFs
- [ ] Analyse party and department distributions
- [ ] Inspect representative PDFs (text-based vs scanned, length, respondent section)
- [ ] Record label/data quality findings
**Exit:** reproducible dataset report and documented findings.

## M2 — PDF ingestion and evidence extraction
- [ ] Accept PDF uploads and validate file type/size
- [ ] Extract text locally with PyMuPDF
- [ ] Detect low-text/scanned documents and mark OCR-needed
- [ ] Identify respondent/evidence text spans using a simple first-pass method
- [ ] Add tests using synthetic/sample PDFs
**Exit:** extraction component works independently and through the web/API flow.

## M3 — Party classification baseline
- [ ] Build a simple baseline from labelled training data
- [ ] Split train/validation without leakage
- [ ] Return State/Central/Private
- [ ] Record metrics and failure examples
**Exit:** classifier runs end-to-end; baseline limitations are documented.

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
- [ ] API accepts multipart field \`file\` at \`/api/classify\`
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
Add issues here during implementation; do not interrupt component integration unless a defect blocks the whole system.
