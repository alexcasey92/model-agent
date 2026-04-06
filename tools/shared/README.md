# Shared Utilities

Reusable primitives that any agent can import.

## Available

### `recalc.py` — Excel Formula Recalculation

Recalculates all formulas in an Excel workbook using LibreOffice headless, then scans for formula errors and reports results as JSON.

```bash
python tools/shared/recalc.py model.xlsx          # 30s default timeout
python tools/shared/recalc.py model.xlsx 120      # 2min timeout for large models
```

**Returns JSON:**
```json
{
  "status": "success",
  "total_errors": 0,
  "total_formulas": 19247,
  "error_summary": {}
}
```

**Requirements:** LibreOffice (`soffice` on PATH), openpyxl >= 3.1.0. Works in Claude computer-use environments (handles AF_UNIX sandbox restrictions automatically) and on standard Linux/Mac.

**Also importable:**
```python
from tools.shared.recalc import recalc
result = recalc("model.xlsx", timeout=120)
```

**Referenced by:** Model Spec (Phase 1 master gate, Phase 3 audit fixes), Phase 3 Audit Instructions (Tier 1 Suite 1), Phase Orchestration (Patterns 3 and 5), all Phase 1 Builder per-tab gates.

---

### `excel_reader.py` — Safe openpyxl Wrapper & Audit Toolkit

Read-only Excel workbook utility consolidating patterns from Phase 0 analysis tools, Phase 1 builder validation gates, and Phase 3 audit checks. Never saves workbooks.

#### CLI Usage

```bash
# Sheet-level summary stats (formula counts, dimensions, errors)
python tools/shared/excel_reader.py model.xlsx --mode scan

# Scan for cached error values (without LibreOffice recalc)
python tools/shared/excel_reader.py model.xlsx --mode errors

# Find all CHOOSE() formulas and extract toggle cell references
python tools/shared/excel_reader.py model.xlsx --mode choose

# IB color standard compliance audit (sampled)
python tools/shared/excel_reader.py model.xlsx --mode colors --tabs Control_Toggle Detailed_PL DCF
```

All modes accept `--max-rows` and `--max-cols` (defaults: 5,000 x 500). Color mode accepts `--sample-size` (default: 50 cells per tab).

#### Importable Functions

```python
from tools.shared.excel_reader import (
    load_safe,          # Safe workbook loading (single or dual mode)
    DualWorkbook,       # Context manager holding formula + value views
    read_cell,          # Read formula text + calculated value for a cell
    check_font_color,   # Inspect font color and classify against IB standard
    classify_cell,      # Full classification: formula type + color + compliance
    reconciliation_check,    # Check two cells match (within tolerance)
    batch_reconciliation,    # Run multiple reconciliation checks
    scan_sheet,         # Sheet-level summary statistics
    extract_labeled_rows,    # Find rows with text labels (assumption rows, line items)
    find_choose_formulas,    # Find all CHOOSE() formulas and toggle refs
    audit_colors,       # Sample IB color compliance across a tab
    scan_errors,        # Scan for error values without recalc
)
```

**Key design decisions:**
- `DualWorkbook` holds both `data_only=False` (formula view) and `data_only=True` (value view) simultaneously. The value-mode workbook is never saved.
- `classify_cell()` determines expected IB color (blue/black/green) from formula type and checks compliance automatically.
- `reconciliation_check()` defaults to $0.01M tolerance for $M-denominated figures.
- `extract_labeled_rows()` is the pattern from Phase 0's archetype extractor, generalized for reuse.

**Referenced by:** Phase 3 Audit Instructions (Tier 1 Suites 2, 3, 5; Tier 2 Levels 1-2), Phase 0 pipeline tools (pattern origin).

---

## Planned

- `markdown_report.py` — Standardized report generation (tables, collapsible sections, Mermaid blocks, JSON dumps)
