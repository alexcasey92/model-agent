# Phase 0.5: Customer Cube Analysis Tools

Tools for the Phase 0.5 Customer Cube Analysis workflow, as defined in `instructions/phase05_cube_instructions.md` (analytical methodology) and Model Spec Part D (specification).

## Available

### `cube_ingest.py` — Cube Intake & Data Quality Assessment (Steps 0–1)

Profiles a customer-level data cube, classifies columns into analytical categories, detects cube grain, runs data quality checks, and produces a structured JSON report that governs all downstream analysis.

```bash
# Basic run — auto-classifies columns, profiles everything
python tools/phase05/cube_ingest.py /path/to/cube.csv.gz

# With schema override (Corp Dev Manager or prior run guidance)
python tools/phase05/cube_ingest.py /path/to/cube.xlsx --schema schema_override.json

# Custom output directory and segment population threshold
python tools/phase05/cube_ingest.py cube.parquet --output-dir ./reports --min-segment-pop 100
```

**Supported formats:** CSV, gzipped CSV, Excel (.xlsx/.xls), TSV, Parquet.

**Output files:**
- `cube_profile.json` — Full report: column profiles, schema classification, grain detection, type coercion report, row cleaning, missing value assessment, segment distributions, temporal coverage, activity flag test, outlier scan, and acceptance gate evaluation.
- `schema.json` — Column classification dict for downstream tools (Step 2+).

**What it covers:**

| Step | Operation | Key Checks |
|------|-----------|-----------|
| 0a | File profiling | Row/column count, memory, per-column dtype/unique/null/samples |
| 0b | Column classification | Auto-classifies into 10 analytical categories via keyword heuristics |
| 0c | Grain detection | logo×month, wide-format, transaction-level, snapshot, or cohort summary |
| 0d | Type coercion | Numeric, datetime, boolean coercion with corruption tracking |
| 0e | SHA-256 fingerprint | Provenance tracking for Calibration Section 1 |
| 1a | Row cleaning | Placeholder removal, duplicate detection (>1% = CRITICAL) |
| 1b | Missing values | Per-column null rates with severity flags (>5% = CRITICAL) |
| 1c | Segment distribution | Per-segment logo counts, thin segment flags (<200 logos) |
| 1d | Temporal coverage | Date range, month count, cohort vintage count, retention fitness |
| 1e | Activity flag test | Detects prior-deal-pattern retroactive stamping vs. point-in-time |
| 1f | Outlier scan | Extreme values flagged (NOT removed — may be whale customers) |

**Acceptance gates:** The tool evaluates all Step 0 + Step 1 gates from the instruction doc and reports pass/fail status. If any gate fails, downstream analysis should not proceed until the issue is resolved.

**Schema override:** If the Corp Dev Manager provides column mappings (e.g., from data room documentation), pass them as a JSON file. The tool applies overrides first and auto-classifies remaining columns.

**Dependencies:** pandas >= 1.5.0, numpy >= 1.20.0, openpyxl >= 3.1.0, xlrd >= 2.0.0, pyarrow >= 10.0.0.

### `cube_segment.py` — Segmentation Analysis (Step 2)

Analyzes segment structure, computes per-segment ARPC distributions, revenue composition, product attach rates. Derives new segmentation breakpoints if no segment column exists (variance ratio optimization).

```bash
python tools/phase05/cube_segment.py /path/to/cube.csv.gz \
    --schema schema.json --profile cube_profile.json

# Custom segment population threshold
python tools/phase05/cube_segment.py cube.xlsx \
    --schema schema.json --profile cube_profile.json --min-segment-pop 100
```

**Output:**
- `segment_report.json` — Full segmentation analysis with per-segment statistics, ARPC distributions, attach rates, SaaS multi-axis analysis, and gate evaluation.
- `segment_summary.json` — Compact per-segment summary for downstream tools.

### `cube_retention.py` — Retention Curve Derivation (Step 3)

Three-path retention analysis based on data availability:
- **Path A** (point-in-time activity flag): Gold standard cohort survival curves
- **Path B** (retroactive flag, prior deal pattern): Cumulative survival proxy
- **Path C** (no flag): Observation gap churn inference

Fits parametric decay curves (`terminal + (initial - terminal) × e^(-λ×month)`), computes NRR curves, MRR waterfall (SaaS), marginal retention, and cross-sell retention uplift assessment.

```bash
python tools/phase05/cube_retention.py /path/to/cube.csv.gz \
    --schema schema.json --profile cube_profile.json
```

**Output:**
- `retention_report.json` — Full retention analysis: observed curves, parametric fits, NRR, waterfall, marginal retention, gates.
- `retention_curves.json` — Compact curve data for downstream tools (unit economics needs this).

**Dependencies:** scipy >= 1.10.0 (for parametric curve fitting via `curve_fit`).

### `cube_unit_econ.py` — Unit Economics Derivation (Step 4)

Computes per-segment: LTM GP per logo, monthly ARPC, GP margin, dual LTV (empirical + perpetuity with gap flag), CAC passthrough, LTV/CAC, payback months.

```bash
python tools/phase05/cube_unit_econ.py /path/to/cube.csv.gz \
    --schema schema.json --profile cube_profile.json \
    --retention retention_curves.json

# With CAC data from seller model
python tools/phase05/cube_unit_econ.py cube.csv.gz \
    --schema schema.json --profile cube_profile.json \
    --retention retention_curves.json --cac cac_data.json
```

**Output:**
- `unit_econ_report.json` — Full unit economics with GP per logo, ARPC, dual LTV, CAC metrics.
- `unit_econ_summary.json` — Compact per-segment LTV summary for downstream tools.

### `cube_concentration.py` — Concentration & Risk Analysis (Step 5)

GP/revenue concentration at key percentiles (top 1%, 5%, 10%, 25%, 50%), Gini coefficient, segment mix trends over time, product-level concentration, whale overlap matrices, and SaaS plan/tier migration analysis.

```bash
python tools/phase05/cube_concentration.py /path/to/cube.csv.gz \
    --schema schema.json --profile cube_profile.json
```

**Output:**
- `concentration_report.json` — Full concentration analysis with percentile shares, mix trends, whale overlap, migration matrices.
- `concentration_summary.json` — Compact concentration metrics.

### `cube_output.py` — Output Assembly (Step 6)

Builds the Calibration Tab (Excel) and Cube Analysis Report (markdown) from all upstream outputs. Includes assumption validation pairs (seller model vs. empirical) with Conservative/Aggressive/Aligned flags.

```bash
python tools/phase05/cube_output.py \
    --profile cube_profile.json \
    --segments segment_report.json \
    --retention retention_report.json \
    --unit-econ unit_econ_report.json \
    --concentration concentration_report.json \
    --deal-name "a prior deal"

# With seller model assumptions for validation
python tools/phase05/cube_output.py \
    --profile cube_profile.json \
    --segments segment_report.json \
    --retention retention_report.json \
    --unit-econ unit_econ_report.json \
    --concentration concentration_report.json \
    --seller-assumptions seller_assumptions.json \
    --deal-name "a prior deal"
```

**Output:**
- `calibration.xlsx` — Calibration Tab per Model Spec Tab 8 schema (Sections 1–6), IB-formatted (blue inputs, black formulas, yellow key outputs).
- `cube_analysis_report.md` — Structured report with executive summary, data quality, segmentation, retention, unit economics, concentration, IC discussion items, and open questions.

## Full Pipeline

Run all steps sequentially:

```bash
# Step 0–1: Intake
python tools/phase05/cube_ingest.py cube.csv.gz --output-dir ./reports

# Step 2: Segmentation
python tools/phase05/cube_segment.py cube.csv.gz \
    --schema ./reports/schema.json --profile ./reports/cube_profile.json \
    --output-dir ./reports

# Step 3: Retention
python tools/phase05/cube_retention.py cube.csv.gz \
    --schema ./reports/schema.json --profile ./reports/cube_profile.json \
    --output-dir ./reports

# Step 4: Unit Economics
python tools/phase05/cube_unit_econ.py cube.csv.gz \
    --schema ./reports/schema.json --profile ./reports/cube_profile.json \
    --retention ./reports/retention_curves.json --output-dir ./reports

# Step 5: Concentration
python tools/phase05/cube_concentration.py cube.csv.gz \
    --schema ./reports/schema.json --profile ./reports/cube_profile.json \
    --output-dir ./reports

# Step 6: Output Assembly
python tools/phase05/cube_output.py \
    --profile ./reports/cube_profile.json \
    --segments ./reports/segment_report.json \
    --retention ./reports/retention_report.json \
    --unit-econ ./reports/unit_econ_report.json \
    --concentration ./reports/concentration_report.json \
    --deal-name "Project Name" --output-dir ./reports
```

**Dependencies:** pandas >= 1.5.0, numpy >= 1.20.0, scipy >= 1.10.0, openpyxl >= 3.1.0, xlrd >= 2.0.0, pyarrow >= 10.0.0.
