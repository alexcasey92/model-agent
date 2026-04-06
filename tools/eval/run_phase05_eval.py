"""
run_phase05_eval.py — Phase 0.5 Evaluation Harness
====================================================
Runs synthetic benchmark cases against the Phase 0.5 pipeline and reports
pass/fail results with aggregate scores.

This is the Phase 0.5-first eval infrastructure (Locked Decision #66).
Real-deal manifests plug into the same harness later without committing
private data to the repo.

Usage:
    python run_phase05_eval.py --manifest <manifest.json> [--output-dir DIR]

Manifest format:
    {
        "name": "Phase 0.5 Synthetic Benchmarks",
        "cases": [
            {
                "id": "case_id",
                "description": "...",
                "type": "gate_check" | "metric_check" | "pipeline_completion",
                "fixture": {
                    "cube_csv_inline": [...],  // OR
                    "cube_path": "path/to/cube.csv",
                    "schema_override": {...},
                    "seller_pl": {...},
                    "cac_data": {...},
                    "revenue_denominator_override": "col_name"
                },
                "expected": {
                    "pipeline_completes": true | false,
                    "grain": "long_format_monthly",
                    "gate_statuses": {"gate_name": true/false, ...},
                    "metrics": {"path.to.field": {"value": X, "tolerance": 0.01}},
                    "recon_status": "reconciled"
                }
            }
        ]
    }

Output:
    - eval_results.json — Case-level results
    - eval_summary.md  — Human-readable summary
"""

import argparse
import csv
import io
import json
import os
import sys
import tempfile
import traceback
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _get_nested(d, path):
    """Get a nested value from a dict using dot-separated path."""
    keys = path.split(".")
    val = d
    for k in keys:
        if isinstance(val, dict):
            val = val.get(k)
        else:
            return None
    return val


def _run_intake_case(fixture, tmp_dir):
    """Run the intake pipeline on a fixture and return the profile report."""
    from phase05.cube_ingest import run_intake

    # Build cube file from inline data or path
    if "cube_csv_inline" in fixture:
        cube_path = os.path.join(tmp_dir, "eval_cube.csv")
        rows = fixture["cube_csv_inline"]
        with open(cube_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    elif "cube_path" in fixture:
        cube_path = fixture["cube_path"]
    else:
        return None, "No cube data in fixture"

    report = run_intake(
        cube_path,
        schema_override=fixture.get("schema_override"),
        seller_pl=fixture.get("seller_pl"),
        revenue_denominator_override=fixture.get("revenue_denominator_override"),
    )
    return report, None


def _run_full_pipeline_case(fixture, tmp_dir):
    """Run intake + retention + unit econ and return combined results."""
    from phase05.cube_ingest import run_intake
    from phase05.cube_retention import run_retention
    from phase05.cube_unit_econ import run_unit_economics

    # Build cube file
    if "cube_csv_inline" in fixture:
        cube_path = os.path.join(tmp_dir, "eval_cube.csv")
        rows = fixture["cube_csv_inline"]
        with open(cube_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    elif "cube_path" in fixture:
        cube_path = fixture["cube_path"]
    else:
        return None, "No cube data in fixture"

    # Step 0+1: Intake
    profile = run_intake(
        cube_path,
        schema_override=fixture.get("schema_override"),
        seller_pl=fixture.get("seller_pl"),
        revenue_denominator_override=fixture.get("revenue_denominator_override"),
    )
    schema = profile.get("schema", {})

    # Step 3: Retention (if temporal data available)
    retention_report = {}
    if schema.get("temporal"):
        try:
            retention_report = run_retention(cube_path, schema, profile)
        except Exception:
            retention_report = {"error": traceback.format_exc()}

    # Step 4: Unit Economics
    retention_curves = retention_report.get("retention_curves", {})
    unit_econ_report = {}
    if schema.get("identifier"):
        try:
            unit_econ_report = run_unit_economics(
                cube_path, schema, profile, retention_curves,
                cac_data=fixture.get("cac_data"),
                revenue_denominator_override=fixture.get("revenue_denominator_override"),
            )
        except Exception:
            unit_econ_report = {"error": traceback.format_exc()}

    return {
        "profile": profile,
        "retention": retention_report,
        "unit_econ": unit_econ_report,
    }, None


def evaluate_case(case, tmp_dir):
    """Evaluate a single case and return result dict."""
    result = OrderedDict()
    result["id"] = case["id"]
    result["description"] = case.get("description", "")
    result["assertions"] = []
    result["passed"] = True

    fixture = case.get("fixture", {})
    expected = case.get("expected", {})
    case_type = case.get("type", "gate_check")

    try:
        if case_type == "pipeline_completion":
            output, err = _run_full_pipeline_case(fixture, tmp_dir)
        else:
            output, err = _run_intake_case(fixture, tmp_dir)

        if err:
            result["assertions"].append({"check": "execution", "passed": False, "detail": err})
            result["passed"] = False
            return result

        if output is None:
            result["assertions"].append({"check": "execution", "passed": False, "detail": "No output"})
            result["passed"] = False
            return result

        # For pipeline_completion cases, flatten output
        if case_type == "pipeline_completion":
            profile = output.get("profile", {})
        else:
            profile = output

        # Check pipeline_completes
        if "pipeline_completes" in expected:
            completed = profile.get("gates", {}).get("ALL_GATES_PASS", False)
            exp = expected["pipeline_completes"]
            check = {"check": "pipeline_completes", "expected": exp, "actual": completed}
            check["passed"] = completed == exp
            result["assertions"].append(check)
            if not check["passed"]:
                result["passed"] = False

        # Check grain
        if "grain" in expected:
            grain = profile.get("grain", "unknown")
            grain_str = grain if isinstance(grain, str) else grain.get("grain", "unknown")
            check = {"check": "grain", "expected": expected["grain"], "actual": grain_str}
            check["passed"] = grain_str == expected["grain"]
            result["assertions"].append(check)
            if not check["passed"]:
                result["passed"] = False

        # Check gate statuses
        for gate, exp_val in expected.get("gate_statuses", {}).items():
            actual = profile.get("gates", {}).get(gate)
            check = {"check": f"gate:{gate}", "expected": exp_val, "actual": actual}
            check["passed"] = actual == exp_val
            result["assertions"].append(check)
            if not check["passed"]:
                result["passed"] = False

        # Check reconciliation status
        if "recon_status" in expected:
            recon = profile.get("pl_reconciliation", {})
            actual = recon.get("status")
            check = {"check": "recon_status", "expected": expected["recon_status"], "actual": actual}
            check["passed"] = actual == expected["recon_status"]
            result["assertions"].append(check)
            if not check["passed"]:
                result["passed"] = False

        # Check metric values with tolerances
        source = output if case_type == "pipeline_completion" else profile
        for path, spec in expected.get("metrics", {}).items():
            actual = _get_nested(source, path)
            exp_val = spec.get("value")
            tol = spec.get("tolerance", 0.01)
            check = {"check": f"metric:{path}", "expected": exp_val, "actual": actual}
            if actual is None or exp_val is None:
                check["passed"] = actual is None and exp_val is None
            elif isinstance(exp_val, (int, float)):
                check["passed"] = abs(actual - exp_val) <= tol
            else:
                check["passed"] = actual == exp_val
            result["assertions"].append(check)
            if not check["passed"]:
                result["passed"] = False

    except Exception as e:
        result["assertions"].append({
            "check": "execution",
            "passed": False,
            "detail": f"{type(e).__name__}: {e}",
        })
        result["passed"] = False

    return result


def run_eval(manifest, output_dir=None):
    """Run all cases in a manifest and produce results."""
    results = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        for case in manifest.get("cases", []):
            # Suppress pipeline stdout during eval
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            try:
                result = evaluate_case(case, tmp_dir)
            finally:
                sys.stdout = old_stdout
            results.append(result)

    # Aggregate
    n_total = len(results)
    n_passed = sum(1 for r in results if r["passed"])
    n_failed = n_total - n_passed

    summary = OrderedDict()
    summary["manifest_name"] = manifest.get("name", "unnamed")
    summary["total_cases"] = n_total
    summary["passed"] = n_passed
    summary["failed"] = n_failed
    summary["pass_rate"] = round(n_passed / n_total, 2) if n_total > 0 else 0.0
    summary["cases"] = results

    # Write outputs
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

        results_path = os.path.join(output_dir, "eval_results.json")
        with open(results_path, "w") as f:
            json.dump(summary, f, indent=2, default=str)

        md_path = os.path.join(output_dir, "eval_summary.md")
        with open(md_path, "w") as f:
            f.write(f"# Eval Results: {summary['manifest_name']}\n\n")
            f.write(f"**Total:** {n_total} | **Passed:** {n_passed} | **Failed:** {n_failed} | **Rate:** {summary['pass_rate']:.0%}\n\n")
            f.write("| Case | Status | Assertions |\n")
            f.write("|------|--------|------------|\n")
            for r in results:
                status = "PASS" if r["passed"] else "FAIL"
                n_checks = len(r["assertions"])
                n_ok = sum(1 for a in r["assertions"] if a["passed"])
                f.write(f"| {r['id']} | {status} | {n_ok}/{n_checks} |\n")
            f.write("\n")

            # Detail for failures
            failures = [r for r in results if not r["passed"]]
            if failures:
                f.write("## Failures\n\n")
                for r in failures:
                    f.write(f"### {r['id']}\n\n")
                    f.write(f"{r['description']}\n\n")
                    for a in r["assertions"]:
                        if not a["passed"]:
                            f.write(f"- **{a['check']}**: expected `{a.get('expected')}`, got `{a.get('actual', a.get('detail'))}`\n")
                    f.write("\n")

    return summary


def main():
    parser = argparse.ArgumentParser(description="Phase 0.5 Evaluation Harness")
    parser.add_argument("--manifest", required=True, help="Path to eval manifest JSON")
    parser.add_argument("--output-dir", default="eval_output", help="Output directory")
    args = parser.parse_args()

    with open(args.manifest) as f:
        manifest = json.load(f)

    summary = run_eval(manifest, args.output_dir)

    print(f"\nEval complete: {summary['passed']}/{summary['total_cases']} passed "
          f"({summary['pass_rate']:.0%})")
    if summary["failed"] > 0:
        print(f"  {summary['failed']} failure(s):")
        for r in summary["cases"]:
            if not r["passed"]:
                print(f"    - {r['id']}: {r['description']}")

    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
