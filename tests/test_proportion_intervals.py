from __future__ import annotations

import math

import pytest

from src.metrics.proportion_intervals import wilson_interval


def test_wilson_interval_zero_events_has_nonzero_upper_bound() -> None:
    interval = wilson_interval(0, 300)

    assert interval["estimate"] == 0.0
    assert interval["low"] == 0.0
    assert 0.012 < interval["high"] < 0.013


def test_wilson_interval_rejects_invalid_counts() -> None:
    with pytest.raises(ValueError):
        wilson_interval(2, 1)


def test_wilson_interval_regular_case() -> None:
    interval = wilson_interval(5, 20)

    assert math.isclose(interval["estimate"], 0.25)
    assert 0.11 < interval["low"] < 0.12
    assert 0.46 < interval["high"] < 0.47
