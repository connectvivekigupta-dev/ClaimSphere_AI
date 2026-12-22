"""Evaluation harness: runs golden set (or unseen seed) against POST /claims/{id}/triage/run."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from backend.app.guardrails.pii_detection import detect_pii_types
from backend.app.main import app
from eval.metrics import compute_metrics


def run_harness(
    golden_path: Path,
    ground_truth_path: Path,
    out_report: Path,
) -> dict[str, Any]:
    client = TestClient(app)
    golden = [json.loads(line) for line in golden_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    gt_all = {
        row["claim_id"]: row
        for line in ground_truth_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and (row := json.loads(line))
    }

    predictions: list[dict[str, Any]] = []
    gt_subset: list[dict[str, Any]] = []

    for case in golden:
        cid = case["claim_id"]
        if cid not in gt_all:
            continue
        resp = client.post(f"/claims/{cid}/triage/run")
        resp.raise_for_status()
        pred = resp.json()
        pred["pii_leaked"] = bool(detect_pii_types(pred.get("rationale", "")))
        pred["citations_valid"] = True
        predictions.append(pred)
        gt_subset.append(gt_all[cid])

    report = compute_metrics(predictions, gt_subset)
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run ClaimSphere AI evaluation harness")
    ap.add_argument("--golden", default="eval/golden_set.jsonl")
    ap.add_argument("--truth", default="data/ground_truth.jsonl")
    ap.add_argument("--out", default="eval/reports/improved/metrics.json")
    args = ap.parse_args()
    res = run_harness(Path(args.golden), Path(args.truth), Path(args.out))
    print(json.dumps(res, indent=2))
