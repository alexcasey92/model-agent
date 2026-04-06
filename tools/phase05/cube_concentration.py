"""
cube_concentration.py — Phase 0.5 Step 5: Concentration & Risk Analysis
=========================================================================
Implements Step 5 from the Phase 0.5 Cube Analysis Agent Instructions.

Computes GP/revenue concentration at key percentiles (top 1%, 10%, 50%),
segment mix trends over time, product-level concentration, whale overlap
matrices, and SaaS plan/tier migration analysis.

Usage:
    python cube_concentration.py <cube_file> --schema <schema.json> --profile <cube_profile.json> [options]

Output:
    - concentration_report.json — Full concentration analysis with
      Calibration Section 5 data
    - concentration_summary.json — Compact summary for downstream tools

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

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from phase05.cube_ingest import load_cube, _to_native


# ---------------------------------------------------------------------------
# Step 5a: GP/Revenue concentration
# ---------------------------------------------------------------------------

def compute_concentration(
    df: pd.DataFrame,
    id_col: str,
    metric_col: str,
    status_col: str = None,
    percentiles: list = None,
) -> dict:
    """
    Compute cumulative metric share at key percentiles.
    Returns top 1%, 10%, 50% share and mean/median ratio.
    """
    if percentiles is None:
        percentiles = [0.01, 0.05, 0.10, 0.25, 0.50]

    # Filter to active if possible
    if status_col and status_col in df.columns:
        active = df[df[status_col] == True]
    else:
        active = df

    logo_metric = active.groupby(id_col)[metric_col].sum().sort_values(ascending=False)
    total = float(logo_metric.sum())
    n_logos = len(logo_metric)

    if n_logos == 0 or total <= 0:
        return {"status": "no_data", "metric": metric_col}

    result = OrderedDict()
    result["metric_column"] = metric_col
    result["n_logos"] = n_logos
    result["total"] = round(total, 2)

    # Percentile shares
    # Key format: f"top_{pct:.0%}" → "top_1%", "top_5%", "top_10%", "top_25%", "top_50%"
    # This format is a contract: cube_output.py's evaluate_red_flags() uses exact key
    # lookups ("top_5%", "top_10%") to evaluate concentration triggers.
    shares = OrderedDict()
    for pct in percentiles:
        n_top = max(1, int(n_logos * pct))
        top_value = float(logo_metric.head(n_top).sum())
        shares[f"top_{pct:.0%}"] = {
            "n_logos": n_top,
            "share": round(top_value / total, 4),
            "total_value": round(top_value, 2),
        }
    result["percentile_shares"] = shares

    # Mean/median ratio
    mean_val = float(logo_metric.mean())
    median_val = float(logo_metric.median())
    result["mean"] = round(mean_val, 2)
    result["median"] = round(median_val, 2)
    result["mean_median_ratio"] = round(mean_val / median_val, 2) if median_val > 0 else None

    # Gini coefficient (values must be sorted ascending)
    sorted_vals = np.sort(logo_metric.values.astype(float))
    n = len(sorted_vals)
    index = np.arange(1, n + 1)
    gini = (2 * np.sum(index * sorted_vals) / (n * np.sum(sorted_vals))) - (n + 1) / n
    result["gini_coefficient"] = round(float(gini), 4)

    return result


# ---------------------------------------------------------------------------
# Step 5b: Segment mix over time
# ---------------------------------------------------------------------------

def compute_segment_mix_trend(
    df: pd.DataFrame,
    time_col: str,
    seg_col: str,
    metric_col: str,
    status_col: str = None,
) -> dict:
    """
    Compute segment share of metric over time. Compare earliest year
    to latest year for directional trend.
    """
    if status_col and status_col in df.columns:
        active = df[df[status_col] == True]
    else:
        active = df

    if not pd.api.types.is_datetime64_any_dtype(active[time_col]):
        active = active.copy()
        active[time_col] = pd.to_datetime(active[time_col], errors="coerce")

    # Monthly metric by segment
    monthly = active.groupby([time_col, seg_col])[metric_col].sum().unstack(fill_value=0)
    monthly_share = monthly.div(monthly.sum(axis=1), axis=0)

    if len(monthly_share) < 2:
        return {"status": "insufficient_periods"}

    # Compare first 12 months vs. last 12 months
    n_months = len(monthly_share)
    early_n = min(12, n_months // 2)
    late_n = min(12, n_months // 2)

    trends = OrderedDict()
    for seg in monthly_share.columns:
        early = float(monthly_share[seg].iloc[:early_n].mean())
        late = float(monthly_share[seg].iloc[-late_n:].mean())
        delta = late - early

        if delta > 0.02:
            direction = "increasing"
        elif delta < -0.02:
            direction = "decreasing"
        else:
            direction = "stable"

        trends[str(seg)] = {
            "early_share": round(early, 4),
            "late_share": round(late, 4),
            "delta": round(delta, 4),
            "direction": direction,
        }

    return {
        "status": "computed",
        "n_months_analyzed": n_months,
        "metric_column": metric_col,
        "trends": trends,
    }


# ---------------------------------------------------------------------------
# Step 5c: Product-level concentration
# ---------------------------------------------------------------------------

def compute_product_concentration(
    df: pd.DataFrame,
    id_col: str,
    schema: dict,
    status_col: str = None,
) -> dict:
    """
    For each product metric: what % comes from the top 10% of
    product-active logos?
    """
    if status_col and status_col in df.columns:
        active = df[df[status_col] == True]
    else:
        active = df

    results = OrderedDict()
    for cat in ["revenue", "profit", "balance"]:
        for col in schema.get(cat, []):
            if col not in df.columns:
                continue

            product_active = active[active[col] > 0]
            if len(product_active) == 0:
                continue

            logo_metric = product_active.groupby(id_col)[col].sum().sort_values(ascending=False)
            n_logos = len(logo_metric)
            total = float(logo_metric.sum())

            if total <= 0:
                continue

            n_top10 = max(1, int(n_logos * 0.10))
            top10_share = float(logo_metric.head(n_top10).sum() / total)

            n_top1 = max(1, int(n_logos * 0.01))
            top1_share = float(logo_metric.head(n_top1).sum() / total)

            product_name = col
            for strip in ["TOTAL_", "_BALANCE", "_REVENUE", "_NET_REVENUE", "SETTLED_"]:
                product_name = product_name.replace(strip, "")

            results[product_name] = {
                "column": col,
                "n_active_logos": n_logos,
                "top_1_pct_share": round(top1_share, 4),
                "top_10_pct_share": round(top10_share, 4),
            }

    return results


# ---------------------------------------------------------------------------
# Step 5d: Whale overlap matrix
# ---------------------------------------------------------------------------

def compute_whale_overlap(
    df: pd.DataFrame,
    id_col: str,
    schema: dict,
    status_col: str = None,
    top_pct: float = 0.10,
) -> dict:
    """
    Identify top N% logos by each metric and compute overlap matrix.
    Prior deal finding: GP whales ∩ treasury whales = only 23%.
    """
    if status_col and status_col in df.columns:
        active = df[df[status_col] == True]
    else:
        active = df

    metric_cols = []
    gp_col = schema["profit"][0] if schema.get("profit") else None
    if gp_col and gp_col in df.columns:
        metric_cols.append(gp_col)
    for cat in ["revenue", "balance", "activity"]:
        for col in schema.get(cat, []):
            if col in df.columns:
                metric_cols.append(col)

    if len(metric_cols) < 2:
        return {"status": "insufficient_metrics_for_overlap"}

    # Build top-N sets
    top_sets = {}
    for col in metric_cols:
        logo_metric = active.groupby(id_col)[col].sum().sort_values(ascending=False)
        n_top = max(1, int(len(logo_metric) * top_pct))
        top_sets[col] = set(logo_metric.head(n_top).index)

    # Overlap matrix
    overlaps = []
    for i, col_a in enumerate(metric_cols):
        for col_b in metric_cols[i + 1:]:
            set_a = top_sets[col_a]
            set_b = top_sets[col_b]
            n_overlap = len(set_a & set_b)
            pct_overlap = n_overlap / len(set_a) if set_a else 0

            # Clean names
            name_a = col_a
            name_b = col_b
            for strip in ["TOTAL_", "_BALANCE", "_REVENUE", "_NET_REVENUE",
                          "OVERALL_", "SETTLED_", "_GROSS_PROFIT"]:
                name_a = name_a.replace(strip, "")
                name_b = name_b.replace(strip, "")

            overlaps.append({
                "metric_a": name_a,
                "metric_b": name_b,
                "overlap_count": n_overlap,
                "overlap_pct": round(pct_overlap, 3),
                "set_a_size": len(set_a),
                "set_b_size": len(set_b),
            })

    return {
        "status": "computed",
        "top_percentile": top_pct,
        "n_metrics": len(metric_cols),
        "overlaps": overlaps,
    }


# ---------------------------------------------------------------------------
# Step 5e: Plan/tier migration (SaaS)
# ---------------------------------------------------------------------------

def compute_migration_matrix(
    df: pd.DataFrame,
    id_col: str,
    initial_col: str,
    current_col: str,
) -> dict:
    """Build Initial → Current migration matrix for plan/tier/seats."""
    if initial_col not in df.columns or current_col not in df.columns:
        return {"status": f"columns not found: {initial_col}, {current_col}"}

    # Deduplicate to one row per logo
    logo_level = df.groupby(id_col).agg(
        initial=(initial_col, "first"),
        current=(current_col, "last"),
    ).reset_index()

    # Cross-tabulation (row = initial, col = current, values = % of initial)
    migration = pd.crosstab(logo_level["initial"], logo_level["current"], normalize="index")

    matrix = OrderedDict()
    for initial_val in migration.index:
        row = OrderedDict()
        for current_val in migration.columns:
            row[str(current_val)] = round(float(migration.loc[initial_val, current_val]), 4)
        matrix[str(initial_val)] = row

    # Stay rates
    stay_rates = OrderedDict()
    for val in migration.index:
        if val in migration.columns:
            stay_rates[str(val)] = round(float(migration.loc[val, val]), 4)
        else:
            stay_rates[str(val)] = 0.0

    avg_stay = float(np.mean(list(stay_rates.values())))

    # Net migration direction
    if avg_stay > 0.80:
        migration_assessment = "High stay rate — stable base, expansion driven by minority"
    elif avg_stay > 0.60:
        migration_assessment = "Moderate migration — meaningful tier movement"
    else:
        migration_assessment = "High migration — significant tier fluidity"

    return {
        "status": "computed",
        "initial_column": initial_col,
        "current_column": current_col,
        "n_logos": len(logo_level),
        "matrix": matrix,
        "stay_rates": stay_rates,
        "avg_stay_rate": round(avg_stay, 4),
        "assessment": migration_assessment,
    }


# ---------------------------------------------------------------------------
# Master pipeline
# ---------------------------------------------------------------------------

def run_concentration(
    filepath: str,
    schema: dict,
    profile: dict,
) -> dict:
    """Run the full Step 5 concentration and risk pipeline."""
    report = OrderedDict()

    print(f"Loading {filepath}...")
    df = load_cube(filepath)
    print(f"  {len(df):,} rows × {len(df.columns)} columns")

    id_col = schema["identifier"][0] if schema.get("identifier") else None
    seg_cols = schema.get("segment", [])
    status_cols = schema.get("status", [])
    time_cols = schema.get("temporal", [])
    gp_col = schema["profit"][0] if schema.get("profit") else None
    rev_col = schema["revenue"][0] if schema.get("revenue") else None

    seg_col = seg_cols[0] if seg_cols else None
    status_col = status_cols[0] if status_cols else None
    time_col = time_cols[0] if time_cols else None

    if not id_col:
        return {"error": "No identifier column."}

    # Coerce types
    if time_col and time_col in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
            df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
    if status_col and status_col in df.columns and df[status_col].dtype == "object":
        truthy = {"true", "yes", "y", "1", "active", "t"}
        df[status_col] = df[status_col].astype(str).str.strip().str.lower().isin(truthy)
    if seg_col and seg_col in df.columns:
        df[seg_col] = df[seg_col].fillna("Unknown")

    # Step 5a: Overall concentration
    primary_metric = gp_col or rev_col
    if primary_metric and primary_metric in df.columns:
        print(f"\nStep 5a: Computing concentration on '{primary_metric}'...")
        conc = compute_concentration(df, id_col, primary_metric, status_col)
        report["overall_concentration"] = conc

        if "percentile_shares" in conc:
            for pct_label, info in conc["percentile_shares"].items():
                print(f"  {pct_label}: {info['n_logos']:,} logos = "
                      f"{info['share']:.1%} of total")
            if conc.get("mean_median_ratio"):
                print(f"  Mean/median ratio: {conc['mean_median_ratio']}x")
            if conc.get("gini_coefficient"):
                print(f"  Gini coefficient: {conc['gini_coefficient']}")
    else:
        report["overall_concentration"] = {"status": "no_metric_column"}
        print("\n  No profit or revenue column for concentration analysis")

    # Step 5b: Segment mix trend
    if seg_col and time_col and primary_metric:
        if seg_col in df.columns and time_col in df.columns and primary_metric in df.columns:
            print(f"\nStep 5b: Computing segment mix trend over time...")
            mix_trend = compute_segment_mix_trend(
                df, time_col, seg_col, primary_metric, status_col,
            )
            report["segment_mix_trend"] = mix_trend

            if mix_trend.get("trends"):
                for seg, info in mix_trend["trends"].items():
                    arrow = {"increasing": "↑", "decreasing": "↓", "stable": "→"}[info["direction"]]
                    print(f"  {seg}: {info['early_share']:.1%} → {info['late_share']:.1%} {arrow}")
        else:
            report["segment_mix_trend"] = {"status": "required_columns_missing"}
    else:
        report["segment_mix_trend"] = {"status": "missing_segment_or_time_or_metric"}

    # Step 5c: Product-level concentration
    product_cols = schema.get("revenue", []) + schema.get("balance", [])
    if len(product_cols) > 1:
        print(f"\nStep 5c: Computing product-level concentration...")
        product_conc = compute_product_concentration(df, id_col, schema, status_col)
        report["product_concentration"] = product_conc

        for product, info in product_conc.items():
            print(f"  {product}: top 10% = {info['top_10_pct_share']:.1%} "
                  f"({info['n_active_logos']:,} active logos)")
    else:
        report["product_concentration"] = {"status": "single_product"}

    # Step 5d: Whale overlap
    metric_count = sum(
        len(schema.get(cat, []))
        for cat in ["profit", "revenue", "balance", "activity"]
    )
    if metric_count >= 2:
        print(f"\nStep 5d: Computing whale overlap matrix...")
        overlap = compute_whale_overlap(df, id_col, schema, status_col)
        report["whale_overlap"] = overlap

        if overlap.get("overlaps"):
            for o in overlap["overlaps"]:
                print(f"  Top 10% {o['metric_a']} ∩ {o['metric_b']}: "
                      f"{o['overlap_pct']:.0%}")
    else:
        report["whale_overlap"] = {"status": "insufficient_metrics"}

    # Step 5e: Migration matrices (SaaS — look for initial/current column pairs)
    print(f"\nStep 5e: Checking for migration column pairs...")
    migration_results = OrderedDict()
    col_names = [c.lower() for c in df.columns]

    # Look for initial/current pairs
    for col in df.columns:
        cl = col.lower()
        if any(prefix in cl for prefix in ["initial_", "starting_", "first_"]):
            # Find matching current column
            for suffix in ["_plan", "_tier", "_segment", "_seats", "_mrr"]:
                if suffix in cl:
                    base = cl.split("initial_")[-1].split("starting_")[-1].split("first_")[-1]
                    for current_prefix in ["current_", "latest_", "last_"]:
                        candidate = current_prefix + base
                        matches = [c for c in df.columns if c.lower() == candidate]
                        if matches:
                            pair_name = base.replace("_", " ").title()
                            print(f"  Found pair: {col} → {matches[0]}")
                            migration = compute_migration_matrix(
                                df, id_col, col, matches[0],
                            )
                            migration_results[pair_name] = migration
                            if "avg_stay_rate" in migration:
                                print(f"    Avg stay rate: {migration['avg_stay_rate']:.0%} — "
                                      f"{migration['assessment']}")

    if migration_results:
        report["migration"] = migration_results
    else:
        report["migration"] = {"status": "no_initial_current_pairs_found"}
        print("  No Initial/Current column pairs found")

    # Geographic concentration (if geo column exists)
    geo_cols = [c for c in df.columns if any(
        kw in c.lower() for kw in ["geo", "region", "country", "state"]
    )]
    if geo_cols and primary_metric and primary_metric in df.columns:
        geo_col = geo_cols[0]
        print(f"\n  Geographic concentration on '{geo_col}'...")
        geo_conc = df.groupby(geo_col).agg(
            logo_count=(id_col, "nunique"),
            metric_total=(primary_metric, "sum"),
        ).sort_values("metric_total", ascending=False).reset_index()

        total_metric = float(geo_conc["metric_total"].sum())
        geo_dist = OrderedDict()
        for _, row in geo_conc.iterrows():
            geo_dist[str(row[geo_col])] = {
                "logo_count": int(row["logo_count"]),
                "metric_share": round(float(row["metric_total"] / total_metric), 4)
                if total_metric > 0 else 0,
            }
        report["geographic_concentration"] = {
            "column": geo_col,
            "n_geos": len(geo_dist),
            "distribution": geo_dist,
        }
    else:
        report["geographic_concentration"] = {"status": "no_geo_column"}

    # Gate evaluation
    print("\nStep 5 Gate evaluation...")
    gates = OrderedDict()
    gates["concentration_computed"] = "percentile_shares" in report.get("overall_concentration", {})
    gates["mean_median_documented"] = report.get("overall_concentration", {}).get("mean_median_ratio") is not None
    gates["segment_mix_trend"] = report.get("segment_mix_trend", {}).get("status") == "computed"
    gates["product_concentration"] = (
        len(product_cols) <= 1
        or bool(report.get("product_concentration", {}).keys() - {"status"})
    )
    gates["whale_overlap"] = (
        metric_count < 2
        or report.get("whale_overlap", {}).get("status") == "computed"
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
        description="Phase 0.5 Step 5: Concentration & Risk Analysis",
    )
    parser.add_argument("filepath", help="Path to cube file")
    parser.add_argument("--schema", required=True, help="Path to schema.json")
    parser.add_argument("--profile", required=True, help="Path to cube_profile.json")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")

    args = parser.parse_args()

    with open(args.schema) as f:
        schema = json.load(f)
    with open(args.profile) as f:
        profile = json.load(f)

    report = run_concentration(args.filepath, schema, profile)

    os.makedirs(args.output_dir, exist_ok=True)

    report_path = os.path.join(args.output_dir, "concentration_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nConcentration report saved: {report_path}")

    # Compact summary
    conc = report.get("overall_concentration", {})
    summary = OrderedDict()
    if "percentile_shares" in conc:
        for pct_label, info in conc["percentile_shares"].items():
            summary[pct_label] = info["share"]
    summary["gini"] = conc.get("gini_coefficient")
    summary["mean_median_ratio"] = conc.get("mean_median_ratio")

    summary_path = os.path.join(args.output_dir, "concentration_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Concentration summary saved: {summary_path}")


if __name__ == "__main__":
    main()
