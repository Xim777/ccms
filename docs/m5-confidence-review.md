# M5 — Decision, evidence, confidence and review

This policy applies to the default pipeline. The optional hybrid mode (`CCMS_CLASSIFIER=hybrid`) uses the agreement-based policy in [M9](m9-hybrid-llm.md).

## API decision policy

The `/api/classify` endpoint combines the M3 party prediction and (for State cases only) the M4 department prediction. Its required JSON fields remain `party`, `department`, `confidence`, `needs_review`, `evidence`, and `reason`.

- `confidence` is the party model's maximum class score for Central/Private. For State, it is the lower of the party and department maximum class scores.
- These scikit-learn `predict_proba` scores are **not calibrated probabilities**. They are bounded model scores; do not interpret them as a validated chance that the legal answer is correct.
- Initial operational review thresholds are 0.70 for party and 0.60 for department. They are prototype guardrails, not learned calibration cutoffs.
- Review is required if the party score is below threshold, a State department score is below threshold or missing, or the respondent-section heuristic cannot locate an excerpt.
- Central and Private predictions never run department routing and return `department: null`.
- The reason identifies review triggers. Even when automated checks pass, it reminds the officer to verify legal responsibility.

## Evidence and safe failures

The evidence field returns page-numbered excerpts located by the M2 respondent heading/role heuristic. The classifier receives extracted petition text; these excerpts are not feature-level explanations. If no excerpt is found, the response states that and the review policy flags the case.

Unreadable or invalid PDFs return 400, PDFs with insufficient extractable text after the M8 OCR fallback return 422, and unavailable model artifacts return 503. The service does not guess a party or department in these cases.

## Limitations

Thresholds are not calibrated against legal error costs. Respondent-section detection is heuristic and cannot decide whether a respondent is legally responsible. Department performance is uneven for rare classes. Human verification remains necessary before legal responsibility or a filing deadline is treated as established.
