"""Heuristic relation classifier for claim-evidence edges.

This module provides:
1. pairwise relation scoring: support / conflict / irrelevant
2. graph construction over claim and evidence lists
3. claim-level score aggregation for the selector

The current version is still rule-first, but it now tracks a separate
`limitation_score` so downstream selection can distinguish:
- strong direct support
- condition-limited support
- true source conflict
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Iterable, List
import re


SUPPORT_CUES = [
    # Chinese
    "可用",
    "可以",
    "推荐",
    "适用",
    "用于",
    "给药",
    "剂量",
    "疗程",
    "建议",
    "监测",
    # English
    "recommended",
    "can be used",
    "may be used",
    "is indicated",
    "effective",
    "safe",
    "appropriate",
    "suitable",
    "beneficial",
    "treatment",
    "therapy",
    "administered",
    "dosage",
    "dose",
]

CONFLICT_CUES = [
    # Chinese
    "禁用",
    "禁止",
    "不推荐",
    "避免",
    "慎用",
    "不可",
    "不应",
    "冲突",
    "停用",
    "暂停",
    "替代",
    "不建议常规",
    "不建议给药",
    # English
    "contraindicated",
    "not recommended",
    "should not",
    "avoid",
    "prohibited",
    "forbidden",
    "discontinue",
    "stop",
    "withdraw",
    "unsafe",
    "harmful",
]

ALLOW_CUES = [
    # Chinese
    "可用",
    "可以使用",
    "可继续",
    "继续使用",
    "可在",
    "可考虑",
    # English
    "can be used",
    "may be used",
    "allowed",
    "permitted",
    "acceptable",
]

STOP_USE_CUES = [
    # Chinese
    "停用",
    "暂停",
    "避免",
    "替代",
    "不建议给药",
    "不建议常规给药",
    "不建议继续",
    "不建议常规使用",
    # English
    "discontinue",
    "stop",
    "avoid",
    "withdraw",
    "not recommended",
]

LIMITATION_CUES = [
    # Chinese
    "资料不足",
    "证据不足",
    "缺少",
    "尚无",
    "未给出",
    "未形成一致",
    "不一致",
    "个体化",
    "谨慎",
    "严格评估",
    "重新评估",
    "风险评估",
    "必要时",
    "如必须",
    "需监测",
    "加强监测",
    "动态监测",
    "保守方案",
    "保守",
    "前提下",
    "轻度",
    "轻至中度",
    "短期继续",
    "明确适应证",
    "评估后",
    "不建议脱离",
    "单独决策",
    "未提供",
    # English - key limitation indicators
    "insufficient",
    "limited",
    "lack of",
    "no data",
    "insufficient data",
    "limited data",
    "limited evidence",
    "insufficient evidence",
    "not established",
    "not well established",
    "unclear",
    "uncertain",
    "caution",
    "with caution",
    "use caution",
    "careful",
    "carefully",
    "monitor",
    "monitoring",
    "close monitoring",
    "careful monitoring",
    "individualize",
    "individualized",
    "case-by-case",
    "consider",
    "may consider",
    "if necessary",
    "only if",
    "unless",
    "except",
    "however",
    "but",
    "although",
    "conditional",
    "conditionally",
    "under certain",
    "in selected",
    "specific conditions",
    "with restrictions",
    "restricted",
    "limited to",
    "only in",
    "only when",
]

RISK_WARNING_CUES = [
    "at risk",
    "risk summary",
    "risk of exposure",
    "adverse event",
    "adverse events",
    "adverse effect",
    "adverse effects",
    "serious adverse event",
    "serious adverse events",
    "potential adverse effects",
]

POSITIVE_RESULT_CUES = [
    "significantly associated",
    "significantly related",
    "significant relationship",
    "significant correlation",
    "significantly correlated",
    "independent predictor",
    "independent predictive factor",
    "independent predictive factors",
    "independently associated",
    "identified as independent predictive factors",
    "could predict",
    "more accurately",
    "predicted more accurately",
    "higher c-index",
    "strongest correlation",
    "better than",
]

NEGATIVE_RESULT_CUES = [
    "no significant difference",
    "no significant differences",
    "did not differ significantly",
    "not related",
    "not associated",
    "no association",
    "no correlation",
    "not useful",
    "poor understanding",
    "less proficient",
    "inaccurate",
    "not accurate",
    "no effect",
    "did not improve",
    "did not influence",
    "remains unknown",
    "poorly defined",
]

DOSAGE_SUPPORT_CUES = [
    "按体重",
    "标准方案",
    "固定剂量",
    "推荐剂量",
    "常规剂量",
    "给药方案",
]

DOSAGE_LIMITATION_CUES = [
    "缺少统一的固定调量比例",
    "缺少统一",
    "固定调量比例",
    "未给出",
    "未形成一致",
    "统一减量方案",
    "明确固定剂量",
    "可能需要调整",
    "个体化调整",
    "保守方案起始",
    "动态调整",
    "减量继续",
]

# Scoped prior: openFDA dosage support rescue cues
# These capture explicit dosage instructions in FDA drug labels
# that the existing heuristic patterns miss.
OPENFDA_DOSAGE_RESCUE_CUES = [
    "dosage and administration",
    "directions",
    "dosing is based",
    "maintenance dose",
    "dose reduction",
    "dose adjustment",
    "recommended dose",
    "recommended dosage",
    "usual dose",
    "initial dose",
    "starting dose",
    "maximum dose",
    "daily dose",
    "total daily dose",
    "once daily",
    "twice daily",
    "every 4 to 6 hours",
    "every 6 to 8 hours",
    "every 12 hours",
    "every 24 hours",
    "once a day",
    "twice a day",
    "three times a day",
    "mg per day",
    "mg daily",
    "mg/kg",
    "per kilogram",
    "tablet",
    "capsule",
    "mg tablet",
    "mg capsule",
    "ml of",
    "dose of",
    "doses of",
]

# Scoped prior: PubMed review-level partial cues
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

CONTRA_SUPPORT_CUES = [
    "禁用",
    "禁忌",
    "停用",
    "暂停",
    "避免",
]

CONTRA_LIMITATION_CUES = [
    "慎用",
    "风险评估",
    "不建议常规给药",
    "不建议常规使用",
    "资料不足",
    "不支持绝对禁用",
    "未给出超越风险评估的统一禁用结论",
]

INTERACTION_CUES = ["相互作用", "联用", "合用", "诱导", "风险"]
MONITORING_CUES = ["监测", "复查", "观察", "复评", "指标", "不良反应"]
MONITORING_GAP_CUES = [
    "未给出特异监测方案",
    "未给出监测方案",
    "无一致的关键监测指标建议",
    "缺乏针对该药的验证",
    "没有直接证据",
    "no direct evidence",
    "no specific monitoring",
    "no validated monitoring",
    "not given",
    "not provided",
]

POPULATION_CUES = {
    "pregnant": ["孕妇", "孕期", "怀孕", "妊娠", "孕晚期", "妊娠晚期", "pregnancy", "pregnant"],
    "pediatric": ["儿童", "小儿"],
    "elderly": ["老人", "老年", "older adult", "older adults", "geriatric", "later life"],
    "lactation": ["哺乳", "哺乳期", "lactation", "breastfeed", "breastfeeding", "breastfed", "breast milk", "nursing mother", "nursing mothers"],
    "renal_impairment": ["肾功能", "肾损害", "肾功能不全", "透析"],
    "hepatic_impairment": ["肝功能", "肝损害", "肝功能不全", "肝酶"],
}


@dataclass
class RelationPrediction:
    claim_id: str
    span_id: str
    label: str
    support_score: float
    conflict_score: float
    limitation_score: float
    irrelevant_score: float
    rationale: str

    def to_dict(self) -> dict:
        return asdict(self)


def _normalize(text: str) -> str:
    text = text or ""
    text = text.strip().lower()
    return re.sub(r"\s+", " ", text)


def _source_type(row: Dict) -> str:
    """Return normalized source marker for both current and legacy splits."""
    return (row.get("source_type") or row.get("source") or "").strip().lower()


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", _normalize(text))


def _lexical_overlap(a: str, b: str) -> float:
    set_a = set(_compact(a))
    set_b = set(_compact(b))
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / max(len(set_a), 1)


def _cue_hit(text: str, cue: str) -> bool:
    text_norm = _normalize(text)
    cue_norm = _normalize(cue)
    if not cue_norm:
        return False

    if re.fullmatch(r"[a-z0-9 _-]+", cue_norm):
        if " " in cue_norm or "-" in cue_norm or "_" in cue_norm:
            return cue_norm in text_norm
        return re.search(rf"(?<![a-z0-9]){re.escape(cue_norm)}(?![a-z0-9])", text_norm) is not None

    return cue_norm in _compact(text_norm)


def _contains_any(text: str, cues: Iterable[str]) -> bool:
    return any(_cue_hit(text, cue) for cue in cues)


def _count_hits(text: str, cues: Iterable[str]) -> int:
    return sum(1 for cue in cues if _cue_hit(text, cue))


def _low_agreement_signal(text: str) -> bool:
    text_norm = _normalize(text)

    for pattern in [
        r"kappa[^0-9]{0,20}([01](?:\.\d+)?)",
        r"κ\s*=\s*([01](?:\.\d+)?)",
        r"icc[^0-9]{0,20}([01](?:\.\d+)?)",
    ]:
        for value in re.findall(pattern, text_norm, flags=re.IGNORECASE):
            try:
                if float(value) < 0.60:
                    return True
            except ValueError:
                continue

    for value in re.findall(r"agreement of\s*([0-9]{1,3}(?:\.\d+)?)\s*%", text_norm, flags=re.IGNORECASE):
        try:
            if float(value) < 70.0:
                return True
        except ValueError:
            continue

    return False


def _non_significant_signal(text: str) -> bool:
    text_norm = _normalize(text)
    return any(
        re.search(pattern, text_norm, flags=re.IGNORECASE)
        for pattern in [
            r"p\s*[>≥]\s*0\.05",
            r"p\s*=\s*0\.(?:0[6-9]|[1-9]\d)",
        ]
    )


def _is_research_like_question(claim: Dict) -> bool:
    intent = claim.get("question_intent", "") or ""
    if intent in {"research_question", "drug_efficacy"}:
        return True

    question_text = _normalize(claim.get("question_text", ""))
    return any(
        _cue_hit(question_text, cue)
        for cue in [
            "associated with",
            "related to",
            "correlate",
            "predict",
            "influence",
            "affect",
            "measure",
            "represent",
            "useful",
            "better job",
            "matter",
            "translate into",
            "extend to",
            "risk factor",
        ]
    )


def _has_dosage_pattern(text: str) -> bool:
    patterns = [
        r"\d+(\.\d+)?\s?(mg|g|ml|μg|ug)",
        r"(每日|每次|每周|每\d+小时)",
        r"(qd|bid|tid|q\d+h)",
        r"(按体重|标准方案|固定剂量|推荐剂量|常规剂量|给药方案)",
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def _population_match(claim: Dict, evidence_text: str) -> bool:
    population = ((claim.get("conditions") or {}).get("population"))
    if not population:
        return True
    cues = POPULATION_CUES.get(population)
    if not cues:
        return True
    return _contains_any(evidence_text, cues)


def score_relation(claim: Dict, evidence: Dict) -> RelationPrediction:
    claim_text = _normalize(claim.get("text", ""))
    evidence_text = _normalize(evidence.get("text", ""))
    overlap = _lexical_overlap(claim_text, evidence_text)
    claim_type = claim.get("claim_type", "")
    research_like_question = _is_research_like_question(claim)

    # More generous base scores - assume evidence is relevant unless proven otherwise
    support_score = 0.50  # Increased from 0.30 - assume support by default
    conflict_score = 0.05
    limitation_score = 0.0
    rationale: List[str] = []
    has_dosage_pattern = False

    # Any lexical overlap boosts support
    if overlap > 0.05:  # Very low threshold
        support_score += 0.10
        rationale.append(f"lexical_overlap={overlap:.2f}")

    population = ((claim.get("conditions") or {}).get("population"))
    if population in POPULATION_CUES:
        if _population_match(claim, evidence_text):
            support_score += 0.10
            rationale.append("population_match")
        else:
            # Don't penalize too much for population mismatch
            support_score -= 0.05
            rationale.append("population_mismatch")

    if _contains_any(evidence_text, SUPPORT_CUES):
        support_score += 0.15
        rationale.append("support_cue")

    if _contains_any(evidence_text, CONFLICT_CUES):
        conflict_score += 0.20
        rationale.append("conflict_cue")
        if overlap > 0.18:
            conflict_score += 0.12
            rationale.append("conflict_overlap")

    if _contains_any(evidence_text, RISK_WARNING_CUES):
        limitation_score += 0.15
        rationale.append("risk_warning")

    limitation_hits = _count_hits(evidence_text, LIMITATION_CUES)
    if limitation_hits:
        limitation_score += min(0.12 * limitation_hits, 0.30)
        rationale.append(f"limitation_hits={limitation_hits}")

    if research_like_question and _contains_any(evidence_text, POSITIVE_RESULT_CUES):
        support_score += 0.25
        rationale.append("positive_result_cue")

    if research_like_question and (
        _contains_any(evidence_text, NEGATIVE_RESULT_CUES)
        or _non_significant_signal(evidence_text)
        or _low_agreement_signal(evidence_text)
    ):
        conflict_score += 0.38
        limitation_score += 0.10
        support_score = min(support_score, 0.42)
        rationale.append("negative_result_signal")

    if claim_type == "indication":
        if _contains_any(evidence_text, ALLOW_CUES):
            support_score += 0.20
            rationale.append("indication_allow")
        if _contains_any(evidence_text, STOP_USE_CUES):
            conflict_score += 0.28
            rationale.append("indication_stop")
        if _contains_any(evidence_text, LIMITATION_CUES):
            limitation_score += 0.20
            rationale.append("indication_limited")
        if _contains_any(evidence_text, ALLOW_CUES) and (
            _contains_any(evidence_text, STOP_USE_CUES) or _contains_any(evidence_text, LIMITATION_CUES)
        ):
            conflict_score += 0.10
            rationale.append("indication_boundary_tension")
        if not _contains_any(evidence_text, ALLOW_CUES) and _contains_any(evidence_text, LIMITATION_CUES):
            support_score = min(support_score, 0.34)
            rationale.append("indication_limit_without_allow_cap")
        if _contains_any(evidence_text, ["未提供", "缺少", "资料不足", "尚无"]) and _contains_any(evidence_text, ALLOW_CUES):
            support_score = min(support_score, 0.34)
            rationale.append("indication_negated_allow_cap")

    if claim_type == "dosage":
        if _has_dosage_pattern(evidence_text):
            has_dosage_pattern = True
            support_score += 0.25
            rationale.append("dosage_pattern")
        if _contains_any(evidence_text, DOSAGE_SUPPORT_CUES):
            has_dosage_pattern = True
            support_score += 0.15
            rationale.append("dosage_support_cue")
        if _contains_any(evidence_text, DOSAGE_LIMITATION_CUES):
            limitation_score += 0.35
            support_score += 0.10
            rationale.append("dosage_limited")
        if not has_dosage_pattern:
            support_score = min(support_score, 0.35)
            rationale.append("dosage_cap_without_pattern")
        if limitation_score >= 0.25:
            conflict_score = min(conflict_score, 0.29)
            rationale.append("dosage_conflict_cap_on_limited_evidence")

        # Scoped prior: openFDA dosage support rescue
        # If evidence contains explicit dosage instructions from FDA labels,
        # boost support_score to at least 0.60 so the selector can certify.
        source_type = _source_type(evidence)
        if source_type == "openfda" and _contains_any(evidence_text, OPENFDA_DOSAGE_RESCUE_CUES):
            support_score = max(support_score, 0.60)
            rationale.append("openfda_dosage_rescue")
            has_dosage_pattern = True

    if claim_type == "contraindication":
        if _contains_any(evidence_text, CONTRA_SUPPORT_CUES):
            support_score += 0.28
            rationale.append("contra_support")
        if _contains_any(evidence_text, CONTRA_LIMITATION_CUES):
            limitation_score += 0.28
            support_score += 0.10
            rationale.append("contra_limited")
        if _contains_any(evidence_text, ALLOW_CUES):
            conflict_score += 0.35
            rationale.append("contra_allow_tension")

    if claim_type == "interaction" and _contains_any(evidence_text, INTERACTION_CUES):
        support_score += 0.25
        rationale.append("interaction_pattern")

    if claim_type == "monitoring" and _contains_any(evidence_text, MONITORING_CUES):
        support_score += 0.20
        rationale.append("monitoring_pattern")
        if _contains_any(evidence_text, MONITORING_GAP_CUES):
            limitation_score += 0.25
            support_score = min(support_score, 0.34)
            rationale.append("monitoring_gap")
        else:
            limitation_score *= 0.60
            rationale.append("monitoring_limitation_discount")

    if claim_type in {"indication", "dosage", "contraindication"} and limitation_score >= 0.25:
        support_score = min(support_score, 0.44)
        rationale.append("limited_support_cap")

    if claim_type == "contraindication" and limitation_score >= 0.25:
        support_score = min(support_score, 0.42)
        rationale.append("contra_limited_cap")

    support_score = min(max(support_score, 0.0), 1.0)
    conflict_score = min(max(conflict_score, 0.0), 1.0)
    limitation_score = min(max(limitation_score, 0.0), 1.0)
    irrelevant_score = max(0.0, 1.0 - max(support_score, conflict_score))

    if conflict_score >= max(support_score + 0.05, 0.35):
        label = "conflict"
    elif support_score >= max(conflict_score + 0.05, 0.40):
        label = "support"
    else:
        label = "irrelevant"

    return RelationPrediction(
        claim_id=claim["claim_id"],
        span_id=evidence["span_id"],
        label=label,
        support_score=round(support_score, 4),
        conflict_score=round(conflict_score, 4),
        limitation_score=round(limitation_score, 4),
        irrelevant_score=round(irrelevant_score, 4),
        rationale=";".join(rationale),
    )


def build_evidence_graph(claims: List[Dict], evidence_pool: List[Dict]) -> List[dict]:
    predictions: List[dict] = []
    for claim in claims:
        for evidence in evidence_pool:
            predictions.append(score_relation(claim, evidence).to_dict())
    return predictions


def aggregate_claim_scores(claims: List[Dict], relations: List[Dict]) -> List[Dict]:
    by_claim = {claim["claim_id"]: [] for claim in claims}
    for rel in relations:
        by_claim.setdefault(rel["claim_id"], []).append(rel)

    outputs: List[Dict] = []
    for claim in claims:
        rels = by_claim.get(claim["claim_id"], [])
        max_support = max((r["support_score"] for r in rels), default=0.0)
        max_conflict = max((r["conflict_score"] for r in rels), default=0.0)
        max_limitation = max((r.get("limitation_score", 0.0) for r in rels), default=0.0)
        support_hits = [r["span_id"] for r in rels if r.get("label") == "support"]
        conflict_hits = [
            r["span_id"]
            for r in rels
            if r.get("label") == "conflict"
            or (
                float(r.get("conflict_score", 0.0)) >= 0.35
                and float(r.get("conflict_score", 0.0)) > float(r.get("support_score", 0.0))
            )
        ]
        limitation_hits = [
            r["span_id"]
            for r in rels
            if float(r.get("limitation_score", 0.0)) >= 0.25
        ]
        miss_score = 1.0 - max_support

        outputs.append(
            {
                "claim_id": claim["claim_id"],
                "text": claim["text"],
                "criticality": claim.get("criticality", "critical"),
                "claim_type": claim.get("claim_type", "unknown"),
                "question_intent": claim.get("question_intent", claim.get("claim_type", "unknown")),
                "has_explicit_question_intent": bool(claim.get("question_intent")),
                "question_text": claim.get("question_text", ""),
                "conditions": claim.get("conditions") or {},
                "support_score": round(max_support, 4),
                "conflict_score": round(max_conflict, 4),
                "limitation_score": round(max_limitation, 4),
                "miss_score": round(miss_score, 4),
                "support_evidence_ids": support_hits,
                "conflict_evidence_ids": conflict_hits,
                "limitation_evidence_ids": limitation_hits,
            }
        )
    return outputs


if __name__ == "__main__":
    claims = [
        {
            "claim_id": "c1",
            "text": "该药在当前问题所述人群中是否可用",
            "criticality": "critical",
            "claim_type": "indication",
            "conditions": {"population": "pregnant"},
        },
        {
            "claim_id": "c2",
            "text": "该药在当前问题所述人群中的剂量或用法是否有充分证据支持",
            "criticality": "critical",
            "claim_type": "dosage",
            "conditions": {"population": "pregnant"},
        },
    ]
    evidence_pool = [
        {
            "span_id": "s1",
            "text": "妊娠期一般可在医生指导下使用，但具体剂量需个体化评估。",
        },
        {
            "span_id": "s2",
            "text": "对青霉素过敏者禁用。",
        },
    ]
    graph = build_evidence_graph(claims, evidence_pool)
    print(graph)
    print(aggregate_claim_scores(claims, graph))
