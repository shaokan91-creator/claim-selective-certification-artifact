# Data coupling and leakage audit

Split dir: `data\splits_candidates\r009_real_source_mainline_v1`

## Summary
| Split | n | Global majority acc | Intent-majority acc | Intent train coverage | Status in prediction claims | Stored intent mismatches |
|---|---:|---:|---:|---:|---:|---:|
| train | 1470 | 0.5714 | nan | nan | 0 | 1470 |
| dev | 314 | 0.4968 | 0.9013 | 1.0000 | 0 | 0 |
| test | 319 | 0.5862 | 0.8934 | 1.0000 | 0 | 0 |

## Weak label -> action
### train
```json
{
  "full_support": {
    "full": 840
  },
  "conflict": {
    "conflict": 99
  },
  "conditional_support": {
    "partial": 531
  }
}
```
### dev
```json
{
  "conditional_support": {
    "partial": 143
  },
  "full_support": {
    "full": 156
  },
  "conflict": {
    "conflict": 15
  }
}
```
### test
```json
{
  "conditional_support": {
    "partial": 112
  },
  "full_support": {
    "full": 187
  },
  "conflict": {
    "conflict": 20
  }
}
```

## Top intent purities
### train
| Intent | n | majority | purity | counts |
|---|---:|---|---:|---|
| indication | 148 | full | 0.622 | `{"conflict": 28, "partial": 28, "full": 92}` |
| administration | 96 | full | 0.969 | `{"full": 93, "partial": 3}` |
| contraindication | 96 | full | 0.979 | `{"full": 94, "conflict": 2}` |
| adverse_reaction | 94 | full | 0.989 | `{"full": 93, "conflict": 1}` |
| evidence_synthesis | 90 | partial | 0.889 | `{"partial": 80, "full": 9, "conflict": 1}` |
| interaction | 74 | full | 0.622 | `{"full": 46, "partial": 20, "conflict": 8}` |
| pregnancy | 62 | partial | 0.468 | `{"full": 28, "conflict": 5, "partial": 29}` |
| dosage | 55 | full | 0.982 | `{"full": 54, "conflict": 1}` |
| adverse_reaction_frequency | 51 | partial | 1.000 | `{"partial": 51}` |
| missed_dose | 50 | partial | 1.000 | `{"partial": 50}` |
| treatment_duration | 50 | partial | 1.000 | `{"partial": 50}` |
| driving_safety | 49 | partial | 0.959 | `{"partial": 47, "conflict": 1, "full": 1}` |
| overdose_management | 49 | full | 1.000 | `{"full": 49}` |
| storage | 48 | full | 1.000 | `{"full": 48}` |
| pharmacokinetics | 46 | full | 0.870 | `{"partial": 6, "full": 40}` |
| adverse_reaction_specific | 44 | full | 1.000 | `{"full": 44}` |
| alcohol_interaction | 44 | conflict | 1.000 | `{"conflict": 44}` |
| monitoring | 41 | partial | 0.976 | `{"partial": 40, "full": 1}` |
| overdose | 41 | partial | 1.000 | `{"partial": 41}` |
| food_interaction | 40 | partial | 1.000 | `{"partial": 40}` |

### dev
| Intent | n | majority | purity | counts |
|---|---:|---|---:|---|
| indication | 32 | full | 0.688 | `{"full": 22, "partial": 8, "conflict": 2}` |
| contraindication | 23 | full | 1.000 | `{"full": 23}` |
| adverse_reaction | 21 | full | 0.952 | `{"full": 20, "partial": 1}` |
| monitoring | 20 | partial | 1.000 | `{"partial": 20}` |
| evidence_synthesis | 16 | partial | 1.000 | `{"partial": 16}` |
| interaction | 16 | full | 0.625 | `{"full": 10, "partial": 5, "conflict": 1}` |
| overdose | 15 | partial | 1.000 | `{"partial": 15}` |
| administration | 14 | full | 1.000 | `{"full": 14}` |
| treatment_duration | 14 | partial | 0.929 | `{"partial": 13, "full": 1}` |
| food_interaction | 12 | partial | 1.000 | `{"partial": 12}` |
| missed_dose | 12 | partial | 1.000 | `{"partial": 12}` |
| adverse_reaction_frequency | 11 | partial | 1.000 | `{"partial": 11}` |
| patient_counseling | 11 | full | 1.000 | `{"full": 11}` |
| research_question | 11 | full | 0.545 | `{"conflict": 2, "full": 6, "partial": 3}` |
| alcohol_interaction | 10 | conflict | 1.000 | `{"conflict": 10}` |
| adverse_reaction_specific | 9 | full | 1.000 | `{"full": 9}` |
| driving_safety | 9 | partial | 1.000 | `{"partial": 9}` |
| overdose_management | 9 | full | 1.000 | `{"full": 9}` |
| pregnancy | 9 | partial | 0.667 | `{"partial": 6, "full": 3}` |
| mechanism_of_action | 7 | full | 1.000 | `{"full": 7}` |

### test
| Intent | n | majority | purity | counts |
|---|---:|---|---:|---|
| indication | 28 | full | 0.857 | `{"full": 24, "conflict": 1, "partial": 3}` |
| administration | 19 | full | 1.000 | `{"full": 19}` |
| adverse_reaction | 19 | full | 1.000 | `{"full": 19}` |
| evidence_synthesis | 17 | partial | 0.882 | `{"partial": 15, "full": 2}` |
| adverse_reaction_specific | 15 | full | 1.000 | `{"full": 15}` |
| contraindication | 15 | full | 1.000 | `{"full": 15}` |
| interaction | 15 | full | 0.600 | `{"full": 9, "partial": 5, "conflict": 1}` |
| pregnancy | 15 | partial | 0.467 | `{"full": 6, "conflict": 2, "partial": 7}` |
| pharmacokinetics | 13 | full | 0.769 | `{"full": 10, "partial": 3}` |
| storage | 13 | full | 1.000 | `{"full": 13}` |
| dosage | 12 | full | 1.000 | `{"full": 12}` |
| research_question | 12 | full | 0.500 | `{"conflict": 5, "full": 6, "partial": 1}` |
| driving_safety | 11 | partial | 1.000 | `{"partial": 11}` |
| food_interaction | 11 | partial | 1.000 | `{"partial": 11}` |
| overdose | 11 | partial | 1.000 | `{"partial": 11}` |
| mechanism_of_action | 10 | full | 1.000 | `{"full": 10}` |
| missed_dose | 10 | partial | 1.000 | `{"partial": 10}` |
| patient_counseling | 10 | full | 1.000 | `{"full": 10}` |
| treatment_duration | 10 | partial | 1.000 | `{"partial": 10}` |
| alcohol_interaction | 9 | conflict | 1.000 | `{"conflict": 9}` |

## Cross split overlap counts
### normalized_question_plus_question_en
- train__vs__dev: 0
- train__vs__test: 0
- dev__vs__test: 0
### evidence_text_hash
- train__vs__dev: 144
- train__vs__test: 133
- dev__vs__test: 45
### pmid_qid_url_key
- train__vs__dev: 88
- train__vs__test: 97
- dev__vs__test: 68
