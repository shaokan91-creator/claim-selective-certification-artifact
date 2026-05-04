# Eval Slice Diagnostics

> 中文说明：本报告是开发诊断材料，不是新的 canonical final result。若输入为 test_eval，只能称为 regression / sanity rerun。

- 输入文件：`data\eval_slices\source_url_and_evidence_text_novel\test_eval.jsonl`
- 样本数：`78`
- 配置：`5_full_risk_calibrated`（heuristic relation + risk-calibrated selector）

## Overall

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| overall | 78 | 0.0000 | 1.0000 | 0.8846 | 0.9583 | 0.7692 |

## By source_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| fda_faers | 9 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pubmed_literature | 38 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9211 |
| pubmedqa | 31 | 0.0000 | 1.0000 | 0.7097 | 0.8800 | 0.5161 |

## By weak_label

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conditional_support | 38 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9474 |
| conflict | 9 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.3333 |
| full_support | 31 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.6774 |

## By gold_action

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conflict | 9 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.3333 |
| full | 31 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.6774 |
| partial | 38 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9474 |

## By claim_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| adverse_reaction | 6 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.6667 |
| adverse_reaction_frequency | 1 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| dosage_adjustment | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| drug_efficacy | 4 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| indication | 31 | 0.0000 | 1.0000 | 0.7097 | 0.8800 | 0.5161 |
| interaction | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| lactation | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8000 |
| pregnancy | 4 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| serious_adverse_reaction | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| special_population | 9 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

## Action errors

- 错误样本数：`18`
- 完整错误样本见 JSON artifact 的 `action_errors` 字段。

### Top 20 errors

| idx | source | weak_label | gold | pred | question |
|---:|---|---|---|---|---|
| 5 | pubmedqa | full_support | full | partial | Do nomograms designed to predict biochemical recurrence (BCR) do a better job... |
| 11 | pubmedqa | conditional_support | partial | full | Is tumour expression of VEGF associated with venous invasion and survival in ... |
| 18 | pubmedqa | conflict | conflict | full | Do patients with localized prostate cancer treatment really want more aggress... |
| 21 | pubmed_literature | full_support | full | partial | Systematic Review and Patient-Level Meta-Analysis of SARS-CoV-2 Viral Dynamic... |
| 24 | pubmed_literature | conditional_support | partial | full | Psychopharmacology Algorithm Project at the Harvard South Shore Program？ |
| 25 | pubmed_literature | full_support | full | partial | Adverse effects of dorsogluteal intramuscular injection versus ventrogluteal ... |
| 27 | pubmedqa | full_support | full | partial | Does the leukocyte count correlate with the severity of injury? |
| 30 | pubmedqa | conflict | conflict | partial | Are women with major depression in pregnancy identifiable in population healt... |
| 36 | pubmedqa | conflict | conflict | partial | Do general practice characteristics influence uptake of an information techno... |
| 42 | pubmedqa | full_support | full | partial | Stretch-sensitive KCNQ1 mutation A link between genetic and environmental fac... |
| 47 | pubmedqa | full_support | full | partial | Quality of life in lung cancer patients: does socioeconomic status matter? |
| 52 | pubmedqa | full_support | full | partial | Is Chaalia/Pan Masala harmful for health? |
| 62 | pubmedqa | full_support | full | partial | Do communication disorders extend to musical messages? |
| 64 | pubmedqa | conflict | conflict | partial | Does the Simultaneous Use of a Neuroendoscope Influence the Incidence of Vent... |
| 69 | pubmedqa | conflict | conflict | partial | Does diabetes mellitus influence the efficacy of FDG-PET in the diagnosis of ... |
| 70 | pubmedqa | conflict | conflict | partial | Does the bracket-ligature combination affect the amount of orthodontic space ... |
| 73 | pubmedqa | full_support | full | partial | Visceral adipose tissue area measurement at a single level: can it represent ... |
| 76 | pubmedqa | full_support | full | partial | Syncope during bathing in infants, a pediatric form of water-induced urticaria? |

