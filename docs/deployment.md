# Deployment and submission

Live prototype: https://ccms-d8j5.onrender.com

## Runtime

Render must build the repository's root `Dockerfile`. The Docker image installs Tesseract OCR and English trained data, installs Python requirements, and starts FastAPI. **Use Render's Docker runtime, not the native Python runtime**; native Python builds run `pip install` but do not install the OS-level Tesseract executable.

The Dockerfile path is `./Dockerfile`, with the repository root as Docker context. If the existing Render service is still configured as Python, change its runtime to Docker or create a Docker-backed web service. Confirm build logs contain Docker image build steps and the Tesseract apt package installation.

## OCR and data handling

OCR runs inside the application container. PyMuPDF rasterizes pages in memory; the application does not intentionally persist uploaded PDFs or rendered page images. Hosting-provider infrastructure and logs remain subject to provider policies. Upload synthetic assignment documents only.

## Final assignment checklist

- Check `/health` and `/docs` on the deployed service.
- Exercise native-text and scanned synthetic petitions after the Docker deployment is confirmed.
- Record the assignment demonstration within its time limit.
- Submit the deployed URL, repository, and demonstration link.
- Keep the service available for the required evaluation window.

## Hybrid LLM mode on Render (optional)

The hybrid mode stays off until `CCMS_CLASSIFIER=hybrid` is set, so merging this code does not change the live site.

1. The retrieval index `artifacts/retrieval_index.joblib` is committed (Render cannot build it because the dataset is not in the repository). Rebuild it with `python scripts/build_retrieval_index.py data/ccms-ai-case-study` and commit it again whenever the labels change.
2. The hybrid code is on `main`; without `CCMS_CLASSIFIER=hybrid`, Render serves the original pipeline.
3. In the Render dashboard, open the service, then **Environment**, and add:
   - `GEMINI_API_KEY`: your key, as a secret. Never put it in `render.yaml` or the repository.
   - `CCMS_CLASSIFIER` = `hybrid`
   - `CCMS_LLM_RPM`: your Gemini tier's requests-per-minute limit
   - `CCMS_LLM_SAMPLES` = `3` (or `1` to cut Gemini usage to a third and drop the consistency check)
4. Save. Render redeploys with the hybrid mode. To roll back, delete `CCMS_CLASSIFIER` or set it to `lr`.

The site is public, so every upload spends your Gemini quota. Set a budget or quota cap in Google Cloud. If Gemini fails or the quota runs out, the app returns the logistic regression result with the review flag set.
