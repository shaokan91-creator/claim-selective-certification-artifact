"""Run the MVP claim-selective pipeline over a JSONL file.

Usage:
    python src/pipelines/run_ours.py input.jsonl output.jsonl [thresholds.json]
"""

from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.claims.templates import decompose_question, enrich_existing_claims
from src.graph.relation_classifier import build_evidence_graph, aggregate_claim_scores
from src.selection.selector import select_claims
from src.generation.constrained_generator import generate_response
from src.auditing.auditor import audit_response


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


def run_sample(sample: dict, thresholds: dict | None = None) -> dict:
    if sample.get("claims"):
        claims = enrich_existing_claims(
            sample["claims"],
            sample["question"],
            question_en=sample.get("question_en", ""),
        )
    else:
        claims = decompose_question(
            sample["question"],
            question_en=sample.get("question_en", ""),
        )
    evidence_pool = sample.get("evidence_pool", [])
    relations = build_evidence_graph(claims, evidence_pool)
    claim_scores = aggregate_claim_scores(claims, relations)
    selection = select_claims(
        claim_scores,
        thresholds=thresholds,
        evidence_pool=evidence_pool,
        sample_metadata=sample,
    )
    response = generate_response(selection["final_action"], selection["predicted_claims"])
    audit = audit_response(response, selection["predicted_claims"])

    output = dict(sample)
    output["claims_pred"] = claims
    output["relations_pred"] = relations
    output["claim_scores_pred"] = claim_scores
    output["selector_thresholds_pred"] = thresholds or {}
    output["final_action_pred"] = selection["final_action"]
    output["predicted_claims"] = selection["predicted_claims"]
    output["trust_certificate_pred"] = selection["trust_certificate"]
    output["response_pred"] = response
    output["audit"] = audit
    return output


def load_thresholds(path: Path | None) -> dict | None:
    if path is None:
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    if len(sys.argv) not in {3, 4}:
        print("Usage: python src/pipelines/run_ours.py input.jsonl output.jsonl [thresholds.json]")
        return 1

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])
    thresholds_path = Path(sys.argv[3]) if len(sys.argv) == 4 else None
    thresholds = load_thresholds(thresholds_path)

    rows = [run_sample(sample, thresholds=thresholds) for sample in read_jsonl(input_path)]
    write_jsonl(output_path, rows)
    print(f"processed={len(rows)} output={output_path}")
    if thresholds is not None:
        print(f"thresholds={json.dumps(thresholds, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
