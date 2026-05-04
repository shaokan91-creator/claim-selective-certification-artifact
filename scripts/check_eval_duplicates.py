"""Check duplicate and cross-split overlap for train/dev/test evaluation files."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


DEFAULT_SPLITS = {
    "train": Path("data/splits/train.jsonl"),
    "dev_eval": Path("data/splits/dev_eval.jsonl"),
    "test_eval": Path("data/splits/test_eval.jsonl"),
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sample_signature(row: dict[str, Any]) -> str:
    source_url = row.get("source_url", "")
    question = row.get("question", "")
    evidence_text = row.get("evidence_text", "")
    drug_name = row.get("drug_name", "")
    source_type = row.get("source_type", "")
    payload = "||".join([source_type, drug_name, question, source_url, evidence_text])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sample_preview(row: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "index": index,
        "question": row.get("question", ""),
        "source_type": row.get("source_type", ""),
        "drug_name": row.get("drug_name", ""),
        "source_url": row.get("source_url", ""),
        "weak_label": row.get("weak_label", ""),
        "gold_action": row.get("gold_action", ""),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="outputs/data_experiment_audits/eval_duplicate_check_2026-04-23.json")
    parser.add_argument("--train", default=str(DEFAULT_SPLITS["train"]))
    parser.add_argument("--dev-eval", dest="dev_eval", default=str(DEFAULT_SPLITS["dev_eval"]))
    parser.add_argument("--test-eval", dest="test_eval", default=str(DEFAULT_SPLITS["test_eval"]))
    args = parser.parse_args()

    split_files = {
        "train": Path(args.train),
        "dev_eval": Path(args.dev_eval),
        "test_eval": Path(args.test_eval),
    }

    failures: list[str] = []
    warnings: list[str] = []
    split_stats: dict[str, Any] = {}
    split_signatures: dict[str, list[str]] = {}
    split_rows: dict[str, list[dict[str, Any]]] = {}
    split_index_by_signature: dict[str, dict[str, list[int]]] = {}

    for name, rel in split_files.items():
        path = ROOT / rel
        if not path.exists():
            failures.append(f"missing split file: {rel.as_posix()}")
            continue
        rows = load_jsonl(path)
        signatures = [sample_signature(row) for row in rows]
        counts = Counter(signatures)
        duplicates = [sig for sig, count in counts.items() if count > 1]
        by_signature: dict[str, list[int]] = defaultdict(list)
        for idx, sig in enumerate(signatures):
            by_signature[sig].append(idx)
        if duplicates:
            failures.append(f"{name} has {len(duplicates)} duplicate signatures within split")
        split_stats[name] = {
            "rows": len(rows),
            "unique_signatures": len(counts),
            "duplicate_signatures": len(duplicates),
            "duplicate_examples": [
                {
                    "signature": sig,
                    "occurrences": len(by_signature[sig]),
                    "examples": [sample_preview(rows[idx], idx) for idx in by_signature[sig][:3]],
                }
                for sig in duplicates[:10]
            ],
        }
        split_signatures[name] = signatures
        split_rows[name] = rows
        split_index_by_signature[name] = dict(by_signature)

    overlap: dict[str, Any] = {}
    names = list(split_signatures)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            overlap_key = f"{a}__vs__{b}"
            shared = sorted(set(split_signatures[a]) & set(split_signatures[b]))
            overlap[overlap_key] = {
                "shared_signature_count": len(shared),
                "examples": [
                    {
                        "signature": sig,
                        a: sample_preview(
                            split_rows[a][split_index_by_signature[a][sig][0]],
                            split_index_by_signature[a][sig][0],
                        ),
                        b: sample_preview(
                            split_rows[b][split_index_by_signature[b][sig][0]],
                            split_index_by_signature[b][sig][0],
                        ),
                    }
                    for sig in shared[:10]
                ],
            }
            if shared:
                failures.append(f"{a} and {b} share {len(shared)} signatures")

    verdict = "PASS" if not failures else "FAIL"
    report = {
        "verdict": verdict,
        "input_paths": {name: path.as_posix() for name, path in split_files.items()},
        "split_stats": split_stats,
        "overlap": overlap,
        "warnings": warnings,
        "failures": failures,
    }

    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8-sig")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
