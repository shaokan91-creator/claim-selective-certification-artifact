# R009 eval slice diagnostics

> 中文说明：本报告是开发诊断材料，不是新的 canonical final result。若输入为 test_eval，只能称为 regression / sanity rerun。

- 输入文件：`data/splits_candidates/r009_real_source_mainline_v1/test_eval.jsonl`
- 样本数：`319`
- 配置：`5_full_risk_calibrated`（heuristic relation + risk-calibrated selector）

## Overall

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| overall | 319 | 0.0000 | 0.9967 | 0.9342 | 0.9851 | 0.8997 |

## By source_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| fda_faers | 41 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| openfda | 209 | 0.0000 | 0.9949 | 0.9426 | 0.9924 | 0.9330 |
| pubmed_literature | 38 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9211 |
| pubmedqa | 31 | 0.0000 | 1.0000 | 0.7097 | 0.8800 | 0.5161 |

## By weak_label

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conditional_support | 112 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9732 |
| conflict | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.6000 |
| full_support | 187 | 0.0000 | 0.9947 | 0.9947 | 0.9973 | 0.8877 |

## By gold_action

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conflict | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.6000 |
| full | 187 | 0.0000 | 0.9947 | 0.9947 | 0.9973 | 0.8877 |
| partial | 112 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9732 |

## By claim_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| abuse_potential | 3 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| administration | 12 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction | 32 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9375 |
| adverse_reaction_frequency | 7 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction_specific | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| alcohol_interaction | 9 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 |
| contraindication | 15 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| dosage | 12 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9167 |
| dosage_adjustment | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8182 |
| driving_safety | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| drug_efficacy | 4 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| food_interaction | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| indication | 31 | 0.0000 | 1.0000 | 0.7097 | 0.8800 | 0.5161 |
| interaction | 17 | 0.0000 | 1.0000 | 0.9412 | 0.9697 | 0.7647 |
| lactation | 7 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7143 |
| mechanism_of_action | 10 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| missed_dose | 10 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| monitoring | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| overdose | 11 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| overdose_management | 6 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| patient_counseling | 10 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pharmacokinetics | 10 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pregnancy | 14 | 0.0000 | 0.9231 | 0.8571 | 0.9231 | 0.5714 |
| serious_adverse_reaction | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| special_population | 9 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| special_populations | 7 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| storage | 13 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| treatment_duration | 10 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

## Action errors

- 错误样本数：`32`
- 完整错误样本见 JSON artifact 的 `action_errors` 字段。

### Top 20 errors

| idx | source | weak_label | gold | pred | question |
|---:|---|---|---|---|---|
| 16 | openfda | full_support | full | partial | prednisone肾功能不全需要调整剂量吗？ |
| 29 | pubmedqa | full_support | full | partial | Do nomograms designed to predict biochemical recurrence (BCR) do a better job... |
| 49 | pubmedqa | conditional_support | partial | full | Is tumour expression of VEGF associated with venous invasion and survival in ... |
| 73 | openfda | conflict | conflict | partial | warfarin孕期能用吗？ |
| 84 | pubmedqa | conflict | conflict | full | Do patients with localized prostate cancer treatment really want more aggress... |
| 90 | openfda | full_support | full | partial | empagliflozin有哪些药物相互作用？ |
| 93 | pubmed_literature | full_support | full | partial | Systematic Review and Patient-Level Meta-Analysis of SARS-CoV-2 Viral Dynamic... |
| 100 | pubmed_literature | conditional_support | partial | full | Psychopharmacology Algorithm Project at the Harvard South Shore Program？ |
| 104 | pubmed_literature | full_support | full | partial | Adverse effects of dorsogluteal intramuscular injection versus ventrogluteal ... |
| 107 | openfda | full_support | full | partial | warfarin有哪些药物相互作用？ |
| 109 | pubmedqa | full_support | full | partial | Does the leukocyte count correlate with the severity of injury? |
| 114 | openfda | conditional_support | partial | full | duloxetine和抗凝药能一起用吗？ |
| 118 | pubmedqa | conflict | conflict | partial | Are women with major depression in pregnancy identifiable in population healt... |
| 140 | openfda | full_support | full | partial | lamotrigine孕期能用吗？ |
| 143 | pubmedqa | conflict | conflict | partial | Do general practice characteristics influence uptake of an information techno... |
| 158 | openfda | full_support | full | partial | vancomycin肾功能不全需要调整剂量吗？ |
| 167 | openfda | full_support | full | partial | losartan孕期能用吗？ |
| 170 | openfda | full_support | full | partial | carvedilol孕期能用吗？ |
| 171 | pubmedqa | full_support | full | partial | Stretch-sensitive KCNQ1 mutation A link between genetic and environmental fac... |
| 186 | openfda | full_support | full | partial | sitagliptin哺乳期能用吗？ |

