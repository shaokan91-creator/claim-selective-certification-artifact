"""Paper-facing selector threshold settings.

These thresholds are part of the current evaluation protocol rather than the
core selector implementation:
- the full risk-calibrated system keeps its long-lived base thresholds
- the threshold-only baseline now uses a dev-selected operating point chosen
  by an explicit grid search under a safety-first policy

Important scope note:
- `FULL_SELECTOR_BASE_THRESHOLDS` covers only the global fallback gates.
- The intent-conditioned branch constants in `src.selection.selector` are fixed
  hand-specified policy constants, not train-optimized parameters.
"""

from __future__ import annotations


FULL_SELECTOR_BASE_THRESHOLDS = {
    "support": 0.45,
    "conflict": 0.50,
    "condition_limited": 0.35,
    "limitation": 0.25,
    "soft_conflict": 0.35,
}


THRESHOLD_ONLY_TUNED_THRESHOLDS = {
    "support": 0.35,
    "conflict": 0.55,
    "condition_limited": 0.30,
    "limitation": 0.25,
    "soft_conflict": 0.35,
}


THRESHOLD_ONLY_TUNING_POLICY = {
    "split": "dev_eval",
    "objective": "Among candidates with UCCR=0, maximize PAU, then Action Accuracy, then F1.",
    "tie_break": "Prefer more conservative condition_limited threshold when the main metrics tie.",
    "grid": {
        "support": [0.35, 0.40, 0.45, 0.50, 0.55, 0.60],
        "conflict": [0.40, 0.45, 0.50, 0.55],
        "condition_limited": [0.25, 0.30, 0.35, 0.40, 0.45],
    },
}
