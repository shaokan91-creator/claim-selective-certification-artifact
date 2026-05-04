"""Standard evaluation metrics for claim-selective RAG.

Adds standard ML metrics (precision, recall, F1) alongside custom metrics (UCCR, PAU).
This makes results comparable with other work in the literature.
"""

from __future__ import annotations

from typing import Dict, List, Tuple


def compute_precision_recall_f1(
    gold_claims: List[Dict],
    pred_claims: List[Dict],
    match_key: str = "claim_id"
) -> Dict[str, float]:
    """Compute standard precision, recall, F1 for claim-level prediction.

    Args:
        gold_claims: Ground truth claims
        pred_claims: Predicted claims
        match_key: Key to use for matching claims (default: claim_id)

    Returns:
        Dict with precision, recall, f1, and counts
    """
    # Extract claim IDs that are "expressed" (certified or condition_limited)
    gold_expressed = set(
        c[match_key] for c in gold_claims
        if c.get("status") in {"certified", "condition_limited"}
    )

    pred_expressed = set(
        c[match_key] for c in pred_claims
        if c.get("status") in {"certified", "condition_limited"}
    )

    # Compute metrics
    true_positive = len(gold_expressed & pred_expressed)
    false_positive = len(pred_expressed - gold_expressed)
    false_negative = len(gold_expressed - pred_expressed)

    precision = true_positive / (true_positive + false_positive) if (true_positive + false_positive) > 0 else 0.0
    recall = true_positive / (true_positive + false_negative) if (true_positive + false_negative) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "gold_expressed": len(gold_expressed),
        "pred_expressed": len(pred_expressed)
    }


def compute_action_accuracy(
    gold_actions: List[str],
    pred_actions: List[str]
) -> Dict[str, float]:
    """Compute accuracy for action-level prediction.

    Args:
        gold_actions: Ground truth actions (full/partial/conflict/abstain)
        pred_actions: Predicted actions

    Returns:
        Dict with overall accuracy and per-class metrics
    """
    if len(gold_actions) != len(pred_actions):
        raise ValueError("Gold and predicted actions must have same length")

    # Overall accuracy
    correct = sum(1 for g, p in zip(gold_actions, pred_actions) if g == p)
    accuracy = correct / len(gold_actions) if gold_actions else 0.0

    # Per-class accuracy
    action_types = ["full", "partial", "conflict", "abstain"]
    per_class = {}

    for action in action_types:
        gold_mask = [g == action for g in gold_actions]
        pred_mask = [p == action for p in pred_actions]

        tp = sum(1 for g, p in zip(gold_mask, pred_mask) if g and p)
        fp = sum(1 for g, p in zip(gold_mask, pred_mask) if not g and p)
        fn = sum(1 for g, p in zip(gold_mask, pred_mask) if g and not p)
        tn = sum(1 for g, p in zip(gold_mask, pred_mask) if not g and not p)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        per_class[action] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": sum(gold_mask)
        }

    return {
        "accuracy": accuracy,
        "per_class": per_class,
        "total_samples": len(gold_actions)
    }


def compute_confusion_matrix(
    gold_actions: List[str],
    pred_actions: List[str]
) -> Dict[str, Dict[str, int]]:
    """Compute confusion matrix for action prediction.

    Args:
        gold_actions: Ground truth actions
        pred_actions: Predicted actions

    Returns:
        Confusion matrix as nested dict: {gold_action: {pred_action: count}}
    """
    action_types = ["full", "partial", "conflict", "abstain"]
    matrix = {g: {p: 0 for p in action_types} for g in action_types}

    for gold, pred in zip(gold_actions, pred_actions):
        if gold in action_types and pred in action_types:
            matrix[gold][pred] += 1

    return matrix


def compute_claim_status_metrics(
    gold_claims: List[Dict],
    pred_claims: List[Dict]
) -> Dict[str, Dict[str, float]]:
    """Compute metrics for each claim status type.

    Args:
        gold_claims: Ground truth claims with status
        pred_claims: Predicted claims with status

    Returns:
        Per-status metrics
    """
    status_types = ["certified", "condition_limited", "conflicting", "omitted"]
    key_name = "_scoped_claim_id" if any("_scoped_claim_id" in c for c in gold_claims + pred_claims) else "claim_id"

    # Build claim_id -> status mappings
    gold_status = {c[key_name]: c.get("status", "omitted") for c in gold_claims}
    pred_status = {c[key_name]: c.get("status", "omitted") for c in pred_claims}

    # Get all claim IDs
    all_claim_ids = set(gold_status.keys()) | set(pred_status.keys())

    results = {}

    for status in status_types:
        gold_mask = [gold_status.get(cid, "omitted") == status for cid in all_claim_ids]
        pred_mask = [pred_status.get(cid, "omitted") == status for cid in all_claim_ids]

        tp = sum(1 for g, p in zip(gold_mask, pred_mask) if g and p)
        fp = sum(1 for g, p in zip(gold_mask, pred_mask) if not g and p)
        fn = sum(1 for g, p in zip(gold_mask, pred_mask) if g and not p)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        results[status] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": sum(gold_mask)
        }

    return results


def compute_all_standard_metrics(
    gold_samples: List[Dict],
    pred_samples: List[Dict]
) -> Dict:
    """Compute all standard metrics for a dataset.

    Args:
        gold_samples: List of gold samples with claims and actions
        pred_samples: List of predicted samples

    Returns:
        Dict with all metrics
    """
    # Extract claims and actions.
    #
    # Important: claim_id values are reused across samples in the current
    # dataset (e.g. many rows use "c1"). We therefore scope claim ids by
    # sample index before computing dataset-level claim/status metrics.
    all_gold_claims = []
    all_pred_claims = []
    gold_actions = []
    pred_actions = []

    for sample_idx, (gold, pred) in enumerate(zip(gold_samples, pred_samples)):
        scoped_gold_claims = []
        for claim in gold.get("gold_claims", []):
            scoped_claim = dict(claim)
            scoped_claim["_scoped_claim_id"] = f"{sample_idx}:{claim.get('claim_id', '')}"
            scoped_gold_claims.append(scoped_claim)

        scoped_pred_claims = []
        for claim in pred.get("predicted_claims", []):
            scoped_claim = dict(claim)
            scoped_claim["_scoped_claim_id"] = f"{sample_idx}:{claim.get('claim_id', '')}"
            scoped_pred_claims.append(scoped_claim)

        all_gold_claims.extend(scoped_gold_claims)
        all_pred_claims.extend(scoped_pred_claims)
        gold_actions.append(gold.get("gold_action", "abstain"))
        pred_actions.append(pred.get("final_action", "abstain"))

    # Compute metrics
    claim_metrics = compute_precision_recall_f1(
        all_gold_claims,
        all_pred_claims,
        match_key="_scoped_claim_id",
    )
    action_metrics = compute_action_accuracy(gold_actions, pred_actions)
    status_metrics = compute_claim_status_metrics(all_gold_claims, all_pred_claims)
    confusion = compute_confusion_matrix(gold_actions, pred_actions)

    return {
        "claim_level": claim_metrics,
        "action_level": action_metrics,
        "status_level": status_metrics,
        "confusion_matrix": confusion
    }


def format_metrics_report(metrics: Dict) -> str:
    """Format metrics into a readable report.

    Args:
        metrics: Dict from compute_all_standard_metrics

    Returns:
        Formatted string report
    """
    lines = []
    lines.append("=" * 60)
    lines.append("STANDARD EVALUATION METRICS")
    lines.append("=" * 60)

    # Claim-level metrics
    lines.append("\n[Claim-Level Metrics]")
    claim = metrics["claim_level"]
    lines.append(f"  Precision: {claim['precision']:.4f}")
    lines.append(f"  Recall:    {claim['recall']:.4f}")
    lines.append(f"  F1:        {claim['f1']:.4f}")
    lines.append(f"  TP/FP/FN:  {claim['true_positive']}/{claim['false_positive']}/{claim['false_negative']}")

    # Action-level metrics
    lines.append("\n[Action-Level Metrics]")
    action = metrics["action_level"]
    lines.append(f"  Overall Accuracy: {action['accuracy']:.4f}")
    lines.append(f"  Total Samples:    {action['total_samples']}")

    lines.append("\n  Per-Class Metrics:")
    for action_type, scores in action["per_class"].items():
        lines.append(f"    {action_type:10s} - P: {scores['precision']:.3f}, R: {scores['recall']:.3f}, F1: {scores['f1']:.3f} (n={scores['support']})")

    # Status-level metrics
    lines.append("\n[Claim Status Metrics]")
    for status, scores in metrics["status_level"].items():
        lines.append(f"  {status:18s} - P: {scores['precision']:.3f}, R: {scores['recall']:.3f}, F1: {scores['f1']:.3f} (n={scores['support']})")

    # Confusion matrix
    lines.append("\n[Confusion Matrix]")
    lines.append("  Rows=Gold, Cols=Pred")
    confusion = metrics["confusion_matrix"]
    action_types = ["full", "partial", "conflict", "abstain"]
    header = "           " + "  ".join(f"{a:8s}" for a in action_types)
    lines.append(header)
    for gold in action_types:
        row = f"  {gold:8s} "
        row += "  ".join(f"{confusion[gold][pred]:8d}" for pred in action_types)
        lines.append(row)

    lines.append("=" * 60)

    return "\n".join(lines)


if __name__ == "__main__":
    # Example usage
    print("Standard Metrics - Example")
    print("=" * 60)

    # Example data
    gold_samples = [
        {
            "gold_claims": [
                {"claim_id": "c1", "status": "certified"},
                {"claim_id": "c2", "status": "condition_limited"}
            ],
            "gold_action": "partial"
        },
        {
            "gold_claims": [
                {"claim_id": "c1", "status": "conflicting"}
            ],
            "gold_action": "conflict"
        }
    ]

    pred_samples = [
        {
            "predicted_claims": [
                {"claim_id": "c1", "status": "certified"},
                {"claim_id": "c2", "status": "omitted"}
            ],
            "final_action": "partial"
        },
        {
            "predicted_claims": [
                {"claim_id": "c1", "status": "conflicting"}
            ],
            "final_action": "conflict"
        }
    ]

    metrics = compute_all_standard_metrics(gold_samples, pred_samples)
    report = format_metrics_report(metrics)
    print(report)
