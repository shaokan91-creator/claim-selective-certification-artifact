"""Citation-only baseline.

Design goal:
- retrieve evidence
- answer in a citation-flavored format
- no claim selection
- no certificate constraint
- no explicit conflict-aware action space

This baseline exists to test whether surface-level citations alone are enough
to control unsupported critical claims in high-risk QA.
"""

from __future__ import annotations

from typing import Dict, List

from src.claims.templates import decompose_question
from src.graph.relation_classifier import build_evidence_graph, aggregate_claim_scores
from src.retrieval.hybrid import retrieve_top_k


DEFAULT_CITATION_CONFIG = {
    "top_k": 5,
    "support_threshold": 0.45,
}


def _render_citation_answer(predicted_claims: List[Dict]) -> str:
    if not predicted_claims:
        return "基于当前检索结果，暂未形成稳定回答。"

    parts = ["基于当前检索证据，给出带引用回答如下："]
    for claim in predicted_claims:
        evidence_ids = claim.get("evidence_ids", [])
        cite = f" [cite:{','.join(evidence_ids[:2])}]" if evidence_ids else ""
        parts.append(f"{claim['text']}。{cite}".strip())
    return " ".join(parts).strip()


def run_citation_only(sample: Dict, config: Dict | None = None) -> Dict:
    cfg = {**DEFAULT_CITATION_CONFIG, **(config or {})}

    claims = sample.get("claims") or decompose_question(sample["question"])
    evidence_pool = sample.get("evidence_pool", [])
    retrieved = retrieve_top_k(sample["question"], evidence_pool, top_k=int(cfg["top_k"]))
    relations = build_evidence_graph(claims, retrieved)
    claim_scores = aggregate_claim_scores(claims, relations)

    predicted_claims: List[Dict] = []
    for c in claim_scores:
        supported = c["support_score"] >= cfg["support_threshold"]
        predicted_claims.append(
            {
                "claim_id": c["claim_id"],
                "text": c["text"],
                "criticality": c["criticality"],
                "status": "answered",
                "supported": supported,
                "support_score": c["support_score"],
                "conflict_score": c["conflict_score"],
                "miss_score": c["miss_score"],
                "evidence_ids": c.get("support_evidence_ids", []),
            }
        )

    response = _render_citation_answer(predicted_claims)

    return {
        "retrieved_evidence": retrieved,
        "claims_pred": claims,
        "relations_pred": relations,
        "claim_scores_pred": claim_scores,
        "final_action_pred": "answer",
        "predicted_claims": predicted_claims,
        "response_pred": response,
    }

