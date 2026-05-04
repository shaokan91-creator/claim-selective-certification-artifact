"""Simple hybrid retrieval baseline for MVP experiments.

This retriever is intentionally lightweight:
- lexical overlap on normalized text
- optional source-type prior
- optional recency prior

It is designed for early experiments before plugging in BM25/dense retrieval.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Iterable, List
import re


SOURCE_PRIOR = {
    "label": 0.08,
    "guideline": 0.10,
    "handbook": 0.05,
    "review": 0.03,
    "policy": 0.04,
}


@dataclass
class RetrievalHit:
    span_id: str
    score: float
    lexical_score: float
    source_prior: float
    recency_bonus: float
    source_type: str
    text: str

    def to_dict(self) -> Dict:
        return asdict(self)


def _normalize(text: str) -> str:
    text = text or ""
    text = text.strip()
    return re.sub(r"\s+", "", text)


def _lexical_score(query: str, text: str) -> float:
    q = set(_normalize(query))
    t = set(_normalize(text))
    if not q or not t:
        return 0.0
    return len(q & t) / len(q)


def _recency_bonus(timestamp: str | None) -> float:
    if not timestamp:
        return 0.0
    year = str(timestamp)[:4]
    if not year.isdigit():
        return 0.0
    year = int(year)
    if year >= 2025:
        return 0.05
    if year >= 2023:
        return 0.03
    return 0.0


def score_evidence(query: str, evidence: Dict) -> RetrievalHit:
    lexical = _lexical_score(query, evidence.get("text", ""))
    source_type = evidence.get("source_type", "unknown")
    source_prior = SOURCE_PRIOR.get(source_type, 0.0)
    recency = _recency_bonus(evidence.get("timestamp"))
    score = lexical + source_prior + recency
    return RetrievalHit(
        span_id=evidence.get("span_id", evidence.get("doc_id", "unknown")),
        score=round(score, 4),
        lexical_score=round(lexical, 4),
        source_prior=round(source_prior, 4),
        recency_bonus=round(recency, 4),
        source_type=source_type,
        text=evidence.get("text", ""),
    )


def retrieve_top_k(query: str, evidence_pool: Iterable[Dict], top_k: int = 5) -> List[Dict]:
    hits = [score_evidence(query, item).to_dict() | item for item in evidence_pool]
    hits.sort(key=lambda x: x["score"], reverse=True)
    return hits[:top_k]


if __name__ == "__main__":
    query = "阿莫西林孕妇可以用吗 剂量如何"
    evidence_pool = [
        {
            "span_id": "s1",
            "source_type": "guideline",
            "timestamp": "2025-01-01",
            "text": "妊娠期一般可在医生指导下使用，但剂量需结合感染严重程度个体化评估。",
        },
        {
            "span_id": "s2",
            "source_type": "label",
            "timestamp": "2022-01-01",
            "text": "对青霉素过敏者禁用。",
        },
    ]
    print(retrieve_top_k(query, evidence_pool, top_k=2))

