# Eval Slice Diagnostics

> 中文说明：本报告是开发诊断材料，不是新的 canonical final result。若输入为 test_eval，只能称为 regression / sanity rerun。

- 输入文件：`data\eval_slices\source_url_and_evidence_text_novel\dev_eval.jsonl`
- 样本数：`82`
- 配置：`5_full_risk_calibrated`（heuristic relation + risk-calibrated selector）

## Overall

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| overall | 82 | 0.0000 | 1.0000 | 0.9512 | 0.9873 | 0.7805 |

## By source_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| fda_faers | 16 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pubmed_literature | 37 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8919 |
| pubmedqa | 29 | 0.0000 | 1.0000 | 0.8621 | 0.9615 | 0.5172 |

## By weak_label

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conditional_support | 46 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8696 |
| conflict | 4 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 |
| full_support | 32 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.6875 |

## By gold_action

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| conflict | 4 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 |
| full | 32 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.6875 |
| partial | 46 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8696 |

## By claim_type

| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|---:|
| adverse_reaction | 6 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction_frequency | 2 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| adverse_reaction_specific | 3 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| dosage_adjustment | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8750 |
| drug_efficacy | 5 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8000 |
| indication | 29 | 0.0000 | 1.0000 | 0.8621 | 0.9615 | 0.5172 |
| interaction | 4 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| lactation | 3 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| pregnancy | 6 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| serious_adverse_reaction | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| special_population | 8 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7500 |

## Action errors

- 错误样本数：`18`
- 完整错误样本见 JSON artifact 的 `action_errors` 字段。

### Top 20 errors

| idx | source | weak_label | gold | pred | question |
|---:|---|---|---|---|---|
| 6 | pubmedqa | full_support | full | partial | Is duration of psychological treatment for depression related to return into ... |
| 7 | pubmedqa | conditional_support | partial | full | Storage of vaccines in the community: weak link in the cold chain? |
| 9 | pubmedqa | conflict | conflict | full | Major depression and alcohol use disorder in adolescence: Does comorbidity le... |
| 12 | pubmed_literature | conditional_support | partial | full | Antipsychotic-induced extrapyramidal side effects？ |
| 15 | pubmedqa | conditional_support | partial | full | Could different follow-up modalities play a role in the diagnosis of asymptom... |
| 16 | pubmedqa | full_support | full | partial | Do instrumental activities of daily living predict dementia at 1- and 2-year ... |
| 21 | pubmedqa | full_support | full | partial | Convulsions and retinal haemorrhage: should we look further? |
| 30 | pubmedqa | full_support | full | partial | Does reducing spasticity translate into functional benefit? |
| 31 | pubmed_literature | full_support | full | partial | Macrolide-Resistant Mycoplasma pneumoniae Infections in Pediatric Community-A... |
| 44 | pubmedqa | full_support | full | partial | Traumatic aortic injury: does the anatomy of the aortic arch influence aortic... |
| 45 | pubmedqa | full_support | full | partial | Does either obesity or OSA severity influence the response of autotitrating C... |
| 56 | pubmed_literature | conditional_support | partial | full | Cholesteryl ester transfer protein (CETP) as a drug target for cardiovascular... |
| 59 | pubmedqa | full_support | full | partial | Are even impaired fasting blood glucose levels preoperatively associated with... |
| 60 | pubmedqa | conflict | conflict | full | Can increases in the cigarette tax rate be linked to cigarette retail prices? |
| 62 | pubmed_literature | conditional_support | partial | full | Ketogenic diets for drug-resistant epilepsy.？ |
| 64 | pubmedqa | conditional_support | partial | full | Is perforation of the appendix a risk factor for tubal infertility and ectopi... |
| 68 | pubmedqa | full_support | full | partial | Can tailored interventions increase mammography use among HMO women? |
| 77 | pubmedqa | full_support | full | partial | Does radiotherapy of the primary rectal cancer affect prognosis after pelvic ... |

