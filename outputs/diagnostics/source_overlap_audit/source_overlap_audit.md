# Source Overlap Audit

Exact-overlap diagnostic for the paper-facing primary split. The audit checks
question text, source URL, and evidence text overlap across train/dev/test.
It is a diagnostic of split independence, not an additional tuning pass.

## Exact overlap rates

| Reference -> Target | Key | Overlap | Rate |
|---|---|---:|---:|
| train -> dev_eval | question | 0/314 | 0.0000 |
| train -> dev_eval | source_url | 232/314 | 0.7389 |
| train -> dev_eval | evidence_text | 174/314 | 0.5541 |
| train -> test_eval | question | 0/319 | 0.0000 |
| train -> test_eval | source_url | 241/319 | 0.7555 |
| train -> test_eval | evidence_text | 169/319 | 0.5298 |
| dev_eval -> test_eval | question | 0/319 | 0.0000 |
| dev_eval -> test_eval | source_url | 199/319 | 0.6238 |
| dev_eval -> test_eval | evidence_text | 56/319 | 0.1755 |

## Train-to-evaluation source URL overlap by source type

| Split | Source type | Overlap | Rate |
|---|---|---:|---:|
| dev_eval | fda_faers | 24/40 | 0.6000 |
| dev_eval | openfda | 208/208 | 1.0000 |
| dev_eval | pubmed_literature | 0/37 | 0.0000 |
| dev_eval | pubmedqa | 0/29 | 0.0000 |
| test_eval | fda_faers | 32/41 | 0.7805 |
| test_eval | openfda | 209/209 | 1.0000 |
| test_eval | pubmed_literature | 0/38 | 0.0000 |
| test_eval | pubmedqa | 0/31 | 0.0000 |

## Full-selector metrics on novelty slices

| Split | Slice | n | UCCR | PAU | F1 | Action Acc |
|---|---|---:|---:|---:|---:|---:|
| dev_eval | all | 314 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| dev_eval | source_url_novel | 82 | 0.0000 | 1.0000 | 0.9873 | 0.7805 |
| dev_eval | evidence_text_novel | 140 | 0.0000 | 1.0000 | 0.9927 | 0.8429 |
| dev_eval | source_url_and_evidence_text_novel | 82 | 0.0000 | 1.0000 | 0.9873 | 0.7805 |
| test_eval | all | 319 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| test_eval | source_url_novel | 78 | 0.0000 | 1.0000 | 0.9583 | 0.7692 |
| test_eval | evidence_text_novel | 150 | 0.0000 | 0.9929 | 0.9720 | 0.8400 |
| test_eval | source_url_and_evidence_text_novel | 78 | 0.0000 | 1.0000 | 0.9583 | 0.7692 |

Interpretation: exact question overlap is absent, but source-level overlap is substantial.
The source-URL-novel slices are smaller and distribution-shifted; their lower action accuracy
supports treating the main split as a controlled same-source-family evaluation rather than
a source-disjoint generalization benchmark.
