from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"


def read_json(path: str) -> Any:
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def fmt(value: float) -> str:
    return f"{value:.4f}"


def load_paper_text() -> str:
    paths = [
        PAPER / "main.tex",
        PAPER / "sections" / "01_introduction.tex",
        PAPER / "sections" / "03_problem_formulation.tex",
        PAPER / "sections" / "04_method.tex",
        PAPER / "sections" / "05_experiments.tex",
        PAPER / "sections" / "06_results.tex",
        PAPER / "sections" / "07_discussion.tex",
        PAPER / "sections" / "08_limitations.tex",
        PAPER / "sections" / "09_conclusion.tex",
        PAPER / "sections" / "09_appendix.tex",
    ]
    return "\n".join(path.read_text(encoding="utf-8") for path in paths)


def require(text: str, needle: str, label: str, failures: list[str]) -> None:
    if needle not in text:
        failures.append(f"missing {label}: {needle}")


def require_absent(text: str, pattern: str, label: str, failures: list[str]) -> None:
    if re.search(pattern, text):
        failures.append(f"forbidden {label}: {pattern}")


def audit_main_ablation(text: str, failures: list[str]) -> None:
    dev = read_json(
        "outputs/regression_checks/primary_real_source_dev_ablation/ablation_results.json"
    )["5_full_risk_calibrated"]
    test = read_json(
        "outputs/regression_checks/primary_real_source_test_ablation/ablation_results.json"
    )["5_full_risk_calibrated"]
    for split, payload in [("dev", dev), ("test", test)]:
        for key, metric in [
            ("UCCR", "uccr_micro"),
            ("PAU", "pau_micro"),
            ("F1", "f1"),
            ("Action Acc", "action_accuracy"),
        ]:
            require(text, fmt(payload[metric]), f"main ablation {split} {key}", failures)


def audit_baselines(text: str, failures: list[str]) -> None:
    payload = read_json("outputs/baselines/current_clean_mainline/baseline_package.json")
    methods = [
        "vanilla_answer",
        "binary_answer_abstain",
        "verifier_only",
        "citation_only",
        "pragaura_style_proxy",
        "claim_selective_nli_relation",
        "claim_selective_learned_relation",
        "claim_selective_full",
    ]
    for split in ["dev", "test_regression"]:
        for method in methods:
            metrics = payload[split][method]
            for metric in ["uccr_micro", "pau_micro", "f1", "action_accuracy"]:
                require(text, fmt(metrics[metric]), f"baseline {split} {method} {metric}", failures)


def audit_shortcut_controls(text: str, failures: list[str]) -> None:
    payload = read_json("outputs/diagnostics/shortcut_controls_2026-04-30/shortcut_controls.json")
    for split in ["dev", "test"]:
        controls = payload["controls"][split]
        for method in [
            "full",
            "no_intent_threshold_only",
            "intent_only_train_majority",
            "evidence_shuffled_full",
            "intent_shuffled_full",
        ]:
            metrics = controls[method]
            require(
                text,
                fmt(metrics["action_accuracy"]),
                f"shortcut control {split} {method} action_accuracy",
                failures,
            )


def audit_bootstrap_and_verification(text: str, failures: list[str]) -> None:
    for path in [
        "outputs/statistics/dev_bootstrap_intervals.json",
        "outputs/statistics/test_bootstrap_intervals.json",
        "outputs/verification/uccr_zero_event_bounds_2026-04-25/uccr_zero_event_bounds.json",
        "outputs/verification/selector_sensitivity_2026-04-25/selector_sensitivity.json",
    ]:
        payload_text = (ROOT / path).read_text(encoding="utf-8-sig")
        for number in sorted(set(re.findall(r"\b\d+\.\d{4}\b", payload_text))):
            # Only require paper-facing rounded values, not every raw float from JSON.
            if number in {"0.0000", "1.0000"}:
                continue
            require(text, number, f"verification number from {path}", failures)


def audit_required_clarifications(text: str, failures: list[str]) -> None:
    require(
        text,
        "swaps the relation module while retaining the same intent-aware selector",
        "learned relation baseline module-swap clarification",
        failures,
    )
    require(
        text,
        "Claim-selective NLI, learned-relation, and full-system rows use the native",
        "claim-selective baseline action-space clarification",
        failures,
    )
    require(
        text,
        "A controlled relation-module comparison shows",
        "learned relation-module comparison clarification",
        failures,
    )
    require(
        text,
        "scoped source-family priors",
        "source-family prior disclosure",
        failures,
    )


def audit_source_overlap(text: str, failures: list[str]) -> None:
    payload = read_json("outputs/diagnostics/source_overlap_audit/source_overlap_audit.json")
    required_numbers = set()
    for row in payload["overlap_rates"]["train -> dev_eval"]:
        if row["key"] in {"source_url", "evidence_text"}:
            required_numbers.add(fmt(row["overlap_rate"]))
            required_numbers.add(str(row["overlap_count"]))
    for row in payload["overlap_rates"]["train -> test_eval"]:
        if row["key"] in {"source_url", "evidence_text"}:
            required_numbers.add(fmt(row["overlap_rate"]))
            required_numbers.add(str(row["overlap_count"]))
    for split in ["dev_eval", "test_eval"]:
        novelty = payload["novelty_slice_metrics"][split]["source_url_novel"]
        required_numbers.add(str(novelty["n"]))
        required_numbers.add(fmt(novelty["action_accuracy"]))
    for number in sorted(required_numbers):
        require(text, number, f"source-overlap audit number {number}", failures)


def audit_source_novel_holdout(text: str, failures: list[str]) -> None:
    manifest = read_json("data/eval_slices/source_url_and_evidence_text_novel/manifest.json")
    dev = read_json("outputs/diagnostics/source_novel_dev_ablation/ablation_results.json")
    test = read_json("outputs/diagnostics/source_novel_test_ablation/ablation_results.json")
    dev_diag = read_json("outputs/diagnostics/source_novel_dev_slice_diagnostics.json")
    test_diag = read_json("outputs/diagnostics/source_novel_test_slice_diagnostics.json")
    baselines = read_json("outputs/diagnostics/source_novel_baselines/baseline_package.json")
    shortcuts = read_json("outputs/diagnostics/source_novel_shortcut_controls/shortcut_controls.json")
    slices = [
        ("dev", manifest["counts"]["dev_eval"], dev, baselines["dev"], shortcuts["controls"]["dev"]),
        (
            "test",
            manifest["counts"]["test_eval"],
            test,
            baselines["test_regression"],
            shortcuts["controls"]["test"],
        ),
    ]
    for split, count, ablation, baseline_rows, shortcut_rows in slices:
        require(text, str(count), f"source-novel {split} count", failures)
        for config in [
            "4_plus_threshold_selector",
            "5_full_risk_calibrated",
            "5b_full_with_learned",
        ]:
            metrics = ablation[config]
            for metric in ["uccr_micro", "pau_micro", "f1", "action_accuracy"]:
                require(
                    text,
                    fmt(metrics[metric]),
                    f"source-novel {split} {config} {metric}",
                    failures,
                )
        for method in ["claim_selective_nli_relation", "claim_selective_full"]:
            metrics = baseline_rows[method]
            for metric in ["pau_micro", "f1", "action_accuracy"]:
                require(
                    text,
                    fmt(metrics[metric]),
                    f"source-novel {split} baseline {method} {metric}",
                    failures,
                )
        for method in [
            "source_intent_train_majority",
            "source_claim_type_train_majority",
            "evidence_shuffled_full",
        ]:
            require(
                text,
                fmt(shortcut_rows[method]["action_accuracy"]),
                f"source-novel {split} shortcut {method} action_accuracy",
                failures,
            )
    require(
        text,
        "source/evidence-novel holdout",
        "source-novel holdout wording",
        failures,
    )
    require(
        text,
        "evaluates source/evidence novelty alongside the primary split",
        "source-novel boundary wording",
        failures,
    )
    for split, diag in [("dev", dev_diag), ("test", test_diag)]:
        by_source = diag["by_source_type"]
        for source in ["fda_faers", "pubmed_literature", "pubmedqa"]:
            metrics = by_source[source]
            require(text, str(metrics["num_samples"]), f"source-novel {split} {source} count", failures)
            require(
                text,
                fmt(metrics["action_accuracy"]),
                f"source-novel {split} {source} action accuracy",
                failures,
            )
        non_pubmedqa_n = sum(
            metrics["num_samples"]
            for source, metrics in by_source.items()
            if source != "pubmedqa"
        )
        non_pubmedqa_correct = sum(
            round(metrics["num_samples"] * metrics["action_accuracy"])
            for source, metrics in by_source.items()
            if source != "pubmedqa"
        )
        require(text, str(non_pubmedqa_n), f"source-novel {split} non-PubMedQA count", failures)
        require(
            text,
            fmt(non_pubmedqa_correct / non_pubmedqa_n),
            f"source-novel {split} non-PubMedQA action accuracy",
            failures,
        )
    require(
        text,
        "Non-PubMedQA aggregate",
        "source-novel non-PubMedQA aggregate wording",
        failures,
    )


def audit_abstain_source_missing(text: str, failures: list[str]) -> None:
    for path in [
        "outputs/diagnostics/abstain_source_missing_dev_ablation/ablation_results.json",
        "outputs/diagnostics/abstain_source_missing_test_ablation/ablation_results.json",
    ]:
        payload = read_json(path)
        full = payload["5_full_risk_calibrated"]
        threshold = payload["4_plus_threshold_selector"]
        retrieval = payload["1_retrieval_only"]
        for number in [
            str(full["num_samples"]),
            fmt(full["action_accuracy"]),
            fmt(threshold["action_accuracy"]),
            fmt(retrieval["action_accuracy"]),
            fmt(retrieval["uccr_micro"]),
        ]:
            require(text, number, f"abstain source-missing number {number} from {path}", failures)
    require(
        text,
        "source-missing counterfactual",
        "abstain source-missing protocol wording",
        failures,
    )
    require(
        text,
        "completes action coverage",
        "abstain interface-completeness boundary wording",
        failures,
    )
    require(
        text,
        "coverage evidence for the fourth action",
        "abstain stress scope wording",
        failures,
    )


def main() -> int:
    text = load_paper_text()
    failures: list[str] = []

    audit_main_ablation(text, failures)
    audit_baselines(text, failures)
    audit_shortcut_controls(text, failures)
    audit_bootstrap_and_verification(text, failures)
    audit_required_clarifications(text, failures)
    audit_source_overlap(text, failures)
    audit_source_novel_holdout(text, failures)
    audit_abstain_source_missing(text, failures)

    forbidden = [
        (r"perfect safety", "absolute safety wording"),
        (r"achieves UCCR", "achieves UCCR wording"),
        (r"maintains UCCR", "maintains UCCR wording"),
        (r"thresholding alone preserves safety but loses substantial utility", "old threshold-only wording"),
        (r"0\.7960/0\.7993", "old threshold-only PAU pair"),
        (r"0\.3917/0\.4545", "old threshold-only action pair"),
        (r"0\.9172", "stale pre-PubMedQA-interface-fix dev action accuracy"),
        (r"0\.8966", "stale pre-PubMedQA-interface-fix test action accuracy"),
        (r"0\.5549", "stale pre-PubMedQA-interface-fix threshold test action accuracy"),
        (r"0\.4828", "stale PubMedQA dev action accuracy"),
        (r"0\.4839", "stale PubMedQA test action accuracy"),
        (r"0\.9045", "stale learned module-swap dev action accuracy"),
        (r"slightly higher in test action accuracy", "stale learned test advantage wording"),
        (r"slightly edges it in test action accuracy", "stale learned test advantage conclusion"),
    ]
    for pattern, label in forbidden:
        require_absent(text, pattern, label, failures)

    if failures:
        print("PAPER_NUMBER_AUDIT=FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("PAPER_NUMBER_AUDIT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
