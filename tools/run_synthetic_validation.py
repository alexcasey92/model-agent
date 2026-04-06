#!/usr/bin/env python3
"""
run_synthetic_validation.py — Repo-owned synthetic validation workflow.

Runs the same dry-run checks we use before trusting a release or handing the
repo to a teammate:
  1. pytest suite (synthetic unit + generalization coverage)
  2. synthetic deal flow (seller workbook + cube through Phase 0 / 0.5)
  3. Phase 0.5 eval harness against the seed synthetic manifest
  4. workflow demo validation using synthetic charts/data only

Usage:
    python tools/run_synthetic_validation.py
    python tools/run_synthetic_validation.py --skip-demo
    python tools/run_synthetic_validation.py --eval-output-dir ./tmp/eval_output

Exit 0 = all requested validations passed.
Exit 1 = one or more validations failed.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_repo_root():
    """Walk up from this script to find the repo root (contains CLAUDE.md)."""
    current = Path(__file__).resolve().parent
    for _ in range(5):
        if (current / "CLAUDE.md").exists():
            return current
        current = current.parent
    raise RuntimeError("Could not find repo root from tools/run_synthetic_validation.py")


def detect_node_bin_dir(repo_root):
    """Return a bin dir containing both node and npm, or None."""
    candidates = []

    env_override = os.environ.get("MODEL_AGENT_NODE_BIN")
    if env_override:
        candidates.append(Path(env_override))

    for local_root in (
        repo_root.parent / ".local",
        Path.home() / ".local",
    ):
        if local_root.exists():
            candidates.extend(sorted(local_root.glob("node-*/bin"), reverse=True))

    node_on_path = shutil.which("node")
    npm_on_path = shutil.which("npm")
    if node_on_path and npm_on_path:
        candidates.append(Path(node_on_path).resolve().parent)

    seen = set()
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        if (candidate / "node").exists() and (candidate / "npm").exists():
            return candidate
    return None


def run_step(name, cmd, cwd, env=None):
    """Run a subprocess step and return (passed, note)."""
    print(f"\n{'=' * 72}", flush=True)
    print(name, flush=True)
    print(f"{'=' * 72}", flush=True)
    print(f"$ {' '.join(cmd)}", flush=True)
    completed = subprocess.run(cmd, cwd=cwd, env=env)
    return completed.returncode == 0


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the repo's synthetic validation workflow."
    )
    parser.add_argument(
        "--skip-pytest",
        action="store_true",
        help="Skip the pytest suite.",
    )
    parser.add_argument(
        "--skip-eval",
        action="store_true",
        help="Skip the Phase 0.5 seed eval harness.",
    )
    parser.add_argument(
        "--skip-deal-flow",
        action="store_true",
        help="Skip the synthetic deal Phase 0 / Phase 0.5 flow.",
    )
    parser.add_argument(
        "--skip-demo",
        action="store_true",
        help="Skip demo validation.",
    )
    parser.add_argument(
        "--eval-output-dir",
        default=None,
        help="Override eval harness output directory.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    repo_root = find_repo_root()
    python_exe = sys.executable
    results = []

    if not args.skip_pytest:
        passed = run_step(
            "Pytest: synthetic regression + generalization suite",
            [python_exe, "-m", "pytest", "tests/", "-q"],
            cwd=repo_root,
        )
        results.append(("pytest", passed, "tests/"))

    if not args.skip_deal_flow:
        deal_flow_output_dir = repo_root / "eval_output" / "synthetic_deal_flow"
        deal_flow_output_dir.mkdir(parents=True, exist_ok=True)
        passed = run_step(
            "Synthetic deal flow: workbook + cube through Phase 0 / 0.5",
            [
                python_exe,
                "tools/run_synthetic_deal_flow.py",
                "--output-dir",
                str(deal_flow_output_dir),
                "--refresh-pack",
            ],
            cwd=repo_root,
        )
        results.append(("synthetic_deal_flow", passed, str(deal_flow_output_dir)))

    if not args.skip_eval:
        eval_output_dir = (
            Path(args.eval_output_dir).resolve()
            if args.eval_output_dir
            else repo_root / "eval_output" / "phase05_seed_validation"
        )
        eval_output_dir.mkdir(parents=True, exist_ok=True)
        passed = run_step(
            "Phase 0.5 eval: synthetic seed manifest",
            [
                python_exe,
                "tools/eval/run_phase05_eval.py",
                "--manifest",
                "tools/eval/fixtures/phase05_seed_manifest.json",
                "--output-dir",
                str(eval_output_dir),
            ],
            cwd=repo_root,
        )
        results.append(("phase05_eval", passed, str(eval_output_dir)))

    if not args.skip_demo:
        demo_dir = repo_root / "examples" / "demo_walkthrough"
        dist_index = demo_dir / "dist" / "index.html"
        node_modules = demo_dir / "node_modules"
        package_lock = demo_dir / "package-lock.json"
        node_bin_dir = detect_node_bin_dir(repo_root)
        demo_setup_failed = False

        if node_bin_dir is not None:
            env = os.environ.copy()
            env["PATH"] = f"{node_bin_dir}{os.pathsep}{env.get('PATH', '')}"
            if not node_modules.exists():
                install_cmd = ["npm", "ci"] if package_lock.exists() else ["npm", "install"]
                passed = run_step(
                    "Demo deps: install workflow preview dependencies",
                    install_cmd,
                    cwd=demo_dir,
                    env=env,
                )
                results.append(("demo_deps", passed, str(node_bin_dir)))
                if not passed:
                    demo_setup_failed = True

        if demo_setup_failed:
            passed = False
            note = f"{node_bin_dir} (dependency install failed)"
        elif node_bin_dir is not None:
            passed = run_step(
                "Demo build: synthetic workflow preview",
                ["npm", "run", "build"],
                cwd=demo_dir,
                env=env,
            )
            if passed and not dist_index.exists():
                passed = False
            note = str(node_bin_dir)
        else:
            passed = dist_index.exists()
            note = (
                "No node runtime found; validated prebuilt dist only"
                if passed
                else "No node runtime found and dist/index.html is missing"
            )
            print(f"\nDemo validation fallback: {note}", flush=True)
        results.append(("demo_build", passed, note))

    print(f"\n{'=' * 72}", flush=True)
    print("Synthetic Validation Summary", flush=True)
    print(f"{'=' * 72}", flush=True)
    failures = []
    for name, passed, note in results:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {note}", flush=True)
        if not passed:
            failures.append(name)

    if failures:
        print("\nOne or more synthetic validation steps failed.", flush=True)
        return 1

    print("\nAll requested synthetic validation steps passed.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
