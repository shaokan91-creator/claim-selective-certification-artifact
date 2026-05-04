"""Run a paper-facing baseline package on the current clean mainline.

This script evaluates a small set of external-form baselines plus the current
claim-selective system on the active real-source-only split.

It reports:
- UCCR
- PAU
- claim-level precision / recall / F1
- action accuracy

Important:
- Binary-form baselines only emit answer / abstain.
- We therefore map `answer -> full` and `abstain -> abstain` for action-level
  comparison. This intentionally exposes the cost of not modeling
  partial/conflict actions.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.metrics.pau import compute_pau_batch
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr_batch
from src.pipelines.run_binary_baseline import run_sample as run_binary_sample
from src.pipelines.run_citation_baseline import run_sample as run_citation_sample
from src.pipelines.run_ours_learned import run_sample as run_ours_learned_sample
from src.pipelines.run_ours_nli import run_sample as run_ours_nli_sample
from src.pipelines.run_ours import run_sample as run_ours_sample
from src.pipelines.run_pragaura_proxy_baseline import run_sample as run_pragaura_proxy_sample
from src.pipelines.run_vanilla_baseline import run_sample as run_vanilla_sample
from src.pipelines.run_verifier_baseline import run_sample as run_verifier_sample


BASELINES: list[tuple[str, Callable[[dict[str, Any]], dict[str, Any]]]] = [
    ("vanilla_answer", run_vanilla_sample),
    ("binary_answer_abstain", run_binary_sample),
    ("verifier_only", run_verifier_sample),
    ("citation_only", run_citation_sample),
    ("pragaura_style_proxy", run_pragaura_proxy_sample),
    ("claim_selective_nli_relation", run_ours_nli_sample),
    ("claim_selective_learned_relation", run_ours_learned_sample),
    ("claim_selective_full", run_ours_sample),
]

BINARY_FORM_BASELINES = {
    "vanilla_answer",
    "binary_answer_abstain",
    "verifier_only",
    "citation_only",
    "pragaura_style_proxy",
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def normalize_prediction(row: dict[str, Any]) -> dict[str, Any]:
    """Normalize different pipeline outputs to the shared metric schema."""
    final_action = row.get("final_action")
    if not final_action:
        pred_action = row.get("final_action_pred", "abstain")
        if pred_action == "answer":
            final_action = "full"
        elif pred_action == "abstain":
            final_action = "abstain"
        else:
            final_action = pred_action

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
        "trust_certificate_pred": row.get("trust_certificate_pred", []),
    }


def evaluate_split(samples: list[dict[str, Any]]) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for name, runner in BASELINES:
        raw_predictions = [runner(sample) for sample in samples]
        predictions = [normalize_prediction(row) for row in raw_predictions]

        uccr = compute_uccr_batch(samples, predictions)
        pau = compute_pau_batch(samples, predictions)
        standard = compute_all_standard_metrics(samples, predictions)

        results[name] = {
            "uccr_micro": uccr["uccr_micro"],
            "uccr_macro": uccr["uccr_macro"],
            "pau_micro": pau["pau_micro"],
            "pau_macro": pau["pau_macro"],
            "precision": standard["claim_level"]["precision"],
            "recall": standard["claim_level"]["recall"],
            "f1": standard["claim_level"]["f1"],
            "action_accuracy": standard["action_level"]["accuracy"],
            "num_samples": len(samples),
            "action_mapping_note": (
                "answer->full, abstain->abstain"
                if name in BINARY_FORM_BASELINES
                else "native claim-selective full/partial/conflict/abstain"
            ),
        }
    return results


def render_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Current Baseline Package")
    lines.append("")
    lines.append("This report compares the current claim-selective system against external-form baselines on the active clean real-source-only split.")
    lines.append("")
    lines.append("Binary-form baselines only emit `answer / abstain`, so action accuracy uses the explicit mapping `answer -> full`, `abstain -> abstain`.")
    lines.append("Claim-selective NLI, learned-relation, and full-system rows use the native `full / partial / conflict / abstain` action space.")
    lines.append("")

    for split_name in ["dev", "test_regression"]:
        rows = payload[split_name]
        lines.append(f"## {split_name}")
        lines.append("")
        lines.append("| method | UCCR | PAU | F1 | Action Acc |")
        lines.append("|---|---:|---:|---:|---:|")
        for method, metrics in rows.items():
            lines.append(
                f"| {method} | {metrics['uccr_micro']:.4f} | {metrics['pau_micro']:.4f} | "
                f"{metrics['f1']:.4f} | {metrics['action_accuracy']:.4f} |"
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
        default="outputs/baselines/current_clean_mainline",
    )
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    dev_samples = load_jsonl(split_dir / "dev_eval.jsonl")
    test_samples = load_jsonl(split_dir / "test_eval.jsonl")

    payload = {
        "split_dir": args.split_dir,
        "dev": evaluate_split(dev_samples),
        "test_regression": evaluate_split(test_samples),
    }

    write_json(output_dir / "baseline_package.json", payload)
    (output_dir / "baseline_package.md").write_text(render_markdown(payload), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
