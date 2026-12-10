# M3 — Party classification baseline

## Implemented

- Local PDF text extraction is reused from M2.
- Training uses TF-IDF word unigrams/bigrams and balanced Logistic Regression.
- Only extracted petition text is used as a prediction feature. Filename, court, department, annotator and label date are excluded.
- A separate character-ngram similarity representation groups related document templates for the validation split; it is used only for splitting, not classification.
- Validation metrics include accuracy, per-class precision/recall/F1/support, a confusion matrix and misclassified examples.
- The trained pipeline is saved to `artifacts/party_classifier.joblib` (tracked for deployment since M7); the report is saved to `artifacts/m3-party-evaluation.json` (git-ignored).

## Run

From the repository root, with the dataset extracted locally and the virtual environment installed:

```bash
python scripts/train_party_classifier.py data/ccms-ai-case-study
make check
```

The model artifact must exist before `POST /api/classify` can run. If it is absent, the API returns HTTP 503 and explains how to train it. Set `CCMS_PARTY_MODEL` to override the default artifact path.

## Validation caveat

The supplied petitions are synthetic and share recurring legal/document templates. The group split attempts to prevent highly similar text from crossing train/validation. The similarity threshold is a practical heuristic, not a guarantee of independent real-world cases. Review the group count, validation support, metrics and error examples in the generated report before interpreting performance. If the grouping produces too few usable groups or omits a party class, training stops rather than silently falling back to a random split.

## Interim API behavior (historical)

M3 supplies the party label and maximum class probability. Department routing is not implemented until M4, so department is temporarily null and every prediction is marked for human review. M5 will define final evidence, confidence calibration and review rules.