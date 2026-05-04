"""Build the source-novel evaluation slice used for boundary diagnostics.

The slice is derived from the primary real-source-only split without changing
the primary train/dev/test files. A dev/test row is included only when both its
normalized source URL and normalized evidence text are absent from training.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def row_signature(row: dict[str, Any]) -> str:
    return "\t".join(
        [
            normalize_text(row.get("question")),
            normalize_text(row.get("question_en")),
            normalize_text(row.get("source_url")),
            normalize_text(row.get("evidence_text")),
        ]
    )


def sha256_of_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def distribution(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    return dict(Counter(str(row.get(key, "UNKNOWN")) for row in rows))


def build_slice(
    train_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    train_urls = {normalize_text(row.get("source_url")) for row in train_rows if normalize_text(row.get("source_url"))}
    train_evidence = {
        normalize_text(row.get("evidence_text"))
        for row in train_rows
        if normalize_text(row.get("evidence_text"))
    }
    return [
        row
        for row in target_rows
        if normalize_text(row.get("source_url")) not in train_urls
        and normalize_text(row.get("evidence_text")) not in train_evidence
    ]


def assert_no_train_overlap(
    train_rows: list[dict[str, Any]],
    slice_rows: list[dict[str, Any]],
    split_name: str,
) -> None:
    train_urls = {normalize_text(row.get("source_url")) for row in train_rows if normalize_text(row.get("source_url"))}
    train_evidence = {
        normalize_text(row.get("evidence_text"))
        for row in train_rows
        if normalize_text(row.get("evidence_text"))
    }
    overlapping_urls = [
        row.get("source_url", "")
        for row in slice_rows
        if normalize_text(row.get("source_url")) in train_urls
    ]
    overlapping_evidence = [
        row.get("question", "")
        for row in slice_rows
        if normalize_text(row.get("evidence_text")) in train_evidence
    ]
    if overlapping_urls or overlapping_evidence:
        raise ValueError(
            f"{split_name} is not source-novel: "
            f"url_overlap={len(overlapping_urls)} evidence_overlap={len(overlapping_evidence)}"
        )


def duplicate_count(rows: list[dict[str, Any]]) -> int:
    counts = Counter(row_signature(row) for row in rows)
    return sum(count - 1 for count in counts.values() if count > 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split-dir", default="data/splits/primary_real_source")
    parser.add_argument(
        "--output-dir",
        default="data/eval_slices/source_url_and_evidence_text_novel",
    )
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    output_dir = ROOT / args.output_dir

    train = load_jsonl(split_dir / "train.jsonl")
    dev = load_jsonl(split_dir / "dev_eval.jsonl")
    test = load_jsonl(split_dir / "test_eval.jsonl")

    dev_slice = build_slice(train, dev)
    test_slice = build_slice(train, test)
    assert_no_train_overlap(train, dev_slice, "dev_eval")
    assert_no_train_overlap(train, test_slice, "test_eval")

    dev_path = output_dir / "dev_eval.jsonl"
    test_path = output_dir / "test_eval.jsonl"
    write_jsonl(dev_path, dev_slice)
    write_jsonl(test_path, test_slice)

    manifest: dict[str, Any] = {
        "name": "source_url_and_evidence_text_novel",
        "description": "Derived source-novel boundary slice from the primary real-source-only split.",
        "source_split_dir": args.split_dir,
        "selection_rule": "Evaluation rows whose normalized source_url and evidence_text are both absent from train.",
        "role": "boundary evaluation only; not a replacement for the primary split or a full source-disjoint benchmark",
        "counts": {
            "train_reference": len(train),
            "dev_eval": len(dev_slice),
            "test_eval": len(test_slice),
        },
        "expected_counts": {
            "dev_eval": 82,
            "test_eval": 78,
        },
        "sha256": {
            "dev_eval": sha256_of_file(dev_path),
            "test_eval": sha256_of_file(test_path),
        },
        "duplicates": {
            "dev_eval_signature_duplicates": duplicate_count(dev_slice),
            "test_eval_signature_duplicates": duplicate_count(test_slice),
        },
        "distributions": {
            "dev_eval": {
                "source_type": distribution(dev_slice, "source_type"),
                "gold_action": distribution(dev_slice, "gold_action"),
                "claim_type": distribution(dev_slice, "claim_type"),
            },
            "test_eval": {
                "source_type": distribution(test_slice, "source_type"),
                "gold_action": distribution(test_slice, "gold_action"),
                "claim_type": distribution(test_slice, "claim_type"),
            },
        },
    }

    if manifest["counts"]["dev_eval"] != manifest["expected_counts"]["dev_eval"]:
        raise ValueError(f"unexpected dev_eval count: {manifest['counts']['dev_eval']}")
    if manifest["counts"]["test_eval"] != manifest["expected_counts"]["test_eval"]:
        raise ValueError(f"unexpected test_eval count: {manifest['counts']['test_eval']}")

    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
