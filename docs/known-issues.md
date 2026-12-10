# Known issues / deferred improvements

- OCR (M8) uses local Tesseract with English language data only. It runs automatically on blank pages, or on every page when fewer than one-third of pages have native text. Every OCR-assisted classification is flagged for review, and the officer must check the extracted text against the original PDF.
- If Tesseract is not installed or OCR recovers too little text, `/api/classify` returns 422 with the reason and `/api/inspect` reports `ocr_error`. Deployments must use the Docker runtime so the Tesseract OS package is present.
- Respondent extraction is a conservative heading/role heuristic. It can miss unusual formatting and does not resolve legal responsibility.
- Party and department scores are raw model `predict_proba` outputs, not calibrated probabilities. M5 applies explicit initial review thresholds; proper calibration and threshold selection against legal error costs remain deferred.
- Department performance is uneven for rare labels; low scores trigger review, but even high scores do not establish legal responsibility.
- The officer classification UI (M6) shows party, department, confidence, review flag, respondent evidence, and reason. It is decision support only and keeps no history or audit trail of reviews.

Retain the human-review safeguard for all outputs.
