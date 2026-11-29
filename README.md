# CCMS AI Case Study

Prototype for classifying synthetic Madras High Court petition PDFs and routing State cases to a Tamil Nadu Government department.

## Current status
**Milestone 0 — project scaffold.** The application shell and PDF text extraction are being established before model refinement.

## Run locally
1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies: \`pip install -r requirements.txt\`
3. Start the app: \`uvicorn app.main:app --reload\`
4. Open \`http://127.0.0.1:8000\`.
5. API documentation: \`http://127.0.0.1:8000/docs\`.

## Dataset
Keep the supplied case-study ZIP and extracted data outside Git. Place the extracted folder at \`data/ccms-ai-case-study/\` locally. The repository intentionally does not commit petition PDFs or labels.

## Required API
\`POST /api/classify\` with multipart form field \`file\` containing a PDF. The final response must follow the assignment's JSON contract.

## Engineering approach
Build each component and connect it end-to-end first. Record weak or incomplete components in \`MILESTONES.md\` and \`docs/known-issues.md\`. Do not repeatedly tune a component while required downstream components are still missing. Refinement and model tuning come after the complete pipeline works.

## Data privacy
The initial PDF extraction uses PyMuPDF locally; uploaded documents are not sent to a third-party extraction API. Do not commit real case documents, credentials, or environment files.
