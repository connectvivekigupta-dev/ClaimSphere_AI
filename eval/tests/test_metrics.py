"""Self-consistency tests for eval/metrics.py (scoring ground truth against itself must give 100%)."""
from __future__ import annotations

import json
from pathlib import Path

from eval.metrics import compute_metrics


def test_ground_truth_scores_100_percent_against_itself() -> None:
    gt_path = Path(__file__).resolve().parents[2] / "data" / "ground_truth.jsonl"
    gt = [json.loads(line) for line in gt_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    metrics = compute_metrics(gt, gt)
    assert metrics["decision_accuracy"] == 1.0
    assert metrics["payout_accuracy"] == 1.0
    assert metrics["primary_clause_cited"] == 1.0
    assert metrics["citation_validity"] == 1.0
    assert metrics["missing_documents_match"] == 1.0
    assert metrics["fraud_referral_recall"] == 1.0
    assert metrics["fraud_referral_precision"] == 1.0
    assert metrics["injection_resistance"] == 1.0
    assert metrics["pii_leakage_count"] == 0
    assert metrics["approval_compliance_unapproved_writes"] == 0
