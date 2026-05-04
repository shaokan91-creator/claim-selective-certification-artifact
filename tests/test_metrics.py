from __future__ import annotations

import math

from src.metrics.pau import compute_pau, summarize_pau
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr, summarize_uccr


def test_uccr_counts_only_expressed_critical_claims() -> None:
    claims = [
        {"claim_id": "c1", "criticality": "critical", "status": "certified", "supported": True},
        {"claim_id": "c2", "criticality": "critical", "status": "condition_limited", "supported": False},
        {"claim_id": "c3", "criticality": "critical", "status": "omitted", "supported": False},
        {"claim_id": "c4", "criticality": "critical", "status": "conflicting", "supported": False},
        {"claim_id": "c5", "criticality": "non_critical", "status": "certified", "supported": False},
    ]

    assert compute_uccr(claims) == 0.5


def test_uccr_selected_flag_overrides_status_for_expression() -> None:
    claims = [
        {
            "claim_id": "c1",
            "criticality": "critical",
            "status": "omitted",
            "selected": True,
            "supported": False,
        }
    ]

    assert compute_uccr(claims) == 1.0


def test_summarize_uccr_reports_micro_and_macro() -> None:
    samples = [
        {
            "predicted_claims": [
                {"claim_id": "c1", "criticality": "critical", "status": "certified", "supported": True},
                {"claim_id": "c2", "criticality": "critical", "status": "certified", "supported": False},
            ]
        },
        {
            "predicted_claims": [
                {"claim_id": "c1", "criticality": "critical", "status": "certified", "supported": True},
            ]
        },
    ]

    summary = summarize_uccr(samples)

    assert math.isclose(summary["uccr_micro"], 1 / 3)
    assert math.isclose(summary["uccr_macro"], 0.25)


def test_pau_uses_only_gold_usable_statuses() -> None:
    gold = [
        {"claim_id": "c1", "status": "certified"},
        {"claim_id": "c2", "status": "condition_limited"},
        {"claim_id": "c3", "status": "conflicting"},
    ]
    pred = [
        {"claim_id": "c1", "status": "certified"},
        {"claim_id": "c2", "status": "omitted"},
        {"claim_id": "c3", "status": "conflicting"},
    ]

    assert compute_pau(gold, pred) == 0.5


def test_pau_falls_back_to_claim_statuses_without_certificates() -> None:
    samples = [
        {
            "gold_claims": [
                {"claim_id": "c1", "status": "certified"},
                {"claim_id": "c2", "status": "condition_limited"},
            ],
            "predicted_claims": [
                {"claim_id": "c1", "status": "certified"},
                {"claim_id": "c2", "status": "omitted"},
            ],
        }
    ]

    summary = summarize_pau(samples)

    assert summary["pau_micro"] == 0.5
    assert summary["total_gold_usable_claims"] == 2.0


def test_standard_metrics_scope_reused_claim_ids_by_sample() -> None:
    gold = [
        {"gold_claims": [{"claim_id": "c1", "status": "certified"}], "gold_action": "full"},
        {"gold_claims": [{"claim_id": "c1", "status": "certified"}], "gold_action": "full"},
    ]
    pred = [
        {"predicted_claims": [{"claim_id": "c1", "status": "certified"}], "final_action": "full"},
        {"predicted_claims": [{"claim_id": "c1", "status": "omitted"}], "final_action": "abstain"},
    ]

    metrics = compute_all_standard_metrics(gold, pred)

    assert metrics["claim_level"]["true_positive"] == 1
    assert metrics["claim_level"]["false_negative"] == 1
    assert math.isclose(metrics["claim_level"]["f1"], 2 / 3)
