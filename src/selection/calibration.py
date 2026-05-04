"""Utilities for selector threshold calibration.

This module is intentionally lightweight and protocol-oriented:
- run the existing claim-selective selector under many threshold settings
- summarize risk/utility tradeoffs on a calibration split
- choose a candidate threshold set conservatively

Important:
- running calibration and evaluation on the same seed set is *not* a publishable result
- these outputs are for screening / workflow stabilization only
"""

from __future__ import annotations

from itertools import product
from typing import Dict, Iterable, List

from src.auditing.auditor import audit_response
from src.claims.templates import decompose_question
from src.generation.constrained_generator import generate_response
from src.graph.relation_classifier import aggregate_claim_scores, build_evidence_graph
from src.metrics.cda import summarize_cda
from src.metrics.pau import summarize_pau
from src.metrics.uccr import summarize_uccr
from src.selection.selector import DEFAULT_THRESHOLDS, select_claims


def build_threshold_grid(
    support_values: Iterable[float] | None = None,
    conflict_values: Iterable[float] | None = None,
    condition_limited_values: Iterable[float] | None = None,
) -> List[Dict[str, float]]:
    support_values = list(support_values or [0.40, 0.45, 0.50, 0.55, 0.60])
    conflict_values = list(conflict_values or [0.35, 0.40, 0.45, 0.50])
    condition_limited_values = list(condition_limited_values or [0.25, 0.30, 0.35, 0.40, 0.45])

    outputs: List[Dict[str, float]] = []
    for support, conflict, limited in product(support_values, conflict_values, condition_limited_values):
        if limited > support:
            continue
        outputs.append(
            {
                "support": round(float(support), 4),
                "conflict": round(float(conflict), 4),
                "condition_limited": round(float(limited), 4),
            }
        )
    return outputs


def _claim_scores_for_sample(sample: Dict) -> tuple[list[dict], list[dict], list[dict]]:
    claims = sample.get("claims") or decompose_question(sample["question"])
    evidence_pool = sample.get("evidence_pool", [])
    relations = build_evidence_graph(claims, evidence_pool)
    scores = aggregate_claim_scores(claims, relations)
    return claims, relations, scores


def apply_selector(sample: Dict, thresholds: Dict[str, float] | None = None) -> Dict:
    claims, relations, claim_scores = _claim_scores_for_sample(sample)
    selection = select_claims(claim_scores, thresholds=thresholds)
    response = generate_response(selection["final_action"], selection["predicted_claims"])
    audit = audit_response(response, selection["predicted_claims"])

    output = dict(sample)
    output["claims_pred"] = claims
    output["relations_pred"] = relations
    output["claim_scores_pred"] = claim_scores
    output["selector_thresholds_pred"] = thresholds or {}
    output["final_action_pred"] = selection["final_action"]
    output["predicted_claims"] = selection["predicted_claims"]
    output["trust_certificate_pred"] = selection["trust_certificate"]
    output["response_pred"] = response
    output["audit"] = audit
    return output


def evaluate_thresholds(samples: Iterable[Dict], thresholds: Dict[str, float]) -> Dict:
    rows = [apply_selector(sample, thresholds=thresholds) for sample in samples]
    summary = {
        **summarize_uccr(rows),
        **summarize_pau(rows),
        **summarize_cda(rows),
    }
    summary["action_accuracy"] = compute_action_accuracy(rows)
    summary["num_samples"] = len(rows)
    summary["thresholds"] = thresholds
    summary["composite_score"] = calibration_objective(summary)
    return summary


def compute_action_accuracy(rows: Iterable[Dict]) -> float:
    row_list = list(rows)
    if not row_list:
        return 0.0
    correct = sum(1 for row in row_list if row.get("gold_action") == row.get("final_action_pred"))
    return correct / len(row_list)


def calibration_objective(summary: Dict) -> float:
    return round(
        0.35 * float(summary.get("pau_micro", 0.0))
        + 0.20 * float(summary.get("pau_macro", 0.0))
        + 0.20 * float(summary.get("cda_conflict_recall", 0.0))
        + 0.25 * float(summary.get("action_accuracy", 0.0))
        - 0.60 * float(summary.get("uccr_micro", 0.0)),
        6,
    )


def scan_thresholds(
    samples: Iterable[Dict],
    grid: Iterable[Dict[str, float]] | None = None,
) -> List[Dict]:
    sample_list = list(samples)
    threshold_grid = list(grid or build_threshold_grid())
    outputs = [evaluate_thresholds(sample_list, thresholds) for thresholds in threshold_grid]
    outputs.sort(
        key=lambda item: (
            float(item.get("composite_score", 0.0)),
            float(item.get("pau_micro", 0.0)),
            float(item.get("cda_conflict_recall", 0.0)),
            -float(item.get("uccr_micro", 0.0)),
        ),
        reverse=True,
    )
    return outputs


def choose_thresholds(
    calibration_rows: Iterable[Dict],
    default_thresholds: Dict[str, float] | None = None,
    max_uccr_micro: float = 0.05,
    min_conflict_recall: float = 1.0,
) -> Dict:
    default_thresholds = default_thresholds or DEFAULT_THRESHOLDS
    ranked = scan_thresholds(calibration_rows)

    constrained = [
        item
        for item in ranked
        if float(item.get("uccr_micro", 1.0)) <= max_uccr_micro
        and float(item.get("cda_conflict_recall", 0.0)) >= min_conflict_recall
    ]
    winner = constrained[0] if constrained else ranked[0]

    return {
        "default_thresholds": default_thresholds,
        "selected_thresholds": winner["thresholds"],
        "selected_summary": winner,
        "top_candidates": ranked[:10],
        "num_candidates": len(ranked),
        "selection_policy": {
            "max_uccr_micro": max_uccr_micro,
            "min_conflict_recall": min_conflict_recall,
            "constrained_candidates": len(constrained),
        },
    }
