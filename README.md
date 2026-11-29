# CCMS AI Case Study

Prototype for classifying synthetic Madras High Court petition PDFs and routing State cases to a Tamil Nadu Government department.

## Current status
**M0–M7 are integrated; M8 OCR fallback is implemented on `milestone-8-ocr` and awaits local verification.**

Live prototype: https://ccms-d8j5.onrender.com

## Run locally
1. Pull the active milestone branch (see [branch workflow](docs/branch-workflow.md)).
2. Create the environment and install dependencies: `make setup`.
3. Start the app: `make run`.
4. Open `http://127.0.0.1:8000`; API docs: `http://127.0.0.1:8000/docs`.
5. Install Tesseract locally (`brew install tesseract` on macOS; `sudo apt-get install tesseract-ocr tesseract-ocr-eng` on Debian/Ubuntu).\n6. Run tests: `make check`.

## Officer workflow
Upload a synthetic petition PDF from the home page and choose **Classify PDF**. The result includes the party, State department (when applicable), confidence score, human-review flag, extracted respondent evidence and review reason. The page warns that the model is decision support and not a legal determination.

Confidence is a model score, not a calibrated probability. Respondent evidence is extracted using a heuristic; classification uses the full extracted petition text. Scanned or low-text PDFs trigger local Tesseract OCR automatically. OCR diagnostics are exposed through `/api/inspect`.

## Dataset and model training
Keep the supplied case-study ZIP and extracted data outside Git. Extract it to
`data/ccms-ai-case-study/` (with `labels.csv`, `departments.csv`, and
`petitions/`). Dataset audit instructions are in [M1 findings](docs/m1-dataset-audit.md).

Train party and department models locally:

```bash
python scripts/train_party_classifier.py data/ccms-ai-case-study
python scripts/train_department_classifier.py data/ccms-ai-case-study
```

Training outputs are generated under `artifacts/`. The two deployment model files
(`party_classifier.joblib` and `department_classifier.joblib`) are intentionally
tracked for this synthetic-data assignment so Render can load the classifiers.
Evaluation outputs and other generated artifacts remain local/ignored. Models use
extracted petition text only; filenames and label metadata are excluded. Validation
uses text-similarity groups to reduce template leakage.

## Classification API
`POST /api/classify` accepts multipart form field `file` containing a PDF.
The response follows the assignment contract: party, canonical department or
null, confidence score, review flag, page-cited evidence, and reason. It can be
called independently of the web page.

## Data privacy
Do not commit the dataset ZIP, petition PDFs, labels, credentials, or environment
files. The supplied case-study data and committed model artifacts are synthetic.
Keep bulk documents outside Git; do not upload real court or citizen documents
to this prototype.

## Deployment (M7)
The live prototype is hosted at https://ccms-d8j5.onrender.com.
See [deployment and submission guide](docs/deployment.md) and the Render Blueprint
(`render.yaml`). The two required trained synthetic-data models are included in
Git for this deployment; the dataset and source petition PDFs are not.
