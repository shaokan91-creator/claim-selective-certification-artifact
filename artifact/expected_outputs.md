# Expected Outputs

## Main full-system results

| split | n | UCCR | PAU | F1 | Action Accuracy |
|---|---:|---:|---:|---:|---:|
| dev | 314 | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| test regression | 319 | 0.0000 | 0.9967 | 0.9851 | 0.8997 |

Main configuration:

```text
5_full_risk_calibrated
```

## Baseline checkpoints

| system | dev Action Accuracy | test-regression Action Accuracy | note |
|---|---:|---:|---|
| claim_selective_full | 0.9204 | 0.8997 | current main system |
| claim_selective_learned_relation | 0.8758 | 0.8652 | relation module-swap baseline |
| threshold-only selector | 0.5223 | 0.5517 | dev-tuned threshold-only baseline |

## Source/evidence-novel boundary holdout

The source/evidence-novel holdout is derived from the primary dev/test rows. A row is included only when both normalized `source_url` and `evidence_text` are absent from train. It is a boundary evaluation, not a replacement for the primary split or a full source-disjoint benchmark.

| split | n | full UCCR | full PAU | full F1 | full Action Accuracy | threshold-only Action Accuracy | learned-relation Action Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| dev source/evidence novel | 82 | 0.0000 | 1.0000 | 0.9873 | 0.7805 | 0.5854 | 0.6341 |
| test source/evidence novel | 78 | 0.0000 | 1.0000 | 0.9583 | 0.7692 | 0.5256 | 0.5769 |

Shortcut controls on this holdout are action-only diagnostics: source+intent majority reaches 0.8293/0.8333 action accuracy, and source+claim-type majority reaches 0.8415/0.8205 on dev/test.

## Abstain source-missing interface-completeness stress

The counterfactual source-missing stress split is an implementation-level interface-completeness check: evidence is removed and all gold actions are set to `abstain`. It is not a natural or expert-labeled abstention benchmark.

| split | n | full selector Action Accuracy | threshold-only Action Accuracy | retrieval-only Action Accuracy |
|---|---:|---:|---:|---:|
| dev source-missing | 314 | 1.0000 | 1.0000 | 0.0000 |
| test source-missing | 319 | 1.0000 | 1.0000 | 0.0000 |

This is a retrieval-failure smoke check, not a replacement for natural expert-labeled abstention data.

## Required audit outputs

Paper number audit:

```text
PAPER_NUMBER_AUDIT=PASS
```

Unit tests:

```text
20 passed
```

Workspace audit:

```text
PASS
```

or:

```text
PASS-WITH-NOTES
```

The expected note is that `data/annotation/` is a future human-annotation workspace excluded from the default audit path.

## Human re-audit calibration summary

The separate 100-item human re-audit is not part of the main benchmark outputs, but the current paper-facing interpretation expects the following calibration summary:

| quantity | expected value |
|---|---:|
| audited subset size | 100 |
| final `full_support` | 49 |
| final `conditional_support` | 49 |
| final `conflict` | 2 |
| weak-label agreement | 0.7300 |
| Cohen's kappa | 0.5027 |

This subset is used only to calibrate weak-label interpretation. It should not be substituted for the primary real-source-only split in the main result table.

## Important interpretation constraints

- UCCR `0.0000` is a weak-label zero-event signal, not clinical safety proof.
- The 100-item human re-audit is calibration evidence for protocol fidelity, not expert-clinical replacement ground truth.
- `test_eval` is regression-checked, not a pristine final benchmark.
- Manual UCCR audit packet is preparation material, not a completed human audit.
- Synthetic stress slices are not part of the main result table.
- Source-missing abstain stress is counterfactual interface-completeness evidence only; it tests deterministic retrieval-failure behavior, not realistic abstention quality.
- Learned relation is a module-swap baseline, not the current main contribution.

## Current hard slices

Known weak or hard slices include:

- PubMedQA;
- generic indication;
- special population / lactation-style cases;
- source / claim-type cases requiring finer action calibration.

These should be disclosed as limitations and diagnostic targets.
