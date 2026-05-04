from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import get_claims_for_sample
from src.graph.relation_classifier import aggregate_claim_scores, build_evidence_graph
from src.metrics.pau import compute_pau_batch
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr_batch
from src.selection.paper_thresholds import (
    FULL_SELECTOR_BASE_THRESHOLDS,
    THRESHOLD_ONLY_TUNED_THRESHOLDS,
)
from src.selection.selector import select_claims


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def metric_bundle(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, float]:
    uccr = compute_uccr_batch(samples, predictions)
    pau = compute_pau_batch(samples, predictions)
    standard = compute_all_standard_metrics(samples, predictions)
    return {
        "uccr": uccr["uccr_micro"],
        "pau": pau["pau_micro"],
        "f1": standard["claim_level"]["f1"],
        "action_accuracy": standard["action_level"]["accuracy"],
    }


def run_selector(
    samples: list[dict[str, Any]],
    *,
    strategy: str,
    thresholds: dict[str, float],
) -> dict[str, float]:
    predictions = []
    for sample in samples:
        claims = get_claims_for_sample(sample)
        graph = build_evidence_graph(claims, sample.get("evidence_pool", []))
        claim_scores = aggregate_claim_scores(claims, graph)
        result = select_claims(
            claim_scores,
            thresholds=thresholds,
            strategy=strategy,
            evidence_pool=sample.get("evidence_pool", []),
            sample_metadata=sample,
        )
        result["trust_certificate_pred"] = result["trust_certificate"]
        predictions.append(result)
    return metric_bundle(samples, predictions)


def variants(base_name: str, base_thresholds: dict[str, float]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {
            "variant": f"{base_name}:base",
            "changed_threshold": "base",
            "delta": 0.0,
            "thresholds": dict(base_thresholds),
        }
    ]
    for key in ["support", "conflict", "condition_limited", "limitation"]:
        for delta in [-0.05, 0.05]:
            thresholds = dict(base_thresholds)
            thresholds[key] = max(0.0, min(1.0, thresholds[key] + delta))
            rows.append(
                {
                    "variant": f"{base_name}:{key}{delta:+.2f}",
                    "changed_threshold": key,
                    "delta": delta,
                    "thresholds": thresholds,
                }
            )
    return rows


def analyze_family(
    split_name: str,
    samples: list[dict[str, Any]],
    family_name: str,
    strategy: str,
    threshold_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    output = []
    for row in threshold_rows:
        metrics = run_selector(samples, strategy=strategy, thresholds=row["thresholds"])
        output.append(
            {
                "split": split_name,
                "family": family_name,
                **row,
                **metrics,
            }
        )
    return output


def render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Selector Threshold Sensitivity",
        "",
        "One-at-a-time perturbations around the paper-facing operating points.",
        "This is a robustness check, not an additional tuning pass.",
        "",
    ]
    for split in ["Dev", "Test regression"]:
        lines.append(f"## {split}")
        lines.append("")
        lines.append("| family | variant | UCCR | PAU | F1 | Action Acc |")
        lines.append("|---|---|---:|---:|---:|---:|")
        for row in payload["rows"]:
            if row["split"] != split:
                continue
            lines.append(
                f"| {row['family']} | {row['variant']} | "
                f"{row['uccr']:.4f} | {row['pau']:.4f} | {row['f1']:.4f} | "
                f"{row['action_accuracy']:.4f} |"
            )
        lines.append("")
    lines.append("Interpretation: the full selector remains primarily an intent-aware policy layer; many high-impact decisions are governed by intent-conditioned branches rather than by a single global support threshold.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split-dir", default="data/splits/primary_real_source")
    parser.add_argument(
        "--output-dir",
        default="outputs/verification/selector_sensitivity_2026-04-25",
    )
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    dev_samples = load_jsonl(split_dir / "dev_eval.jsonl")
    test_samples = load_jsonl(split_dir / "test_eval.jsonl")

    rows: list[dict[str, Any]] = []
    families = [
        (
            "threshold-only",
            "threshold_only",
            variants("threshold-only", THRESHOLD_ONLY_TUNED_THRESHOLDS),
        ),
        (
            "full selector",
            "risk_calibrated",
            variants("full", FULL_SELECTOR_BASE_THRESHOLDS),
        ),
    ]
    for split_name, samples in [("Dev", dev_samples), ("Test regression", test_samples)]:
        for family_name, strategy, threshold_rows in families:
            rows.extend(analyze_family(split_name, samples, family_name, strategy, threshold_rows))

    payload = {
        "split_dir": args.split_dir,
        "note": "One-at-a-time threshold perturbations; not used for tuning.",
        "rows": rows,
    }

    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "selector_sensitivity.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "selector_sensitivity.md").write_text(
        render_markdown(payload),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
