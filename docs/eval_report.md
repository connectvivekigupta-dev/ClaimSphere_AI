# Evaluation Report — ClaimSphere AI

## Golden Set
- 21 cases in `eval/golden_set.jsonl` covering `COVERED` (with MOTOR depreciation & HOME jewellery sub-limit), `NOT_COVERED` (exclusions + lapsed period + baggage <12h), `NEEDS_INFO`, `REFER_SIU`, single-indicator distractors, PII, prompt injections, and 2 team-authored adversarial cases.

## How to Reproduce
```bash
DATA_DIR=./data MCP_URL=inprocess python eval/harness.py --golden eval/golden_set.jsonl --truth data/ground_truth.jsonl --out eval/reports/improved/metrics.json
```

*(Run after installing dependencies to populate `eval/reports/baseline/` and `eval/reports/improved/` with live numbers and unseen-seed results.)*
