from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import AblationConfig, run_full_pipeline
from src.metrics.pau import compute_pau_batch
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr_batch


METHODS: dict[str, AblationConfig] = {
    "threshold_only": AblationConfig(
        name="threshold_only",
        use_decomposer=True,
        use_relation_classifier=True,
        use_selector=True,
        selector_strategy="threshold_only",
        relation_type="heuristic",
    ),
    "full_heuristic": AblationConfig(
        name="full_heuristic",
        use_decomposer=True,
        use_relation_classifier=True,
        use_selector=True,
        selector_strategy="risk_calibrated",
        relation_type="heuristic",
    ),
    "full_learned": AblationConfig(
        name="full_learned",
        use_decomposer=True,
        use_relation_classifier=True,
        use_selector=True,
        selector_strategy="risk_calibrated",
        relation_type="learned",
    ),
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def compute_metric_bundle(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, float]:
    uccr = compute_uccr_batch(samples, predictions)
    pau = compute_pau_batch(samples, predictions)
    standard = compute_all_standard_metrics(samples, predictions)
    return {
        "uccr_micro": uccr["uccr_micro"],
        "pau_micro": pau["pau_micro"],
        "f1": standard["claim_level"]["f1"],
        "action_accuracy": standard["action_level"]["accuracy"],
    }


def percentile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        return 0.0
    idx = min(max(int(q * (len(sorted_values) - 1)), 0), len(sorted_values) - 1)
    return sorted_values[idx]


def summarize_bootstrap(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    return {
        "mean": sum(values) / len(values),
        "ci95_low": percentile(ordered, 0.025),
        "ci95_high": percentile(ordered, 0.975),
    }


def render_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Bootstrap Metric Intervals")
    lines.append("")
    lines.append(f"- input: `{payload['input_path']}`")
    lines.append(f"- bootstrap_samples: `{payload['num_bootstrap']}`")
    lines.append(f"- random_seed: `{payload['random_seed']}`")
    lines.append("")
    for method_name, method_payload in payload["methods"].items():
        lines.append(f"## {method_name}")
        lines.append("")
        lines.append("| metric | point | mean | 95% CI low | 95% CI high |")
        lines.append("|---|---:|---:|---:|---:|")
        for metric_name, summary in method_payload.items():
            if metric_name == "point_estimate":
                continue
            point = method_payload["point_estimate"][metric_name]
            lines.append(
                f"| {metric_name} | {point:.4f} | {summary['mean']:.4f} | "
                f"{summary['ci95_low']:.4f} | {summary['ci95_high']:.4f} |"
            )
        lines.append("")

    lines.append("## Delta: full_heuristic - threshold_only")
    lines.append("")
    lines.append("| metric | point delta | mean delta | 95% CI low | 95% CI high |")
    lines.append("|---|---:|---:|---:|---:|")
    for metric_name, summary in payload["paired_delta"].items():
        point = payload["paired_delta_point"][metric_name]
        lines.append(
            f"| {metric_name} | {point:.4f} | {summary['mean']:.4f} | "
            f"{summary['ci95_low']:.4f} | {summary['ci95_high']:.4f} |"
        )
    lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-md", required=True)
    parser.add_argument("--num-bootstrap", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    samples = load_jsonl(ROOT / args.input)
    predictions_by_method: dict[str, list[dict[str, Any]]] = {}
    point_estimates: dict[str, dict[str, float]] = {}

    for method_name, config in METHODS.items():
        predictions = [run_full_pipeline(sample, config) for sample in samples]
        predictions_by_method[method_name] = predictions
        point_estimates[method_name] = compute_metric_bundle(samples, predictions)

    rng = random.Random(args.seed)
    bootstrap_storage: dict[str, dict[str, list[float]]] = {
        method_name: {metric: [] for metric in point_estimates[method_name].keys()}
        for method_name in METHODS.keys()
    }
    delta_storage: dict[str, list[float]] = {
        metric: [] for metric in point_estimates["full_heuristic"].keys()
    }

    for _ in range(args.num_bootstrap):
        indices = [rng.randrange(len(samples)) for _ in range(len(samples))]
        boot_samples = [samples[i] for i in indices]
        boot_metrics: dict[str, dict[str, float]] = {}
        for method_name, predictions in predictions_by_method.items():
            boot_predictions = [predictions[i] for i in indices]
            metrics = compute_metric_bundle(boot_samples, boot_predictions)
            boot_metrics[method_name] = metrics
            for metric_name, value in metrics.items():
                bootstrap_storage[method_name][metric_name].append(value)

        for metric_name in delta_storage.keys():
            delta = boot_metrics["full_heuristic"][metric_name] - boot_metrics["threshold_only"][metric_name]
            delta_storage[metric_name].append(delta)

    payload: dict[str, Any] = {
        "input_path": args.input,
        "num_bootstrap": args.num_bootstrap,
        "random_seed": args.seed,
        "methods": {},
        "paired_delta_point": {
            metric: point_estimates["full_heuristic"][metric] - point_estimates["threshold_only"][metric]
            for metric in point_estimates["full_heuristic"].keys()
        },
        "paired_delta": {
            metric: summarize_bootstrap(values) for metric, values in delta_storage.items()
        },
    }

    for method_name, metrics in bootstrap_storage.items():
        payload["methods"][method_name] = {
            "point_estimate": point_estimates[method_name],
        }
        for metric_name, values in metrics.items():
            payload["methods"][method_name][metric_name] = summarize_bootstrap(values)

    output_json = ROOT / args.output_json
    output_md = ROOT / args.output_md
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output_md.write_text(render_markdown(payload), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
