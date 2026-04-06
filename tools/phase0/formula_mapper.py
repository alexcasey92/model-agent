"""
formula_mapper.py — Phase 0 Step 2: Data Flow Diagram
Extracts all formulas, maps cross-sheet dependencies, detects disconnects,
and generates a Mermaid dependency diagram.

Usage: python formula_mapper.py <path_to_xlsx> [--max-rows N] [--max-cols N] [--output-dir DIR]
Output: formula_map_results.md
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


def extract_sheet_references(formula, current_sheet):
    """Extract all sheet names referenced in a formula."""
    refs = set()
    
    # Pattern 1: 'Sheet Name'!A1 (quoted sheet names)
    quoted = re.findall(r"'([^']+)'!", formula)
    refs.update(quoted)
    
    # Pattern 2: SheetName!A1 (unquoted, no spaces)
    unquoted = re.findall(r"(?<!')(\w+)!", formula)
    for ref in unquoted:
        # Filter out common false positives
        if ref not in ('TRUE', 'FALSE', 'ERROR', 'REF', 'NULL', 'NAME', 'VALUE', 'N'):
            refs.add(ref)
    
    # Remove self-references
    refs.discard(current_sheet)
    
    return refs


def extract_function_usage(formula):
    """Extract Excel function names used in a formula."""
    functions = re.findall(r'([A-Z][A-Z0-9_.]+)\s*\(', formula.upper())
    return functions


def map_formulas(filepath, max_rows=DEFAULT_MAX_ROWS, max_cols=DEFAULT_MAX_COLS):
    """Map all formulas and build dependency graph."""
    print(f"Loading workbook for formula mapping: {filepath}")
    print(f"Scan limits: {max_rows:,} rows × {max_cols} cols per tab")
    wb = load_workbook(filepath, read_only=False, data_only=False)
    
    # Dependency graph: source → set of targets
    # "A → B" means "B's formulas reference A" (A feeds B)
    feeds_into = defaultdict(set)       # A feeds into B
    depends_on = defaultdict(set)       # B depends on A
    
    # Per-tab formula analysis
    tab_analysis = {}
    
    # Global function usage
    global_functions = Counter()
    
    # External link detection
    external_links = set()
    
    # Truncation tracking
    truncated_tabs = []
    
    for sheet_name in wb.sheetnames:
        print(f"  Mapping: {sheet_name}")
        ws = wb[sheet_name]
        
        tab = {
            'name': sheet_name,
            'formula_count': 0,
            'unique_formulas': set(),
            'cross_refs': defaultdict(int),  # sheet_name → count of references
            'functions_used': Counter(),
            'sample_formulas': [],
            'choose_count': 0,
            'if_count': 0,
            'vlookup_hlookup_count': 0,
            'index_match_count': 0,
            'sumproduct_count': 0,
            'circular_refs': [],
        }
        
        actual_rows = ws.max_row or 0
        actual_cols = ws.max_column or 0
        scan_r = min(actual_rows, max_rows)
        scan_c = min(actual_cols, max_cols)
        
        if scan_r < actual_rows or scan_c < actual_cols:
            truncated_tabs.append({
                'name': sheet_name,
                'actual': f"{actual_rows}×{actual_cols}",
                'scanned': f"{scan_r}×{scan_c}",
            })
            print(f"    ⚠️  Truncated: {actual_rows}×{actual_cols} → scanning {scan_r}×{scan_c}")
        
        for row in range(1, scan_r + 1):
            for col in range(1, scan_c + 1):
                cell = ws.cell(row=row, column=col)
                val = cell.value
                
                if val is None or not isinstance(val, str) or not val.startswith('='):
                    continue
                
                tab['formula_count'] += 1
                tab['unique_formulas'].add(val[:200])
                
                # Cross-sheet references
                refs = extract_sheet_references(val, sheet_name)
                for ref in refs:
                    tab['cross_refs'][ref] += 1
                    feeds_into[ref].add(sheet_name)
                    depends_on[sheet_name].add(ref)
                
                # External links
                if '[' in val and ']' in val:
                    ext_match = re.findall(r'\[([^\]]+)\]', val)
                    for ext in ext_match:
                        external_links.add(ext)
                
                # Function analysis
                funcs = extract_function_usage(val)
                tab['functions_used'].update(funcs)
                global_functions.update(funcs)
                
                # Special function counts
                val_upper = val.upper()
                if 'CHOOSE(' in val_upper:
                    tab['choose_count'] += 1
                if 'IF(' in val_upper:
                    tab['if_count'] += 1
                if 'VLOOKUP(' in val_upper or 'HLOOKUP(' in val_upper:
                    tab['vlookup_hlookup_count'] += 1
                if 'INDEX(' in val_upper and 'MATCH(' in val_upper:
                    tab['index_match_count'] += 1
                if 'SUMPRODUCT(' in val_upper:
                    tab['sumproduct_count'] += 1
                
                # Sample formulas (first 10 unique)
                if len(tab['sample_formulas']) < 10 and val not in [s[2] for s in tab['sample_formulas']]:
                    col_letter = get_column_letter(col)
                    tab['sample_formulas'].append((row, col_letter, val[:150]))
        
        tab['unique_formula_count'] = len(tab['unique_formulas'])
        del tab['unique_formulas']  # Don't serialize the full set
        tab['cross_refs'] = dict(tab['cross_refs'])
        tab['functions_used'] = dict(tab['functions_used'].most_common(20))
        
        tab_analysis[sheet_name] = tab
    
    wb.close()
    
    # Detect disconnected tabs (no incoming or outgoing references among data tabs)
    all_sheets = set(wb.sheetnames)
    connected = set()
    for src, targets in feeds_into.items():
        connected.add(src)
        connected.update(targets)
    for src, targets in depends_on.items():
        connected.add(src)
        connected.update(targets)
    
    disconnected = []
    for sheet in all_sheets:
        info = tab_analysis.get(sheet, {})
        if info.get('formula_count', 0) > 10 and sheet not in connected:
            disconnected.append(sheet)
    
    # Build topology: find root nodes (no dependencies) and leaf nodes (nothing depends on them)
    roots = []
    leaves = []
    for sheet in all_sheets:
        has_deps = sheet in depends_on and len(depends_on[sheet]) > 0
        is_depended_on = sheet in feeds_into and len(feeds_into[sheet]) > 0
        fc = tab_analysis.get(sheet, {}).get('formula_count', 0)
        
        if fc > 0 and not has_deps and is_depended_on:
            roots.append(sheet)
        elif fc > 0 and has_deps and not is_depended_on:
            leaves.append(sheet)
    
    return {
        'feeds_into': {k: sorted(v) for k, v in feeds_into.items()},
        'depends_on': {k: sorted(v) for k, v in depends_on.items()},
        'tab_analysis': tab_analysis,
        'global_functions': dict(global_functions.most_common(30)),
        'external_links': sorted(external_links),
        'disconnected_tabs': disconnected,
        'root_tabs': roots,
        'leaf_tabs': leaves,
        'truncated_tabs': truncated_tabs,
    }


def generate_mermaid(results):
    """Generate Mermaid flowchart from dependency graph."""
    lines = ["graph LR"]
    
    # Sanitize node names for Mermaid
    def node_id(name):
        return re.sub(r'[^a-zA-Z0-9_]', '_', name)
    
    # Collect all edges
    edges = set()
    for src, targets in results['feeds_into'].items():
        for tgt in targets:
            edges.add((src, tgt))
    
    if not edges:
        return "graph LR\n    NO_DEPS[No cross-sheet dependencies detected]"
    
    # Classify nodes
    roots = set(results['root_tabs'])
    leaves = set(results['leaf_tabs'])
    disconnected = set(results['disconnected_tabs'])
    
    # Add node definitions with styling
    defined = set()
    for src, tgt in edges:
        for node in (src, tgt):
            if node not in defined:
                nid = node_id(node)
                if node in roots:
                    lines.append(f'    {nid}["{node}"]:::root')
                elif node in leaves:
                    lines.append(f'    {nid}["{node}"]:::leaf')
                else:
                    lines.append(f'    {nid}["{node}"]')
                defined.add(node)
    
    # Add edges
    for src, tgt in sorted(edges):
        lines.append(f'    {node_id(src)} --> {node_id(tgt)}')
    
    # Add disconnected nodes
    for d in disconnected:
        nid = node_id(d)
        if d not in defined:
            lines.append(f'    {nid}["{d}"]:::disconnected')
    
    # Style classes
    lines.append("")
    lines.append("    classDef root fill:#4A90D9,stroke:#2C5F8A,color:#fff")
    lines.append("    classDef leaf fill:#7CB342,stroke:#558B2F,color:#fff")
    lines.append("    classDef disconnected fill:#FF7043,stroke:#D84315,color:#fff")
    
    return '\n'.join(lines)


def generate_markdown(results, filepath):
    """Generate the full formula mapping report."""
    lines = []
    lines.append(f"# Formula Map & Dependency Graph — {os.path.basename(filepath)}")
    lines.append("")
    
    # Truncation warning
    if results.get('truncated_tabs'):
        lines.append("> **⚠️ Truncation Warning**: Some tabs exceeded scan limits and were partially mapped.")
        for t in results['truncated_tabs']:
            lines.append(f"> - **{t['name']}**: {t['actual']} actual → {t['scanned']} scanned")
        lines.append("")
    
    # Mermaid diagram
    lines.append("## Data Flow Diagram\n")
    lines.append("```mermaid")
    lines.append(generate_mermaid(results))
    lines.append("```\n")
    lines.append("**Legend**: 🔵 Root tabs (input sources) | 🟢 Leaf tabs (terminal outputs) | 🔴 Disconnected tabs (no cross-refs despite having formulas)\n")
    
    # Topology summary
    lines.append("## Topology Summary\n")
    if results['root_tabs']:
        lines.append(f"**Root tabs** (feed others, depend on nothing): {', '.join(results['root_tabs'])}\n")
    if results['leaf_tabs']:
        lines.append(f"**Leaf tabs** (depend on others, nothing depends on them): {', '.join(results['leaf_tabs'])}\n")
    if results['disconnected_tabs']:
        lines.append(f"**⚠️ Disconnected tabs** (formulas present but no cross-sheet refs): {', '.join(results['disconnected_tabs'])}\n")
    if results['external_links']:
        lines.append(f"**⚠️ External links**: {', '.join(results['external_links'])}\n")
    
    # Global function usage
    lines.append("## Function Usage (Top 20)\n")
    lines.append("| Function | Count |")
    lines.append("|----------|-------|")
    for func, count in sorted(results['global_functions'].items(), key=lambda x: -x[1])[:20]:
        lines.append(f"| {func} | {count:,} |")
    lines.append("")
    
    # Per-tab formula profiles
    lines.append("## Tab Formula Profiles\n")
    for sheet_name, tab in sorted(results['tab_analysis'].items(), 
                                    key=lambda x: -x[1]['formula_count']):
        if tab['formula_count'] == 0:
            continue
        
        lines.append(f"### {tab['name']}")
        lines.append(f"- **Formulas**: {tab['formula_count']:,} ({tab['unique_formula_count']:,} unique patterns)")
        
        # Special function flags
        flags = []
        if tab['choose_count'] > 0:
            flags.append(f"CHOOSE: {tab['choose_count']}")
        if tab['if_count'] > 0:
            flags.append(f"IF: {tab['if_count']}")
        if tab['vlookup_hlookup_count'] > 0:
            flags.append(f"VLOOKUP/HLOOKUP: {tab['vlookup_hlookup_count']}")
        if tab['index_match_count'] > 0:
            flags.append(f"INDEX-MATCH: {tab['index_match_count']}")
        if tab['sumproduct_count'] > 0:
            flags.append(f"SUMPRODUCT: {tab['sumproduct_count']}")
        if flags:
            lines.append(f"- **Key functions**: {' | '.join(flags)}")
        
        # Dependencies
        if tab['cross_refs']:
            dep_strs = [f"{ref} ({count})" for ref, count in 
                       sorted(tab['cross_refs'].items(), key=lambda x: -x[1])[:10]]
            lines.append(f"- **Depends on**: {', '.join(dep_strs)}")
        
        # Top functions
        if tab['functions_used']:
            top_funcs = [f"{f}({c})" for f, c in list(tab['functions_used'].items())[:8]]
            lines.append(f"- **Functions**: {', '.join(top_funcs)}")
        
        # Sample formulas
        if tab['sample_formulas']:
            lines.append(f"- **Sample formulas**:")
            for row, col, formula in tab['sample_formulas'][:5]:
                lines.append(f"  - `{col}{row}`: `{formula}`")
        
        lines.append("")
    
    # Dependency adjacency list (for downstream use)
    lines.append("## Raw Dependency Data (JSON)\n")
    lines.append("<details><summary>Click to expand</summary>\n")
    lines.append("```json")
    export = {
        'feeds_into': results['feeds_into'],
        'depends_on': results['depends_on'],
        'roots': results['root_tabs'],
        'leaves': results['leaf_tabs'],
        'disconnected': results['disconnected_tabs'],
        'external_links': results['external_links'],
    }
    lines.append(json.dumps(export, indent=2))
    lines.append("```\n</details>")
    
    return '\n'.join(lines)


def parse_args():
    parser = argparse.ArgumentParser(description='Phase 0 Step 2: Formula Mapping & Dependency Graph')
    parser.add_argument('filepath', help='Path to the .xlsx file to map')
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
    
    results = map_formulas(args.filepath, max_rows=args.max_rows, max_cols=args.max_cols)
    markdown = generate_markdown(results, args.filepath)
    
    out_dir = args.output_dir or os.getcwd()
    outpath = os.path.join(out_dir, 'formula_map_results.md')
    with open(outpath, 'w') as f:
        f.write(markdown)
    
    print(f"\nMapping complete. Results written to: {outpath}")
    print(f"Root tabs: {results['root_tabs']}")
    print(f"Leaf tabs: {results['leaf_tabs']}")
    if results['disconnected_tabs']:
        print(f"⚠️ Disconnected tabs: {results['disconnected_tabs']}")
    if results['external_links']:
        print(f"⚠️ External links: {results['external_links']}")
