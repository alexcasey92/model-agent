"""
workbook_scanner.py — Phase 0 Step 1: Structural Mapping
Produces a comprehensive tab inventory, formula/hardcode counts,
time axis detection, and model overview statistics.

Usage: python workbook_scanner.py <path_to_xlsx> [--max-rows N] [--max-cols N] [--output-dir DIR]
Output: workbook_scan_results.md
"""

import sys
import os
import re
import json
import argparse
from collections import defaultdict, Counter
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

DEFAULT_MAX_ROWS = 5000
DEFAULT_MAX_COLS = 500


def detect_time_axis(ws, max_scan_cols=200, max_scan_rows=10):
    """Scan first rows for date patterns to detect time axis."""
    dates_found = []
    date_patterns = []
    
    for row in range(1, min(max_scan_rows + 1, ws.max_row + 1)):
        for col in range(1, min(max_scan_cols + 1, ws.max_column + 1)):
            cell = ws.cell(row=row, column=col)
            val = cell.value
            if val is None:
                continue
            
            # Check for datetime objects
            if hasattr(val, 'year') and hasattr(val, 'month'):
                dates_found.append(val)
                continue
            
            # Check string patterns
            if isinstance(val, str):
                val_clean = val.strip()
                # Patterns like "Jan-24", "CY2024", "FY2025", "Q1 2024", "2024E", "2024A"
                patterns = [
                    (r'(CY|FY)\s*20\d{2}', 'annual_labeled'),
                    (r'20\d{2}\s*[AEae]', 'annual_ae'),
                    (r'Q[1-4]\s*\'?\d{2,4}', 'quarterly'),
                    (r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[\s\-]\'?\d{2,4}', 'monthly'),
                    (r'^20\d{2}$', 'annual_plain'),
                ]
                for pattern, ptype in patterns:
                    if re.search(pattern, val_clean, re.IGNORECASE):
                        date_patterns.append((ptype, val_clean, row, col))
                        break
    
    # Determine granularity
    if dates_found:
        dates_sorted = sorted(dates_found)
        if len(dates_sorted) >= 2:
            delta = (dates_sorted[1] - dates_sorted[0]).days
            if delta <= 35:
                granularity = "Monthly"
            elif delta <= 95:
                granularity = "Quarterly"
            else:
                granularity = "Annual"
            return {
                'granularity': granularity,
                'start': str(dates_sorted[0]),
                'end': str(dates_sorted[-1]),
                'count': len(dates_sorted),
                'sample_patterns': []
            }
    
    if date_patterns:
        type_counts = Counter(p[0] for p in date_patterns)
        dominant = type_counts.most_common(1)[0][0]
        gran_map = {
            'monthly': 'Monthly',
            'quarterly': 'Quarterly',
            'annual_labeled': 'Annual',
            'annual_ae': 'Annual',
            'annual_plain': 'Annual'
        }
        samples = [p[1] for p in date_patterns[:8]]
        
        # Detect A/E breakpoint
        ae_break = None
        for ptype, val, r, c in date_patterns:
            if ptype == 'annual_ae':
                if re.search(r'[Aa]$', val.strip()):
                    ae_break = val.strip()
        
        return {
            'granularity': gran_map.get(dominant, 'Unknown'),
            'start': date_patterns[0][1] if date_patterns else 'N/A',
            'end': date_patterns[-1][1] if date_patterns else 'N/A',
            'count': len(date_patterns),
            'sample_patterns': samples,
            'ae_breakpoint': ae_break
        }
    
    return None


def classify_tab(ws, formula_count, hardcode_count, total_cells):
    """Classify tab purpose based on content analysis."""
    rows = ws.max_row or 0
    cols = ws.max_column or 0
    
    # Separator detection
    if rows <= 3 and cols <= 3:
        return "Separator"
    if total_cells <= 5:
        return "Separator"
    
    if total_cells == 0:
        return "Empty"
    
    formula_ratio = formula_count / total_cells if total_cells > 0 else 0
    hardcode_ratio = hardcode_count / total_cells if total_cells > 0 else 0
    
    # Cohort/Detail: many rows and columns with repeating structures
    if rows > 200 and cols > 30:
        return "Cohort/Detail"
    
    # Calculation: formula-heavy
    if formula_ratio > 0.5:
        return "Calculation"
    
    # Data Input: hardcode-heavy
    if hardcode_ratio > 0.6 and formula_ratio < 0.2:
        return "Data Input"
    
    # Presentation: moderate formulas, likely summary
    if rows < 80 and formula_ratio > 0.2:
        return "Presentation"
    
    # Default based on ratios
    if formula_ratio > hardcode_ratio:
        return "Calculation"
    else:
        return "Data Input"


def count_merged_cells(ws):
    """Count merged cell ranges."""
    try:
        return len(ws.merged_cells.ranges)
    except:
        return 0


def scan_workbook(filepath, max_rows=DEFAULT_MAX_ROWS, max_cols=DEFAULT_MAX_COLS):
    """Main scanning function."""
    print(f"Loading workbook: {filepath}")
    print(f"Scan limits: {max_rows:,} rows × {max_cols} cols per tab")
    print("(This may take a minute for large files...)")
    
    # Load with formulas (not data_only) to see formula structure
    wb_formulas = load_workbook(filepath, read_only=False, data_only=False)
    
    results = {
        'filename': os.path.basename(filepath),
        'filesize_mb': round(os.path.getsize(filepath) / (1024*1024), 1),
        'scan_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
        'scan_limits': {'max_rows': max_rows, 'max_cols': max_cols},
        'total_tabs': len(wb_formulas.sheetnames),
        'tabs': [],
        'truncated_tabs': [],
        'hidden_tabs': [],
        'named_ranges': [],
        'external_links': [],
        'summary_stats': {}
    }
    
    # Check for hidden tabs
    for ws in wb_formulas.worksheets:
        if ws.sheet_state == 'hidden':
            results['hidden_tabs'].append(ws.title)
    
    # Named ranges
    try:
        # openpyxl >= 3.1 uses dict-like interface
        for name, defn in wb_formulas.defined_names.items():
            results['named_ranges'].append({
                'name': name,
                'value': str(defn.attr_text)[:100] if hasattr(defn, 'attr_text') else str(defn.value)[:100]
            })
    except Exception:
        try:
            for defn in wb_formulas.defined_names.definedNameList:
                results['named_ranges'].append({
                    'name': defn.name,
                    'value': str(defn.attr_text)[:100]
                })
        except Exception:
            pass  # Skip named ranges if API is incompatible
    
    total_formulas = 0
    total_hardcodes = 0
    total_cells = 0
    total_cross_refs = 0
    
    for idx, sheet_name in enumerate(wb_formulas.sheetnames):
        print(f"  Scanning [{idx+1}/{len(wb_formulas.sheetnames)}]: {sheet_name}")
        ws = wb_formulas[sheet_name]
        
        actual_rows = ws.max_row or 0
        actual_cols = ws.max_column or 0
        
        tab_info = {
            'index': idx + 1,
            'name': sheet_name,
            'max_row': actual_rows,
            'max_col': actual_cols,
            'dimensions': f"{actual_rows}×{actual_cols}",
            'formula_count': 0,
            'hardcode_count': 0,
            'empty_count': 0,
            'text_count': 0,
            'number_count': 0,
            'cross_sheet_refs': set(),
            'has_charts': False,
            'merged_ranges': count_merged_cells(ws),
            'is_hidden': sheet_name in results['hidden_tabs'],
            'is_protected': ws.protection.sheet if ws.protection else False,
            'was_truncated': False,
            'rows_scanned': 0,
            'cols_scanned': 0,
        }
        
        # Scan cells with configurable limits
        scan_r = min(actual_rows, max_rows)
        scan_c = min(actual_cols, max_cols)
        tab_info['rows_scanned'] = scan_r
        tab_info['cols_scanned'] = scan_c
        
        if scan_r < actual_rows or scan_c < actual_cols:
            tab_info['was_truncated'] = True
            results['truncated_tabs'].append({
                'name': sheet_name,
                'actual': f"{actual_rows}×{actual_cols}",
                'scanned': f"{scan_r}×{scan_c}",
            })
            print(f"    ⚠️  Truncated: {actual_rows}×{actual_cols} → scanning {scan_r}×{scan_c}")
        
        for row in range(1, scan_r + 1):
            for col in range(1, scan_c + 1):
                cell = ws.cell(row=row, column=col)
                val = cell.value
                
                if val is None:
                    tab_info['empty_count'] += 1
                    continue
                
                if isinstance(val, str) and val.startswith('='):
                    tab_info['formula_count'] += 1
                    # Detect cross-sheet references
                    refs = re.findall(r"'?([^'!]+)'?!", val)
                    for ref in refs:
                        ref_clean = ref.strip("'")
                        if ref_clean != sheet_name:
                            tab_info['cross_sheet_refs'].add(ref_clean)
                elif isinstance(val, (int, float)):
                    tab_info['number_count'] += 1
                    tab_info['hardcode_count'] += 1
                elif isinstance(val, str):
                    tab_info['text_count'] += 1
                    tab_info['hardcode_count'] += 1
        
        cell_count = tab_info['formula_count'] + tab_info['hardcode_count']
        tab_info['total_populated'] = cell_count
        tab_info['formula_pct'] = round(100 * tab_info['formula_count'] / cell_count, 1) if cell_count > 0 else 0
        tab_info['cross_sheet_refs'] = sorted(tab_info['cross_sheet_refs'])
        tab_info['cross_ref_count'] = len(tab_info['cross_sheet_refs'])
        
        # Classify
        tab_info['classification'] = classify_tab(
            ws, tab_info['formula_count'], tab_info['hardcode_count'], cell_count
        )
        
        # Time axis detection
        time_info = detect_time_axis(ws)
        tab_info['time_axis'] = time_info
        
        # Detect key contents from first few rows
        header_samples = []
        for col in range(1, min(scan_c + 1, 20)):
            for row in range(1, min(6, scan_r + 1)):
                cell = ws.cell(row=row, column=col)
                if cell.value and isinstance(cell.value, str) and len(cell.value.strip()) > 0:
                    header_samples.append(cell.value.strip()[:60])
                    break
        tab_info['header_samples'] = header_samples[:10]
        
        total_formulas += tab_info['formula_count']
        total_hardcodes += tab_info['hardcode_count']
        total_cells += cell_count
        total_cross_refs += tab_info['cross_ref_count']
        
        results['tabs'].append(tab_info)
    
    results['summary_stats'] = {
        'total_formulas': total_formulas,
        'total_hardcodes': total_hardcodes,
        'total_populated_cells': total_cells,
        'formula_pct': round(100 * total_formulas / total_cells, 1) if total_cells > 0 else 0,
        'data_tabs': sum(1 for t in results['tabs'] if t['classification'] not in ('Separator', 'Empty')),
        'separator_tabs': sum(1 for t in results['tabs'] if t['classification'] in ('Separator', 'Empty')),
        'total_cross_refs': total_cross_refs,
        'total_named_ranges': len(results['named_ranges']),
        'hidden_tab_count': len(results['hidden_tabs']),
        'truncated_tab_count': len(results['truncated_tabs']),
    }
    
    wb_formulas.close()
    
    return results


def generate_markdown(results):
    """Generate Phase 0 Step 1 formatted markdown output."""
    lines = []
    lines.append(f"# Structural Mapping — {results['filename']}")
    lines.append(f"*Scan date: {results['scan_date']}*\n")
    
    # Truncation warning
    if results['truncated_tabs']:
        lines.append("> **⚠️ Truncation Warning**: The following tabs exceeded scan limits and were partially scanned.")
        lines.append(f"> Scan limits: {results['scan_limits']['max_rows']:,} rows × {results['scan_limits']['max_cols']} cols.")
        lines.append("> Use `--max-rows` and `--max-cols` to increase limits.\n")
        for t in results['truncated_tabs']:
            lines.append(f"> - **{t['name']}**: {t['actual']} actual → {t['scanned']} scanned")
        lines.append("")
    
    # Model Overview
    ss = results['summary_stats']
    lines.append("## Model Overview\n")
    lines.append("| Attribute | Value |")
    lines.append("|-----------|-------|")
    lines.append(f"| File name | {results['filename']} |")
    lines.append(f"| File size | {results['filesize_mb']} MB |")
    lines.append(f"| Total tabs | {results['total_tabs']} |")
    lines.append(f"| Data/Calculation tabs | {ss['data_tabs']} |")
    lines.append(f"| Separator/Empty tabs | {ss['separator_tabs']} |")
    lines.append(f"| Total populated cells | {ss['total_populated_cells']:,} |")
    lines.append(f"| Total formulas | {ss['total_formulas']:,} |")
    lines.append(f"| Total hardcoded values | {ss['total_hardcodes']:,} |")
    lines.append(f"| Formula % | {ss['formula_pct']}% |")
    lines.append(f"| Named ranges | {ss['total_named_ranges']} |")
    lines.append(f"| Hidden tabs | {ss['hidden_tab_count']} ({', '.join(results['hidden_tabs']) if results['hidden_tabs'] else 'None'}) |")
    if ss['truncated_tab_count'] > 0:
        lines.append(f"| ⚠️ Truncated tabs | {ss['truncated_tab_count']} (see warning above) |")
    lines.append("")
    
    # Tab Inventory
    lines.append("## Tab Inventory\n")
    lines.append("| # | Tab Name | Dimensions (R×C) | Classification | Formulas | Hardcodes | Formula% | Cross-Refs | Time Axis |")
    lines.append("|---|----------|-------------------|---------------|----------|-----------|----------|------------|-----------|")
    
    for t in results['tabs']:
        hidden_flag = " 🔒" if t['is_hidden'] else ""
        protected_flag = " 🛡️" if t['is_protected'] else ""
        truncated_flag = " ⚠️" if t.get('was_truncated') else ""
        time_str = t['time_axis']['granularity'] if t['time_axis'] else "—"
        
        lines.append(
            f"| {t['index']} "
            f"| {t['name']}{hidden_flag}{protected_flag}{truncated_flag} "
            f"| {t['dimensions']} "
            f"| {t['classification']} "
            f"| {t['formula_count']:,} "
            f"| {t['hardcode_count']:,} "
            f"| {t['formula_pct']}% "
            f"| {t['cross_ref_count']} "
            f"| {time_str} |"
        )
    
    lines.append("")
    
    # Detailed Tab Profiles
    lines.append("## Detailed Tab Profiles\n")
    for t in results['tabs']:
        if t['classification'] in ('Separator', 'Empty'):
            continue
        
        lines.append(f"### {t['index']}. {t['name']}")
        lines.append(f"- **Classification**: {t['classification']}")
        lines.append(f"- **Dimensions**: {t['dimensions']} ({t['total_populated']:,} populated cells)")
        lines.append(f"- **Formula/Hardcode split**: {t['formula_count']:,} formulas ({t['formula_pct']}%) / {t['hardcode_count']:,} hardcoded")
        lines.append(f"- **Merged cell ranges**: {t['merged_ranges']}")
        
        if t.get('was_truncated'):
            lines.append(f"- **⚠️ Truncated**: scanned {t['rows_scanned']}×{t['cols_scanned']} of {t['dimensions']}")
        
        if t['time_axis']:
            ta = t['time_axis']
            lines.append(f"- **Time axis**: {ta['granularity']}")
            if ta.get('sample_patterns'):
                lines.append(f"  - Samples: {', '.join(ta['sample_patterns'][:6])}")
            if ta.get('ae_breakpoint'):
                lines.append(f"  - Actuals/Estimate break: {ta['ae_breakpoint']}")
        
        if t['cross_sheet_refs']:
            lines.append(f"- **Cross-sheet references** ({t['cross_ref_count']} tabs): {', '.join(t['cross_sheet_refs'][:15])}")
        
        if t['header_samples']:
            lines.append(f"- **Header samples**: {' | '.join(t['header_samples'][:8])}")
        
        lines.append("")
    
    # Cross-Reference Matrix
    lines.append("## Cross-Reference Summary\n")
    lines.append("Tabs that reference other tabs (dependency flow):\n")
    for t in results['tabs']:
        if t['cross_sheet_refs']:
            refs = ', '.join(t['cross_sheet_refs'][:10])
            more = f" (+{len(t['cross_sheet_refs'])-10} more)" if len(t['cross_sheet_refs']) > 10 else ""
            lines.append(f"- **{t['name']}** → {refs}{more}")
    lines.append("")
    
    # Named Ranges
    if results['named_ranges']:
        lines.append("## Named Ranges\n")
        lines.append("| Name | Reference |")
        lines.append("|------|-----------|")
        for nr in results['named_ranges'][:30]:
            lines.append(f"| {nr['name']} | `{nr['value']}` |")
        if len(results['named_ranges']) > 30:
            lines.append(f"\n*({len(results['named_ranges']) - 30} additional named ranges not shown)*\n")
        lines.append("")
    
    # JSON dump for downstream scripts
    lines.append("## Raw Scan Data (JSON)\n")
    lines.append("<details><summary>Click to expand</summary>\n")
    lines.append("```json")
    lines.append(json.dumps(results, indent=2, default=str))
    lines.append("```\n</details>")
    
    return '\n'.join(lines)


def parse_args():
    parser = argparse.ArgumentParser(description='Phase 0 Step 1: Structural Mapping of Excel workbooks')
    parser.add_argument('filepath', help='Path to the .xlsx file to scan')
    parser.add_argument('--max-rows', type=int, default=DEFAULT_MAX_ROWS,
                        help=f'Maximum rows to scan per tab (default: {DEFAULT_MAX_ROWS})')
    parser.add_argument('--max-cols', type=int, default=DEFAULT_MAX_COLS,
                        help=f'Maximum columns to scan per tab (default: {DEFAULT_MAX_COLS})')
    parser.add_argument('--output-dir', type=str, default=None,
                        help='Output directory for results (default: current working directory)')
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_args()
    
    if not os.path.exists(args.filepath):
        print(f"File not found: {args.filepath}")
        sys.exit(1)
    
    results = scan_workbook(args.filepath, max_rows=args.max_rows, max_cols=args.max_cols)
    markdown = generate_markdown(results)
    
    out_dir = args.output_dir or os.getcwd()
    outpath = os.path.join(out_dir, 'workbook_scan_results.md')
    with open(outpath, 'w') as f:
        f.write(markdown)
    
    print(f"\nScan complete. Results written to: {outpath}")
    print(f"Total tabs: {results['total_tabs']}")
    print(f"Data tabs: {results['summary_stats']['data_tabs']}")
    print(f"Total formulas: {results['summary_stats']['total_formulas']:,}")
    print(f"Total cells: {results['summary_stats']['total_populated_cells']:,}")
    if results['truncated_tabs']:
        print(f"⚠️  {len(results['truncated_tabs'])} tab(s) were truncated. Use --max-rows to increase scan depth.")
