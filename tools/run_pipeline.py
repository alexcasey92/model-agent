"""
run_pipeline.py — Orchestrates the full Phase 0 analysis pipeline.
Runs: workbook_scanner → formula_mapper → archetype_extractor
Produces three markdown reports + a combined summary.

Usage: python run_pipeline.py <path_to_xlsx> [--max-rows N] [--max-cols N] [--output-dir DIR]

Can be run from the tools/ directory or the repo root. Import paths
are resolved relative to this script's location.
"""

import sys
import os
import time
import argparse
import importlib.util

# Resolve the directory containing the phase0 scripts
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PHASE0_DIR = os.path.join(SCRIPT_DIR, 'phase0')

# If run_pipeline.py is in tools/ and scripts are in tools/phase0/,
# use phase0/ path. If colocated (legacy flat layout), use script dir.
if os.path.isdir(PHASE0_DIR):
    SCANNER_DIR = PHASE0_DIR
else:
    SCANNER_DIR = SCRIPT_DIR


def load_module(module_name, directory):
    """Load a Python module by file path, avoiding import conflicts."""
    filepath = os.path.join(directory, f"{module_name}.py")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Module not found: {filepath}")
    
    spec = importlib.util.spec_from_file_location(module_name, filepath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_args():
    parser = argparse.ArgumentParser(
        description='Phase 0 Analysis Pipeline: structural mapping → dependency graph → archetype extraction'
    )
    parser.add_argument('filepath', help='Path to the .xlsx file to analyze')
    parser.add_argument('--max-rows', type=int, default=5000,
                        help='Maximum rows to scan per tab (default: 5000)')
    parser.add_argument('--max-cols', type=int, default=500,
                        help='Maximum columns to scan per tab (default: 500)')
    parser.add_argument('--output-dir', type=str, default=None,
                        help='Output directory for reports (default: current working directory)')
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_args()
    
    filepath = args.filepath
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        sys.exit(1)
    
    out_dir = args.output_dir or os.getcwd()
    os.makedirs(out_dir, exist_ok=True)
    
    total_start = time.time()
    
    # Step 1: Workbook Scanner
    print(f"\n{'='*60}")
    print(f"  STEP 1/3: Workbook Scanner (Structural Mapping)")
    print(f"{'='*60}\n")
    t1 = time.time()
    scanner = load_module('workbook_scanner', SCANNER_DIR)
    scan_results = scanner.scan_workbook(filepath, max_rows=args.max_rows, max_cols=args.max_cols)
    scan_md = scanner.generate_markdown(scan_results)
    scan_path = os.path.join(out_dir, 'workbook_scan_results.md')
    with open(scan_path, 'w') as f:
        f.write(scan_md)
    t1_elapsed = time.time() - t1
    print(f"\n  ✓ Scanner complete in {t1_elapsed:.1f}s")
    
    # Step 2: Formula Mapper
    print(f"\n{'='*60}")
    print(f"  STEP 2/3: Formula Mapper (Dependency Graph)")
    print(f"{'='*60}\n")
    t2 = time.time()
    mapper = load_module('formula_mapper', SCANNER_DIR)
    map_results = mapper.map_formulas(filepath, max_rows=args.max_rows, max_cols=args.max_cols)
    map_md = mapper.generate_markdown(map_results, filepath)
    map_path = os.path.join(out_dir, 'formula_map_results.md')
    with open(map_path, 'w') as f:
        f.write(map_md)
    t2_elapsed = time.time() - t2
    print(f"\n  ✓ Mapper complete in {t2_elapsed:.1f}s")
    
    # Step 3: Archetype Extractor
    print(f"\n{'='*60}")
    print(f"  STEP 3/3: Archetype Extractor (Methodology Patterns)")
    print(f"{'='*60}\n")
    t3 = time.time()
    extractor = load_module('archetype_extractor', SCANNER_DIR)
    arch_results = extractor.run_extraction(filepath, max_rows=args.max_rows, max_cols=args.max_cols)
    arch_md = extractor.generate_markdown(arch_results)
    arch_path = os.path.join(out_dir, 'archetype_extraction_results.md')
    with open(arch_path, 'w') as f:
        f.write(arch_md)
    t3_elapsed = time.time() - t3
    print(f"\n  ✓ Extractor complete in {t3_elapsed:.1f}s")
    
    total_elapsed = time.time() - total_start
    
    # Summary
    print(f"\n{'='*60}")
    print(f"  PIPELINE COMPLETE")
    print(f"{'='*60}")
    print(f"\n  Total time: {total_elapsed:.1f}s")
    print(f"    Scanner:   {t1_elapsed:.1f}s")
    print(f"    Mapper:    {t2_elapsed:.1f}s")
    print(f"    Extractor: {t3_elapsed:.1f}s")
    print(f"\n  Output files:")
    print(f"    1. {scan_path}")
    print(f"    2. {map_path}")
    print(f"    3. {arch_path}")
    print(f"\n  Model stats:")
    print(f"    Tabs: {scan_results['total_tabs']}")
    print(f"    Formulas: {scan_results['summary_stats']['total_formulas']:,}")
    print(f"    Cells: {scan_results['summary_stats']['total_populated_cells']:,}")
    print(f"    Key drivers: {len(arch_results['global_drivers'])}")
    print(f"    Unit econ rows: {len(arch_results['global_unit_economics'])}")
    if scan_results['truncated_tabs']:
        print(f"\n  ⚠️  {len(scan_results['truncated_tabs'])} tab(s) were truncated.")
        print(f"     Use --max-rows to increase scan depth.")
