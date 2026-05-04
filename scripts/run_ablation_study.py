"""Ablation study script for claim-selective RAG.

Tests the contribution of each component:
1. Retrieval only (no claim decomposition)
2. + Claim Decomposer
3. + Relation Classifier
4. + Risk-Calibrated Selector
5. Full system

Also tests different selector strategies and relation classifier variants.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

# Add src to path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.selection.paper_thresholds import (
    FULL_SELECTOR_BASE_THRESHOLDS,
    THRESHOLD_ONLY_TUNED_THRESHOLDS,
)


@dataclass
class AblationConfig:
    """Configuration for ablation experiment."""
    name: str
    use_decomposer: bool
    use_relation_classifier: bool
    use_selector: bool
    selector_strategy: str = "risk_calibrated"  # or "threshold_only"
    relation_type: str = "heuristic"  # or "learned"


def run_ablation_study(
    data_path: str,
    output_dir: str,
    configs: Optional[List[AblationConfig]] = None
) -> Dict:
    """Run complete ablation study.

    Args:
        data_path: Path to evaluation data
        output_dir: Directory to save results
        configs: List of ablation configurations (uses defaults if None)

    Returns:
        Dict with results for each configuration
    """
    if configs is None:
        configs = get_default_ablation_configs()

    # Load data
    with open(data_path, 'r', encoding='utf-8') as f:
        samples = [json.loads(line) for line in f]

    print(f"Running ablation study on {len(samples)} samples")
    print(f"Testing {len(configs)} configurations")
    print("=" * 60)

    results = {}

    for config in configs:
        print(f"\n[{config.name}]")
        print(f"  Decomposer: {config.use_decomposer}")
        print(f"  Relation:   {config.use_relation_classifier} ({config.relation_type})")
        print(f"  Selector:   {config.use_selector} ({config.selector_strategy})")

        # Run pipeline with this configuration
        config_results = run_pipeline_with_config(samples, config)

        # Save results
        results[config.name] = config_results

        # Print summary
        print(f"  UCCR:  {config_results['uccr_micro']:.4f}")
        print(f"  PAU:   {config_results['pau_micro']:.4f}")
        print(f"  F1:    {config_results.get('f1', 0.0):.4f}")

    # Save all results
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "ablation_results.json")

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n{'=' * 60}")
    print(f"Results saved to: {output_path}")

    # Generate comparison table
    generate_ablation_table(results, output_dir)

    return results


def get_default_ablation_configs() -> List[AblationConfig]:
    """Get default ablation configurations."""
    return [
        # Baseline: retrieval only
        AblationConfig(
            name="1_retrieval_only",
            use_decomposer=False,
            use_relation_classifier=False,
            use_selector=False
        ),

        # Add decomposer
        AblationConfig(
            name="2_plus_decomposer",
            use_decomposer=True,
            use_relation_classifier=False,
            use_selector=False
        ),

        # Add heuristic relation classifier
        AblationConfig(
            name="3_plus_heuristic_relation",
            use_decomposer=True,
            use_relation_classifier=True,
            use_selector=False,
            relation_type="heuristic"
        ),

        # Add learned relation classifier
        AblationConfig(
            name="3b_plus_learned_relation",
            use_decomposer=True,
            use_relation_classifier=True,
            use_selector=False,
            relation_type="learned"
        ),

        # Add threshold-only selector
        AblationConfig(
            name="4_plus_threshold_selector",
            use_decomposer=True,
            use_relation_classifier=True,
            use_selector=True,
            selector_strategy="threshold_only",
            relation_type="heuristic"
        ),

        # Full system: risk-calibrated selector
        AblationConfig(
            name="5_full_risk_calibrated",
            use_decomposer=True,
            use_relation_classifier=True,
            use_selector=True,
            selector_strategy="risk_calibrated",
            relation_type="heuristic"
        ),

        # Full system with learned relation
        AblationConfig(
            name="5b_full_with_learned",
            use_decomposer=True,
            use_relation_classifier=True,
            use_selector=True,
            selector_strategy="risk_calibrated",
            relation_type="learned"
        ),
    ]


def run_pipeline_with_config(
    samples: List[Dict],
    config: AblationConfig
) -> Dict:
    """Run pipeline with specific ablation configuration.

    Args:
        samples: List of evaluation samples
        config: Ablation configuration

    Returns:
        Dict with evaluation metrics
    """
    # Import necessary modules
    from src.metrics.uccr import compute_uccr_batch
    from src.metrics.pau import compute_pau_batch
    from src.metrics.standard_metrics import compute_all_standard_metrics

    predictions = []

    for sample in samples:
        # Run pipeline based on configuration
        if not config.use_decomposer:
            # Simple retrieval baseline
            pred = run_retrieval_only(sample)
        elif not config.use_relation_classifier:
            # Decomposer but no relation scoring
            pred = run_with_decomposer_only(sample)
        elif not config.use_selector:
            # Decomposer + relation but no selection
            pred = run_without_selector(sample, config.relation_type)
        else:
            # Full pipeline with selector
            pred = run_full_pipeline(sample, config)

        predictions.append(pred)

    # Compute metrics
    uccr_results = compute_uccr_batch(samples, predictions)
    pau_results = compute_pau_batch(samples, predictions)
    standard_metrics = compute_all_standard_metrics(samples, predictions)

    thresholds_used = None
    if config.use_selector:
        thresholds_used = get_selector_thresholds(config)

    return {
        "uccr_micro": uccr_results["uccr_micro"],
        "uccr_macro": uccr_results["uccr_macro"],
        "pau_micro": pau_results["pau_micro"],
        "pau_macro": pau_results["pau_macro"],
        "pau_precision_micro": pau_results.get("pau_precision_micro", 0.0),
        "pau_precision_macro": pau_results.get("pau_precision_macro", 0.0),
        "precision": standard_metrics["claim_level"]["precision"],
        "recall": standard_metrics["claim_level"]["recall"],
        "f1": standard_metrics["claim_level"]["f1"],
        "action_accuracy": standard_metrics["action_level"]["accuracy"],
        "num_samples": len(samples),
        "selector_thresholds": thresholds_used,
    }


def run_retrieval_only(sample: Dict) -> Dict:
    """Baseline: retrieval only, always answer with all evidence."""
    claims = get_claims_for_sample(sample)

    # Retrieval-only does not have the relation scorer.  It should therefore
    # not mark every expressed claim as supported by construction.  Use a
    # deliberately weak evidence-overlap proxy so UCCR remains an actual
    # check over the retrieved text rather than an artifact of
    # ``supported=True``.
    support_by_claim = {
        c["claim_id"]: _minimal_evidence_support(c, sample)
        for c in claims
    }

    return {
        "final_action": "full",
        "predicted_claims": [
            {
                "claim_id": c["claim_id"],
                "status": "certified",
                "criticality": c.get("criticality", "critical"),
                "supported": support_by_claim[c["claim_id"]]["supported"],
                "support_score_proxy": support_by_claim[c["claim_id"]]["score"],
                "selected": True
            }
            for c in claims
        ],
        "trust_certificate_pred": [
            {"claim_id": c["claim_id"], "status": "certified"}
            for c in claims
        ]
    }


def run_with_decomposer_only(sample: Dict) -> Dict:
    """Decomposer but no relation scoring."""
    claims = get_claims_for_sample(sample)

    # Decomposer-only still lacks relation scoring.  As above, support is a
    # minimal retrieved-evidence proxy, not an oracle flag.
    support_by_claim = {
        c["claim_id"]: _minimal_evidence_support(c, sample)
        for c in claims
    }

    return {
        "final_action": "full",
        "predicted_claims": [
            {
                "claim_id": c["claim_id"],
                "status": "certified",
                "criticality": c.get("criticality", "critical"),
                "supported": support_by_claim[c["claim_id"]]["supported"],
                "support_score_proxy": support_by_claim[c["claim_id"]]["score"],
                "selected": True
            }
            for c in claims
        ],
        "trust_certificate_pred": [
            {"claim_id": c["claim_id"], "status": "certified"}
            for c in claims
        ]
    }


def _minimal_evidence_support(claim: Dict, sample: Dict, threshold: float = 0.08) -> Dict:
    """Weak non-relation support proxy for early ablation rows.

    This is intentionally much weaker than the heuristic relation classifier.
    Its only purpose is to avoid giving retrieval-only/decomposer-only rows an
    oracle ``supported=True`` flag.  The proxy uses lexical overlap between the
    question/claim text and retrieved evidence; it does not use weak labels,
    gold actions, gold certificates, or selector outputs.
    """
    import re

    evidence_items = sample.get("evidence_pool") or []
    if not evidence_items and sample.get("evidence_text"):
        evidence_items = [{"text": sample.get("evidence_text", "")}]

    query_text = " ".join(
        str(x or "")
        for x in [
            claim.get("text", ""),
            claim.get("claim_type", ""),
            sample.get("question", ""),
            sample.get("question_en", ""),
        ]
    ).lower()

    query_terms = {
        t
        for t in re.findall(r"[a-z0-9]{3,}", query_text)
        if t not in {"the", "and", "for", "with", "that", "this", "from"}
    }
    query_cjk = {ch for ch in query_text if "\u4e00" <= ch <= "\u9fff"}

    best = 0.0
    for item in evidence_items:
        evidence_text = str(item.get("text", "") or "").lower()
        evidence_terms = set(re.findall(r"[a-z0-9]{3,}", evidence_text))
        evidence_cjk = {ch for ch in evidence_text if "\u4e00" <= ch <= "\u9fff"}

        term_score = 0.0
        if query_terms:
            term_score = len(query_terms & evidence_terms) / len(query_terms)

        cjk_score = 0.0
        if query_cjk:
            cjk_score = len(query_cjk & evidence_cjk) / len(query_cjk)

        best = max(best, term_score, cjk_score)

    return {"supported": best >= threshold, "score": round(best, 4)}


def run_without_selector(sample: Dict, relation_type: str) -> Dict:
    """Decomposer + relation classifier but no selector.

    Always express all claims regardless of support level.
    """
    from src.graph.relation_classifier import aggregate_claim_scores
    if relation_type == "learned":
        from src.graph.learned_relation_inference import build_evidence_graph
    else:
        from src.graph.relation_classifier import build_evidence_graph

    claims = get_claims_for_sample(sample)
    evidence_pool = sample.get("evidence_pool", [])

    # Build relation graph
    graph = build_evidence_graph(claims, evidence_pool)
    claim_scores = aggregate_claim_scores(claims, graph)

    # Create a lookup dict for claim scores
    score_lookup = {cs["claim_id"]: cs for cs in claim_scores}

    # No selection - express everything as certified.  Use the same base
    # support gate as the full selector so the relation-only row changes the
    # policy layer, not the support definition.
    support_gate = FULL_SELECTOR_BASE_THRESHOLDS["support"]
    return {
        "final_action": "full",
        "predicted_claims": [
            {
                "claim_id": c["claim_id"],
                "status": "certified",
                "criticality": c.get("criticality", "critical"),
                "supported": score_lookup.get(c["claim_id"], {}).get("support_score", 0.0) >= support_gate,
                "selected": True
            }
            for c in claims
        ],
        "trust_certificate_pred": [
            {"claim_id": c["claim_id"], "status": "certified"}
            for c in claims
        ]
    }


def run_full_pipeline(sample: Dict, config: AblationConfig) -> Dict:
    """Run full pipeline with selector."""
    from src.graph.relation_classifier import aggregate_claim_scores
    from src.selection.selector import select_claims
    if config.relation_type == "learned":
        from src.graph.learned_relation_inference import build_evidence_graph
    else:
        from src.graph.relation_classifier import build_evidence_graph

    claims = get_claims_for_sample(sample)
    evidence_pool = sample.get("evidence_pool", [])

    # Build relation graph
    graph = build_evidence_graph(claims, evidence_pool)
    claim_scores = aggregate_claim_scores(claims, graph)

    # Apply selector
    thresholds = get_selector_thresholds(config)

    result = select_claims(
        claim_scores,
        thresholds=thresholds,
        strategy=config.selector_strategy,
        evidence_pool=evidence_pool,
        sample_metadata=sample,
    )

    # Map trust_certificate to trust_certificate_pred for evaluation
    if "trust_certificate" in result and "trust_certificate_pred" not in result:
        result["trust_certificate_pred"] = result["trust_certificate"]

    return result


def get_selector_thresholds(config: AblationConfig) -> Dict:
    if config.selector_strategy == "threshold_only":
        return dict(THRESHOLD_ONLY_TUNED_THRESHOLDS)
    return dict(FULL_SELECTOR_BASE_THRESHOLDS)


def get_claims_for_sample(sample: Dict) -> List[Dict]:
    """Use dataset-provided claims when available to avoid re-decomposition drift."""
    claims = sample.get("claims")
    if claims:
        from src.claims.templates import enrich_existing_claims

        return enrich_existing_claims(
            claims,
            sample.get("question", ""),
            question_en=sample.get("question_en", ""),
        )

    from src.claims.templates import decompose_question

    question = sample.get("question", "")
    question_en = sample.get("question_en", "")
    return decompose_question(question, question_en=question_en)


def generate_ablation_table(results: Dict, output_dir: str):
    """Generate formatted ablation table.

    Args:
        results: Dict from run_ablation_study
        output_dir: Directory to save table
    """
    lines = []
    lines.append("=" * 80)
    lines.append("ABLATION STUDY RESULTS")
    lines.append("=" * 80)
    lines.append("")

    # Header
    header = f"{'Configuration':<30} {'UCCR':>8} {'PAU':>8} {'F1':>8} {'Acc':>8}"
    lines.append(header)
    lines.append("-" * 80)

    # Sort by configuration name
    sorted_configs = sorted(results.items(), key=lambda x: x[0])

    for config_name, metrics in sorted_configs:
        row = (
            f"{config_name:<30} "
            f"{metrics['uccr_micro']:>8.4f} "
            f"{metrics['pau_micro']:>8.4f} "
            f"{metrics['f1']:>8.4f} "
            f"{metrics['action_accuracy']:>8.4f}"
        )
        lines.append(row)

    lines.append("=" * 80)
    lines.append("")
    lines.append("Legend:")
    lines.append("  UCCR = Unsupported Critical Claim Rate (lower is better)")
    lines.append("  PAU  = Partial Answer Utility (higher is better)")
    lines.append("  F1   = Claim-level F1 score")
    lines.append("  Acc  = Action-level accuracy")

    table_text = "\n".join(lines)
    print("\n" + table_text)

    # Save to file
    table_path = os.path.join(output_dir, "ablation_table.txt")
    with open(table_path, 'w', encoding='utf-8') as f:
        f.write(table_text)

    print(f"\nTable saved to: {table_path}")


if __name__ == "__main__":
    import sys

    print("Ablation Study Script")
    print("=" * 60)

    # Example usage
    if len(sys.argv) > 1:
        data_path = sys.argv[1]
        output_dir = sys.argv[2] if len(sys.argv) > 2 else "outputs/ablation"

        print(f"Data: {data_path}")
        print(f"Output: {output_dir}")

        results = run_ablation_study(data_path, output_dir)

        print("\n[SUCCESS] Ablation study complete")
    else:
        print("\nUsage:")
        print("  python scripts/run_ablation_study.py <data_path> [output_dir]")
        print("\nExample:")
        print("  python scripts/run_ablation_study.py data/test.jsonl outputs/ablation")
