"""Confidence intervals for simple binomial proportions."""

from __future__ import annotations

from statistics import NormalDist


def wilson_interval(successes: int, trials: int, confidence: float = 0.95) -> dict[str, float]:
    """Return the two-sided Wilson score interval for a binomial proportion.

    The function is intentionally dependency-free so the metric audit path does
    not depend on scipy. For UCCR, ``successes`` corresponds to observed
    unsupported expressed critical claims and ``trials`` to expressed critical
    claims.
    """
    if trials < 0:
        raise ValueError("trials must be non-negative")
    if successes < 0:
        raise ValueError("successes must be non-negative")
    if successes > trials:
        raise ValueError("successes cannot exceed trials")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be in (0, 1)")
    if trials == 0:
        return {
            "estimate": 0.0,
            "low": 0.0,
            "high": 0.0,
            "successes": 0.0,
            "trials": 0.0,
            "confidence": confidence,
        }

    z = NormalDist().inv_cdf(0.5 + confidence / 2.0)
    phat = successes / trials
    denom = 1.0 + (z * z / trials)
    center = (phat + (z * z) / (2.0 * trials)) / denom
    half_width = (
        z
        * ((phat * (1.0 - phat) / trials + (z * z) / (4.0 * trials * trials)) ** 0.5)
        / denom
    )

    return {
        "estimate": phat,
        "low": max(0.0, center - half_width),
        "high": min(1.0, center + half_width),
        "successes": float(successes),
        "trials": float(trials),
        "confidence": confidence,
    }
