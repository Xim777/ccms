# CCMS AI Case Study

Completed prototype for classifying synthetic Madras High Court petition PDFs into party categories and routing State cases to a canonical Tamil Nadu Government department.

## Project status

**Engineering milestones M0–M8 are complete and integrated into `main`.** The implementation includes PDF ingestion, text extraction with OCR fallback, party and department classifiers, human-review rules, the officer-facing UI, and deployment configuration.

Live prototype: https://ccms-d8j5.onrender.com

See [MILESTONES.md](MILESTONES.md) for the completed scope and [deployment guide](docs/deployment.md) for runtime and final-submission checks.

## Run locally

1. Clone the repository and enter its directory.
2. Create the environment and install dependencies: `make setup`.
3. Install Tesseract locally (`brew install tesseract` on macOS; `sudo apt-get install tesseract-ocr tesseract-ocr-eng` on Debian/Ubuntu).
4. Run the application: `make run`.
5. Open `http://127.0.0.1:8000`; API docs are at `http://127.0.0.1:8000/docs`.
6. Run checks: `make check`.

## Officer workflow

Upload a synthetic petition PDF from the home page and choose **Classify PDF**. The result includes party, State department when applicable, confidence score, human-review flag, extracted respondent evidence, and review reason. The page explains that the model is decision support, not a legal determination.

Confidence is a model score, not a calibrated probability. Respondent evidence is identified by a heuristic; classification uses the extracted petition text. Scanned or low-text PDFs trigger Tesseract OCR automatically. OCR diagnostics are available through `/api/inspect`; OCR-assisted classifications require verification.

## Dataset and model training

Keep the supplied case-study ZIP and extracted dataset outside Git. Extract it to `data/ccms-ai-case-study/` with `labels.csv`, `departments.csv`, and `petitions/`. Dataset audit details are in [M1 findings](docs/m1-dataset-audit.md).

Train the classifiers locally:

```bash
python scripts/train_party_classifier.py data/ccms-ai-case-study
python scripts/train_department_classifier.py data/ccms-ai-case-study
```

Training outputs are generated under `artifacts/`. The two trained synthetic-data model files (`party_classifier.joblib` and `department_classifier.joblib`) are tracked for deployment. Do not commit the dataset ZIP, petition PDFs, labels, credentials, or environment files. Models use petition text; filenames and label metadata are excluded. Validation uses text-similarity groups to reduce template leakage.

## Hybrid LLM mode (optional)

`CCMS_CLASSIFIER=hybrid` switches `/api/classify` to a retrieval plus Gemini pipeline whose review flag is computed from agreement between independent signals. It is off by default. Setup, design and evaluation are in [M9](docs/m9-hybrid-llm.md).

## Classification API

`POST /api/classify` accepts a PDF as multipart form field `file`. It returns the assignment's six-field response contract:

- `party`: State, Central, or Private
- `department`: canonical department name or `null`
- `confidence`: model score from 0 to 1
- `needs_review`: boolean
- `evidence`: respondent evidence text
- `reason`: concise explanation

The endpoint can be called independently of the UI.

## Data and deployment safety

This is a synthetic-data case-study prototype, not a production court system. Do not upload real court/citizen documents. The application does not intentionally persist uploaded PDFs or OCR page images; hosting-provider infrastructure and logs remain subject to the provider's policies.

The live prototype is hosted at https://ccms-d8j5.onrender.com. See [deployment guide](docs/deployment.md) and `render.yaml`. Render must use the Docker runtime for the repository Dockerfile to install Tesseract; the native Python runtime does not install the OS-level OCR executable.
