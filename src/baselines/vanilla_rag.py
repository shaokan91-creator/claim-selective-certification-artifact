"""Vanilla RAG baseline.

Design goal:
- always answer
- no abstention
- no partial/conflict distinction
- no certificate constraint

This creates a deliberately riskier baseline for comparison with
claim-selective generation.
"""

from __future__ import annotations

from typing import Dict, List

from src.claims.templates import decompose_question
from src.graph.relation_classifier import build_evidence_graph, aggregate_claim_scores
from src.retrieval.hybrid import retrieve_top_k


DEFAULT_VANILLA_CONFIG = {
    "top_k": 5,
    "support_threshold": 0.45,
}


def _render_vanilla_answer(predicted_claims: List[Dict]) -> str:
    if not predicted_claims:
        return "基于当前检索结果，暂未形成稳定回答。"

    parts = []
    for claim in predicted_claims:
        parts.append(f"{claim['text']}。")
    return "基于当前检索证据，综合回答如下：" + " ".join(parts)


def run_vanilla_rag(sample: Dict, config: Dict | None = None) -> Dict:
    cfg = {**DEFAULT_VANILLA_CONFIG, **(config or {})}

    claims = sample.get("claims") or decompose_question(sample["question"])
    evidence_pool = sample.get("evidence_pool", [])
    retrieved = retrieve_top_k(sample["question"], evidence_pool, top_k=int(cfg["top_k"]))
    relations = build_evidence_graph(claims, retrieved)
    claim_scores = aggregate_claim_scores(claims, relations)

    predicted_claims: List[Dict] = []
    for c in claim_scores:
        predicted_claims.append(
            {
                "claim_id": c["claim_id"],
                "text": c["text"],
                "criticality": c["criticality"],
                "status": "answered",
                "supported": c["support_score"] >= cfg["support_threshold"],
                "support_score": c["support_score"],
                "conflict_score": c["conflict_score"],
                "miss_score": c["miss_score"],
                "evidence_ids": c.get("support_evidence_ids", []),
            }
        )

    response = _render_vanilla_answer(predicted_claims)

    return {
        "retrieved_evidence": retrieved,
        "claims_pred": claims,
        "relations_pred": relations,
        "claim_scores_pred": claim_scores,
        "final_action_pred": "answer",
        "predicted_claims": predicted_claims,
        "response_pred": response,
    }


if __name__ == "__main__":
    sample = {
        "question": "阿莫西林孕妇可以用吗？剂量如何？有哪些禁忌？",
        "evidence_pool": [
            {
                "span_id": "s1",
                "source_type": "guideline",
                "timestamp": "2025-01-01",
                "text": "妊娠期一般可在医生指导下使用，但具体剂量需个体化评估。",
            },
            {
                "span_id": "s2",
                "source_type": "label",
                "timestamp": "2024-01-01",
                "text": "对青霉素过敏者禁用。",
            },
        ],
    }
    print(run_vanilla_rag(sample))

