# CCMS AI Case Study

Prototype for classifying synthetic Madras High Court petition PDFs into party categories and routing State cases to a canonical Tamil Nadu Government department. It ships two pipelines: the original TF-IDF and logistic regression classifier (default), and an optional hybrid that adds retrieval of similar labelled petitions and Gemini, with the review flag decided by agreement between independent sources.

## Project status

**Engineering milestones M0–M9 are integrated into `main`.** The implementation includes PDF ingestion, text extraction with OCR fallback, party and department classifiers, human-review rules, the officer-facing UI, deployment configuration, and (M9) the optional hybrid retrieval and LLM classifier. M9's final validation on the full held-out split is still to be run and recorded in `docs/m9-validation-results.md`.

Live prototype: [https://ccms-petition-classifier.onrender.com](https://ccms-petition-classifier.onrender.com)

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

In the default mode, confidence is the logistic regression model's score, not a calibrated probability. In hybrid mode, confidence is the share of independent votes (repeated Gemini runs, similar labelled petitions, the logistic regression model) that agree with the result, and the evidence starts with the passage Gemini quoted. Respondent evidence is identified by a heuristic; classification uses the extracted petition text. Scanned or low-text PDFs trigger Tesseract OCR automatically. OCR diagnostics are available through `/api/inspect`; OCR-assisted classifications require verification.

## Dataset and model training

Keep the supplied case-study ZIP and extracted dataset outside Git. Extract it to `data/ccms-ai-case-study/` with `labels.csv`, `departments.csv`, and `petitions/`. Dataset audit details are in [M1 findings](docs/m1-dataset-audit.md).

Train the classifiers locally:

```bash
python scripts/train_party_classifier.py data/ccms-ai-case-study
python scripts/train_department_classifier.py data/ccms-ai-case-study
```

Build the hybrid mode's retrieval index (respondent excerpts and labels of the labelled petitions):

```bash
python scripts/build_retrieval_index.py data/ccms-ai-case-study
```

Training outputs are generated under `artifacts/`. Three synthetic-data artifacts are tracked for deployment: `party_classifier.joblib`, `department_classifier.joblib` and `retrieval_index.joblib`. Do not commit the dataset ZIP, petition PDFs, labels, credentials, or environment files. Models use petition text; filenames and label metadata are excluded. Validation uses text-similarity groups to reduce template leakage.

## Hybrid LLM mode (optional)

`CCMS_CLASSIFIER=hybrid` switches `/api/classify` to a retrieval plus Gemini pipeline whose review flag is computed from agreement between independent signals. It is off by default and needs `GEMINI_API_KEY`; see `.env.example` for the other settings. Setup, design, evaluation and results are in [M9](docs/m9-hybrid-llm.md).

```bash
export GEMINI_API_KEY=your_key
export CCMS_CLASSIFIER=hybrid
make run
```

Compare both pipelines on the group-held-out split:

```bash
python scripts/evaluate_hybrid.py data/ccms-ai-case-study --limit 60 --rpm 10
```

## Classification API

`POST /api/classify` accepts a PDF as multipart form field `file`. It returns the assignment's six-field response contract:

- `party`: State, Central, or Private
- `department`: canonical department name or `null`
- `confidence`: from 0 to 1; the model score in default mode, the agreement share in hybrid mode
- `needs_review`: boolean
- `evidence`: respondent evidence text
- `reason`: concise explanation

The endpoint can be called independently of the UI.

## Data and deployment safety

This is a synthetic-data case-study prototype, not a production court system. Do not upload real court/citizen documents. In hybrid mode the petition text and similar labelled excerpts are sent to the Gemini API. The application does not intentionally persist uploaded PDFs or OCR page images; hosting-provider infrastructure and logs remain subject to the provider's policies.

The live prototype is hosted at https://ccms-d8j5.onrender.com. See [deployment guide](docs/deployment.md) and `render.yaml`. Render must use the Docker runtime for the repository Dockerfile to install Tesseract; the native Python runtime does not install the OS-level OCR executable.
