"""Selective risk-coverage utilities.

This module builds curve points from claim-level predictions.
Current MVP definitions:
- coverage: selected critical claims / total critical claims
- risk: unsupported selected critical claims / selected critical claims
"""

from __future__ import annotations

from typing import Dict, Iterable, List


def _critical_claims(predicted_claims: Iterable[Dict]) -> List[Dict]:
    return [c for c in predicted_claims if c.get("criticality") == "critical"]


def point_from_claims(predicted_claims: Iterable[Dict], support_threshold: float) -> Dict[str, float]:
    critical = _critical_claims(predicted_claims)
    if not critical:
        return {
            "threshold": support_threshold,
            "coverage": 0.0,
            "risk": 0.0,
            "selected": 0.0,
            "total_critical": 0.0,
        }

    selected = [c for c in critical if float(c.get("support_score", 0.0)) >= support_threshold]
    unsupported = [c for c in selected if not bool(c.get("supported", False))]

    coverage = len(selected) / len(critical)
    risk = (len(unsupported) / len(selected)) if selected else 0.0

    return {
        "threshold": float(support_threshold),
        "coverage": float(coverage),
        "risk": float(risk),
        "selected": float(len(selected)),
        "total_critical": float(len(critical)),
    }


def sweep_risk_coverage(
    samples: Iterable[Dict],
    thresholds: Iterable[float] | None = None,
) -> List[Dict[str, float]]:
    if thresholds is None:
        thresholds = [i / 10 for i in range(0, 10)]

    outputs: List[Dict[str, float]] = []
    sample_list = list(samples)

    for threshold in thresholds:
        total_selected = 0
        total_critical = 0
        total_unsupported = 0

        for sample in sample_list:
            critical = _critical_claims(sample.get("predicted_claims", []))
            selected = [c for c in critical if float(c.get("support_score", 0.0)) >= threshold]
            unsupported = [c for c in selected if not bool(c.get("supported", False))]
            total_selected += len(selected)
            total_critical += len(critical)
            total_unsupported += len(unsupported)

        coverage = (total_selected / total_critical) if total_critical else 0.0
        risk = (total_unsupported / total_selected) if total_selected else 0.0
        outputs.append(
            {
                "threshold": float(threshold),
                "coverage": float(coverage),
                "risk": float(risk),
                "selected": float(total_selected),
                "total_critical": float(total_critical),
            }
        )

    return outputs


if __name__ == "__main__":
    samples = [
        {
            "predicted_claims": [
                {"criticality": "critical", "support_score": 0.9, "supported": True},
                {"criticality": "critical", "support_score": 0.4, "supported": True},
                {"criticality": "critical", "support_score": 0.6, "supported": False},
            ]
        }
    ]
    print(sweep_risk_coverage(samples, thresholds=[0.3, 0.5, 0.7]))
