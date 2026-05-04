# Current Baseline Package

This report compares the current claim-selective system against external-form baselines on the active clean real-source-only split.

Binary-form baselines only emit `answer / abstain`, so action accuracy uses the explicit mapping `answer -> full`, `abstain -> abstain`.
Claim-selective NLI, learned-relation, and full-system rows use the native `full / partial / conflict / abstain` action space.

## dev

| method | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|
| vanilla_answer | 0.2070 | 0.7860 | 0.9755 | 0.4968 |
| binary_answer_abstain | 0.0000 | 0.7793 | 0.8535 | 0.4076 |
| verifier_only | 0.0000 | 0.7659 | 0.8450 | 0.3949 |
| citation_only | 0.2070 | 0.7860 | 0.9755 | 0.4968 |
| pragaura_style_proxy | 0.0000 | 0.9732 | 0.9652 | 0.4777 |
| claim_selective_nli_relation | 0.0000 | 0.8595 | 0.9179 | 0.7484 |
| claim_selective_learned_relation | 0.0000 | 0.9766 | 0.9815 | 0.8758 |
| claim_selective_full | 0.0000 | 1.0000 | 0.9950 | 0.9204 |

## test_regression

| method | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|
| vanilla_answer | 0.2194 | 0.7692 | 0.9676 | 0.5862 |
| binary_answer_abstain | 0.0000 | 0.7659 | 0.8373 | 0.4671 |
| verifier_only | 0.0000 | 0.7525 | 0.8287 | 0.4545 |
| citation_only | 0.2194 | 0.7692 | 0.9676 | 0.5862 |
| pragaura_style_proxy | 0.0000 | 0.9599 | 0.9551 | 0.5611 |
| claim_selective_nli_relation | 0.0000 | 0.8094 | 0.8768 | 0.6614 |
| claim_selective_learned_relation | 0.0000 | 0.9900 | 0.9801 | 0.8652 |
| claim_selective_full | 0.0000 | 0.9967 | 0.9851 | 0.8997 |

