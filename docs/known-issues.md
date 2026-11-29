# Known issues / deferred improvements

- OCR for scanned or image-only petitions is not implemented; ingestion flags low-text PDFs and classification returns 422.
- Respondent extraction is a conservative heading/role heuristic. It can miss unusual formatting and does not resolve legal responsibility.
- Party and department scores are raw model `predict_proba` outputs, not calibrated probabilities. M5 applies explicit initial review thresholds; proper calibration and threshold selection against legal error costs remain deferred.
- Department performance is uneven for rare labels; low scores trigger review, but even high scores do not establish legal responsibility.
- The user-facing HTML currently provides PDF inspection. The full classification display is an M6 item.

Retain the human-review safeguard and revisit quality in M8.
