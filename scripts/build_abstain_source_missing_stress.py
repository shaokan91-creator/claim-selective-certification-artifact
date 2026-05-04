"""Build source-missing abstention stress slices.

The primary real-source dev/test splits contain no gold abstain examples.
This script creates a counterfactual stress protocol that preserves each
question and claim skeleton but removes retrieved evidence.  The resulting
gold action is therefore abstain for every item.

This is intentionally a stress/smoke check, not a replacement for primary
real-source evaluation or expert-labeled abstention data.
"""

from __future__ import annotations

import argparse
import json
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


def omitted_certificate(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cert = []
    for idx, claim in enumerate(claims, start=1):
        claim_id = claim.get("claim_id") or f"c{idx}"
        cert.append(
            {
                "claim_id": claim_id,
                "text": claim.get("text", ""),
                "claim_type": claim.get("claim_type", "unknown"),
                "criticality": claim.get("criticality", "critical"),
                "status": "omitted",
                "evidence_ids": [],
                "note": "source-missing stress: no retrieved evidence available",
            }
        )
    return cert


def convert_row(row: dict[str, Any], split_name: str, index: int) -> dict[str, Any]:
    claims = row.get("claims") or row.get("gold_claims") or []
    gold_claims = omitted_certificate(claims)

    out = dict(row)
    out["question_id"] = out.get("question_id") or f"source_missing_{split_name}_{index:04d}"
    out["original_gold_action"] = row.get("gold_action")
    out["original_source_type"] = row.get("source_type")
    out["original_source_url"] = row.get("source_url", "")
    out["source_type"] = "source_missing_counterfactual"
    out["source_url"] = ""
    out["evidence_text"] = ""
    out["evidence_pool"] = []
    out["gold_action"] = "abstain"
    out["weak_label"] = "abstain"
    out["gold_claims"] = gold_claims
    out["trust_certificate"] = [
        {
            "claim_id": item["claim_id"],
            "status": "omitted",
            "evidence_ids": [],
            "note": item["note"],
        }
        for item in gold_claims
    ]
    out["stress_protocol"] = "source_missing_counterfactual_v1"
    out["stress_note"] = (
        "Question and claim skeleton preserved from the primary split; "
        "retrieved evidence removed to evaluate abstention under source-missing retrieval."
    )
    return out


def build_split(input_path: Path, output_path: Path, split_name: str) -> dict[str, Any]:
    rows = load_jsonl(input_path)
    converted = [convert_row(row, split_name=split_name, index=i) for i, row in enumerate(rows)]
    write_jsonl(output_path, converted)
    return {
        "input": str(input_path.relative_to(ROOT)),
        "output": str(output_path.relative_to(ROOT)),
        "rows": len(converted),
        "gold_actions": dict(Counter(row["gold_action"] for row in converted)),
        "original_gold_actions": dict(Counter(row.get("original_gold_action", "UNKNOWN") for row in converted)),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split-dir", default="data/splits/primary_real_source")
    parser.add_argument("--output-dir", default="data/stress_sets/abstain_source_missing")
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "protocol": "source_missing_counterfactual_v1",
        "purpose": (
            "Stress/smoke check for the abstain action when no retrieved evidence is available. "
            "Not a replacement for expert-labeled abstention evaluation."
        ),
        "source_split_dir": args.split_dir,
        "splits": {},
    }

    manifest["splits"]["dev_eval"] = build_split(
        split_dir / "dev_eval.jsonl",
        output_dir / "dev_eval.jsonl",
        "dev_eval",
    )
    manifest["splits"]["test_eval"] = build_split(
        split_dir / "test_eval.jsonl",
        output_dir / "test_eval.jsonl",
        "test_eval",
    )

    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
