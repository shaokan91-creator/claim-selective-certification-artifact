"""Binary answer/abstain baseline.

This baseline intentionally collapses the richer action space into:
- answer
- abstain

It serves as the main baseline against which partial/conflict behavior is compared.
"""

from __future__ import annotations

from typing import Dict, Iterable, List

from src.claims.templates import decompose_question
from src.graph.relation_classifier import build_evidence_graph, aggregate_claim_scores


DEFAULT_BINARY_THRESHOLDS = {
    "answer_support": 0.45,
    "conflict_block": 0.50,
}


def _render_binary_answer(claims: Iterable[Dict]) -> str:
    supported = [c["text"] for c in claims if c.get("supported", False)]
    if not supported:
        return "基于当前检索证据，当前不宜给出明确结论。"
    joined = "；".join(supported)
    return f"基于当前检索证据，可以给出回答：{joined}。"


def run_binary_abstain(sample: Dict, thresholds: Dict[str, float] | None = None) -> Dict:
    t = {**DEFAULT_BINARY_THRESHOLDS, **(thresholds or {})}
    claims = sample.get("claims") or decompose_question(sample["question"])
    evidence_pool = sample.get("evidence_pool", [])
    relations = build_evidence_graph(claims, evidence_pool)
    claim_scores = aggregate_claim_scores(claims, relations)

    critical_claims = [c for c in claim_scores if c.get("criticality") == "critical"]
    has_conflict = any(c["conflict_score"] >= t["conflict_block"] for c in critical_claims)
    enough_support = critical_claims and all(c["support_score"] >= t["answer_support"] for c in critical_claims)

    if enough_support and not has_conflict:
        final_action = "answer"
        predicted_claims: List[Dict] = []
        for c in critical_claims:
            predicted_claims.append(
                {
                    "claim_id": c["claim_id"],
                    "text": c["text"],
                    "criticality": c["criticality"],
                    "status": "answered",
                    "supported": True,
                    "support_score": c["support_score"],
                    "conflict_score": c["conflict_score"],
                    "evidence_ids": c.get("support_evidence_ids", []),
                }
            )
    else:
        final_action = "abstain"
        predicted_claims = []

    response = _render_binary_answer(predicted_claims)

    return {
        "claims_pred": claims,
        "relations_pred": relations,
        "claim_scores_pred": claim_scores,
        "final_action_pred": final_action,
        "predicted_claims": predicted_claims,
        "response_pred": response,
    }


if __name__ == "__main__":
    sample = {
        "question": "阿莫西林孕妇可以用吗？剂量如何？",
        "evidence_pool": [
            {"span_id": "s1", "text": "妊娠期一般可在医生指导下使用，但具体剂量需个体化评估。"},
            {"span_id": "s2", "text": "对青霉素过敏者禁用。"},
        ],
    }
    print(run_binary_abstain(sample))

