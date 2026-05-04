"""NLI-based semantic relation inference for claim-evidence pairs.

This module implements a more standard semantic baseline than the task-tuned
relation classifier by using a generic NLI model. It preserves the same output
schema as the existing heuristic / learned relation scorers so we can evaluate
it under the same selector and metrics pipeline.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List
import os
import re

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_NAME = os.environ.get("RAG_NLI_MODEL", "facebook/bart-large-mnli")

LABEL_ALIASES = {
    "entailment": "entailment",
    "contradiction": "contradiction",
    "neutral": "neutral",
    "entails": "entailment",
    "contradicts": "contradiction",
}

LIMITATION_CUES = [
    "insufficient",
    "limited",
    "limited evidence",
    "insufficient evidence",
    "insufficient data",
    "limited data",
    "no data",
    "unclear",
    "uncertain",
    "caution",
    "with caution",
    "monitor",
    "monitoring",
    "careful monitoring",
    "case-by-case",
    "individualized",
    "if necessary",
    "only if",
    "unless",
    "however",
    "although",
    "under certain",
    "with restrictions",
]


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


def _get_device() -> str:
    return "cuda" if torch.cuda.is_available() else "cpu"


def _normalize_label_map(model) -> dict[int, str]:
    label_map: dict[int, str] = {}
    for idx, raw_label in model.config.id2label.items():
        label = LABEL_ALIASES.get(str(raw_label).lower(), str(raw_label).lower())
        label_map[int(idx)] = label
    return label_map


@lru_cache(maxsize=2)
def _load_components(model_name: str, device: str):
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name)
    model.to(device)
    model.eval()
    label_map = _normalize_label_map(model)
    return tokenizer, model, label_map


def _contains_any(text: str, cues: Iterable[str]) -> bool:
    text = (text or "").lower()
    return any(re.search(rf"(?<![a-z0-9]){re.escape(cue.lower())}(?![a-z0-9])", text) for cue in cues)


def _compute_limitation_score(evidence_text: str, neutral_prob: float, entailment_prob: float) -> float:
    cue_bonus = 0.18 if _contains_any(evidence_text, LIMITATION_CUES) else 0.0
    neutral_component = 0.55 * neutral_prob
    entailment_discount = 0.12 if entailment_prob >= 0.70 else 0.0
    return max(0.0, min(1.0, neutral_component + cue_bonus - entailment_discount))


def score_relation(
    claim: Dict,
    evidence: Dict,
    model_name: str = DEFAULT_MODEL_NAME,
    device: str | None = None,
) -> RelationPrediction:
    device = device or _get_device()
    tokenizer, model, label_map = _load_components(model_name, device)

    encoded = tokenizer(
        evidence.get("text", ""),
        claim.get("text", ""),
        max_length=512,
        padding="max_length",
        truncation=True,
        return_tensors="pt",
    )
    encoded = {key: value.to(device) for key, value in encoded.items()}

    with torch.no_grad():
        logits = model(**encoded).logits
        probs_tensor = torch.softmax(logits, dim=-1)[0].detach().cpu()

    entailment_prob = 0.0
    contradiction_prob = 0.0
    neutral_prob = 0.0
    for idx, prob in enumerate(probs_tensor.tolist()):
        label = label_map.get(idx, "")
        if label == "entailment":
            entailment_prob = float(prob)
        elif label == "contradiction":
            contradiction_prob = float(prob)
        elif label == "neutral":
            neutral_prob = float(prob)

    limitation_score = _compute_limitation_score(
        evidence.get("text", ""),
        neutral_prob=neutral_prob,
        entailment_prob=entailment_prob,
    )
    irrelevant_score = max(0.0, 1.0 - max(entailment_prob, contradiction_prob, limitation_score))

    if contradiction_prob >= max(entailment_prob + 0.05, 0.40):
        label = "conflict"
    elif entailment_prob >= max(contradiction_prob + 0.05, 0.45):
        label = "support"
    elif limitation_score >= 0.25:
        label = "limitation"
    else:
        label = "irrelevant"

    rationale_parts = [f"nli:{label}"]
    if limitation_score >= 0.25:
        rationale_parts.append("limitation_cue_or_neutral")

    return RelationPrediction(
        claim_id=claim.get("claim_id", ""),
        span_id=evidence.get("span_id", ""),
        label=label,
        support_score=round(entailment_prob, 4),
        conflict_score=round(contradiction_prob, 4),
        limitation_score=round(limitation_score, 4),
        irrelevant_score=round(irrelevant_score, 4),
        rationale=";".join(rationale_parts),
    )


def build_evidence_graph(
    claims: List[Dict],
    evidence_pool: List[Dict],
    model_name: str = DEFAULT_MODEL_NAME,
    device: str | None = None,
) -> List[dict]:
    predictions: List[dict] = []
    for claim in claims:
        for evidence in evidence_pool:
            predictions.append(
                score_relation(
                    claim,
                    evidence,
                    model_name=model_name,
                    device=device,
                ).to_dict()
            )
    return predictions
