# Anonymous Artifact Package Draft

> Status: anonymized supplemental package candidate for NeurIPS E&D preparation.  
> Use from the repository root. Do not use local absolute paths in the public package.

## Purpose

This artifact supports the paper's evaluation and protocol claims for a claim-selective high-stakes RAG setting.

It is designed to let reviewers inspect and reproduce:

- the clean real-source-only mainline split;
- the derived source/evidence-novel boundary slice;
- the main dev and test-regression ablations;
- baseline comparisons;
- threshold-only tuning transparency;
- diagnostics, bootstrap intervals, UCCR zero-event bounds, selector sensitivity, and risk coverage;
- the 100-item human re-audit summary used to calibrate weak-label interpretation;
- audit boundaries and known limitations.

This package is framed as an **evaluation/protocol artifact**, not as a standalone new-dataset release.

## Minimal package contents

The public anonymous package should include:

```text
artifact/
  README.md
  data_manifest.md
  croissant_metadata.json
  reproduce_main_results.md
  reproduce_diagnostics.md
  expected_outputs.md
  anonymization_checklist.md

src/
scripts/run_ablation_study.py
scripts/run_current_baseline_package.py
scripts/tune_threshold_only_selector.py
scripts/audit_paper_numbers.py
scripts/analyze_eval_slices.py
scripts/bootstrap_metric_intervals.py
scripts/analyze_shortcut_controls.py
scripts/audit_source_overlap.py
scripts/check_eval_duplicates.py
scripts/build_source_novel_holdout.py
scripts/build_abstain_source_missing_stress.py
scripts/build_submission_artifact_stage.py
scripts/final_scan_submission_artifact.py
scripts/summarize_uccr_zero_event_bounds.py
scripts/analyze_selector_sensitivity.py
scripts/analyze_risk_coverage.py
scripts/analyze_learned_module_swap.py
scripts/analyze_relation_ensemble_no_annotation.py
tests/
data/splits/primary_real_source/manifest.json
data/splits/primary_real_source/train.jsonl
data/splits/primary_real_source/dev_eval.jsonl
data/splits/primary_real_source/test_eval.jsonl
data/eval_slices/source_url_and_evidence_text_novel/
data/stress_sets/abstain_source_missing/
data/stress_sets/synthetic_pharma_eval_stress.jsonl
data/stress_sets/synthetic_pharma_unique_stress.jsonl
outputs/CANONICAL_RESULT_SOURCE.md
outputs/regression_checks/primary_real_source_dev_ablation/
outputs/regression_checks/primary_real_source_test_ablation/
outputs/baselines/current_clean_mainline/
outputs/calibration/threshold_only_selector_tuning_2026-04-24/
outputs/diagnostics/primary_real_source_dev_slices.json
outputs/diagnostics/primary_real_source_dev_slices.md
outputs/diagnostics/primary_real_source_test_slices.json
outputs/diagnostics/primary_real_source_test_slices.md
outputs/diagnostics/source_novel_dev_ablation/
outputs/diagnostics/source_novel_test_ablation/
outputs/diagnostics/source_novel_baselines/
outputs/diagnostics/source_novel_shortcut_controls/
outputs/diagnostics/source_novel_dev_slice_diagnostics.json
outputs/diagnostics/source_novel_dev_slice_diagnostics.md
outputs/diagnostics/source_novel_test_slice_diagnostics.json
outputs/diagnostics/source_novel_test_slice_diagnostics.md
outputs/diagnostics/abstain_source_missing_dev_ablation/
outputs/diagnostics/abstain_source_missing_test_ablation/
outputs/diagnostics/abstain_source_missing_baselines/
outputs/diagnostics/shortcut_controls_2026-04-30/
outputs/diagnostics/source_overlap_audit/
outputs/diagnostics/learned_module_swap_2026-04-25/
outputs/diagnostics/relation_ensemble_no_annotation_2026-04-25/
outputs/statistics/
outputs/verification/uccr_zero_event_bounds_2026-04-25/
outputs/verification/selector_sensitivity_2026-04-25/
outputs/verification/risk_coverage_2026-04-24/
requirements.txt
requirements_training.txt
```

## Exclude from public anonymous release

Do not include:

- `.claude/`
- local caches such as `.pytest_cache/`
- `scripts/archive/`
- process snapshots that expose local workflow history unless separately anonymized;
- private absolute paths;
- non-anonymous notes, credentials, API keys, or local machine logs;
- failed collection attempts unless explicitly scrubbed and justified.
- `outputs/diagnostics/pdf_visual_checks/`
- `outputs/diagnostics/style_samples/`
- historical `r009_*` diagnostic snapshots not cited by the paper;
- historical `data/stress_sets/r009_*` aliases when clean public names are available;
- workflow-reviewed holdouts or unfinished manual-audit preparation folders unless they are explicitly required for a paper claim and clearly marked as non-primary evidence.

## Quick check

```bash
pip install -r requirements.txt
python scripts/audit_paper_numbers.py
PYTHONPATH=. python -m pytest tests -q
```

On PowerShell, use `$env:PYTHONPATH=(Get-Location).Path; python -m pytest tests -q` for the test command.

Expected:

```text
PAPER_NUMBER_AUDIT=PASS
20 passed
```

See:

- `artifact/data_manifest.md`
- `artifact/submission_compliance_note.md`
- `artifact/croissant_metadata.json`
- `artifact/reproduce_main_results.md`
- `artifact/reproduce_diagnostics.md`
- `artifact/expected_outputs.md`
- `artifact/anonymization_checklist.md`

## Build a clean staging directory before zipping

```bash
python scripts/build_submission_artifact_stage.py
```

This creates:

```text
submission_artifact_stage/
submission_artifact_stage/STAGING_SUMMARY.txt
```

Run the final anonymization scan on `submission_artifact_stage/`, then zip that directory instead of zipping the whole repository.

```bash
python scripts/final_scan_submission_artifact.py
```

This writes:

```text
submission_artifact_stage/FINAL_SCAN_REPORT.txt
```

## Claim boundary

This artifact supports weak-label feasibility evidence for an evaluation/audit framework. It also includes a 100-item human re-audit summary as a calibration layer for weak-label interpretation. It does not establish expert clinical validation, deployment readiness, or a pristine final no-peek benchmark.

The intended reviewer-facing bundle should include only the paper-facing split files above, not repository-local aliases such as `data/splits/primary_real_source/dev.jsonl` or `test.jsonl`.

## Croissant metadata

`artifact/croissant_metadata.json` is the anonymous Croissant metadata draft for the submitted evaluation artifact. It includes core artifact fields plus Responsible AI notes for data collection, annotation protocol, biases, limitations, and intended use. Before camera-ready release, reconcile this file with the final public hosting URL and any platform-generated Croissant metadata.
