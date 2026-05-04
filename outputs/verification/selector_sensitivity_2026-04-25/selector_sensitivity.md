# Selector Threshold Sensitivity

One-at-a-time perturbations around the paper-facing operating points.
This is a robustness check, not an additional tuning pass.

## Dev

| family | variant | UCCR | PAU | F1 | Action Acc |
|---|---|---:|---:|---:|---:|
| threshold-only | threshold-only:base | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| threshold-only | threshold-only:support-0.05 | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| threshold-only | threshold-only:support+0.05 | 0.0000 | 0.9933 | 0.9754 | 0.5191 |
| threshold-only | threshold-only:conflict-0.05 | 0.0000 | 0.9732 | 0.9652 | 0.5223 |
| threshold-only | threshold-only:conflict+0.05 | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| threshold-only | threshold-only:condition_limited-0.05 | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| threshold-only | threshold-only:condition_limited+0.05 | 0.0000 | 0.8161 | 0.8777 | 0.4076 |
| threshold-only | threshold-only:limitation-0.05 | 0.0000 | 0.9933 | 0.9754 | 0.5318 |
| threshold-only | threshold-only:limitation+0.05 | 0.0000 | 0.9933 | 0.9754 | 0.5287 |
| full selector | full:base | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:support-0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:support+0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:conflict-0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:conflict+0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:condition_limited-0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:condition_limited+0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:limitation-0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| full selector | full:limitation+0.05 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |

## Test regression

| family | variant | UCCR | PAU | F1 | Action Acc |
|---|---|---:|---:|---:|---:|
| threshold-only | threshold-only:base | 0.0000 | 0.9732 | 0.9620 | 0.5517 |
| threshold-only | threshold-only:support-0.05 | 0.0000 | 0.9732 | 0.9620 | 0.5517 |
| threshold-only | threshold-only:support+0.05 | 0.0000 | 0.9732 | 0.9620 | 0.5486 |
| threshold-only | threshold-only:conflict-0.05 | 0.0000 | 0.9632 | 0.9568 | 0.5517 |
| threshold-only | threshold-only:conflict+0.05 | 0.0000 | 0.9732 | 0.9620 | 0.5517 |
| threshold-only | threshold-only:condition_limited-0.05 | 0.0000 | 0.9732 | 0.9620 | 0.5517 |
| threshold-only | threshold-only:condition_limited+0.05 | 0.0000 | 0.8094 | 0.8721 | 0.4671 |
| threshold-only | threshold-only:limitation-0.05 | 0.0000 | 0.9732 | 0.9620 | 0.5517 |
| threshold-only | threshold-only:limitation+0.05 | 0.0000 | 0.9732 | 0.9620 | 0.5674 |
| full selector | full:base | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:support-0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:support+0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:conflict-0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:conflict+0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:condition_limited-0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:condition_limited+0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:limitation-0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| full selector | full:limitation+0.05 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |

Interpretation: the full selector remains primarily an intent-aware policy layer; many high-impact decisions are governed by intent-conditioned branches rather than by a single global support threshold.
