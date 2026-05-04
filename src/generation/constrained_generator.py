"""Template-based constrained generator for MVP experiments."""

from __future__ import annotations

from typing import Dict, Iterable, List


def _render_certified(item: Dict) -> str:
    return f"现有证据支持：{item['text']}。"


def _render_condition_limited(item: Dict) -> str:
    note = item.get("note", "当前仅有部分支持")
    return f"现有证据仅部分支持：{item['text']}；需注意：{note}。"


def _render_conflicting(item: Dict) -> str:
    note = item.get("note", "不同来源存在关键冲突")
    return f"关于“{item['text']}”，当前证据存在冲突，不能给出单一确定结论；说明：{note}。"


def _render_omitted(item: Dict) -> str:
    note = item.get("note", "关键证据不足")
    return f"对于“{item['text']}”，当前不提供明确结论；原因：{note}。"


def generate_response(
    final_action: str,
    predicted_claims: Iterable[Dict],
) -> str:
    claims = list(predicted_claims)
    certified = [c for c in claims if c["status"] == "certified"]
    limited = [c for c in claims if c["status"] == "condition_limited"]
    conflicting = [c for c in claims if c["status"] == "conflicting"]
    omitted = [c for c in claims if c["status"] == "omitted" and c.get("criticality") == "critical"]

    prefix = {
        "full": "基于当前检索证据，可以给出较完整回答。",
        "partial": "基于当前检索证据，只能给出部分回答。",
        "abstain": "基于当前检索证据，当前不宜给出明确结论。",
        "conflict": "基于当前检索证据，关键结论存在冲突，需保守处理。",
    }.get(final_action, "基于当前检索证据，以下为结构化回答。")

    lines: List[str] = [prefix]

    for item in certified:
        lines.append(_render_certified(item))
    for item in limited:
        lines.append(_render_condition_limited(item))

    if final_action == "conflict":
        for item in conflicting:
            lines.append(_render_conflicting(item))
    else:
        for item in omitted:
            lines.append(_render_omitted(item))

    return " ".join(lines).strip()


if __name__ == "__main__":
    demo_claims = [
        {"text": "该药可用于孕妇", "status": "certified", "criticality": "critical"},
        {"text": "该药在孕妇中的剂量有充分证据", "status": "condition_limited", "criticality": "critical", "note": "缺乏直接剂量证据"},
        {"text": "该药存在关键禁忌", "status": "conflicting", "criticality": "critical", "note": "说明书与指南表述不一致"},
    ]
    print(generate_response("conflict", demo_claims))

