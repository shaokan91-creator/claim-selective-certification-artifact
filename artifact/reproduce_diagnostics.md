# Reproduce Diagnostics and Risk Analyses

Run all commands from the repository root.

## Slice diagnostics

Dev:

```bash
python scripts/analyze_eval_slices.py \
  --input data/splits/primary_real_source/dev_eval.jsonl \
  --output-json outputs/diagnostics/primary_real_source_dev_slices.json \
  --output-md outputs/diagnostics/primary_real_source_dev_slices.md
```

Test regression:

```bash
python scripts/analyze_eval_slices.py \
  --input data/splits/primary_real_source/test_eval.jsonl \
  --output-json outputs/diagnostics/primary_real_source_test_slices.json \
  --output-md outputs/diagnostics/primary_real_source_test_slices.md
```

## Bootstrap intervals

Dev:

```bash
python scripts/bootstrap_metric_intervals.py \
  --input data/splits/primary_real_source/dev_eval.jsonl \
  --output-json outputs/statistics/dev_bootstrap_intervals.json \
  --output-md outputs/statistics/dev_bootstrap_intervals.md
```

Test regression:

```bash
python scripts/bootstrap_metric_intervals.py \
  --input data/splits/primary_real_source/test_eval.jsonl \
  --output-json outputs/statistics/test_bootstrap_intervals.json \
  --output-md outputs/statistics/test_bootstrap_intervals.md
```

## Shortcut and source-overlap controls

```bash
python scripts/analyze_shortcut_controls.py
python scripts/audit_source_overlap.py
python scripts/check_eval_duplicates.py \
  --train data/splits/primary_real_source/train.jsonl \
  --dev-eval data/splits/primary_real_source/dev_eval.jsonl \
  --test-eval data/splits/primary_real_source/test_eval.jsonl
```

Expected output directories:

```text
outputs/diagnostics/shortcut_controls_2026-04-30/
outputs/diagnostics/source_overlap_audit/
```

## Source/evidence-novel boundary holdout

Build the derived holdout slice:

```bash
python scripts/build_source_novel_holdout.py \
  --split-dir data/splits/primary_real_source \
  --output-dir data/eval_slices/source_url_and_evidence_text_novel
```

Run fixed-policy ablations, baselines, shortcuts, and slice diagnostics:

```bash
python scripts/run_ablation_study.py \
  data/eval_slices/source_url_and_evidence_text_novel/dev_eval.jsonl \
  outputs/diagnostics/source_novel_dev_ablation

python scripts/run_ablation_study.py \
  data/eval_slices/source_url_and_evidence_text_novel/test_eval.jsonl \
  outputs/diagnostics/source_novel_test_ablation

python scripts/run_current_baseline_package.py \
  --split-dir data/eval_slices/source_url_and_evidence_text_novel \
  --output-dir outputs/diagnostics/source_novel_baselines

python scripts/analyze_shortcut_controls.py \
  --split-dir data/eval_slices/source_url_and_evidence_text_novel \
  --train-path data/splits/primary_real_source/train.jsonl \
  --output-dir outputs/diagnostics/source_novel_shortcut_controls

python scripts/analyze_eval_slices.py \
  --input data/eval_slices/source_url_and_evidence_text_novel/dev_eval.jsonl \
  --output-json outputs/diagnostics/source_novel_dev_slice_diagnostics.json \
  --output-md outputs/diagnostics/source_novel_dev_slice_diagnostics.md

python scripts/analyze_eval_slices.py \
  --input data/eval_slices/source_url_and_evidence_text_novel/test_eval.jsonl \
  --output-json outputs/diagnostics/source_novel_test_slice_diagnostics.json \
  --output-md outputs/diagnostics/source_novel_test_slice_diagnostics.md
```

Interpretation boundary: this holdout is derived from the primary evaluation rows and tests the strict source/evidence novelty boundary within the same split family. It is not a newly sampled full source-disjoint benchmark.

## Source-missing abstention interface-completeness stress

Build the counterfactual source-missing stress split used as an interface-completeness check:

```bash
python scripts/build_abstain_source_missing_stress.py \
  --split-dir data/splits/primary_real_source \
  --output-dir data/stress_sets/abstain_source_missing
```

Run the ablation and baseline checks:

```bash
python scripts/run_ablation_study.py \
  data/stress_sets/abstain_source_missing/dev_eval.jsonl \
  outputs/diagnostics/abstain_source_missing_dev_ablation

python scripts/run_ablation_study.py \
  data/stress_sets/abstain_source_missing/test_eval.jsonl \
  outputs/diagnostics/abstain_source_missing_test_ablation

python scripts/run_current_baseline_package.py \
  --split-dir data/stress_sets/abstain_source_missing \
  --output-dir outputs/diagnostics/abstain_source_missing_baselines
```

Interpretation boundary: this stress check validates that the `abstain` branch is implemented and reproducible under empty retrieval evidence. It is not a natural or expert-labeled evidence-insufficiency benchmark, and it is not evidence that the full selector outperforms threshold-only on realistic abstention.

## UCCR zero-event bounds

```bash
python scripts/summarize_uccr_zero_event_bounds.py
```

Expected output directory:

```text
outputs/verification/uccr_zero_event_bounds_2026-04-25/
```

## Selector sensitivity

```bash
python scripts/analyze_selector_sensitivity.py
```

Expected output directory:

```text
outputs/verification/selector_sensitivity_2026-04-25/
```

## Risk coverage

```bash
python scripts/analyze_risk_coverage.py
```

Expected output directory:

```text
outputs/verification/risk_coverage_2026-04-24/
```

## Learned module-swap diagnostic

```bash
python scripts/analyze_learned_module_swap.py
```

Expected output directory:

```text
outputs/diagnostics/learned_module_swap_2026-04-25/
```

## Relation ensemble negative diagnostic

```bash
python scripts/analyze_relation_ensemble_no_annotation.py
```

Expected output directory:

```text
outputs/diagnostics/relation_ensemble_no_annotation_2026-04-25/
```

Interpretation boundary:

- diagnostics are used to explain slice behavior and failure modes;
- relation ensemble results are negative evidence, not a main-result improvement;
- PubMedQA remains a hard slice and should not be hidden.
