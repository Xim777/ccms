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
