# M7 — Deployment and submission

## Live deployment
The Render Blueprint deploys the FastAPI service, officer upload page, API and health endpoint from branch `milestone-7-deployment-submission`.

Public prototype: https://ccms-d8j5.onrender.com

The user has confirmed that the live page loads and successfully classifies a synthetic petition. The displayed low department score (0.144) raised the human-review warning as intended. Still complete the endpoint/non-State smoke checks below before final submission.

The service uses Render's free instance for the assignment demonstration; it may spin down after 15 minutes idle and take around a minute to wake. Keep the public URL available through 4 December 2026, as required by the case study.

## Model artifacts and data handling
The two trained model files are committed for this deployment:
- `artifacts/party_classifier.joblib`
- `artifacts/department_classifier.joblib`

They were trained from the supplied synthetic case-study data and are below GitHub's per-file size limit. Do not commit the dataset ZIP, petition PDFs, labels, credentials, or environment files. Do not upload real court/citizen documents.

## Render Blueprint
1. Sign in to Render and choose **New → Blueprint**.
2. Connect `Xim777/ccms` and select branch `milestone-7-deployment-submission`.
3. Render reads `render.yaml`. Review the service settings and create the service.
4. Wait for deployment to finish and open the generated public URL.

## Smoke-test checklist
- [x] Public root/upload interface loads.
- [x] User classified a synthetic State petition through the live UI; result included party, suggested department, score, evidence and a review warning.
- [ ] Open `/health`; expected JSON: `{"status":"ok"}`.
- [ ] Open `/docs`; confirm FastAPI API documentation loads.
- [ ] Test at least one non-State synthetic petition; expected department is null.
- [ ] Confirm response keys: `party`, `department` (canonical or null), `confidence`, `needs_review`, `evidence`, and `reason`.
- [ ] Keep service available through 4 December 2026.
Never upload actual court/citizen documents. This prototype is restricted to the synthetic case-study dataset.

## Document destination and model choice
The web service receives the uploaded PDF over HTTPS and processes it in the FastAPI service process using PyMuPDF and the local trained scikit-learn/joblib models. No external LLM or document-processing API is called by this implementation. The app does not intentionally save uploaded PDFs to persistent storage; the hosting platform's request/runtime infrastructure and logs remain subject to its own operational policies. Explain this accurately in the Loom; do not claim that the host itself retains no data.

## Loom (maximum 2:30)
Cover the assignment's four required prompts:
1. Dataset observations and resulting changes.
2. Risks to a daily court officer and safeguards (human review, evidence, confidence limitations).
3. Where this fits in the CCMS workflow and the officer's final decision point.
4. Where the petition text goes and why the text-only TF-IDF + Logistic Regression baseline was selected.

Show the live interface briefly, demonstrate the review case, and end with the public URL and repository. Submit the deployed URL, repository URL, and Loom link.
