# Shortcut control diagnostics

| Split | Control | UCCR | PAU | F1 | Action Acc |
|---|---:|---:|---:|---:|---:|
| dev | Full selector | 0.0000 | 1.0000 | 0.9950 | 0.9204 |
| dev | No-intent threshold selector | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| dev | Train intent-majority (action-only) | -- | -- | -- | 0.9013 |
| dev | Train source+intent majority (action-only) | -- | -- | -- | 0.9299 |
| dev | Train source+claim-type majority (action-only) | -- | -- | -- | 0.9331 |
| dev | Evidence-shuffled full | 0.0000 | 0.9632 | 0.9730 | 0.8344 |
| dev | Intent-shuffled full | 0.0000 | 0.9599 | 0.9567 | 0.4936 |
| test | Full selector | 0.0000 | 0.9967 | 0.9851 | 0.8997 |
| test | No-intent threshold selector | 0.0000 | 0.9732 | 0.9620 | 0.5517 |
| test | Train intent-majority (action-only) | -- | -- | -- | 0.8934 |
| test | Train source+intent majority (action-only) | -- | -- | -- | 0.9310 |
| test | Train source+claim-type majority (action-only) | -- | -- | -- | 0.9279 |
| test | Evidence-shuffled full | 0.0000 | 0.9632 | 0.9632 | 0.8088 |
| test | Intent-shuffled full | 0.0000 | 0.9632 | 0.9489 | 0.4671 |

## Source+intent majority confusion

Rows are weak-label gold actions and columns are predicted actions from the train-fitted source+intent majority diagnostic. This diagnostic is action-only and does not produce certificates or evidence assignments.

### dev

| gold \ pred | full | partial | conflict | abstain |
|---|---:|---:|---:|---:|
| full | 155 | 1 | 0 | 0 |
| partial | 15 | 127 | 1 | 0 |
| conflict | 5 | 0 | 10 | 0 |
| abstain | 0 | 0 | 0 | 0 |

### test

| gold \ pred | full | partial | conflict | abstain |
|---|---:|---:|---:|---:|
| full | 184 | 3 | 0 | 0 |
| partial | 9 | 103 | 0 | 0 |
| conflict | 10 | 0 | 10 | 0 |
| abstain | 0 | 0 | 0 | 0 |

