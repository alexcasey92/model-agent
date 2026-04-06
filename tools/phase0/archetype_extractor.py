"""
archetype_extractor.py — Modified Phase 0 for Archetype Methodology Extraction
Instead of deal diligence, this script extracts HOW the model works:
- Revenue build methodology (top-down vs bottoms-up vs cohort)
- Unit economics formula chains
- Key driver logic and sensitivity levers
- Cohort/vintage structures
- Assumption architecture (where are inputs, how do they flow)

Usage: python archetype_extractor.py <path_to_xlsx> [--max-rows N] [--max-cols N] [--output-dir DIR]
Output: archetype_extraction_results.md
"""

import sys
import os
import re
import json
import argparse
from collections import defaultdict, Counter
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

DEFAULT_MAX_ROWS = 5000
DEFAULT_MAX_COLS = 500


def extract_labeled_rows(ws, max_rows=DEFAULT_MAX_ROWS, max_cols=DEFAULT_MAX_COLS):
    """Extract rows that have text labels in column A/B (assumption rows, line items)."""
    labeled_rows = []
    
    scan_r = min(max_rows, (ws.max_row or 0))
    scan_c = min(max_cols, (ws.max_column or 0))
    
    for row in range(1, scan_r + 1):
        label = None
        for col in range(1, min(4, scan_c + 1)):
            cell = ws.cell(row=row, column=col)
            if cell.value and isinstance(cell.value, str) and len(cell.value.strip()) > 1:
                label = cell.value.strip()
                break
        
        if not label:
            continue
        
        # Sample values from columns to the right
        values = []
        formulas = []
        for col in range(3, scan_c + 1):
            cell = ws.cell(row=row, column=col)
            val = cell.value
            if val is None:
                continue
            if isinstance(val, str) and val.startswith('='):
                formulas.append((col, val[:200]))
            elif isinstance(val, (int, float)):
                values.append((col, val))
        
        if label or values or formulas:
            labeled_rows.append({
                'row': row,
                'label': label[:100] if label else '',
                'sample_values': values[:5],
                'sample_formulas': formulas[:3],
                'has_formulas': len(formulas) > 0,
                'has_values': len(values) > 0,
                'is_hardcoded': len(values) > 0 and len(formulas) == 0,
            })
    
    return labeled_rows


def detect_revenue_methodology(labeled_rows, sheet_name):
    """Analyze labeled rows to detect revenue modeling approach."""
    labels_lower = [r['label'].lower() for r in labeled_rows]
    all_labels = ' '.join(labels_lower)
    
    signals = {
        'cohort': 0,
        'bottoms_up': 0,
        'top_down': 0,
        'hybrid': 0,
    }
    
    # Cohort signals
    cohort_terms = ['cohort', 'vintage', 'activation', 'retention', 'churn curve', 
                    'month 1', 'month 2', 'year 1', 'year 2', 'ltv', 'lifetime',
                    'survival', 'decay', 'waterfall']
    for term in cohort_terms:
        if term in all_labels:
            signals['cohort'] += 1
    
    # Bottoms-up signals
    bu_terms = ['customers', 'users', 'subscribers', 'arpu', 'arpc', 'aov',
                'volume', 'transactions', 'seats', 'units', 'penetration',
                'conversion', 'acquisition', 'new customers', 'existing customers',
                'merchants', 'accounts', 'logos', 'deposits', 'balances',
                'spend', 'tpv', 'gmv']
    for term in bu_terms:
        if term in all_labels:
            signals['bottoms_up'] += 1
    
    # Top-down signals
    td_terms = ['growth rate', 'yoy', 'cagr', 'total revenue', 'revenue growth',
                'market share', 'tam', 'sam', 'som']
    for term in td_terms:
        if term in all_labels:
            signals['top_down'] += 1
    
    dominant = max(signals, key=signals.get)
    if signals['cohort'] > 0 and signals['bottoms_up'] > 0:
        dominant = 'hybrid (cohort + bottoms-up)'
    
    return {
        'methodology': dominant,
        'signals': signals,
        'evidence': {k: v for k, v in signals.items() if v > 0}
    }


def detect_key_drivers(labeled_rows):
    """Identify key assumption/driver rows (hardcoded inputs that other things depend on)."""
    drivers = []
    
    driver_keywords = [
        # Universal
        'growth', 'rate', 'margin', 'churn', 'retention', 'penetration',
        'assumption', 'scenario', 'case', 'toggle', 'switch',
        'inflation', 'escalation', 'headcount', 'fte', 'salary',
        'price', 'pricing', 'volume', 'mix', 'share',
        'discount', 'wacc', 'terminal',
        # SaaS-specific
        'arpu', 'arpc', 'aov', 'take rate', 'attach', 'conversion',
        'cac', 'ltv', 'payback', 'mrr', 'arr', 'nrr',
        # Payments/Deposits-specific
        'interchange', 'basis points', 'bps', 'yield', 'spread',
        'sofr', 'fed funds', 'interest', 'nim', 'net interest',
        'tpv', 'take rate', 'cashback', 'rewards',
        'deposit', 'balance per', 'sweep',
        # Marketplace
        'gmv', 'commission', 'fulfillment',
    ]
    
    for r in labeled_rows:
        label_lower = r['label'].lower()
        is_driver = False
        matched_keywords = []
        
        for kw in driver_keywords:
            if kw in label_lower:
                is_driver = True
                matched_keywords.append(kw)
        
        # Also flag rows that are hardcoded (inputs)
        if r['is_hardcoded'] and any(isinstance(v[1], float) and (0 < abs(v[1]) < 1 or abs(v[1]) > 1000) for v in r['sample_values']):
            is_driver = True
            matched_keywords.append('(hardcoded numeric)')
        
        if is_driver:
            drivers.append({
                'row': r['row'],
                'label': r['label'],
                'keywords': matched_keywords,
                'is_hardcoded': r['is_hardcoded'],
                'sample_values': r['sample_values'][:3],
                'sample_formulas': [(c, f[:100]) for c, f in r['sample_formulas'][:2]],
            })
    
    return drivers


def detect_unit_economics(labeled_rows):
    """Find unit economics formula chains across all archetypes."""
    ue_keywords = [
        # SaaS / Subscription
        'arpu', 'arpc', 'aov', 'revenue per', 'per customer', 'per user',
        'per subscriber', 'per account', 'per transaction', 'per unit',
        'cac', 'customer acquisition', 'cost per', 'cost to acquire',
        'ltv', 'lifetime value', 'clv', 'customer lifetime',
        'payback', 'payback period', 'months to payback',
        'gross margin', 'contribution margin', 'unit margin',
        'gross profit per', 'margin per',
        'ltv/cac', 'ltv:cac', 'ltv to cac',
        'mrr per', 'arr per', 'nrr',
        # Payments / Interchange
        'tpv', 'total payment volume', 'per merchant',
        'arpm', 'average revenue per merchant',
        'interchange per', 'net revenue per',
        'card spend per', 'transactions per',
        'revenue per transaction',
        # Deposits / Banking
        'net interest margin', 'nim', 'aum',
        'deposit balance per', 'balance per account',
        'yield per', 'spread per', 'revenue per deposit',
        'cost of funds',
        # Marketplace / Platform
        'gmv per', 'take rate', 'commission rate',
        'revenue per seller', 'revenue per buyer',
        'contribution per order',
    ]
    
    ue_rows = []
    for r in labeled_rows:
        label_lower = r['label'].lower()
        for kw in ue_keywords:
            if kw in label_lower:
                ue_rows.append({
                    'row': r['row'],
                    'label': r['label'],
                    'keyword': kw,
                    'has_formula': r['has_formulas'],
                    'is_hardcoded': r['is_hardcoded'],
                    'sample_formulas': [(c, f[:120]) for c, f in r['sample_formulas'][:2]],
                    'sample_values': r['sample_values'][:3],
                })
                break
    
    return ue_rows


def detect_section_headers(labeled_rows):
    """Find section headers / structural markers in the sheet."""
    headers = []
    for r in labeled_rows:
        label = r['label']
        # Headers are typically: all caps, bold markers, or short labels with no values
        is_header = False
        if label.isupper() and len(label) > 3 and len(label) < 60:
            is_header = True
        elif not r['has_formulas'] and not r['has_values'] and len(label) > 3:
            is_header = True
        elif label.endswith(':') or label.endswith('-->'):
            is_header = True
        
        if is_header:
            headers.append({'row': r['row'], 'label': label})
    
    return headers


def analyze_sheet(ws, sheet_name, max_rows=DEFAULT_MAX_ROWS, max_cols=DEFAULT_MAX_COLS):
    """Full analysis of a single sheet for archetype extraction."""
    labeled_rows = extract_labeled_rows(ws, max_rows=max_rows, max_cols=max_cols)
    
    if len(labeled_rows) < 3:
        return None  # Skip near-empty sheets
    
    return {
        'name': sheet_name,
        'total_labeled_rows': len(labeled_rows),
        'section_headers': detect_section_headers(labeled_rows),
        'revenue_methodology': detect_revenue_methodology(labeled_rows, sheet_name),
        'key_drivers': detect_key_drivers(labeled_rows),
        'unit_economics': detect_unit_economics(labeled_rows),
        'all_labels': [{'row': r['row'], 'label': r['label'], 
                        'hardcoded': r['is_hardcoded'], 'has_formula': r['has_formulas']}
                       for r in labeled_rows],
    }


def run_extraction(filepath, max_rows=DEFAULT_MAX_ROWS, max_cols=DEFAULT_MAX_COLS):
    """Main extraction pipeline."""
    print(f"Loading workbook for archetype extraction: {filepath}")
    print(f"Scan limits: {max_rows:,} rows × {max_cols} cols per tab")
    wb = load_workbook(filepath, read_only=False, data_only=False)
    
    results = {
        'filename': os.path.basename(filepath),
        'sheets': {},
        'global_drivers': [],
        'global_unit_economics': [],
        'archetype_signals': Counter(),
    }
    
    for idx, sheet_name in enumerate(wb.sheetnames):
        print(f"  Extracting [{idx+1}/{len(wb.sheetnames)}]: {sheet_name}")
        ws = wb[sheet_name]
        analysis = analyze_sheet(ws, sheet_name, max_rows=max_rows, max_cols=max_cols)
        
        if analysis:
            results['sheets'][sheet_name] = analysis
            results['global_drivers'].extend(
                [{'sheet': sheet_name, **d} for d in analysis['key_drivers']]
            )
            results['global_unit_economics'].extend(
                [{'sheet': sheet_name, **u} for u in analysis['unit_economics']]
            )
            
            # Aggregate archetype signals
            rev = analysis['revenue_methodology']
            for signal_type, count in rev['signals'].items():
                if count > 0:
                    results['archetype_signals'][signal_type] += count
    
    wb.close()
    return results


def generate_markdown(results):
    """Generate archetype extraction report."""
    lines = []
    lines.append(f"# Archetype Methodology Extraction — {results['filename']}")
    lines.append("")
    lines.append("*Purpose: Extract HOW this model works — revenue build methodology, unit economics,")
    lines.append("key driver chains, assumption architecture — for Model Spec archetype module buildout.*\n")
    
    # Executive summary
    lines.append("## Executive Summary\n")
    lines.append(f"**Sheets analyzed**: {len(results['sheets'])}")
    lines.append(f"**Key drivers found**: {len(results['global_drivers'])}")
    lines.append(f"**Unit economics rows found**: {len(results['global_unit_economics'])}")
    lines.append(f"**Revenue methodology signals**: {dict(results['archetype_signals'])}")
    lines.append("")
    
    # Global key drivers (sorted by frequency of driver keywords)
    lines.append("## Key Drivers & Assumptions (All Sheets)\n")
    lines.append("These are the rows across the model that appear to be key input assumptions or drivers.\n")
    lines.append("| Sheet | Row | Label | Type | Keywords | Sample Values |")
    lines.append("|-------|-----|-------|------|----------|---------------|")
    for d in results['global_drivers'][:60]:
        dtype = "Hardcoded" if d['is_hardcoded'] else "Formula"
        kw = ', '.join(d['keywords'][:3])
        vals = ', '.join([f"{v[1]}" for v in d['sample_values'][:3]]) if d['sample_values'] else '—'
        lines.append(f"| {d['sheet']} | {d['row']} | {d['label'][:50]} | {dtype} | {kw} | {vals} |")
    lines.append("")
    
    # Unit economics
    if results['global_unit_economics']:
        lines.append("## Unit Economics Rows\n")
        lines.append("| Sheet | Row | Label | Type | Keyword | Sample Formula |")
        lines.append("|-------|-----|-------|------|---------|----------------|")
        for u in results['global_unit_economics'][:40]:
            dtype = "Hardcoded" if u['is_hardcoded'] else "Formula"
            formula = u['sample_formulas'][0][1][:80] if u['sample_formulas'] else '—'
            lines.append(f"| {u['sheet']} | {u['row']} | {u['label'][:50]} | {dtype} | {u['keyword']} | `{formula}` |")
        lines.append("")
    
    # Per-sheet deep dive
    lines.append("## Sheet-Level Analysis\n")
    for sheet_name, analysis in results['sheets'].items():
        if analysis['total_labeled_rows'] < 5:
            continue
        
        lines.append(f"### {sheet_name}")
        lines.append(f"*{analysis['total_labeled_rows']} labeled rows*\n")
        
        # Revenue methodology
        rev = analysis['revenue_methodology']
        if any(v > 0 for v in rev['signals'].values()):
            lines.append(f"**Revenue methodology signals**: {rev['methodology']}")
            lines.append(f"  Evidence: {rev['evidence']}\n")
        
        # Section structure
        if analysis['section_headers']:
            headers = [h['label'] for h in analysis['section_headers'][:15]]
            lines.append(f"**Section structure**: {' → '.join(headers)}\n")
        
        # Key drivers in this sheet
        if analysis['key_drivers']:
            lines.append(f"**Key drivers** ({len(analysis['key_drivers'])} found):")
            for d in analysis['key_drivers'][:10]:
                dtype = "📌 INPUT" if d['is_hardcoded'] else "⚙️ CALC"
                lines.append(f"  - [{dtype}] Row {d['row']}: {d['label'][:60]}")
            lines.append("")
        
        # Full label inventory (collapsible)
        lines.append(f"<details><summary>Full row labels ({len(analysis['all_labels'])} rows)</summary>\n")
        for r in analysis['all_labels']:
            marker = "📌" if r['hardcoded'] else ("⚙️" if r['has_formula'] else "📝")
            lines.append(f"- {marker} Row {r['row']}: {r['label']}")
        lines.append("\n</details>\n")
    
    return '\n'.join(lines)


def parse_args():
    parser = argparse.ArgumentParser(description='Phase 0 Archetype Methodology Extraction')
    parser.add_argument('filepath', help='Path to the .xlsx file to analyze')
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
    
    results = run_extraction(args.filepath, max_rows=args.max_rows, max_cols=args.max_cols)
    markdown = generate_markdown(results)
    
    out_dir = args.output_dir or os.getcwd()
    outpath = os.path.join(out_dir, 'archetype_extraction_results.md')
    with open(outpath, 'w') as f:
        f.write(markdown)
    
    print(f"\nExtraction complete. Results written to: {outpath}")
    print(f"Sheets analyzed: {len(results['sheets'])}")
    print(f"Key drivers: {len(results['global_drivers'])}")
    print(f"Unit economics rows: {len(results['global_unit_economics'])}")
