#!/usr/bin/env python3
"""
release_lint.py — Pre-packaging validation for the M&A Skill Stack.

Validates version strings, decision counts, test counts, and zip structure
across all surfaced docs before packaging. Catches the class of P2/P3
doc-drift bugs that Codex has flagged in consecutive audit cycles.

Usage:
    python tools/release_lint.py --version 1.3.18 --test-count 113 --skip-count 2
    python tools/release_lint.py --version 1.3.18 --test-count 113 --skip-count 2 --zip path/to/file.zip

Exit 0 = clean, exit 1 = failures found.
"""

import argparse
import os
import re
import sys
import zipfile


def find_repo_root():
    """Walk up from this script to find the repo root (contains CLAUDE.md)."""
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(5):
        if os.path.exists(os.path.join(d, "CLAUDE.md")):
            return d
        d = os.path.dirname(d)
    return None


def check_version_strings(root, version, results):
    """Check that version string appears in all required files."""
    files = [
        "CLAUDE.md",
        "COMPATIBILITY.md",
        "README.md",
        "CHANGELOG.md",
        "wiki/Home.md",
        "wiki/Getting-Started.md",
    ]
    # COMPATIBILITY.md needs version in both header and footer
    for f in files:
        path = os.path.join(root, f)
        if not os.path.exists(path):
            results.append(("FAIL", f"Version string: {f} does not exist"))
            continue
        content = open(path).read()
        # Check for version with or without 'v' prefix
        if version not in content and f"v{version}" not in content:
            results.append(("FAIL", f"Version string: {f} missing '{version}'"))
        else:
            results.append(("PASS", f"Version string: {f}"))

    # Special check: COMPATIBILITY.md footer
    compat_path = os.path.join(root, "COMPATIBILITY.md")
    if os.path.exists(compat_path):
        content = open(compat_path).read()
        lines = content.strip().split("\n")
        footer = "\n".join(lines[-3:])
        if version not in footer and f"v{version}" not in footer:
            results.append(("FAIL", f"Version string: COMPATIBILITY.md footer missing '{version}'"))
        else:
            results.append(("PASS", "Version string: COMPATIBILITY.md footer"))

    # Special check: CHANGELOG must have ## [X.Y.Z] entry
    cl_path = os.path.join(root, "CHANGELOG.md")
    if os.path.exists(cl_path):
        content = open(cl_path).read()
        if f"## [{version}]" not in content:
            results.append(("FAIL", f"CHANGELOG entry: missing '## [{version}]'"))
        else:
            results.append(("PASS", f"CHANGELOG entry: ## [{version}]"))


def check_decision_count(root, results):
    """Parse decision count from locked_decisions.md footer and verify consistency."""
    ld_path = os.path.join(root, "planner_skill", "references", "locked_decisions.md")
    if not os.path.exists(ld_path):
        results.append(("FAIL", "Decision count: locked_decisions.md not found"))
        return

    content = open(ld_path).read()
    m = re.search(r"(\d+)\s+decisions\s+as\s+of", content)
    if not m:
        results.append(("FAIL", "Decision count: cannot parse count from locked_decisions.md footer"))
        return

    expected = m.group(1)
    results.append(("PASS", f"Decision count: locked_decisions.md says {expected}"))

    check_files = {
        "CLAUDE.md": None,
        "README.md": None,
        "wiki/Home.md": None,
        "planner_skill/SKILL.md": None,
    }
    for f in check_files:
        path = os.path.join(root, f)
        if not os.path.exists(path):
            results.append(("FAIL", f"Decision count: {f} does not exist"))
            continue
        fc = open(path).read()
        if f"{expected} decisions" in fc or f"{expected} locked" in fc:
            results.append(("PASS", f"Decision count: {f} ({expected})"))
        else:
            results.append(("FAIL", f"Decision count: {f} missing '{expected} decisions'"))


def check_test_count(root, test_count, skip_count, results):
    """Verify CLAUDE.md contains matching test count claim."""
    path = os.path.join(root, "CLAUDE.md")
    if not os.path.exists(path):
        results.append(("FAIL", "Test count: CLAUDE.md not found"))
        return

    content = open(path).read()
    # Look for patterns like "113 passed, 2 skipped" or "113 passed"
    if skip_count and skip_count > 0:
        expected = f"{test_count} passed, {skip_count} skipped"
    else:
        expected = f"{test_count} passed"

    if expected in content:
        results.append(("PASS", f"Test count: CLAUDE.md ({expected})"))
    else:
        results.append(("FAIL", f"Test count: CLAUDE.md missing '{expected}'"))

    # Check other docs for test count
    for f in ["wiki/Home.md", "README.md"]:
        fpath = os.path.join(root, f)
        if os.path.exists(fpath):
            fc = open(fpath).read()
            if str(test_count) in fc:
                results.append(("PASS", f"Test count: {f} ({test_count})"))
            else:
                results.append(("WARN", f"Test count: {f} may have stale test count"))


def check_zip_structure(zip_path, results):
    """Verify the archive's top-level directory is model-agent/."""
    if not os.path.exists(zip_path):
        results.append(("FAIL", f"Zip structure: {zip_path} not found"))
        return

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        if not names:
            results.append(("FAIL", "Zip structure: archive is empty"))
            return
        bad = [n for n in names if not n.startswith("model-agent/")]
        if bad:
            results.append(("FAIL",
                f"Zip structure: {len(bad)} entries outside 'model-agent/' "
                f"(first: '{bad[0]}')"))
        else:
            results.append(("PASS", "Zip structure: all entries under model-agent/"))

        # Check for .pytest_cache contamination
        pytest_cache = [n for n in names if ".pytest_cache" in n]
        if pytest_cache:
            results.append(("FAIL",
                f"Zip contamination: {len(pytest_cache)} .pytest_cache entries found"))
        else:
            results.append(("PASS", "Zip clean: no .pytest_cache entries"))


def check_blob_main_links(root, results):
    """Scan wiki files for blob/main links. Informational only."""
    wiki_dir = os.path.join(root, "wiki")
    if not os.path.isdir(wiki_dir):
        results.append(("INFO", "blob/main links: wiki/ directory not found"))
        return

    count = 0
    for fname in os.listdir(wiki_dir):
        if fname.endswith(".md"):
            path = os.path.join(wiki_dir, fname)
            content = open(path).read()
            hits = content.count("blob/main")
            count += hits

    if count > 0:
        results.append(("INFO", f"blob/main links: {count} found in wiki/ (expected on GitHub)"))
    else:
        results.append(("PASS", "blob/main links: none found in wiki/"))


def check_blob_master_links(root, results):
    """Backward-compatible alias for older tests/imports."""
    check_blob_main_links(root, results)


def main():
    parser = argparse.ArgumentParser(description="Release lint for M&A Skill Stack")
    parser.add_argument("--version", required=True, help="Target version (e.g., 1.3.18)")
    parser.add_argument("--test-count", type=int, required=True, help="Expected test pass count")
    parser.add_argument("--skip-count", type=int, default=0, help="Expected skip count")
    parser.add_argument("--zip", default=None, help="Path to zip file to validate structure")
    parser.add_argument("--root", default=None, help="Repo root (auto-detected if omitted)")
    args = parser.parse_args()

    root = args.root or find_repo_root()
    if not root:
        print("✗ Cannot find repo root (no CLAUDE.md in parent directories)")
        sys.exit(1)

    results = []

    check_version_strings(root, args.version, results)
    check_decision_count(root, results)
    check_test_count(root, args.test_count, args.skip_count, results)

    if args.zip:
        check_zip_structure(args.zip, results)
    else:
        results.append(("INFO", "Zip structure: skipped (no --zip provided)"))

    check_blob_main_links(root, results)

    # Print results
    failures = 0
    for status, msg in results:
        if status == "PASS":
            print(f"  ✓ {msg}")
        elif status == "FAIL":
            print(f"  ✗ {msg}")
            failures += 1
        elif status == "WARN":
            print(f"  ⚠ {msg}")
        else:
            print(f"  ℹ {msg}")

    print()
    if failures:
        print(f"FAILED: {failures} check(s) failed")
        sys.exit(1)
    else:
        print("PASSED: all checks clean")
        sys.exit(0)


if __name__ == "__main__":
    main()
