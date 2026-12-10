# Known issues / deferred improvements

- OCR (M8) uses local Tesseract with English language data only. It runs automatically on blank pages, or on every page when fewer than one-third of pages have native text. Every OCR-assisted classification is flagged for review, and the officer must check the extracted text against the original PDF.
- If Tesseract is not installed or OCR recovers too little text, `/api/classify` returns 422 with the reason and `/api/inspect` reports `ocr_error`. Deployments must use the Docker runtime so the Tesseract OS package is present.
- Respondent extraction is a conservative heading/role heuristic. It can miss unusual formatting and does not resolve legal responsibility.
- In the default mode, party and department scores are raw model `predict_proba` outputs, not calibrated probabilities. M5 applies explicit initial review thresholds; the department model's scores are low even when it is right (so correct answers are often flagged), and the party model's are close to 1.0 even when it is wrong. The optional M9 hybrid mode replaces this with an agreement-based review flag.
- Department performance is uneven for rare labels; low scores trigger review, but even high scores do not establish legal responsibility.
- Hybrid mode (M9): the review checks and thresholds (`SIMILARITY_FLOOR`, `NEIGHBOR_MAJORITY_FLOOR`) are starting values; the full held-out validation has not yet been recorded, and preliminary results come from 60 petitions.
- Hybrid mode costs 3 Gemini calls (about 6,500 tokens) per petition and takes seconds per upload. Free-tier quota errors fall back to logistic regression with a review flag. On a public deployment, every upload spends the configured Gemini key's quota.
- Hybrid mode sends petition text and retrieved excerpts to an external API. That is acceptable only for the synthetic dataset; real court documents would need a data-processing agreement or a self-hosted model.
- The retrieval index contains all 1,500 labelled petitions, so uploading one of them retrieves itself and looks more accurate than a new petition would. Use `scripts/evaluate_hybrid.py`, which excludes the test petitions, to measure accuracy.
- The mixed-respondent prompt rule (first-named respondent decides the party) is based on one labelled example and should be confirmed by the full evaluation.
- The officer classification UI (M6) shows party, department, confidence, review flag, respondent evidence, and reason. It is decision support only and keeps no history or audit trail of reviews.

Retain the human-review safeguard for all outputs.
