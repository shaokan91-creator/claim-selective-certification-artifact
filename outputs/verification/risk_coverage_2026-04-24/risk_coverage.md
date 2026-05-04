# Risk-Coverage Analysis

This analysis maps the current task into a standard selective-prediction view.

- coverage: selected critical claims / total gold critical claims
- risk: selected critical claims not marked supportable by gold weak labels / selected critical claims
- threshold-only is traced as a tunable family
- the paper-facing threshold-only baseline is a dev-selected operating point
- full / learned / NLI are fixed operating points

## dev

| operating point | coverage | risk | precision | supported coverage |
|---|---:|---:|---:|---:|
| threshold_only_default | 0.7994 | 0.0518 | 0.9482 | 0.7960 |
| threshold_only_tuned | 0.9873 | 0.0419 | 0.9581 | 0.9933 |
| claim_selective_full | 0.9618 | 0.0099 | 0.9901 | 1.0000 |
| claim_selective_learned_relation | 0.9427 | 0.0135 | 0.9865 | 0.9766 |
| claim_selective_nli_relation | 0.8312 | 0.0153 | 0.9847 | 0.8595 |

## test_regression

| operating point | coverage | risk | precision | supported coverage |
|---|---:|---:|---:|---:|
| threshold_only_default | 0.7931 | 0.0553 | 0.9447 | 0.7993 |
| threshold_only_tuned | 0.9592 | 0.0490 | 0.9510 | 0.9732 |
| claim_selective_full | 0.9592 | 0.0261 | 0.9739 | 0.9967 |
| claim_selective_learned_relation | 0.9561 | 0.0295 | 0.9705 | 0.9900 |
| claim_selective_nli_relation | 0.7931 | 0.0435 | 0.9565 | 0.8094 |

