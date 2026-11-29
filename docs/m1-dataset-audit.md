# M1 — Dataset reconnaissance

**Dataset source:** supplied synthetic CCMS case-study ZIP  
**Audit date:** 29 November 2026  
**Scope:** inventory, label consistency, PDF extractability, and risks for later validation. No model was trained in M1.

## Inventory and file integrity

- `labels.csv`: 1,500 rows and 6 columns (`file`, `court`, `party`, `department`, `labelled_by`, `labelled_on`).
- `departments.csv`: 38 unique department names; no duplicate entries.
- Petition PDFs: 1,500.
- Every label filename maps to one PDF and every PDF has a label.
- No duplicate filenames, duplicate full label rows, or byte-identical PDF files were found.
- All 1,500 PDFs opened and yielded text using PyMuPDF. No zero-text or extraction-failure PDFs were found in this audit.
- PDF length: 5–7 pages (693 six-page, 623 five-page, 184 seven-page); extracted text length approximately 3,263–5,388 characters (median 3,955).
- The supplied README describes the pack as synthetic.

## Label distributions

| Party | Count | Share |
|---|---:|---:|
| State | 893 | 59.5% |
| Private | 370 | 24.7% |
| Central | 237 | 15.8% |

Annotator/source counts: CELL-1 569, CELL-2 331, CELL-3 380, AUTO 220. All 220 AUTO rows are State rows.

The State department labels are imbalanced: the most frequent is **Municipal Administration and Water Supply (98)**. The full class counts are in `labels.csv`; the audit script prints them when expanded in later versions if needed. Department routing must not be evaluated on Central/Private rows.

## Data quality findings

1. **Department values do not consistently match the required canonical list.** There are 893 State rows: 841 have a department value matching `departments.csv`, 43 contain non-canonical names, and 9 have a missing department. The 43 non-canonical rows use seven legacy/shortened labels:
   - Revenue (20)
   - Social Welfare and Nutritious Meal Programme (8)
   - Industries (6)
   - Personnel and Administrative Reforms (4)
   - Labour and Employment (2)
   - Agriculture (2)
   - Backward Classes, Most Backward Classes and Minorities Welfare (1)

   Do not silently emit these values in the API: its department must be an exact canonical `departments.csv` value or null. Mapping these historical labels to current canonical departments needs an explicit, reviewed mapping; unresolved cases should be flagged for review. The 9 missing State departments are also review cases.

2. **Filename-prefix shortcut / validation leakage risk.** The filename prefix is perfectly associated with party in this dataset: B90 is Private (370), B91 is Central (237), B99 is State (9), and the remaining observed prefixes are State. Many State prefixes also correspond to one department or a small number of departments. The filename itself must never be used as a prediction feature. This pattern also signals that randomly splitting individual PDFs may put highly similar synthetic templates in both train and validation sets and inflate metrics. Before M3/M4, inspect template similarity and design a group-aware holdout; report results separately from any ordinary stratified split.

3. **Document text is extractable but repeated boilerplate is substantial.** Sampled PDFs have a standard petition cover/index and recurring legal phrases. A model may learn generated templates rather than robust respondent/department evidence. Keep evidence extraction anchored to the respondent/body text, not only headers, index pages, or boilerplate.

4. **Class imbalance and small classes.** State departments range from 98 samples down to classes with 1–2 samples. A single overall accuracy score will hide weak departments. Report per-class precision/recall/F1, support, and a human-review policy for rare/ambiguous classes.

## Recommended downstream decisions

- Keep the source ZIP and extracted data outside Git; the repository should contain only the audit code/report, not the 1,500 PDFs or labels.
- Use the exact department list as the output authority.
- Preserve raw labels and record any normalization in a separate reviewed mapping; never rewrite the source CSV.
- Exclude filenames, case-number prefixes, and other dataset-generation identifiers from model features.
- For evaluation, group similar petition templates/families so near-duplicates do not straddle train and validation. Use the same held-out groups for party and department evaluation.
- Treat missing/legacy department labels and low-confidence predictions as review candidates.

## Reproduce

From the repository root, after extracting the supplied ZIP to `data/ccms-ai-case-study/`:

```bash
python scripts/audit_dataset.py data/ccms-ai-case-study
```

The script is read-only. It exits non-zero if label/PDF mappings differ or a PDF cannot be extracted. Label anomalies are reported but do not stop the audit.
