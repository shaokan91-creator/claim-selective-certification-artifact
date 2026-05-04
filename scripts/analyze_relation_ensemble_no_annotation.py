"""Dev-only relation ensemble diagnostic for the no-annotation track.

This script tests whether existing relation scorers have useful complementarity
without using manual annotation or tuning on the test regression split.

Protocol:
- Build heuristic / learned / NLI claim scores for dev and test.
- Search ensemble weights on dev only.
- Select the best dev operating point under a safety-first rule:
  UCCR=0, then max Action Accuracy, then PAU, then F1.
- Apply that single selected ensemble to test regression once.

The output is diagnostic evidence, not expert validation.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import get_claims_for_sample
from src.graph.relation_classifier import aggregate_claim_scores
from src.metrics.pau import compute_pau_batch
from src.metrics.standard_metrics import compute_all_standard_metrics
from src.metrics.uccr import compute_uccr_batch
from src.selection.paper_thresholds import FULL_SELECTOR_BASE_THRESHOLDS
from src.selection.selector import select_claims


SPLITS = {
    "dev": "data/splits/primary_real_source/dev_eval.jsonl",
    "test_regression": "data/splits/primary_real_source/test_eval.jsonl",
}

SCORERS = ("heuristic", "learned", "nli")
SCORE_KEYS = ("support_score", "conflict_score", "limitation_score")


@dataclass(frozen=True)
class WeightCandidate:
    heuristic: float
    learned: float
    nli: float

    def as_dict(self) -> dict[str, float]:
        return {
            "heuristic": self.heuristic,
            "learned": self.learned,
            "nli": self.nli,
        }

    def label(self) -> str:
        return f"h{self.heuristic:.2f}_l{self.learned:.2f}_n{self.nli:.2f}"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_graph(scorer: str, claims: list[dict[str, Any]], evidence_pool: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if scorer == "heuristic":
        from src.graph.relation_classifier import build_evidence_graph
    elif scorer == "learned":
        from src.graph.learned_relation_inference import build_evidence_graph
    elif scorer == "nli":
        from src.graph.nli_relation_inference import build_evidence_graph
    else:
        raise ValueError(f"unknown scorer: {scorer}")
    return build_evidence_graph(claims, evidence_pool)


def compute_scorer_scores(sample: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    claims = get_claims_for_sample(sample)
    evidence_pool = sample.get("evidence_pool", [])
    return {
        scorer: aggregate_claim_scores(claims, build_graph(scorer, claims, evidence_pool))
        for scorer in SCORERS
    }


def merge_evidence_ids(
    scores_by_scorer: dict[str, list[dict[str, Any]]],
    claim_idx: int,
    key: str,
) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for scorer in SCORERS:
        for evidence_id in scores_by_scorer[scorer][claim_idx].get(key, []):
            if evidence_id not in seen:
                seen.add(evidence_id)
                merged.append(evidence_id)
    return merged


def combine_claim_scores(
    scores_by_scorer: dict[str, list[dict[str, Any]]],
    weights: WeightCandidate,
) -> list[dict[str, Any]]:
    weight_map = weights.as_dict()
    base_scores = scores_by_scorer["heuristic"]
    combined: list[dict[str, Any]] = []

    for claim_idx, base in enumerate(base_scores):
        row = dict(base)
        for score_key in SCORE_KEYS:
            row[score_key] = round(
                sum(
                    weight_map[scorer] * float(scores_by_scorer[scorer][claim_idx].get(score_key, 0.0))
                    for scorer in SCORERS
                ),
                4,
            )
        row["miss_score"] = round(1.0 - float(row["support_score"]), 4)
        row["support_evidence_ids"] = merge_evidence_ids(scores_by_scorer, claim_idx, "support_evidence_ids")
        row["conflict_evidence_ids"] = merge_evidence_ids(scores_by_scorer, claim_idx, "conflict_evidence_ids")
        row["limitation_evidence_ids"] = merge_evidence_ids(scores_by_scorer, claim_idx, "limitation_evidence_ids")
        row["ensemble_weights"] = weight_map
        combined.append(row)
    return combined


def select_from_scores(claim_scores: list[dict[str, Any]]) -> dict[str, Any]:
    result = select_claims(
        claim_scores,
        thresholds=dict(FULL_SELECTOR_BASE_THRESHOLDS),
        strategy="risk_calibrated",
    )
    if "trust_certificate" in result and "trust_certificate_pred" not in result:
        result["trust_certificate_pred"] = result["trust_certificate"]
    return result


def metric_bundle(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, float]:
    uccr = compute_uccr_batch(samples, predictions)
    pau = compute_pau_batch(samples, predictions)
    standard = compute_all_standard_metrics(samples, predictions)
    return {
        "uccr_micro": uccr["uccr_micro"],
        "pau_micro": pau["pau_micro"],
        "f1": standard["claim_level"]["f1"],
        "action_accuracy": standard["action_level"]["accuracy"],
    }


def run_weight(
    samples: list[dict[str, Any]],
    precomputed_scores: list[dict[str, list[dict[str, Any]]]],
    weights: WeightCandidate,
) -> tuple[dict[str, float], list[dict[str, Any]]]:
    predictions = [
        select_from_scores(combine_claim_scores(scores_by_scorer, weights))
        for scores_by_scorer in precomputed_scores
    ]
    return metric_bundle(samples, predictions), predictions


def weight_grid(step: float = 0.25) -> list[WeightCandidate]:
    values = [round(i * step, 4) for i in range(int(1 / step) + 1)]
    candidates: list[WeightCandidate] = []
    for heuristic, learned, nli in product(values, repeat=3):
        if abs((heuristic + learned + nli) - 1.0) < 1e-9:
            candidates.append(WeightCandidate(heuristic, learned, nli))
    return candidates


def selection_key(metrics: dict[str, float], weights: WeightCandidate) -> tuple[Any, ...]:
    # Prefer safe dev points first; then action behavior; then utility / F1.
    # The last terms prefer simpler mixtures when metrics tie.
    is_safe = metrics["uccr_micro"] == 0.0
    nonzero_components = sum(1 for value in weights.as_dict().values() if value > 0.0)
    return (
        is_safe,
        -metrics["uccr_micro"],
        metrics["action_accuracy"],
        metrics["pau_micro"],
        metrics["f1"],
        -nonzero_components,
        weights.heuristic,
    )


def best_dev_candidate(
    samples: list[dict[str, Any]],
    precomputed_scores: list[dict[str, list[dict[str, Any]]]],
) -> tuple[WeightCandidate, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    best: tuple[tuple[Any, ...], WeightCandidate] | None = None
    for weights in weight_grid():
        metrics, _ = run_weight(samples, precomputed_scores, weights)
        row = {
            "weights": weights.as_dict(),
            "label": weights.label(),
            **metrics,
        }
        rows.append(row)
        key = selection_key(metrics, weights)
        if best is None or key > best[0]:
            best = (key, weights)

    assert best is not None
    return best[1], rows


def single_scorer_weights(scorer: str) -> WeightCandidate:
    if scorer == "heuristic":
        return WeightCandidate(1.0, 0.0, 0.0)
    if scorer == "learned":
        return WeightCandidate(0.0, 1.0, 0.0)
    if scorer == "nli":
        return WeightCandidate(0.0, 0.0, 1.0)
    raise ValueError(scorer)


def disagreement_summary(
    samples: list[dict[str, Any]],
    baseline_predictions: list[dict[str, Any]],
    ensemble_predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    buckets = {
        "both_correct": 0,
        "baseline_only_correct": 0,
        "ensemble_only_correct": 0,
        "both_wrong": 0,
    }
    for idx, (sample, baseline, ensemble) in enumerate(zip(samples, baseline_predictions, ensemble_predictions)):
        gold = sample.get("gold_action", "UNKNOWN")
        baseline_action = baseline.get("final_action", "UNKNOWN")
        ensemble_action = ensemble.get("final_action", "UNKNOWN")
        baseline_correct = baseline_action == gold
        ensemble_correct = ensemble_action == gold
        if baseline_correct and ensemble_correct:
            buckets["both_correct"] += 1
        elif baseline_correct and not ensemble_correct:
            buckets["baseline_only_correct"] += 1
        elif ensemble_correct and not baseline_correct:
            buckets["ensemble_only_correct"] += 1
        else:
            buckets["both_wrong"] += 1
        if baseline_action != ensemble_action or baseline_correct != ensemble_correct:
            rows.append(
                {
                    "index": idx,
                    "source_type": sample.get("source_type", "UNKNOWN"),
                    "claim_type": sample.get("claim_type", "UNKNOWN"),
                    "gold_action": gold,
                    "baseline_action": baseline_action,
                    "ensemble_action": ensemble_action,
                    "baseline_correct": baseline_correct,
                    "ensemble_correct": ensemble_correct,
                    "question_en": sample.get("question_en", ""),
                    "question": sample.get("question", ""),
                }
            )
    return {
        "buckets": buckets,
        "disagreement_count": len(rows),
        "examples": rows[:30],
    }


def fmt(value: float) -> str:
    return f"{value:.4f}"


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Relation Ensemble Diagnostic Without Manual Annotation")
    lines.append("")
    lines.append("This diagnostic searches relation-scorer ensemble weights on dev only and applies the selected weights once to the test regression split. It is not human validation and does not use `data/annotation/`.")
    lines.append("")
    lines.append("## Selected Dev Candidate")
    lines.append("")
    selected = report["selected_dev_candidate"]
    lines.append(f"- selected weights: `{json.dumps(selected['weights'])}`")
    lines.append("- selection rule: dev UCCR=0, then maximize Action Accuracy, PAU, and F1.")
    lines.append("")
    lines.append("## Metrics")
    lines.append("")
    lines.append("| split | method | weights | UCCR | PAU | F1 | Action Acc |")
    lines.append("|---|---|---|---:|---:|---:|---:|")
    for split_name, split in report["splits"].items():
        for method, payload in split["methods"].items():
            metrics = payload["metrics"]
            lines.append(
                f"| {split_name} | {method} | `{json.dumps(payload['weights'])}` | "
                f"{fmt(metrics['uccr_micro'])} | {fmt(metrics['pau_micro'])} | "
                f"{fmt(metrics['f1'])} | {fmt(metrics['action_accuracy'])} |"
            )
    lines.append("")
    lines.append("## Dev Grid Top Candidates")
    lines.append("")
    lines.append("| rank | weights | UCCR | PAU | F1 | Action Acc |")
    lines.append("|---:|---|---:|---:|---:|---:|")
    for rank, row in enumerate(report["dev_grid_top"], start=1):
        lines.append(
            f"| {rank} | `{json.dumps(row['weights'])}` | {fmt(row['uccr_micro'])} | "
            f"{fmt(row['pau_micro'])} | {fmt(row['f1'])} | {fmt(row['action_accuracy'])} |"
        )
    lines.append("")
    lines.append("## Test Regression Disagreements vs Heuristic")
    lines.append("")
    comparison = report["splits"]["test_regression"]["ensemble_vs_heuristic"]
    buckets = comparison["buckets"]
    lines.append(
        f"- both correct: `{buckets['both_correct']}`; heuristic only: `{buckets['baseline_only_correct']}`; "
        f"ensemble only: `{buckets['ensemble_only_correct']}`; both wrong: `{buckets['both_wrong']}`; "
        f"disagreements: `{comparison['disagreement_count']}`"
    )
    lines.append("")
    lines.append("| idx | source | claim_type | gold | heuristic | ensemble | question_en |")
    lines.append("|---:|---|---|---|---|---|---|")
    for row in comparison["examples"][:20]:
        question = (row.get("question_en") or row.get("question") or "").replace("|", " ")
        if len(question) > 90:
            question = question[:87] + "..."
        lines.append(
            f"| {row['index']} | {row['source_type']} | {row['claim_type']} | "
            f"{row['gold_action']} | {row['baseline_action']} | {row['ensemble_action']} | {question} |"
        )
    lines.append("")
    lines.append("## Interpretation Guardrails")
    lines.append("")
    lines.append("- Dev chooses the weights; test regression is not used for tuning.")
    lines.append("- If the selected ensemble does not beat the heuristic test row, that is useful negative evidence against naive score fusion.")
    lines.append("- Any future stronger variant must keep the same no-test-tuning discipline.")
    return "\n".join(lines) + "\n"


def analyze() -> dict[str, Any]:
    samples_by_split = {name: load_jsonl(ROOT / path) for name, path in SPLITS.items()}
    scores_by_split = {
        name: [compute_scorer_scores(sample) for sample in samples]
        for name, samples in samples_by_split.items()
    }

    best_weights, dev_grid = best_dev_candidate(samples_by_split["dev"], scores_by_split["dev"])
    dev_grid_sorted = sorted(
        dev_grid,
        key=lambda row: selection_key(
            {
                "uccr_micro": row["uccr_micro"],
                "action_accuracy": row["action_accuracy"],
                "pau_micro": row["pau_micro"],
                "f1": row["f1"],
            },
            WeightCandidate(**row["weights"]),
        ),
        reverse=True,
    )

    report: dict[str, Any] = {
        "protocol": {
            "selection_split": "dev",
            "test_policy": "apply selected dev weights once",
            "weight_grid_step": 0.25,
            "manual_annotation_used": False,
        },
        "selected_dev_candidate": {
            "weights": best_weights.as_dict(),
            "label": best_weights.label(),
        },
        "dev_grid_top": dev_grid_sorted[:15],
        "splits": {},
    }

    for split_name, samples in samples_by_split.items():
        split_scores = scores_by_split[split_name]
        methods: dict[str, Any] = {}
        predictions_by_method: dict[str, list[dict[str, Any]]] = {}
        for method_name, weights in [
            ("heuristic", single_scorer_weights("heuristic")),
            ("learned", single_scorer_weights("learned")),
            ("nli", single_scorer_weights("nli")),
            ("selected_ensemble", best_weights),
        ]:
            metrics, predictions = run_weight(samples, split_scores, weights)
            methods[method_name] = {
                "weights": weights.as_dict(),
                "metrics": metrics,
            }
            predictions_by_method[method_name] = predictions
        report["splits"][split_name] = {
            "n": len(samples),
            "methods": methods,
            "ensemble_vs_heuristic": disagreement_summary(
                samples,
                predictions_by_method["heuristic"],
                predictions_by_method["selected_ensemble"],
            ),
        }
    return report


def main() -> int:
    output_dir = ROOT / "outputs" / "diagnostics" / "relation_ensemble_no_annotation_2026-04-25"
    output_dir.mkdir(parents=True, exist_ok=True)

    report = analyze()
    (output_dir / "relation_ensemble_no_annotation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )
    (output_dir / "relation_ensemble_no_annotation.md").write_text(
        render_markdown(report),
        encoding="utf-8-sig",
    )

    selected = report["selected_dev_candidate"]["weights"]
    print(f"selected_dev_weights={json.dumps(selected)}")
    for split_name, split in report["splits"].items():
        heuristic = split["methods"]["heuristic"]["metrics"]["action_accuracy"]
        ensemble = split["methods"]["selected_ensemble"]["metrics"]["action_accuracy"]
        print(
            f"{split_name}: heuristic_action_acc={heuristic:.4f} "
            f"selected_ensemble_action_acc={ensemble:.4f} "
            f"delta={ensemble - heuristic:.4f}"
        )
    print(f"output_dir={output_dir.relative_to(ROOT)}")
    print("verdict=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
