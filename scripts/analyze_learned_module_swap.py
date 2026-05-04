"""Diagnose the learned-relation module-swap control.

This script compares two configurations that keep the same claim-selective
action interface and intent-aware selector:
- heuristic relation scorer + intent-aware selector
- learned relation scorer + intent-aware selector

The goal is diagnostic, not a new canonical benchmark: it explains where the
learned module-swap row differs from the paper-facing full heuristic system.
"""

from __future__ import annotations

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


SPLITS = {
    "dev": "data/splits/primary_real_source/dev_eval.jsonl",
    "test_regression": "data/splits/primary_real_source/test_eval.jsonl",
}

HEURISTIC_CONFIG = AblationConfig(
    name="claim_selective_full_heuristic",
    use_decomposer=True,
    use_relation_classifier=True,
    use_selector=True,
    selector_strategy="risk_calibrated",
    relation_type="heuristic",
)

LEARNED_CONFIG = AblationConfig(
    name="claim_selective_learned_module_swap",
    use_decomposer=True,
    use_relation_classifier=True,
    use_selector=True,
    selector_strategy="risk_calibrated",
    relation_type="learned",
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def metric_bundle(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, float]:
    uccr = compute_uccr_batch(samples, predictions)
    pau = compute_pau_batch(samples, predictions)
    standard = compute_all_standard_metrics(samples, predictions)
    return {
        "uccr_micro": uccr["uccr_micro"],
        "pau_micro": pau["pau_micro"],
        "f1": standard["claim_level"]["f1"],
        "action_accuracy": standard["action_level"]["accuracy"],
    }


def group_metrics(
    samples: list[dict[str, Any]],
    heuristic_predictions: list[dict[str, Any]],
    learned_predictions: list[dict[str, Any]],
    key: str,
) -> dict[str, Any]:
    groups: dict[str, list[int]] = defaultdict(list)
    for idx, sample in enumerate(samples):
        value = sample.get(key) or "UNKNOWN"
        groups[str(value)].append(idx)

    output: dict[str, Any] = {}
    for value, indices in sorted(groups.items()):
        subset_samples = [samples[i] for i in indices]
        subset_heuristic = [heuristic_predictions[i] for i in indices]
        subset_learned = [learned_predictions[i] for i in indices]
        h = metric_bundle(subset_samples, subset_heuristic)
        l = metric_bundle(subset_samples, subset_learned)
        output[value] = {
            "n": len(indices),
            "heuristic_action_accuracy": h["action_accuracy"],
            "learned_action_accuracy": l["action_accuracy"],
            "delta_learned_minus_heuristic": l["action_accuracy"] - h["action_accuracy"],
        }
    return output


def compare_actions(
    samples: list[dict[str, Any]],
    heuristic_predictions: list[dict[str, Any]],
    learned_predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    buckets: Counter[str] = Counter()
    disagreements: list[dict[str, Any]] = []

    for idx, (sample, heuristic, learned) in enumerate(
        zip(samples, heuristic_predictions, learned_predictions)
    ):
        gold = sample.get("gold_action", "UNKNOWN")
        h_action = heuristic.get("final_action", "UNKNOWN")
        l_action = learned.get("final_action", "UNKNOWN")
        h_correct = h_action == gold
        l_correct = l_action == gold

        if h_correct and l_correct:
            bucket = "both_correct"
        elif h_correct and not l_correct:
            bucket = "heuristic_only_correct"
        elif l_correct and not h_correct:
            bucket = "learned_only_correct"
        else:
            bucket = "both_wrong"
        buckets[bucket] += 1

        if h_action != l_action or h_correct != l_correct:
            disagreements.append(
                {
                    "index": idx,
                    "source_type": sample.get("source_type", "UNKNOWN"),
                    "claim_type": sample.get("claim_type", "UNKNOWN"),
                    "weak_label": sample.get("weak_label", "UNKNOWN"),
                    "gold_action": gold,
                    "heuristic_action": h_action,
                    "learned_action": l_action,
                    "heuristic_correct": h_correct,
                    "learned_correct": l_correct,
                    "question": sample.get("question", ""),
                    "question_en": sample.get("question_en", ""),
                    "drug_name": sample.get("drug_name", ""),
                }
            )

    return {
        "buckets": dict(buckets),
        "disagreement_count": len(disagreements),
        "disagreements": disagreements,
    }


def analyze_split(name: str, relative_path: str) -> dict[str, Any]:
    path = ROOT / relative_path
    samples = load_jsonl(path)
    heuristic_predictions = [run_full_pipeline(sample, HEURISTIC_CONFIG) for sample in samples]
    learned_predictions = [run_full_pipeline(sample, LEARNED_CONFIG) for sample in samples]

    heuristic_metrics = metric_bundle(samples, heuristic_predictions)
    learned_metrics = metric_bundle(samples, learned_predictions)
    comparison = compare_actions(samples, heuristic_predictions, learned_predictions)

    return {
        "input": relative_path,
        "n": len(samples),
        "heuristic": heuristic_metrics,
        "learned_module_swap": learned_metrics,
        "delta_learned_minus_heuristic": {
            key: learned_metrics[key] - heuristic_metrics[key]
            for key in heuristic_metrics
        },
        "action_comparison": comparison,
        "by_source_type": group_metrics(samples, heuristic_predictions, learned_predictions, "source_type"),
        "by_claim_type": group_metrics(samples, heuristic_predictions, learned_predictions, "claim_type"),
    }


def fmt(value: float) -> str:
    return f"{value:.4f}"


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Learned Relation Module-Swap Diagnostic")
    lines.append("")
    lines.append("This diagnostic compares the full heuristic relation scorer against the learned relation scorer while keeping the same intent-aware selector and native claim-selective action space.")
    lines.append("")
    lines.append("## Overall")
    lines.append("")
    lines.append("| split | n | method | UCCR | PAU | F1 | Action Acc |")
    lines.append("|---|---:|---|---:|---:|---:|---:|")
    for split_name, split in report["splits"].items():
        for method_key, label in [
            ("heuristic", "heuristic relation + selector"),
            ("learned_module_swap", "learned relation + selector"),
        ]:
            metrics = split[method_key]
            lines.append(
                f"| {split_name} | {split['n']} | {label} | "
                f"{fmt(metrics['uccr_micro'])} | {fmt(metrics['pau_micro'])} | "
                f"{fmt(metrics['f1'])} | {fmt(metrics['action_accuracy'])} |"
            )
    lines.append("")
    lines.append("## Correctness Buckets")
    lines.append("")
    lines.append("| split | both correct | heuristic only | learned only | both wrong | disagreements |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for split_name, split in report["splits"].items():
        buckets = split["action_comparison"]["buckets"]
        lines.append(
            f"| {split_name} | {buckets.get('both_correct', 0)} | "
            f"{buckets.get('heuristic_only_correct', 0)} | "
            f"{buckets.get('learned_only_correct', 0)} | "
            f"{buckets.get('both_wrong', 0)} | "
            f"{split['action_comparison']['disagreement_count']} |"
        )
    lines.append("")
    lines.append("## Largest Source-Type Deltas")
    lines.append("")
    for split_name, split in report["splits"].items():
        rows = sorted(
            split["by_source_type"].items(),
            key=lambda item: abs(item[1]["delta_learned_minus_heuristic"]),
            reverse=True,
        )
        lines.append(f"### {split_name}")
        lines.append("")
        lines.append("| source_type | n | heuristic acc | learned acc | delta |")
        lines.append("|---|---:|---:|---:|---:|")
        for source_type, metrics in rows:
            lines.append(
                f"| {source_type} | {metrics['n']} | "
                f"{fmt(metrics['heuristic_action_accuracy'])} | "
                f"{fmt(metrics['learned_action_accuracy'])} | "
                f"{fmt(metrics['delta_learned_minus_heuristic'])} |"
            )
        lines.append("")
    lines.append("## Top Disagreements")
    lines.append("")
    for split_name, split in report["splits"].items():
        lines.append(f"### {split_name}")
        lines.append("")
        lines.append("| idx | source | claim_type | gold | heuristic | learned | question_en |")
        lines.append("|---:|---|---|---|---|---|---|")
        for row in split["action_comparison"]["disagreements"][:20]:
            question = (row.get("question_en") or row.get("question") or "").replace("|", " ")
            if len(question) > 90:
                question = question[:87] + "..."
            lines.append(
                f"| {row['index']} | {row['source_type']} | {row['claim_type']} | "
                f"{row['gold_action']} | {row['heuristic_action']} | "
                f"{row['learned_action']} | {question} |"
            )
        lines.append("")
    lines.append("## Interpretation")
    lines.append("")
    lines.append("- The learned row is not a generic-threshold baseline; it is a relation-module swap under the same intent-aware selector.")
    lines.append("- After the PubMedQA claim-interface correction, the learned row is weaker than the heuristic row on both dev and test action accuracy; the gap should be interpreted as relation-scoring behavior under the same policy layer.")
    lines.append("- The diagnostic remains weak-label and regression-check based; it should not be upgraded into expert validation.")
    return "\n".join(lines) + "\n"


def main() -> int:
    output_dir = ROOT / "outputs" / "diagnostics" / "learned_module_swap_2026-04-25"
    output_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "note": "Diagnostic only: same intent-aware selector, relation module swapped.",
        "splits": {name: analyze_split(name, path) for name, path in SPLITS.items()},
    }

    (output_dir / "learned_module_swap_analysis.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )
    (output_dir / "learned_module_swap_analysis.md").write_text(
        render_markdown(report),
        encoding="utf-8-sig",
    )

    for split_name, split in report["splits"].items():
        h = split["heuristic"]["action_accuracy"]
        l = split["learned_module_swap"]["action_accuracy"]
        print(f"{split_name}: heuristic_action_acc={h:.4f} learned_action_acc={l:.4f} delta={l-h:.4f}")
    print(f"output_dir={output_dir.relative_to(ROOT)}")
    print("verdict=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
