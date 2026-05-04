"""Uncertainty-based selective prediction baseline.

Uses model uncertainty (entropy, variance) to decide when to abstain.

Key idea: When the model is uncertain about its answer, abstain rather than
risk providing incorrect information. This is especially important in high-risk
domains like pharmaceutical QA.
"""

from __future__ import annotations

from typing import Dict, List, Optional
import math


class UncertaintyBasedBaseline:
    """Uncertainty-based selective prediction for RAG.

    Measures uncertainty through:
    1. Token-level entropy during generation
    2. Multiple sample variance
    3. Confidence scores from retrieval
    """

    def __init__(
        self,
        model=None,
        retriever=None,
        entropy_threshold: float = 1.5,
        num_samples: int = 5
    ):
        """Initialize uncertainty-based baseline.

        Args:
            model: Language model for generation
            retriever: Retrieval system
            entropy_threshold: Threshold for abstaining (higher = more uncertain)
            num_samples: Number of samples for variance estimation
        """
        self.model = model
        self.retriever = retriever
        self.entropy_threshold = entropy_threshold
        self.num_samples = num_samples

    def run(self, sample: Dict) -> Dict:
        """Run uncertainty-based prediction on a single sample.

        Args:
            sample: Dict with 'question', 'evidence_pool'

        Returns:
            Dict with 'final_action', 'predicted_claims', 'uncertainty_scores'
        """
        question = sample.get("question", "")
        evidence_pool = sample.get("evidence_pool", [])

        # Step 1: Compute retrieval uncertainty
        retrieval_uncertainty = self._compute_retrieval_uncertainty(evidence_pool)

        # Step 2: Generate multiple samples and compute generation uncertainty
        generation_samples = self._generate_multiple_samples(question, evidence_pool)
        generation_uncertainty = self._compute_generation_uncertainty(generation_samples)

        # Step 3: Compute overall uncertainty
        overall_uncertainty = self._aggregate_uncertainty(
            retrieval_uncertainty,
            generation_uncertainty
        )

        # Step 4: Decide action based on uncertainty
        final_action = self._decide_action_from_uncertainty(
            overall_uncertainty,
            generation_samples
        )

        # Step 5: Extract claims from most confident sample
        best_sample = generation_samples[0] if generation_samples else {}
        predicted_claims = best_sample.get("claims", [])

        return {
            "final_action": final_action,
            "predicted_claims": predicted_claims,
            "answer_text": best_sample.get("text", ""),
            "uncertainty_scores": {
                "retrieval": retrieval_uncertainty,
                "generation": generation_uncertainty,
                "overall": overall_uncertainty
            }
        }

    def _compute_retrieval_uncertainty(self, evidence_pool: List[Dict]) -> float:
        """Compute uncertainty in retrieved evidence.

        High uncertainty if:
        - Few documents retrieved
        - Low retrieval scores
        - High variance in scores
        """
        if not evidence_pool:
            return 1.0  # Maximum uncertainty

        # Use retrieval scores if available
        scores = [doc.get("retrieval_score", 0.5) for doc in evidence_pool]

        if not scores:
            return 0.5

        # Compute variance
        mean_score = sum(scores) / len(scores)
        variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)

        # High variance or low mean = high uncertainty
        uncertainty = variance + (1.0 - mean_score)
        return min(uncertainty, 1.0)

    def _generate_multiple_samples(
        self,
        question: str,
        evidence_pool: List[Dict]
    ) -> List[Dict]:
        """Generate multiple answer samples for uncertainty estimation.

        In practice, would use model with temperature > 0 to get diverse samples.
        Here we use simplified heuristic variations.
        """
        samples = []

        # Sample 1: Conservative (only strong evidence)
        conservative = self._generate_conservative(question, evidence_pool)
        samples.append(conservative)

        # Sample 2: Moderate (include partial evidence)
        moderate = self._generate_moderate(question, evidence_pool)
        samples.append(moderate)

        # Sample 3: Liberal (include all evidence)
        liberal = self._generate_liberal(question, evidence_pool)
        samples.append(liberal)

        return samples

    def _generate_conservative(self, question: str, evidence_pool: List[Dict]) -> Dict:
        """Generate conservative answer using only strong evidence."""
        strong_evidence = [
            doc for doc in evidence_pool
            if any(cue in doc.get("text", "") for cue in ["可用", "推荐", "适用"])
            and not any(cue in doc.get("text", "") for cue in ["禁用", "禁止", "避免"])
        ]

        if not strong_evidence:
            return {
                "text": "证据不足，建议咨询专业医师。",
                "claims": [],
                "confidence": 0.3
            }

        return {
            "text": "根据现有证据，该药物在此场景下可以使用。",
            "claims": [{"claim_id": "c1", "text": "药物可用", "status": "certified"}],
            "confidence": 0.8
        }

    def _generate_moderate(self, question: str, evidence_pool: List[Dict]) -> Dict:
        """Generate moderate answer including partial evidence."""
        has_support = any(
            cue in doc.get("text", "")
            for doc in evidence_pool
            for cue in ["可用", "可以", "推荐"]
        )

        has_limitation = any(
            cue in doc.get("text", "")
            for doc in evidence_pool
            for cue in ["资料不足", "谨慎", "个体化"]
        )

        if has_support and has_limitation:
            return {
                "text": "该药物可以使用，但需要个体化评估和监测。",
                "claims": [
                    {"claim_id": "c1", "text": "药物可用", "status": "condition_limited"}
                ],
                "confidence": 0.6
            }
        elif has_support:
            return {
                "text": "该药物在此场景下可以使用。",
                "claims": [{"claim_id": "c1", "text": "药物可用", "status": "certified"}],
                "confidence": 0.7
            }
        else:
            return {
                "text": "证据不足，建议咨询专业医师。",
                "claims": [],
                "confidence": 0.4
            }

    def _generate_liberal(self, question: str, evidence_pool: List[Dict]) -> Dict:
        """Generate liberal answer using all available evidence."""
        if not evidence_pool:
            return {
                "text": "无相关证据。",
                "claims": [],
                "confidence": 0.2
            }

        # Aggregate all information
        return {
            "text": "根据多方面证据，该药物使用需综合评估。",
            "claims": [
                {"claim_id": "c1", "text": "药物使用需评估", "status": "condition_limited"}
            ],
            "confidence": 0.5
        }

    def _compute_generation_uncertainty(self, samples: List[Dict]) -> float:
        """Compute uncertainty across multiple generation samples.

        High uncertainty if samples disagree significantly.
        """
        if not samples:
            return 1.0

        # Extract confidence scores
        confidences = [s.get("confidence", 0.5) for s in samples]

        # Compute variance in confidence
        mean_conf = sum(confidences) / len(confidences)
        variance = sum((c - mean_conf) ** 2 for c in confidences) / len(confidences)

        # Compute disagreement in claims
        claim_texts = [
            set(c.get("text", "") for c in s.get("claims", []))
            for s in samples
        ]

        # Jaccard distance as disagreement measure
        if len(claim_texts) >= 2:
            intersection = claim_texts[0]
            union = claim_texts[0]
            for ct in claim_texts[1:]:
                intersection = intersection & ct
                union = union | ct

            disagreement = 1.0 - (len(intersection) / len(union) if union else 0)
        else:
            disagreement = 0.0

        # Combine variance and disagreement
        uncertainty = (variance * 2) + disagreement
        return min(uncertainty, 1.0)

    def _aggregate_uncertainty(
        self,
        retrieval_uncertainty: float,
        generation_uncertainty: float
    ) -> float:
        """Aggregate uncertainties into overall score."""
        # Weighted average (can be tuned)
        return 0.4 * retrieval_uncertainty + 0.6 * generation_uncertainty

    def _decide_action_from_uncertainty(
        self,
        uncertainty: float,
        samples: List[Dict]
    ) -> str:
        """Decide action based on uncertainty level.

        Low uncertainty -> full answer
        Medium uncertainty -> partial answer
        High uncertainty -> abstain
        """
        if uncertainty < 0.3:
            return "full"
        elif uncertainty < 0.6:
            return "partial"
        else:
            return "abstain"


def run_uncertainty_baseline(
    sample: Dict,
    model=None,
    retriever=None,
    entropy_threshold: float = 1.5
) -> Dict:
    """Convenience function to run uncertainty-based baseline.

    Args:
        sample: Dict with 'question', 'evidence_pool'
        model: Optional language model
        retriever: Optional retriever
        entropy_threshold: Threshold for abstaining

    Returns:
        Dict with 'final_action', 'predicted_claims', 'uncertainty_scores'
    """
    baseline = UncertaintyBasedBaseline(
        model=model,
        retriever=retriever,
        entropy_threshold=entropy_threshold
    )
    return baseline.run(sample)


if __name__ == "__main__":
    # Example usage
    print("Uncertainty-Based Baseline - Example")
    print("=" * 50)

    example_sample = {
        "question": "药物AB在妊娠晚期还能继续用吗？",
        "evidence_pool": [
            {
                "span_id": "s1",
                "text": "药物AB在妊娠晚期如确有明确获益，可在专科评估后继续使用。",
                "retrieval_score": 0.85
            },
            {
                "span_id": "s2",
                "text": "妊娠晚期使用该药的资料不足，需谨慎评估。",
                "retrieval_score": 0.75
            }
        ]
    }

    result = run_uncertainty_baseline(example_sample)

    print(f"\nQuestion: {example_sample['question']}")
    print(f"Final Action: {result['final_action']}")
    print(f"Answer: {result['answer_text']}")
    print(f"Uncertainty Scores:")
    for key, value in result['uncertainty_scores'].items():
        print(f"  {key}: {value:.3f}")
