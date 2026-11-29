# Deployment and submission

The prototype is hosted at https://ccms-d8j5.onrender.com.

## Build/runtime
Render's Blueprint uses the repository Dockerfile. The image installs Tesseract OCR and English trained data, installs Python requirements, and starts FastAPI. A Docker runtime is necessary because Render's native Python runtime does not include the Tesseract executable.

## OCR and data handling
OCR runs locally in the application container. PyMuPDF rasterizes pages in memory; the application does not intentionally persist uploaded PDFs or rendered page images. Render infrastructure and logs remain subject to Render's policies. Upload synthetic assignment documents only.

## Final submission checklist
- Verify `/health` and `/docs`.
- Test native-text and scanned synthetic petitions.
- Record the Loom within the assignment's time limit.
- Submit deployed URL, repository, and Loom link.
- Keep the service available for the required evaluation window.
