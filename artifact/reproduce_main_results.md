# Reproduce Main Results

Run all commands from the repository root.

## Environment

```bash
pip install -r requirements.txt
```

Retraining the learned relation classifier is not required for reproducing the current evaluation package. If retraining is needed, also install:

```bash
pip install -r requirements_training.txt
```

## Main ablation: dev

```bash
python scripts/run_ablation_study.py \
  data/splits/primary_real_source/dev_eval.jsonl \
  outputs/regression_checks/primary_real_source_dev_ablation
```

Expected full-system row:

```text
5_full_risk_calibrated
UCCR=0.0000
PAU=1.0000
F1=0.9950
Action Accuracy=0.9204
```

## Main ablation: test regression

```bash
python scripts/run_ablation_study.py \
  data/splits/primary_real_source/test_eval.jsonl \
  outputs/regression_checks/primary_real_source_test_ablation
```

Expected full-system row:

```text
5_full_risk_calibrated
UCCR=0.0000
PAU=0.9967
F1=0.9851
Action Accuracy=0.8997
```

## Baseline package

```bash
python scripts/run_current_baseline_package.py \
  --output-dir outputs/baselines/current_clean_mainline
```

Expected key rows:

| system | dev Action Accuracy | test-regression Action Accuracy |
|---|---:|---:|
| claim_selective_full | 0.9204 | 0.8997 |
| claim_selective_learned_relation | 0.8758 | 0.8652 |

Expected output files:

```text
outputs/baselines/current_clean_mainline/baseline_package.json
outputs/baselines/current_clean_mainline/baseline_package.md
```

## Threshold-only tuning

```bash
python scripts/tune_threshold_only_selector.py
```

Selected thresholds:

```text
support=0.35
conflict=0.55
condition_limited=0.30
```

Expected test transfer:

```text
UCCR=0.0000
PAU=0.9732
F1=0.9620
Action Accuracy=0.5517
```

## Paper number audit

```bash
python scripts/audit_paper_numbers.py
```

Expected:

```text
PAPER_NUMBER_AUDIT=PASS
```

## Unit tests

```bash
PYTHONPATH=. python -m pytest tests -q
```

On PowerShell, use:

```powershell
$env:PYTHONPATH=(Get-Location).Path; python -m pytest tests -q
```

Expected:

```text
20 passed
```
