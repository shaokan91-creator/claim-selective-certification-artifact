# Current Baseline Package

This report compares the current claim-selective system against external-form baselines on the active clean real-source-only split.

Binary-form baselines only emit `answer / abstain`, so action accuracy uses the explicit mapping `answer -> full`, `abstain -> abstain`.
Claim-selective NLI, learned-relation, and full-system rows use the native `full / partial / conflict / abstain` action space.

## dev

| method | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|
| vanilla_answer | 1.0000 | 0.0000 | 0.0000 | 0.0000 |
| binary_answer_abstain | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| verifier_only | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| citation_only | 1.0000 | 0.0000 | 0.0000 | 0.0000 |
| pragaura_style_proxy | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| claim_selective_nli_relation | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| claim_selective_learned_relation | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| claim_selective_full | 0.0000 | 0.0000 | 0.0000 | 1.0000 |

## test_regression

| method | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|
| vanilla_answer | 1.0000 | 0.0000 | 0.0000 | 0.0000 |
| binary_answer_abstain | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| verifier_only | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| citation_only | 1.0000 | 0.0000 | 0.0000 | 0.0000 |
| pragaura_style_proxy | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| claim_selective_nli_relation | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| claim_selective_learned_relation | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| claim_selective_full | 0.0000 | 0.0000 | 0.0000 | 1.0000 |

