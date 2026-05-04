"""Conflict Disclosure Accuracy (CDA).

CDA measures whether the system correctly enters conflict mode
when the gold annotation indicates conflict.
"""

from __future__ import annotations

from typing import Dict, Iterable, List


def _is_gold_conflict(sample: Dict) -> bool:
    if sample.get("gold_action") == "conflict":
        return True
    return any(item.get("status") == "conflicting" for item in sample.get("trust_certificate", []))


def _is_pred_conflict(sample: Dict) -> bool:
    if sample.get("final_action_pred") == "conflict":
        return True
    return any(item.get("status") == "conflicting" for item in sample.get("trust_certificate_pred", []))


def compute_cda(sample: Dict) -> float:
    gold = _is_gold_conflict(sample)
    pred = _is_pred_conflict(sample)
    if not gold:
        return 1.0 if not pred else 0.0
    return 1.0 if pred else 0.0


def summarize_cda(samples: Iterable[Dict]) -> Dict[str, float]:
    sample_list = list(samples)
    gold_conflicts = [s for s in sample_list if _is_gold_conflict(s)]
    pred_correct = sum(1 for s in gold_conflicts if _is_pred_conflict(s))
    overall = sum(compute_cda(s) for s in sample_list) / len(sample_list) if sample_list else 0.0
    conflict_recall = (pred_correct / len(gold_conflicts)) if gold_conflicts else 0.0
    return {
        "cda_overall": overall,
        "cda_conflict_recall": conflict_recall,
        "total_gold_conflicts": float(len(gold_conflicts)),
        "correct_conflict_disclosures": float(pred_correct),
    }


if __name__ == "__main__":
    samples = [
        {
            "gold_action": "conflict",
            "final_action_pred": "conflict",
            "trust_certificate": [{"claim_id": "c1", "status": "conflicting"}],
            "trust_certificate_pred": [{"claim_id": "c1", "status": "conflicting"}],
        },
        {
            "gold_action": "conflict",
            "final_action_pred": "partial",
            "trust_certificate": [{"claim_id": "c1", "status": "conflicting"}],
            "trust_certificate_pred": [{"claim_id": "c1", "status": "condition_limited"}],
        },
    ]
    print(summarize_cda(samples))

