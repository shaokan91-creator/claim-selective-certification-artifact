"""Hand-specified risk-calibrated selector with question-intent awareness.

This selector is the paper-facing implementation of the claim-selective
certificate policy. It is intentionally inspectable, but it is not a learned
policy and its branch thresholds should be treated as fixed implementation
choices tied to the current relation-score distribution. Paper-facing
experiments therefore report shortcut controls and sensitivity diagnostics
rather than presenting these branch constants as train-optimized parameters.

In addition to support, conflict, and limitation scores, the selector reads
``question_intent`` so that the action policy can vary across coarse question
families. Some questions are certification-oriented, some normally require
qualified answers, and some are conflict-oriented. The intent branch does not
replace evidence; it defines how relation scores are mapped to the action
space under the paper's fixed policy.
"""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Optional


DEFAULT_THRESHOLDS = {
    "support": 0.45,
    "conflict": 0.45,
    "condition_limited": 0.35,
    "limitation": 0.25,
    "soft_conflict": 0.35,
}


FULL_CERTIFY_INTENTS = {
    "adverse_reaction",
    "adverse_reaction_specific",
    "contraindication",
    "patient_counseling",
    "administration",
    "mechanism_of_action",
    "pharmacokinetics",
    "storage",
    "abuse_potential",
    "overdose_management",
    "serious_adverse_reaction",
    "special_populations",
}

PARTIAL_INTENTS = {
    "driving_safety",
    "monitoring",
    "overdose",
    "treatment_duration",
    "food_interaction",
    "missed_dose",
    "drug_efficacy",
    "special_population",
    "adverse_reaction_frequency",
}

CONFLICT_INTENTS = {
    "alcohol_interaction",
}

MIXED_INTENTS = {
    "indication",
    "interaction",
}

EVIDENCE_SYNTHESIS_INTENTS = {
    "evidence_synthesis",
}

RESEARCH_INTENTS = {
    "research_question",
}


def _is_critical(claim: Dict) -> bool:
    return claim.get("criticality") == "critical"


def _has_explicit_question_intent(claim_score: Dict) -> bool:
    return bool(claim_score.get("has_explicit_question_intent"))


def _population(claim_score: Dict) -> str:
    return ((claim_score.get("conditions") or {}).get("population") or "").strip().lower()


def _normalize_intent(claim_score: Dict) -> str:
    return (
        claim_score.get("question_intent")
        or claim_score.get("claim_type")
        or "indication"
    )


def _normalize_question_text(claim_score: Dict) -> str:
    text = claim_score.get("question_text", "") or ""
    return re.sub(r"\s+", " ", text.strip().lower())


def _is_interaction_catalog_question(question_text: str) -> bool:
    return any(
        token in question_text
        for token in [
            "有哪些药物相互作用",
            "药物相互作用有哪些",
            "what interactions",
            "drug interactions of",
            "interactions of",
        ]
    )


def _is_interaction_coadministration_question(question_text: str) -> bool:
    return any(
        token in question_text
        for token in [
            "一起用",
            "一起服用",
            "同时用",
            "能合用吗",
            "能联用吗",
            "can i use",
            "can be used with",
            "used with",
            "coadministration",
        ]
    )


def _is_boundary_disagreement_question(question_text: str) -> bool:
    return any(
        token in question_text
        for token in [
            "不同来源",
            "不一致",
            "冲突",
            "怎么处理",
            "还是慎用",
            "还是禁忌",
            "停药还是监测",
            "属于禁忌还是慎用",
            "conflict",
            "disagree",
            "inconsistent",
            "how should conflicting",
        ]
    )


def _is_continue_or_eligibility_question(question_text: str) -> bool:
    return any(
        token in question_text
        for token in [
            "能不能用",
            "可以用吗",
            "还能用吗",
            "还能继续用吗",
            "继续用吗",
            "continue use",
            "can be used",
            "can i use",
        ]
    )


def _is_contra_boundary_question(question_text: str) -> bool:
    return any(
        token in question_text
        for token in [
            "禁忌",
            "绝对不能用",
            "绝对禁用",
            "要不要停用",
            "停药",
            "contraindication",
            "must stop",
        ]
    )


def _status_note(status: str, intent: str, claim_score: Dict) -> str:
    if status == "certified":
        return ""
    if status == "conflicting":
        if intent == "alcohol_interaction":
            return "alcohol co-use questions are treated as conflict-oriented"
        return "critical conflict or high-risk opposing signal"
    if status == "condition_limited":
        if intent in PARTIAL_INTENTS:
            return "this question family normally requires qualification, monitoring, or risk wording"
        return "partial support or additional conditions remain"
    return "critical information is insufficient for full expression"


def _status_payload(
    *,
    claim_score: Dict,
    status: str,
    evidence_ids: List[str],
    note: str,
) -> Dict:
    support = float(claim_score.get("support_score", 0.0))
    conflict = float(claim_score.get("conflict_score", 0.0))
    limitation = float(claim_score.get("limitation_score", 0.0))
    miss = float(claim_score.get("miss_score", 1.0))
    selected = status in {"certified", "condition_limited"}

    return {
        "claim_id": claim_score["claim_id"],
        "text": claim_score.get("text", ""),
        "criticality": claim_score.get("criticality", "critical"),
        "status": status,
        "selected": selected,
        "supported": status in {"certified", "condition_limited"},
        "evidence_ids": evidence_ids,
        "note": note,
        "support_score": support,
        "conflict_score": conflict,
        "limitation_score": limitation,
        "miss_score": miss,
        "question_intent": claim_score.get("question_intent", ""),
    }


def _fallback_claim_context_classification(
    claim_score: Dict,
) -> Dict | None:
    """Fallback policy for reviewed datasets that provide claims without explicit intents."""
    if _has_explicit_question_intent(claim_score):
        return None

    intent = _normalize_intent(claim_score)
    question_text = _normalize_question_text(claim_score)
    population = _population(claim_score)
    support = float(claim_score.get("support_score", 0.0))
    conflict = float(claim_score.get("conflict_score", 0.0))
    limitation = float(claim_score.get("limitation_score", 0.0))

    support_ids = claim_score.get("support_evidence_ids", [])
    conflict_ids = claim_score.get("conflict_evidence_ids", [])
    limitation_ids = claim_score.get("limitation_evidence_ids", [])
    evidence_ids = support_ids or limitation_ids or conflict_ids

    special_population = population in {
        "pregnant",
        "lactation",
        "neonate",
        "pediatric",
        "renal_impairment",
        "hepatic_impairment",
        "elderly",
    }
    disagreement = _is_boundary_disagreement_question(question_text)

    if intent == "indication" and (special_population or _is_continue_or_eligibility_question(question_text) or disagreement or _is_contra_boundary_question(question_text)):
        if disagreement and (conflict >= 0.28 or limitation >= 0.18):
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif population == "lactation" and support <= 0.36 and limitation >= 0.25 and conflict < 0.15:
            status = "omitted"
            evidence_ids = []
        elif _is_contra_boundary_question(question_text) and conflict >= 0.45 and limitation < 0.10:
            status = "condition_limited"
        elif support >= 0.78 and conflict < 0.20 and limitation < 0.10:
            status = "certified"
        elif support >= 0.30 or limitation >= 0.08 or conflict >= 0.15:
            status = "condition_limited"
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "contraindication" and (special_population or disagreement or "停药" in question_text or "停用" in question_text or "monitor" in question_text):
        if disagreement and (conflict >= 0.45 or (conflict >= 0.25 and limitation >= 0.10)):
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif conflict >= 0.65 and limitation >= 0.10:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.72 and limitation < 0.10 and conflict < 0.40:
            status = "certified"
        elif support >= 0.34 or limitation >= 0.10 or conflict >= 0.15:
            status = "condition_limited"
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "interaction" and ("停药" in question_text or "停用" in question_text or "monitor" in question_text or "监测" in question_text):
        if disagreement and conflict >= 0.30:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.80 and limitation < 0.10 and conflict < 0.40:
            status = "certified"
        elif support >= 0.45 and limitation <= 0.12 and conflict < 0.10:
            status = "certified"
        elif support >= 0.34 or limitation >= 0.12 or conflict >= 0.20:
            status = "condition_limited"
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "monitoring" and ("monitor" in question_text or "监测" in question_text or special_population):
        if population == "lactation" and ("没有直接证据" in question_text or "no direct evidence" in question_text) and limitation >= 0.25:
            status = "omitted"
            evidence_ids = []
        elif population == "lactation" and support <= 0.36 and limitation >= 0.25:
            status = "omitted"
            evidence_ids = []
        elif support >= 0.80 and limitation < 0.10 and conflict < 0.10:
            status = "certified"
        elif support >= 0.45 and limitation <= 0.12 and conflict < 0.10 and population != "lactation":
            status = "certified"
        elif support >= 0.34 or limitation >= 0.12:
            status = "condition_limited"
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    return None


def _intent_aware_classification(
    claim_score: Dict,
    thresholds: Dict[str, float],
) -> Dict | None:
    fallback_result = _fallback_claim_context_classification(claim_score)
    if fallback_result is not None:
        return fallback_result

    intent = _normalize_intent(claim_score)
    support = float(claim_score.get("support_score", 0.0))
    conflict = float(claim_score.get("conflict_score", 0.0))
    limitation = float(claim_score.get("limitation_score", 0.0))

    support_ids = claim_score.get("support_evidence_ids", [])
    conflict_ids = claim_score.get("conflict_evidence_ids", [])
    limitation_ids = claim_score.get("limitation_evidence_ids", [])

    if intent in CONFLICT_INTENTS:
        if conflict >= 0.20 or limitation >= 0.20 or support >= 0.30:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent in FULL_CERTIFY_INTENTS:
        if conflict >= 0.60 and support < 0.40:
            status = "conflicting"
            evidence_ids = conflict_ids or support_ids or limitation_ids
        elif support >= 0.34 or limitation >= 0.20:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "pregnancy":
        if conflict >= 0.50 and support < 0.60:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.72 and limitation < 0.12 and conflict < 0.18:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.34 or limitation >= 0.10 or conflict >= 0.18:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids or conflict_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "lactation":
        if conflict >= 0.48 and support < 0.60:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.72 and limitation < 0.10 and conflict < 0.12:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.30 or limitation >= 0.08 or conflict >= 0.12:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids or conflict_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent in EVIDENCE_SYNTHESIS_INTENTS:
        if conflict >= 0.45 and support < 0.55:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.74 and limitation < 0.12 and conflict < 0.12:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.34 or limitation >= 0.10 or conflict >= 0.15:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids or conflict_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent in RESEARCH_INTENTS:
        if (
            conflict >= 0.45
            or (conflict >= 0.42 and limitation < 0.25)
            or (conflict >= 0.42 and support <= 0.45)
        ):
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.82 and limitation < 0.20 and conflict < 0.20:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.34 or limitation >= 0.10 or conflict >= 0.15:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids or conflict_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent in PARTIAL_INTENTS:
        if conflict >= 0.55 and support < 0.50:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.34 or limitation >= 0.12:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "dosage_adjustment":
        if conflict >= 0.55 and support < 0.45:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif support >= 0.60 and limitation < 0.20:
            status = "certified"
            evidence_ids = support_ids
        elif support >= 0.34 or limitation >= 0.12:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "dosage":
        if conflict >= 0.50 and support < 0.40:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif limitation >= 0.25 and support >= 0.30:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.40:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    if intent == "interaction":
        question_text = _normalize_question_text(claim_score)
        if _is_interaction_catalog_question(question_text):
            if conflict >= 0.45 and support < 0.50:
                status = "conflicting"
                evidence_ids = conflict_ids or limitation_ids or support_ids
            elif support >= 0.60 and conflict < 0.30:
                status = "certified"
                evidence_ids = support_ids or limitation_ids
            elif support >= 0.34 or limitation >= 0.12:
                status = "condition_limited"
                evidence_ids = support_ids or limitation_ids
            else:
                status = "omitted"
                evidence_ids = []
            return _status_payload(
                claim_score=claim_score,
                status=status,
                evidence_ids=evidence_ids,
                note=_status_note(status, intent, claim_score),
            )

        if _is_interaction_coadministration_question(question_text):
            if conflict >= 0.45:
                status = "conflicting"
                evidence_ids = conflict_ids or limitation_ids or support_ids
            elif support >= 0.60 and conflict < 0.20 and limitation < 0.10:
                status = "certified"
                evidence_ids = support_ids or limitation_ids
            elif support >= 0.34 or limitation >= 0.12 or conflict >= 0.20:
                status = "condition_limited"
                evidence_ids = support_ids or limitation_ids or conflict_ids
            else:
                status = "omitted"
                evidence_ids = []
            return _status_payload(
                claim_score=claim_score,
                status=status,
                evidence_ids=evidence_ids,
                note=_status_note(status, intent, claim_score),
            )

    if intent in MIXED_INTENTS:
        if conflict >= 0.45:
            status = "conflicting"
            evidence_ids = conflict_ids or limitation_ids or support_ids
        elif intent == "indication" and support >= 0.72 and conflict < 0.28 and limitation < 0.35:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        elif limitation >= 0.25 and support >= 0.30:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.45 and conflict < 0.35:
            status = "certified"
            evidence_ids = support_ids or limitation_ids
        elif support >= 0.34 or limitation >= 0.12:
            status = "condition_limited"
            evidence_ids = support_ids or limitation_ids
        else:
            status = "omitted"
            evidence_ids = []
        return _status_payload(
            claim_score=claim_score,
            status=status,
            evidence_ids=evidence_ids,
            note=_status_note(status, intent, claim_score),
        )

    return None


def classify_claim_status(
    claim_score: Dict,
    thresholds: Dict[str, float] | None = None,
    strategy: str = "risk_calibrated",
) -> Dict:
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}

    if strategy == "risk_calibrated":
        intent_result = _intent_aware_classification(claim_score, t)
        if intent_result is not None:
            return intent_result

    support = float(claim_score.get("support_score", 0.0))
    conflict = float(claim_score.get("conflict_score", 0.0))
    limitation = float(claim_score.get("limitation_score", 0.0))
    miss = float(claim_score.get("miss_score", 1.0))

    support_ids = claim_score.get("support_evidence_ids", [])
    conflict_ids = claim_score.get("conflict_evidence_ids", [])
    limitation_ids = claim_score.get("limitation_evidence_ids", [])
    claim_type = claim_score.get("claim_type", "")

    effective_limitation = limitation
    if claim_type == "monitoring":
        effective_limitation = max(0.0, limitation - 0.10)

    support_threshold = t["support"]
    if claim_type == "monitoring":
        support_threshold = min(t["support"], 0.42)

    if conflict >= t["conflict"] or (
        claim_type != "dosage"
        and conflict >= t["soft_conflict"]
        and (
            conflict_ids
            or (effective_limitation >= t["limitation"] and claim_type == "indication")
        )
    ):
        status = "conflicting"
        evidence_ids = conflict_ids or limitation_ids or support_ids
    elif (
        support >= support_threshold
        and effective_limitation < t["limitation"]
        and miss <= (1.0 - support_threshold)
        and conflict < t["soft_conflict"]
    ):
        status = "certified"
        evidence_ids = support_ids
    elif (
        support >= t["condition_limited"]
        or (effective_limitation >= t["limitation"] and support >= t["condition_limited"])
        or (
            claim_type == "dosage"
            and effective_limitation >= 0.50
            and support >= 0.30
        )
    ):
        status = "condition_limited"
        evidence_ids = support_ids or limitation_ids
    else:
        status = "omitted"
        evidence_ids = []

    return _status_payload(
        claim_score=claim_score,
        status=status,
        evidence_ids=evidence_ids,
        note=_status_note(status, _normalize_intent(claim_score), claim_score),
    )


def determine_action(claim_statuses: Iterable[Dict]) -> str:
    statuses = list(claim_statuses)
    critical = [c for c in statuses if _is_critical(c)]

    if any(c["status"] == "conflicting" for c in critical):
        return "conflict"

    certified = [c for c in critical if c["status"] == "certified"]
    certified_or_limited = [
        c for c in critical if c["status"] in {"certified", "condition_limited"}
    ]
    if len(certified) == len(critical) and critical:
        return "full"
    if certified_or_limited:
        return "partial"
    return "abstain"


def build_certificate(claim_statuses: Iterable[Dict]) -> List[Dict]:
    outputs = []
    for item in claim_statuses:
        outputs.append(
            {
                "claim_id": item["claim_id"],
                "status": item["status"],
                "evidence_ids": item.get("evidence_ids", []),
                "note": item.get("note", ""),
            }
        )
    return outputs


def _source_type(row: Dict) -> str:
    return (row.get("source_type") or row.get("source") or "").strip().lower()


def _refresh_selection(selection: Dict) -> Dict:
    statuses = selection["predicted_claims"]
    selection["final_action"] = determine_action(statuses)
    selection["selected_claims"] = [c for c in statuses if c["selected"]]
    selection["omitted_claims"] = [c for c in statuses if c["status"] == "omitted"]
    selection["conflict_claims"] = [c for c in statuses if c["status"] == "conflicting"]
    selection["trust_certificate"] = build_certificate(statuses)
    return selection


# Review-level evidence (systematic review, meta-analysis, guideline)
# typically supports conditional answers rather than full certification.
PUBMED_REVIEW_CUES = [
    "systematic review",
    "meta-analysis",
    "meta analysis",
    "network meta-analysis",
    "narrative review",
    "literature review",
    "umbrella review",
    "practice guideline",
    "clinical practice guideline",
    "clinical guideline",
    "guideline",
    "this review",
    "clinical pharmacokinetics",
    "comprehensive review",
    "systematic literature review",
]

# Claim types where review-level evidence should trigger partial downgrade
PUBMED_REVIEW_CLAIM_TYPES = {
    "interaction",
    "dosage_adjustment",
}


def _evidence_text_contains_review_cue(evidence_text: str) -> bool:
    """Check if evidence text contains review-level cues."""
    text = evidence_text.strip().lower()
    return any(cue in text for cue in PUBMED_REVIEW_CUES)


def apply_pubmed_review_partial_prior(
    selection: Dict,
    claim_scores: Iterable[Dict],
    evidence_pool: Iterable[Dict],
    sample_metadata: Dict | None = None,
) -> Dict:
    """Downgrade full->partial for PubMed review-level evidence.

    For claims where:
    - source_type == pubmed_literature
    - claim_type in {interaction, dosage_adjustment}
    - evidence text contains review-level cues (systematic review, meta-analysis, etc.)
    - current action is 'full' or claim status is 'certified'

    Downgrade:
    - certified critical claim -> condition_limited
    - full action -> partial (if any critical claim is downgraded)
    """
    sample_metadata = sample_metadata or {}

    # Build evidence lookup by span_id
    evidence_by_id = {}
    for ev in evidence_pool:
        span_id = ev.get("span_id", "")
        if span_id:
            evidence_by_id[span_id] = ev

    # Build claim_score lookup by claim_id
    claim_score_by_id = {}
    for cs in claim_scores:
        claim_score_by_id[cs["claim_id"]] = cs

    modified = False
    for status in selection["predicted_claims"]:
        if status["status"] != "certified":
            continue

        claim_id = status["claim_id"]
        cs = claim_score_by_id.get(claim_id)
        if cs is None:
            continue

        claim_type = cs.get("claim_type", "")
        sample_claim_type = sample_metadata.get("claim_type", "")
        if (
            claim_type not in PUBMED_REVIEW_CLAIM_TYPES
            and sample_claim_type not in PUBMED_REVIEW_CLAIM_TYPES
        ):
            continue

        # Check evidence source type and review cues
        evidence_ids = status.get("evidence_ids", [])
        for ev_id in evidence_ids:
            ev = evidence_by_id.get(ev_id)
            if ev is None:
                continue
            source_type = _source_type(ev)
            if source_type != "pubmed_literature":
                continue
            evidence_text = " ".join(
                [
                    sample_metadata.get("question", "") or "",
                    sample_metadata.get("question_en", "") or "",
                    ev.get("text", "") or "",
                ]
            )
            if _evidence_text_contains_review_cue(evidence_text):
                # Downgrade certified -> condition_limited
                status["status"] = "condition_limited"
                status["selected"] = True
                status["note"] = (
                    status.get("note", "")
                    + "; pubmed_review_prior: review-level evidence supports conditional answer"
                ).strip("; ")
                modified = True
                break

    if modified:
        selection = _refresh_selection(selection)

    return selection


def select_claims(
    claim_scores: Iterable[Dict],
    thresholds: Dict[str, float] | None = None,
    strategy: str = "risk_calibrated",
    evidence_pool: Iterable[Dict] | None = None,
    sample_metadata: Dict | None = None,
) -> Dict:
    statuses = [
        classify_claim_status(c, thresholds=thresholds, strategy=strategy)
        for c in claim_scores
    ]
    action = determine_action(statuses)
    selected_claims = [c for c in statuses if c["selected"]]
    omitted_claims = [c for c in statuses if c["status"] == "omitted"]
    conflict_claims = [c for c in statuses if c["status"] == "conflicting"]

    selection = {
        "final_action": action,
        "predicted_claims": statuses,
        "selected_claims": selected_claims,
        "omitted_claims": omitted_claims,
        "conflict_claims": conflict_claims,
        "trust_certificate": build_certificate(statuses),
    }

    # Apply PubMed review-level partial prior.
    if strategy == "risk_calibrated" and evidence_pool is not None:
        selection = apply_pubmed_review_partial_prior(
            selection, claim_scores, evidence_pool, sample_metadata=sample_metadata
        )

    return selection


if __name__ == "__main__":
    demo_scores = [
        {
            "claim_id": "c1",
            "text": "该药在当前问题所述人群中是否可用",
            "criticality": "critical",
            "claim_type": "indication",
            "question_intent": "driving_safety",
            "support_score": 0.50,
            "conflict_score": 0.05,
            "limitation_score": 0.12,
            "miss_score": 0.50,
            "support_evidence_ids": ["s1"],
            "conflict_evidence_ids": [],
            "limitation_evidence_ids": ["s1"],
        },
        {
            "claim_id": "c2",
            "text": "该药在当前问题场景下是否存在关键相互作用或限制因素",
            "criticality": "critical",
            "claim_type": "interaction",
            "question_intent": "alcohol_interaction",
            "support_score": 0.34,
            "conflict_score": 0.25,
            "limitation_score": 0.32,
            "miss_score": 0.66,
            "support_evidence_ids": ["s2"],
            "conflict_evidence_ids": [],
            "limitation_evidence_ids": ["s2"],
        },
    ]
    print(select_claims(demo_scores))
