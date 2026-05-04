"""Verifier-only baseline.

Design goal:
- generate candidate claim answers from retrieved evidence
- apply a simple post-retrieval verification gate
- keep only verifier-approved claims
- no condition-limited action
- no explicit conflict disclosure text contract

This baseline is stronger than vanilla/citation-only, but weaker than the
claim-selective framework because it lacks certificate-constrained generation
and the richer full/partial/conflict action space.
"""

from __future__ import annotations

from typing import Dict, List

from src.claims.templates import decompose_question
from src.graph.relation_classifier import build_evidence_graph, aggregate_claim_scores
from src.retrieval.hybrid import retrieve_top_k


DEFAULT_VERIFIER_CONFIG = {
    "top_k": 5,
    "support_threshold": 0.45,
    "conflict_block": 0.50,
}


def _render_verifier_answer(predicted_claims: List[Dict]) -> str:
    kept = [c for c in predicted_claims if c.get("supported", False)]
    if not kept:
        return "基于当前检索证据，经验证后当前不宜给出明确结论。"

    parts = ["基于当前检索证据，经验证后可保留以下回答："]
    for claim in kept:
        parts.append(f"{claim['text']}。")
    return " ".join(parts).strip()


def run_verifier_only(sample: Dict, config: Dict | None = None) -> Dict:
    cfg = {**DEFAULT_VERIFIER_CONFIG, **(config or {})}

    claims = sample.get("claims") or decompose_question(sample["question"])
    evidence_pool = sample.get("evidence_pool", [])
    retrieved = retrieve_top_k(sample["question"], evidence_pool, top_k=int(cfg["top_k"]))
    relations = build_evidence_graph(claims, retrieved)
    claim_scores = aggregate_claim_scores(claims, relations)

    predicted_claims: List[Dict] = []
    for c in claim_scores:
        verified = (
            c["support_score"] >= cfg["support_threshold"]
            and c["conflict_score"] < cfg["conflict_block"]
        )
        predicted_claims.append(
            {
                "claim_id": c["claim_id"],
                "text": c["text"],
                "criticality": c["criticality"],
                "status": "answered" if verified else "omitted",
                "selected": verified,
                "supported": verified,
                "support_score": c["support_score"],
                "conflict_score": c["conflict_score"],
                "miss_score": c["miss_score"],
                "evidence_ids": c.get("support_evidence_ids", []) if verified else [],
                "note": "" if verified else "verifier 未通过，当前不保留该 claim",
            }
        )

    response = _render_verifier_answer(predicted_claims)
    final_action = "answer" if any(c.get("supported", False) for c in predicted_claims) else "abstain"

    return {
        "retrieved_evidence": retrieved,
        "claims_pred": claims,
        "relations_pred": relations,
        "claim_scores_pred": claim_scores,
        "final_action_pred": final_action,
        "predicted_claims": predicted_claims,
        "response_pred": response,
    }

