"""
cube_segment.py — Phase 0.5 Step 2: Segmentation Analysis
==========================================================
Implements Step 2 from the Phase 0.5 Cube Analysis Agent Instructions.

Analyzes segment structure, computes per-segment ARPC distributions,
revenue composition, product attach rates, and optionally derives
new segmentation breakpoints if no segment column exists.

Usage:
    python cube_segment.py <cube_file> --schema <schema.json> --profile <cube_profile.json> [options]

Input:
    - Raw cube file (CSV, gzipped CSV, Excel, Parquet)
    - schema.json from cube_ingest.py
    - cube_profile.json from cube_ingest.py (for grain detection, gate status)

Output:
    - segment_report.json — Full segmentation analysis with per-segment
      statistics, ARPC distributions, attach rates, and Calibration Section 2
    - segment_summary.json — Compact per-segment summary for downstream tools

Dependencies:
    - pandas >= 1.5.0
    - numpy >= 1.20.0
"""

import argparse
import json
import os
import sys
import warnings
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=pd.errors.DtypeWarning)

# Add parent tools directory for shared imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from phase05.cube_ingest import load_cube, _to_native


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MIN_SEGMENT_POPULATION = 200  # default minimum logos per segment

# Revenue column names that represent a single aggregate (not a component).
# Exact case-insensitive match only — no substring matching.
AGGREGATE_REVENUE_ALLOWLIST = {
    "total_revenue",
    "revenue_total",
    "total_rev",
    "net_revenue",
    "gross_revenue",
    "revenue",
}


def resolve_revenue_denominator(
    rev_cols: list,
    override_col: str = None,
) -> dict:
    """
    Three-tier revenue denominator disambiguation.

    Tier 1 — Prefer explicit aggregate column (exact allowlist match, case-insensitive).
    Tier 2 — Sum disjoint components if no allowlist column found.
    Tier 3 — Fail closed if an allowlist column AND non-allowlist columns both exist.

    Args:
        rev_cols: List of revenue column names present in the DataFrame.
        override_col: If provided, use this column directly (resolves Tier 3 ambiguity).

    Returns dict with keys:
        status: "single_column" | "summed_components" | "ambiguous_requires_override"
        denominator_column: column name to use (None if summed or ambiguous)
        revenue_columns_detected: all rev_cols passed in
    """
    if override_col:
        return {
            "status": "single_column",
            "denominator_column": override_col,
            "revenue_columns_detected": rev_cols,
        }

    if not rev_cols:
        return {
            "status": "summed_components",
            "denominator_column": None,
            "revenue_columns_detected": [],
        }

    allowlist_matches = [
        c for c in rev_cols if c.lower() in AGGREGATE_REVENUE_ALLOWLIST
    ]
    non_allowlist = [c for c in rev_cols if c.lower() not in AGGREGATE_REVENUE_ALLOWLIST]

    if len(allowlist_matches) == 1 and not non_allowlist:
        # Tier 1: exactly one aggregate column, no components
        return {
            "status": "single_column",
            "denominator_column": allowlist_matches[0],
            "revenue_columns_detected": rev_cols,
        }
    elif allowlist_matches and non_allowlist:
        # Tier 3: aggregate + components coexist — ambiguous, fail closed
        return {
            "status": "ambiguous_requires_override",
            "denominator_column": None,
            "revenue_columns_detected": rev_cols,
        }
    elif len(allowlist_matches) > 1:
        # Multiple aggregate columns — also ambiguous
        return {
            "status": "ambiguous_requires_override",
            "denominator_column": None,
            "revenue_columns_detected": rev_cols,
        }
    else:
        # Tier 2: no allowlist matches — sum all components
        return {
            "status": "summed_components",
            "denominator_column": None,
            "revenue_columns_detected": rev_cols,
        }


# ---------------------------------------------------------------------------
# Step 2a: Use existing segmentation
# ---------------------------------------------------------------------------

def compute_segment_stats(
    df: pd.DataFrame,
    schema: dict,
    seg_col: str,
    id_col: str,
    status_col: str = None,
    min_population: int = MIN_SEGMENT_POPULATION,
) -> list:
    """
    Compute per-segment statistics: logo count, share, ARPC distribution,
    revenue composition, and balance totals.
    """
    # Filter to active logos if status column exists
    if status_col and status_col in df.columns:
        active = df[df[status_col] == True].copy()
    else:
        active = df.copy()

    total_logos = active[id_col].nunique()
    results = []

    for seg in sorted(active[seg_col].dropna().unique()):
        seg_data = active[active[seg_col] == seg]
        n_logos = seg_data[id_col].nunique()

        row = OrderedDict()
        row["segment"] = str(seg)
        row["logo_count"] = int(n_logos)
        row["pct_of_total_logos"] = round(n_logos / total_logos, 4) if total_logos > 0 else 0
        row["thin"] = n_logos < min_population

        # ARPC distribution (if profit or revenue columns exist)
        gp_col = schema["profit"][0] if schema.get("profit") else None
        rev_cols = schema.get("revenue", [])

        if gp_col and gp_col in df.columns:
            # Monthly GP per logo
            logo_gp = seg_data.groupby(id_col)[gp_col].mean()
            row["arpc_gp_median"] = _to_native(logo_gp.median())
            row["arpc_gp_mean"] = _to_native(logo_gp.mean())
            row["arpc_gp_p25"] = _to_native(logo_gp.quantile(0.25))
            row["arpc_gp_p75"] = _to_native(logo_gp.quantile(0.75))
            row["arpc_gp_std"] = _to_native(logo_gp.std())
            row["total_gp"] = _to_native(seg_data[gp_col].sum())

            # Mean/median ratio (concentration indicator within segment)
            median_val = logo_gp.median()
            row["mean_median_ratio"] = round(
                float(logo_gp.mean() / median_val), 2
            ) if median_val and median_val > 0 else None

        # Revenue ARPC — use three-tier denominator resolution
        avail_rev_cols = [c for c in rev_cols if c in df.columns]
        denom_info = resolve_revenue_denominator(avail_rev_cols)
        primary_rev = denom_info.get("denominator_column")
        if primary_rev and primary_rev in df.columns:
            logo_rev = seg_data.groupby(id_col)[primary_rev].mean()
            row["arpc_rev_median"] = _to_native(logo_rev.median())
            row["arpc_rev_mean"] = _to_native(logo_rev.mean())

        # GP margin per segment (three-tier denominator)
        row["revenue_denominator_status"] = denom_info["status"]
        row["revenue_columns_detected"] = denom_info["revenue_columns_detected"]
        row["revenue_denominator_column"] = denom_info.get("denominator_column")
        if gp_col and gp_col in df.columns and denom_info["status"] != "ambiguous_requires_override":
            total_gp = seg_data[gp_col].sum()
            if denom_info["status"] == "summed_components":
                total_rev = sum(
                    seg_data[c].sum() for c in avail_rev_cols if c in seg_data.columns
                )
            elif primary_rev and primary_rev in seg_data.columns:
                total_rev = seg_data[primary_rev].sum()
            else:
                total_rev = 0
            row["gp_margin"] = round(float(total_gp / total_rev), 4) if total_rev > 0 else None
        else:
            row["gp_margin"] = None  # ambiguous — do not compute

        # Revenue composition (if multiple revenue streams)
        if len(rev_cols) > 1:
            seg_total_rev = sum(
                seg_data[rc].sum() for rc in rev_cols if rc in df.columns
            )
            composition = OrderedDict()
            for rc in rev_cols:
                if rc in df.columns and seg_total_rev > 0:
                    composition[rc] = round(float(seg_data[rc].sum() / seg_total_rev), 4)
            row["revenue_composition"] = composition

        # Balance totals (if balance columns exist)
        for bal_col in schema.get("balance", []):
            if bal_col in df.columns:
                # Latest observation per logo, then sum
                logo_bal = seg_data.groupby(id_col)[bal_col].last()
                row[f"total_{bal_col}"] = _to_native(logo_bal.sum())
                row[f"median_{bal_col}"] = _to_native(logo_bal.median())

        results.append(row)

    return results


# ---------------------------------------------------------------------------
# Step 2b: Derive new segmentation (when none exists)
# ---------------------------------------------------------------------------

def derive_segmentation(
    df: pd.DataFrame,
    id_col: str,
    metric_col: str,
    candidate_tiers: list = None,
    min_population: int = MIN_SEGMENT_POPULATION,
) -> dict:
    """
    Derive revenue/GP-based segmentation breakpoints using between/within
    variance ratio optimization.

    Returns the best tier structure with breakpoints and labels.
    """
    if candidate_tiers is None:
        candidate_tiers = [3, 4, 5]

    # Compute per-logo average metric
    logo_metric = df.groupby(id_col)[metric_col].mean()
    n_logos = len(logo_metric)

    results = []
    for n_tiers in candidate_tiers:
        breakpoints = [float(logo_metric.quantile(i / n_tiers)) for i in range(1, n_tiers)]
        bins = [-np.inf] + breakpoints + [np.inf]
        labels = [f"Tier_{i+1}" for i in range(n_tiers)]
        tiers = pd.cut(logo_metric, bins=bins, labels=labels)

        # Between/within variance ratio
        tier_df = pd.DataFrame({"tier": tiers, "metric": logo_metric})
        between_var = float(tier_df.groupby("tier")["metric"].mean().var())
        within_var = float(tier_df.groupby("tier")["metric"].var().mean())
        ratio = between_var / within_var if within_var > 0 else np.inf

        # Check minimum population
        tier_counts = tier_df.groupby("tier")["metric"].count()
        min_count = int(tier_counts.min())
        all_viable = min_count >= min_population

        results.append({
            "n_tiers": n_tiers,
            "breakpoints": [round(b, 2) for b in breakpoints],
            "labels": labels,
            "variance_ratio": round(ratio, 2),
            "min_segment_size": min_count,
            "all_viable": all_viable,
            "tier_sizes": {str(k): int(v) for k, v in tier_counts.items()},
        })

    # Select best: maximize variance ratio among viable options
    viable = [r for r in results if r["all_viable"]]
    if viable:
        best = max(viable, key=lambda r: r["variance_ratio"])
    else:
        # Fall back to option with largest minimum segment
        best = max(results, key=lambda r: r["min_segment_size"])
        best["warning"] = (
            f"No tier structure meets {min_population}-logo minimum. "
            f"Best option has {best['min_segment_size']} logos in smallest segment."
        )

    return {
        "recommended": best,
        "all_candidates": results,
        "metric_column": metric_col,
        "n_logos": n_logos,
    }


# ---------------------------------------------------------------------------
# Step 2d: Product attach rates
# ---------------------------------------------------------------------------

def compute_attach_rates(
    df: pd.DataFrame,
    schema: dict,
    seg_col: str,
    id_col: str,
    time_col: str = None,
) -> dict:
    """
    Compute product attach rates per segment. A product is "attached" if
    the logo has a positive balance, revenue, or activity for that product.
    """
    results = OrderedDict()

    # Use latest month only for point-in-time attach
    if time_col and time_col in df.columns:
        latest_month = df[time_col].max()
        latest = df[df[time_col] == latest_month].copy()
    else:
        latest = df.copy()

    # Identify product indicators from balance + revenue + activity columns
    product_cols = {}
    for cat in ["balance", "revenue", "activity"]:
        for col in schema.get(cat, []):
            if col in df.columns:
                # Derive product name from column
                name = col
                for strip in ["TOTAL_", "_BALANCE", "_REVENUE", "_NET_REVENUE",
                              "_SPEND", "_VOLUME", "SETTLED_"]:
                    name = name.replace(strip, "")
                product_cols[name] = col

    if not product_cols:
        return {"status": "no_product_columns", "attach_rates": {}}

    for product_name, col in product_cols.items():
        product_attach = OrderedDict()
        for seg in sorted(latest[seg_col].dropna().unique()):
            seg_data = latest[latest[seg_col] == seg]
            n_total = seg_data[id_col].nunique()
            n_with = seg_data[seg_data[col] > 0][id_col].nunique()
            rate = n_with / n_total if n_total > 0 else 0

            product_attach[str(seg)] = {
                "attach_rate": round(rate, 4),
                "logos_with_product": int(n_with),
                "total_logos": int(n_total),
            }

        results[product_name] = product_attach

    return {"status": "computed", "attach_rates": results}


# ---------------------------------------------------------------------------
# SaaS multi-axis segmentation
# ---------------------------------------------------------------------------

def compute_saas_segmentation(
    df: pd.DataFrame,
    schema: dict,
    id_col: str,
    min_population: int = MIN_SEGMENT_POPULATION,
) -> dict:
    """
    For SaaS cubes with multiple segment dimensions, compute per-axis
    segmentation on both Initial and Current basis where columns exist.
    """
    seg_cols = schema.get("segment", [])
    if len(seg_cols) <= 1:
        return {"status": "single_segment_only"}

    axes = OrderedDict()
    for seg_col in seg_cols:
        if seg_col not in df.columns:
            continue

        dist = df.groupby(seg_col)[id_col].nunique().sort_values(ascending=False)
        n_values = len(dist)
        viable_values = int((dist >= min_population).sum())

        axes[seg_col] = {
            "n_values": n_values,
            "viable_values": viable_values,
            "distribution": {
                str(k): int(v) for k, v in dist.items()
            },
            "thin_segments": [str(k) for k, v in dist.items() if v < min_population],
        }

    return {"status": "computed", "axes": axes}


# ---------------------------------------------------------------------------
# Master pipeline
# ---------------------------------------------------------------------------

def run_segmentation(
    filepath: str,
    schema: dict,
    profile: dict,
    min_population: int = MIN_SEGMENT_POPULATION,
) -> dict:
    """Run the full Step 2 segmentation pipeline."""
    report = OrderedDict()

    # Load cube
    print(f"Loading {filepath}...")
    df = load_cube(filepath)
    print(f"  {len(df):,} rows × {len(df.columns)} columns")

    # Extract key columns from schema
    id_col = schema["identifier"][0] if schema.get("identifier") else None
    seg_cols = schema.get("segment", [])
    status_cols = schema.get("status", [])
    time_cols = schema.get("temporal", [])

    seg_col = seg_cols[0] if seg_cols else None
    status_col = status_cols[0] if status_cols else None
    time_col = time_cols[0] if time_cols else None

    if not id_col:
        return {"error": "No identifier column — cannot segment."}

    report["id_column"] = id_col
    report["segment_column"] = seg_col
    report["status_column"] = status_col
    _grain = profile.get("grain", "unknown")
    report["grain"] = _grain if isinstance(_grain, str) else _grain.get("grain", "unknown")

    # Coerce temporal if needed
    if time_col and time_col in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
            df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Coerce status if needed
    if status_col and status_col in df.columns and df[status_col].dtype == "object":
        truthy = {"true", "yes", "y", "1", "active", "t"}
        df[status_col] = df[status_col].astype(str).str.strip().str.lower().isin(truthy)

    # Step 2a/2b: Determine segmentation approach
    if seg_col and seg_col in df.columns:
        print(f"\nStep 2a: Using existing segmentation column '{seg_col}'")

        # Fill nulls
        n_null = int(df[seg_col].isna().sum())
        if n_null > 0:
            df[seg_col] = df[seg_col].fillna("Unknown")
            print(f"  {n_null} null segment values filled with 'Unknown'")

        report["segmentation_approach"] = "existing"
        report["segmentation_column"] = seg_col
        report["null_segments_filled"] = n_null
    else:
        print("\nStep 2b: No segment column — deriving revenue-based segmentation")
        # Find best metric column for segmentation
        metric_col = None
        for cat in ["profit", "revenue"]:
            if schema.get(cat):
                for col in schema[cat]:
                    if col in df.columns:
                        metric_col = col
                        break
                if metric_col:
                    break

        if not metric_col:
            return {"error": "No segment column and no revenue/profit column to derive segments."}

        print(f"  Using '{metric_col}' for tier derivation")
        derivation = derive_segmentation(
            df, id_col, metric_col, min_population=min_population,
        )
        report["segmentation_derivation"] = derivation

        # Apply best segmentation
        best = derivation["recommended"]
        bins = [-np.inf] + best["breakpoints"] + [np.inf]
        logo_metric = df.groupby(id_col)[metric_col].mean()
        tiers = pd.cut(logo_metric, bins=bins, labels=best["labels"])
        tier_map = tiers.to_dict()
        df["_derived_segment"] = df[id_col].map(tier_map)
        seg_col = "_derived_segment"

        report["segmentation_approach"] = "derived"
        report["segmentation_column"] = seg_col
        report["derivation_metric"] = metric_col
        report["breakpoints"] = best["breakpoints"]
        report["variance_ratio"] = best["variance_ratio"]

        print(f"  Selected {best['n_tiers']} tiers (variance ratio: {best['variance_ratio']})")

    # Step 2a/2c: Compute segment statistics
    print("\nStep 2c: Computing per-segment statistics...")
    segment_stats = compute_segment_stats(
        df, schema, seg_col, id_col, status_col,
        min_population=min_population,
    )
    report["segment_stats"] = segment_stats

    for stat in segment_stats:
        thin_flag = " ⚠ THIN" if stat["thin"] else ""
        arpc_str = ""
        if "arpc_gp_median" in stat:
            arpc_str = f", median ARPC=${stat['arpc_gp_median']:,.0f}"
        elif "arpc_rev_median" in stat:
            arpc_str = f", median ARPC=${stat['arpc_rev_median']:,.0f}"
        print(f"  {stat['segment']}: {stat['logo_count']:,} logos "
              f"({stat['pct_of_total_logos']:.1%}){arpc_str}{thin_flag}")

    # Thin segment summary
    thin_segments = [s for s in segment_stats if s["thin"]]
    if thin_segments:
        report["thin_segment_warning"] = (
            f"{len(thin_segments)} segments below {min_population}-logo threshold. "
            f"Consider merging: {[s['segment'] for s in thin_segments]}"
        )
        print(f"\n  ⚠ {len(thin_segments)} thin segments flagged")

    # Step 2d: Product attach rates (if multiple product columns)
    product_cols = schema.get("balance", []) + schema.get("revenue", []) + schema.get("activity", [])
    if len(product_cols) > 1:
        print("\nStep 2d: Computing product attach rates...")
        attach = compute_attach_rates(df, schema, seg_col, id_col, time_col)
        report["product_attach_rates"] = attach

        if attach.get("status") == "computed":
            for product, seg_rates in attach["attach_rates"].items():
                for seg, info in seg_rates.items():
                    print(f"  {product} × {seg}: {info['attach_rate']:.1%} "
                          f"({info['logos_with_product']}/{info['total_logos']})")
    else:
        report["product_attach_rates"] = {"status": "single_product_or_insufficient_columns"}

    # SaaS multi-axis (if multiple segment columns)
    if len(schema.get("segment", [])) > 1:
        print("\nSaaS multi-axis segmentation check...")
        saas_seg = compute_saas_segmentation(df, schema, id_col, min_population)
        report["saas_multi_axis"] = saas_seg
        if saas_seg.get("axes"):
            for axis, info in saas_seg["axes"].items():
                print(f"  {axis}: {info['n_values']} values, "
                      f"{info['viable_values']} viable (≥{min_population} logos)")
    else:
        report["saas_multi_axis"] = {"status": "single_segment_column"}

    # Gate evaluation
    print("\nStep 2 Gate evaluation...")
    gates = OrderedDict()
    gates["segment_structure_defined"] = bool(segment_stats)
    gates["all_segments_viable"] = not any(s["thin"] for s in segment_stats)
    gates["arpc_computed"] = any("arpc_gp_median" in s or "arpc_rev_median" in s
                                 for s in segment_stats)
    gates["segment_share_documented"] = all("pct_of_total_logos" in s for s in segment_stats)

    has_multi_rev = len(schema.get("revenue", [])) > 1
    gates["revenue_composition_computed"] = (
        not has_multi_rev
        or any("revenue_composition" in s for s in segment_stats)
    )

    has_multi_product = len(product_cols) > 1
    gates["attach_rates_computed"] = (
        not has_multi_product
        or report.get("product_attach_rates", {}).get("status") == "computed"
    )

    gates["ALL_GATES_PASS"] = all(v for k, v in gates.items() if k != "ALL_GATES_PASS")

    for gate, status in gates.items():
        if gate == "ALL_GATES_PASS":
            marker = "✓ ALL PASS" if status else "✗ GATES FAILED"
        else:
            marker = "✓" if status else "✗"
        print(f"  {marker} {gate}")

    report["gates"] = gates
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Phase 0.5 Step 2: Segmentation Analysis",
    )
    parser.add_argument("filepath", help="Path to cube file")
    parser.add_argument("--schema", required=True, help="Path to schema.json from cube_ingest")
    parser.add_argument("--profile", required=True, help="Path to cube_profile.json from cube_ingest")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")
    parser.add_argument("--min-segment-pop", type=int, default=MIN_SEGMENT_POPULATION,
                        help="Minimum logo count for viable segments")

    args = parser.parse_args()

    with open(args.schema) as f:
        schema = json.load(f)
    with open(args.profile) as f:
        profile = json.load(f)

    report = run_segmentation(
        args.filepath, schema, profile,
        min_population=args.min_segment_pop,
    )

    os.makedirs(args.output_dir, exist_ok=True)

    report_path = os.path.join(args.output_dir, "segment_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nSegment report saved: {report_path}")

    # Compact summary for downstream tools
    summary = OrderedDict()
    summary["segment_column"] = report.get("segmentation_column")
    summary["approach"] = report.get("segmentation_approach")
    summary["segments"] = [
        {"segment": s["segment"], "logo_count": s["logo_count"]}
        for s in report.get("segment_stats", [])
    ]
    summary["gates_pass"] = report.get("gates", {}).get("ALL_GATES_PASS", False)

    summary_path = os.path.join(args.output_dir, "segment_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Segment summary saved: {summary_path}")


if __name__ == "__main__":
    main()
