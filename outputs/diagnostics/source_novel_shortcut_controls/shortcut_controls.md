# Shortcut control diagnostics

| Split | Control | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|
| dev | Full selector | 0.0000 | 1.0000 | 0.9873 | 0.7805 |
| dev | No-intent threshold selector | 0.0000 | 1.0000 | 0.9873 | 0.5854 |
| dev | Train intent-majority (action-only) | -- | -- | -- | 0.7317 |
| dev | Train source+intent majority (action-only) | -- | -- | -- | 0.8293 |
| dev | Train source+claim-type majority (action-only) | -- | -- | -- | 0.8415 |
| dev | Evidence-shuffled full | 0.0000 | 1.0000 | 0.9750 | 0.7073 |
| dev | Intent-shuffled full | 0.0000 | 1.0000 | 0.9811 | 0.6707 |
| test | Full selector | 0.0000 | 1.0000 | 0.9583 | 0.7692 |
| test | No-intent threshold selector | 0.0000 | 0.9420 | 0.9420 | 0.5256 |
| test | Train intent-majority (action-only) | -- | -- | -- | 0.6923 |
| test | Train source+intent majority (action-only) | -- | -- | -- | 0.8333 |
| test | Train source+claim-type majority (action-only) | -- | -- | -- | 0.8205 |
| test | Evidence-shuffled full | 0.0000 | 0.9710 | 0.9241 | 0.6282 |
| test | Intent-shuffled full | 0.0000 | 0.9855 | 0.9379 | 0.4872 |

## Source+intent majority confusion

Rows are weak-label gold actions and columns are predicted actions from the train-fitted source+intent majority diagnostic. This diagnostic is action-only and does not produce certificates or evidence assignments.

### dev

| gold \ pred | full | partial | conflict | abstain |
|---|---:|---:|---:|---:|
| full | 31 | 1 | 0 | 0 |
| partial | 8 | 37 | 1 | 0 |
| conflict | 4 | 0 | 0 | 0 |
| abstain | 0 | 0 | 0 | 0 |

### test

| gold \ pred | full | partial | conflict | abstain |
|---|---:|---:|---:|---:|
| full | 28 | 3 | 0 | 0 |
| partial | 2 | 36 | 0 | 0 |
| conflict | 8 | 0 | 1 | 0 |
| abstain | 0 | 0 | 0 | 0 |

