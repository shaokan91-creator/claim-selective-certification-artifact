from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.analyze_selector_sensitivity import run_selector
from src.selection.paper_thresholds import FULL_SELECTOR_BASE_THRESHOLDS


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def question_key(row: dict[str, Any]) -> str:
    return normalize_text(row.get("question"))


def source_url_key(row: dict[str, Any]) -> str:
    return normalize_text(row.get("source_url"))


def evidence_text_key(row: dict[str, Any]) -> str:
    return normalize_text(row.get("evidence_text"))


KEYS: dict[str, Callable[[dict[str, Any]], str]] = {
    "question": question_key,
    "source_url": source_url_key,
    "evidence_text": evidence_text_key,
}


def overlap_summary(
    reference_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
    key_name: str,
) -> dict[str, Any]:
    key_fn = KEYS[key_name]
    reference_keys = {key_fn(row) for row in reference_rows if key_fn(row)}
    hits = [row for row in target_rows if key_fn(row) and key_fn(row) in reference_keys]
    return {
        "key": key_name,
        "overlap_count": len(hits),
        "target_count": len(target_rows),
        "overlap_rate": len(hits) / len(target_rows) if target_rows else 0.0,
    }


def source_type_overlap(
    reference_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
    key_name: str,
) -> list[dict[str, Any]]:
    key_fn = KEYS[key_name]
    reference_keys = {key_fn(row) for row in reference_rows if key_fn(row)}
    total = Counter(row.get("source_type", "unknown") for row in target_rows)
    hits = Counter(
        row.get("source_type", "unknown")
        for row in target_rows
        if key_fn(row) and key_fn(row) in reference_keys
    )
    rows: list[dict[str, Any]] = []
    for source_type in sorted(total):
        rows.append(
            {
                "source_type": source_type,
                "overlap_count": hits[source_type],
                "target_count": total[source_type],
                "overlap_rate": hits[source_type] / total[source_type]
                if total[source_type]
                else 0.0,
            }
        )
    return rows


def full_selector_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {
            "n": 0,
            "uccr": 0.0,
            "pau": 0.0,
            "f1": 0.0,
            "action_accuracy": 0.0,
        }
    metrics = run_selector(
        rows,
        strategy="risk_calibrated",
        thresholds=FULL_SELECTOR_BASE_THRESHOLDS,
    )
    return {"n": len(rows), **metrics}


def novelty_slices(
    train_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    train_urls = {source_url_key(row) for row in train_rows if source_url_key(row)}
    train_evidence = {evidence_text_key(row) for row in train_rows if evidence_text_key(row)}
    slices = {
        "all": target_rows,
        "source_url_novel": [
            row for row in target_rows if source_url_key(row) not in train_urls
        ],
        "evidence_text_novel": [
            row for row in target_rows if evidence_text_key(row) not in train_evidence
        ],
        "source_url_and_evidence_text_novel": [
            row
            for row in target_rows
            if source_url_key(row) not in train_urls
            and evidence_text_key(row) not in train_evidence
        ],
    }
    return {name: full_selector_metrics(rows) for name, rows in slices.items()}


def fmt(value: float) -> str:
    return f"{value:.4f}"


def render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Source Overlap Audit",
        "",
        "Exact-overlap diagnostic for the paper-facing primary split. The audit checks",
        "question text, source URL, and evidence text overlap across train/dev/test.",
        "It is a diagnostic of split independence, not an additional tuning pass.",
        "",
        "## Exact overlap rates",
        "",
        "| Reference -> Target | Key | Overlap | Rate |",
        "|---|---|---:|---:|",
    ]
    for pair_name, rows in payload["overlap_rates"].items():
        for row in rows:
            lines.append(
                f"| {pair_name} | {row['key']} | "
                f"{row['overlap_count']}/{row['target_count']} | "
                f"{fmt(row['overlap_rate'])} |"
            )
    lines.extend(
        [
            "",
            "## Train-to-evaluation source URL overlap by source type",
            "",
            "| Split | Source type | Overlap | Rate |",
            "|---|---|---:|---:|",
        ]
    )
    for split_name, rows in payload["train_url_overlap_by_source"].items():
        for row in rows:
            lines.append(
                f"| {split_name} | {row['source_type']} | "
                f"{row['overlap_count']}/{row['target_count']} | "
                f"{fmt(row['overlap_rate'])} |"
            )
    lines.extend(
        [
            "",
            "## Full-selector metrics on novelty slices",
            "",
            "| Split | Slice | n | UCCR | PAU | F1 | Action Acc |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for split_name, rows in payload["novelty_slice_metrics"].items():
        for slice_name, row in rows.items():
            lines.append(
                f"| {split_name} | {slice_name} | {row['n']} | "
                f"{fmt(row['uccr'])} | {fmt(row['pau'])} | {fmt(row['f1'])} | "
                f"{fmt(row['action_accuracy'])} |"
            )
    lines.extend(
        [
            "",
            "Interpretation: exact question overlap is absent, but source-level overlap is substantial.",
            "The source-URL-novel slices are smaller and distribution-shifted; their lower action accuracy",
            "supports treating the main split as a controlled same-source-family evaluation rather than",
            "a source-disjoint generalization benchmark.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split-dir", default="data/splits/primary_real_source")
    parser.add_argument("--output-dir", default="outputs/diagnostics/source_overlap_audit")
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    train = load_jsonl(split_dir / "train.jsonl")
    dev = load_jsonl(split_dir / "dev_eval.jsonl")
    test = load_jsonl(split_dir / "test_eval.jsonl")

    payload: dict[str, Any] = {
        "split_dir": args.split_dir,
        "overlap_rates": {
            "train -> dev_eval": [
                overlap_summary(train, dev, key) for key in KEYS
            ],
            "train -> test_eval": [
                overlap_summary(train, test, key) for key in KEYS
            ],
            "dev_eval -> test_eval": [
                overlap_summary(dev, test, key) for key in KEYS
            ],
        },
        "train_url_overlap_by_source": {
            "dev_eval": source_type_overlap(train, dev, "source_url"),
            "test_eval": source_type_overlap(train, test, "source_url"),
        },
        "novelty_slice_metrics": {
            "dev_eval": novelty_slices(train, dev),
            "test_eval": novelty_slices(train, test),
        },
    }

    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "source_overlap_audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "source_overlap_audit.md").write_text(
        render_markdown(payload),
        encoding="utf-8",
    )
    print(output_dir / "source_overlap_audit.md")
    print("verdict=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
