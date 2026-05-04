"""Learned relation classifier using BERT for claim-evidence scoring.

This is a minimal viable learned component to replace pure heuristics.
Uses pre-trained BERT to encode claim-evidence pairs and classify relations.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader


@dataclass
class RelationPrediction:
    """Same interface as heuristic classifier for drop-in replacement."""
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


class ClaimEvidenceDataset(Dataset):
    """Dataset for claim-evidence pairs with relation labels."""

    def __init__(self, samples: List[Dict], tokenizer, max_length: int = 256):
        self.samples = samples
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        claim_text = sample["claim_text"]
        evidence_text = sample["evidence_text"]

        # Encode claim-evidence pair
        encoding = self.tokenizer(
            claim_text,
            evidence_text,
            max_length=self.max_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt"
        )

        # Label: 0=support, 1=conflict, 2=limitation, 3=irrelevant
        label = sample.get("label", 3)

        return {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "label": torch.tensor(label, dtype=torch.long)
        }


class LearnedRelationClassifier(nn.Module):
    """BERT-based relation classifier.

    Architecture:
    - BERT encoder (bert-base-chinese or bert-base-multilingual-cased)
    - Linear classifier head
    - 4-way classification: support / conflict / limitation / irrelevant
    """

    def __init__(self, model_name: str = "bert-base-chinese", num_labels: int = 4):
        super().__init__()
        try:
            from transformers import AutoModel
            self.encoder = AutoModel.from_pretrained(model_name)
        except ImportError:
            raise ImportError(
                "transformers library required. Install: pip install transformers"
            )

        hidden_size = self.encoder.config.hidden_size
        self.dropout = nn.Dropout(0.1)
        self.classifier = nn.Linear(hidden_size, num_labels)
        self.num_labels = num_labels

    def forward(self, input_ids, attention_mask):
        outputs = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        pooled = outputs.last_hidden_state[:, 0, :]  # [CLS] token
        pooled = self.dropout(pooled)
        logits = self.classifier(pooled)
        return logits

    def predict_proba(self, input_ids, attention_mask):
        """Return probability distribution over labels."""
        logits = self.forward(input_ids, attention_mask)
        probs = torch.softmax(logits, dim=-1)
        return probs


def train_model(
    model: LearnedRelationClassifier,
    train_loader: DataLoader,
    val_loader: Optional[DataLoader] = None,
    num_epochs: int = 3,
    learning_rate: float = 2e-5,
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
):
    """Train the learned relation classifier."""
    model = model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    criterion = nn.CrossEntropyLoss()

    for epoch in range(num_epochs):
        model.train()
        total_loss = 0

        for batch in train_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["label"].to(device)

            optimizer.zero_grad()
            logits = model(input_ids, attention_mask)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        avg_loss = total_loss / len(train_loader)
        print(f"Epoch {epoch+1}/{num_epochs}, Loss: {avg_loss:.4f}")

        if val_loader:
            val_acc = evaluate_model(model, val_loader, device)
            print(f"Validation Accuracy: {val_acc:.4f}")

    return model


def evaluate_model(
    model: LearnedRelationClassifier,
    data_loader: DataLoader,
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
) -> float:
    """Evaluate model accuracy."""
    model.eval()
    correct = 0
    total = 0

    with torch.no_grad():
        for batch in data_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["label"].to(device)

            logits = model(input_ids, attention_mask)
            predictions = torch.argmax(logits, dim=-1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

    return correct / total if total > 0 else 0.0


def score_relation_learned(
    claim: Dict,
    evidence: Dict,
    model: LearnedRelationClassifier,
    tokenizer,
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
) -> RelationPrediction:
    """Score a single claim-evidence pair using learned model.

    Drop-in replacement for heuristic score_relation function.
    """
    model.eval()
    claim_text = claim.get("text", "")
    evidence_text = evidence.get("text", "")

    # Encode
    encoding = tokenizer(
        claim_text,
        evidence_text,
        max_length=256,
        padding="max_length",
        truncation=True,
        return_tensors="pt"
    )

    input_ids = encoding["input_ids"].to(device)
    attention_mask = encoding["attention_mask"].to(device)

    # Predict
    with torch.no_grad():
        probs = model.predict_proba(input_ids, attention_mask)
        probs = probs.cpu().numpy()[0]

    # Map to scores: [support, conflict, limitation, irrelevant]
    support_score = float(probs[0])
    conflict_score = float(probs[1])
    limitation_score = float(probs[2])
    irrelevant_score = float(probs[3])

    # Determine label
    label_idx = probs.argmax()
    label_map = {0: "support", 1: "conflict", 2: "limitation", 3: "irrelevant"}
    label = label_map[label_idx]

    return RelationPrediction(
        claim_id=claim.get("claim_id", ""),
        span_id=evidence.get("span_id", ""),
        label=label,
        support_score=support_score,
        conflict_score=conflict_score,
        limitation_score=limitation_score,
        irrelevant_score=irrelevant_score,
        rationale=f"learned_model_prediction"
    )


def save_model(model: LearnedRelationClassifier, path: str):
    """Save model checkpoint."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    torch.save(model.state_dict(), path)
    print(f"Model saved to {path}")


def load_model(
    path: str,
    model_name: str = "bert-base-chinese",
    num_labels: int = 4,
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
) -> LearnedRelationClassifier:
    """Load model checkpoint."""
    model = LearnedRelationClassifier(model_name=model_name, num_labels=num_labels)
    model.load_state_dict(torch.load(path, map_location=device))
    model = model.to(device)
    model.eval()
    print(f"Model loaded from {path}")
    return model


if __name__ == "__main__":
    # Example usage
    print("Learned Relation Classifier - Minimal Example")
    print("=" * 50)

    # Check if transformers is available
    try:
        from transformers import AutoTokenizer
        print("✓ transformers library available")

        # Initialize model
        model = LearnedRelationClassifier(model_name="bert-base-chinese")
        print(f"✓ Model initialized with {sum(p.numel() for p in model.parameters())} parameters")

        # Example training data format
        example_data = [
            {
                "claim_text": "该药在妊娠期可用",
                "evidence_text": "妊娠期一般可在医生指导下使用",
                "label": 0  # support
            },
            {
                "claim_text": "该药在妊娠期可用",
                "evidence_text": "妊娠期禁用",
                "label": 1  # conflict
            }
        ]

        print(f"✓ Example training data format shown")
        print("\nTo train:")
        print("  1. Prepare annotated claim-evidence pairs")
        print("  2. Create Dataset and DataLoader")
        print("  3. Call train_model()")
        print("  4. Save with save_model()")

    except ImportError:
        print("✗ transformers not installed")
        print("  Install: pip install transformers torch")
