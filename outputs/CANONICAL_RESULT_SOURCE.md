# Canonical result source

This file records the paper-facing result artifacts used by the current manuscript.

## Main ablation artifacts

- Dev: `outputs/regression_checks/primary_real_source_dev_ablation/ablation_results.json`
- Test regression: `outputs/regression_checks/primary_real_source_test_ablation/ablation_results.json`

Main configuration: `5_full_risk_calibrated`.

## Main reported metrics

- Dev (`n=314`): UCCR `0.0000`, PAU `1.0000`, F1 `0.9950`, Action Accuracy `0.9204`.
- Test regression (`n=319`): UCCR `0.0000`, PAU `0.9967`, F1 `0.9851`, Action Accuracy `0.8997`.

## Verification sources

- `outputs/diagnostics/primary_real_source_dev_slices.md`
- `outputs/diagnostics/primary_real_source_test_slices.md`
- `outputs/calibration/threshold_only_selector_tuning_2026-04-24/threshold_only_tuning.md`
- `outputs/calibration/pragaura_proxy_tuning_2026-04-24/pragaura_proxy_tuning.md`
- `outputs/diagnostics/shortcut_controls_2026-04-30/shortcut_controls.md`
- `outputs/diagnostics/source_overlap_audit/source_overlap_audit.md`
- `outputs/diagnostics/selector_policy_audit_2026-04-30/selector_policy_audit.md`

## Historical artifacts

Older `r009_*`, `*_v1`, and `*_v2` paths are retained only as provenance or intermediate build artifacts. They are not the canonical paper-facing result source.
