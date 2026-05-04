"""Inference helpers for the trained learned relation classifier.

This module loads the preferred section-aware relation-classifier checkpoint
when it is available and exposes a graph-building API that matches the
heuristic relation classifier output schema.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from functools import lru_cache
from pathlib import Path
from typing import Dict, List

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


ROOT = Path(__file__).resolve().parents[2]
PREFERRED_MODEL_DIR = ROOT / "models" / "relation_classifier_gapfill_research_section_aware" / "best_model"
SECONDARY_MODEL_DIR = ROOT / "models" / "relation_classifier_gapfill_research_disagreement_augmented" / "best_model"
TERTIARY_MODEL_DIR = ROOT / "models" / "relation_classifier_gapfill_research" / "best_model"
QUATERNARY_MODEL_DIR = ROOT / "models" / "relation_classifier_gapfill" / "best_model"
FALLBACK_MODEL_DIR = ROOT / "models" / "relation_classifier" / "best_model"
if PREFERRED_MODEL_DIR.exists():
    DEFAULT_MODEL_DIR = PREFERRED_MODEL_DIR
elif SECONDARY_MODEL_DIR.exists():
    DEFAULT_MODEL_DIR = SECONDARY_MODEL_DIR
elif TERTIARY_MODEL_DIR.exists():
    DEFAULT_MODEL_DIR = TERTIARY_MODEL_DIR
elif QUATERNARY_MODEL_DIR.exists():
    DEFAULT_MODEL_DIR = QUATERNARY_MODEL_DIR
else:
    DEFAULT_MODEL_DIR = FALLBACK_MODEL_DIR

LABEL_TO_INDEX = {
    "support": 0,
    "limitation": 1,
    "conflict": 2,
    "irrelevant": 3,
}
INDEX_TO_LABEL = {index: label for label, index in LABEL_TO_INDEX.items()}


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


@lru_cache(maxsize=4)
def _load_components(model_dir: str, device: str):
    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    model.to(device)
    model.eval()
    return tokenizer, model


def score_relation(
    claim: Dict,
    evidence: Dict,
    model_dir: str | Path = DEFAULT_MODEL_DIR,
    device: str | None = None,
) -> RelationPrediction:
    model_dir = str(model_dir)
    device = device or _get_device()
    tokenizer, model = _load_components(model_dir, device)

    claim_text = claim.get("text", "")
    evidence_text = evidence.get("text", "")
    encoded = tokenizer(
        claim_text,
        evidence_text,
        max_length=512,
        padding="max_length",
        truncation=True,
        return_tensors="pt",
    )
    encoded = {key: value.to(device) for key, value in encoded.items()}

    with torch.no_grad():
        logits = model(**encoded).logits
        probs = torch.softmax(logits, dim=-1)[0].detach().cpu().tolist()

    label_idx = int(max(range(len(probs)), key=lambda idx: probs[idx]))
    label = INDEX_TO_LABEL[label_idx]

    return RelationPrediction(
        claim_id=claim.get("claim_id", ""),
        span_id=evidence.get("span_id", ""),
        label=label,
        support_score=round(float(probs[LABEL_TO_INDEX["support"]]), 4),
        conflict_score=round(float(probs[LABEL_TO_INDEX["conflict"]]), 4),
        limitation_score=round(float(probs[LABEL_TO_INDEX["limitation"]]), 4),
        irrelevant_score=round(float(probs[LABEL_TO_INDEX["irrelevant"]]), 4),
        rationale="learned_relation_classifier",
    )


def build_evidence_graph(
    claims: List[Dict],
    evidence_pool: List[Dict],
    model_dir: str | Path = DEFAULT_MODEL_DIR,
    device: str | None = None,
) -> List[dict]:
    predictions: List[dict] = []
    for claim in claims:
        for evidence in evidence_pool:
            predictions.append(
                score_relation(
                    claim,
                    evidence,
                    model_dir=model_dir,
                    device=device,
                ).to_dict()
            )
    return predictions
