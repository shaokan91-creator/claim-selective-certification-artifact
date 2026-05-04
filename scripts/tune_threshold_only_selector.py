"""Paper-facing threshold-only tuning on the clean real-source dev split.

This script exists to make the threshold-only baseline selection transparent.
It does not tune the full selector. Instead, it performs a small grid search
for the threshold-only policy on dev, chooses a safety-first operating point,
and reports transfer metrics on test without retuning.
"""

from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import get_claims_for_sample
from src.graph.relation_classifier import aggregate_claim_scores, build_evidence_graph
from src.metrics.pau import compute_pau_batch
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr_batch
from src.selection.paper_thresholds import (
    THRESHOLD_ONLY_TUNED_THRESHOLDS,
    THRESHOLD_ONLY_TUNING_POLICY,
)
from src.selection.selector import select_claims


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def precompute_scores(samples: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    score_cache: list[list[dict[str, Any]]] = []
    for sample in samples:
        claims = get_claims_for_sample(sample)
        graph = build_evidence_graph(claims, sample.get("evidence_pool", []))
        score_cache.append(aggregate_claim_scores(claims, graph))
    return score_cache


def metric_bundle(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, float]:
    uccr = compute_uccr_batch(samples, predictions)
    pau = compute_pau_batch(samples, predictions)
    standard = compute_all_standard_metrics(samples, predictions)
    return {
        "uccr_micro": float(uccr["uccr_micro"]),
        "pau_micro": float(pau["pau_micro"]),
        "f1": float(standard["claim_level"]["f1"]),
        "action_accuracy": float(standard["action_level"]["accuracy"]),
        "num_samples": len(samples),
    }


def evaluate_thresholds(
    samples: list[dict[str, Any]],
    score_cache: list[list[dict[str, Any]]],
    thresholds: dict[str, float],
) -> dict[str, Any]:
    predictions: list[dict[str, Any]] = []
    for claim_scores in score_cache:
        prediction = select_claims(
            claim_scores,
            thresholds=thresholds,
            strategy="threshold_only",
        )
        prediction["trust_certificate_pred"] = prediction["trust_certificate"]
        predictions.append(prediction)
    metrics = metric_bundle(samples, predictions)
    return {
        "thresholds": thresholds,
        **metrics,
    }


def build_grid() -> list[dict[str, float]]:
    grid = THRESHOLD_ONLY_TUNING_POLICY["grid"]
    outputs: list[dict[str, float]] = []
    for support, conflict, condition in product(
        grid["support"],
        grid["conflict"],
        grid["condition_limited"],
    ):
        if condition > support:
            continue
        outputs.append(
            {
                "support": float(support),
                "conflict": float(conflict),
                "condition_limited": float(condition),
            }
        )
    return outputs


def rank_key(row: dict[str, Any]) -> tuple[float, float, float, float, float, float]:
    thresholds = row["thresholds"]
    return (
        -float(row["uccr_micro"]),
        float(row["pau_micro"]),
        float(row["action_accuracy"]),
        float(row["f1"]),
        float(thresholds["condition_limited"]),
        float(thresholds["conflict"]),
    )


def render_markdown(payload: dict[str, Any]) -> str:
    selected = payload["selected_candidate"]
    transfer = payload["test_transfer"]

    lines: list[str] = []
    lines.append("# Threshold-Only 调参透明度报告")
    lines.append("")
    lines.append("## 选择策略")
    lines.append("")
    lines.append(f"- split: `{payload['selection_policy']['split']}`")
    lines.append(f"- objective: {payload['selection_policy']['objective']}")
    lines.append(f"- tie-break: {payload['selection_policy']['tie_break']}")
    lines.append(f"- 候选数: `{payload['num_candidates']}`")
    lines.append("")
    lines.append("## 选中阈值")
    lines.append("")
    lines.append(
        f"- support=`{selected['thresholds']['support']:.2f}`, "
        f"conflict=`{selected['thresholds']['conflict']:.2f}`, "
        f"condition_limited=`{selected['thresholds']['condition_limited']:.2f}`"
    )
    lines.append(
        f"- dev: UCCR=`{selected['uccr_micro']:.4f}`, "
        f"PAU=`{selected['pau_micro']:.4f}`, "
        f"F1=`{selected['f1']:.4f}`, "
        f"Action Acc=`{selected['action_accuracy']:.4f}`"
    )
    lines.append(
        f"- test transfer: UCCR=`{transfer['uccr_micro']:.4f}`, "
        f"PAU=`{transfer['pau_micro']:.4f}`, "
        f"F1=`{transfer['f1']:.4f}`, "
        f"Action Acc=`{transfer['action_accuracy']:.4f}`"
    )
    lines.append("")
    lines.append("## Top 候选（dev）")
    lines.append("")
    lines.append("| support | conflict | condition | UCCR | PAU | F1 | Action Acc |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|")
    for row in payload["top_candidates"]:
        t = row["thresholds"]
        lines.append(
            f"| {t['support']:.2f} | {t['conflict']:.2f} | {t['condition_limited']:.2f} | "
            f"{row['uccr_micro']:.4f} | {row['pau_micro']:.4f} | {row['f1']:.4f} | {row['action_accuracy']:.4f} |"
        )
    lines.append("")
    lines.append("## 结论")
    lines.append("")
    lines.append(
        "当前 threshold-only baseline 不再是手工挑选的弱点，而是一个在 dev 上按安全优先网格搜索得到、"
        "并原样迁移到 test 的可复现 operating point。"
    )
    lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--split-dir",
        default="data/splits/primary_real_source",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/calibration/threshold_only_selector_tuning_2026-04-24",
    )
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    dev_samples = load_jsonl(split_dir / "dev_eval.jsonl")
    test_samples = load_jsonl(split_dir / "test_eval.jsonl")
    dev_scores = precompute_scores(dev_samples)
    test_scores = precompute_scores(test_samples)

    dev_rows = [evaluate_thresholds(dev_samples, dev_scores, thresholds) for thresholds in build_grid()]
    dev_rows.sort(key=rank_key, reverse=True)

    zero_uccr = [row for row in dev_rows if abs(row["uccr_micro"]) < 1e-12]
    selected = zero_uccr[0] if zero_uccr else dev_rows[0]
    transfer = evaluate_thresholds(test_samples, test_scores, selected["thresholds"])

    selected_matches = all(
        abs(float(selected["thresholds"][key]) - float(THRESHOLD_ONLY_TUNED_THRESHOLDS[key])) < 1e-12
        for key in ("support", "conflict", "condition_limited")
    )

    payload = {
        "split_dir": args.split_dir,
        "selection_policy": THRESHOLD_ONLY_TUNING_POLICY,
        "num_candidates": len(dev_rows),
        "selected_candidate": selected,
        "selected_matches_active_thresholds": selected_matches,
        "active_thresholds": THRESHOLD_ONLY_TUNED_THRESHOLDS,
        "test_transfer": transfer,
        "top_candidates": dev_rows[:10],
    }

    (output_dir / "threshold_only_tuning.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "threshold_only_tuning.md").write_text(
        render_markdown(payload),
        encoding="utf-8",
    )
    (output_dir / "selected_thresholds.json").write_text(
        json.dumps(selected["thresholds"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
