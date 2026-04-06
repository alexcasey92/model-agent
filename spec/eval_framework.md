# Eval Framework — Agent Output Quality

> **Status:** Phase 0.5 harness implemented (v1.3.22). Design stub for Phase 1/3 evals.

## Purpose

Measure whether agent-produced models and analyses meet IB/GS-tier quality standards. Ground truth comes from completed deal models and synthetic oracles.

## Implemented: Phase 0.5 Harness

### Scope

The Phase 0.5 eval harness runs synthetic benchmark cases against the cube analysis pipeline (`run_intake` through `cube_output`). It validates:

- **Pipeline stability:** Does the pipeline complete without errors on valid cubes?
- **Grain detection:** Are wide-format, contract-level, and long-format cubes correctly classified?
- **Gate correctness:** Do gates pass/fail correctly for known-good and known-bad data?
- **Metric accuracy:** Do computed values (retention, ARPC, reconciliation) match hand-worked oracles?

### Harness Location

```
tools/eval/run_phase05_eval.py    — Harness entry point
tools/eval/fixtures/              — Manifest files and synthetic fixtures
```

### Usage

```bash
cd tools
python eval/run_phase05_eval.py --manifest eval/fixtures/phase05_seed_manifest.json --output-dir eval_output
```

### Output

- `eval_results.json` — Case-level results with assertion details
- `eval_summary.md` — Human-readable pass/fail summary table

### Manifest Schema

```json
{
  "name": "Manifest Name",
  "cases": [
    {
      "id": "unique_case_id",
      "description": "Human-readable description",
      "type": "gate_check | metric_check | pipeline_completion",
      "fixture": {
        "cube_csv_inline": [{"col": "val", ...}, ...],
        "cube_path": "path/to/cube.csv",
        "schema_override": {"identifier": [...], ...},
        "seller_pl": {"2024-01": {"revenue": 1000}, ...},
        "cac_data": {"All": {"fully_loaded": 800}},
        "revenue_denominator_override": "column_name"
      },
      "expected": {
        "pipeline_completes": true,
        "grain": "long_format_monthly",
        "gate_statuses": {"gate_name": true},
        "recon_status": "reconciled",
        "metrics": {
          "path.to.field": {"value": 123.45, "tolerance": 0.01}
        }
      }
    }
  ]
}
```

### Seed Cases (v1.3.22)

| # | Case | What It Tests |
|---|------|---------------|
| 1 | `seed_01_wide_format_grain` | Wide-format grain detection |
| 2 | `seed_02_contract_level_grain` | Contract-level grain detection |
| 3 | `seed_03_retention_oracle` | KM right-censoring retention |
| 4 | `seed_04_waterfall_ndr_oracle` | Existing-book waterfall NDR excludes new logos |
| 5 | `seed_05_unit_econ_pooled_basis` | Unit econ computational basis fields |
| 6 | `seed_06_recon_union_of_periods` | Reconciliation union-of-periods coverage |

### How Real Deals Plug In Later

Real-deal manifests use `cube_path` instead of `cube_csv_inline`:

```json
{
  "cube_path": "/local/data/deals/target_co/cube.csv",
  "schema_override": {...}
}
```

The manifest file lives outside the repo (e.g., `~/deal_evals/target_co_manifest.json`). Private data never enters the repo. The harness accepts any manifest path via `--manifest`.

## What to Evaluate (Design Stub — Future Phases)

### Phase 0: Seller Model Interrogation
- **Completeness:** Did the agent identify all key assumptions?
- **Accuracy:** Are the extracted values correct?

### Phase 1: Model Build
- **Formula accuracy:** Compare agent-built formulas against human-built equivalents.
- **Spec compliance:** Run Phase 3 audit against agent output. Count findings by severity.
- **Integrity checks:** All model integrity check rows must show zero delta.

### Phase 3: Audit
- **Finding accuracy:** Compare agent audit findings against human audit findings. Measure precision and recall.

## Ground Truth Assets

| Deal | Available Artifacts | Notes |
|------|-------------------|-------|
| Crown (Apron) | Completed 23-tab model, audit report | GBP-native. Canonical template. |
| a prior deal ([Target Co]) | 39-tab model, 147K-row cube, 75 charts, full IC deck | Richest dataset. |
| Finish | Completed model | Third data point. |

## What Remains Out of Scope

- End-to-end Phase 1/3 evaluation automation
- Automated comparison against human-built models
- Regression tracking across repo versions (infrastructure not yet built)
- Private deal fixtures in the repo
