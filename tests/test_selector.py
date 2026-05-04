from __future__ import annotations

from src.selection.selector import classify_claim_status, determine_action, select_claims


def claim_score(**overrides):
    base = {
        "claim_id": "c1",
        "text": "claim",
        "criticality": "critical",
        "claim_type": "generic",
        "question_intent": "generic",
        "support_score": 0.0,
        "conflict_score": 0.0,
        "limitation_score": 0.0,
        "miss_score": 1.0,
        "support_evidence_ids": [],
        "conflict_evidence_ids": [],
        "limitation_evidence_ids": [],
    }
    base.update(overrides)
    return base


def test_threshold_only_certifies_supported_claim() -> None:
    status = classify_claim_status(
        claim_score(
            support_score=0.60,
            miss_score=0.20,
            support_evidence_ids=["e1"],
        ),
        thresholds={"support": 0.50, "soft_conflict": 0.35},
        strategy="threshold_only",
    )

    assert status["status"] == "certified"
    assert status["selected"] is True
    assert status["supported"] is True


def test_threshold_only_omits_low_support_claim() -> None:
    status = classify_claim_status(
        claim_score(support_score=0.20, miss_score=0.80),
        thresholds={"support": 0.50, "condition_limited": 0.35},
        strategy="threshold_only",
    )

    assert status["status"] == "omitted"
    assert status["selected"] is False


def test_conflicting_claim_drives_conflict_action_but_is_not_selected() -> None:
    result = select_claims(
        [
            claim_score(
                claim_id="c1",
                conflict_score=0.60,
                conflict_evidence_ids=["e2"],
            )
        ],
        thresholds={"conflict": 0.50},
        strategy="threshold_only",
    )

    assert result["final_action"] == "conflict"
    assert result["predicted_claims"][0]["status"] == "conflicting"
    assert result["predicted_claims"][0]["selected"] is False


def test_determine_action_priority() -> None:
    assert determine_action([{"criticality": "critical", "status": "conflicting"}]) == "conflict"
    assert determine_action([{"criticality": "critical", "status": "certified"}]) == "full"
    assert determine_action([{"criticality": "critical", "status": "condition_limited"}]) == "partial"
    assert determine_action([{"criticality": "critical", "status": "omitted"}]) == "abstain"


def test_intent_aware_alcohol_interaction_becomes_conflict() -> None:
    status = classify_claim_status(
        claim_score(
            question_intent="alcohol_interaction",
            conflict_score=0.21,
            conflict_evidence_ids=["e1"],
        ),
        strategy="risk_calibrated",
    )

    assert status["status"] == "conflicting"


def test_pubmed_review_prior_refreshes_certificate_and_action() -> None:
    result = select_claims(
        [
            claim_score(
                claim_type="indication",
                question_intent="pharmacokinetics",
                support_score=0.80,
                miss_score=0.20,
                support_evidence_ids=["s1"],
            )
        ],
        strategy="risk_calibrated",
        evidence_pool=[
            {
                "span_id": "s1",
                "source": "pubmed_literature",
                "text": "Clinical pharmacokinetics of a drug: a systematic review.",
            }
        ],
        sample_metadata={"claim_type": "dosage_adjustment"},
    )

    assert result["final_action"] == "partial"
    assert result["predicted_claims"][0]["status"] == "condition_limited"
    assert result["trust_certificate"][0]["status"] == "condition_limited"


def test_pubmed_review_prior_does_not_change_threshold_only() -> None:
    result = select_claims(
        [
            claim_score(
                claim_type="interaction",
                question_intent="interaction",
                support_score=0.80,
                miss_score=0.20,
                support_evidence_ids=["s1"],
            )
        ],
        strategy="threshold_only",
        evidence_pool=[
            {
                "span_id": "s1",
                "source": "pubmed_literature",
                "text": "A systematic review of drug interactions.",
            }
        ],
        sample_metadata={"claim_type": "interaction"},
    )

    assert result["final_action"] == "full"
    assert result["predicted_claims"][0]["status"] == "certified"


def test_legacy_fallback_can_omit_lactation_monitoring_without_direct_evidence() -> None:
    status = classify_claim_status(
        claim_score(
            claim_type="monitoring",
            question_intent="",
            question_text="no direct evidence for monitoring in lactation",
            conditions={"population": "lactation"},
            support_score=0.20,
            limitation_score=0.30,
            limitation_evidence_ids=["l1"],
        ),
        strategy="risk_calibrated",
    )

    assert status["status"] == "omitted"
    assert status["selected"] is False
    assert status["evidence_ids"] == []


def test_legacy_fallback_routes_boundary_disagreement_to_conflict() -> None:
    status = classify_claim_status(
        claim_score(
            claim_type="indication",
            question_intent="",
            question_text="conflict between sources about whether the drug can be used",
            conflict_score=0.30,
            limitation_score=0.05,
            conflict_evidence_ids=["c1"],
        ),
        strategy="risk_calibrated",
    )

    assert status["status"] == "conflicting"
    assert status["evidence_ids"] == ["c1"]


def test_explicit_intent_bypasses_legacy_fallback_context_branch() -> None:
    status = classify_claim_status(
        claim_score(
            claim_type="monitoring",
            question_intent="monitoring",
            has_explicit_question_intent=True,
            question_text="no direct evidence for monitoring in lactation",
            conditions={"population": "lactation"},
            support_score=0.20,
            limitation_score=0.30,
            limitation_evidence_ids=["l1"],
        ),
        strategy="risk_calibrated",
    )

    assert status["status"] == "condition_limited"
    assert status["selected"] is True
