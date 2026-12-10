# M9: Hybrid retrieval and LLM classifier

This milestone adds a second classification pipeline that sits alongside the original logistic regression pipeline. It is merged into `main` and switched off by default: `/api/classify` behaves exactly as before unless `CCMS_CLASSIFIER=hybrid` is set.

## Why

The original review flag was driven by raw `predict_proba` scores with hand-picked thresholds:

- The 34-class department model spreads probability thinly, so correct State predictions often scored under 0.60 and were flagged.
- The 3-class party model saturates near 1.0, so a confident mistake cleared 0.70 and was not flagged.
- The respondent-evidence check accepted any line containing the word "respondent", so it almost never fired.
- Four canonical departments have no training examples and could never be predicted.

## How it works

1. **Respondent excerpt.** The respondent section or cause-title caption is extracted with the existing heuristic. A bare mention of "respondent" no longer counts as strong evidence.
2. **Retrieval.** A TF-IDF index fitted on the respondent excerpts of labelled petitions (not whole petitions, so boilerplate does not dominate) returns the 5 most similar labelled petitions.
3. **LLM.** Gemini (default `gemini-3.5-flash-lite`, set with `CCMS_GEMINI_MODEL`) receives the petition, the neighbours' respondent excerpts and labels, and the 38 canonical departments. When the respondents mix parties (for example the Union of India and Tamil Nadu officers), the prompt tells it that the first-named respondent decides the party. Structured output forces `party` and `department` into enums. Petition and example text sit inside delimiters, and the prompt tells the model to ignore instructions inside them. One call runs at temperature 0 (the prediction) and, by default, two more at 0.7 to measure consistency.
4. **Review flag, computed in code** (`app/services/hybrid_policy.py`). The LLM's own `needs_review` is one signal among these:

| Signal | Fires when |
| --- | --- |
| `llm_self_flag` | the LLM says the evidence is insufficient |
| `llm_inconsistent` | repeated LLM runs give different answers |
| `evidence_not_found` | the LLM's evidence quote is not in the petition word for word |
| `lr_party_disagrees` / `lr_department_disagrees` | the original logistic regression model disagrees |
| `neighbors_party_disagrees` / `neighbors_department_disagrees` | the similarity-weighted vote of the retrieved petitions disagrees |
| `neighbors_disagree` | the retrieved petitions disagree among themselves |
| `unfamiliar_petition` | the best retrieval similarity is below 0.30 |
| `department_missing` | the party is State but no department was assigned |
| `weak_respondent_evidence` | no respondent section or caption was located |
| `llm_unavailable` | the API failed; the logistic regression result is returned and flagged |

`confidence` becomes an agreement score: the share of independent votes (LLM runs, neighbour vote, logistic regression) that match the final label. It is not a calibrated probability; the evaluation script reports accuracy at each agreement level so that it can be checked.

## Run locally

```bash
make install                                     # adds google-genai
python scripts/build_retrieval_index.py data/ccms-ai-case-study
export GEMINI_API_KEY=...                        # never commit it
CCMS_CLASSIFIER=hybrid make run
```

## Evaluate

```bash
python scripts/evaluate_hybrid.py data/ccms-ai-case-study --no-llm      # free dry run
python scripts/evaluate_hybrid.py data/ccms-ai-case-study --limit 60    # about 180 Gemini calls
python scripts/evaluate_hybrid.py data/ccms-ai-case-study --limit 0     # whole validation split
```

Gemini API keys have per-minute and per-day request limits that depend on the tier. The script spaces calls to `--rpm` requests per minute (default 10; set it to your tier's limit) and runs one petition at a time. Quota (429) and server errors are retried with exponential backoff, honouring the server's suggested delay; a bad key, unknown model or invalid request fails at once. Each distinct error is printed once, and `llm_error_counts` in the report lists them. Cases where Gemini failed fall back to logistic regression and are flagged, so the table also shows both pipelines restricted to the cases where Gemini answered. In the app, `CCMS_LLM_RPM` sets the same limit.

The script uses the same group-held-out split as training. It retrains the logistic regression models and builds the retrieval index on the training part only, so a validation petition and its near-duplicate templates can never be retrieved. It writes `artifacts/hybrid-evaluation.json` and a per-case CSV, and prints, for the old and new pipelines:

- party, department and joint accuracy;
- flag rate, and precision on cases that skip review;
- errors missed by the flag (wrong and not flagged), and correct cases that were flagged;
- for each hybrid signal, how often it fired, how often it fired on an error, and the flag rate and missed errors if it were removed. Use this to drop signals that add flags without catching errors, and to tune `SIMILARITY_FLOOR` and `NEIGHBOR_MAJORITY_FLOOR`.

## Preliminary results

On 60 petitions from the group-held-out validation split (`--limit 60`, 3 runs per petition, `gemini-3.5-flash-lite`), before the mixed-respondent prompt rule was added:

| Measure | Original | Hybrid |
| --- | --- | --- |
| Flagged for review | 58% (35) | 22% (13) |
| Correct answers flagged anyway | 34 | 12 |
| Wrong answers not flagged | 1 | 0 |
| Accuracy of answers that skip review | 96% | 100% (47 of 47) |
| Party accuracy | 98.3% | 98.3% |
| State department accuracy | 94.1% | 97.1% |
| Party and department both correct | 96.7% | 98.3% |

Gemini used about 6,500 tokens per petition. Sixty petitions is a small sample; the full run below is the validation of record.

## Final validation

Run the whole validation split and write a committable summary:

```bash
python scripts/evaluate_hybrid.py data/ccms-ai-case-study --limit 0 --rpm 10 --markdown docs/m9-validation-results.md
```

The summary adds 95% Wilson confidence intervals, an exact McNemar test on joint accuracy, and six acceptance criteria fixed before the run: Gemini answers at least 99% of petitions; joint accuracy is no worse; no more errors slip through unflagged; fewer petitions are flagged; answers that skip review are at least 98% correct; and the 95% lower bound of that accuracy is at least 95%.

## Limits and data handling

- Synthetic data only. Real petitions must not be sent to an external API without a data-processing agreement that excludes training and keeps processing in India.
- Each petition costs 3 Gemini calls by default (set `CCMS_LLM_SAMPLES=1` to cut cost and drop the consistency signal) and takes seconds rather than milliseconds.
- The retrieval index (`artifacts/retrieval_index.joblib`) is committed so Render can load it. It holds respondent excerpts and labels from the synthetic dataset only. Enabling hybrid mode on Render needs `GEMINI_API_KEY` set as a Render secret; see the [deployment guide](deployment.md).
