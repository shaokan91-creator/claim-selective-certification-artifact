"""Run slice diagnostics on an eval JSONL file.

This script is for development diagnostics, not for creating a new canonical
test result. It can be run on dev_eval first; if it is run on test_eval later,
the output must be described as a regression / sanity rerun rather than a
strict one-shot test.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import AblationConfig, run_full_pipeline
from src.metrics.pau import compute_pau_batch
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr_batch


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize_group(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, Any]:
    if not samples:
        return {
            "num_samples": 0,
            "uccr_micro": None,
            "pau_micro": None,
            "pau_macro": None,
            "f1": None,
            "action_accuracy": None,
            "gold_actions": {},
            "pred_actions": {},
            "confusion_matrix": {},
        }

    uccr = compute_uccr_batch(samples, predictions)
    pau = compute_pau_batch(samples, predictions)
    standard = compute_all_standard_metrics(samples, predictions)

    gold_actions = Counter(row.get("gold_action", "UNKNOWN") for row in samples)
    pred_actions = Counter(pred.get("final_action", "UNKNOWN") for pred in predictions)

    return {
        "num_samples": len(samples),
        "uccr_micro": uccr["uccr_micro"],
        "uccr_macro": uccr["uccr_macro"],
        "pau_micro": pau["pau_micro"],
        "pau_macro": pau["pau_macro"],
        "f1": standard["claim_level"]["f1"],
        "action_accuracy": standard["action_level"]["accuracy"],
        "gold_actions": dict(gold_actions),
        "pred_actions": dict(pred_actions),
        "confusion_matrix": standard["confusion_matrix"],
    }


def run_predictions(samples: list[dict[str, Any]]) -> list[dict[str, Any]]:
    config = AblationConfig(
        name="5_full_risk_calibrated",
        use_decomposer=True,
        use_relation_classifier=True,
        use_selector=True,
        selector_strategy="risk_calibrated",
        relation_type="heuristic",
    )
    return [run_full_pipeline(sample, config) for sample in samples]


def group_indices(samples: list[dict[str, Any]], key: str) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for idx, sample in enumerate(samples):
        value = sample.get(key)
        if value is None or value == "":
            value = "UNKNOWN"
        groups[str(value)].append(idx)
    return dict(sorted(groups.items(), key=lambda item: item[0]))


def build_error_rows(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, (sample, pred) in enumerate(zip(samples, predictions)):
        gold_action = sample.get("gold_action", "UNKNOWN")
        pred_action = pred.get("final_action", "UNKNOWN")
        if gold_action == pred_action:
            continue
        rows.append(
            {
                "index": idx,
                "question": sample.get("question", ""),
                "question_en": sample.get("question_en", ""),
                "source_type": sample.get("source_type", "UNKNOWN"),
                "weak_label": sample.get("weak_label", "UNKNOWN"),
                "claim_type": sample.get("claim_type", "UNKNOWN"),
                "criticality": sample.get("criticality", "UNKNOWN"),
                "gold_action": gold_action,
                "pred_action": pred_action,
                "drug_name": sample.get("drug_name", ""),
                "source_url": sample.get("source_url", ""),
            }
        )
    return rows


def metric_row(name: str, metrics: dict[str, Any]) -> str:
    def fmt(value: Any) -> str:
        if value is None:
            return "NA"
        if isinstance(value, float):
            return f"{value:.4f}"
        return str(value)

    return (
        f"| {name} | {metrics['num_samples']} | {fmt(metrics['uccr_micro'])} | "
        f"{fmt(metrics['pau_micro'])} | {fmt(metrics['pau_macro'])} | "
        f"{fmt(metrics['f1'])} | {fmt(metrics['action_accuracy'])} |"
    )


def write_markdown(report: dict[str, Any], path: Path) -> None:
    lines: list[str] = []
    lines.append("# Eval Slice Diagnostics")
    lines.append("")
    lines.append("> 中文说明：本报告是开发诊断材料，不是新的 canonical final result。若输入为 test_eval，只能称为 regression / sanity rerun。")
    lines.append("")
    lines.append(f"- 输入文件：`{report['input_path']}`")
    lines.append(f"- 样本数：`{report['overall']['num_samples']}`")
    lines.append("- 配置：`5_full_risk_calibrated`（heuristic relation + risk-calibrated selector）")
    lines.append("")
    lines.append("## Overall")
    lines.append("")
    lines.append("| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    lines.append(metric_row("overall", report["overall"]))
    lines.append("")

    for title, key in [
        ("By source_type", "by_source_type"),
        ("By weak_label", "by_weak_label"),
        ("By gold_action", "by_gold_action"),
        ("By claim_type", "by_claim_type"),
    ]:
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| slice | n | UCCR micro | PAU micro | PAU macro | F1 | Action Acc |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for name, metrics in report[key].items():
            lines.append(metric_row(name, metrics))
        lines.append("")

    lines.append("## Action errors")
    lines.append("")
    lines.append(f"- 错误样本数：`{len(report['action_errors'])}`")
    lines.append("- 完整错误样本见 JSON artifact 的 `action_errors` 字段。")
    lines.append("")
    lines.append("### Top 20 errors")
    lines.append("")
    lines.append("| idx | source | weak_label | gold | pred | question |")
    lines.append("|---:|---|---|---|---|---|")
    for row in report["action_errors"][:20]:
        question = str(row.get("question", "")).replace("|", " ").replace("\n", " ")
        if len(question) > 80:
            question = question[:77] + "..."
        lines.append(
            f"| {row['index']} | {row['source_type']} | {row['weak_label']} | "
            f"{row['gold_action']} | {row['pred_action']} | {question} |"
        )
    lines.append("")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/splits/primary_real_source/dev_eval.jsonl")
    parser.add_argument("--output-json", default="outputs/diagnostics/dev_eval_slice_diagnostics.json")
    parser.add_argument("--output-md", default="outputs/diagnostics/dev_eval_slice_diagnostics.md")
    args = parser.parse_args()

    input_path = ROOT / args.input
    samples = load_jsonl(input_path)
    predictions = run_predictions(samples)

    report: dict[str, Any] = {
        "input_path": args.input,
        "configuration": "5_full_risk_calibrated",
        "overall": summarize_group(samples, predictions),
    }

    for key, output_key in [
        ("source_type", "by_source_type"),
        ("weak_label", "by_weak_label"),
        ("gold_action", "by_gold_action"),
        ("claim_type", "by_claim_type"),
    ]:
        grouped: dict[str, Any] = {}
        for value, indices in group_indices(samples, key).items():
            grouped[value] = summarize_group(
                [samples[i] for i in indices],
                [predictions[i] for i in indices],
            )
        report[output_key] = grouped

    report["action_errors"] = build_error_rows(samples, predictions)

    output_json = ROOT / args.output_json
    output_md = ROOT / args.output_md
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8-sig")
    write_markdown(report, output_md)

    print(f"input={args.input}")
    print(f"samples={len(samples)}")
    print(f"action_errors={len(report['action_errors'])}")
    print(f"output_json={args.output_json}")
    print(f"output_md={args.output_md}")
    print("verdict=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
