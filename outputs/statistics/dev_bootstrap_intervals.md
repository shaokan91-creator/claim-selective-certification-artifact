# Bootstrap Metric Intervals

- input: `data/splits_candidates/r009_real_source_mainline_v1/dev_eval.jsonl`
- bootstrap_samples: `1000`
- random_seed: `42`

## threshold_only

| metric | point | mean | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.9933 | 0.9936 | 0.9832 | 1.0000 |
| f1 | 0.9754 | 0.9757 | 0.9633 | 0.9870 |
| action_accuracy | 0.5223 | 0.5222 | 0.4682 | 0.5732 |

## full_heuristic

| metric | point | mean | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| f1 | 0.9950 | 0.9951 | 0.9884 | 1.0000 |
| action_accuracy | 0.9204 | 0.9202 | 0.8854 | 0.9490 |

## full_learned

| metric | point | mean | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.9766 | 0.9765 | 0.9568 | 0.9932 |
| f1 | 0.9815 | 0.9815 | 0.9695 | 0.9917 |
| action_accuracy | 0.8758 | 0.8754 | 0.8344 | 0.9108 |

## Delta: full_heuristic - threshold_only

| metric | point delta | mean delta | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.0067 | 0.0064 | 0.0000 | 0.0168 |
| f1 | 0.0196 | 0.0193 | 0.0097 | 0.0299 |
| action_accuracy | 0.3981 | 0.3980 | 0.3408 | 0.4522 |

