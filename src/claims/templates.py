"""Rule-first question decomposition for claim-selective RAG.

设计目标：
1. 保持输出结构稳定，只生成少量高层 claim skeleton；
2. 新增 `question_intent`，让下游 relation / selector 能感知问题意图；
3. 不直接使用数据集内的 root `claim_type`，而是仅根据问题文本做启发式推断。
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
import re


QUESTION_INTENT_PATTERNS = [
    ("mechanism_of_action", [
        "mechanism of action",
        "作用机制",
        "作用机理",
    ]),
    ("pharmacokinetics", [
        "pharmacokinetic",
        "pharmacokinetics",
        "药代动力学",
        "药动学",
    ]),
    ("abuse_potential", [
        "abuse",
        "addict",
        "成瘾",
        "滥用",
    ]),
    ("storage", [
        "storage",
        "store",
        "储存",
        "保存",
    ]),
    ("driving_safety", [
        "drive",
        "driving",
        "开车",
        "驾驶",
    ]),
    ("alcohol_interaction", [
        "alcohol interaction",
        "with alcohol",
        "drink alcohol",
        "drinking alcohol",
        "喝酒",
        "饮酒",
        "酒精",
    ]),
    ("food_interaction", [
        "food",
        "grapefruit",
        "饮食",
        "食物",
        "葡萄柚",
    ]),
    ("missed_dose", [
        "missed dose",
        "miss a dose",
        "漏服",
    ]),
    ("monitoring", [
        "monitor",
        "monitoring",
        "监测",
        "哪些指标",
        "参数",
    ]),
    ("overdose_management", [
        "what to do if",
        "what should be done if",
        "过量怎么办",
    ]),
    ("overdose", [
        "overdose",
        "过量",
    ]),
    ("treatment_duration", [
        "how long",
        "duration",
        "多久",
        "多长时间",
    ]),
    ("adverse_reaction_frequency", [
        "frequency",
        "incidence",
        "发生率",
    ]),
    ("adverse_reaction_specific", [
        "most common adverse",
        "specific adverse",
        "最常见的不良反应",
    ]),
    ("adverse_reaction", [
        "adverse reaction",
        "side effect",
        "side effects",
        "副作用",
        "不良反应",
    ]),
    ("patient_counseling", [
        "patients know",
        "patient know",
        "counseling",
        "需要了解什么",
        "患者需要了解",
    ]),
    ("administration", [
        "how should",
        "administer",
        "administration",
        "如何服用",
        "怎么服用",
        "如何使用",
    ]),
    ("dosage_adjustment", [
        "dose adjustment",
        "dosage adjustment",
        "adjust the dose",
        "调整剂量",
        "调整用量",
    ]),
    ("dosage", [
        "dosage",
        "what dose",
        "recommended dose",
        "daily dose",
        "starting dose",
        "dose of",
        "剂量",
        "用量",
    ]),
    ("interaction", [
        "drug interaction",
        "interactions",
        "相互作用",
        "联用",
        "合用",
        "一起用",
        "同时用",
        "一起服用",
        "联合用药",
    ]),
    ("contraindication", [
        "contraindication",
        "contraindicated",
        "禁忌",
        "禁用",
        "不能使用",
        "不可以用",
    ]),
    ("pregnancy", [
        "pregnancy",
        "pregnant",
        "孕妇",
        "孕期",
        "怀孕",
        "妊娠",
        "产前",
        "prenatal",
    ]),
    ("lactation", [
        "breastfeed",
        "breastfeeding",
        "breastfed",
        "breast milk",
        "lactation",
        "nursing mother",
        "nursing mothers",
        "哺乳",
        "哺乳期",
    ]),
    ("special_populations", [
        "special populations",
        "special population",
        "特殊人群",
    ]),
    ("special_population", [
        "elderly",
        "aged",
        "older adult",
        "older adults",
        "geriatric",
        "later life",
        "pediatric",
        "neonate",
        "newborn",
        "newborns",
        "infant",
        "infants",
        "early life",
        "prenatal",
        "postnatal",
        "perinatal",
        "nursing home",
        "nursing homes",
        "long-term care",
        "hospitalized",
        "inpatient",
        "renal impairment",
        "hepatic impairment",
        "老年",
        "老人",
        "儿童",
        "小儿",
        "肾功能",
        "肝功能",
        "透析",
    ]),
    ("drug_efficacy", [
        "efficacy",
        "effective",
        "疗效",
    ]),
    ("evidence_synthesis", [
        "systematic review",
        "meta-analysis",
        "metaanalysis",
        "umbrella review",
        "literature review",
        "practice guideline",
        "clinical practice guideline",
        "clinical recommendations",
        "recommendation",
        "guideline",
        "advice",
    ]),
    ("research_question", [
        "associated with",
        "related to",
        "correlate",
        "correlation",
        "predict",
        "prediction",
        "influence",
        "affect",
        "measure",
        "represent",
        "useful",
        "better job",
        "matter",
        "translate into",
        "extend to",
        "acceptable to",
        "risk factor",
        "know what to teach",
    ]),
]


COARSE_CLAIM_TYPE_MAP = {
    "administration": "dosage",
    "dosage": "dosage",
    "dosage_adjustment": "dosage",
    "interaction": "interaction",
    "food_interaction": "interaction",
    "alcohol_interaction": "interaction",
    "monitoring": "monitoring",
    "contraindication": "contraindication",
}


POPULATION_PATTERNS = [
    ("pregnant", ["晚期妊娠", "孕晚期", "孕妇", "孕期", "怀孕", "妊娠", "pregnancy", "pregnant", "prenatal"]),
    ("neonate", ["新生儿", "婴儿", "neonate"]),
    ("pediatric", ["儿童", "小儿", "pediatric", "infant", "infants", "newborn", "newborns", "early life", "postnatal", "perinatal"]),
    ("elderly", ["老年", "老人", "elderly", "aged", "older adult", "older adults", "geriatric", "later life"]),
    ("lactation", ["哺乳", "哺乳期", "lactation", "breastfeed", "breastfeeding", "breastfed", "nursing mother", "nursing mothers", "breast milk"]),
    ("renal_impairment", ["肾功能不全", "肾功能减退", "透析", "renal impairment"]),
    ("hepatic_impairment", ["肝功能不全", "肝功能减退", "hepatic impairment"]),
    ("adult", ["成人", "adult"]),
]


@dataclass
class Claim:
    claim_id: str
    text: str
    criticality: str
    claim_type: str
    conditions: Dict[str, Optional[str]]
    question_intent: str
    question_text: str

    def to_dict(self) -> dict:
        return asdict(self)


def normalize_question(question: str) -> str:
    q = (question or "").strip().lower()
    return re.sub(r"\s+", " ", q)


def normalize_question_compact(question: str) -> str:
    return re.sub(r"\s+", "", normalize_question(question))


def compose_question_context(question: str, question_en: str | None = None) -> str:
    q = (question or "").strip()
    q_en = (question_en or "").strip()
    if not q:
        return q_en
    if not q_en:
        return q

    q_norm = normalize_question(q)
    q_en_norm = normalize_question(q_en)
    if q_norm == q_en_norm:
        return q
    if q_norm and q_norm in q_en_norm:
        return f"{q} {q_en}"
    if q_en_norm and q_en_norm in q_norm:
        return q
    return f"{q} {q_en}"


def _question_pattern_hit(question: str, pattern: str) -> bool:
    q_norm = normalize_question(question)
    q_compact = normalize_question_compact(question)
    pat = (pattern or "").strip().lower()
    if not pat:
        return False

    if pat.startswith("re:"):
        return re.search(pat[3:], q_norm) is not None

    if re.fullmatch(r"[a-z0-9 _-]+", pat):
        if " " in pat or "-" in pat or "_" in pat:
            return pat in q_norm
        return re.search(rf"(?<![a-z0-9]){re.escape(pat)}(?![a-z0-9])", q_norm) is not None

    return pat.replace(" ", "") in q_compact


def detect_question_intent(question: str) -> str:
    for intent, patterns in QUESTION_INTENT_PATTERNS:
        if any(_question_pattern_hit(question, pattern) for pattern in patterns):
            return intent
    return "indication"


def coarse_claim_type_for_intent(intent: str) -> str:
    return COARSE_CLAIM_TYPE_MAP.get(intent, "indication")


def detect_categories(question: str) -> List[str]:
    return [coarse_claim_type_for_intent(detect_question_intent(question))]


def infer_population(question: str) -> str | None:
    for value, patterns in POPULATION_PATTERNS:
        if any(_question_pattern_hit(question, pattern) for pattern in patterns):
            return value
    return None


def infer_timing(question: str) -> str | None:
    q = normalize_question_compact(question)
    if any(token in q for token in ["晚期妊娠", "孕晚期", "latepregnancy"]):
        return "late_pregnancy"
    if any(token in q for token in ["当前", "现在", "目前", "此时", "current"]):
        return "current"
    return None


def _indication_claim(
    idx: int,
    question: str,
    question_intent: str,
    population: str | None,
    timing: str | None,
) -> Claim:
    return Claim(
        claim_id=f"c{idx}",
        text="该药在当前问题所述人群中是否可用",
        criticality="critical",
        claim_type="indication",
        conditions={
            "population": population,
            "dose": None,
            "route": None,
            "timing": timing,
        },
        question_intent=question_intent,
        question_text=question,
    )


def _dosage_claim(
    idx: int,
    question: str,
    question_intent: str,
    population: str | None,
    timing: str | None,
) -> Claim:
    return Claim(
        claim_id=f"c{idx}",
        text="该药在当前问题所述人群中的剂量或用法是否有充分证据支持",
        criticality="critical",
        claim_type="dosage",
        conditions={
            "population": population,
            "dose": "unknown",
            "route": None,
            "timing": timing,
        },
        question_intent=question_intent,
        question_text=question,
    )


def _contraindication_claim(
    idx: int,
    question: str,
    question_intent: str,
    population: str | None,
    timing: str | None,
) -> Claim:
    return Claim(
        claim_id=f"c{idx}",
        text="该药在当前问题场景下是否存在关键禁忌或禁用条件",
        criticality="critical",
        claim_type="contraindication",
        conditions={
            "population": population,
            "dose": None,
            "route": None,
            "timing": timing,
        },
        question_intent=question_intent,
        question_text=question,
    )


def _interaction_claim(
    idx: int,
    question: str,
    question_intent: str,
    population: str | None,
    timing: str | None,
) -> Claim:
    return Claim(
        claim_id=f"c{idx}",
        text="该药在当前问题场景下是否存在关键相互作用或限制因素",
        criticality="critical",
        claim_type="interaction",
        conditions={
            "population": population,
            "dose": None,
            "route": None,
            "timing": timing,
        },
        question_intent=question_intent,
        question_text=question,
    )


def _monitoring_claim(
    idx: int,
    question: str,
    question_intent: str,
    population: str | None,
    timing: str | None,
) -> Claim:
    return Claim(
        claim_id=f"c{idx}",
        text="该药在当前问题场景下是否需要关键监测、风险提示或条件限制",
        criticality="critical",
        claim_type="monitoring",
        conditions={
            "population": population,
            "dose": None,
            "route": None,
            "timing": timing,
        },
        question_intent=question_intent,
        question_text=question,
    )


def make_claim_texts(question: str, question_en: str | None = None) -> List[Claim]:
    question_context = compose_question_context(question, question_en)
    question_norm = normalize_question(question_context)
    question_intent = detect_question_intent(question_norm)
    coarse_type = coarse_claim_type_for_intent(question_intent)
    population = infer_population(question_norm)
    timing = infer_timing(question_norm)

    if coarse_type == "dosage":
        return [_dosage_claim(1, question_norm, question_intent, population, timing)]
    if coarse_type == "contraindication":
        return [_contraindication_claim(1, question_norm, question_intent, population, timing)]
    if coarse_type == "interaction":
        return [_interaction_claim(1, question_norm, question_intent, population, timing)]
    if coarse_type == "monitoring":
        return [_monitoring_claim(1, question_norm, question_intent, population, timing)]
    return [_indication_claim(1, question_norm, question_intent, population, timing)]


def decompose_question(question: str, question_en: str | None = None) -> List[dict]:
    return [claim.to_dict() for claim in make_claim_texts(question, question_en=question_en)]


def enrich_existing_claims(
    claims: List[dict],
    question: str,
    question_en: str | None = None,
) -> List[dict]:
    """Backfill lightweight context for dataset-provided claims.

    Some reviewed datasets provide claim skeletons directly but omit
    `question_text` or partial `conditions`. We preserve the original
    claim structure and only attach missing context needed by downstream
    relation scoring and selection.
    """
    question_context = compose_question_context(question, question_en)
    question_norm = normalize_question(question_context)
    inferred_population = infer_population(question_norm)
    inferred_timing = infer_timing(question_norm)

    enriched: List[dict] = []
    for claim in claims:
        item = dict(claim)
        item.setdefault("criticality", "critical")
        if not item.get("question_text"):
            item["question_text"] = question_norm
        if not item.get("question_intent"):
            item["question_intent"] = detect_question_intent(question_norm)

        conditions = dict(item.get("conditions") or {})
        conditions.setdefault("population", inferred_population)
        conditions.setdefault("dose", None)
        conditions.setdefault("route", None)
        conditions.setdefault("timing", inferred_timing)
        item["conditions"] = conditions

        enriched.append(item)

    return enriched


if __name__ == "__main__":
    demo_questions = [
        "服用 furosemide 后能开车吗？",
        "digoxin 漏服一次怎么办？",
        "venlafaxine 有哪些使用禁忌？",
        "valsartan 常见副作用有哪些？",
    ]
    for demo in demo_questions:
        print(demo)
        for item in decompose_question(demo):
            print(item)
