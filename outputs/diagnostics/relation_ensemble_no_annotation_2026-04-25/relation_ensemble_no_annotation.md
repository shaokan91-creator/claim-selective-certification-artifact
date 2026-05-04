# Relation Ensemble Diagnostic Without Manual Annotation

This diagnostic searches relation-scorer ensemble weights on dev only and applies the selected weights once to the test regression split. It is not human validation and does not use `data/annotation/`.

## Selected Dev Candidate

- selected weights: `{"heuristic": 0.75, "learned": 0.25, "nli": 0.0}`
- selection rule: dev UCCR=0, then maximize Action Accuracy, PAU, and F1.

## Metrics

| split | method | weights | UCCR | PAU | F1 | Action Acc |
|---|---|---|---:|---:|---:|---:|
| dev | heuristic | `{"heuristic": 1.0, "learned": 0.0, "nli": 0.0}` | 0.0000 | 0.9967 | 0.9933 | 0.9013 |
| dev | learned | `{"heuristic": 0.0, "learned": 1.0, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9917 | 0.8917 |
| dev | nli | `{"heuristic": 0.0, "learned": 0.0, "nli": 1.0}` | 0.0000 | 0.8595 | 0.9162 | 0.7357 |
| dev | selected_ensemble | `{"heuristic": 0.75, "learned": 0.25, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9917 | 0.9013 |
| test_regression | heuristic | `{"heuristic": 1.0, "learned": 0.0, "nli": 0.0}` | 0.0000 | 0.9933 | 0.9834 | 0.8715 |
| test_regression | learned | `{"heuristic": 0.0, "learned": 1.0, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9819 | 0.8809 |
| test_regression | nli | `{"heuristic": 0.0, "learned": 0.0, "nli": 1.0}` | 0.0000 | 0.8027 | 0.8727 | 0.6489 |
| test_regression | selected_ensemble | `{"heuristic": 0.75, "learned": 0.25, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9819 | 0.8652 |

## Dev Grid Top Candidates

| rank | weights | UCCR | PAU | F1 | Action Acc |
|---:|---|---:|---:|---:|---:|
| 1 | `{"heuristic": 0.75, "learned": 0.25, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9917 | 0.9013 |
| 2 | `{"heuristic": 1.0, "learned": 0.0, "nli": 0.0}` | 0.0000 | 0.9967 | 0.9933 | 0.9013 |
| 3 | `{"heuristic": 0.5, "learned": 0.5, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9917 | 0.8981 |
| 4 | `{"heuristic": 0.25, "learned": 0.75, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9917 | 0.8949 |
| 5 | `{"heuristic": 0.0, "learned": 1.0, "nli": 0.0}` | 0.0000 | 1.0000 | 0.9917 | 0.8917 |
| 6 | `{"heuristic": 0.0, "learned": 0.75, "nli": 0.25}` | 0.0000 | 1.0000 | 0.9917 | 0.8822 |
| 7 | `{"heuristic": 0.25, "learned": 0.5, "nli": 0.25}` | 0.0000 | 1.0000 | 0.9917 | 0.8758 |
| 8 | `{"heuristic": 0.5, "learned": 0.25, "nli": 0.25}` | 0.0000 | 1.0000 | 0.9917 | 0.8694 |
| 9 | `{"heuristic": 0.0, "learned": 0.5, "nli": 0.5}` | 0.0000 | 0.9933 | 0.9884 | 0.8471 |
| 10 | `{"heuristic": 0.25, "learned": 0.25, "nli": 0.5}` | 0.0000 | 0.9866 | 0.9850 | 0.8376 |
| 11 | `{"heuristic": 0.75, "learned": 0.0, "nli": 0.25}` | 0.0000 | 0.9933 | 0.9884 | 0.8217 |
| 12 | `{"heuristic": 0.0, "learned": 0.25, "nli": 0.75}` | 0.0000 | 0.9666 | 0.9747 | 0.7866 |
| 13 | `{"heuristic": 0.5, "learned": 0.0, "nli": 0.5}` | 0.0000 | 0.9599 | 0.9712 | 0.7771 |
| 14 | `{"heuristic": 0.0, "learned": 0.0, "nli": 1.0}` | 0.0000 | 0.8595 | 0.9162 | 0.7357 |
| 15 | `{"heuristic": 0.25, "learned": 0.0, "nli": 0.75}` | 0.0000 | 0.8294 | 0.8986 | 0.6975 |

## Test Regression Disagreements vs Heuristic

- both correct: `274`; heuristic only: `4`; ensemble only: `2`; both wrong: `39`; disagreements: `7`

| idx | source | claim_type | gold | heuristic | ensemble | question_en |
|---:|---|---|---|---|---|---|
| 7 | pubmedqa | indication | conflict | conflict | partial | Can we measure mesopic pupil size with the cobalt blue light slit-lamp biomicroscopy me... |
| 26 | pubmed_literature | lactation | full | full | partial | Buprenorphine-naloxone use in pregnancy: a systematic review and metaanalysis. |
| 48 | pubmedqa | indication | conflict | conflict | partial | Metered-dose inhalers. Do health care providers know what to teach? |
| 151 | pubmedqa | indication | conflict | conflict | partial | Does the radiographic transition zone correlate with the level of aganglionosis on the ... |
| 158 | openfda | dosage_adjustment | full | partial | full | Does vancomycin require dose adjustment in renal impairment? |
| 172 | openfda | dosage | full | abstain | full | What is the recommended dosage of ibuprofen? |
| 223 | openfda | pregnancy | full | conflict | partial | Can spironolactone be used during pregnancy? |

## Interpretation Guardrails

- Dev chooses the weights; test regression is not used for tuning.
- If the selected ensemble does not beat the heuristic test row, that is useful negative evidence against naive score fusion.
- Any future stronger variant must keep the same no-test-tuning discipline.
