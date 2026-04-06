#!/usr/bin/env python3
"""
run_synthetic_deal_flow.py — End-to-end synthetic deal validation.

Generates the repo-owned synthetic deal pack (if missing), then runs:
  - Phase 0 structural pipeline
  - Seller P&L extraction
  - Full Phase 0.5 pipeline through calibration/report output

This is the closest repo-owned dry run to the normal human + Planner workflow.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

from synthetic_deal_pack import default_pack_dir, find_repo_root, generate_pack

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase05.cube_concentration import run_concentration
from phase05.cube_ingest import run_intake
from phase05.cube_output import run_output_assembly
from phase05.cube_retention import run_retention
from phase05.cube_segment import run_segmentation
from phase05.cube_unit_econ import run_unit_economics


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str))


def run_cmd(cmd: list[str], cwd: Path) -> None:
    print(f"$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def run_synthetic_deal_flow(
    *,
    pack_dir: Path | None = None,
    output_dir: Path | None = None,
    refresh_pack: bool = False,
    min_segment_pop: int = 40,
) -> dict:
    repo_root = find_repo_root()
    pack_dir = Path(pack_dir) if pack_dir else default_pack_dir(repo_root)
    output_dir = Path(output_dir) if output_dir else repo_root / "eval_output" / "synthetic_deal_flow"

    if refresh_pack or not (pack_dir / "inputs").exists():
        generate_pack(pack_dir=pack_dir)

    cube_path = pack_dir / "inputs" / "project_aurora_customer_cube.csv"
    seller_model_path = pack_dir / "inputs" / "project_aurora_seller_model.xlsx"
    assumptions_path = pack_dir / "seller_assumptions.json"
    schema_override_path = pack_dir / "schema_override.json"

    phase0_dir = output_dir / "phase0"
    pl_dir = output_dir / "phase0_pl"
    phase05_dir = output_dir / "phase05"
    phase0_dir.mkdir(parents=True, exist_ok=True)
    pl_dir.mkdir(parents=True, exist_ok=True)
    phase05_dir.mkdir(parents=True, exist_ok=True)

    run_cmd(
        [
            sys.executable,
            "tools/run_pipeline.py",
            str(seller_model_path),
            "--output-dir",
            str(phase0_dir),
        ],
        cwd=repo_root,
    )

    run_cmd(
        [
            sys.executable,
            "tools/phase0/pl_extractor.py",
            str(seller_model_path),
            "--tab",
            "Summary P&L",
            "--output-dir",
            str(pl_dir),
        ],
        cwd=repo_root,
    )

    seller_pl = json.loads((pl_dir / "seller_pl.json").read_text())
    seller_assumptions = json.loads(assumptions_path.read_text())
    schema_override = json.loads(schema_override_path.read_text())

    profile = run_intake(
        str(cube_path),
        schema_override=schema_override,
        min_segment_pop=min_segment_pop,
        seller_pl=seller_pl,
    )
    schema = profile.get("schema", {})
    write_json(phase05_dir / "cube_profile.json", profile)
    write_json(phase05_dir / "schema.json", schema)

    segment_report = run_segmentation(
        str(cube_path),
        schema,
        profile,
        min_population=min_segment_pop,
    )
    write_json(phase05_dir / "segment_report.json", segment_report)

    retention_report = run_retention(str(cube_path), schema, profile)
    write_json(phase05_dir / "retention_report.json", retention_report)
    write_json(
        phase05_dir / "retention_curves.json",
        retention_report.get("retention_curves", {}),
    )

    unit_econ_report = run_unit_economics(
        str(cube_path),
        schema,
        profile,
        retention_report.get("retention_curves", {}),
    )
    write_json(phase05_dir / "unit_econ_report.json", unit_econ_report)

    concentration_report = run_concentration(str(cube_path), schema, profile)
    write_json(phase05_dir / "concentration_report.json", concentration_report)

    output_report = run_output_assembly(
        profile,
        segment_report,
        retention_report,
        unit_econ_report,
        concentration_report,
        seller_assumptions=seller_assumptions,
        deal_name="Project Aurora",
        output_dir=str(phase05_dir),
    )
    write_json(phase05_dir / "output_assembly_report.json", output_report)

    summary = OrderedDict()
    summary["pack_dir"] = str(pack_dir)
    summary["output_dir"] = str(output_dir)
    summary["phase0_outputs"] = {
        "workbook_scan": str(phase0_dir / "workbook_scan_results.md"),
        "formula_map": str(phase0_dir / "formula_map_results.md"),
        "archetype_extract": str(phase0_dir / "archetype_extraction_results.md"),
        "seller_pl": str(pl_dir / "seller_pl.json"),
        "pl_report": str(pl_dir / "pl_extraction_report.md"),
    }
    summary["phase05_outputs"] = {
        "profile": str(phase05_dir / "cube_profile.json"),
        "segment_report": str(phase05_dir / "segment_report.json"),
        "retention_report": str(phase05_dir / "retention_report.json"),
        "unit_econ_report": str(phase05_dir / "unit_econ_report.json"),
        "concentration_report": str(phase05_dir / "concentration_report.json"),
        "calibration": str(phase05_dir / "calibration.xlsx"),
        "analysis_report": str(phase05_dir / "cube_analysis_report.md"),
    }
    summary["gates"] = {
        "phase05_intake": bool(profile.get("gates", {}).get("ALL_GATES_PASS")),
        "phase05_segment": bool(segment_report.get("gates", {}).get("ALL_GATES_PASS")),
        "phase05_retention": bool(retention_report.get("gates", {}).get("ALL_GATES_PASS")),
        "phase05_unit_econ": bool(unit_econ_report.get("gates", {}).get("ALL_GATES_PASS")),
        "phase05_output_assembly": bool(output_report.get("gates", {}).get("ALL_GATES_PASS")),
    }
    summary["passed"] = all(summary["gates"].values())

    write_json(output_dir / "synthetic_deal_flow_summary.json", summary)
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the repo-owned synthetic deal through Phase 0 and Phase 0.5."
    )
    parser.add_argument("--pack-dir", default=None, help="Synthetic pack directory override.")
    parser.add_argument("--output-dir", default=None, help="Output directory override.")
    parser.add_argument(
        "--refresh-pack",
        action="store_true",
        help="Regenerate synthetic inputs before running.",
    )
    parser.add_argument(
        "--min-segment-pop",
        type=int,
        default=40,
        help="Minimum logos per segment for synthetic validation.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    summary = run_synthetic_deal_flow(
        pack_dir=Path(args.pack_dir) if args.pack_dir else None,
        output_dir=Path(args.output_dir) if args.output_dir else None,
        refresh_pack=args.refresh_pack,
        min_segment_pop=args.min_segment_pop,
    )
    print(json.dumps(summary, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
