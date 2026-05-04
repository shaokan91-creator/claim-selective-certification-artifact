# Current Baseline Package

This report compares the current claim-selective system against external-form baselines on the active clean real-source-only split.

Binary-form baselines only emit `answer / abstain`, so action accuracy uses the explicit mapping `answer -> full`, `abstain -> abstain`.
Claim-selective NLI, learned-relation, and full-system rows use the native `full / partial / conflict / abstain` action space.

## dev

| method | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|
| vanilla_answer | 0.2439 | 0.7564 | 0.9750 | 0.3902 |
| binary_answer_abstain | 0.0000 | 0.7564 | 0.8429 | 0.3780 |
| verifier_only | 0.0000 | 0.7564 | 0.8429 | 0.3780 |
| citation_only | 0.2439 | 0.7564 | 0.9750 | 0.3902 |
| pragaura_style_proxy | 0.0000 | 1.0000 | 0.9873 | 0.3902 |
| claim_selective_nli_relation | 0.0000 | 0.7949 | 0.8671 | 0.5488 |
| claim_selective_learned_relation | 0.0000 | 0.9103 | 0.9342 | 0.6341 |
| claim_selective_full | 0.0000 | 1.0000 | 0.9873 | 0.7805 |

## test_regression

| method | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|
| vanilla_answer | 0.1923 | 0.7826 | 0.9388 | 0.3974 |
| binary_answer_abstain | 0.0000 | 0.7681 | 0.8092 | 0.3846 |
| verifier_only | 0.0000 | 0.7681 | 0.8092 | 0.3846 |
| citation_only | 0.1923 | 0.7826 | 0.9388 | 0.3974 |
| pragaura_style_proxy | 0.0000 | 0.9275 | 0.9343 | 0.3590 |
| claim_selective_nli_relation | 0.0000 | 0.8551 | 0.8613 | 0.4872 |
| claim_selective_learned_relation | 0.0000 | 0.9565 | 0.9296 | 0.5769 |
| claim_selective_full | 0.0000 | 1.0000 | 0.9583 | 0.7692 |

