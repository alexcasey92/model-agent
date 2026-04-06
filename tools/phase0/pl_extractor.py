"""
pl_extractor.py — Phase 0: Seller P&L Value Extraction
Opens a seller model with data_only=True, identifies P&L tabs and key line
items (revenue, COGS, gross profit), extracts period-by-period values, and
outputs a seller_pl.json for downstream cube reconciliation.

Monthly seller models produce JSON directly compatible with cube_ingest.py
--seller-pl. Annual or quarterly seller models produce JSON keyed by the
source granularity (e.g., "CY2024", "2024-Q1"); the Corp Dev Manager must
redistribute to monthly keys before passing to cube_ingest.

Produces two outputs:
  1. seller_pl.json — period-keyed P&L values for cube reconciliation
  2. pl_extraction_report.md — confidence-tagged mapping for human review

The human MUST review the mapping report before using the JSON downstream.
This tool produces a best-guess extraction, not a validated one.

Usage:
  python pl_extractor.py <path_to_xlsx> [--tab "Summary P&L"] [--output-dir DIR]
  python pl_extractor.py <path_to_xlsx> --list-tabs   # just show candidate tabs

Output: seller_pl.json, pl_extraction_report.md
"""

import sys
import os
import re
import json
import argparse
from datetime import datetime
from collections import OrderedDict
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Tab name patterns ranked by specificity (higher = more confident match)
TAB_NAME_PATTERNS = [
    (r"summary\s*p\s*[&/]?\s*l", 0.95, "Summary P&L"),
    (r"consolidated\s*p\s*[&/]?\s*l", 0.95, "Consolidated P&L"),
    (r"\bp\s*[&/]\s*l\b", 0.85, "P&L"),
    (r"\bprofit\s*(and|&)?\s*loss\b", 0.85, "Profit & Loss"),
    (r"\bincome\s*statement\b", 0.85, "Income Statement"),
    (r"\bfinancial\s*summary\b", 0.60, "Financial Summary"),
    (r"\bfinancials\b", 0.50, "Financials"),
    (r"\brevenue\s*summary\b", 0.50, "Revenue Summary"),
    (r"\bsummary\b", 0.30, "Summary (generic)"),
]

# Row label patterns for key P&L line items.
# Each tuple: (compiled_regex, canonical_name, confidence).
# Patterns are intentionally broad — the confidence report tells the human
# which rows matched and why, so they can correct mismatches.
ROW_LABEL_PATTERNS = [
    # Revenue
    (re.compile(r"^total\s+(?:net\s+)?revenue$", re.I), "revenue", 0.95),
    (re.compile(r"^net\s+revenue$", re.I), "revenue", 0.90),
    (re.compile(r"^(?:total\s+)?revenue$", re.I), "revenue", 0.85),
    (re.compile(r"^(?:total\s+)?(?:net\s+)?sales$", re.I), "revenue", 0.75),
    (re.compile(r"^gross\s+revenue$", re.I), "revenue", 0.70),
    # Gross Profit
    (re.compile(r"^gross\s+profit$", re.I), "gross_profit", 0.95),
    (re.compile(r"^total\s+gross\s+profit$", re.I), "gross_profit", 0.95),
    (re.compile(r"^gross\s+margin$", re.I), "gross_profit", 0.70),
    (re.compile(r"^(?:total\s+)?contribution\s+margin$", re.I), "gross_profit", 0.60),
    # COGS (informational — used in confidence report but not in seller_pl.json)
    (re.compile(r"^cost\s+of\s+(?:goods\s+sold|revenue|sales)$", re.I), "cogs", 0.90),
    (re.compile(r"^COGS$", re.I), "cogs", 0.90),
    (re.compile(r"^total\s+cost\s+of\s+(?:goods\s+sold|revenue|sales)$", re.I), "cogs", 0.90),
    (re.compile(r"^(?:total\s+)?direct\s+costs?$", re.I), "cogs", 0.60),
    # Operating income (bonus context for human review)
    (re.compile(r"^operating\s+income$", re.I), "operating_income", 0.85),
    (re.compile(r"^(?:adj(?:usted)?\s+)?EBITDA$", re.I), "ebitda", 0.80),
]

# Period header patterns — intentionally reuses logic from workbook_scanner
# but operates on column headers rather than a full tab scan.
PERIOD_PATTERNS = [
    (re.compile(r"(CY|FY)\s*20\d{2}", re.I), "annual_labeled"),
    (re.compile(r"20\d{2}\s*[AEae]", re.I), "annual_ae"),
    (re.compile(r"Q[1-4]\s*'?\d{2,4}", re.I), "quarterly"),
    (re.compile(
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[\s\-]'?\d{2,4}", re.I
    ), "monthly"),
    (re.compile(r"^20\d{2}$"), "annual_plain"),
    (re.compile(r"^\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}$"), "date_string"),
]

# Month abbreviation map for normalization
MONTH_ABBR = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


# ---------------------------------------------------------------------------
# Tab identification
# ---------------------------------------------------------------------------

def score_tab_name(name):
    """Score a tab name against P&L patterns. Returns (score, match_reason) or None."""
    name_clean = name.strip()
    for pattern, confidence, reason in TAB_NAME_PATTERNS:
        if re.search(pattern, name_clean, re.IGNORECASE):
            return confidence, reason
    return None


def score_tab_content(ws, max_scan_rows=50, label_col=1):
    """
    Score a tab's content by scanning row labels for P&L line item keywords.
    Returns (score, matched_items) where matched_items is a list of
    (row, label, canonical_name, confidence).
    """
    matches = []
    seen_canonical = set()

    for row in range(1, min(max_scan_rows + 1, (ws.max_row or 0) + 1)):
        # Check columns A and B for labels (some models indent in column B)
        for col in [label_col, label_col + 1]:
            cell_val = ws.cell(row=row, column=col).value
            if not isinstance(cell_val, str):
                continue
            label = cell_val.strip()
            if not label or len(label) > 80:
                continue

            for regex, canonical, conf in ROW_LABEL_PATTERNS:
                if regex.match(label):
                    matches.append((row, col, label, canonical, conf))
                    seen_canonical.add(canonical)
                    break  # first match wins per cell

    # A real P&L tab should have at least revenue
    if "revenue" not in seen_canonical:
        return 0.0, matches

    # Score: base 0.4 for having revenue, +0.2 for GP, +0.1 for COGS,
    # +0.1 for operating income/EBITDA
    score = 0.40
    if "gross_profit" in seen_canonical:
        score += 0.20
    if "cogs" in seen_canonical:
        score += 0.10
    if "operating_income" in seen_canonical or "ebitda" in seen_canonical:
        score += 0.10
    # Bonus if multiple key items present
    if len(seen_canonical) >= 3:
        score += 0.10

    return min(score, 1.0), matches


def identify_pl_tabs(wb, max_scan_rows=50):
    """
    Identify candidate P&L tabs in the workbook.
    Returns list of dicts sorted by combined score (descending):
      [{tab_name, name_score, name_reason, content_score, combined_score,
        matched_items, is_hidden}]
    """
    candidates = []

    for ws in wb.worksheets:
        name_result = score_tab_name(ws.title)
        name_score = name_result[0] if name_result else 0.0
        name_reason = name_result[1] if name_result else "No name match"

        content_score, matched_items = score_tab_content(ws, max_scan_rows)

        combined = 0.5 * name_score + 0.5 * content_score

        # Skip if nothing matched at all
        if combined < 0.10:
            continue

        candidates.append({
            "tab_name": ws.title,
            "name_score": round(name_score, 2),
            "name_reason": name_reason,
            "content_score": round(content_score, 2),
            "combined_score": round(combined, 2),
            "matched_items": matched_items,
            "is_hidden": ws.sheet_state == "hidden",
        })

    candidates.sort(key=lambda c: c["combined_score"], reverse=True)
    return candidates


# ---------------------------------------------------------------------------
# Period detection from column headers
# ---------------------------------------------------------------------------

def normalize_period(raw_value):
    """
    Attempt to normalize a column header value to YYYY-MM format.
    Returns (normalized_string, granularity) or (None, None) if not parseable.
    """
    if raw_value is None:
        return None, None

    # Handle datetime objects directly
    if hasattr(raw_value, "year") and hasattr(raw_value, "month"):
        return f"{raw_value.year}-{raw_value.month:02d}", "monthly"

    if not isinstance(raw_value, str):
        raw_value = str(raw_value).strip()

    val = raw_value.strip()
    if not val:
        return None, None

    # Monthly: "Jan-24", "Mar 2024", "Jan-2024", "Feb '24"
    m_monthly = re.match(
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[\s\-]'?(\d{2,4})$", val, re.I
    )
    if m_monthly:
        month_num = MONTH_ABBR[m_monthly.group(1).lower()[:3]]
        year_str = m_monthly.group(2)
        year = int(year_str) if len(year_str) == 4 else 2000 + int(year_str)
        return f"{year}-{month_num:02d}", "monthly"

    # Annual labeled: "CY2024", "FY2025"
    m_annual = re.match(r"(CY|FY)\s*(\d{4})", val, re.I)
    if m_annual:
        return f"{m_annual.group(1).upper()}{m_annual.group(2)}", "annual"

    # Annual with A/E: "2024A", "2025E"
    m_ae = re.match(r"(\d{4})\s*([AEae])", val)
    if m_ae:
        return f"{m_ae.group(1)}{m_ae.group(2).upper()}", "annual"

    # Quarterly: "Q1 2024", "Q1'24", "Q1 '24"
    m_q = re.match(r"Q([1-4])\s*'?(\d{2,4})", val, re.I)
    if m_q:
        year_str = m_q.group(2)
        year = int(year_str) if len(year_str) == 4 else 2000 + int(year_str)
        q = int(m_q.group(1))
        # Map quarter to first month of quarter for consistency
        month = (q - 1) * 3 + 1
        return f"{year}-Q{q}", "quarterly"

    # Plain year: "2024"
    m_year = re.match(r"^(20\d{2})$", val)
    if m_year:
        return m_year.group(1), "annual"

    # Date string: "1/1/2024", "2024-01-01"
    m_iso = re.match(r"(\d{4})-(\d{1,2})-\d{1,2}", val)
    if m_iso:
        return f"{m_iso.group(1)}-{int(m_iso.group(2)):02d}", "monthly"

    m_us = re.match(r"(\d{1,2})/\d{1,2}/(\d{2,4})", val)
    if m_us:
        year_str = m_us.group(2)
        year = int(year_str) if len(year_str) == 4 else 2000 + int(year_str)
        month = int(m_us.group(1))
        if 1 <= month <= 12:
            return f"{year}-{month:02d}", "monthly"

    return None, None


def detect_period_columns(ws, max_scan_rows=5, max_scan_cols=200):
    """
    Scan the first few rows for period headers.
    Returns list of (col_index, normalized_period, granularity, raw_value, header_row).
    """
    period_cols = []

    for row in range(1, min(max_scan_rows + 1, (ws.max_row or 0) + 1)):
        row_periods = []
        for col in range(1, min(max_scan_cols + 1, (ws.max_column or 0) + 1)):
            val = ws.cell(row=row, column=col).value
            normalized, granularity = normalize_period(val)
            if normalized:
                raw = str(val).strip() if val is not None else ""
                row_periods.append((col, normalized, granularity, raw, row))

        # Accept rows with 3+ period columns (avoid false positives from
        # a stray "2024" in a title row)
        if len(row_periods) >= 3:
            # If we already found period columns, prefer the row with more
            if len(row_periods) > len(period_cols):
                period_cols = row_periods

    return period_cols


# ---------------------------------------------------------------------------
# Value extraction
# ---------------------------------------------------------------------------

def extract_pl_values(ws, matched_items, period_cols):
    """
    Extract values for each matched line item across all detected periods.

    Returns dict:
      {canonical_name: {normalized_period: value, ...}, ...}
    and a diagnostics list for the confidence report.
    """
    extracted = {}
    diagnostics = []

    for row, label_col, label, canonical, conf in matched_items:
        if canonical not in ("revenue", "gross_profit"):
            # Only extract revenue and GP for the seller_pl.json
            # Other items go into diagnostics only
            diag_values = {}
            for col, period, gran, raw, hdr_row in period_cols:
                cell_val = ws.cell(row=row, column=col).value
                if isinstance(cell_val, (int, float)):
                    diag_values[period] = cell_val
            diagnostics.append({
                "row": row,
                "label": label,
                "canonical": canonical,
                "confidence": conf,
                "sample_values": dict(list(diag_values.items())[:6]),
            })
            continue

        values = OrderedDict()
        null_count = 0
        numeric_count = 0

        for col, period, gran, raw, hdr_row in period_cols:
            cell_val = ws.cell(row=row, column=col).value
            if isinstance(cell_val, (int, float)):
                values[period] = cell_val
                numeric_count += 1
            else:
                null_count += 1

        coverage = numeric_count / (numeric_count + null_count) if (numeric_count + null_count) > 0 else 0

        extracted[canonical] = values
        diagnostics.append({
            "row": row,
            "label": label,
            "canonical": canonical,
            "confidence": conf,
            "periods_found": numeric_count,
            "periods_null": null_count,
            "coverage": round(coverage, 2),
            "sample_values": dict(list(values.items())[:6]),
        })

    return extracted, diagnostics


# ---------------------------------------------------------------------------
# Output generation
# ---------------------------------------------------------------------------

def build_seller_pl_json(extracted, period_cols):
    """
    Build the seller_pl.json dict from extracted P&L rows.

    Output keying depends on the seller model's granularity:
      - Monthly source  → {"YYYY-MM": {"revenue": X, "gross_profit": Y}, ...}
        This format is directly compatible with cube_ingest reconcile_to_pl().
      - Annual source   → {"CY2024": {...}, ...}
      - Quarterly source → {"2024-Q1": {...}, ...}

    Annual and quarterly outputs require the Corp Dev Manager to redistribute
    values to monthly keys before passing to cube_ingest --seller-pl.
    The pl_extraction_report.md flags this when detected.
    """
    revenue_data = extracted.get("revenue", {})
    gp_data = extracted.get("gross_profit", {})

    all_periods = sorted(set(list(revenue_data.keys()) + list(gp_data.keys())))

    result = OrderedDict()
    for period in all_periods:
        entry = {}
        if period in revenue_data:
            entry["revenue"] = round(revenue_data[period], 2)
        if period in gp_data:
            entry["gross_profit"] = round(gp_data[period], 2)
        if entry:
            result[period] = entry

    return result


def detect_units(values_dict):
    """
    Heuristic: try to detect if values are in thousands, millions, or raw dollars.
    Returns (suspected_units, max_value) for display in the confidence report.
    """
    if not values_dict:
        return "unknown", 0

    vals = [abs(v) for v in values_dict.values() if isinstance(v, (int, float)) and v != 0]
    if not vals:
        return "unknown", 0

    max_val = max(vals)
    median_val = sorted(vals)[len(vals) // 2]

    # Very rough heuristics — this is flagged for human review, not trusted blindly
    if median_val < 100:
        return "likely_millions", max_val
    elif median_val < 100_000:
        return "likely_thousands", max_val
    else:
        return "likely_raw_dollars", max_val

    return "unknown", max_val


def generate_report(
    filepath, selected_tab, candidates, period_cols,
    extracted, diagnostics, seller_pl, granularity,
):
    """Generate the confidence-tagged markdown report for human review."""
    lines = []
    lines.append(f"# P&L Extraction Report — {os.path.basename(filepath)}")
    lines.append(f"*Extracted: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n")
    lines.append("> **⚠️ HUMAN REVIEW REQUIRED**: This is a best-guess extraction.")
    lines.append("> Verify the tab selection, row mappings, period alignment, and units")
    lines.append("> before using `seller_pl.json` with `cube_ingest.py --seller-pl`.\n")

    # --- Tab Selection ---
    lines.append("## Tab Selection\n")
    lines.append(f"**Selected tab**: `{selected_tab}`\n")

    if len(candidates) > 1:
        lines.append("### All Candidates (ranked by combined score)\n")
        lines.append("| Rank | Tab Name | Name Score | Content Score | Combined | Name Match Reason |")
        lines.append("|------|----------|-----------|--------------|----------|-------------------|")
        for i, c in enumerate(candidates):
            marker = " ← selected" if c["tab_name"] == selected_tab else ""
            hidden = " (hidden)" if c["is_hidden"] else ""
            lines.append(
                f"| {i+1} | {c['tab_name']}{hidden}{marker} "
                f"| {c['name_score']:.2f} "
                f"| {c['content_score']:.2f} "
                f"| {c['combined_score']:.2f} "
                f"| {c['name_reason']} |"
            )
        lines.append("")
        if candidates[0]["combined_score"] - candidates[1]["combined_score"] < 0.15:
            lines.append(
                "> **⚠️ Close scores**: The top two candidates are within 0.15. "
                "Verify the selected tab is the correct P&L.\n"
            )
    elif len(candidates) == 1:
        lines.append(f"Only one candidate found (combined score: {candidates[0]['combined_score']:.2f}).\n")
    else:
        lines.append("**No candidates found.** Tab was specified via --tab flag.\n")

    # --- Period Detection ---
    lines.append("## Period Detection\n")
    lines.append(f"**Granularity**: {granularity}")
    lines.append(f"**Periods found**: {len(period_cols)}")
    if period_cols:
        first = period_cols[0]
        last = period_cols[-1]
        lines.append(f"**Range**: {first[1]} → {last[1]}")
        lines.append(f"**Header row**: {first[4]}")

        # Show period samples
        samples = [f"`{p[1]}` (col {get_column_letter(p[0])})" for p in period_cols[:8]]
        if len(period_cols) > 8:
            samples.append(f"... +{len(period_cols)-8} more")
        lines.append(f"**Samples**: {', '.join(samples)}")
    lines.append("")

    # --- Row Mappings ---
    lines.append("## Row Mappings\n")
    lines.append("### Extracted to seller_pl.json\n")
    lines.append("| Row | Label | Mapped To | Confidence | Coverage | Sample Values |")
    lines.append("|-----|-------|-----------|-----------|----------|---------------|")

    for d in diagnostics:
        if d["canonical"] in ("revenue", "gross_profit"):
            samples_str = ", ".join(
                f"{k}: {v:,.0f}" for k, v in list(d["sample_values"].items())[:4]
            )
            lines.append(
                f"| {d['row']} | {d['label']} | **{d['canonical']}** "
                f"| {d['confidence']:.2f} "
                f"| {d.get('coverage', 'N/A')} "
                f"| {samples_str} |"
            )
    lines.append("")

    if any(d["canonical"] not in ("revenue", "gross_profit") for d in diagnostics):
        lines.append("### Additional Line Items Detected (not in JSON)\n")
        lines.append("| Row | Label | Mapped To | Confidence | Sample Values |")
        lines.append("|-----|-------|-----------|-----------|---------------|")
        for d in diagnostics:
            if d["canonical"] not in ("revenue", "gross_profit"):
                samples_str = ", ".join(
                    f"{k}: {v:,.0f}" for k, v in list(d["sample_values"].items())[:4]
                )
                lines.append(
                    f"| {d['row']} | {d['label']} | {d['canonical']} "
                    f"| {d['confidence']:.2f} "
                    f"| {samples_str} |"
                )
        lines.append("")

    # --- Units Check ---
    lines.append("## Units Check\n")
    rev_values = extracted.get("revenue", {})
    units_guess, max_val = detect_units(rev_values)
    lines.append(f"**Revenue max value**: {max_val:,.2f}")
    lines.append(f"**Suspected units**: {units_guess}")
    lines.append("")

    if units_guess == "likely_thousands":
        lines.append(
            "> **⚠️ Units**: Values appear to be in $000s. The `seller_pl.json` "
            "contains raw extracted values. You may need to multiply by 1,000 "
            "before feeding to `cube_ingest.py` if the cube is in raw dollars.\n"
        )
    elif units_guess == "likely_millions":
        lines.append(
            "> **⚠️ Units**: Values appear to be in $M. The `seller_pl.json` "
            "contains raw extracted values. You may need to multiply by 1,000,000 "
            "before feeding to `cube_ingest.py` if the cube is in raw dollars.\n"
        )

    # --- JSON Preview ---
    lines.append("## seller_pl.json Preview\n")
    lines.append("```json")
    preview = OrderedDict(list(seller_pl.items())[:8])
    lines.append(json.dumps(preview, indent=2))
    if len(seller_pl) > 8:
        lines.append(f"  // ... +{len(seller_pl)-8} more periods")
    lines.append("```\n")

    # --- Checklist ---
    lines.append("## Human Review Checklist\n")
    lines.append("- [ ] Correct tab selected? (check tab name and content)")
    lines.append("- [ ] Revenue row is the right total line (not a sub-segment)?")
    lines.append("- [ ] Gross profit row maps correctly (not operating income)?")
    lines.append("- [ ] Period alignment: do the periods match what you see in the model?")
    lines.append("- [ ] Units: are values in the same denomination as the cube?")
    lines.append("- [ ] No sign issues: revenue should be positive, COGS positive (cost convention)?")
    lines.append("- [ ] Actuals vs. forecast: do you want to include forecast periods?")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def extract_seller_pl(filepath, tab_name=None, output_dir=None, list_tabs=False):
    """
    Main extraction pipeline.

    Args:
        filepath: Path to the seller model .xlsx
        tab_name: Optional explicit tab name (skips auto-detection)
        output_dir: Output directory (default: cwd)
        list_tabs: If True, just list candidate tabs and exit

    Returns:
        (seller_pl_dict, report_markdown) or None if list_tabs mode
    """
    out_dir = output_dir or os.getcwd()

    # Load with data_only=True to get computed values
    print(f"Loading workbook (data_only=True): {filepath}")
    wb = load_workbook(filepath, read_only=False, data_only=True)

    # Also load formula version for content scoring (row labels are the same
    # but we need data_only for values)
    # Actually, data_only workbook still has labels — formulas just show
    # cached values. Labels (text) are the same either way.

    # --- Step 1: Identify candidate tabs ---
    print("Step 1: Identifying P&L candidate tabs...")
    candidates = identify_pl_tabs(wb, max_scan_rows=60)

    if list_tabs:
        print(f"\nFound {len(candidates)} candidate tab(s):\n")
        for i, c in enumerate(candidates):
            hidden = " (hidden)" if c["is_hidden"] else ""
            print(f"  {i+1}. {c['tab_name']}{hidden}")
            print(f"     Name score: {c['name_score']:.2f} ({c['name_reason']})")
            print(f"     Content score: {c['content_score']:.2f}")
            print(f"     Combined: {c['combined_score']:.2f}")
            if c["matched_items"]:
                for row, col, label, canonical, conf in c["matched_items"]:
                    print(f"       Row {row}: \"{label}\" → {canonical} ({conf:.2f})")
            print()
        wb.close()
        return None

    # --- Step 2: Select tab ---
    selected_tab = None
    if tab_name:
        # Explicit tab specified
        if tab_name in wb.sheetnames:
            selected_tab = tab_name
            print(f"Step 2: Using specified tab: {selected_tab}")
        else:
            # Try case-insensitive match
            for name in wb.sheetnames:
                if name.lower() == tab_name.lower():
                    selected_tab = name
                    break
            if selected_tab:
                print(f"Step 2: Using specified tab (case-insensitive match): {selected_tab}")
            else:
                print(f"ERROR: Tab '{tab_name}' not found in workbook.")
                print(f"Available tabs: {', '.join(wb.sheetnames)}")
                wb.close()
                sys.exit(1)
    elif candidates:
        selected_tab = candidates[0]["tab_name"]
        print(f"Step 2: Auto-selected tab: {selected_tab} (score: {candidates[0]['combined_score']:.2f})")
        if len(candidates) > 1 and candidates[0]["combined_score"] - candidates[1]["combined_score"] < 0.15:
            print(f"  ⚠️  Close runner-up: {candidates[1]['tab_name']} ({candidates[1]['combined_score']:.2f})")
            print("  Review the extraction report to verify correct tab.")
    else:
        print("ERROR: No P&L candidate tabs found.")
        print("Use --tab to specify the tab name explicitly.")
        print(f"Available tabs: {', '.join(wb.sheetnames)}")
        wb.close()
        sys.exit(1)

    ws = wb[selected_tab]

    # --- Step 3: Detect period columns ---
    print("Step 3: Detecting period columns...")
    period_cols = detect_period_columns(ws)
    if not period_cols:
        print("ERROR: No period columns detected in the selected tab.")
        print("This may mean the P&L uses an unexpected date format.")
        wb.close()
        sys.exit(1)

    granularities = set(p[2] for p in period_cols)
    primary_gran = max(set(p[2] for p in period_cols), key=lambda g: sum(1 for p in period_cols if p[2] == g))
    print(f"  Found {len(period_cols)} period columns ({primary_gran})")

    # --- Step 4: Extract row matches ---
    print("Step 4: Matching P&L line items...")
    # Re-run content scoring on the selected tab to get matched_items
    _, matched_items = score_tab_content(ws, max_scan_rows=80)

    if not matched_items:
        print("ERROR: No P&L line items found in the selected tab.")
        wb.close()
        sys.exit(1)

    # De-duplicate: if multiple rows match the same canonical name,
    # keep the one with the highest confidence. If tied, keep the first
    # (which is typically the total line above sub-items).
    best_by_canonical = {}
    for item in matched_items:
        row, col, label, canonical, conf = item
        if canonical not in best_by_canonical or conf > best_by_canonical[canonical][4]:
            best_by_canonical[canonical] = item
    matched_deduped = sorted(best_by_canonical.values(), key=lambda x: x[0])

    rev_items = [m for m in matched_deduped if m[3] == "revenue"]
    gp_items = [m for m in matched_deduped if m[3] == "gross_profit"]
    print(f"  Revenue rows: {len(rev_items)}")
    print(f"  Gross profit rows: {len(gp_items)}")
    print(f"  Other line items: {len(matched_deduped) - len(rev_items) - len(gp_items)}")

    # --- Step 5: Extract values ---
    print("Step 5: Extracting values...")
    extracted, diagnostics = extract_pl_values(ws, matched_deduped, period_cols)

    # --- Step 6: Build outputs ---
    print("Step 6: Building seller_pl.json...")
    seller_pl = build_seller_pl_json(extracted, period_cols)

    report = generate_report(
        filepath, selected_tab, candidates, period_cols,
        extracted, diagnostics, seller_pl, primary_gran,
    )

    # Write outputs
    json_path = os.path.join(out_dir, "seller_pl.json")
    with open(json_path, "w") as f:
        json.dump(seller_pl, f, indent=2)
    print(f"\n✓ seller_pl.json written to: {json_path}")

    report_path = os.path.join(out_dir, "pl_extraction_report.md")
    with open(report_path, "w") as f:
        f.write(report)
    print(f"✓ pl_extraction_report.md written to: {report_path}")

    print(f"\nExtracted {len(seller_pl)} periods from tab '{selected_tab}'")
    if "revenue" in extracted:
        print(f"  Revenue periods: {len(extracted['revenue'])}")
    if "gross_profit" in extracted:
        print(f"  Gross profit periods: {len(extracted['gross_profit'])}")

    wb.close()
    return seller_pl, report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Phase 0: Extract seller P&L values for cube reconciliation"
    )
    parser.add_argument("filepath", help="Path to the seller model .xlsx")
    parser.add_argument(
        "--tab", type=str, default=None,
        help="Explicit P&L tab name (skip auto-detection)"
    )
    parser.add_argument(
        "--output-dir", type=str, default=None,
        help="Output directory (default: current working directory)"
    )
    parser.add_argument(
        "--list-tabs", action="store_true",
        help="List candidate P&L tabs and exit (no extraction)"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if not os.path.exists(args.filepath):
        print(f"File not found: {args.filepath}")
        sys.exit(1)

    extract_seller_pl(
        args.filepath,
        tab_name=args.tab,
        output_dir=args.output_dir,
        list_tabs=args.list_tabs,
    )
