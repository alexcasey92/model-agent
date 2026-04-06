import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

from synthetic_deal_pack import generate_pack
from run_synthetic_deal_flow import run_synthetic_deal_flow


def test_generate_pack_creates_attachable_assets(tmp_path):
    pack_dir = tmp_path / "synthetic_deal"
    paths = generate_pack(pack_dir=pack_dir, n_logos=24, n_months=6)

    assert Path(paths["cube_path"]).exists()
    assert Path(paths["seller_model_path"]).exists()
    assert Path(paths["seller_assumptions_path"]).exists()
    assert (pack_dir / "synthetic_deal_brief.md").exists()
    assert (pack_dir / "planner_kickoff_prompt.md").exists()


def test_run_synthetic_deal_flow_builds_phase_outputs(tmp_path):
    pack_dir = tmp_path / "synthetic_deal"
    output_dir = tmp_path / "synthetic_outputs"

    summary = run_synthetic_deal_flow(
        pack_dir=pack_dir,
        output_dir=output_dir,
        refresh_pack=True,
        min_segment_pop=8,
    )

    assert summary["passed"], json.dumps(summary, indent=2)
    assert (output_dir / "phase0" / "workbook_scan_results.md").exists()
    assert (output_dir / "phase0_pl" / "seller_pl.json").exists()
    assert (output_dir / "phase05" / "calibration.xlsx").exists()
    assert (output_dir / "phase05" / "cube_analysis_report.md").exists()
