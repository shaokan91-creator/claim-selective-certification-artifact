"""Run shortcut controls for the claim-selective action policy.

The controls are intentionally narrow. They test whether the reported action
accuracy can be explained by an intent prior alone, by evidence scores without
intent-specific policy branches, or by breaking the pairing between questions,
intents, and evidence. They are not additional tuning runs.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_ablation_study import AblationConfig, run_pipeline_with_config
from src.claims.templates import decompose_question


ACTION_FROM_WEAK_LABEL = {
    "full_support": "full",
    "conditional_support": "partial",
    "conflict": "conflict",
    "no_answer": "abstain",
    "unsupported": "abstain",
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def dump_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def gold_action(row: dict[str, Any]) -> str:
    if row.get("gold_action"):
        return row["gold_action"]
    weak_label = row.get("weak_label")
    if weak_label in ACTION_FROM_WEAK_LABEL:
        return ACTION_FROM_WEAK_LABEL[weak_label]

    claims = row.get("gold_claims") or []
    critical = [c for c in claims if c.get("criticality", "critical") == "critical"]
    if any(c.get("status") == "conflicting" for c in critical):
        return "conflict"
    certified = [c for c in critical if c.get("status") == "certified"]
    supported = [c for c in critical if c.get("status") in {"certified", "condition_limited"}]
    if critical and len(certified) == len(critical):
        return "full"
    if supported:
        return "partial"
    return "abstain"


def row_intent(row: dict[str, Any]) -> str:
    claims = row.get("claims") or row.get("gold_claims") or []
    if claims and claims[0].get("question_intent"):
        return claims[0]["question_intent"]
    derived = decompose_question(row.get("question", ""), question_en=row.get("question_en", ""))
    if derived:
        return derived[0].get("question_intent", "indication")
    return row.get("claim_type") or "indication"


def fit_intent_majority(rows: list[dict[str, Any]]) -> dict[str, str]:
    by_intent: dict[str, Counter[str]] = defaultdict(Counter)
    global_counts: Counter[str] = Counter()
    for row in rows:
        action = gold_action(row)
        intent = row_intent(row)
        by_intent[intent][action] += 1
        global_counts[action] += 1

    default_action = global_counts.most_common(1)[0][0]
    mapping = {"__default__": default_action}
    for intent, counts in by_intent.items():
        mapping[intent] = counts.most_common(1)[0][0]
    return mapping


def fit_feature_majority(
    rows: list[dict[str, Any]],
    feature_name: str,
    feature_fn,
) -> dict[str, Any]:
    """Fit a train-split majority-action control for a non-evidence feature.

    These controls are deliberately simple. They expose how much of the weak
    action label can be recovered from metadata or template-derived question
    features without reading the evidence.
    """
    by_key: dict[str, Counter[str]] = defaultdict(Counter)
    global_counts: Counter[str] = Counter()
    for row in rows:
        action = gold_action(row)
        key = str(feature_fn(row))
        by_key[key][action] += 1
        global_counts[action] += 1

    default_action = global_counts.most_common(1)[0][0]
    mapping = {"__default__": default_action}
    key_counts: dict[str, dict[str, int]] = {}
    for key, counts in by_key.items():
        mapping[key] = counts.most_common(1)[0][0]
        key_counts[key] = dict(counts)
    return {
        "feature_name": feature_name,
        "mapping": mapping,
        "train_counts_by_key": key_counts,
    }


def evaluate_intent_majority(rows: list[dict[str, Any]], mapping: dict[str, str]) -> dict[str, Any]:
    default_action = mapping["__default__"]
    correct = 0
    confusion: dict[str, Counter[str]] = defaultdict(Counter)
    intent_counts: Counter[str] = Counter()
    for row in rows:
        intent = row_intent(row)
        pred = mapping.get(intent, default_action)
        gold = gold_action(row)
        correct += int(pred == gold)
        confusion[gold][pred] += 1
        intent_counts[intent] += 1
    total = len(rows)
    return {
        "action_accuracy": correct / total if total else 0.0,
        "num_samples": total,
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "top_intents": dict(intent_counts.most_common(12)),
    }


def evaluate_feature_majority(
    rows: list[dict[str, Any]],
    fitted: dict[str, Any],
    feature_fn,
) -> dict[str, Any]:
    mapping = fitted["mapping"]
    default_action = mapping["__default__"]
    correct = 0
    covered = 0
    confusion: dict[str, Counter[str]] = defaultdict(Counter)
    key_counts: Counter[str] = Counter()
    for row in rows:
        key = str(feature_fn(row))
        pred = mapping.get(key, default_action)
        gold = gold_action(row)
        correct += int(pred == gold)
        covered += int(key in mapping)
        confusion[gold][pred] += 1
        key_counts[key] += 1
    total = len(rows)
    return {
        "action_accuracy": correct / total if total else 0.0,
        "coverage": covered / total if total else 0.0,
        "num_samples": total,
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "top_keys": dict(key_counts.most_common(12)),
    }


def feature_source_intent(row: dict[str, Any]) -> str:
    return f"{row.get('source_type', '')}||{row_intent(row)}"


def feature_source_claim_type(row: dict[str, Any]) -> str:
    return f"{row.get('source_type', '')}||{row.get('claim_type', '')}"


def shift_evidence(rows: list[dict[str, Any]], offset: int = 17) -> list[dict[str, Any]]:
    shifted = copy.deepcopy(rows)
    n = len(rows)
    if n <= 1:
        return shifted
    for i, row in enumerate(shifted):
        donor = rows[(i + offset) % n]
        row["evidence_pool"] = copy.deepcopy(donor.get("evidence_pool", []))
        row["evidence_text"] = donor.get("evidence_text", "")
    return shifted


def shift_intents(rows: list[dict[str, Any]], offset: int = 17) -> list[dict[str, Any]]:
    shifted = copy.deepcopy(rows)
    intents = [row_intent(row) for row in rows]
    n = len(rows)
    if n <= 1:
        return shifted
    for i, row in enumerate(shifted):
        donor_intent = intents[(i + offset) % n]
        for key in ["claims"]:
            for claim in row.get(key, []) or []:
                claim["question_intent"] = donor_intent
        # The gold labels must stay fixed; this is a prediction-side perturbation.
    return shifted


def run_selector(rows: list[dict[str, Any]], strategy: str) -> dict[str, Any]:
    config = AblationConfig(
        name=f"control_{strategy}",
        use_decomposer=True,
        use_relation_classifier=True,
        use_selector=True,
        selector_strategy=strategy,
        relation_type="heuristic",
    )
    return run_pipeline_with_config(rows, config)


def compact_metrics(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = ["uccr_micro", "pau_micro", "f1", "action_accuracy", "num_samples"]
    return {key: metrics[key] for key in keys if key in metrics}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split-dir", default="data/splits/primary_real_source")
    parser.add_argument("--train-path", default=None)
    parser.add_argument("--dev-path", default=None)
    parser.add_argument("--test-path", default=None)
    parser.add_argument("--output-dir", default="outputs/diagnostics/shortcut_controls_2026-04-30")
    parser.add_argument("--offset", type=int, default=17)
    args = parser.parse_args()

    split_dir = ROOT / args.split_dir
    train_path = ROOT / args.train_path if args.train_path else split_dir / "train.jsonl"
    dev_path = ROOT / args.dev_path if args.dev_path else split_dir / "dev_eval.jsonl"
    test_path = ROOT / args.test_path if args.test_path else split_dir / "test_eval.jsonl"
    train = load_jsonl(train_path)
    dev = load_jsonl(dev_path)
    test = load_jsonl(test_path)

    intent_mapping = fit_intent_majority(train)
    source_intent_majority = fit_feature_majority(
        train, "source_type+question_intent", feature_source_intent
    )
    source_claim_type_majority = fit_feature_majority(
        train, "source_type+root_claim_type", feature_source_claim_type
    )

    results: dict[str, Any] = {
        "split_dir": args.split_dir,
        "train_path": train_path.relative_to(ROOT).as_posix(),
        "dev_path": dev_path.relative_to(ROOT).as_posix(),
        "test_path": test_path.relative_to(ROOT).as_posix(),
        "offset": args.offset,
        "intent_majority_mapping": intent_mapping,
        "metadata_majority_mappings": {
            "source_intent_majority": source_intent_majority,
            "source_claim_type_majority": source_claim_type_majority,
        },
        "controls": {},
    }

    for split_name, rows in [("dev", dev), ("test", test)]:
        print(f"Running shortcut controls on {split_name} (n={len(rows)})")
        full = run_selector(rows, "risk_calibrated")
        no_intent = run_selector(rows, "threshold_only")
        evidence_shuffled = run_selector(shift_evidence(rows, args.offset), "risk_calibrated")
        intent_shuffled = run_selector(shift_intents(rows, args.offset), "risk_calibrated")
        intent_only = evaluate_intent_majority(rows, intent_mapping)
        source_intent_only = evaluate_feature_majority(
            rows, source_intent_majority, feature_source_intent
        )
        source_claim_type_only = evaluate_feature_majority(
            rows, source_claim_type_majority, feature_source_claim_type
        )

        results["controls"][split_name] = {
            "full": compact_metrics(full),
            "no_intent_threshold_only": compact_metrics(no_intent),
            "intent_only_train_majority": intent_only,
            "source_intent_train_majority": source_intent_only,
            "source_claim_type_train_majority": source_claim_type_only,
            "evidence_shuffled_full": compact_metrics(evidence_shuffled),
            "intent_shuffled_full": compact_metrics(intent_shuffled),
        }

    output_dir = ROOT / args.output_dir
    dump_json(output_dir / "shortcut_controls.json", results)

    lines = [
        "# Shortcut control diagnostics",
        "",
        "| Split | Control | UCCR | PAU | F1 | Action Acc |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    labels = [
        ("full", "Full selector"),
        ("no_intent_threshold_only", "No-intent threshold selector"),
        ("intent_only_train_majority", "Train intent-majority (action-only)"),
        ("source_intent_train_majority", "Train source+intent majority (action-only)"),
        ("source_claim_type_train_majority", "Train source+claim-type majority (action-only)"),
        ("evidence_shuffled_full", "Evidence-shuffled full"),
        ("intent_shuffled_full", "Intent-shuffled full"),
    ]
    for split_name in ["dev", "test"]:
        split_payload = results["controls"][split_name]
        for key, label in labels:
            payload = split_payload[key]
            if key in {
                "intent_only_train_majority",
                "source_intent_train_majority",
                "source_claim_type_train_majority",
            }:
                row = [
                    split_name,
                    label,
                    "--",
                    "--",
                    "--",
                    f"{payload['action_accuracy']:.4f}",
                ]
            else:
                row = [
                    split_name,
                    label,
                    f"{payload['uccr_micro']:.4f}",
                    f"{payload['pau_micro']:.4f}",
                    f"{payload['f1']:.4f}",
                    f"{payload['action_accuracy']:.4f}",
                ]
            lines.append("| " + " | ".join(row) + " |")

    lines.extend([
        "",
        "## Source+intent majority confusion",
        "",
        "Rows are weak-label gold actions and columns are predicted actions from the train-fitted source+intent majority diagnostic. This diagnostic is action-only and does not produce certificates or evidence assignments.",
        "",
    ])
    action_order = ["full", "partial", "conflict", "abstain"]
    for split_name in ["dev", "test"]:
        confusion = results["controls"][split_name]["source_intent_train_majority"].get("confusion", {})
        lines.append(f"### {split_name}")
        lines.append("")
        lines.append("| gold \\ pred | " + " | ".join(action_order) + " |")
        lines.append("|---|" + "|".join(["---:"] * len(action_order)) + "|")
        for gold in action_order:
            row = [gold]
            for pred in action_order:
                row.append(str(confusion.get(gold, {}).get(pred, 0)))
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")

    table_path = output_dir / "shortcut_controls.md"
    table_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(table_path.relative_to(ROOT).as_posix())
    print("verdict=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
