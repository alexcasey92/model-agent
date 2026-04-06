# Tools

Reusable Python tools for the M&A Skill Stack. These are **accelerators**, not gates — an agent with an instruction doc can operate without them, but these tools automate the common workflows.

## Phase 0: Seller Model Analysis Pipeline

Four scripts that automate the structural analysis portion of Phase 0 (Seller Model Interrogation). They produce markdown reports that the Phase 0 agent and Corp Dev Manager use to guide the manual deep dive.

### Quick Start

```bash
# From repo root
cd tools
pip install -r requirements.txt

# Run the full pipeline
python run_pipeline.py /path/to/seller_model.xlsx

# Or run individual scripts
python phase0/workbook_scanner.py /path/to/seller_model.xlsx
python phase0/formula_mapper.py /path/to/seller_model.xlsx
python phase0/archetype_extractor.py /path/to/seller_model.xlsx
```

### Output

The pipeline produces three markdown reports in the current working directory (or `--output-dir` if specified):

| Report | Script | What It Does |
|--------|--------|-------------|
| `workbook_scan_results.md` | `workbook_scanner.py` | Tab inventory, dimensions, formula/hardcode counts, time axis detection, named ranges, hidden tabs |
| `formula_map_results.md` | `formula_mapper.py` | Cross-sheet dependency graph (Mermaid), root/leaf/disconnected tab detection, function usage analysis |
| `archetype_extraction_results.md` | `archetype_extractor.py` | Revenue methodology detection, key driver identification, unit economics formula chains, section structure |

### P&L Value Extraction (standalone)

`pl_extractor.py` opens a seller model with `data_only=True`, identifies P&L tabs, matches revenue/COGS/GP rows, and outputs a `seller_pl.json` for cube reconciliation. Monthly seller models produce JSON directly compatible with `cube_ingest.py --seller-pl`; annual or quarterly outputs require manual redistribution to monthly keys. Run separately from the structural pipeline because it reads **values**, not formulas.

```bash
python phase0/pl_extractor.py /path/to/seller_model.xlsx                    # auto-detect P&L tab
python phase0/pl_extractor.py /path/to/seller_model.xlsx --tab "Summary P&L" # explicit tab
python phase0/pl_extractor.py /path/to/seller_model.xlsx --list-tabs         # list candidates only
```

Produces two outputs: `seller_pl.json` (for cube reconciliation) and `pl_extraction_report.md` (confidence-tagged mapping for human review). **The human MUST review the report before using the JSON downstream.**

### Options

All scripts accept the same optional arguments:

```bash
python run_pipeline.py model.xlsx --max-rows 10000 --max-cols 800 --output-dir ./reports
```

| Option | Default | Description |
|--------|---------|-------------|
| `--max-rows` | 5,000 | Maximum rows to scan per tab. Increase for models with large cohort tabs. |
| `--max-cols` | 500 | Maximum columns to scan per tab. |
| `--output-dir` | Current directory | Where to write the markdown reports. |

When a tab exceeds the scan limits, it is partially scanned and a truncation warning appears in the report. The console also prints a warning during scanning.

### Dependencies

- **openpyxl** ≥ 3.1.0 — Excel reading. The scripts handle both the newer dict-like `defined_names` API and the older `definedNameList` API with a try/except fallback.
- **Python** ≥ 3.8

### Known Limitations

- **Tested on two models**: Project Finish (56 tabs, 599K formulas, SaaS archetype) and iteratively debugged. The scripts will run on any `.xlsx` but keyword lists and classification heuristics may need expansion for archetypes not yet encountered.
- **Row/column cap**: Default 5,000 rows × 500 columns per tab. Large Payments/Deposits cohort models may need `--max-rows 10000`. The scripts warn when truncation occurs.
- **No `.xlsm` macro analysis**: The scripts read formulas and values but do not execute or analyze VBA macros.
- **openpyxl `max_row` / `max_column` can overcount**: openpyxl reports the maximum used row/column, which may include empty-but-formatted cells. This means dimensions can appear larger than the actual data range.

### Archetype Keyword Coverage

The `archetype_extractor.py` unit economics detection covers:

| Archetype | Coverage | Key Terms |
|-----------|----------|-----------|
| SaaS / Subscription | Deep | arpu, arpc, cac, ltv, mrr, arr, nrr, payback, churn, retention |
| Payments / Interchange | Good | tpv, interchange, per merchant, arpm, card spend, net revenue per |
| Deposits / Banking | Good | nim, net interest margin, deposit balance, yield, spread, cost of funds |
| Marketplace / Platform | Basic | gmv, take rate, commission, per seller, per buyer |
| Lending / Credit | Minimal | Covered by generic terms (margin, rate, yield). Needs expansion when a lending model is studied. |
| Ad / Lead-Gen | Minimal | Same. Needs CPM, CPC, impression, fill rate, etc. |

To expand coverage for a new archetype, add terms to the `ue_keywords` list in `detect_unit_economics()` and the `driver_keywords` list in `detect_key_drivers()`.

## Phase 0.5: Cube Analysis Tools

Tools for the Phase 0.5 Customer Cube Analysis workflow. See `phase05/README.md` for full documentation.

### `cube_ingest.py` — Cube Intake & Data Quality Assessment (Steps 0–1)

Profiles a customer-level data cube, classifies columns into analytical categories via two-pass inference (data characteristics first, keyword heuristics second), detects cube grain, runs data quality checks, and produces structured JSON output that governs all downstream analysis.

```bash
python tools/phase05/cube_ingest.py /path/to/cube.csv.gz
python tools/phase05/cube_ingest.py cube.xlsx --schema override.json --output-dir ./reports
```

### Steps 2–6: Full Pipeline

Segmentation (`cube_segment.py`), retention curves (`cube_retention.py`), unit economics (`cube_unit_econ.py`), concentration analysis (`cube_concentration.py`), and output assembly (`cube_output.py`). See `phase05/README.md` for full documentation and pipeline usage.

Dependencies: pandas, numpy, scipy (curve fitting), openpyxl (Excel output).

## Shared Utilities

Reusable primitives that any agent can import. See `shared/README.md` for full documentation.

### `recalc.py` — Excel Formula Recalculation

Recalculates all formulas in an Excel workbook using LibreOffice headless, then scans for formula errors (#VALUE!, #DIV/0!, #REF!, #NAME?, #NULL!, #NUM!, #N/A, #CIRC!) and reports results as JSON.

```bash
python tools/shared/recalc.py model.xlsx          # 30s default timeout
python tools/shared/recalc.py model.xlsx 120      # 2min for large models
```

**Requirements**: LibreOffice (`soffice` on PATH), openpyxl ≥ 3.1.0. Works in Claude computer-use environments (handles AF_UNIX sandbox restrictions automatically) and on standard Linux/Mac.

**Referenced by**: Model Spec (Phase 1 master gate, Phase 3 audit fixes), Phase 3 Audit Instructions (Tier 1 Suite 1), Phase Orchestration (Patterns 3 and 5).

### `excel_reader.py` — Safe openpyxl Wrapper & Audit Toolkit

Read-only Excel workbook utility consolidating patterns from Phase 0 analysis tools and Phase 3 audit checks. Provides safe dual-mode loading (formula + value views), IB color standard compliance checks, cross-tab reconciliation helpers, CHOOSE() formula discovery, labeled row extraction, and sheet scanning — all with configurable scan limits. Never saves workbooks.

```bash
python tools/shared/excel_reader.py model.xlsx --mode scan      # Sheet stats
python tools/shared/excel_reader.py model.xlsx --mode errors    # Error scan
python tools/shared/excel_reader.py model.xlsx --mode choose    # CHOOSE() formulas
python tools/shared/excel_reader.py model.xlsx --mode colors    # IB color audit
```

**Referenced by**: Phase 3 Audit Instructions (Tier 1 Suites 2, 3, 5; Tier 2 Levels 1–2), Phase 0 pipeline tools (pattern origin).

### Planned

- `markdown_report.py` — Standardized report generation

## Wiki

The `wiki/` directory contains GitHub Wiki pages. To publish to the wiki:

```bash
# Clone the wiki repo (first time only)
git clone github.example.com/alexcasey92/model-agent-build.wiki.git /tmp/wiki-staging

# Sync wiki pages
cp wiki/*.md /tmp/wiki-staging/
cd /tmp/wiki-staging
git add -A
git commit -m "Sync wiki from main repo"
git push origin master
```

Wiki pages are maintained in the main repo (`wiki/`) for version control alongside the code. The `.wiki.git` remote is the published version that shows up in the GitHub Wiki tab.
