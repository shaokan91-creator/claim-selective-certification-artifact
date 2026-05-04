# R009 eval slice diagnostics

> 中文说明：本报告是开发诊断材料，不是新的 canonical final result。若输入为 test_eval，只能称为 regression / sanity rerun。

- 输入文件：`data/splits_candidates/r009_real_source_mainline_v1/dev_eval.jsonl`
- 样本数：`314`
- 配置：`5_full_risk_calibrated`（heuristic relation + risk-calibrated selector）

## Overall

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| overall | 314 | 0.0000 | 1.0000 | 0.9522 | 0.9950 | 0.9204 |

## By source_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| fda_faers | 40 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| openfda | 208 | 0.0000 | 1.0000 | 0.9471 | 0.9975 | 0.9663 |
| pubmed_literature | 37 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8919 |
| pubmedqa | 29 | 0.0000 | 1.0000 | 0.8621 | 0.9615 | 0.5172 |

## By weak_label

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conditional_support | 143 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9580 |
| conflict | 15 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.8000 |
| full_support | 156 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8974 |

## By gold_action

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conflict | 15 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.8000 |
| full | 156 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8974 |
| partial | 143 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9580 |

## By claim_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| abuse_potential | 1 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| administration | 10 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction | 24 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction_frequency | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction_specific | 12 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| alcohol_interaction | 10 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| contraindication | 23 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| dosage | 6 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| dosage_adjustment | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9091 |
| driving_safety | 9 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| drug_efficacy | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8000 |
| food_interaction | 12 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| indication | 29 | 0.0000 | 1.0000 | 0.8621 | 0.9615 | 0.5172 |
| interaction | 19 | 0.0000 | 1.0000 | 0.9474 | 0.9730 | 0.8421 |
| lactation | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8000 |
| mechanism_of_action | 7 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| missed_dose | 12 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| monitoring | 20 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| overdose | 15 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| overdose_management | 9 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| patient_counseling | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pharmacokinetics | 4 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pregnancy | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7273 |
| serious_adverse_reaction | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| special_population | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7500 |
| special_populations | 4 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| storage | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| treatment_duration | 13 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

## Action errors

- 错误样本数：`25`
- 完整错误样本见 JSON artifact 的 `action_errors` 字段。

### Top 20 errors

| idx | source | weak_label | gold | pred | question |
|---:|---|---|---|---|---|
| 11 | openfda | full_support | full | partial | atorvastatin有哪些药物相互作用？ |
| 32 | openfda | full_support | full | partial | apixaban哺乳期能用吗？ |
| 34 | pubmedqa | full_support | full | partial | Is duration of psychological treatment for depression related to return into ... |
| 36 | pubmedqa | conditional_support | partial | full | Storage of vaccines in the community: weak link in the cold chain? |
| 48 | pubmedqa | conflict | conflict | full | Major depression and alcohol use disorder in adolescence: Does comorbidity le... |
| 54 | pubmed_literature | conditional_support | partial | full | Antipsychotic-induced extrapyramidal side effects？ |
| 61 | pubmedqa | conditional_support | partial | full | Could different follow-up modalities play a role in the diagnosis of asymptom... |
| 63 | pubmedqa | full_support | full | partial | Do instrumental activities of daily living predict dementia at 1- and 2-year ... |
| 64 | openfda | full_support | full | partial | spironolactone有哪些药物相互作用？ |
| 81 | pubmedqa | full_support | full | partial | Convulsions and retinal haemorrhage: should we look further? |
| 136 | pubmedqa | full_support | full | partial | Does reducing spasticity translate into functional benefit? |
| 139 | pubmed_literature | full_support | full | partial | Macrolide-Resistant Mycoplasma pneumoniae Infections in Pediatric Community-A... |
| 181 | openfda | full_support | full | partial | quetiapine孕期能用吗？ |
| 189 | pubmedqa | full_support | full | partial | Traumatic aortic injury: does the anatomy of the aortic arch influence aortic... |
| 192 | pubmedqa | full_support | full | partial | Does either obesity or OSA severity influence the response of autotitrating C... |
| 196 | openfda | full_support | full | partial | meropenem孕期能用吗？ |
| 221 | pubmed_literature | conditional_support | partial | full | Cholesteryl ester transfer protein (CETP) as a drug target for cardiovascular... |
| 229 | pubmedqa | full_support | full | partial | Are even impaired fasting blood glucose levels preoperatively associated with... |
| 230 | pubmedqa | conflict | conflict | full | Can increases in the cigarette tax rate be linked to cigarette retail prices? |
| 232 | pubmed_literature | conditional_support | partial | full | Ketogenic diets for drug-resistant epilepsy.？ |

