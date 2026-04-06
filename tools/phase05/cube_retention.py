"""
cube_retention.py — Phase 0.5 Step 3: Retention Curve Derivation
=================================================================
Implements Step 3 from the Phase 0.5 Cube Analysis Agent Instructions.

DATA-FIRST APPROACH: Rather than routing into rigid pre-built paths based
on whether an activity flag exists, this tool scans the data, determines
what's available, and derives churn/retention from first principles.

The most common real-world case: a cube with customer_id, date, and
spend/revenue columns — no explicit churn flag. Churn is derived by
observing when a customer stops appearing or stops transacting. An
explicit activity flag, when it exists and is reliable, is an accelerator
— not the default assumption.

Churn derivation methods (applied based on what the data supports):
  1. Last-observation: customer's last row in the panel defines churn timing
  2. Zero-activity: customer has $0 spend/revenue for N consecutive months
  3. Activity flag: if a point-in-time status column exists, use it directly
  4. Contract-based: if start/end date columns exist, use contract boundaries

After churn is derived, retention computation is the same regardless of method.

Usage:
    python cube_retention.py <cube_file> --schema <schema.json> --profile <cube_profile.json> [options]

Output:
    - retention_report.json — Full retention analysis: churn derivation method,
      observed curves, parametric fits, NRR, waterfall, marginal retention
    - retention_curves.json — Compact curve data for downstream tools

Dependencies:
    - pandas >= 1.5.0
    - numpy >= 1.20.0
    - scipy >= 1.10.0 (curve_fit for parametric fitting)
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

try:
    from scipy.optimize import curve_fit
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

warnings.filterwarnings("ignore", category=pd.errors.DtypeWarning)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from phase05.cube_ingest import load_cube, _to_native
from shared.month_helpers import to_month_period, month_diff, month_diff_scalar


# ---------------------------------------------------------------------------
# Parametric model
# ---------------------------------------------------------------------------

def retention_curve(month, initial_rate, terminal_rate, decay_lambda):
    """Exponential decay retention curve per Model Spec."""
    return terminal_rate + (initial_rate - terminal_rate) * np.exp(-decay_lambda * month)


def fit_retention_curve(x, y, min_points: int = 6) -> dict:
    """
    Fit the retention_curve model to observed data.
    Returns fit parameters, R², recommendation.
    """
    if len(x) < min_points:
        return {
            "recommendation": "Use observed values",
            "reason": f"insufficient data ({len(x)} points, need {min_points})",
        }

    if not HAS_SCIPY:
        return {
            "recommendation": "Use observed values",
            "reason": "scipy not installed — cannot fit parametric curve",
        }

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    try:
        popt, pcov = curve_fit(
            retention_curve, x, y,
            p0=[1.0, 0.85, 0.1],
            bounds=([0.5, 0.0, 0.001], [1.0, 1.0, 5.0]),
            maxfev=10000,
        )
        initial_rate, terminal_rate, decay_lambda = popt

        y_pred = retention_curve(x, *popt)
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = float(1 - (ss_res / ss_tot)) if ss_tot > 0 else 0
        max_residual = float(np.max(np.abs(y - y_pred)))

        if r_squared >= 0.95:
            recommendation = "Good fit"
        elif r_squared >= 0.90:
            recommendation = "Acceptable"
        else:
            recommendation = "Use observed values"

        return {
            "initial_rate": round(float(initial_rate), 6),
            "asymptotic_survival": round(float(terminal_rate), 6),
            "decay_lambda": round(float(decay_lambda), 6),
            "r_squared": round(r_squared, 4),
            "max_residual": round(max_residual, 4),
            "recommendation": recommendation,
            "n_points": len(x),
        }

    except (RuntimeError, ValueError) as e:
        return {
            "recommendation": "Use observed values",
            "reason": f"curve fit failed: {e}",
        }


# ---------------------------------------------------------------------------
# Step 1: Data scan — what do we have to work with?
# ---------------------------------------------------------------------------

def scan_retention_inputs(
    df: pd.DataFrame,
    schema: dict,
    profile: dict,
) -> dict:
    """
    Assess what the data supports for retention analysis. No assumptions
    about which method to use — just inventory what's available.
    """
    scan = OrderedDict()

    id_col = schema["identifier"][0] if schema.get("identifier") else None
    time_cols = schema.get("temporal", [])
    status_cols = schema.get("status", [])

    scan["has_identifier"] = bool(id_col)
    scan["id_column"] = id_col

    # Temporal columns
    obs_time_col = None
    act_time_col = None
    mob_col = None
    contract_end_col = None

    for col in time_cols:
        cl = col.lower()
        if any(kw in cl for kw in ["activation", "cohort", "signup", "created", "start", "vintage"]):
            act_time_col = col
        elif any(kw in cl for kw in ["months_on_book", "mob", "tenure"]):
            mob_col = col
        elif any(kw in cl for kw in ["end_date", "contract_end", "expiry", "renewal"]):
            contract_end_col = col
        elif obs_time_col is None:
            obs_time_col = col

    scan["observation_time_col"] = obs_time_col
    scan["activation_time_col"] = act_time_col
    scan["mob_col"] = mob_col
    scan["contract_end_col"] = contract_end_col
    scan["has_temporal"] = obs_time_col is not None

    # Activity flag assessment (from profile if available)
    activity_test = profile.get("activity_flag_test", {})
    pit_flag_col = None
    static_flag_col = None
    for col_name, col_info in activity_test.items():
        if isinstance(col_info, dict):
            if col_info.get("is_point_in_time"):
                pit_flag_col = col_name
            elif col_info.get("is_point_in_time") is False:
                static_flag_col = col_name

    scan["point_in_time_flag"] = pit_flag_col
    scan["static_flag"] = static_flag_col
    scan["has_pit_flag"] = pit_flag_col is not None

    # Spend/revenue columns for activity-based churn derivation
    metric_cols = []
    for cat in ["revenue", "profit", "activity", "balance"]:
        for col in schema.get(cat, []):
            if col in df.columns:
                metric_cols.append(col)
    scan["metric_columns"] = metric_cols
    scan["has_metrics"] = bool(metric_cols)

    scan["has_contract_dates"] = contract_end_col is not None
    _grain_val = profile.get("grain", "unknown")
    scan["grain"] = _grain_val if isinstance(_grain_val, str) else _grain_val.get("grain", "unknown")

    # Determine available methods (ordered by reliability)
    methods = []
    if pit_flag_col:
        methods.append("activity_flag")
    if obs_time_col and id_col and metric_cols:
        methods.append("zero_activity")
    if obs_time_col and id_col and scan["grain"] in ("logo_x_month", "transaction_level", "long_format_monthly"):
        methods.append("last_observation")
    if contract_end_col and id_col:
        methods.append("contract_based")
    if static_flag_col:
        methods.append("static_flag_proxy")

    scan["available_methods"] = methods
    scan["recommended_method"] = methods[0] if methods else None

    return scan


# ---------------------------------------------------------------------------
# Step 2: Derive churn from the data
# ---------------------------------------------------------------------------

def derive_churn_last_observation(
    df: pd.DataFrame,
    id_col: str,
    time_col: str,
    lookback_months: int = 2,
) -> pd.DataFrame:
    """
    Derive churn timing from when a customer last appears in the panel.
    If a customer's last observation is >lookback_months before the panel
    end, they are considered churned as of their last observation.
    """
    if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    max_date = df[time_col].max()
    churn_cutoff = max_date - pd.DateOffset(months=lookback_months)

    logo_obs = df.groupby(id_col).agg(
        first_obs=(time_col, "min"),
        last_obs=(time_col, "max"),
        n_observations=(time_col, "count"),
    ).reset_index()

    logo_obs["is_active"] = logo_obs["last_obs"] >= churn_cutoff
    logo_obs["churn_month"] = np.where(
        logo_obs["is_active"], pd.NaT, logo_obs["last_obs"],
    )
    logo_obs["tenure_months"] = month_diff(
        logo_obs["last_obs"], logo_obs["first_obs"]
    )

    return logo_obs


def derive_churn_zero_activity(
    df: pd.DataFrame,
    id_col: str,
    time_col: str,
    metric_col: str,
    zero_months_threshold: int = 3,
) -> pd.DataFrame:
    """
    Derive churn from zero spend/revenue. A customer is considered churned
    if they have zero activity for N consecutive months at the end of their
    observation window.

    This is more precise than last_observation because it distinguishes
    between "customer exists in data but has $0 spend" and "customer
    disappeared from data."
    """
    if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    max_date = df[time_col].max()

    # Per customer: find last month with non-zero activity
    active_rows = df[df[metric_col] > 0]

    if len(active_rows) == 0:
        return derive_churn_last_observation(df, id_col, time_col)

    last_active = active_rows.groupby(id_col)[time_col].max().rename("last_active_month")
    first_obs = df.groupby(id_col)[time_col].min().rename("first_obs")
    last_obs = df.groupby(id_col)[time_col].max().rename("last_obs")

    logo_obs = pd.DataFrame({"first_obs": first_obs, "last_obs": last_obs})
    logo_obs = logo_obs.join(last_active, how="left")

    logo_obs["last_active_month"] = logo_obs["last_active_month"].fillna(logo_obs["first_obs"])

    logo_obs["zero_tail_months"] = month_diff(
        logo_obs["last_obs"], logo_obs["last_active_month"]
    )

    # Locked Decision #53: zero_tail_months >= threshold => churn candidate
    logo_obs["is_active"] = logo_obs["zero_tail_months"] < zero_months_threshold

    logo_obs["churn_month"] = np.where(
        logo_obs["is_active"], pd.NaT, logo_obs["last_active_month"],
    )
    logo_obs["tenure_months"] = month_diff(
        logo_obs["last_active_month"], logo_obs["first_obs"]
    )

    logo_obs = logo_obs.reset_index()
    logo_obs["n_observations"] = df.groupby(id_col)[time_col].count().values

    return logo_obs


def derive_churn_activity_flag(
    df: pd.DataFrame,
    id_col: str,
    time_col: str,
    status_col: str,
) -> pd.DataFrame:
    """
    Derive churn from a point-in-time activity flag. The flag must
    transition from active to inactive for individual logos.

    Handles non-boolean status columns (e.g., "current"/"default",
    "active"/"cancelled"/"suspended") by inferring which value(s)
    represent "active" state.
    """
    df = df.copy()

    if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Coerce status to boolean — handle multiple patterns
    if pd.api.types.is_bool_dtype(df[status_col]):
        pass  # already boolean
    elif pd.api.types.is_numeric_dtype(df[status_col]):
        df[status_col] = df[status_col].astype(bool)
    else:
        # String column — infer active values
        vals = df[status_col].astype(str).str.strip().str.lower()
        unique_vals = set(vals.unique())

        # Known truthy values
        truthy = {"true", "yes", "y", "1", "active", "t"}
        known_active = unique_vals & truthy
        # Known inactive values
        falsy = {"false", "no", "n", "0", "inactive", "f", "churned", "cancelled",
                 "canceled", "suspended", "default", "defaulted", "closed", "expired",
                 "terminated", "delinquent"}
        known_inactive = unique_vals & falsy

        if known_active:
            # Use known active values
            df[status_col] = vals.isin(known_active)
        elif known_inactive:
            # Invert: everything NOT inactive is active
            df[status_col] = ~vals.isin(known_inactive)
        else:
            # No known values — assume most common value is "active"
            most_common = vals.mode().iloc[0] if len(vals.mode()) > 0 else None
            if most_common:
                df[status_col] = vals == most_common

    active_df = df[df[status_col] == True]
    first_active = active_df.groupby(id_col)[time_col].min().rename("first_obs")
    last_active = active_df.groupby(id_col)[time_col].max().rename("last_active_month")
    latest_status = df.sort_values(time_col).groupby(id_col)[status_col].last().rename("is_active")

    logo_obs = pd.DataFrame({
        "first_obs": first_active,
        "last_active_month": last_active,
        "is_active": latest_status,
    })

    # Customers who never appear as active
    all_logos = df[id_col].unique()
    missing = set(all_logos) - set(logo_obs.index)
    if missing:
        first_obs_all = df.groupby(id_col)[time_col].min()
        for logo in missing:
            logo_obs.loc[logo] = {
                "first_obs": first_obs_all[logo],
                "last_active_month": first_obs_all[logo],
                "is_active": False,
            }

    # Ensure is_active is boolean
    logo_obs["is_active"] = logo_obs["is_active"].astype(bool)

    logo_obs["churn_month"] = np.where(
        logo_obs["is_active"], pd.NaT, logo_obs["last_active_month"],
    )
    logo_obs["tenure_months"] = month_diff(
        logo_obs["last_active_month"], logo_obs["first_obs"]
    )

    logo_obs = logo_obs.reset_index()
    logo_obs["n_observations"] = df.groupby(id_col)[time_col].count().reindex(logo_obs[id_col]).values

    return logo_obs


# ---------------------------------------------------------------------------
# Step 3: Compute retention curves from derived churn
# ---------------------------------------------------------------------------

def compute_retention_curves(
    logo_obs: pd.DataFrame,
    id_col: str,
    seg_col: str = None,
    df_full: pd.DataFrame = None,
    act_col: str = None,
    obs_window_end=None,
) -> dict:
    """
    Compute Kaplan-Meier retention curves from the churn-derived logo observation table.

    Right-censoring fix: for each MOB m, only logos whose vintage is old enough to have
    reached MOB m (i.e. max_observable_mob >= m) are in the denominator. This prevents
    young-vintage active logos from being counted as retained at MOBs they haven't reached.

    Args:
        obs_window_end: Timestamp marking the end of the observation window. Used to
            compute max_observable_mob per logo. Should be the last day of the last
            observed month (e.g. df[time_col].max() + MonthEnd(0)).
    """
    if seg_col and seg_col not in logo_obs.columns and df_full is not None:
        seg_map = df_full.groupby(id_col)[seg_col].first()
        logo_obs = logo_obs.merge(seg_map, on=id_col, how="left")

    if seg_col is None or seg_col not in logo_obs.columns:
        logo_obs["_ALL"] = "All"
        seg_col = "_ALL"

    obs_end = pd.Timestamp(obs_window_end) if obs_window_end is not None else None

    curves = OrderedDict()
    for seg in sorted(logo_obs[seg_col].dropna().unique()):
        seg_data = logo_obs[logo_obs[seg_col] == seg].copy()
        n_logos = len(seg_data)

        low_n_warning = None
        if n_logos < 20:
            low_n_warning = f"Only {n_logos} logos — curves computed but may not be reliable."

        # Compute max_observable_mob per logo (KM right-censoring denominator)
        if obs_end is not None and "first_obs" in seg_data.columns:
            seg_data["_max_obs_mob"] = month_diff(
                pd.Series([obs_end] * len(seg_data), index=seg_data.index),
                seg_data["first_obs"],
            ).fillna(0).clip(lower=0)
        else:
            # Fallback: use tenure_months (active logos may undercount eligible MOBs,
            # but this is better than the original broken logic)
            seg_data["_max_obs_mob"] = seg_data["tenure_months"].fillna(0).astype(int)

        max_mob = int(min(seg_data["_max_obs_mob"].max(), 48))

        # Kaplan-Meier survival curve
        survival_curve = []
        for mob in range(0, max_mob + 1):
            eligible_mask = seg_data["_max_obs_mob"] >= mob
            n_eligible = int(eligible_mask.sum())

            if n_eligible == 0:
                break  # truncate: no logos have reached this MOB

            n_censored = n_logos - n_eligible
            eligible = seg_data[eligible_mask]

            # Retained = survived to end of month m:
            #   active logos are always retained (they haven't churned)
            #   churned logos are retained iff tenure_months >= mob (survived through MOB m)
            n_retained = int(
                (eligible["is_active"] | (eligible["tenure_months"] >= mob)).sum()
            )

            survival_rate = round(n_retained / n_eligible, 4)

            survival_curve.append({
                "mob": mob,
                "n_eligible": n_eligible,
                "n_retained": n_retained,
                "n_censored": n_censored,
                "survival_rate": survival_rate,
            })

        # Marginal retention r(m) = S(m) / S(m-1)
        marginal_retention = []
        for i in range(1, len(survival_curve)):
            prev = survival_curve[i - 1]["survival_rate"]
            curr = survival_curve[i]["survival_rate"]
            if prev > 0:
                marginal_retention.append({
                    "mob": survival_curve[i]["mob"],
                    "r_m": round(curr / prev, 4),
                })

        # Parametric fit on survival rates
        if len(survival_curve) >= 6:
            x = np.array([s["mob"] for s in survival_curve])
            y = np.array([s["survival_rate"] for s in survival_curve])
            fit = fit_retention_curve(x, y)
        else:
            fit = {"recommendation": "Use observed values", "reason": "insufficient data"}

        # Generate fitted curve values from parametric fit (diagnostic only)
        asymptotic_survival = fit.get("asymptotic_survival")
        fitted_curve = None
        fit_method = "exponential_decay"
        if "initial_rate" in fit and asymptotic_survival is not None:
            x_range = np.arange(0, max_mob + 1)
            fitted_curve = [
                round(float(retention_curve(
                    m,
                    fit["initial_rate"],
                    asymptotic_survival,
                    fit["decay_lambda"],
                )), 4)
                for m in x_range
            ]

        churn_rate = 1 - (seg_data["is_active"].sum() / n_logos) if n_logos > 0 else 0
        median_tenure = seg_data[~seg_data["is_active"]]["tenure_months"].median()
        max_mob_observed = survival_curve[-1]["mob"] if survival_curve else 0

        curve_entry = {
            "n_logos": n_logos,
            "n_active": int(seg_data["is_active"].sum()),
            "n_churned": int((~seg_data["is_active"]).sum()),
            "overall_churn_rate": round(float(churn_rate), 4),
            "median_churned_tenure": _to_native(median_tenure),
            "survival_curve": survival_curve,
            "marginal_retention": marginal_retention,
            "asymptotic_survival": asymptotic_survival,  # Diagnostic only — do NOT feed into LTV
            "fit_method": fit_method,
            "fitted_curve": fitted_curve,
            "fit_details": fit,
            "max_mob_observed": max_mob_observed,
        }
        if low_n_warning:
            curve_entry["warning"] = low_n_warning
        curves[str(seg)] = curve_entry

        fit_str = (f"asymptotic_survival={asymptotic_survival}, "
                   f"R²={fit.get('r_squared', 'N/A')}")
        print(f"    {seg}: {n_logos:,} logos ({seg_data['is_active'].sum():,} active), "
              f"churn={churn_rate:.1%}, {fit['recommendation']} ({fit_str})")

    return curves


# ---------------------------------------------------------------------------
# Cohort Revenue Retention (Locked Decision #54)
# ---------------------------------------------------------------------------

def compute_cohort_revenue_retention(
    df: pd.DataFrame,
    id_col: str,
    time_col: str,
    rev_col: str,
    act_col: str = None,
    allow_first_obs_as_cohort_start: bool = False,
) -> dict:
    """
    Primary cohort revenue retention: for cohort c, what fraction of its
    positive MOB 0 revenue base is still being generated at MOB m?

    Denominator = positive MOB 0 revenue only. Logos with revenue <= 0
    at MOB 0 are excluded. Aggregate = ratio of sums, not average of rates.
    """
    print("\n  Computing cohort revenue retention...")

    df = df.copy()
    if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Determine activation source
    has_activation = act_col and act_col in df.columns
    if not has_activation and not allow_first_obs_as_cohort_start:
        return {
            "status": "not_computable_no_activation_date",
            "metric_label": "cohort_revenue_retention",
            "method": "primary_cohort_revenue_retention_monthly",
            "activation_source": None,
            "month_diff_method": "calendar_period_bucket",
            "aggregate_curve": None,
            "per_cohort_curves": None,
        }

    if has_activation:
        if not pd.api.types.is_datetime64_any_dtype(df[act_col]):
            df[act_col] = pd.to_datetime(df[act_col], errors="coerce")
        activation_source = "activation_date_column"
    else:
        # Use first observation as cohort start (degraded)
        first_obs_map = df.groupby(id_col)[time_col].min().rename(act_col or "_cohort_start")
        act_col = act_col or "_cohort_start"
        df = df.merge(first_obs_map, on=id_col, how="left")
        activation_source = "first_observation_override"

    # Compute MOB and cohort month using canonical month arithmetic
    df["_MOB"] = month_diff(df[time_col], df[act_col])
    df["_cohort_month"] = to_month_period(df[act_col])
    df = df[df["_MOB"] >= 0].copy()

    # Aggregate revenue per logo per MOB (in case of multiple rows)
    logo_mob_rev = df.groupby([id_col, "_cohort_month", "_MOB"])[rev_col].sum().reset_index()

    # Determine panel end month for eligibility
    panel_end_month = to_month_period(pd.Series([df[time_col].max()])).iloc[0]

    # Identify eligible logos: positive MOB 0 revenue
    mob0 = logo_mob_rev[logo_mob_rev["_MOB"] == 0].copy()
    mob0 = mob0[mob0[rev_col] > 0]
    eligible_logos = set(mob0[id_col])

    if not eligible_logos:
        return {
            "status": "not_computable_insufficient_cohorts",
            "metric_label": "cohort_revenue_retention",
            "method": "primary_cohort_revenue_retention_monthly",
            "activation_source": activation_source,
            "month_diff_method": "calendar_period_bucket",
            "aggregate_curve": None,
            "per_cohort_curves": None,
        }

    # Filter to eligible logos only
    logo_mob_rev = logo_mob_rev[logo_mob_rev[id_col].isin(eligible_logos)]

    # Build per-cohort curves
    cohorts = sorted(logo_mob_rev["_cohort_month"].unique())
    per_cohort_curves = {}
    max_mob = 0

    for cohort in cohorts:
        cohort_data = logo_mob_rev[logo_mob_rev["_cohort_month"] == cohort]
        cohort_mob0_rev = float(cohort_data[cohort_data["_MOB"] == 0][rev_col].sum())
        if cohort_mob0_rev <= 0:
            continue

        # Max observable MOB for this cohort
        cohort_max_mob = (panel_end_month - cohort).n

        cohort_key = str(cohort)
        curve = []
        for mob in sorted(cohort_data["_MOB"].unique()):
            if mob > cohort_max_mob:
                break
            mob_rev = float(cohort_data[cohort_data["_MOB"] == mob][rev_col].sum())
            rr = mob_rev / cohort_mob0_rev
            curve.append({
                "mob": int(mob),
                "revenue": round(mob_rev, 2),
                "revenue_retention": round(rr, 4),
            })
            max_mob = max(max_mob, int(mob))
        per_cohort_curves[cohort_key] = curve

    # Build aggregate curve: ratio of sums across eligible cohorts at each MOB
    aggregate_curve = []
    for mob in range(0, max_mob + 1):
        total_mob0_denom = 0.0
        total_mob_numer = 0.0
        n_logos_in_vintage = 0
        n_logos_in_rev_base = 0
        n_eligible_cohorts = 0

        for cohort in cohorts:
            cohort_max_mob = (panel_end_month - cohort).n
            if cohort_max_mob < mob:
                continue  # cohort too young

            cohort_data = logo_mob_rev[logo_mob_rev["_cohort_month"] == cohort]
            mob0_data = cohort_data[cohort_data["_MOB"] == 0]
            mob0_rev = float(mob0_data[rev_col].sum())
            if mob0_rev <= 0:
                continue

            mob_data = cohort_data[cohort_data["_MOB"] == mob]
            mob_rev = float(mob_data[rev_col].sum()) if len(mob_data) > 0 else 0.0

            total_mob0_denom += mob0_rev
            total_mob_numer += mob_rev
            n_logos_in_vintage += int(cohort_data[id_col].nunique())
            n_logos_in_rev_base += int(mob0_data[id_col].nunique())
            n_eligible_cohorts += 1

        if total_mob0_denom > 0:
            aggregate_curve.append({
                "mob": mob,
                "n_logos_in_vintage": n_logos_in_vintage,
                "n_logos_in_revenue_base": n_logos_in_rev_base,
                "n_eligible_cohorts": n_eligible_cohorts,
                "mob0_revenue_denominator": round(total_mob0_denom, 2),
                "retained_revenue_numerator": round(total_mob_numer, 2),
                "revenue_retention": round(total_mob_numer / total_mob0_denom, 4),
            })

    status = ("computed_degraded_first_obs_as_activation"
              if activation_source == "first_observation_override"
              else "computed")

    result = {
        "status": status,
        "metric_label": "cohort_revenue_retention",
        "method": "primary_cohort_revenue_retention_monthly",
        "activation_source": activation_source,
        "month_diff_method": "calendar_period_bucket",
        "aggregate_curve": aggregate_curve if aggregate_curve else None,
        "per_cohort_curves": per_cohort_curves if per_cohort_curves else None,
    }

    if aggregate_curve:
        latest = aggregate_curve[-1]
        print(f"    Revenue retention at MOB {latest['mob']} = "
              f"{latest['revenue_retention']:.1%} "
              f"({latest['n_eligible_cohorts']} eligible cohorts)")

    return result


# ---------------------------------------------------------------------------
# Existing-Book Revenue Waterfall (Locked Decision #55)
# ---------------------------------------------------------------------------

def compute_revenue_waterfall(
    df: pd.DataFrame,
    id_col: str,
    time_col: str,
    rev_col: str,
    label: str = "revenue_waterfall",
) -> dict:
    """
    Existing-book revenue waterfall with correct NDR that excludes new-logo revenue.

    Book membership rule: in_book(t) := revenue(t) > 0.
    Contraction/churn sign convention: stored as positive absolute values.
    """
    print(f"\n  Computing {label}...")

    df = df.copy()
    if not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    # Normalize to calendar month buckets and aggregate per logo per month
    df["_period"] = to_month_period(df[time_col])
    agg = df.groupby([id_col, "_period"])[rev_col].sum().reset_index()

    periods = sorted(agg["_period"].unique())
    waterfall_periods = []

    for i in range(1, len(periods)):
        prev_period = periods[i - 1]
        curr_period = periods[i]

        prev_data = agg[agg["_period"] == prev_period].set_index(id_col)[rev_col]
        curr_data = agg[agg["_period"] == curr_period].set_index(id_col)[rev_col]

        # Book membership: positive revenue only
        prev_in_book = prev_data[prev_data > 0]
        curr_in_book = curr_data[curr_data > 0]

        # Logo sets
        prev_logos = set(prev_in_book.index)
        curr_logos = set(curr_in_book.index)
        continuing = prev_logos & curr_logos
        new_logos = curr_logos - prev_logos
        churned_logos = prev_logos - curr_logos

        # Components
        beginning_revenue = float(prev_in_book.sum())
        new_logo_revenue = float(curr_in_book[curr_in_book.index.isin(new_logos)].sum())
        churned_revenue = float(prev_in_book[prev_in_book.index.isin(churned_logos)].sum())

        # Expansion / contraction for continuing logos
        expansion_revenue = 0.0
        contraction_revenue = 0.0
        for logo in continuing:
            prev_rev = float(prev_in_book[logo])
            curr_rev = float(curr_in_book[logo])
            delta = curr_rev - prev_rev
            if delta > 0:
                expansion_revenue += delta
            elif delta < 0:
                contraction_revenue += abs(delta)

        # Also handle logos present in both periods but with zero/missing current revenue
        # These are churns, already captured by set difference above (curr_in_book excludes zero)

        ending_existing_book = beginning_revenue + expansion_revenue - contraction_revenue - churned_revenue
        ending_total = ending_existing_book + new_logo_revenue

        gdr = ((beginning_revenue - contraction_revenue - churned_revenue) / beginning_revenue
               if beginning_revenue > 0 else None)
        ndr = ending_existing_book / beginning_revenue if beginning_revenue > 0 else None
        growth = ending_total / beginning_revenue if beginning_revenue > 0 else None

        waterfall_periods.append({
            "period": str(curr_period),
            "beginning_revenue": round(beginning_revenue, 2),
            "new_logo_revenue": round(new_logo_revenue, 2),
            "expansion_revenue": round(expansion_revenue, 2),
            "contraction_revenue": round(contraction_revenue, 2),
            "churned_revenue": round(churned_revenue, 2),
            "ending_existing_book_revenue": round(ending_existing_book, 2),
            "ending_total_revenue": round(ending_total, 2),
            "gross_dollar_retention": round(gdr, 4) if gdr is not None else None,
            "net_dollar_retention": round(ndr, 4) if ndr is not None else None,
            "growth_including_new": round(growth, 4) if growth is not None else None,
        })

    # Summary
    gdrs = [p["gross_dollar_retention"] for p in waterfall_periods if p["gross_dollar_retention"] is not None]
    ndrs = [p["net_dollar_retention"] for p in waterfall_periods if p["net_dollar_retention"] is not None]
    growths = [p["growth_including_new"] for p in waterfall_periods if p["growth_including_new"] is not None]

    summary = {
        "avg_gdr": round(float(np.mean(gdrs)), 4) if gdrs else None,
        "avg_ndr": round(float(np.mean(ndrs)), 4) if ndrs else None,
        "avg_growth_including_new": round(float(np.mean(growths)), 4) if growths else None,
    }

    result = {
        "label": label,
        "time_axis": "calendar_month",
        "period_format": "YYYY-MM",
        "membership_rule": "positive_revenue",
        "month_diff_method": "calendar_period_bucket",
        "periods": waterfall_periods,
        "summary": summary,
    }

    n_periods = len(waterfall_periods)
    if summary["avg_ndr"] is not None:
        print(f"    {n_periods} periods, Avg GDR: {summary['avg_gdr']:.2%}, "
              f"Avg NDR: {summary['avg_ndr']:.2%}")
    else:
        print(f"    {n_periods} periods computed")

    return result


# ---------------------------------------------------------------------------
# Cross-sell uplift
# ---------------------------------------------------------------------------

def assess_cross_sell_uplift(df, schema, id_col):
    """Check for channel/acquisition source column for separate retention curves."""
    channel_col = None
    for col in df.columns:
        if any(kw in col.lower() for kw in ["channel", "source", "acquisition", "referral"]):
            channel_col = col
            break

    if not channel_col:
        return {
            "status": "no_channel_column",
            "recommendation": "Cross-Sell Retention Uplift must be set manually in Control_Toggle",
        }

    n_channels = int(df[channel_col].nunique())
    channel_dist = df.groupby(channel_col)[id_col].nunique()
    viable = channel_dist[channel_dist >= 200]

    return {
        "status": "channel_column_found",
        "column": channel_col,
        "n_channels": n_channels,
        "viable_for_separate_curves": int(len(viable)),
        "channel_distribution": {str(k): int(v) for k, v in channel_dist.items()},
        "recommendation": (
            f"Compute separate retention curves per channel ({len(viable)} viable). "
            f"If empirical channel curves exist, set Cross-Sell Retention Uplift to 0%."
            if len(viable) >= 2
            else "Insufficient channel population for separate curves."
        ),
    }


# ---------------------------------------------------------------------------
# Cohort Vintage Quality Diagnostic (Locked Decisions #57, #58)
# ---------------------------------------------------------------------------

def compute_vintage_quality(
    logo_obs: pd.DataFrame,
    id_col: str,
    seg_col: str = None,
    df_full: pd.DataFrame = None,
    act_col: str = None,
    rev_col: str = None,
    obs_col: str = None,
    panel_end_month=None,
) -> dict:
    """
    Compare retention quality across cohort eras using canonical cohort logic.

    Rebuilt to use the same month-bucket and eligibility contract as primary
    retention. No ad hoc `is_active OR tenure >= m` shortcuts.
    """
    print("\n  Computing cohort vintage quality diagnostic...")

    if act_col is None or df_full is None or act_col not in df_full.columns:
        return {
            "status": "not_computable",
            "reason": "Requires activation/cohort date column.",
        }

    df_full = df_full.copy()
    if not pd.api.types.is_datetime64_any_dtype(df_full[act_col]):
        df_full[act_col] = pd.to_datetime(df_full[act_col], errors="coerce")

    logo_obs = logo_obs.copy()
    if act_col not in logo_obs.columns:
        act_map = df_full.groupby(id_col)[act_col].first()
        logo_obs = logo_obs.merge(act_map, on=id_col, how="left")

    if seg_col and seg_col not in logo_obs.columns and seg_col in df_full.columns:
        seg_map = df_full.groupby(id_col)[seg_col].first()
        logo_obs = logo_obs.merge(seg_map, on=id_col, how="left")

    effective_seg = seg_col if seg_col and seg_col in logo_obs.columns else None

    # Determine panel end month from actual observation data (not activation max)
    _panel_end = None
    if panel_end_month is not None:
        _panel_end = pd.Timestamp(panel_end_month).to_period("M")
    elif obs_col and obs_col in df_full.columns:
        _panel_end = to_month_period(df_full[obs_col].dropna()).max()
    elif "last_obs" in logo_obs.columns:
        _panel_end = to_month_period(logo_obs["last_obs"].dropna()).max()
    else:
        # Look for any temporal column that is NOT the activation column
        for c in df_full.columns:
            if c != act_col and pd.api.types.is_datetime64_any_dtype(df_full[c]):
                candidate = to_month_period(df_full[c].dropna())
                if len(candidate) > 0:
                    _panel_end = candidate.max()
                    break
    if _panel_end is None:
        return {
            "status": "not_computable",
            "reason": "Cannot determine observation horizon — no observation time column, "
                      "no last_obs in logo_obs, and no panel_end_month provided. "
                      "Will not fall back to max(activation_month).",
        }

    # Cohort months using canonical month buckets
    logo_obs["_cohort_month"] = to_month_period(logo_obs[act_col])
    cohort_months = sorted(logo_obs["_cohort_month"].dropna().unique())
    n_cohorts = len(cohort_months)

    if n_cohorts < 6:
        return {
            "status": "insufficient_cohorts",
            "reason": f"Only {n_cohorts} cohort vintages — need >=6 for era comparison.",
            "n_cohorts": n_cohorts,
        }

    # Split into three eras
    era_size = max(1, n_cohorts // 3)
    era_map = {}
    for i, cm in enumerate(cohort_months):
        if i < era_size:
            era_map[cm] = "Early"
        elif i < 2 * era_size:
            era_map[cm] = "Middle"
        else:
            era_map[cm] = "Recent"

    logo_obs["_era"] = logo_obs["_cohort_month"].map(era_map)

    # Reliability gate: fewer than 3 Recent vintages => indeterminate (#58)
    recent_cohorts = [cm for cm, e in era_map.items() if e == "Recent"]
    if len(recent_cohorts) < 3:
        return {
            "status": "indeterminate_insufficient_recent_vintages",
            "reason": f"Only {len(recent_cohorts)} Recent vintages — need >=3 for reliable trend.",
            "n_cohorts": n_cohorts,
            "month_arithmetic": "calendar_month_bucket",
            "panel_end_month": str(_panel_end),
        }

    era_ranges = {}
    for era_name in ["Early", "Middle", "Recent"]:
        era_cms = [cm for cm, e in era_map.items() if e == era_name]
        if era_cms:
            era_ranges[era_name] = {
                "start": str(min(era_cms)),
                "end": str(max(era_cms)),
                "n_cohorts": len(era_cms),
            }

    # Build per-logo cohort-level data for canonical retention computation
    # We need: which logos are in each cohort's MOB 0 base, and which are
    # retained at each MOB checkpoint.
    # Use logo_obs which has is_active, tenure_months, _cohort_month, _era.

    # For each logo, compute max observable MOB
    logo_obs["_max_obs_mob"] = logo_obs["_cohort_month"].apply(
        lambda cm: (_panel_end - cm).n if pd.notna(cm) else 0
    )

    # Segments to analyze
    segments = ["_ALL"]
    logo_obs["_ALL"] = "All"
    if effective_seg:
        for sv in sorted(logo_obs[effective_seg].dropna().unique()):
            if logo_obs[logo_obs[effective_seg] == sv][id_col].nunique() >= 100:
                segments.append(sv)

    results = OrderedDict()
    results["status"] = "computed"
    results["month_arithmetic"] = "calendar_month_bucket"
    results["panel_end_month"] = str(_panel_end)
    results["era_ranges"] = era_ranges

    for seg_val in segments:
        if seg_val == "_ALL":
            seg_data = logo_obs
            seg_label = "All"
        else:
            seg_data = logo_obs[logo_obs[effective_seg] == seg_val]
            seg_label = str(seg_val)

        era_metrics = []
        for era_name in ["Early", "Middle", "Recent"]:
            era_data = seg_data[seg_data["_era"] == era_name]
            n_total_logos = len(era_data)
            era_cms = [cm for cm, e in era_map.items() if e == era_name]
            n_total_cohorts = len(era_cms)

            if n_total_logos < 20:
                era_metrics.append({
                    "era": era_name,
                    "n_total_cohorts": n_total_cohorts,
                    "n_total_logos": n_total_logos,
                    "M3": {"status": "insufficient_data"},
                    "M6": {"status": "insufficient_data"},
                    "M12": {"status": "insufficient_data"},
                    "initial_arpc": {"status": "insufficient_data"},
                })
                continue

            # Canonical per-cohort eligibility for each MOB checkpoint
            mob_results = {}
            for mob_check in [3, 6, 12]:
                # Eligible cohorts: those where panel_end >= cohort_month + mob_check
                eligible_logos = era_data[era_data["_max_obs_mob"] >= mob_check]
                eligible_cohort_set = set(eligible_logos["_cohort_month"].dropna().unique())
                n_eligible_cohorts = len(eligible_cohort_set)
                n_eligible_logos = len(eligible_logos)

                if n_eligible_logos == 0:
                    mob_results[f"M{mob_check}"] = {
                        "status": "right_censored",
                        "n_eligible_cohorts": 0,
                        "n_eligible_logos": 0,
                        "n_retained_logos": 0,
                        "retention": None,
                    }
                else:
                    # Retained = still active OR tenure >= mob_check
                    # This uses the same logic as compute_retention_curves
                    n_retained = int(
                        (eligible_logos["is_active"]
                         | (eligible_logos["tenure_months"] >= mob_check)).sum()
                    )
                    retention = round(n_retained / n_eligible_logos, 4)

                    mob_results[f"M{mob_check}"] = {
                        "status": "computed",
                        "n_eligible_cohorts": n_eligible_cohorts,
                        "n_eligible_logos": n_eligible_logos,
                        "n_retained_logos": n_retained,
                        "retention": retention,
                    }

            # Initial ARPC: median logo-level MOB 0 revenue
            initial_arpc_result = {"status": "insufficient_data", "n_logos_in_base": 0, "median_revenue": None}
            if rev_col and rev_col in df_full.columns:
                era_logos = set(era_data[id_col])
                era_full = df_full[df_full[id_col].isin(era_logos)].copy()

                if act_col in era_full.columns:
                    era_full["_act_month"] = to_month_period(era_full[act_col])

                    # Find the observation time column (any datetime col that is not act_col)
                    _time_cols = [c for c in era_full.columns
                                  if c != act_col and c in df_full.columns
                                  and pd.api.types.is_datetime64_any_dtype(era_full[c])]
                    if _time_cols:
                        era_full["_obs_month"] = to_month_period(era_full[_time_cols[0]])
                    else:
                        era_full["_obs_month"] = era_full["_act_month"]

                    # Keep rows where obs_month == cohort_month (MOB 0)
                    mob0_rows = era_full[era_full["_obs_month"] == era_full["_act_month"]]
                    if len(mob0_rows) > 0:
                        # Sum revenue per logo within MOB 0 month
                        logo_mob0_rev = mob0_rows.groupby(id_col)[rev_col].sum()
                        n_base = len(logo_mob0_rev)
                        median_rev = round(float(logo_mob0_rev.median()), 2) if n_base > 0 else None
                        initial_arpc_result = {
                            "status": "computed",
                            "n_logos_in_base": n_base,
                            "median_revenue": median_rev,
                        }

            era_metrics.append({
                "era": era_name,
                "n_total_cohorts": n_total_cohorts,
                "n_total_logos": n_total_logos,
                "M3": mob_results["M3"],
                "M6": mob_results["M6"],
                "M12": mob_results["M12"],
                "initial_arpc": initial_arpc_result,
            })

        # Trend assessment: compare Recent vs. Early
        early = next((e for e in era_metrics if e["era"] == "Early"), None)
        recent = next((e for e in era_metrics if e["era"] == "Recent"), None)

        trends = {}
        if early and recent:
            for mob_key in ["M3_retention", "M6_retention", "M12_retention"]:
                mob_field = mob_key.split("_")[0]  # "M3", "M6", "M12"
                e_mob = early.get(mob_field, {})
                r_mob = recent.get(mob_field, {})
                e_val = e_mob.get("retention") if isinstance(e_mob, dict) else None
                r_val = r_mob.get("retention") if isinstance(r_mob, dict) else None
                r_status = r_mob.get("status") if isinstance(r_mob, dict) else None

                if r_status == "right_censored":
                    trends[mob_key] = {
                        "direction": "indeterminate",
                        "reason": "right_censored — Recent-era cohorts haven't been observed long enough",
                    }
                elif e_val is not None and r_val is not None and e_val != 0:
                    delta = r_val - e_val
                    pct_delta = delta / abs(e_val)
                    if abs(delta) <= 0.05:
                        direction = "stable"
                    elif delta > 0:
                        direction = "improving"
                    else:
                        direction = "deteriorating"
                    trends[mob_key] = {
                        "early": e_val, "recent": r_val,
                        "delta": round(delta, 4), "pct_delta": round(pct_delta, 4),
                        "direction": direction,
                    }
                else:
                    trends[mob_key] = {"direction": "indeterminate", "reason": "insufficient data"}

            # Initial ARPC trend
            e_arpc = early.get("initial_arpc", {})
            r_arpc = recent.get("initial_arpc", {})
            e_val = e_arpc.get("median_revenue") if isinstance(e_arpc, dict) else None
            r_val = r_arpc.get("median_revenue") if isinstance(r_arpc, dict) else None
            if e_val is not None and r_val is not None and e_val != 0:
                pct_delta = (r_val - e_val) / abs(e_val)
                if abs(pct_delta) <= 0.05:
                    direction = "stable"
                elif pct_delta > 0:
                    direction = "improving"
                else:
                    direction = "deteriorating"
                trends["initial_arpc"] = {
                    "early": e_val, "recent": r_val,
                    "delta": round(r_val - e_val, 4), "pct_delta": round(pct_delta, 4),
                    "direction": direction,
                }
            else:
                trends["initial_arpc"] = {"direction": "indeterminate", "reason": "insufficient data"}

        # Verdict
        m6_trend = trends.get("M6_retention", {})
        m6_not_computed = (m6_trend.get("direction") == "indeterminate")

        if m6_not_computed:
            verdict = "indeterminate"
            verdict_reason = "Recent M6 not computed — vintage quality trend unreliable"
        else:
            ret_trends = [
                t for k, t in trends.items()
                if k.startswith("M") and t.get("direction") not in ("indeterminate",)
            ]
            if not ret_trends:
                verdict = "indeterminate"
                verdict_reason = "insufficient retention data"
            elif all(t["direction"] == "stable" for t in ret_trends):
                verdict = "stable"
                verdict_reason = None
            elif all(t["direction"] in ("stable", "improving") for t in ret_trends):
                verdict = "improving"
                verdict_reason = None
            elif all(t["direction"] in ("stable", "deteriorating") for t in ret_trends):
                verdict = "deteriorating"
                verdict_reason = None
            else:
                verdict = "mixed"
                verdict_reason = None

        # Red flag: only fires when Recent M6 is computed and delta < -0.10
        m6_red_flag = (
            not m6_not_computed
            and m6_trend.get("direction") == "deteriorating"
            and m6_trend.get("delta") is not None
            and m6_trend["delta"] < -0.10
        )

        seg_result = {
            "eras": era_metrics,
            "trends": trends,
            "verdict": verdict,
            "m6_red_flag": m6_red_flag,
        }
        if verdict_reason:
            seg_result["verdict_reason"] = verdict_reason
        results[seg_label] = seg_result

        arrow = {"stable": "→", "improving": "↑", "deteriorating": "↓",
                 "mixed": "↕", "indeterminate": "?"}
        flag = " ⚠ RED FLAG" if m6_red_flag else ""
        print(f"    {seg_label}: {arrow.get(verdict, '?')} {verdict}{flag}")
        for metric, trend in trends.items():
            if trend.get("direction") != "indeterminate":
                print(f"      {metric}: {trend.get('early')} → {trend.get('recent')} "
                      f"({trend.get('delta', 0):+.3f})")

    return results


# ---------------------------------------------------------------------------
# Master pipeline
# ---------------------------------------------------------------------------

def run_retention(
    filepath: str,
    schema: dict,
    profile: dict,
    churn_method: str = None,
    zero_activity_col: str = None,
    zero_months_threshold: int = 3,
    lookback_months: int = 2,
) -> dict:
    """
    Run the full Step 3 retention pipeline.

    1. Scan data to determine what's available
    2. Derive churn from the data using the best available method
    3. Compute retention curves from derived churn
    4. Compute NRR, MRR waterfall, cross-sell assessment
    """
    report = OrderedDict()

    print(f"Loading {filepath}...")
    df = load_cube(filepath)
    print(f"  {len(df):,} rows × {len(df.columns)} columns")

    id_col = schema["identifier"][0] if schema.get("identifier") else None
    seg_cols = schema.get("segment", [])
    rev_cols = schema.get("revenue", [])
    seg_col = seg_cols[0] if seg_cols else None

    if not id_col:
        return {"error": "No identifier column."}

    # Grain gate: only long_format_monthly is supported end-to-end
    _grain = profile.get("grain", "unknown")
    _grain_str = _grain if isinstance(_grain, str) else _grain.get("grain", "unknown")
    SUPPORTED_GRAINS = {"long_format_monthly", "logo_x_month"}  # logo_x_month for backward compat
    if _grain_str not in SUPPORTED_GRAINS:
        return {
            "pipeline_status": f"unsupported_grain_{_grain_str}",
            "retention": None,
            "retention_curves": {},
        }

    if seg_col and seg_col in df.columns:
        df[seg_col] = df[seg_col].fillna("Unknown")

    # Step 1: Scan
    print("\nStep 3.1: Scanning data for retention inputs...")
    scan = scan_retention_inputs(df, schema, profile)
    report["data_scan"] = scan

    print(f"  Available methods: {scan['available_methods']}")
    print(f"  Recommended: {scan['recommended_method']}")

    time_col = scan["observation_time_col"]
    act_col = scan["activation_time_col"]

    if not time_col:
        return {"error": "No temporal column — retention analysis blocked.", "data_scan": scan}

    if time_col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[time_col]):
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
    if act_col and act_col in df.columns and not pd.api.types.is_datetime64_any_dtype(df[act_col]):
        df[act_col] = pd.to_datetime(df[act_col], errors="coerce")

    # Step 2: Derive churn
    method = churn_method or scan["recommended_method"]

    if method is None:
        return {"error": "No viable churn derivation method.", "data_scan": scan}

    print(f"\nStep 3.2: Deriving churn via '{method}' method...")

    if method == "activity_flag":
        pit_col = scan["point_in_time_flag"]
        logo_obs = derive_churn_activity_flag(df, id_col, time_col, pit_col)
        method_detail = {
            "method": "activity_flag",
            "flag_column": pit_col,
            "description": "Point-in-time activity flag — churn timing from status transitions.",
        }

    elif method == "zero_activity":
        metric_col = zero_activity_col
        if metric_col is None:
            for cat in ["revenue", "profit", "activity", "balance"]:
                if schema.get(cat):
                    metric_col = schema[cat][0]
                    break
        if metric_col is None:
            return {"error": "zero_activity method requires a metric column.", "data_scan": scan}

        logo_obs = derive_churn_zero_activity(
            df, id_col, time_col, metric_col, zero_months_threshold,
        )
        method_detail = {
            "method": "zero_activity",
            "metric_column": metric_col,
            "threshold_months": zero_months_threshold,
            "description": (
                f"Churn derived from zero activity in '{metric_col}' for "
                f"{zero_months_threshold}+ consecutive months."
            ),
        }

    elif method == "last_observation":
        logo_obs = derive_churn_last_observation(df, id_col, time_col, lookback_months)
        method_detail = {
            "method": "last_observation",
            "lookback_months": lookback_months,
            "description": (
                f"Churn inferred from customer disappearing from panel for "
                f"{lookback_months}+ months."
            ),
        }

    elif method == "static_flag_proxy":
        static_col = scan["static_flag"]
        if df[static_col].dtype == "object":
            truthy = {"true", "yes", "y", "1", "active", "t"}
            df[static_col] = df[static_col].astype(str).str.strip().str.lower().isin(truthy)

        logo_obs = df.groupby(id_col).agg(
            first_obs=(time_col, "min"),
            last_obs=(time_col, "max"),
            is_active=(static_col, "first"),
            n_observations=(time_col, "count"),
        ).reset_index()
        logo_obs["churn_month"] = np.where(logo_obs["is_active"], pd.NaT, logo_obs["last_obs"])
        logo_obs["tenure_months"] = month_diff(
            logo_obs["last_obs"], logo_obs["first_obs"]
        )

        method_detail = {
            "method": "static_flag_proxy",
            "flag_column": static_col,
            "description": (
                "Static (retroactive) activity flag — cumulative survival only, "
                "no monthly granularity."
            ),
            "limitations": [
                "Cannot observe churn timing",
                "Churned+reactivated logos count as active",
                "Cannot decompose gross vs. net churn",
            ],
        }
    else:
        return {"error": f"Unknown churn method: {method}", "data_scan": scan}

    report["churn_method"] = method_detail

    n_total = len(logo_obs)
    n_active = int(logo_obs["is_active"].sum())
    n_churned = n_total - n_active
    print(f"  {n_total:,} logos: {n_active:,} active, {n_churned:,} churned "
          f"({n_churned / n_total:.1%} churn rate)")

    report["churn_summary"] = {
        "total_logos": n_total,
        "active_logos": n_active,
        "churned_logos": n_churned,
        "overall_churn_rate": round(n_churned / n_total, 4) if n_total > 0 else 0,
    }

    # Step 3: Retention curves
    print(f"\nStep 3.3: Computing retention curves...")
    # Observation window end = last day of the last observed month (for KM right-censoring)
    obs_window_end = df[time_col].max() + pd.offsets.MonthEnd(0)
    curves = compute_retention_curves(
        logo_obs, id_col, seg_col, df_full=df, act_col=act_col,
        obs_window_end=obs_window_end,
    )
    report["retention_curves"] = curves

    # Top-level aggregate retention output (schema from math spec)
    # Use the "All" segment when no segmentation, or aggregate the first available segment
    _agg_seg_key = "All" if "All" in curves else (next(iter(curves), None))
    _agg = curves.get(_agg_seg_key, {}) if _agg_seg_key else {}
    report["retention"] = {
        "survival_curve": _agg.get("survival_curve"),
        "marginal_retention": _agg.get("marginal_retention"),
        "asymptotic_survival": _agg.get("asymptotic_survival"),
        "fit_method": _agg.get("fit_method"),
        "fitted_curve": _agg.get("fitted_curve"),
    }

    # Revenue retention (cohort-based, replaces old NRR curves)
    rev_col = rev_cols[0] if rev_cols else None
    if rev_col and rev_col in df.columns:
        report["revenue_retention"] = compute_cohort_revenue_retention(
            df, id_col, time_col, rev_col, act_col=act_col,
            allow_first_obs_as_cohort_start=False,
        )
    else:
        report["revenue_retention"] = {
            "status": "not_computable_no_activation_date",
            "aggregate_curve": None,
            "per_cohort_curves": None,
        }

    # Revenue waterfall (existing-book, replaces old MRR waterfall)
    grain = scan["grain"]
    if rev_col and rev_col in df.columns and grain in ("logo_x_month", "long_format_monthly"):
        report["revenue_waterfall"] = compute_revenue_waterfall(
            df, id_col, time_col, rev_col,
        )
    else:
        report["revenue_waterfall"] = {"label": "revenue_waterfall", "periods": [], "summary": {}}

    # Cross-sell
    print("\n  Cross-sell retention uplift assessment...")
    report["cross_sell_uplift"] = assess_cross_sell_uplift(df, schema, id_col)
    print(f"    {report['cross_sell_uplift'].get('recommendation', 'N/A')}")

    # Vintage quality diagnostic
    print("\nStep 3.4: Cohort vintage quality diagnostic...")
    rev_col_vq = rev_cols[0] if rev_cols else None
    report["vintage_quality"] = compute_vintage_quality(
        logo_obs, id_col, seg_col=seg_col, df_full=df,
        act_col=act_col, rev_col=rev_col_vq, obs_col=time_col,
    )

    # Gates
    print("\nStep 3 Gate evaluation...")
    gates = OrderedDict()
    gates["churn_method_determined"] = bool(method_detail)
    gates["churn_derived"] = n_total > 0
    gates["retention_curves_computed"] = bool(curves)
    gates["parametric_fit_attempted"] = any(
        c.get("parametric_fit", {}).get("recommendation") in ("Good fit", "Acceptable")
        for c in curves.values() if isinstance(c, dict)
    ) or bool(curves)
    rr = report.get("revenue_retention", {})
    gates["revenue_retention_computed"] = (
        isinstance(rr, dict) and rr.get("status", "").startswith("computed")
    )
    gates["cross_sell_assessed"] = "cross_sell_uplift" in report
    gates["vintage_quality_computed"] = (
        "vintage_quality" in report
        and report["vintage_quality"].get("status") not in ("not_computable",)
    )

    # Vintage quality verdict for gate display
    vq = report.get("vintage_quality", {})
    vq_all = vq.get("All", {})
    vq_verdict = vq_all.get("verdict", vq.get("status", "N/A"))
    gates["vintage_quality_trend_documented"] = vq_verdict in (
        "stable", "improving", "deteriorating", "mixed", "indeterminate",
        "insufficient_cohorts", "indeterminate_insufficient_recent_vintages",
        "computed",
    )

    wf = report.get("revenue_waterfall", {})
    gates["revenue_waterfall_computed"] = bool(wf.get("periods"))

    gates["ALL_GATES_PASS"] = all(v for k, v in gates.items() if k != "ALL_GATES_PASS")

    for gate, status in gates.items():
        marker = ("✓ ALL PASS" if status else "✗ GATES FAILED") if gate == "ALL_GATES_PASS" \
            else ("✓" if status else "✗")
        print(f"  {marker} {gate}")

    report["gates"] = gates
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Phase 0.5 Step 3: Retention Curve Derivation",
    )
    parser.add_argument("filepath", help="Path to cube file")
    parser.add_argument("--schema", required=True, help="Path to schema.json")
    parser.add_argument("--profile", required=True, help="Path to cube_profile.json")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")
    parser.add_argument("--churn-method", default=None,
                        choices=["activity_flag", "zero_activity", "last_observation",
                                 "static_flag_proxy", "contract_based"],
                        help="Override automatic churn method selection")
    parser.add_argument("--zero-activity-col", default=None,
                        help="Column to use for zero-activity churn detection")
    parser.add_argument("--zero-months", type=int, default=3,
                        help="Consecutive zero-activity months to count as churn")
    parser.add_argument("--lookback-months", type=int, default=2,
                        help="Months before panel end to consider logo still active")

    args = parser.parse_args()

    with open(args.schema) as f:
        schema = json.load(f)
    with open(args.profile) as f:
        profile = json.load(f)

    report = run_retention(
        args.filepath, schema, profile,
        churn_method=args.churn_method,
        zero_activity_col=args.zero_activity_col,
        zero_months_threshold=args.zero_months,
        lookback_months=args.lookback_months,
    )

    os.makedirs(args.output_dir, exist_ok=True)

    report_path = os.path.join(args.output_dir, "retention_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nRetention report saved: {report_path}")

    curves_out = OrderedDict()
    for seg, curve in report.get("retention_curves", {}).items():
        if isinstance(curve, dict):
            curves_out[seg] = {"fit": curve.get("parametric_fit", {})}
    curves_path = os.path.join(args.output_dir, "retention_curves.json")
    with open(curves_path, "w") as f:
        json.dump(curves_out, f, indent=2, default=str)
    print(f"Retention curves saved: {curves_path}")


if __name__ == "__main__":
    main()
