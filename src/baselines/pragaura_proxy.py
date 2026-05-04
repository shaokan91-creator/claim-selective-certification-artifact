"""PragAURA-style proxy baseline.

This is not a full reproduction of PragAURA. It is a paper-facing adaptation
for the current workspace that preserves two core ideas from the original
method family:

1. speech-act / intent-guided retrieval allocation
2. calibrated abstention based on an uncertainty score

The output format remains binary answer / abstain rather than claim-selective
full/partial/conflict behavior. This makes it a stronger external-form
comparison than the plain binary baseline while keeping it distinct from the
paper's main policy layer.
"""

from __future__ import annotations

import re
from typing import Dict, List

from src.claims.templates import decompose_question, enrich_existing_claims
from src.graph.relation_classifier import aggregate_claim_scores, build_evidence_graph


PROFILE_CONFIGS = {
    "factual_safety": {
        "top_k": 6,
        "source_bonus": {
            "openfda": 0.18,
            "fda_faers": 0.08,
            "pubmed_literature": 0.03,
            "pubmed_abstract": 0.01,
        },
        "answer_support": 0.46,
        "conflict_block": 0.38,
        "abstain_uncertainty": 0.54,
    },
    "procedural": {
        "top_k": 7,
        "source_bonus": {
            "openfda": 0.14,
            "fda_faers": 0.05,
            "pubmed_literature": 0.05,
            "pubmed_abstract": 0.02,
        },
        "answer_support": 0.42,
        "conflict_block": 0.42,
        "abstain_uncertainty": 0.58,
    },
    "deliberative": {
        "top_k": 8,
        "source_bonus": {
            "pubmed_literature": 0.14,
            "pubmed_abstract": 0.10,
            "openfda": 0.03,
            "fda_faers": 0.01,
        },
        "answer_support": 0.55,
        "conflict_block": 0.34,
        "abstain_uncertainty": 0.47,
    },
}


# Paper-facing dev-selected operating point.
# We keep the adaptation intentionally lightweight: the current proxy preserves
# act-conditioned retrieval and calibrated abstention, and tunes only the global
# support gate on dev. This keeps the comparison distinct from the paper's
# claim-selective policy layer while avoiding an obviously weak default.
PRAGAURA_PROXY_TUNED_PROFILE_OVERRIDES = {
    profile_name: {"answer_support": 0.34}
    for profile_name in PROFILE_CONFIGS
}


PROCEDURAL_INTENTS = {
    "dosage",
    "dosage_adjustment",
    "administration",
    "monitoring",
    "missed_dose",
    "overdose",
    "overdose_management",
    "treatment_duration",
    "driving_safety",
    "food_interaction",
    "alcohol_interaction",
}

DELIBERATIVE_INTENTS = {
    "evidence_synthesis",
    "research_question",
    "drug_efficacy",
    "mechanism_of_action",
    "pharmacokinetics",
}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", "", (text or "").strip().lower())


def _lexical_score(query: str, text: str) -> float:
    q = set(_normalize(query))
    t = set(_normalize(text))
    if not q or not t:
        return 0.0
    return len(q & t) / len(q)


def _build_claims(sample: Dict) -> List[Dict]:
    claims = sample.get("claims")
    if claims:
        return enrich_existing_claims(
            claims,
            sample.get("question", ""),
            question_en=sample.get("question_en", ""),
        )
    return decompose_question(
        sample.get("question", ""),
        question_en=sample.get("question_en", ""),
    )


def _choose_profile(claims: List[Dict]) -> str:
    intents = {
        claim.get("question_intent") or claim.get("claim_type") or ""
        for claim in claims
    }
    if intents & DELIBERATIVE_INTENTS:
        return "deliberative"
    if intents & PROCEDURAL_INTENTS:
        return "procedural"
    return "factual_safety"


def _resolve_profile(profile_name: str, profile_overrides: Dict | None = None) -> Dict:
    base = dict(PROFILE_CONFIGS[profile_name])
    if not profile_overrides:
        return base
    override = profile_overrides.get(profile_name, {})
    resolved = {**base, **override}
    if "source_bonus" in override:
        resolved["source_bonus"] = {**base["source_bonus"], **override["source_bonus"]}
    return resolved


def _score_evidence_for_profile(
    query: str,
    evidence: Dict,
    profile_name: str,
    profile_overrides: Dict | None = None,
) -> float:
    profile = _resolve_profile(profile_name, profile_overrides)
    lexical = _lexical_score(query, evidence.get("text", ""))
    source_bonus = profile["source_bonus"].get(evidence.get("source", ""), 0.0)
    text = evidence.get("text", "")
    length_bonus = 0.0
    if profile_name == "deliberative" and len(text) >= 320:
        length_bonus = 0.02
    if profile_name == "factual_safety" and any(
        token in text.lower()
        for token in ["contraindicated", "pregnancy", "lactation", "dose", "dosage", "monitor"]
    ):
        length_bonus = 0.015
    return round(float(lexical + source_bonus + length_bonus), 4)


def _retrieve_profiled(
    query: str,
    evidence_pool: List[Dict],
    profile_name: str,
    profile_overrides: Dict | None = None,
) -> List[Dict]:
    profile = _resolve_profile(profile_name, profile_overrides)
    hits = []
    for evidence in evidence_pool:
        score = _score_evidence_for_profile(query, evidence, profile_name, profile_overrides)
        hits.append(dict(evidence) | {"score": score})
    hits.sort(key=lambda row: row["score"], reverse=True)
    return hits[: int(profile["top_k"])]


def _uncertainty(claim_scores: List[Dict]) -> float:
    critical = [c for c in claim_scores if c.get("criticality") == "critical"]
    if not critical:
        return 1.0
    supports = [float(c.get("support_score", 0.0)) for c in critical]
    conflicts = [float(c.get("conflict_score", 0.0)) for c in critical]
    limitations = [float(c.get("limitation_score", 0.0)) for c in critical]
    mean_support = sum(supports) / len(supports)
    min_support = min(supports)
    max_conflict = max(conflicts)
    max_limitation = max(limitations)
    dispersion = max(supports) - min_support
    return float(
        0.40 * (1.0 - mean_support)
        + 0.20 * (1.0 - min_support)
        + 0.20 * max_conflict
        + 0.10 * max_limitation
        + 0.10 * dispersion
    )


def _render_answer(predicted_claims: List[Dict]) -> str:
    kept = [c["text"] for c in predicted_claims if c.get("supported", False)]
    if not kept:
        return "Based on the retrieved evidence, the current question should remain unanswered."
    return "Based on the retrieved evidence, the answer is: " + " ".join(f"{text}." for text in kept)


def run_pragaura_proxy(sample: Dict, profile_overrides: Dict | None = None) -> Dict:
    claims = _build_claims(sample)
    profile_name = _choose_profile(claims)
    profile = _resolve_profile(profile_name, profile_overrides)
    evidence_pool = sample.get("evidence_pool", [])
    retrieved = _retrieve_profiled(
        sample.get("question", ""),
        evidence_pool,
        profile_name,
        profile_overrides,
    )
    relations = build_evidence_graph(claims, retrieved)
    claim_scores = aggregate_claim_scores(claims, relations)

    critical_claims = [c for c in claim_scores if c.get("criticality") == "critical"]
    if not critical_claims:
        final_action = "abstain"
        predicted_claims: List[Dict] = []
    else:
        min_support = min(float(c.get("support_score", 0.0)) for c in critical_claims)
        max_conflict = max(float(c.get("conflict_score", 0.0)) for c in critical_claims)
        uncertainty = _uncertainty(critical_claims)

        answerable = (
            min_support >= float(profile["answer_support"])
            and max_conflict < float(profile["conflict_block"])
            and uncertainty <= float(profile["abstain_uncertainty"])
        )

        if answerable:
            final_action = "answer"
            predicted_claims = []
            for c in critical_claims:
                supported = float(c.get("support_score", 0.0)) >= float(profile["answer_support"])
                predicted_claims.append(
                    {
                        "claim_id": c["claim_id"],
                        "text": c["text"],
                        "criticality": c["criticality"],
                        "status": "answered" if supported else "omitted",
                        "selected": supported,
                        "supported": supported,
                        "support_score": c.get("support_score", 0.0),
                        "conflict_score": c.get("conflict_score", 0.0),
                        "limitation_score": c.get("limitation_score", 0.0),
                        "miss_score": c.get("miss_score", 1.0),
                        "evidence_ids": c.get("support_evidence_ids", []) if supported else [],
                        "note": "" if supported else "pragaura-style proxy abstained on this claim under calibrated uncertainty",
                    }
                )
        else:
            final_action = "abstain"
            predicted_claims = []

    return {
        "retrieved_evidence": retrieved,
        "claims_pred": claims,
        "relations_pred": relations,
        "claim_scores_pred": claim_scores,
        "speech_act_profile": profile_name,
        "profile_config": profile,
        "final_action_pred": final_action,
        "predicted_claims": predicted_claims,
        "response_pred": _render_answer(predicted_claims),
    }
