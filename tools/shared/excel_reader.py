"""
excel_reader.py — Safe openpyxl wrapper for the M&A Skill Stack
=================================================================
Reusable primitives for reading, inspecting, and auditing Excel workbooks.
Consolidates patterns used across Phase 0 analysis tools, Phase 1 builder
validation gates, and Phase 3 audit checks.

Usage (CLI):
    python excel_reader.py <excel_file> [--mode scan|audit|reconcile]

Usage (importable):
    from tools.shared.excel_reader import (
        load_safe,
        scan_sheet,
        read_cell,
        check_font_color,
        classify_cell,
        reconciliation_check,
        extract_labeled_rows,
        find_choose_formulas,
    )

Design notes:
    - NEVER saves workbooks. This is a read-only tool.
    - data_only=True loads are used for reading calculated values only.
    - data_only=False loads are used for reading formula text.
    - Both modes can be open simultaneously via load_safe(path, dual=True).
    - All scan functions accept max_rows/max_cols and emit truncation warnings.

Dependencies:
    - openpyxl >= 3.1.0
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_MAX_ROWS = 5000
DEFAULT_MAX_COLS = 500

# IB color standard (ARGB format — openpyxl stores as 8-char hex with alpha prefix)
IB_COLORS = {
    "blue": "FF0000FF",      # Hardcoded inputs
    "black": "FF000000",     # Same-sheet formulas
    "green": "FF008000",     # Cross-sheet links
}

# Also match common theme-based blacks
THEME_BLACK_INDICES = {0, 1}  # Theme 0 and 1 are typically black/white

EXCEL_ERRORS = [
    "#VALUE!", "#DIV/0!", "#REF!", "#NAME?",
    "#NULL!", "#NUM!", "#N/A", "#CIRC!",
]


# ---------------------------------------------------------------------------
# Safe workbook loading
# ---------------------------------------------------------------------------

class DualWorkbook:
    """
    Holds both formula-mode and value-mode views of the same workbook.
    Ensures data_only=True workbook is NEVER saved.
    """

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.formula_wb = load_workbook(filepath, read_only=False, data_only=False)
        self.value_wb = load_workbook(filepath, read_only=False, data_only=True)

    @property
    def sheetnames(self) -> List[str]:
        return self.formula_wb.sheetnames

    def formula_sheet(self, name: str):
        return self.formula_wb[name]

    def value_sheet(self, name: str):
        return self.value_wb[name]

    def close(self):
        self.formula_wb.close()
        self.value_wb.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def load_safe(filepath: str, dual: bool = False):
    """
    Load a workbook safely.

    Args:
        filepath: Path to .xlsx file.
        dual: If True, returns a DualWorkbook with both formula and value views.
              If False, returns a single workbook in formula mode (data_only=False).

    Returns:
        DualWorkbook or openpyxl.Workbook
    """
    if not Path(filepath).exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    if dual:
        return DualWorkbook(filepath)
    else:
        return load_workbook(filepath, read_only=False, data_only=False)


# ---------------------------------------------------------------------------
# Cell-level readers
# ---------------------------------------------------------------------------

def read_cell(dwb: DualWorkbook, sheet: str, cell_ref: str) -> Dict[str, Any]:
    """
    Read both formula and calculated value for a single cell.

    Returns:
        {
            "sheet": str,
            "cell": str,
            "formula": str or None (the formula text, or None if not a formula),
            "value": any (the calculated value),
            "is_formula": bool,
            "is_cross_sheet": bool (formula references another tab),
            "referenced_sheets": list[str] (sheets referenced by formula),
        }
    """
    ws_f = dwb.formula_sheet(sheet)
    ws_v = dwb.value_sheet(sheet)

    formula_val = ws_f[cell_ref].value
    calc_val = ws_v[cell_ref].value

    is_formula = isinstance(formula_val, str) and formula_val.startswith("=")
    ref_sheets = []
    if is_formula:
        ref_sheets = _extract_sheet_refs(formula_val, sheet)

    return {
        "sheet": sheet,
        "cell": cell_ref,
        "formula": formula_val if is_formula else None,
        "value": calc_val,
        "is_formula": is_formula,
        "is_cross_sheet": len(ref_sheets) > 0,
        "referenced_sheets": ref_sheets,
    }


def _extract_sheet_refs(formula: str, current_sheet: str) -> List[str]:
    """Extract sheet names referenced in a formula (excluding self-references)."""
    refs = set()

    # Pattern 1: 'Sheet Name'!A1 (quoted)
    quoted = re.findall(r"'([^']+)'!", formula)
    refs.update(quoted)

    # Pattern 2: SheetName!A1 (unquoted)
    unquoted = re.findall(r"(?<!')(\w+)!", formula)
    false_positives = {"TRUE", "FALSE", "ERROR", "REF", "NULL", "NAME", "VALUE", "N"}
    for ref in unquoted:
        if ref not in false_positives:
            refs.add(ref)

    refs.discard(current_sheet)
    return sorted(refs)


# ---------------------------------------------------------------------------
# Font color inspection
# ---------------------------------------------------------------------------

def check_font_color(ws, cell_ref: str) -> Dict[str, Any]:
    """
    Inspect font color on a cell and classify against IB color standard.

    Returns:
        {
            "cell": str,
            "rgb": str or None (8-char ARGB hex, e.g. "FF0000FF"),
            "theme": int or None,
            "tint": float or None,
            "classified_as": "blue" | "black" | "green" | "other" | "default",
        }
    """
    cell = ws[cell_ref]
    font_color = cell.font.color

    result = {
        "cell": cell_ref,
        "rgb": None,
        "theme": None,
        "tint": None,
        "classified_as": "default",
    }

    if font_color is None:
        result["classified_as"] = "black"  # Default font is black
        return result

    if font_color.rgb and font_color.rgb != "00000000":
        rgb = str(font_color.rgb)
        result["rgb"] = rgb

        # Normalize: strip alpha if 8-char, compare last 6 chars
        rgb_6 = rgb[-6:].upper()

        if rgb_6 == "0000FF":
            result["classified_as"] = "blue"
        elif rgb_6 == "000000":
            result["classified_as"] = "black"
        elif rgb_6 == "008000":
            result["classified_as"] = "green"
        else:
            result["classified_as"] = "other"

    elif font_color.theme is not None:
        result["theme"] = font_color.theme
        result["tint"] = font_color.tint

        # Theme 1 with no tint = typically black in most Excel themes
        if font_color.theme == 1 and (font_color.tint is None or font_color.tint == 0):
            result["classified_as"] = "black"
        else:
            result["classified_as"] = "other"

    return result


def classify_cell(dwb: DualWorkbook, sheet: str, cell_ref: str) -> Dict[str, Any]:
    """
    Full cell classification: formula type + font color + IB compliance check.

    Returns dict with all read_cell fields plus:
        "font_color": check_font_color result
        "expected_color": "blue" | "black" | "green" (what IB standard requires)
        "color_compliant": bool
    """
    cell_info = read_cell(dwb, sheet, cell_ref)
    color_info = check_font_color(dwb.formula_sheet(sheet), cell_ref)

    # Determine expected color per IB standard
    if cell_info["is_formula"]:
        if cell_info["is_cross_sheet"]:
            expected = "green"
        else:
            expected = "black"
    else:
        # Non-formula cell with a value = hardcoded input
        if cell_info["value"] is not None:
            expected = "blue"
        else:
            expected = "black"  # Empty cell, default

    compliant = color_info["classified_as"] == expected

    return {
        **cell_info,
        "font_color": color_info,
        "expected_color": expected,
        "color_compliant": compliant,
    }


# ---------------------------------------------------------------------------
# Reconciliation checks
# ---------------------------------------------------------------------------

def reconciliation_check(
    dwb: DualWorkbook,
    source_sheet: str,
    source_cell: str,
    dest_sheet: str,
    dest_cell: str,
    label: str,
    tolerance: float = 0.01,
) -> Dict[str, Any]:
    """
    Check that two cells contain the same value (within tolerance).

    Args:
        tolerance: Acceptable absolute difference. Default $0.01M for $M figures.

    Returns:
        {
            "label": str,
            "status": "PASS" | "FAIL" | "NULL",
            "source": "Sheet!Cell=value",
            "dest": "Sheet!Cell=value",
            "delta": float or None,
            "reason": str (if FAIL or NULL),
        }
    """
    source_val = dwb.value_sheet(source_sheet)[source_cell].value
    dest_val = dwb.value_sheet(dest_sheet)[dest_cell].value

    result = {
        "label": label,
        "source": f"{source_sheet}!{source_cell}={source_val}",
        "dest": f"{dest_sheet}!{dest_cell}={dest_val}",
    }

    if source_val is None or dest_val is None:
        result["status"] = "NULL"
        result["delta"] = None
        result["reason"] = f"NULL value: source={'None' if source_val is None else source_val}, dest={'None' if dest_val is None else dest_val}"
        return result

    try:
        delta = abs(float(source_val) - float(dest_val))
    except (ValueError, TypeError):
        result["status"] = "FAIL"
        result["delta"] = None
        result["reason"] = f"Non-numeric values: source={source_val}, dest={dest_val}"
        return result

    result["delta"] = delta

    if delta <= tolerance:
        result["status"] = "PASS"
    else:
        result["status"] = "FAIL"
        result["reason"] = f"Delta {delta:.4f} exceeds tolerance {tolerance}"

    return result


def batch_reconciliation(
    dwb: DualWorkbook,
    pairs: List[Dict[str, str]],
    tolerance: float = 0.01,
) -> Dict[str, Any]:
    """
    Run multiple reconciliation checks.

    Args:
        pairs: List of dicts with keys: label, source_sheet, source_cell, dest_sheet, dest_cell

    Returns:
        {
            "total": int,
            "passed": int,
            "failed": int,
            "null": int,
            "results": list[reconciliation_check results],
        }
    """
    results = []
    for pair in pairs:
        r = reconciliation_check(
            dwb,
            pair["source_sheet"], pair["source_cell"],
            pair["dest_sheet"], pair["dest_cell"],
            pair["label"],
            tolerance=tolerance,
        )
        results.append(r)

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    null = sum(1 for r in results if r["status"] == "NULL")

    return {
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "null": null,
        "results": results,
    }


# ---------------------------------------------------------------------------
# Sheet scanning
# ---------------------------------------------------------------------------

def scan_sheet(
    ws,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_cols: int = DEFAULT_MAX_COLS,
) -> Dict[str, Any]:
    """
    Scan a worksheet and return summary statistics.

    Returns:
        {
            "name": str,
            "actual_rows": int,
            "actual_cols": int,
            "scanned_rows": int,
            "scanned_cols": int,
            "truncated": bool,
            "formula_count": int,
            "hardcode_count": int,
            "empty_count": int,
            "error_cells": list[{"cell": str, "error": str}],
        }
    """
    actual_rows = ws.max_row or 0
    actual_cols = ws.max_column or 0
    scan_r = min(actual_rows, max_rows)
    scan_c = min(actual_cols, max_cols)
    truncated = (actual_rows > max_rows) or (actual_cols > max_cols)

    if truncated:
        print(f"  WARNING: {ws.title} ({actual_rows:,}×{actual_cols}) exceeds scan "
              f"limits ({max_rows:,}×{max_cols}). Partial scan.")

    formula_count = 0
    hardcode_count = 0
    empty_count = 0
    error_cells = []

    for row in range(1, scan_r + 1):
        for col in range(1, scan_c + 1):
            cell = ws.cell(row=row, column=col)
            val = cell.value

            if val is None:
                empty_count += 1
            elif isinstance(val, str):
                if val.startswith("="):
                    formula_count += 1
                else:
                    # Check for error values
                    for err in EXCEL_ERRORS:
                        if err in val:
                            coord = f"{get_column_letter(col)}{row}"
                            error_cells.append({"cell": coord, "error": err})
                            break
                    else:
                        hardcode_count += 1
            else:
                hardcode_count += 1

    return {
        "name": ws.title,
        "actual_rows": actual_rows,
        "actual_cols": actual_cols,
        "scanned_rows": scan_r,
        "scanned_cols": scan_c,
        "truncated": truncated,
        "formula_count": formula_count,
        "hardcode_count": hardcode_count,
        "empty_count": empty_count,
        "error_cells": error_cells,
    }


# ---------------------------------------------------------------------------
# Labeled row extraction (from Phase 0 archetype_extractor pattern)
# ---------------------------------------------------------------------------

def extract_labeled_rows(
    ws,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_cols: int = DEFAULT_MAX_COLS,
    label_cols: int = 3,
    sample_values: int = 5,
    sample_formulas: int = 3,
) -> List[Dict[str, Any]]:
    """
    Extract rows that have text labels in the first N columns.
    Used for identifying assumption rows, line items, and section headers.

    Args:
        label_cols: Number of leftmost columns to check for text labels.
        sample_values: Max number of numeric values to sample per row.
        sample_formulas: Max number of formula texts to sample per row.

    Returns:
        List of dicts with: row, label, sample_values, sample_formulas,
        has_formulas, has_values, is_hardcoded.
    """
    labeled = []
    scan_r = min(max_rows, ws.max_row or 0)
    scan_c = min(max_cols, ws.max_column or 0)

    for row in range(1, scan_r + 1):
        label = None
        for col in range(1, min(label_cols + 1, scan_c + 1)):
            cell = ws.cell(row=row, column=col)
            if cell.value and isinstance(cell.value, str) and len(cell.value.strip()) > 1:
                label = cell.value.strip()
                break

        if not label:
            continue

        values = []
        formulas = []
        for col in range(label_cols + 1, scan_c + 1):
            cell = ws.cell(row=row, column=col)
            val = cell.value
            if val is None:
                continue
            if isinstance(val, str) and val.startswith("="):
                if len(formulas) < sample_formulas:
                    formulas.append((get_column_letter(col), val[:200]))
            elif isinstance(val, (int, float)):
                if len(values) < sample_values:
                    values.append((get_column_letter(col), val))

        labeled.append({
            "row": row,
            "label": label[:100],
            "sample_values": values,
            "sample_formulas": formulas,
            "has_formulas": len(formulas) > 0,
            "has_values": len(values) > 0,
            "is_hardcoded": len(values) > 0 and len(formulas) == 0,
        })

    return labeled


# ---------------------------------------------------------------------------
# CHOOSE formula finder (Phase 3 audit support)
# ---------------------------------------------------------------------------

def find_choose_formulas(
    wb,
    selected_tabs: Optional[List[str]] = None,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_cols: int = DEFAULT_MAX_COLS,
    **kwargs: Any,
) -> List[Dict[str, str]]:
    """
    Find all CHOOSE() formulas across specified tabs and extract the toggle cell reference.

    Args:
        wb: Workbook loaded with data_only=False.
        selected_tabs: List of tab names to scan. If None, scans all tabs.

    Returns:
        List of dicts: {"sheet", "cell", "formula", "toggle_ref"}
        where toggle_ref is the cell reference inside CHOOSE (e.g., "Control_Toggle!$B$5").
    """
    legacy_tabs = kwargs.pop("intuit_tabs", None)
    if kwargs:
        unknown = ", ".join(sorted(kwargs))
        raise TypeError(f"Unexpected keyword argument(s): {unknown}")

    if selected_tabs is None and legacy_tabs is not None:
        selected_tabs = legacy_tabs

    results = []
    tabs = selected_tabs or wb.sheetnames

    choose_pattern = re.compile(r"CHOOSE\s*\(([^,]+),", re.IGNORECASE)

    for tab_name in tabs:
        if tab_name not in wb.sheetnames:
            continue
        ws = wb[tab_name]
        scan_r = min(max_rows, ws.max_row or 0)
        scan_c = min(max_cols, ws.max_column or 0)

        for row in range(1, scan_r + 1):
            for col in range(1, scan_c + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str) and "CHOOSE" in val.upper():
                    coord = f"{get_column_letter(col)}{row}"
                    match = choose_pattern.search(val)
                    toggle_ref = match.group(1).strip() if match else "UNKNOWN"
                    results.append({
                        "sheet": tab_name,
                        "cell": coord,
                        "formula": val[:300],
                        "toggle_ref": toggle_ref,
                    })

    return results


# ---------------------------------------------------------------------------
# Color audit (Phase 3 Suite 5 support)
# ---------------------------------------------------------------------------

def audit_colors(
    dwb: DualWorkbook,
    tab_name: str,
    sample_size: int = 50,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_cols: int = DEFAULT_MAX_COLS,
) -> Dict[str, Any]:
    """
    Sample cells from a tab and check IB color standard compliance.

    Samples formula cells and hardcoded cells, classifies each, and reports
    compliance rate and violations.

    Returns:
        {
            "tab": str,
            "sampled": int,
            "compliant": int,
            "violations": list[classify_cell results where color_compliant=False],
        }
    """
    ws_f = dwb.formula_sheet(tab_name)
    scan_r = min(max_rows, ws_f.max_row or 0)
    scan_c = min(max_cols, ws_f.max_column or 0)

    # Collect candidate cells (non-empty)
    candidates = []
    for row in range(1, scan_r + 1):
        for col in range(1, scan_c + 1):
            val = ws_f.cell(row=row, column=col).value
            if val is not None:
                coord = f"{get_column_letter(col)}{row}"
                candidates.append(coord)

    # Sample
    import random
    if len(candidates) > sample_size:
        sampled = random.sample(candidates, sample_size)
    else:
        sampled = candidates

    violations = []
    compliant_count = 0

    for cell_ref in sampled:
        result = classify_cell(dwb, tab_name, cell_ref)
        if result["color_compliant"]:
            compliant_count += 1
        else:
            violations.append(result)

    return {
        "tab": tab_name,
        "sampled": len(sampled),
        "compliant": compliant_count,
        "violations": violations,
    }


# ---------------------------------------------------------------------------
# Error scan (standalone, without LibreOffice recalc)
# ---------------------------------------------------------------------------

def scan_errors(filepath: str) -> Dict[str, Any]:
    """
    Scan a workbook for Excel error values in cached data.
    This reads cached values (data_only=True) WITHOUT recalculating.
    For a full recalc + scan, use recalc.py instead.

    Returns:
        {
            "total_errors": int,
            "errors_by_type": {"#VALUE!": [locations], ...},
            "errors_by_sheet": {"Sheet1": count, ...},
        }
    """
    wb = load_workbook(filepath, data_only=True)
    errors_by_type = defaultdict(list)
    errors_by_sheet = defaultdict(int)

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        for row in ws.iter_rows():
            for cell in row:
                if cell.value and isinstance(cell.value, str):
                    for err in EXCEL_ERRORS:
                        if err in cell.value:
                            loc = f"{sheet_name}!{cell.coordinate}"
                            errors_by_type[err].append(loc)
                            errors_by_sheet[sheet_name] += 1
                            break

    wb.close()

    total = sum(len(v) for v in errors_by_type.values())

    return {
        "total_errors": total,
        "errors_by_type": dict(errors_by_type),
        "errors_by_sheet": dict(errors_by_sheet),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Excel workbook reader and auditor for the M&A Skill Stack."
    )
    parser.add_argument("filepath", help="Path to .xlsx file")
    parser.add_argument(
        "--mode",
        choices=["scan", "errors", "choose", "colors"],
        default="scan",
        help=(
            "scan: sheet-level summary stats. "
            "errors: scan for cached error values. "
            "choose: find all CHOOSE() formulas and toggle refs. "
            "colors: sample IB color compliance across all tabs."
        ),
    )
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    parser.add_argument("--max-cols", type=int, default=DEFAULT_MAX_COLS)
    parser.add_argument("--sample-size", type=int, default=50,
                        help="Cells to sample per tab in color audit mode.")
    parser.add_argument("--tabs", nargs="*", help="Specific tabs to audit (default: all)")

    args = parser.parse_args()

    if args.mode == "scan":
        wb = load_safe(args.filepath)
        results = []
        for name in wb.sheetnames:
            ws = wb[name]
            stats = scan_sheet(ws, max_rows=args.max_rows, max_cols=args.max_cols)
            results.append(stats)
        wb.close()

        print(json.dumps({
            "file": args.filepath,
            "total_sheets": len(results),
            "sheets": results,
        }, indent=2, default=str))

    elif args.mode == "errors":
        result = scan_errors(args.filepath)
        print(json.dumps(result, indent=2, default=str))

    elif args.mode == "choose":
        wb = load_safe(args.filepath)
        results = find_choose_formulas(
            wb, selected_tabs=args.tabs,
            max_rows=args.max_rows, max_cols=args.max_cols,
        )
        wb.close()

        # Summarize toggle refs
        toggle_refs = defaultdict(int)
        for r in results:
            toggle_refs[r["toggle_ref"]] += 1

        print(json.dumps({
            "total_choose_formulas": len(results),
            "toggle_ref_summary": dict(toggle_refs),
            "formulas": results[:50],  # Cap output
        }, indent=2, default=str))

    elif args.mode == "colors":
        with load_safe(args.filepath, dual=True) as dwb:
            tabs = args.tabs or dwb.sheetnames
            results = []
            for tab in tabs:
                if tab in dwb.sheetnames:
                    result = audit_colors(
                        dwb, tab,
                        sample_size=args.sample_size,
                        max_rows=args.max_rows,
                        max_cols=args.max_cols,
                    )
                    results.append(result)

        total_violations = sum(len(r["violations"]) for r in results)
        total_sampled = sum(r["sampled"] for r in results)

        print(json.dumps({
            "total_tabs_audited": len(results),
            "total_sampled": total_sampled,
            "total_violations": total_violations,
            "tabs": results,
        }, indent=2, default=str))


if __name__ == "__main__":
    main()
