# Known issues / deferred improvements

Track component gaps here while continuing the integration milestones.

- OCR for scanned or image-only petitions is not implemented; ingestion now flags low-text PDFs.
- Respondent extraction is a conservative heading/role heuristic. It can miss unusual formatting and does not resolve legal responsibility.
- Party and department classifiers are not implemented.
- Confidence calibration and human-review rules are not implemented.
- The /api/classify endpoint intentionally returns a placeholder status until classification is wired in.

Do not tune these in isolation before the remaining pipeline components are connected. Resolve them in milestone order and revisit quality in M8.
