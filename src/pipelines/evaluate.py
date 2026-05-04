"""Unified evaluation for result JSONL files.

Usage:
    python src/pipelines/evaluate.py results.jsonl output.json
"""

from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.metrics.uccr import summarize_uccr
from src.metrics.pau import summarize_pau
from src.metrics.cda import summarize_cda
from src.metrics.risk_coverage import sweep_risk_coverage


def read_jsonl(path: Path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python src/pipelines/evaluate.py results.jsonl output.json")
        return 1

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    rows = read_jsonl(input_path)
    summary = {
        **summarize_uccr(rows),
        **summarize_pau(rows),
        **summarize_cda(rows),
        "risk_coverage_curve": sweep_risk_coverage(rows),
        "num_samples": len(rows),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
