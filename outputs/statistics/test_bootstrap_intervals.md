# Bootstrap Metric Intervals

- input: `data/splits_candidates/r009_real_source_mainline_v1/test_eval.jsonl`
- bootstrap_samples: `1000`
- random_seed: `42`

## threshold_only

| metric | point | mean | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.9732 | 0.9732 | 0.9529 | 0.9900 |
| f1 | 0.9620 | 0.9621 | 0.9456 | 0.9756 |
| action_accuracy | 0.5517 | 0.5519 | 0.4953 | 0.6050 |

## full_heuristic

| metric | point | mean | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.9967 | 0.9966 | 0.9870 | 1.0000 |
| f1 | 0.9851 | 0.9852 | 0.9749 | 0.9935 |
| action_accuracy | 0.8997 | 0.9002 | 0.8652 | 0.9310 |

## full_learned

| metric | point | mean | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.9900 | 0.9899 | 0.9765 | 1.0000 |
| f1 | 0.9801 | 0.9803 | 0.9683 | 0.9902 |
| action_accuracy | 0.8652 | 0.8653 | 0.8245 | 0.8997 |

## Delta: full_heuristic - threshold_only

| metric | point delta | mean delta | 95% CI low | 95% CI high |
|---|---:|---:|---:|---:|
| uccr_micro | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| pau_micro | 0.0234 | 0.0235 | 0.0068 | 0.0435 |
| f1 | 0.0231 | 0.0231 | 0.0099 | 0.0381 |
| action_accuracy | 0.3480 | 0.3483 | 0.2915 | 0.4075 |

