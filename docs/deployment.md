# M7 — Deployment and submission

## Target platform: Render
This repository includes a Render Blueprint for the FastAPI service. It deploys the web page, API, and health endpoint. The service is configured for the free instance for assignment demonstration; it may spin down after 15 minutes idle and can take about a minute to wake. Keep the public URL active through 4 December 2026, as required by the case study.

## Before creating the service: supply the trained models
The classifier artifacts are generated locally from the synthetic assignment dataset and are excluded from Git by default. A source-only deployment will serve the page and health check but classification will return HTTP 503 because the model files are missing.

From the repository root, confirm both artifacts exist and inspect their sizes:

```bash
ls -lh artifacts/party_classifier.joblib artifacts/department_classifier.joblib
```

For the simplest reproducible deployment, commit the two model artifacts to this assignment repository only if each is below GitHub's 100 MB per-file limit. These models were trained from the supplied synthetic data; do not add petition PDFs, labels, the dataset ZIP, or any real case documents.

```bash
git add -f artifacts/party_classifier.joblib artifacts/department_classifier.joblib
git commit -m "chore(m7): include trained synthetic-data models for deployment"
git push
```

If either artifact is too large for a normal Git commit, stop before attempting to push it. Use Git LFS or a controlled model-artifact host instead and configure the service to retrieve it securely; do not put large binary model contents in environment variables or Render secret files (Render's combined secret-file size limit is 1 MB).

## Create the Render service
1. Sign in to Render and choose **New → Blueprint**.
2. Connect `Xim777/ccms` and select branch `milestone-7-deployment-submission`.
3. Render reads `render.yaml`. Review the service settings and create the service.
4. Wait for the deployment to finish. Open the generated `https://<service>.onrender.com` URL.

## Smoke test
- Open the public root URL and confirm the upload interface loads.
- Open `/health`; expected JSON: `{"status":"ok"}`.
- Open `/docs`; confirm the FastAPI API documentation loads.
- Upload a synthetic PDF from the supplied dataset. Confirm HTTP 200 and that the response contains `party`, `department` (canonical or null), `confidence`, `needs_review`, `evidence`, and `reason`.
- Test at least one State petition and one non-State petition. For low-confidence/missing-evidence cases, confirm the review flag is shown.
- Never upload actual court/citizen documents. This prototype is restricted to the synthetic case-study dataset.

## Document destination and model choice
The web service receives the uploaded PDF over HTTPS and processes it in the FastAPI service process using PyMuPDF and the local trained scikit-learn/joblib models. No external LLM or document-processing API is called by this implementation. The app does not intentionally save uploaded PDFs to persistent storage; the hosting platform's request/runtime infrastructure and logs remain subject to its own operational policies. Explain this accurately in the Loom; do not claim that the host itself retains no data.

## Loom (maximum 2:30)
Cover the assignment's four required prompts:
1. Dataset observations and resulting changes.
2. Risks to a daily court officer and safeguards (human review, evidence, confidence limitations).
3. Where this fits in the CCMS workflow and the officer's final decision point.
4. Where the petition text goes and why the text-only TF-IDF + Logistic Regression baseline was selected.

Show the live interface briefly, demonstrate one review case, and end with the public URL and repository. Submit the deployed URL, repository URL, and Loom link.
