# Data Manifest

## Primary split

This manifest describes the reviewer-facing evaluation artifact. It focuses on files that belong in the anonymous supplemental whitelist and explicitly marks repository-only items that should stay out of the submission package.

Primary paper-facing split:

```text
data/splits/primary_real_source/
```

The historical alias `data/splits_candidates/r009_real_source_mainline_v1/` is retained in the working repository for provenance, but `data/splits/primary_real_source/` is the current paper-facing package path.

Files:

- `manifest.json`
- `train.jsonl`
- `dev_eval.jsonl`
- `test_eval.jsonl`

Reviewer-facing package note:

- the anonymous submission whitelist includes `train.jsonl`, `dev_eval.jsonl`, `test_eval.jsonl`, and `manifest.json`;
- repository-local aliases such as `dev.jsonl` and `test.jsonl` are not needed for the submission package.

Counts:

| split | rows | role |
|---|---:|---|
| train | 1470 | training / development source for the current split family |
| dev_eval | 314 | dev evaluation and tuning-facing checks |
| test_eval | 319 | regression-checked evaluation checkpoint |

Important boundary:

- `test_eval` is not a pristine final no-peek benchmark because it has been used for regression and sanity reruns.
- The current evidence is weak-label feasibility evidence, not expert gold validation.

## Dataset provenance summary

Current project-level data summary:

| category | count | share |
|---|---:|---:|
| total usable examples | 2223 | 100.0% |
| real public-source examples | 2103 | 94.6% |
| synthetic subset | 120 | 5.4% |

The primary table uses the clean real-source-only mainline split. Synthetic data is kept out of the main result table.

## Synthetic stress sets

Stress-only files:

```text
data/stress_sets/r009_synthetic_pharma_unique_stress_v1.jsonl
data/stress_sets/r009_synthetic_pharma_eval_stress_v1.jsonl
data/stress_sets/abstain_source_missing/dev_eval.jsonl
data/stress_sets/abstain_source_missing/test_eval.jsonl
```

Role:

- stress testing;
- failure-mode diagnosis;
- not part of the main result table.
- the abstain source-missing files are counterfactual interface-completeness checks: original questions and claim skeletons are preserved, evidence is removed, and all gold actions are set to `abstain`; they are not natural or expert-labeled abstention benchmarks.

## Source/evidence-novel boundary slice

Files:

```text
data/eval_slices/source_url_and_evidence_text_novel/manifest.json
data/eval_slices/source_url_and_evidence_text_novel/dev_eval.jsonl
data/eval_slices/source_url_and_evidence_text_novel/test_eval.jsonl
```

Role:

- derived boundary evaluation from the primary real-source-only dev/test rows;
- includes only rows whose normalized `source_url` and `evidence_text` are both absent from train;
- dev `n=82`, test `n=78`;
- not a replacement for the primary split and not a full source-disjoint benchmark.

## Repository-only holdout (excluded from reviewer package)

Files:

```text
data/frozen_eval/final_holdout_v1/manifest.json
data/frozen_eval/final_holdout_v1/freeze_note.md
data/frozen_eval/final_holdout_v1/final_holdout.jsonl
```

Role:

- workflow-reviewed holdout artifact;
- not a submission-grade expert benchmark;
- not the current primary result source; and
- excluded from the anonymous reviewer-facing package.

## Repository-only manual UCCR audit preparation (excluded from reviewer package)

Files:

```text
outputs/verification/uccr_manual_audit_packet_2026-04-24/protocol.md
outputs/verification/uccr_manual_audit_packet_2026-04-24/summary.json
outputs/verification/uccr_manual_audit_packet_2026-04-24/uccr_manual_audit_packet.jsonl
```

Role:

- future manual audit preparation;
- not a completed human audit; and
- excluded from the anonymous reviewer-facing package.

## Human re-audit calibration subset

Files:

```text
data/annotation/human_validation_100_samples_strict_review.jsonl
data/annotation/strict_review_annotations.csv
data/annotation/hard_evidence_traceability.csv
data/annotation/pragmatic_pharmacist_reaudit_2026-05-03.md
data/annotation/third_pass_web_reaudit/third_pass_final_report_2026-05-03.md
```

Role:

- external calibration for weak-label interpretation;
- not used for threshold tuning;
- not a replacement benchmark for the primary split.

Current summary:

| quantity | value |
|---|---:|
| audited subset size | 100 |
| final `full_support` | 49 |
| final `conditional_support` | 49 |
| final `conflict` | 2 |
| weak-label agreement | 0.7300 |
| Cohen's kappa | 0.5027 |

Interpretation boundary:

- the disagreement mass is concentrated in `full_support` vs `conditional_support` boundary cases;
- the subset calibrates protocol fidelity but is not an expert-adjudicated clinical gold standard.

## Do not use as current main result source

Do not use:

- `outputs/final_results/ablation_results.json`
- `outputs/regression_checks/*after_weakslice_fix_v3*/`
- `outputs/verification/dev_slice_recheck_2026-04-24.md`
- `outputs/verification/test_slice_recheck_2026-04-24_regression.md`
- historical process snapshots as current paper-facing result sources.

Current result source:

```text
outputs/CANONICAL_RESULT_SOURCE.md
```

## Croissant metadata

The anonymous supplemental package includes:

```text
artifact/croissant_metadata.json
```

This file documents the primary split, stress slices, workflow-reviewed holdout file, source-specific license boundary, weak-label annotation protocol, known data biases, limitations, and intended research use. Within the NeurIPS 2026 E&D framing, these materials should be interpreted as an evaluation/protocol artifact rather than as a standalone new-dataset release. The Croissant file is a submission-time metadata draft; before camera-ready release, reconcile it with the final public hosting URL and any hosting-platform-generated Croissant metadata.
