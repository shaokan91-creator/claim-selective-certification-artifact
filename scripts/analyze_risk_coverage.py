"""Generate a paper-facing risk-coverage analysis for the clean mainline.

This script adds a standard selective-prediction view without pretending that
all systems expose the same tunable threshold family.

- Threshold-only: traced as a curve by sweeping support thresholds.
- Full / learned / NLI: reported as fixed operating points.

Risk / coverage definition used here:
- universe: all gold critical claims
- coverage: selected critical claims / total gold critical claims
- risk: selected critical claims not marked supportable by gold weak labels
        divided by selected critical claims

This is intentionally a paper-facing supplementary analysis. It complements
UCCR/PAU but does not replace them, because it ignores conflict disclosure and
certificate semantics.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.claims.templates import decompose_question, enrich_existing_claims
from src.graph.relation_classifier import aggregate_claim_scores, build_evidence_graph
from src.selection.paper_thresholds import THRESHOLD_ONLY_TUNED_THRESHOLDS
from src.pipelines.run_ours import run_sample as run_ours_sample
from src.pipelines.run_ours_learned import run_sample as run_ours_learned_sample
from src.pipelines.run_ours_nli import run_sample as run_ours_nli_sample
from src.selection.selector import select_claims


FIG_DIR = ROOT / "paper" / "figures"
FIG_DATA_DIR = ROOT / "paper" / "figure_data"


FIXED_RUNNERS: list[tuple[str, str, Callable[[dict[str, Any]], dict[str, Any]]]] = [
    ("claim_selective_full", "Full", run_ours_sample),
    ("claim_selective_learned_relation", "Learned", run_ours_learned_sample),
    ("claim_selective_nli_relation", "NLI", run_ours_nli_sample),
]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _scoped_id(sample_idx: int, claim: dict[str, Any]) -> str:
    return f"{sample_idx}:{claim.get('claim_id', '')}"


def _gold_supported_ids(sample_idx: int, sample: dict[str, Any]) -> set[str]:
    return {
        _scoped_id(sample_idx, claim)
        for claim in sample.get("gold_claims", [])
        if claim.get("criticality") == "critical"
        and claim.get("status") in {"certified", "condition_limited"}
    }


def _gold_critical_ids(sample_idx: int, sample: dict[str, Any]) -> set[str]:
    return {
        _scoped_id(sample_idx, claim)
        for claim in sample.get("gold_claims", [])
        if claim.get("criticality") == "critical"
    }


def _pred_selected_ids(sample_idx: int, prediction: dict[str, Any]) -> set[str]:
    return {
        _scoped_id(sample_idx, claim)
        for claim in prediction.get("predicted_claims", [])
        if claim.get("criticality") == "critical"
        and claim.get("status") in {"certified", "condition_limited"}
    }


def compute_risk_coverage(
    samples: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
) -> dict[str, float]:
    total_critical = 0
    total_selected = 0
    total_correct = 0
    total_incorrect = 0

    for sample_idx, (sample, prediction) in enumerate(zip(samples, predictions)):
        gold_critical = _gold_critical_ids(sample_idx, sample)
        gold_supported = _gold_supported_ids(sample_idx, sample)
        pred_selected = _pred_selected_ids(sample_idx, prediction)

        total_critical += len(gold_critical)
        total_selected += len(pred_selected)
        total_correct += len(pred_selected & gold_supported)
        total_incorrect += len(pred_selected - gold_supported)

    coverage = (total_selected / total_critical) if total_critical else 0.0
    risk = (total_incorrect / total_selected) if total_selected else 0.0
    precision = (total_correct / total_selected) if total_selected else 0.0
    supported_coverage = (
        total_correct / sum(len(_gold_supported_ids(idx, sample)) for idx, sample in enumerate(samples))
        if samples else 0.0
    )

    return {
        "coverage": float(coverage),
        "risk": float(risk),
        "precision_selected": float(precision),
        "supported_coverage": float(supported_coverage),
        "selected_critical_claims": float(total_selected),
        "total_critical_claims": float(total_critical),
        "incorrect_selected_critical_claims": float(total_incorrect),
    }


def build_heuristic_claim_scores(sample: dict[str, Any]) -> list[dict[str, Any]]:
    if sample.get("claims"):
        claims = enrich_existing_claims(
            sample["claims"],
            sample["question"],
            question_en=sample.get("question_en", ""),
        )
    else:
        claims = decompose_question(
            sample["question"],
            question_en=sample.get("question_en", ""),
        )
    evidence_pool = sample.get("evidence_pool", [])
    relations = build_evidence_graph(claims, evidence_pool)
    return aggregate_claim_scores(claims, relations)


def normalize_prediction(row: dict[str, Any]) -> dict[str, Any]:
    final_action = row.get("final_action")
    if not final_action:
        pred_action = row.get("final_action_pred", "abstain")
        final_action = "full" if pred_action == "answer" else pred_action

    normalized_claims = []
    for claim in row.get("predicted_claims", []):
        normalized = dict(claim)
        if normalized.get("status") == "answered":
            normalized["status"] = "certified"
            normalized["selected"] = True
        normalized_claims.append(normalized)

    return {
        "final_action": final_action,
        "predicted_claims": normalized_claims,
    }


def threshold_thresholds(base_support: float) -> dict[str, float]:
    return {
        "support": base_support,
        "condition_limited": max(0.10, base_support - 0.10),
        "limitation": 0.25,
        "conflict": 0.45,
        "soft_conflict": 0.35,
    }


def evaluate_threshold_point(
    samples: list[dict[str, Any]],
    claim_scores_by_sample: list[list[dict[str, Any]]],
    thresholds: dict[str, float],
) -> dict[str, Any]:
    predictions = []
    for claim_scores in claim_scores_by_sample:
        selection = select_claims(
            claim_scores,
            thresholds=thresholds,
            strategy="threshold_only",
        )
        predictions.append(
            {
                "final_action": selection["final_action"],
                "predicted_claims": selection["predicted_claims"],
            }
        )
    return {
        **compute_risk_coverage(samples, predictions),
        "thresholds": thresholds,
    }


def evaluate_threshold_family(
    samples: list[dict[str, Any]],
    claim_scores_by_sample: list[list[dict[str, Any]]],
    support_thresholds: list[float],
) -> list[dict[str, Any]]:
    outputs: list[dict[str, Any]] = []
    for support in support_thresholds:
        predictions = []
        thresholds = threshold_thresholds(support)
        for claim_scores in claim_scores_by_sample:
            selection = select_claims(
                claim_scores,
                thresholds=thresholds,
                strategy="threshold_only",
            )
            predictions.append(
                {
                    "final_action": selection["final_action"],
                    "predicted_claims": selection["predicted_claims"],
                }
            )

        metrics = compute_risk_coverage(samples, predictions)
        outputs.append(
            {
                "support_threshold": support,
                "condition_limited_threshold": thresholds["condition_limited"],
                **metrics,
            }
        )
    return outputs


def evaluate_fixed_runner(
    samples: list[dict[str, Any]],
    runner: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, float]:
    raw_predictions = [runner(sample) for sample in samples]
    predictions = [normalize_prediction(row) for row in raw_predictions]
    return compute_risk_coverage(samples, predictions)


def evaluate_split(samples: list[dict[str, Any]]) -> dict[str, Any]:
    support_thresholds = [round(x, 2) for x in np.arange(0.25, 0.81, 0.05)]
    heuristic_scores = [build_heuristic_claim_scores(sample) for sample in samples]

    threshold_curve = evaluate_threshold_family(samples, heuristic_scores, support_thresholds)
    threshold_default = next(
        item for item in threshold_curve
        if abs(item["support_threshold"] - 0.45) < 1e-9
    )
    threshold_tuned = evaluate_threshold_point(
        samples,
        heuristic_scores,
        dict(THRESHOLD_ONLY_TUNED_THRESHOLDS),
    )

    full_predictions = []
    for sample, claim_scores in zip(samples, heuristic_scores):
        selection = select_claims(
            claim_scores,
            strategy="risk_calibrated",
            evidence_pool=sample.get("evidence_pool", []),
            sample_metadata=sample,
        )
        full_predictions.append(
            {
                "final_action": selection["final_action"],
                "predicted_claims": selection["predicted_claims"],
            }
        )
    fixed_points = {
        "threshold_only_default": threshold_default,
        "threshold_only_tuned": threshold_tuned,
        "claim_selective_full": compute_risk_coverage(samples, full_predictions),
    }

    for key, _, runner in FIXED_RUNNERS[1:]:
        fixed_points[key] = evaluate_fixed_runner(samples, runner)

    return {
        "threshold_family": threshold_curve,
        "fixed_points": fixed_points,
    }


def render_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Risk-Coverage Analysis")
    lines.append("")
    lines.append("This analysis maps the current task into a standard selective-prediction view.")
    lines.append("")
    lines.append("- coverage: selected critical claims / total gold critical claims")
    lines.append("- risk: selected critical claims not marked supportable by gold weak labels / selected critical claims")
    lines.append("- threshold-only is traced as a tunable family")
    lines.append("- the paper-facing threshold-only baseline is a dev-selected operating point")
    lines.append("- full / learned / NLI are fixed operating points")
    lines.append("")

    for split_name in ["dev", "test_regression"]:
        split_payload = payload[split_name]
        lines.append(f"## {split_name}")
        lines.append("")
        lines.append("| operating point | coverage | risk | precision | supported coverage |")
        lines.append("|---|---:|---:|---:|---:|")
        for key, metrics in split_payload["fixed_points"].items():
            lines.append(
                f"| {key} | {metrics['coverage']:.4f} | {metrics['risk']:.4f} | "
                f"{metrics['precision_selected']:.4f} | {metrics['supported_coverage']:.4f} |"
            )
        lines.append("")

    return "\n".join(lines) + "\n"


def plot_risk_coverage(payload: dict[str, Any]) -> None:
    colors = {
        "threshold_curve": "#4C78A8",
        "threshold_default": "#F58518",
        "threshold_tuned": "#FF9DA6",
        "full": "#54A24B",
        "learned": "#E45756",
        "nli": "#B279A2",
    }
    labels = {
        "threshold_only_default": "Threshold default",
        "threshold_only_tuned": "Threshold tuned",
        "claim_selective_full": "Full",
        "claim_selective_learned_relation": "Learned",
        "claim_selective_nli_relation": "NLI",
    }

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.2))

    for ax, split_name, title in zip(axes, ["dev", "test_regression"], ["Dev", "Test"]):
        split_payload = payload[split_name]
        curve = split_payload["threshold_family"]
        coverages = [item["coverage"] for item in curve]
        risks = [item["risk"] for item in curve]
        thresholds = [item["support_threshold"] for item in curve]

        ax.plot(
            coverages,
            risks,
            "-o",
            color=colors["threshold_curve"],
            linewidth=2,
            markersize=4,
            label="Threshold-only sweep",
        )
        fixed_points = split_payload["fixed_points"]
        key_to_style = {
            "threshold_only_default": ("D", colors["threshold_default"]),
            "threshold_only_tuned": ("P", colors["threshold_tuned"]),
            "claim_selective_full": ("o", colors["full"]),
            "claim_selective_learned_relation": ("s", colors["learned"]),
            "claim_selective_nli_relation": ("^", colors["nli"]),
        }

        for key, metrics in fixed_points.items():
            marker, color = key_to_style[key]
            ax.scatter(
                metrics["coverage"],
                metrics["risk"],
                s=70,
                marker=marker,
                color=color,
                edgecolor="white",
                linewidth=0.8,
                zorder=5,
                label=labels[key],
            )

        ax.set_title(title)
        ax.set_xlabel("Coverage")
        ax.set_ylabel("Risk")
        ax.set_xlim(-0.02, 1.05)
        ax.set_ylim(-0.01, 0.12)
        ax.grid(alpha=0.25)

    handles, legend_labels = axes[0].get_legend_handles_labels()
    dedup: dict[str, Any] = {}
    for handle, label in zip(handles, legend_labels):
        dedup[label] = handle
    fig.legend(dedup.values(), dedup.keys(), loc="upper center", ncol=6, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.90])

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(FIG_DIR / "risk_coverage.pdf", bbox_inches="tight", dpi=300)
    plt.savefig(FIG_DIR / "risk_coverage.png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--split-dir",
        default="data/splits/primary_real_source",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/verification/risk_coverage_2026-04-24",
    )
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    dev_samples = load_jsonl(split_dir / "dev_eval.jsonl")
    test_samples = load_jsonl(split_dir / "test_eval.jsonl")

    payload = {
        "split_dir": args.split_dir,
        "definition": {
            "coverage": "selected critical claims / total gold critical claims",
            "risk": "selected critical claims not marked supportable by gold weak labels / selected critical claims",
            "threshold_family": "threshold-only with support sweep and condition_limited=support-0.10",
            "threshold_only_tuned_point": THRESHOLD_ONLY_TUNED_THRESHOLDS,
        },
        "dev": evaluate_split(dev_samples),
        "test_regression": evaluate_split(test_samples),
    }

    write_json(output_dir / "risk_coverage.json", payload)
    (output_dir / "risk_coverage.md").write_text(render_markdown(payload), encoding="utf-8")
    write_json(FIG_DATA_DIR / "risk_coverage.json", payload)
    plot_risk_coverage(payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
