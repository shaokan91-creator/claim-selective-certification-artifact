# Learned Relation Module-Swap Diagnostic

This diagnostic compares the full heuristic relation scorer against the learned relation scorer while keeping the same intent-aware selector and native claim-selective action space.

## Overall

| split | n | method | UCCR | PAU | F1 | Action Acc |
|---|---:|---|---:|---:|---:|---:|
| dev | 314 | heuristic relation + selector | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| dev | 314 | learned relation + selector | 0.0000 | 0.9766 | 0.9815 | 0.8758 |
| test_regression | 319 | heuristic relation + selector | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| test_regression | 319 | learned relation + selector | 0.0000 | 0.9900 | 0.9801 | 0.8652 |

## Correctness Buckets

| split | both correct | heuristic only | learned only | both wrong | disagreements |
|---|---:|---:|---:|---:|---:|
| dev | 272 | 17 | 3 | 22 | 27 |
| test_regression | 269 | 18 | 7 | 25 | 28 |

## Largest Source-Type Deltas

### dev

| source_type | n | heuristic acc | learned acc | delta |
|---|---:|---:|---:|---:|
| pubmedqa | 29 | 0.5172 | 0.1724 | -0.3448 |
| pubmed_literature | 37 | 0.8919 | 0.8378 | -0.0541 |
| openfda | 208 | 0.9663 | 0.9567 | -0.0096 |
| fda_faers | 40 | 1.0000 | 1.0000 | 0.0000 |

### test_regression

| source_type | n | heuristic acc | learned acc | delta |
|---|---:|---:|---:|---:|
| pubmedqa | 31 | 0.5161 | 0.0968 | -0.4194 |
| pubmed_literature | 38 | 0.9211 | 0.8684 | -0.0526 |
| openfda | 209 | 0.9330 | 0.9522 | 0.0191 |
| fda_faers | 41 | 1.0000 | 1.0000 | 0.0000 |

## Top Disagreements

### dev

| idx | source | claim_type | gold | heuristic | learned | question_en |
|---:|---|---|---|---|---|---|
| 4 | pubmedqa | indication | full | full | partial | Immune suppression by lysosomotropic amines and cyclosporine on T-cell responses to min... |
| 8 | openfda | interaction | partial | partial | full | Can olanzapine be used with anticoagulants? |
| 10 | pubmedqa | indication | conflict | conflict | partial | Can the growth rate of a gallbladder polyp predict a neoplastic polyp? |
| 11 | openfda | interaction | full | partial | full | What are the drug interactions of atorvastatin? |
| 29 | openfda | interaction | partial | partial | full | Can levothyroxine be used with anticoagulants? |
| 34 | pubmedqa | indication | full | partial | conflict | Is duration of psychological treatment for depression related to return into treatment? |
| 42 | openfda | interaction | partial | partial | full | Can levofloxacin be used with anticoagulants? |
| 48 | pubmedqa | indication | conflict | full | conflict | Major depression and alcohol use disorder in adolescence: Does comorbidity lead to poor... |
| 51 | pubmed_literature | lactation | partial | partial | full | Tranexamic acid for preventing postpartum haemorrhage after caesarean section. |
| 61 | pubmedqa | indication | partial | full | conflict | Could different follow-up modalities play a role in the diagnosis of asymptomatic endom... |
| 63 | pubmedqa | indication | full | partial | conflict | Do instrumental activities of daily living predict dementia at 1- and 2-year follow-up? |
| 64 | openfda | interaction | full | partial | full | What are the drug interactions of spironolactone? |
| 76 | pubmedqa | indication | full | full | partial | Injury and poisoning mortality among young men--are there any common factors amenable t... |
| 77 | pubmedqa | indication | partial | partial | conflict | Do somatic complaints predict subsequent symptoms of depression? |
| 111 | pubmedqa | indication | full | full | partial | Israeli hospital preparedness for terrorism-related multiple casualty incidents: can th... |
| 121 | pubmedqa | indication | full | full | partial | Is the holmium:YAG laser the best intracorporeal lithotripter for the ureter? |
| 145 | pubmedqa | indication | conflict | conflict | partial | Does music influence stress in mechanically ventilated patients? |
| 157 | pubmedqa | indication | full | full | partial | Transgastric endoscopic splenectomy: is it possible? |
| 211 | pubmedqa | indication | full | full | conflict | Are physician estimates of asthma severity less accurate in black than in white patients? |
| 230 | pubmedqa | indication | conflict | full | partial | Can increases in the cigarette tax rate be linked to cigarette retail prices? |

### test_regression

| idx | source | claim_type | gold | heuristic | learned | question_en |
|---:|---|---|---|---|---|---|
| 3 | pubmedqa | indication | full | full | partial | Should early extubation be the goal for children after congenital cardiac surgery? |
| 7 | pubmedqa | indication | conflict | conflict | partial | Can we measure mesopic pupil size with the cobalt blue light slit-lamp biomicroscopy me... |
| 16 | openfda | dosage_adjustment | full | partial | full | Does prednisone require dose adjustment in renal impairment? |
| 26 | pubmed_literature | lactation | full | full | partial | Buprenorphine-naloxone use in pregnancy: a systematic review and metaanalysis. |
| 44 | pubmedqa | indication | full | full | partial | Does rural or urban residence make a difference to neonatal outcome in premature birth? |
| 48 | pubmedqa | indication | conflict | conflict | partial | Metered-dose inhalers. Do health care providers know what to teach? |
| 49 | pubmedqa | indication | partial | full | partial | Is tumour expression of VEGF associated with venous invasion and survival in pT3 renal ... |
| 54 | pubmedqa | indication | full | full | partial | Aromatase inhibitor-related musculoskeletal symptoms: is preventing osteoporosis the ke... |
| 71 | pubmedqa | indication | full | full | partial | Biomechanical and wound healing characteristics of corneas after excimer laser keratore... |
| 84 | pubmedqa | indication | conflict | full | partial | Do patients with localized prostate cancer treatment really want more aggressive treatm... |
| 90 | openfda | interaction | full | partial | full | What are the drug interactions of empagliflozin? |
| 97 | pubmedqa | indication | full | full | partial | Does hypoglycaemia increase the risk of cardiovascular events? |
| 114 | openfda | interaction | partial | full | partial | Can duloxetine be used with anticoagulants? |
| 119 | pubmedqa | indication | full | full | conflict | Is there still a need for living-related liver transplantation in children? |
| 143 | pubmedqa | indication | conflict | partial | conflict | Do general practice characteristics influence uptake of an information technology (IT) ... |
| 158 | openfda | dosage_adjustment | full | partial | full | Does vancomycin require dose adjustment in renal impairment? |
| 197 | pubmedqa | indication | full | full | partial | Is horizontal semicircular canal ocular reflex influenced by otolith organs input? |
| 212 | openfda | interaction | partial | partial | full | Can escitalopram be used with anticoagulants? |
| 222 | pubmedqa | indication | full | full | partial | Neoadjuvant Imatinib in Locally Advanced Gastrointestinal stromal Tumours, Will Kit Mut... |
| 223 | openfda | pregnancy | full | conflict | partial | Can spironolactone be used during pregnancy? |

## Interpretation

- The learned row is not a generic-threshold baseline; it is a relation-module swap under the same intent-aware selector.
- After the PubMedQA claim-interface correction, the learned row is weaker than the heuristic row on both dev and test action accuracy; the gap should be interpreted as relation-scoring behavior under the same policy layer.
- The diagnostic remains weak-label and regression-check based; it should not be upgraded into expert validation.
