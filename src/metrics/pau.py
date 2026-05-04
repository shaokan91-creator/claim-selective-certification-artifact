"""Partial Answer Utility (PAU).

PAU is defined here as:

    (# correctly retained usable claims) / (# gold usable claims)

where "usable" means gold status in {"certified", "condition_limited"}.

This is a recall-style utility.  ``summarize_pau`` also reports a precision
counterpart for audits, because a system can retain all gold usable claims while
also certifying extra claims that should not be certified.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Set


USABLE_STATUSES = {"certified", "condition_limited"}


def _usable_ids(certificate: Iterable[Dict]) -> Set[str]:
    return {
        item["claim_id"]
        for item in certificate
        if item.get("status") in USABLE_STATUSES
    }


def _usable_ids_from_claims(claims: Iterable[Dict]) -> Set[str]:
    return {
        item["claim_id"]
        for item in claims
        if item.get("status") in USABLE_STATUSES
    }


def compute_pau(
    gold_certificate: Iterable[Dict],
    pred_certificate: Iterable[Dict],
) -> float:
    gold_ids = _usable_ids(gold_certificate)
    pred_ids = _usable_ids(pred_certificate)
    if not gold_ids:
        return 0.0
    return len(gold_ids & pred_ids) / len(gold_ids)


def compute_pau_precision(
    gold_certificate: Iterable[Dict],
    pred_certificate: Iterable[Dict],
) -> float:
    """Precision counterpart to PAU's recall-style utility.

    PAU answers "how much gold usable information was retained?"  It does not
    penalize a system for also certifying extra non-usable claims.  This helper
    reports the complementary precision-style quantity so audits can
    distinguish selective certification from certifying everything.
    """
    gold_ids = _usable_ids(gold_certificate)
    pred_ids = _usable_ids(pred_certificate)
    if not pred_ids:
        return 0.0
    return len(gold_ids & pred_ids) / len(pred_ids)


def summarize_pau(samples: Iterable[Dict]) -> Dict[str, float]:
    per_sample: List[float] = []
    per_sample_precision: List[float] = []
    total_gold = 0
    total_hit = 0
    total_pred = 0

    for sample in samples:
        gold = sample.get("trust_certificate")
        pred = sample.get("trust_certificate_pred")
        if gold is not None:
            gold_ids = _usable_ids(gold)
        else:
            gold_ids = _usable_ids_from_claims(sample.get("gold_claims", []))

        if pred is not None:
            pred_ids = _usable_ids(pred)
        else:
            pred_ids = _usable_ids_from_claims(sample.get("predicted_claims", []))
        if gold_ids:
            per_sample.append(len(gold_ids & pred_ids) / len(gold_ids))
        else:
            per_sample.append(0.0)
        if pred_ids:
            per_sample_precision.append(len(gold_ids & pred_ids) / len(pred_ids))
        else:
            per_sample_precision.append(0.0)
        total_gold += len(gold_ids)
        total_hit += len(gold_ids & pred_ids)
        total_pred += len(pred_ids)

    macro = sum(per_sample) / len(per_sample) if per_sample else 0.0
    precision_macro = (
        sum(per_sample_precision) / len(per_sample_precision)
        if per_sample_precision
        else 0.0
    )
    micro = (total_hit / total_gold) if total_gold else 0.0
    precision_micro = (total_hit / total_pred) if total_pred else 0.0
    return {
        "pau_macro": macro,
        "pau_micro": micro,
        "pau_precision_macro": precision_macro,
        "pau_precision_micro": precision_micro,
        "total_gold_usable_claims": float(total_gold),
        "total_retained_usable_claims": float(total_hit),
        "total_pred_usable_claims": float(total_pred),
    }


def compute_pau_batch(samples: Iterable[Dict], predictions: Iterable[Dict]) -> Dict[str, float]:
    """Compute PAU metrics for a batch of samples with predictions.

    Args:
        samples: Original samples with 'trust_certificate' field
        predictions: Predicted outputs with 'trust_certificate_pred' field

    Returns:
        Dictionary with PAU metrics
    """
    # Merge gold and pred into single dicts for summarize_pau
    merged = []
    for sample, pred in zip(samples, predictions):
        merged.append({
            "trust_certificate": sample.get("trust_certificate"),
            "trust_certificate_pred": pred.get("trust_certificate_pred"),
            "gold_claims": sample.get("gold_claims", []),
            "predicted_claims": pred.get("predicted_claims", []),
        })

    return summarize_pau(merged)


if __name__ == "__main__":
    samples = [
        {
            "trust_certificate": [
                {"claim_id": "c1", "status": "certified"},
                {"claim_id": "c2", "status": "condition_limited"},
                {"claim_id": "c3", "status": "omitted"},
            ],
            "trust_certificate_pred": [
                {"claim_id": "c1", "status": "certified"},
                {"claim_id": "c2", "status": "omitted"},
            ],
        }
    ]
    print(summarize_pau(samples))
