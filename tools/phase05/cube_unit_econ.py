"""
cube_unit_econ.py — Phase 0.5 Step 4: Unit Economics Derivation
================================================================
Implements Step 4 from the Phase 0.5 Cube Analysis Agent Instructions.

Computes per-segment: GP per logo, monthly ARPC (descriptive + computational
pooled basis), GP margin, finite-horizon LTV, CAC passthrough, LTV/CAC,
and payback months with explicit basis metadata.

Design (Locked Decisions #59–#61):
  - Descriptive ARPC fields (median/mean of logo monthly averages) remain for
    human reading but are NOT used as computational inputs.
  - Computational basis fields use pooled active-logo monthly values:
    total metric over matched logo-months / count of active logo-months.
  - LTV uses pooled ARPU by MOB via calendar month buckets (Decision #60).
  - Payback uses monthly GP pooled basis with explicit CAC metadata.

Usage:
    python cube_unit_econ.py <cube_file> --schema <schema.json> --profile <cube_profile.json> \
        --retention <retention_curves.json> [--cac <cac.json>] [options]

Output:
    - unit_econ_report.json — Full unit economics with Calibration Section 4 data
    - unit_econ_summary.json — Compact per-segment summary for downstream tools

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
from phase05.cube_segment import AGGREGATE_REVENUE_ALLOWLIST, resolve_revenue_denominator
from shared.month_helpers import to_month_period, month_diff


# ---------------------------------------------------------------------------
# Step 4a: GP per logo
# ---------------------------------------------------------------------------

def compute_gp_per_logo(
    df: pd.DataFrame,
    id_col: str,
    seg_col: str,
    gp_col: str,
    time_col: str = None,
    status_col: str = None,
    trailing_months: int = 12,
) -> dict:
    """Compute LTM GP per logo per segment."""
    # Filter to trailing period
    if time_col and time_col in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
            df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
        cutoff = df[time_col].max() - pd.DateOffset(months=trailing_months)
        recent = df[df[time_col] >= cutoff].copy()
    else:
        recent = df.copy()

    # Filter to active if possible
    if status_col and status_col in df.columns:
        recent = recent[recent[status_col] == True]

    results = OrderedDict()
    for seg in sorted(recent[seg_col].dropna().unique()):
        seg_data = recent[recent[seg_col] == seg]
        logo_gp = seg_data.groupby(id_col)[gp_col].sum()

        results[str(seg)] = {
            "n_logos": int(len(logo_gp)),
            "ltm_gp_median": _to_native(logo_gp.median()),
            "ltm_gp_mean": _to_native(logo_gp.mean()),
            "ltm_gp_p25": _to_native(logo_gp.quantile(0.25)),
            "ltm_gp_p75": _to_native(logo_gp.quantile(0.75)),
            "ltm_gp_total": _to_native(logo_gp.sum()),
        }

    return results


# ---------------------------------------------------------------------------
# Step 4b: ARPC (descriptive) + computational pooled basis
# ---------------------------------------------------------------------------

def _compute_pooled_basis(seg_data, id_col, time_col, value_col):
    """
    Compute pooled active-logo monthly value.

    Contract:
      1. Normalize to calendar month buckets
      2. Aggregate to one value per logo per month (sum)
      3. Pool: total metric / count of active logo-months
    """
    work = seg_data[[id_col, time_col, value_col]].copy()
    work["_month"] = to_month_period(work[time_col])
    # Aggregate to one value per logo per month
    logo_month = work.groupby([id_col, "_month"])[value_col].sum().reset_index()
    n_active_logo_months = len(logo_month)
    total_value = logo_month[value_col].sum()
    if n_active_logo_months > 0:
        pooled = float(total_value / n_active_logo_months)
    else:
        pooled = None
    return pooled, n_active_logo_months


def _compute_logo_monthly_average(seg_data, id_col, time_col, value_col):
    """
    Compute each logo's average monthly value after normalizing to logo-month sums.

    This preserves the "logo monthly average" descriptive contract even when a
    cube has multiple rows inside the same logo-month.
    """
    work = seg_data[[id_col, time_col, value_col]].copy()
    work["_month"] = to_month_period(work[time_col])
    logo_month = work.groupby([id_col, "_month"])[value_col].sum().reset_index()
    return logo_month.groupby(id_col)[value_col].mean()


def compute_arpc(
    df: pd.DataFrame,
    id_col: str,
    seg_col: str,
    schema: dict,
    time_col: str = None,
    status_col: str = None,
    trailing_months: int = 12,
    revenue_denominator_override: str = None,
) -> dict:
    """
    Compute monthly ARPC, GP margin, and revenue decomposition per segment.

    Returns both descriptive distribution fields AND computational basis fields.
    Downstream formulas (LTV, payback) must use the computational basis.
    """
    gp_col = schema["profit"][0] if schema.get("profit") else None
    rev_cols = [c for c in schema.get("revenue", []) if c in df.columns]

    # Filter to trailing period
    if time_col and time_col in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
            df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
        cutoff = df[time_col].max() - pd.DateOffset(months=trailing_months)
        recent = df[df[time_col] >= cutoff].copy()
    else:
        recent = df.copy()

    if status_col and status_col in df.columns:
        recent = recent[recent[status_col] == True]

    # Resolve revenue denominator once for the whole dataset (three-tier logic)
    denom_info = resolve_revenue_denominator(rev_cols, revenue_denominator_override)

    results = OrderedDict()
    for seg in sorted(recent[seg_col].dropna().unique()):
        seg_data = recent[recent[seg_col] == seg]
        row = OrderedDict()

        # --- Descriptive fields (median/mean of logo monthly averages) ---
        if gp_col and gp_col in df.columns:
            if time_col and time_col in df.columns:
                logo_monthly_gp = _compute_logo_monthly_average(seg_data, id_col, time_col, gp_col)
            else:
                logo_monthly_gp = seg_data.groupby(id_col)[gp_col].mean()
            row["monthly_gp_arpc_median"] = _to_native(logo_monthly_gp.median())
            row["monthly_gp_arpc_mean"] = _to_native(logo_monthly_gp.mean())
            row["mean_median_ratio"] = round(
                float(logo_monthly_gp.mean() / logo_monthly_gp.median()), 2
            ) if logo_monthly_gp.median() > 0 else None

        # Monthly revenue ARPC (using resolved denominator column only)
        primary_rev_col = denom_info.get("denominator_column")
        rev_source = None
        rev_value_col = None
        if primary_rev_col and primary_rev_col in df.columns:
            rev_source = seg_data
            rev_value_col = primary_rev_col
        elif denom_info["status"] == "summed_components" and rev_cols:
            base_cols = [id_col] + ([time_col] if time_col and time_col in df.columns else []) + rev_cols
            rev_source = seg_data[base_cols].copy()
            rev_source["_resolved_revenue"] = rev_source[rev_cols].sum(axis=1)
            rev_value_col = "_resolved_revenue"

        if rev_source is not None and rev_value_col is not None:
            if time_col and time_col in df.columns:
                logo_monthly_rev = _compute_logo_monthly_average(
                    rev_source, id_col, time_col, rev_value_col
                )
            else:
                logo_monthly_rev = rev_source.groupby(id_col)[rev_value_col].mean()
            row["monthly_rev_arpc_median"] = _to_native(logo_monthly_rev.median())
            row["monthly_rev_arpc_mean"] = _to_native(logo_monthly_rev.mean())

        # --- Computational basis fields (pooled active-logo monthly) ---
        if gp_col and gp_col in df.columns and time_col and time_col in df.columns:
            pooled_gp, n_lm_gp = _compute_pooled_basis(seg_data, id_col, time_col, gp_col)
            row["monthly_gp_per_active_logo_pooled"] = round(pooled_gp, 2) if pooled_gp is not None else None
        else:
            row["monthly_gp_per_active_logo_pooled"] = None

        if primary_rev_col and primary_rev_col in df.columns and time_col and time_col in df.columns:
            pooled_rev, n_lm_rev = _compute_pooled_basis(seg_data, id_col, time_col, primary_rev_col)
            row["monthly_revenue_per_active_logo_pooled"] = round(pooled_rev, 2) if pooled_rev is not None else None
        elif denom_info["status"] == "summed_components" and time_col and time_col in df.columns:
            # Sum components then pool
            work = seg_data[[id_col, time_col] + rev_cols].copy()
            work["_total_rev"] = work[rev_cols].sum(axis=1)
            pooled_rev, _ = _compute_pooled_basis(work, id_col, time_col, "_total_rev")
            row["monthly_revenue_per_active_logo_pooled"] = round(pooled_rev, 2) if pooled_rev is not None else None
        else:
            row["monthly_revenue_per_active_logo_pooled"] = None

        row["computational_basis"] = "pooled_active_logo_monthly"

        # GP margin using three-tier denominator
        row["revenue_denominator_status"] = denom_info["status"]
        row["revenue_columns_detected"] = denom_info["revenue_columns_detected"]
        row["revenue_denominator_column"] = denom_info.get("denominator_column")

        if gp_col and gp_col in df.columns and denom_info["status"] != "ambiguous_requires_override":
            total_gp = seg_data[gp_col].sum()
            denom_col = denom_info.get("denominator_column")
            if denom_info["status"] == "summed_components":
                total_rev = sum(
                    seg_data[c].sum() for c in rev_cols if c in seg_data.columns
                )
            elif denom_col and denom_col in seg_data.columns:
                total_rev = seg_data[denom_col].sum()
            else:
                total_rev = 0
            row["gp_margin"] = round(float(total_gp / total_rev), 4) if total_rev > 0 else None
        else:
            row["gp_margin"] = None  # ambiguous — do not compute

        # Revenue decomposition (if multiple revenue streams)
        if len(rev_cols) > 1:
            decomp = OrderedDict()
            total_rev_all = sum(
                seg_data[rc].sum() for rc in rev_cols if rc in seg_data.columns
            )
            for rc in rev_cols:
                if rc in seg_data.columns and total_rev_all > 0:
                    logo_rc = seg_data.groupby(id_col)[rc].mean()
                    decomp[rc] = {
                        "arpc_median": _to_native(logo_rc.median()),
                        "pct_of_total": round(float(seg_data[rc].sum() / total_rev_all), 4),
                    }
            row["revenue_decomposition"] = decomp

        row["n_logos"] = int(seg_data[id_col].nunique())
        results[str(seg)] = row

    return results


# ---------------------------------------------------------------------------
# Step 4c: LTV (finite-horizon methodology)
# ---------------------------------------------------------------------------

def _compute_ltv_horizon(survival_vals: list, arpu_series: list, horizon: int) -> float:
    """
    LTV_H = Σ (m=0 to H-1) [ S(m) × ARPU(m) ]

    For m <= last observed: uses provided survival_vals and arpu_series.
    For m > last observed: uses last value of each series (hold_last_observed).
    """
    ltv = 0.0
    last_survival = survival_vals[-1] if survival_vals else 0.0
    last_arpu = arpu_series[-1] if arpu_series else 0.0
    for m in range(horizon):
        s_m = survival_vals[m] if m < len(survival_vals) else last_survival
        arpu_m = arpu_series[m] if m < len(arpu_series) else last_arpu
        ltv += s_m * arpu_m
    return ltv


def _build_pooled_arpu_by_mob(
    df: pd.DataFrame,
    id_col: str,
    time_col: str,
    seg_col: str,
    arpu_col: str,
) -> dict:
    """
    Build per-MOB pooled ARPU using calendar month buckets (Decision #60).

    For each MOB m:
      ARPU_active(m) = sum(value at MOB m across all logos) / count(logos active at MOB m)

    Within each logo-month, multiple rows are summed first (Decision: one
    aggregated value per logo per month before pooling).
    """
    work = df[[id_col, time_col, seg_col, arpu_col]].copy()
    work["_month"] = to_month_period(work[time_col])

    # First observation per logo = cohort month
    first_obs = work.groupby(id_col)["_month"].min().rename("_cohort_month")
    work = work.merge(first_obs, on=id_col, how="left")

    # MOB = month_diff(obs_month, cohort_month)
    work["_mob"] = (work["_month"].astype("int64") - work["_cohort_month"].astype("int64")).astype(int)

    # Aggregate to one value per logo per month (sum within logo-month)
    logo_month = work.groupby([id_col, seg_col, "_mob"])[arpu_col].sum().reset_index()

    mob_arpu = {}
    for seg_val in logo_month[seg_col].dropna().unique():
        seg_df = logo_month[logo_month[seg_col] == seg_val]
        # Pooled: sum(value) / count(logos) per MOB
        mob_stats = seg_df.groupby("_mob")[arpu_col].agg(["sum", "count"])
        mob_stats["pooled_arpu"] = mob_stats["sum"] / mob_stats["count"]
        mob_stats = mob_stats.sort_index()
        max_mob = int(mob_stats.index.max()) if len(mob_stats) > 0 else 0
        series = []
        for m in range(max_mob + 1):
            if m in mob_stats.index:
                series.append(float(mob_stats.loc[m, "pooled_arpu"]))
            else:
                series.append(series[-1] if series else 0.0)
        mob_arpu[str(seg_val)] = series

    return mob_arpu


def compute_ltv(
    gp_per_logo: dict,
    arpc_data: dict,
    retention_curves: dict,
    schema: dict,
    df: pd.DataFrame = None,
    id_col: str = None,
    time_col: str = None,
    seg_col: str = None,
    revenue_denominator_override: str = None,
) -> dict:
    """
    Compute finite-horizon LTV using Kaplan-Meier survival curves.

    Uses pooled active-logo ARPU by MOB (calendar month buckets).

    Outputs per segment:
      ltv_36, ltv_60       — finite-horizon LTV at 36 and 60 months
      ltv_empirical_observed — Σ S_empirical(m) × ARPU_active(m) over observed MOBs only
      months_observed       — number of MOBs in the observed survival curve
      ltv_arpu_basis        — "pooled_active_logo_monthly"
      month_diff_method     — "calendar_period_bucket"
      arpu_extension_method — always "hold_last_observed"
    """
    has_gp = bool(schema.get("profit"))
    results = OrderedDict()

    # Pre-compute per-MOB pooled ARPU if df is available
    mob_arpu = {}
    if df is not None and id_col and time_col and seg_col:
        rev_cols = [c for c in schema.get("revenue", []) if c in df.columns]
        gp_col = schema["profit"][0] if schema.get("profit") and schema["profit"][0] in df.columns else None
        arpu_df = df
        arpu_col = gp_col if has_gp else None

        if not has_gp and rev_cols:
            denom_info = resolve_revenue_denominator(rev_cols, revenue_denominator_override)
            if denom_info["status"] == "single_column":
                arpu_col = denom_info["denominator_column"]
            elif denom_info["status"] == "summed_components":
                arpu_df = df.copy()
                arpu_df["_resolved_revenue"] = arpu_df[rev_cols].sum(axis=1)
                arpu_col = "_resolved_revenue"

        if arpu_col:
            mob_arpu = _build_pooled_arpu_by_mob(arpu_df, id_col, time_col, seg_col, arpu_col)

    for seg in sorted(set(list(gp_per_logo.keys()) + list(arpc_data.keys()))):
        row = OrderedDict()
        arpc_info = arpc_data.get(seg, {})

        # Get survival curve and fitted curve from retention_curves
        curve_info = retention_curves.get(seg, {})
        survival_curve_data = curve_info.get("survival_curve", [])
        fitted_curve = curve_info.get("fitted_curve")

        # Empirical survival rates
        empirical_survival = [s["survival_rate"] for s in survival_curve_data]
        months_observed = len(empirical_survival)

        # ARPU series for this segment — use pooled basis
        arpu_series = mob_arpu.get(seg, [])
        if not arpu_series:
            # Fallback: use pooled computational basis as flat series,
            # then descriptive median if pooled not available
            if has_gp:
                flat_arpu = (
                    arpc_info.get("monthly_gp_per_active_logo_pooled")
                    or arpc_info.get("monthly_gp_arpc_median")
                    or 0.0
                )
            else:
                flat_arpu = (
                    arpc_info.get("monthly_revenue_per_active_logo_pooled")
                    or arpc_info.get("monthly_rev_arpc_median")
                    or 0.0
                )
            arpu_series = [flat_arpu] * max(months_observed, 1)

        # ltv_empirical_observed = Σ S_empirical(m) × ARPU_active(m) over observed MOBs only
        ltv_empirical_observed = 0.0
        for m, s_val in enumerate(empirical_survival):
            arpu_m = arpu_series[m] if m < len(arpu_series) else (arpu_series[-1] if arpu_series else 0.0)
            ltv_empirical_observed += s_val * arpu_m

        # For finite-horizon LTV, use fitted curve where available (extrapolates beyond observed)
        survival_for_ltv = fitted_curve if fitted_curve else empirical_survival

        ltv_36 = _compute_ltv_horizon(survival_for_ltv, arpu_series, 36)
        ltv_60 = _compute_ltv_horizon(survival_for_ltv, arpu_series, 60)

        if has_gp:
            ltv_basis = "GP"
        else:
            ltv_basis = "Revenue (GP margin must be applied from seller model)"

        row["ltv_36"] = round(ltv_36, 2) if ltv_36 else None
        row["ltv_60"] = round(ltv_60, 2) if ltv_60 else None
        row["ltv_empirical_observed"] = round(ltv_empirical_observed, 2)
        row["months_observed"] = months_observed
        row["ltv_arpu_basis"] = "pooled_active_logo_monthly"
        row["month_diff_method"] = "calendar_period_bucket"
        row["arpu_extension_method"] = "hold_last_observed"
        row["ltv_basis"] = ltv_basis

        # Keep empirical_ltv alias for backward compat with downstream gate checks
        row["empirical_ltv"] = row["ltv_empirical_observed"]

        results[str(seg)] = row

    return results


# ---------------------------------------------------------------------------
# Step 4d/4e: CAC and payback
# ---------------------------------------------------------------------------

def compute_cac_metrics(
    ltv_data: dict,
    arpc_data: dict,
    cac_data: dict = None,
    schema: dict = None,
) -> dict:
    """
    Compute LTV/CAC and payback months if CAC data is available.

    Payback uses pooled monthly GP basis (not descriptive medians).
    CAC basis: fully-loaded preferred; direct-only is explicit degraded mode.
    """
    has_gp = bool(schema.get("profit")) if schema is not None else True

    results = OrderedDict()
    for seg in ltv_data:
        row = OrderedDict()
        ltv_info = ltv_data[seg]
        arpc_info = arpc_data.get(seg, {})

        # Use empirical LTV as primary (most conservative)
        primary_ltv = ltv_info.get("empirical_ltv") or ltv_info.get("ltv_36")

        if cac_data and seg in cac_data:
            cac = cac_data[seg]
            row["cac_direct"] = cac.get("direct")
            row["cac_fully_loaded"] = cac.get("fully_loaded")

            # Determine CAC basis
            if cac.get("fully_loaded"):
                cac_val = cac["fully_loaded"]
                row["cac_basis_used"] = "fully_loaded"
            elif cac.get("direct"):
                cac_val = cac["direct"]
                row["cac_basis_used"] = "direct"
            else:
                cac_val = None
                row["cac_basis_used"] = None

            # LTV/CAC
            if primary_ltv and cac_val and cac_val > 0:
                row["ltv_cac_ratio"] = round(primary_ltv / cac_val, 2)
                if row["cac_basis_used"] == "fully_loaded":
                    row["ltv_cac_status"] = "computed"
                else:
                    row["ltv_cac_status"] = "computed_degraded_direct_cac_only"
                row["ltv_basis_used"] = "empirical_ltv"
            else:
                row["ltv_cac_ratio"] = None
                row["ltv_cac_status"] = "not_computable_no_cac" if not cac_val else "not_computable_no_ltv"
                row["ltv_basis_used"] = None

            # Payback months — must use pooled GP basis, not descriptive median.
            # Revenue-only cubes fail closed here because payback is a GP-basis metric.
            monthly_gp = arpc_info.get("monthly_gp_per_active_logo_pooled") if has_gp else None

            if monthly_gp and monthly_gp > 0 and cac_val:
                row["payback_months"] = round(cac_val / monthly_gp, 1)
                row["payback_gp_basis"] = "monthly_gp_per_active_logo_pooled"
                if row["cac_basis_used"] == "fully_loaded":
                    row["payback_status"] = "computed"
                else:
                    row["payback_status"] = "computed_degraded_direct_cac_only"
            elif not monthly_gp or monthly_gp <= 0:
                row["payback_months"] = None
                row["payback_gp_basis"] = None
                row["payback_status"] = "not_computable_no_gp_basis"
            else:
                row["payback_months"] = None
                row["payback_gp_basis"] = None
                row["payback_status"] = "not_computable_no_cac"
        else:
            row["cac_source"] = "Not in cube — source from seller model S&M"
            row["cac_basis_used"] = None
            row["payback_months"] = None
            row["payback_status"] = "not_computable_no_cac"
            row["payback_gp_basis"] = None
            row["ltv_cac_ratio"] = None
            row["ltv_cac_status"] = "not_computable_no_cac"
            row["ltv_basis_used"] = None

        row["primary_ltv"] = primary_ltv
        results[str(seg)] = row

    return results


# ---------------------------------------------------------------------------
# Master pipeline
# ---------------------------------------------------------------------------

def run_unit_economics(
    filepath: str,
    schema: dict,
    profile: dict,
    retention_curves: dict,
    cac_data: dict = None,
    revenue_denominator_override: str = None,
) -> dict:
    """Run the full Step 4 unit economics pipeline."""
    report = OrderedDict()

    print(f"Loading {filepath}...")
    df = load_cube(filepath)
    print(f"  {len(df):,} rows × {len(df.columns)} columns")

    id_col = schema["identifier"][0] if schema.get("identifier") else None
    seg_cols = schema.get("segment", [])
    status_cols = schema.get("status", [])
    time_cols = schema.get("temporal", [])
    gp_col = schema["profit"][0] if schema.get("profit") else None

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
    elif seg_col is None:
        df["_ALL"] = "All"
        seg_col = "_ALL"

    # Step 4a: GP per logo
    if gp_col and gp_col in df.columns:
        print("\nStep 4a: Computing GP per logo...")
        gp_data = compute_gp_per_logo(
            df, id_col, seg_col, gp_col, time_col, status_col,
        )
        report["gp_per_logo"] = gp_data
        for seg, info in gp_data.items():
            print(f"  {seg}: LTM GP median=${info['ltm_gp_median']:,.0f}, "
                  f"mean=${info['ltm_gp_mean']:,.0f}")
    else:
        report["gp_per_logo"] = {"status": "no_profit_column"}
        gp_data = {}
        print("\n  No profit column — GP per logo skipped (revenue-based LTV only)")

    # Step 4b: ARPC and margin
    print("\nStep 4b: Computing ARPC and margin...")
    arpc_data = compute_arpc(
        df, id_col, seg_col, schema, time_col, status_col,
        revenue_denominator_override=revenue_denominator_override,
    )
    report["arpc"] = arpc_data
    for seg, info in arpc_data.items():
        denom_status = info.get("revenue_denominator_status", "")
        pooled_gp = info.get("monthly_gp_per_active_logo_pooled")
        if "monthly_gp_arpc_median" in info:
            margin_str = f", margin={info.get('gp_margin', 'N/A')} ({denom_status})"
            pooled_str = f", pooled GP=${pooled_gp:,.0f}" if pooled_gp else ""
            print(f"  {seg}: GP ARPC median=${info['monthly_gp_arpc_median']:,.0f}{pooled_str}{margin_str}")
        elif "monthly_rev_arpc_median" in info:
            print(f"  {seg}: Rev ARPC median=${info['monthly_rev_arpc_median']:,.0f} "
                  f"(GP margin must be sourced from seller model, {denom_status})")
        if denom_status == "ambiguous_requires_override":
            print(f"  Warning: {seg}: Revenue denominator ambiguous — GP margin not computed. "
                  "Pass --revenue-denominator <column> to resolve.")

    # Step 4c: Finite-horizon LTV
    print("\nStep 4c: Computing finite-horizon LTV...")
    ltv_data = compute_ltv(
        gp_data, arpc_data, retention_curves, schema,
        df=df, id_col=id_col, time_col=time_col, seg_col=seg_col,
        revenue_denominator_override=revenue_denominator_override,
    )
    report["ltv"] = ltv_data
    for seg, info in ltv_data.items():
        ltv36 = info.get("ltv_36")
        ltv60 = info.get("ltv_60")
        emp_obs = info.get("ltv_empirical_observed")
        mobs = info.get("months_observed", 0)
        ltv36_str = f"${ltv36:,.0f}" if ltv36 else "N/A"
        ltv60_str = f"${ltv60:,.0f}" if ltv60 else "N/A"
        emp_str = f"${emp_obs:,.0f}" if emp_obs else "N/A"
        print(f"  {seg}: LTV-36={ltv36_str}, LTV-60={ltv60_str}, "
              f"Empirical-obs={emp_str} ({mobs} MOBs, basis=pooled)")

    # Step 4d/4e: CAC and payback
    print("\nStep 4d/4e: CAC and payback...")
    cac_metrics = compute_cac_metrics(ltv_data, arpc_data, cac_data, schema)
    report["cac_metrics"] = cac_metrics
    for seg, info in cac_metrics.items():
        if info.get("payback_months") is not None:
            print(f"  {seg}: LTV/CAC={info.get('ltv_cac_ratio')}, "
                  f"payback={info['payback_months']} months "
                  f"(CAC basis={info.get('cac_basis_used')}, "
                  f"status={info.get('payback_status')})")
        elif "cac_source" in info:
            print(f"  {seg}: {info['cac_source']}")
        else:
            print(f"  {seg}: payback={info.get('payback_status')}")

    # Gate evaluation
    print("\nStep 4 Gate evaluation...")
    gates = OrderedDict()
    gates["gp_per_logo_computed"] = bool(gp_data) or not schema.get("profit")
    gates["arpc_computed"] = bool(arpc_data)
    gates["ltv_computed"] = any(
        info.get("ltv_36") or info.get("ltv_empirical_observed")
        for info in ltv_data.values()
    )
    gates["ltv_empirical_documented"] = all(
        "ltv_empirical_observed" in info
        for info in ltv_data.values()
    )

    has_cac = cac_data is not None
    gates["cac_computed_or_noted"] = (
        has_cac
        or any("cac_source" in info for info in cac_metrics.values())
    )

    gates["ALL_GATES_PASS"] = all(v for k, v in gates.items() if k != "ALL_GATES_PASS")

    for gate, status in gates.items():
        if gate == "ALL_GATES_PASS":
            marker = "pass ALL PASS" if status else "fail GATES FAILED"
        else:
            marker = "pass" if status else "fail"
        print(f"  {marker} {gate}")

    report["gates"] = gates
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Phase 0.5 Step 4: Unit Economics Derivation",
    )
    parser.add_argument("filepath", help="Path to cube file")
    parser.add_argument("--schema", required=True, help="Path to schema.json")
    parser.add_argument("--profile", required=True, help="Path to cube_profile.json")
    parser.add_argument("--retention", required=True, help="Path to retention_curves.json")
    parser.add_argument("--cac", default=None, help="Path to CAC data JSON (optional)")
    parser.add_argument(
        "--revenue-denominator", default=None,
        help="Override revenue denominator column name (resolves ambiguous_requires_override)",
    )
    parser.add_argument("--output-dir", default=".", help="Directory for output files")

    args = parser.parse_args()

    with open(args.schema) as f:
        schema = json.load(f)
    with open(args.profile) as f:
        profile = json.load(f)
    with open(args.retention) as f:
        retention_curves = json.load(f)

    cac_data = None
    if args.cac:
        with open(args.cac) as f:
            cac_data = json.load(f)

    report = run_unit_economics(
        args.filepath, schema, profile, retention_curves, cac_data,
        revenue_denominator_override=args.revenue_denominator,
    )

    os.makedirs(args.output_dir, exist_ok=True)

    report_path = os.path.join(args.output_dir, "unit_econ_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nUnit economics report saved: {report_path}")

    # Compact summary
    summary = OrderedDict()
    for seg in report.get("ltv", {}):
        summary[seg] = {
            "ltv_36": report["ltv"][seg].get("ltv_36"),
            "ltv_60": report["ltv"][seg].get("ltv_60"),
            "ltv_empirical_observed": report["ltv"][seg].get("ltv_empirical_observed"),
            "months_observed": report["ltv"][seg].get("months_observed"),
            "ltv_arpu_basis": report["ltv"][seg].get("ltv_arpu_basis"),
            "month_diff_method": report["ltv"][seg].get("month_diff_method"),
            "arpu_extension_method": report["ltv"][seg].get("arpu_extension_method"),
        }
    summary_path = os.path.join(args.output_dir, "unit_econ_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Unit economics summary saved: {summary_path}")


if __name__ == "__main__":
    main()
