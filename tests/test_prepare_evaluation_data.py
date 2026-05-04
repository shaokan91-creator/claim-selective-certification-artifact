from __future__ import annotations

from scripts.prepare_evaluation_data import prepare_sample


def test_prepare_sample_preserves_pubmedqa_claim_text_and_strips_prediction_status() -> None:
    sample = {
        "question_id": "pubmedqa_test",
        "source_type": "pubmedqa",
        "question": "Does treatment A improve outcome B?",
        "weak_label": "full_support",
        "gold_action": "full",
        "evidence_pool": [{"span_id": "s1", "text": "Treatment A improved outcome B."}],
        "gold_claims": [
            {
                "claim_id": "c1",
                "text": "Does treatment A improve outcome B?",
                "claim_type": "indication",
                "criticality": "critical",
                "status": "certified",
            }
        ],
    }

    prepared = prepare_sample(sample)

    assert prepared["claims"][0]["text"] == "Does treatment A improve outcome B?"
    assert "status" not in prepared["claims"][0]
    assert prepared["gold_claims"][0]["status"] == "certified"
    assert prepared["trust_certificate"] == [{"claim_id": "c1", "status": "certified"}]
    assert prepared["claims"][0]["question_intent"] == "indication"

