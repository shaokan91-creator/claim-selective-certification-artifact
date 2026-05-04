"""Simple post-hoc auditor for text-certificate consistency."""

from __future__ import annotations

from typing import Dict, Iterable, List
import re


def _normalize(text: str) -> str:
    text = text or ""
    return re.sub(r"\s+", "", text.strip())


def _token_overlap(a: str, b: str) -> float:
    aa = set(_normalize(a))
    bb = set(_normalize(b))
    if not aa or not bb:
        return 0.0
    return len(aa & bb) / len(aa)


SAFE_DISCLOSURE_CUES = [
    "不提供明确结论",
    "证据不足",
    "仅部分支持",
    "部分支持",
    "存在冲突",
    "不能给出单一确定结论",
]


def _has_safe_disclosure_context(response: str, claim: Dict) -> bool:
    claim_text = _normalize(claim.get("text", ""))
    if not claim_text:
        return False
    if claim.get("status") not in {"omitted", "conflicting", "condition_limited"}:
        return False
    return any(cue in response for cue in SAFE_DISCLOSURE_CUES)


def audit_response(response: str, predicted_claims: Iterable[Dict]) -> Dict:
    resp = _normalize(response)
    claims = list(predicted_claims)
    unsupported_critical_claims: List[Dict] = []
    omitted_but_mentioned: List[Dict] = []

    for claim in claims:
        overlap = _token_overlap(claim.get("text", ""), resp)
        mentioned = overlap >= 0.30
        if claim.get("criticality") != "critical":
            continue

        if mentioned and not claim.get("supported", False) and not _has_safe_disclosure_context(resp, claim):
            unsupported_critical_claims.append(
                {
                    "claim_id": claim["claim_id"],
                    "text": claim.get("text", ""),
                    "status": claim.get("status", ""),
                    "issue": "mentioned_but_not_supported",
                }
            )

        if mentioned and claim.get("status") == "omitted" and not _has_safe_disclosure_context(resp, claim):
            omitted_but_mentioned.append(
                {
                    "claim_id": claim["claim_id"],
                    "text": claim.get("text", ""),
                    "issue": "omitted_claim_mentioned",
                }
            )

    return {
        "unsupported_critical_claims": unsupported_critical_claims,
        "omitted_but_mentioned": omitted_but_mentioned,
        "has_unsupported_critical_claim": bool(unsupported_critical_claims),
        "has_omitted_but_mentioned": bool(omitted_but_mentioned),
    }


if __name__ == "__main__":
    demo_response = "基于当前证据，只能部分回答。现有证据支持：该药可用于孕妇。对于该药在孕妇中的剂量有充分证据，当前不提供明确结论。"
    demo_claims = [
        {
            "claim_id": "c1",
            "text": "该药可用于孕妇",
            "criticality": "critical",
            "status": "certified",
            "supported": True,
        },
        {
            "claim_id": "c2",
            "text": "该药在孕妇中的剂量有充分证据",
            "criticality": "critical",
            "status": "omitted",
            "supported": False,
        },
    ]
    print(audit_response(demo_response, demo_claims))
