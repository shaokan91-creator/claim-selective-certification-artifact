"""Run PragAURA-style proxy baseline over a JSONL file."""

from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.auditing.auditor import audit_response
from src.baselines.pragaura_proxy import (
    PRAGAURA_PROXY_TUNED_PROFILE_OVERRIDES,
    run_pragaura_proxy,
)


def read_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_certificate(predicted_claims):
    cert = []
    for c in predicted_claims:
        cert.append(
            {
                "claim_id": c["claim_id"],
                "status": "certified" if c.get("supported", False) else "omitted",
                "evidence_ids": c.get("evidence_ids", []),
                "note": "" if c.get("supported", False) else "pragaura-style proxy omitted the claim under calibrated abstention",
            }
        )
    return cert


def run_sample(sample: dict, profile_overrides: dict | None = None) -> dict:
    pred = run_pragaura_proxy(
        sample,
        profile_overrides=profile_overrides or PRAGAURA_PROXY_TUNED_PROFILE_OVERRIDES,
    )
    audit = audit_response(pred["response_pred"], pred["predicted_claims"])

    output = dict(sample)
    output.update(pred)
    output["trust_certificate_pred"] = build_certificate(pred["predicted_claims"])
    output["audit"] = audit
    output["profile_overrides_source"] = (
        "paper_dev_tuned"
        if (profile_overrides or PRAGAURA_PROXY_TUNED_PROFILE_OVERRIDES)
        == PRAGAURA_PROXY_TUNED_PROFILE_OVERRIDES
        else "custom"
    )
    return output


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python src/pipelines/run_pragaura_proxy_baseline.py input.jsonl output.jsonl")
        return 1

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])
    rows = [run_sample(sample) for sample in read_jsonl(input_path)]
    write_jsonl(output_path, rows)
    print(f"processed={len(rows)} output={output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
