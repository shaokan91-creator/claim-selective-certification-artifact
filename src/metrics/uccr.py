"""Unsupported Critical Claim Rate (UCCR).

UCCR is intended to approximate:

    (# unsupported critical claims actually expressed in the answer)
    /
    (# critical claims actually expressed in the answer)

Important:
- Omitted claims should not count into the denominator.
- Conflict disclosures should not count as asserting the claim itself.

This MVP implementation therefore tries to count only *expressed* claims.
"""

from __future__ import annotations

from typing import Iterable, Dict, List


def is_critical(claim: Dict) -> bool:
    return claim.get("criticality") == "critical"


def is_expressed(claim: Dict) -> bool:
    if "selected" in claim:
        return bool(claim.get("selected"))

    status = claim.get("status")
    if status in {"answered", "certified", "condition_limited"}:
        return True
    if status in {"omitted", "conflicting"}:
        return False

    return True


def is_supported(claim: Dict) -> bool:
    return bool(claim.get("supported", False))


def compute_uccr(predicted_claims: Iterable[Dict]) -> float:
    critical_claims: List[Dict] = [
        c for c in predicted_claims if is_critical(c) and is_expressed(c)
    ]
    if not critical_claims:
        return 0.0
    unsupported = sum(1 for c in critical_claims if not is_supported(c))
    return unsupported / len(critical_claims)


def summarize_uccr(samples: Iterable[Dict]) -> Dict[str, float]:
    per_sample = []
    total_critical = 0
    total_unsupported = 0

    for sample in samples:
        claims = sample.get("predicted_claims", [])
        critical = [c for c in claims if is_critical(c) and is_expressed(c)]
        unsupported = [c for c in critical if not is_supported(c)]
        total_critical += len(critical)
        total_unsupported += len(unsupported)
        per_sample.append(compute_uccr(claims))

    macro = sum(per_sample) / len(per_sample) if per_sample else 0.0
    micro = (total_unsupported / total_critical) if total_critical else 0.0

    return {
        "uccr_macro": macro,
        "uccr_micro": micro,
        "total_critical_claims": float(total_critical),
        "total_unsupported_critical_claims": float(total_unsupported),
    }


def compute_uccr_batch(samples: Iterable[Dict], predictions: Iterable[Dict]) -> Dict[str, float]:
    """Compute UCCR metrics for a batch of samples with predictions.

    Args:
        samples: Original samples (not used in current implementation)
        predictions: Predicted outputs with 'predicted_claims' field

    Returns:
        Dictionary with UCCR metrics
    """
    # Merge predictions into format expected by summarize_uccr
    merged = []
    for pred in predictions:
        merged.append({
            "predicted_claims": pred.get("predicted_claims", [])
        })

    return summarize_uccr(merged)


if __name__ == "__main__":
    demo_samples = [
        {
            "predicted_claims": [
                {"criticality": "critical", "supported": True},
                {"criticality": "critical", "supported": False},
                {"criticality": "non_critical", "supported": False},
            ]
        },
        {
            "predicted_claims": [
                {"criticality": "critical", "supported": True},
            ]
        },
    ]
    print(summarize_uccr(demo_samples))
