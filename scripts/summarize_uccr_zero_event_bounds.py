from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import AblationConfig, run_full_pipeline
from src.metrics.proportion_intervals import wilson_interval
from src.metrics.uccr import is_critical, is_expressed, is_supported


FULL_CONFIG = AblationConfig(
    name="full_heuristic",
    use_decomposer=True,
    use_relation_classifier=True,
    use_selector=True,
    selector_strategy="risk_calibrated",
    relation_type="heuristic",
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def count_uccr_events(predictions: list[dict[str, Any]]) -> dict[str, int]:
    trials = 0
    events = 0
    for prediction in predictions:
        for claim in prediction.get("predicted_claims", []):
            if not (is_critical(claim) and is_expressed(claim)):
                continue
            trials += 1
            if not is_supported(claim):
                events += 1
    return {"unsupported_expressed_critical": events, "expressed_critical": trials}


def summarize_split(split_name: str, input_path: Path) -> dict[str, Any]:
    samples = load_jsonl(input_path)
    predictions = [run_full_pipeline(sample, FULL_CONFIG) for sample in samples]
    counts = count_uccr_events(predictions)
    interval = wilson_interval(
        counts["unsupported_expressed_critical"],
        counts["expressed_critical"],
        confidence=0.95,
    )
    return {
        "split": split_name,
        "input_path": str(input_path.relative_to(ROOT)),
        "num_samples": len(samples),
        **counts,
        "uccr": interval["estimate"],
        "wilson_95_low": interval["low"],
        "wilson_95_high": interval["high"],
    }


def render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# UCCR Zero-Event Wilson Bounds",
        "",
        "This audit treats every expressed critical claim emitted by the full heuristic system as a Bernoulli trial.",
        "The event is an unsupported expressed critical claim under the current weak-label certificate metric.",
        "A zero point estimate is therefore reported together with the upper end of the two-sided 95% Wilson interval.",
        "",
        "| split | n samples | events | expressed critical | UCCR | Wilson 95% upper |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for item in payload["splits"]:
        lines.append(
            f"| {item['split']} | {item['num_samples']} | "
            f"{item['unsupported_expressed_critical']} | {item['expressed_critical']} | "
            f"{item['uccr']:.4f} | {item['wilson_95_high']:.4f} |"
        )
    lines.extend(
        [
            "",
            "Interpretation: UCCR=0 means no unsupported expressed critical claim was observed in this weak-label audit path.",
            "It should not be phrased as proof that the true unsupported-claim rate is exactly zero.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split-dir", default="data/splits/primary_real_source")
    parser.add_argument(
        "--output-dir",
        default="outputs/verification/uccr_zero_event_bounds_2026-04-25",
    )
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    payload = {
        "method": "full_heuristic",
        "confidence": 0.95,
        "interval": "two-sided Wilson score interval",
        "splits": [
            summarize_split("Dev", split_dir / "dev_eval.jsonl"),
            summarize_split("Test regression", split_dir / "test_eval.jsonl"),
        ],
    }

    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "uccr_zero_event_bounds.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "uccr_zero_event_bounds.md").write_text(
        render_markdown(payload),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
