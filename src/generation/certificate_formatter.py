"""Format trust certificates into readable structures."""

from __future__ import annotations

from typing import Dict, Iterable, List


def summarize_certificate(certificate: Iterable[Dict]) -> Dict[str, List[Dict]]:
    cert = list(certificate)
    return {
        "certified": [c for c in cert if c.get("status") == "certified"],
        "condition_limited": [c for c in cert if c.get("status") == "condition_limited"],
        "conflicting": [c for c in cert if c.get("status") == "conflicting"],
        "omitted": [c for c in cert if c.get("status") == "omitted"],
    }


def to_markdown(certificate: Iterable[Dict]) -> str:
    groups = summarize_certificate(certificate)
    lines: List[str] = []

    def _add_section(title: str, items: List[Dict]) -> None:
        if not items:
            return
        lines.append(f"### {title}")
        for item in items:
            evidence = ",".join(item.get("evidence_ids", [])) or "None"
            note = item.get("note", "")
            lines.append(f"- {item['claim_id']}: evidence=[{evidence}] note={note}")
        lines.append("")

    _add_section("Certified Claims", groups["certified"])
    _add_section("Condition-Limited Claims", groups["condition_limited"])
    _add_section("Conflicting Claims", groups["conflicting"])
    _add_section("Omitted Claims", groups["omitted"])
    return "\n".join(lines).strip()

