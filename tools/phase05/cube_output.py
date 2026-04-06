"""
cube_output.py — Phase 0.5 Step 6: Assumption Validation & Output Assembly
=============================================================================
Implements Step 6 (Assumption Validation Pairs) and Output Assembly from
the Phase 0.5 Cube Analysis Agent Instructions.

Builds the Calibration Tab (Excel) and Cube Analysis Report (markdown)
from the outputs of Steps 0–5.

Usage:
    python cube_output.py --profile <cube_profile.json> --segments <segment_report.json> \
        --retention <retention_report.json> --unit-econ <unit_econ_report.json> \
        --concentration <concentration_report.json> [--seller-assumptions <assumptions.json>] \
        [options]

Output:
    - calibration.xlsx — Calibration Tab per Model Spec Tab 8 schema
      (Sections 1–6 + optional Layer 1 summary sheets)
    - cube_analysis_report.md — Structured analysis report for Corp Dev Manager

Dependencies:
    - pandas >= 1.5.0
    - numpy >= 1.20.0
    - openpyxl >= 3.1.0
"""

import argparse
import json
import os
import sys
import warnings
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, numbers
from openpyxl.utils import get_column_letter

warnings.filterwarnings("ignore")


# ---------------------------------------------------------------------------
# Excel formatting constants (IB convention)
# ---------------------------------------------------------------------------

BLUE_INPUT = Font(name="Arial", size=9, color="0000FF")
BLACK_FORMULA = Font(name="Arial", size=9, color="000000")
GREEN_LINK = Font(name="Arial", size=9, color="008000")
HEADER_BOLD = Font(name="Arial", size=9, bold=True)
SECTION_HEADER = Font(name="Arial", size=10, bold=True)
YELLOW_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
LIGHT_GRAY_FILL = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

FMT_DOLLAR = '#,##0_);(#,##0)'
FMT_PCT = '0.0%'
FMT_MULT = '0.0"x"'
FMT_COUNT = '#,##0'
FMT_DECIMAL = '0.0000'
FMT_BPS = '#,##0" bps"'


# ---------------------------------------------------------------------------
# Step 6: Assumption validation pairs
# ---------------------------------------------------------------------------


def evaluate_red_flags(
    profile: dict,
    retention_report: dict,
    unit_econ_report: dict,
    concentration_report: dict,
) -> list:
    """
    Early Red Flag Checkpoint — evaluate deal-breaker signals from Steps 1-4.

    Returns a list of fired red flags. Empty list = clear.
    Each flag: {flag, value, threshold, severity, detail}
    """
    flags = []

    # 1. Cube-to-P&L gap > 10% (use weighted gap as primary, fall back to avg)
    recon = profile.get("pl_reconciliation", {})
    gap_val = recon.get("weighted_gap_pct") or recon.get("avg_gap_pct")
    gap_label = "weighted" if recon.get("weighted_gap_pct") is not None else "average"
    if gap_val is not None and abs(gap_val) > 0.10:
        flags.append({
            "flag": "Cube-to-P&L gap",
            "value": f"{gap_val:.1%} {gap_label}",
            "threshold": ">10%",
            "severity": "HIGH",
            "detail": (
                "Cube does not represent the full business. Downstream metrics "
                "apply to a subset of revenue."
            ),
        })

    # 2. NRR / retention below viability
    # Check retention curves for implied M12
    ret_curves = retention_report.get("retention_curves", {})
    if not ret_curves:
        ret_curves = retention_report.get("retention", {}).get("curves", {})

    for seg, curve in ret_curves.items():
        if not isinstance(curve, dict):
            continue
        # Check empirical survival at M12 directly from the survival_curve list
        survival_curve = curve.get("survival_curve", [])
        m12_entry = next((s for s in survival_curve if s.get("mob") == 12), None)
        if m12_entry is not None:
            m12_survival = m12_entry.get("survival_rate", 1.0)
            if m12_survival < 0.50:
                flags.append({
                    "flag": f"Low retention: {seg}",
                    "value": f"M12 empirical survival = {m12_survival:.1%}",
                    "threshold": "M12 < 50%",
                    "severity": "HIGH",
                    "detail": (
                        f"Segment '{seg}' loses >50% of logos within 12 months. "
                        "Revenue base contracts faster than growth can offset."
                    ),
                })

    # Check NDR from revenue waterfall (only fires for mrr_waterfall label)
    wf = retention_report.get("revenue_waterfall", {})
    wf_periods = wf.get("periods", []) if isinstance(wf, dict) else []
    wf_label = wf.get("label", "revenue_waterfall") if isinstance(wf, dict) else ""
    if wf_periods and wf_label == "mrr_waterfall":
        ndr_vals = [p.get("net_dollar_retention") for p in wf_periods
                    if p.get("net_dollar_retention") is not None]
        if ndr_vals:
            median_ndr = float(np.median(ndr_vals))
            if median_ndr < 0.70:
                flags.append({
                    "flag": "NRR below viability",
                    "value": f"Median NDR = {median_ndr:.1%}",
                    "threshold": "<70%",
                    "severity": "HIGH",
                    "detail": (
                        "Net dollar retention is critically low. Revenue from "
                        "existing customers is contracting rapidly."
                    ),
                })

    # 3. Vintage quality deterioration > 10pp at M6
    vq = retention_report.get("vintage_quality", {})
    for seg_label, seg_vq in vq.items():
        if not isinstance(seg_vq, dict) or "trends" not in seg_vq:
            continue
        m6 = seg_vq.get("trends", {}).get("M6_retention", {})
        if m6.get("direction") == "deteriorating" and m6.get("delta") is not None:
            if m6["delta"] < -0.10:
                flags.append({
                    "flag": f"Vintage quality deteriorating: {seg_label}",
                    "value": f"M6 delta = {m6['delta']:+.1%}",
                    "threshold": ">10pp decline",
                    "severity": "MEDIUM-HIGH",
                    "detail": (
                        f"Recent cohorts in '{seg_label}' retain materially worse "
                        "than early cohorts at M6. Blended retention curves "
                        "overstate go-forward reality."
                    ),
                })

    # 4. Extreme revenue concentration (top 5% > 80%)
    # Keys are generated by cube_concentration.py as f"top_{pct:.0%}"
    # Canonical keys: "top_1%", "top_5%", "top_10%", "top_25%", "top_50%"
    overall_conc = concentration_report.get("overall_concentration", {})
    pct_shares = overall_conc.get("percentile_shares", {})
    top_5 = pct_shares.get("top_5%", {})
    top_10 = pct_shares.get("top_10%", {})
    if isinstance(top_5, dict) and top_5.get("share", 0) > 0.80:
        flags.append({
            "flag": "Extreme concentration",
            "value": f"Top 5% = {top_5['share']:.1%} of GP",
            "threshold": ">80%",
            "severity": "HIGH",
            "detail": (
                "Deal value is concentrated in a handful of accounts. "
                "Loss of 2-3 logos could destroy the deal thesis."
            ),
        })
    elif isinstance(top_10, dict) and top_10.get("share", 0) > 0.90:
        flags.append({
            "flag": "Extreme concentration",
            "value": f"Top 10% = {top_10['share']:.1%} of GP",
            "threshold": ">90%",
            "severity": "HIGH",
            "detail": "Extreme whale dependency at the top decile.",
        })

    # 5. LTV/CAC below breakeven
    ltv_cac_data = unit_econ_report.get("ltv_cac", {})
    for seg, info in ltv_cac_data.items():
        ratio = info.get("ltv_cac_ratio") or info.get("ratio")
        if ratio is not None and ratio < 1.0:
            flags.append({
                "flag": f"LTV/CAC below 1.0: {seg}",
                "value": f"{ratio:.2f}x",
                "threshold": "<1.0x",
                "severity": "HIGH",
                "detail": (
                    f"Segment '{seg}' destroys value on every customer acquired. "
                    "Only viable with a clear path to unit economics improvement."
                ),
            })

    # 6. LTV gap extreme (perpetuity > 10x empirical)
    ltv_data = unit_econ_report.get("ltv", {})
    for seg, info in ltv_data.items():
        gap = info.get("gap_ratio")
        if gap is not None and gap > 10.0:
            flags.append({
                "flag": f"LTV gap extreme: {seg}",
                "value": f"{gap:.0f}x",
                "threshold": ">10x",
                "severity": "MEDIUM",
                "detail": (
                    f"Perpetuity LTV is {gap:.0f}x empirical for '{seg}'. "
                    "Standard valuation formula is disconnected from observed value."
                ),
            })

    # 7. Data quality prevents core analysis (≥2 steps blocked/degraded)
    # Check if retention, segmentation, or unit econ are substantially blocked
    blocked_count = 0
    if retention_report.get("error"):
        blocked_count += 1
    if not ret_curves:
        blocked_count += 1
    if not unit_econ_report.get("ltv") and not unit_econ_report.get("arpc"):
        blocked_count += 1
    if not concentration_report.get("overall_concentration"):
        blocked_count += 1

    if blocked_count >= 2:
        flags.append({
            "flag": "Data quality prevents core analysis",
            "value": f"{blocked_count} steps blocked/degraded",
            "threshold": "≥2 steps",
            "severity": "HIGH",
            "detail": (
                "Cube cannot produce minimum viable analysis for IC. "
                "Request better data or proceed with seller model assumptions only."
            ),
        })

    return flags


# ---------------------------------------------------------------------------
# Step 6: Assumption validation pairs (continued)
# ---------------------------------------------------------------------------

def build_validation_pairs(
    segment_report: dict,
    retention_report: dict,
    unit_econ_report: dict,
    concentration_report: dict,
    seller_assumptions: dict = None,
) -> list:
    """
    Build assumption validation table: for each key seller model assumption,
    find the corresponding empirical value and compute delta.
    """
    pairs = []

    if not seller_assumptions:
        # Return empty with note
        return [{
            "parameter": "No seller assumptions provided",
            "assumed_value": None,
            "empirical_value": None,
            "source": "N/A",
            "delta": None,
            "flag": "No Data",
            "note": "Provide seller model assumptions via --seller-assumptions for comparison.",
        }]

    # Match assumptions to empirical values.
    # Primary path is the current retention_curves schema: {segment: {...}}.
    # Fallbacks preserve compatibility with older aggregate-only shapes.
    retention_data = retention_report.get("retention_curves", {}) or {}
    if not retention_data:
        legacy_curves = retention_report.get("retention", {}).get("curves", {})
        if isinstance(legacy_curves, dict) and legacy_curves:
            retention_data = legacy_curves
        else:
            aggregate_curve = (
                retention_report.get("retention", {}).get("aggregate_curve")
                or retention_report.get("retention", {}).get("survival_curve")
            )
            if aggregate_curve:
                retention_data = {"All": {"survival_curve": aggregate_curve}}
    ltv_data = unit_econ_report.get("ltv", {})
    arpc_data = unit_econ_report.get("arpc", {})
    seg_stats = {s["segment"]: s for s in segment_report.get("segment_stats", [])}

    for param_key, assumed_val in seller_assumptions.items():
        pair = OrderedDict()
        pair["parameter"] = param_key
        pair["assumed_value"] = assumed_val
        pair["empirical_value"] = None
        pair["source"] = ""
        pair["delta"] = None
        pair["flag"] = "No Data"

        key_lower = param_key.lower()

        # Match: churn rates
        if "churn" in key_lower:
            for seg, curve in retention_data.items():
                if seg.lower() in key_lower or len(retention_data) == 1:
                    fit = curve.get("parametric_fit", {})
                    if "asymptotic_survival" in fit:
                        pair["empirical_value"] = round(1 - fit["asymptotic_survival"], 4)
                        pair["source"] = f"Calibration Section 3 ({seg})"
                    break

        # Match: attach rates
        elif "attach" in key_lower:
            attach_data = segment_report.get("product_attach_rates", {}).get("attach_rates", {})
            for product, seg_rates in attach_data.items():
                if product.lower() in key_lower:
                    # Use overall or first segment
                    for seg, info in seg_rates.items():
                        pair["empirical_value"] = info.get("attach_rate")
                        pair["source"] = f"Calibration Section 2 ({product}, {seg})"
                        break
                    break

        # Match: ARPC / revenue per customer
        elif any(kw in key_lower for kw in ["arpc", "revenue per", "arpu"]):
            for seg, info in arpc_data.items():
                if seg.lower() in key_lower or len(arpc_data) == 1:
                    pair["empirical_value"] = info.get("monthly_gp_arpc_median") or info.get("monthly_rev_arpc_median")
                    pair["source"] = f"Calibration Section 4 ({seg})"
                    break

        # Match: LTV
        elif "ltv" in key_lower:
            for seg, info in ltv_data.items():
                if seg.lower() in key_lower or len(ltv_data) == 1:
                    pair["empirical_value"] = info.get("empirical_ltv")
                    pair["source"] = f"Calibration Section 4 ({seg})"
                    break

        # Match: growth rates
        elif "growth" in key_lower:
            mix_trend = concentration_report.get("segment_mix_trend", {}).get("trends", {})
            for seg, info in mix_trend.items():
                if seg.lower() in key_lower or len(mix_trend) == 1:
                    pair["empirical_value"] = info.get("delta")
                    pair["source"] = f"Calibration Section 5 ({seg} mix trend)"
                    break

        # Compute delta and flag
        assumed = pair["assumed_value"]
        empirical = pair["empirical_value"]
        if isinstance(assumed, (int, float)) and isinstance(empirical, (int, float)) and assumed != 0:
            delta = empirical - assumed
            pct_delta = delta / abs(assumed) if assumed != 0 else 0

            pair["delta"] = round(delta, 4)

            if abs(pct_delta) <= 0.10:
                pair["flag"] = "Aligned"
            elif ("churn" in key_lower and empirical > assumed) or \
                 ("attach" in key_lower and empirical < assumed) or \
                 ("growth" in key_lower and empirical < assumed):
                pair["flag"] = "Conservative"
            else:
                pair["flag"] = "Aggressive"

        pairs.append(pair)

    return pairs


# ---------------------------------------------------------------------------
# Coverage assessment — what did the analysis actually produce?
# ---------------------------------------------------------------------------

def assess_coverage(
    profile: dict,
    segment_report: dict,
    retention_report: dict,
    unit_econ_report: dict,
    concentration_report: dict,
    validation_pairs: list,
) -> dict:
    """
    Determine which Calibration Tab sections have data to populate.
    Sections are conditional — only write what the analysis produced.
    """
    coverage = OrderedDict()

    coverage["metadata"] = {
        "available": True,
        "reason": "Always available from cube profile.",
    }

    has_segments = bool(segment_report.get("segment_stats"))
    coverage["segmentation"] = {
        "available": has_segments,
        "reason": "Segment stats computed." if has_segments else "No segmentation data.",
    }

    ret_curves = retention_report.get("retention_curves", {})
    if not ret_curves:
        # Handle old-format reports that used "retention" → "curves"
        ret_curves = retention_report.get("retention", {}).get("curves", {})
    has_retention = bool(ret_curves)
    coverage["retention"] = {
        "available": has_retention,
        "reason": (
            f"{len(ret_curves)} segment curves computed."
            if has_retention else "No retention data (temporal column may be missing)."
        ),
    }

    has_ltv = bool(unit_econ_report.get("ltv"))
    coverage["unit_economics"] = {
        "available": has_ltv,
        "reason": "LTV data computed." if has_ltv else "No unit economics data.",
    }

    has_conc = "percentile_shares" in concentration_report.get("overall_concentration", {})
    coverage["concentration"] = {
        "available": has_conc,
        "reason": "Concentration computed." if has_conc else "No concentration data.",
    }

    has_validation = any(p.get("flag") != "No Data" for p in validation_pairs)
    coverage["validation_pairs"] = {
        "available": has_validation or bool(validation_pairs),
        "reason": (
            f"{len(validation_pairs)} pairs built."
            if validation_pairs else "No seller assumptions provided."
        ),
    }

    n_available = sum(1 for v in coverage.values() if v["available"])
    coverage["_summary"] = f"{n_available}/{len(coverage)} sections available"

    return coverage


# ---------------------------------------------------------------------------
# Calibration Tab writer
# ---------------------------------------------------------------------------

def write_calibration_tab(
    wb: Workbook,
    profile: dict,
    segment_report: dict,
    retention_report: dict,
    unit_econ_report: dict,
    concentration_report: dict,
    validation_pairs: list,
):
    """
    Write Calibration Tab sections. Only writes sections where upstream
    analysis produced data — the tab adapts to the deal, not the other
    way around. A coverage matrix at the top shows what's included.
    """
    ws = wb.active
    ws.title = "Calibration"

    # Column widths
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 25
    for col_idx in range(3, 15):
        ws.column_dimensions[get_column_letter(col_idx)].width = 18

    row = 1

    # Assess what we can write
    coverage = assess_coverage(
        profile, segment_report, retention_report,
        unit_econ_report, concentration_report, validation_pairs,
    )

    # -----------------------------------------------------------------------
    # Coverage Matrix (always first)
    # -----------------------------------------------------------------------
    ws.cell(row=row, column=1, value="CALIBRATION TAB").font = SECTION_HEADER
    row += 1
    ws.cell(row=row, column=1, value="Analysis Coverage").font = HEADER_BOLD
    ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
    row += 1
    for section_name, info in coverage.items():
        if section_name.startswith("_"):
            continue
        status = "✓" if info["available"] else "—"
        ws.cell(row=row, column=1, value=f"{status} {section_name.replace('_', ' ').title()}").font = BLACK_FORMULA
        ws.cell(row=row, column=2, value=info["reason"]).font = BLACK_FORMULA
        row += 1
    row += 1

    # -----------------------------------------------------------------------
    # Section 1: Metadata
    # -----------------------------------------------------------------------
    ws.cell(row=row, column=1, value="CALIBRATION TAB").font = SECTION_HEADER
    row += 1
    ws.cell(row=row, column=1, value="Section 1: Metadata").font = HEADER_BOLD
    ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
    row += 1

    metadata = [
        ("Calibration Data Source", f"{profile.get('file', 'N/A')}, {profile.get('raw_rows', 'N/A'):,} rows"),
        ("Cube File Reference", f"SHA256: {str(profile.get('file_hash', 'N/A'))[:32]}..."),
        ("Date Prepared", datetime.now().strftime("%Y-%m-%d")),
        ("Prepared By", "Phase 0.5 Cube Analysis Agent"),
        ("Segmentation Basis", segment_report.get("segmentation_approach", "N/A")),
        ("Segment Column", segment_report.get("segmentation_column", "N/A")),
        ("Grain", profile.get("grain", "N/A") if isinstance(profile.get("grain"), str) else profile.get("grain", {}).get("grain", "N/A")),
        ("Cleaned Rows", str(profile.get("row_cleaning", {}).get("cleaned_rows", "N/A"))),
        ("Currency / Units", "USD, monthly amounts unless noted"),
    ]

    # Add temporal coverage if available
    tc = profile.get("temporal_coverage", {})
    if "observation_start" in tc:
        metadata.append(("Observation Window", f"{tc['observation_start']} — {tc['observation_end']}"))
        metadata.append(("Months Observed", str(tc.get("n_months", "N/A"))))

    # Add P&L reconciliation summary if available
    recon = profile.get("pl_reconciliation", {})
    if recon.get("weighted_gap_pct") is not None:
        metadata.append(("P&L Reconciliation", f"Weighted gap: {recon['weighted_gap_pct']:.1%}, "
                         f"Avg gap: {recon.get('avg_gap_pct', 0):.1%}"))
        metadata.append(("Periods Matched", f"{recon.get('n_periods_matched', 0)} matched, "
                         f"{recon.get('n_periods_cube_only', 0)} cube-only, "
                         f"{recon.get('n_periods_pl_only', 0)} PL-only"))
    elif recon.get("avg_gap_pct") is not None:
        metadata.append(("P&L Reconciliation", f"Avg gap: {recon['avg_gap_pct']:.1%}, "
                         f"Max gap: {recon.get('max_gap_pct', 0):.1%}"))
    elif recon.get("status") == "no_pl_data":
        metadata.append(("P&L Reconciliation", "Not performed — no seller P&L provided"))
    elif recon.get("status") in ("incompatible_periods", "not_reconcilable",
                                  "missing_recon_columns", "empty_seller_pl"):
        metadata.append(("P&L Reconciliation", f"FAILED — {recon.get('status')}"))
        metadata.append(("Reconciliation Detail", recon.get("recommendation", "N/A")))

    for label, value in metadata:
        ws.cell(row=row, column=1, value=label).font = HEADER_BOLD
        ws.cell(row=row, column=2, value=value).font = BLUE_INPUT
        row += 1

    row += 2

    # -----------------------------------------------------------------------
    # Section 2: Segment Definition & Distribution
    # -----------------------------------------------------------------------
    ws.cell(row=row, column=1, value="Section 2: Segment Definition & Distribution").font = HEADER_BOLD
    ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
    row += 1

    seg_stats = segment_report.get("segment_stats", [])
    if seg_stats:
        # Header row
        headers = ["Segment", "Logo Count", "% of Total", "ARPC Median", "ARPC Mean",
                    "ARPC P25", "ARPC P75", "GP Margin"]
        for col_idx, h in enumerate(headers, 1):
            c = ws.cell(row=row, column=col_idx, value=h)
            c.font = HEADER_BOLD
            c.fill = LIGHT_GRAY_FILL
        row += 1

        for stat in seg_stats:
            ws.cell(row=row, column=1, value=stat["segment"]).font = BLUE_INPUT
            ws.cell(row=row, column=2, value=stat["logo_count"]).font = BLUE_INPUT
            ws.cell(row=row, column=2).number_format = FMT_COUNT
            ws.cell(row=row, column=3, value=stat.get("pct_of_total_logos")).font = BLUE_INPUT
            ws.cell(row=row, column=3).number_format = FMT_PCT

            for col_idx, key in [(4, "arpc_gp_median"), (5, "arpc_gp_mean"),
                                  (6, "arpc_gp_p25"), (7, "arpc_gp_p75")]:
                val = stat.get(key)
                if val is not None:
                    ws.cell(row=row, column=col_idx, value=val).font = BLUE_INPUT
                    ws.cell(row=row, column=col_idx).number_format = FMT_DOLLAR

            gp_margin = stat.get("gp_margin")
            if gp_margin is not None:
                ws.cell(row=row, column=8, value=gp_margin).font = BLUE_INPUT
                ws.cell(row=row, column=8).number_format = FMT_PCT

            row += 1

    row += 2

    # -----------------------------------------------------------------------
    # Section 3: Retention Curves (conditional)
    # -----------------------------------------------------------------------
    # Handle both old format (retention.curves) and new format (retention_curves)
    curves = retention_report.get("retention_curves", {})
    if not curves:
        curves = retention_report.get("retention", {}).get("curves", {})

    if curves:
        ws.cell(row=row, column=1, value="Section 3: Retention Curves").font = HEADER_BOLD
        ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
        row += 1

        # Churn method (new format)
        churn_method = retention_report.get("churn_method", {})
        if churn_method:
            ws.cell(row=row, column=1, value=f"Method: {churn_method.get('method', 'N/A')}").font = BLACK_FORMULA
            ws.cell(row=row, column=2, value=churn_method.get("description", "")).font = BLACK_FORMULA
        else:
            # Old format fallback
            retention_data = retention_report.get("retention", {})
            ws.cell(row=row, column=1, value=f"Path: {retention_data.get('path', 'N/A')}").font = BLACK_FORMULA
            ws.cell(row=row, column=2, value=retention_data.get("description", "")).font = BLACK_FORMULA
        row += 1
    if curves:
        # Parametric fit summary
        headers = ["Segment", "Initial Rate", "Terminal Rate", "Decay λ",
                    "R²", "Recommendation", "Data Points"]
        for col_idx, h in enumerate(headers, 1):
            ws.cell(row=row, column=col_idx, value=h).font = HEADER_BOLD
            ws.cell(row=row, column=col_idx).fill = LIGHT_GRAY_FILL
        row += 1

        for seg, curve in curves.items():
            fit = curve.get("parametric_fit", {})
            ws.cell(row=row, column=1, value=seg).font = BLUE_INPUT

            for col_idx, key, fmt in [
                (2, "initial_rate", FMT_DECIMAL),
                (3, "asymptotic_survival", FMT_DECIMAL),
                (4, "decay_lambda", FMT_DECIMAL),
                (5, "r_squared", FMT_DECIMAL),
            ]:
                val = fit.get(key)
                if val is not None:
                    c = ws.cell(row=row, column=col_idx, value=val)
                    c.font = BLUE_INPUT
                    c.number_format = fmt
                    if key == "asymptotic_survival":
                        c.fill = YELLOW_FILL

            ws.cell(row=row, column=6, value=fit.get("recommendation", "N/A")).font = BLACK_FORMULA
            ws.cell(row=row, column=7, value=fit.get("n_points", curve.get("n_data_points", "N/A"))).font = BLUE_INPUT
            row += 1

    row += 2

    # -----------------------------------------------------------------------
    # Section 4: Unit Economics
    # -----------------------------------------------------------------------
    ws.cell(row=row, column=1, value="Section 4: Unit Economics").font = HEADER_BOLD
    ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
    row += 1

    ltv_data = unit_econ_report.get("ltv", {})
    arpc_data = unit_econ_report.get("arpc", {})

    if ltv_data:
        headers = ["Segment", "Pooled ARPU/GP", "GP Margin", "LTV-36",
                    "LTV-60", "Empirical LTV", "MOBs", "ARPU Basis"]
        for col_idx, h in enumerate(headers, 1):
            ws.cell(row=row, column=col_idx, value=h).font = HEADER_BOLD
            ws.cell(row=row, column=col_idx).fill = LIGHT_GRAY_FILL
        row += 1

        for seg in ltv_data:
            ltv = ltv_data[seg]
            arpc = arpc_data.get(seg, {})

            ws.cell(row=row, column=1, value=seg).font = BLUE_INPUT

            # Use pooled computational basis, fall back to descriptive
            pooled = (arpc.get("monthly_gp_per_active_logo_pooled")
                      or arpc.get("monthly_revenue_per_active_logo_pooled")
                      or arpc.get("monthly_gp_arpc_median")
                      or arpc.get("monthly_rev_arpc_median"))
            if pooled:
                ws.cell(row=row, column=2, value=pooled).font = BLUE_INPUT
                ws.cell(row=row, column=2).number_format = FMT_DOLLAR

            gp_margin = arpc.get("gp_margin")
            if gp_margin:
                ws.cell(row=row, column=3, value=gp_margin).font = BLUE_INPUT
                ws.cell(row=row, column=3).number_format = FMT_PCT

            for col_idx, key, fmt in [
                (4, "ltv_36", FMT_DOLLAR),
                (5, "ltv_60", FMT_DOLLAR),
                (6, "ltv_empirical_observed", FMT_DOLLAR),
            ]:
                val = ltv.get(key)
                if val is not None:
                    c = ws.cell(row=row, column=col_idx, value=val)
                    c.font = BLUE_INPUT
                    c.number_format = fmt

            mobs = ltv.get("months_observed")
            if mobs is not None:
                ws.cell(row=row, column=7, value=mobs).font = BLUE_INPUT
                ws.cell(row=row, column=7).number_format = FMT_COUNT

            basis = ltv.get("ltv_arpu_basis", ltv.get("arpu_extension_method", ""))
            ws.cell(row=row, column=8, value=basis).font = BLACK_FORMULA

            row += 1

    row += 2

    # -----------------------------------------------------------------------
    # Section 5: Concentration
    # -----------------------------------------------------------------------
    ws.cell(row=row, column=1, value="Section 5: Concentration").font = HEADER_BOLD
    ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
    row += 1

    conc = concentration_report.get("overall_concentration", {})
    if "percentile_shares" in conc:
        for pct_label, info in conc["percentile_shares"].items():
            ws.cell(row=row, column=1, value=pct_label).font = BLACK_FORMULA
            ws.cell(row=row, column=2, value=info["share"]).font = BLUE_INPUT
            ws.cell(row=row, column=2).number_format = FMT_PCT
            ws.cell(row=row, column=2).fill = YELLOW_FILL
            ws.cell(row=row, column=3, value=f"{info['n_logos']:,} logos").font = BLACK_FORMULA
            row += 1

        ws.cell(row=row, column=1, value="Mean/Median Ratio").font = BLACK_FORMULA
        mm = conc.get("mean_median_ratio")
        if mm:
            ws.cell(row=row, column=2, value=mm).font = BLUE_INPUT
            ws.cell(row=row, column=2).number_format = FMT_MULT
        row += 1

        ws.cell(row=row, column=1, value="Gini Coefficient").font = BLACK_FORMULA
        gini = conc.get("gini_coefficient")
        if gini:
            ws.cell(row=row, column=2, value=gini).font = BLUE_INPUT
            ws.cell(row=row, column=2).number_format = FMT_DECIMAL
        row += 1

    # Segment mix trend
    mix = concentration_report.get("segment_mix_trend", {})
    if mix.get("trends"):
        row += 1
        ws.cell(row=row, column=1, value="Segment Mix Trend").font = HEADER_BOLD
        row += 1
        for seg, info in mix["trends"].items():
            arrow = {"increasing": "↑", "decreasing": "↓", "stable": "→"}.get(info["direction"], "")
            ws.cell(row=row, column=1, value=f"{seg} {arrow}").font = BLACK_FORMULA
            ws.cell(row=row, column=2, value=info["early_share"]).font = BLUE_INPUT
            ws.cell(row=row, column=2).number_format = FMT_PCT
            ws.cell(row=row, column=3, value=info["late_share"]).font = BLUE_INPUT
            ws.cell(row=row, column=3).number_format = FMT_PCT
            row += 1

    row += 2

    # -----------------------------------------------------------------------
    # Section 6: Assumption Validation Pairs
    # -----------------------------------------------------------------------
    ws.cell(row=row, column=1, value="Section 6: Assumption Validation Pairs").font = HEADER_BOLD
    ws.cell(row=row, column=1).fill = LIGHT_GRAY_FILL
    row += 1

    headers = ["Parameter", "Assumed", "Empirical", "Source", "Delta", "Flag"]
    for col_idx, h in enumerate(headers, 1):
        ws.cell(row=row, column=col_idx, value=h).font = HEADER_BOLD
        ws.cell(row=row, column=col_idx).fill = LIGHT_GRAY_FILL
    row += 1

    for pair in validation_pairs:
        ws.cell(row=row, column=1, value=pair.get("parameter", "")).font = BLACK_FORMULA

        assumed = pair.get("assumed_value")
        if assumed is not None:
            ws.cell(row=row, column=2, value=assumed).font = BLUE_INPUT

        empirical = pair.get("empirical_value")
        if empirical is not None:
            ws.cell(row=row, column=3, value=empirical).font = BLUE_INPUT
            ws.cell(row=row, column=3).fill = YELLOW_FILL

        ws.cell(row=row, column=4, value=pair.get("source", "")).font = GREEN_LINK

        delta = pair.get("delta")
        if delta is not None:
            ws.cell(row=row, column=5, value=delta).font = BLACK_FORMULA

        flag = pair.get("flag", "")
        c = ws.cell(row=row, column=6, value=flag)
        c.font = BLACK_FORMULA
        if flag == "Aggressive":
            c.font = Font(name="Arial", size=9, color="FF0000", bold=True)

        row += 1

    return ws


# ---------------------------------------------------------------------------
# Cube Analysis Report writer (markdown)
# ---------------------------------------------------------------------------

def write_analysis_report(
    profile: dict,
    segment_report: dict,
    retention_report: dict,
    unit_econ_report: dict,
    concentration_report: dict,
    validation_pairs: list,
    red_flags: list = None,
    deal_name: str = "[Deal Name]",
) -> str:
    """Generate the Cube Analysis Report in markdown."""
    lines = []
    a = lines.append

    a(f"# {deal_name} — Cube Analysis Report")
    a(f"## Phase 0.5 Deliverable | {datetime.now().strftime('%Y-%m-%d')}")
    a("")

    # 1. Executive Summary
    a("## 1. Executive Summary")
    a("")
    a(f"- **Cube dimensions**: {profile.get('raw_rows', 'N/A'):,} rows × "
      f"{profile.get('raw_columns', 'N/A')} columns")

    grain = profile.get("grain", "unknown") if isinstance(profile.get("grain"), str) else profile.get("grain", {}).get("grain", "unknown")
    a(f"- **Grain**: {grain}")

    tc = profile.get("temporal_coverage", {})
    if "observation_start" in tc:
        a(f"- **Observation window**: {tc['observation_start']} — {tc['observation_end']} "
          f"({tc.get('n_months', 'N/A')} months)")

    cleaned = profile.get("row_cleaning", {}).get("cleaned_rows")
    if cleaned:
        a(f"- **Cleaned rows**: {cleaned:,}")

    # Data quality rating
    critical_missing = [m for m in profile.get("missing_values", []) if m.get("severity") == "CRITICAL"]
    dup_severity = profile.get("row_cleaning", {}).get("duplicate_severity", "ok")
    if critical_missing or dup_severity == "CRITICAL":
        quality = "Significant Issues"
    elif profile.get("missing_values"):
        quality = "Minor Issues"
    else:
        quality = "Clean"
    a(f"- **Data quality rating**: {quality}")

    # Red flag checkpoint result
    if red_flags is None:
        red_flags = []
    if red_flags:
        high_count = sum(1 for f in red_flags if f["severity"] == "HIGH")
        a(f"- **Early Red Flag Checkpoint**: ⚠ {len(red_flags)} flag(s) fired "
          f"({high_count} HIGH severity) — see Section 2")
    else:
        a("- **Early Red Flag Checkpoint**: ✓ Clear")

    # Top findings
    a("")
    a("### Key Findings")
    a("")

    # Aggressive assumptions
    aggressive = [p for p in validation_pairs if p.get("flag") == "Aggressive"]
    if aggressive:
        for p in aggressive:
            a(f"- **{p['parameter']}**: Seller assumes {p['assumed_value']}, "
              f"empirical = {p['empirical_value']} (delta = {p['delta']})")
    else:
        a("- No seller assumptions provided for comparison (or all aligned)")

    # LTV gap warnings
    ltv_data = unit_econ_report.get("ltv", {})
    for seg, info in ltv_data.items():
        gap = info.get("gap_ratio")
        if gap and gap > 3.0:
            a(f"- **LTV gap ({seg})**: Perpetuity LTV is {gap}x empirical — likely overstated")

    a("")

    # 2. Red Flag Assessment (conditional)
    if red_flags:
        a("## 2. Red Flag Assessment")
        a("")
        a(f"{len(red_flags)} early red flag(s) detected. These are escalation triggers, "
          "not automatic kills — Corp Dev Manager decides kill/continue.")
        a("")
        a("| # | Flag | Value | Threshold | Severity |")
        a("|---|------|-------|-----------|----------|")
        for i, rf in enumerate(red_flags, 1):
            a(f"| {i} | {rf['flag']} | {rf['value']} | {rf['threshold']} | {rf['severity']} |")
        a("")
        for rf in red_flags:
            a(f"**{rf['flag']}**: {rf['detail']}")
            a("")

        high_flags = [f for f in red_flags if f["severity"] == "HIGH"]
        if len(high_flags) >= 3:
            a("**Recommendation**: Multiple high-severity signals suggest the target's "
              "standalone metrics may not support the deal thesis. Recommend Corp Dev "
              "Manager review before committing to Phase 1 build.")
        else:
            a("**Recommendation**: Review flagged items. Proceed to Steps 5–6; "
              "concentration and assumption validation data will inform the decision.")
        a("")

    # 3. Data Quality
    a("## 3. Data Quality Assessment")
    a("")
    rc = profile.get("row_cleaning", {})
    a(f"- Placeholder rows removed: {rc.get('placeholders_removed', 0)}")
    a(f"- Duplicate rows: {rc.get('duplicate_rows', 0)} ({rc.get('duplicate_severity', 'ok')})")
    if critical_missing:
        a(f"- Critical null rates (>5%): {[m['column'] for m in critical_missing]}")

    # Activity flag
    aft = profile.get("activity_flag_test", {})
    for col, info in aft.items():
        if isinstance(info, dict) and "is_point_in_time" in info:
            status = "point-in-time ✓" if info["is_point_in_time"] else "STATIC (retroactive) ⚠"
            a(f"- Activity flag ({col}): {status}")

    # P&L reconciliation
    recon = profile.get("pl_reconciliation", {})
    wgap = recon.get("weighted_gap_pct")
    if wgap is not None:
        a(f"- **Cube-to-P&L reconciliation**: Weighted gap {wgap:.1%}, "
          f"avg gap {recon.get('avg_gap_pct', 0):.1%} — status: {recon.get('status', 'N/A')}")
        a(f"  - Periods: {recon.get('n_periods_matched', 0)} matched, "
          f"{recon.get('n_periods_cube_only', 0)} cube-only, "
          f"{recon.get('n_periods_pl_only', 0)} PL-only")
        if recon.get("status") in ("not_reconcilable", "partial_period_overlap"):
            a(f"  - ⚠ {recon.get('recommendation', '')}")
    elif recon.get("avg_gap_pct") is not None:
        a(f"- **Cube-to-P&L reconciliation**: Avg gap {recon['avg_gap_pct']:.1%}, "
          f"max gap {recon.get('max_gap_pct', 0):.1%}")
        if recon.get("status") in ("not_reconcilable",):
            a(f"  - ⚠ {recon.get('recommendation', '')}")
    elif recon.get("status") == "no_pl_data":
        a("- Cube-to-P&L reconciliation: not performed (no seller P&L provided)")
    elif recon.get("status") in ("incompatible_periods", "not_reconcilable",
                                  "missing_recon_columns", "empty_seller_pl"):
        a(f"- **Cube-to-P&L reconciliation**: ⚠ FAILED — `{recon.get('status')}`")
        a(f"  - {recon.get('recommendation', 'N/A')}")
    a("")

    # 4. Segmentation
    a("## 4. Segmentation")
    a("")
    a(f"- **Approach**: {segment_report.get('segmentation_approach', 'N/A')}")
    a(f"- **Column**: {segment_report.get('segmentation_column', 'N/A')}")
    a("")
    for stat in segment_report.get("segment_stats", []):
        thin = " ⚠ THIN" if stat.get("thin") else ""
        arpc = stat.get("arpc_gp_median") or stat.get("arpc_rev_median")
        arpc_str = f", ARPC=${arpc:,.0f}" if arpc else ""
        a(f"- **{stat['segment']}**: {stat['logo_count']:,} logos "
          f"({stat['pct_of_total_logos']:.1%}){arpc_str}{thin}")
    a("")

    # 5. Retention
    # Handle both old format (retention.curves) and new (retention_curves, churn_method)
    ret_curves = retention_report.get("retention_curves", {})
    if not ret_curves:
        ret_curves = retention_report.get("retention", {}).get("curves", {})

    if ret_curves:
        a("## 5. Retention Curves")
        a("")

        churn_method = retention_report.get("churn_method", {})
        if churn_method:
            a(f"- **Method**: {churn_method.get('method', 'N/A')} — {churn_method.get('description', '')}")
        else:
            ret = retention_report.get("retention", {})
            a(f"- **Path**: {ret.get('path', 'N/A')} — {ret.get('description', '')}")

        churn_summary = retention_report.get("churn_summary", {})
        if churn_summary:
            a(f"- **Churn rate**: {churn_summary.get('overall_churn_rate', 0):.1%} "
              f"({churn_summary.get('churned_logos', 0):,} churned / "
              f"{churn_summary.get('total_logos', 0):,} total)")
        a("")

        for seg, curve in ret_curves.items():
            if not isinstance(curve, dict):
                continue
            fit = curve.get("parametric_fit", {})
            asymptotic = fit.get("asymptotic_survival")
            r2 = fit.get("r_squared")
            rec = fit.get("recommendation", "N/A")
            a(f"- **{seg}**: asymptotic_survival={asymptotic}, R²={r2}, {rec}")
        a("")

    # Vintage quality diagnostic
    vq = retention_report.get("vintage_quality", {})
    if isinstance(vq, dict) and vq.get("status") not in ("not_computable", "insufficient_cohorts"):
        a("### Cohort Vintage Quality")
        a("")
        era_ranges = vq.get("era_ranges", {})
        if era_ranges:
            for era_name in ["Early", "Middle", "Recent"]:
                er = era_ranges.get(era_name, {})
                if er:
                    a(f"- **{era_name}**: {er.get('start', '?')} — {er.get('end', '?')} "
                      f"({er.get('n_cohorts', '?')} cohorts)")
            a("")

        for seg_label, seg_vq in vq.items():
            if not isinstance(seg_vq, dict) or "verdict" not in seg_vq:
                continue
            verdict = seg_vq["verdict"]
            arrow = {"stable": "→", "improving": "↑", "deteriorating": "↓",
                     "mixed": "↕", "indeterminate": "?"}
            flag = " ⚠" if seg_vq.get("m6_red_flag") else ""
            a(f"- **{seg_label}**: {arrow.get(verdict, '?')} {verdict}{flag}")
            for metric, trend in seg_vq.get("trends", {}).items():
                if isinstance(trend, dict) and trend.get("direction") != "indeterminate":
                    a(f"  - {metric}: {trend.get('early')} → {trend.get('recent')} "
                      f"({trend.get('delta', 0):+.3f})")
        a("")
    elif isinstance(vq, dict) and vq.get("status") == "insufficient_cohorts":
        a("### Cohort Vintage Quality")
        a("")
        a(f"- Indeterminate — {vq.get('reason', 'insufficient cohort data')}")
        a("")

    # Revenue Retention
    rr = retention_report.get("revenue_retention", {})
    if isinstance(rr, dict) and rr.get("status", "").startswith("computed"):
        a("### Cohort Revenue Retention")
        agg_curve = rr.get("aggregate_curve", [])
        if agg_curve:
            latest = agg_curve[-1]
            a(f"- Revenue retention at MOB {latest['mob']} = {latest['revenue_retention']:.1%}")
            a(f"- {latest['n_eligible_cohorts']} eligible cohorts")
        if rr.get("status") == "computed_degraded_first_obs_as_activation":
            a("- **Note**: Using first observation as cohort start (degraded)")
        a("")

    # Revenue Waterfall
    wf_out = retention_report.get("revenue_waterfall", {})
    wf_periods_out = wf_out.get("periods", []) if isinstance(wf_out, dict) else []
    if wf_periods_out:
        wf_label_out = wf_out.get("label", "revenue_waterfall")
        a(f"### {wf_label_out.replace('_', ' ').title()}")
        summary = wf_out.get("summary", {})
        if summary.get("avg_gdr") is not None:
            a(f"- Average monthly GDR: {summary['avg_gdr']:.2%}")
        if summary.get("avg_ndr") is not None:
            a(f"- Average monthly NDR: {summary['avg_ndr']:.2%}")
        a(f"- Months analyzed: {len(wf_periods_out)}")
        a("")

    # 6. Unit Economics
    a("## 6. Unit Economics")
    a("")
    for seg, info in ltv_data.items():
        emp = info.get("empirical_ltv")
        perp = info.get("perpetuity_ltv")
        gap = info.get("gap_ratio")
        emp_str = f"${emp:,.0f}" if emp else "N/A"
        perp_str = f"${perp:,.0f}" if perp else "N/A"
        gap_str = f" ({gap}x gap)" if gap else ""
        a(f"- **{seg}**: Empirical LTV={emp_str}, Perpetuity LTV={perp_str}{gap_str}")
    a("")

    # 7. Concentration
    a("## 7. Concentration & Risk")
    a("")
    conc = concentration_report.get("overall_concentration", {})
    if "percentile_shares" in conc:
        for pct_label, info in conc["percentile_shares"].items():
            a(f"- **{pct_label}**: {info['share']:.1%} ({info['n_logos']:,} logos)")
        if conc.get("gini_coefficient"):
            a(f"- Gini coefficient: {conc['gini_coefficient']}")
    a("")

    # 8. Assumption Validation
    if aggressive:
        a("## 8. IC Discussion Items (Aggressive Assumptions)")
        a("")
        for p in aggressive:
            a(f"- **{p['parameter']}**: Model assumes {p['assumed_value']}, "
              f"data shows {p['empirical_value']}. Source: {p.get('source', 'N/A')}")
        a("")
    if red_flags:
        if not aggressive:
            a("## 8. IC Discussion Items")
            a("")
        a("### Red Flag Triggers Cross-Reference")
        a("")
        for rf in red_flags:
            a(f"- [{rf['severity']}] **{rf['flag']}**: {rf['value']}")
        a("")

    # 9. Open Questions
    a("## 9. Open Questions for Corp Dev Manager")
    a("")
    thin_segs = [s for s in segment_report.get("segment_stats", []) if s.get("thin")]
    if thin_segs:
        a(f"- {len(thin_segs)} thin segments — merge or keep separate?")
    churn_method_info = retention_report.get("churn_method", {})
    if churn_method_info.get("method") == "static_flag_proxy":
        a("- Activity flag is retroactive — request point-in-time data?")
    if any(info.get("gap_ratio", 0) > 3.0 for info in ltv_data.values()):
        a("- LTV perpetuity method significantly overstates — which method for IC deck?")
    # Vintage quality questions
    vq = retention_report.get("vintage_quality", {})
    for seg_label, seg_vq in vq.items():
        if isinstance(seg_vq, dict) and seg_vq.get("verdict") == "deteriorating":
            a(f"- Cohort vintage quality is deteriorating ({seg_label}) — "
              "use Recent-era or blended retention for base case?")
            break
    # Reconciliation questions
    recon = profile.get("pl_reconciliation", {})
    if recon.get("threshold") in ("elevated", "stop"):
        a(f"- Cube-to-P&L gap is {recon.get('avg_gap_pct', 0):.1%} — "
          "what revenue is excluded from the cube?")
    if red_flags:
        a("- Red flag(s) fired — kill/continue decision needed before Phase 1")
    a("- Are there additional seller model assumptions to validate?")
    a("")

    # 10. Appendix
    a("## 10. Appendix: Schema Mapping")
    a("")
    schema_detail = profile.get("classification_detail", {})
    if schema_detail:
        a("| Column | Category | Method | Confidence |")
        a("|--------|----------|--------|------------|")
        for col, detail in schema_detail.items():
            cat = detail.get("category", "unknown")
            method = detail.get("method", "N/A")
            conf = detail.get("confidence", "N/A")
            a(f"| {col} | {cat} | {method} | {conf} |")
    else:
        a("Schema classification detail not available in profile.")
    a("")
    a(f"- Cube fingerprint: SHA256 {profile.get('file_hash', 'N/A')}")
    a("")

    a("---")
    a(f"*Cube Analysis Report — Phase 0.5 | {datetime.now().strftime('%Y-%m-%d')}*")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Master pipeline
# ---------------------------------------------------------------------------

def run_output_assembly(
    profile: dict,
    segment_report: dict,
    retention_report: dict,
    unit_econ_report: dict,
    concentration_report: dict,
    seller_assumptions: dict = None,
    deal_name: str = "[Deal Name]",
    output_dir: str = ".",
) -> dict:
    """Assemble Calibration Tab and Cube Analysis Report."""
    report = OrderedDict()

    # Check upstream intake gates
    upstream_gates_failed = not profile.get("gates", {}).get("ALL_GATES_PASS", False)
    if upstream_gates_failed:
        print("⚠ Upstream intake gates FAILED — output assembly proceeding "
              "for review but ALL_GATES_PASS will be forced False.")

    # Early Red Flag Checkpoint
    print("Early Red Flag Checkpoint...")
    red_flags = evaluate_red_flags(
        profile, retention_report, unit_econ_report, concentration_report,
    )
    report["red_flags"] = red_flags
    if red_flags:
        high_count = sum(1 for f in red_flags if f["severity"] == "HIGH")
        print(f"  ⚠ {len(red_flags)} flag(s) fired ({high_count} HIGH severity)")
        for rf in red_flags:
            print(f"    [{rf['severity']}] {rf['flag']}: {rf['value']}")
        if high_count >= 3:
            print("  → Multiple HIGH flags — recommend Corp Dev Manager review before Phase 1")
    else:
        print("  ✓ No red flags — proceed.")

    # Step 6: Validation pairs
    print("\nStep 6: Building assumption validation pairs...")
    validation_pairs = build_validation_pairs(
        segment_report, retention_report, unit_econ_report,
        concentration_report, seller_assumptions,
    )
    report["validation_pairs"] = validation_pairs

    aggressive = [p for p in validation_pairs if p.get("flag") == "Aggressive"]
    aligned = [p for p in validation_pairs if p.get("flag") == "Aligned"]
    print(f"  {len(validation_pairs)} pairs: {len(aggressive)} Aggressive, "
          f"{len(aligned)} Aligned")

    # Write Calibration Tab
    print("\nWriting Calibration Tab (Excel)...")
    wb = Workbook()
    write_calibration_tab(
        wb, profile, segment_report, retention_report,
        unit_econ_report, concentration_report, validation_pairs,
    )

    os.makedirs(output_dir, exist_ok=True)
    xlsx_path = os.path.join(output_dir, "calibration.xlsx")
    wb.save(xlsx_path)
    print(f"  Saved: {xlsx_path}")

    # Write Cube Analysis Report
    print("\nWriting Cube Analysis Report (markdown)...")
    md_content = write_analysis_report(
        profile, segment_report, retention_report,
        unit_econ_report, concentration_report, validation_pairs,
        red_flags=red_flags,
        deal_name=deal_name,
    )

    md_path = os.path.join(output_dir, "cube_analysis_report.md")
    with open(md_path, "w") as f:
        f.write(md_content)
    print(f"  Saved: {md_path}")

    # Gate evaluation
    print("\nStep 6 Gate evaluation...")
    gates = OrderedDict()
    gates["upstream_intake_gates_passed"] = not upstream_gates_failed
    gates["validation_pairs_built"] = bool(validation_pairs)
    gates["calibration_tab_written"] = os.path.exists(xlsx_path)
    gates["analysis_report_written"] = os.path.exists(md_path)
    gates["aggressive_flags_documented"] = (
        not aggressive
        or "IC Discussion" in md_content
    )
    gates["red_flag_checkpoint_evaluated"] = True  # Always true — we ran evaluate_red_flags
    gates["red_flags_documented"] = (
        not red_flags
        or "Red Flag Assessment" in md_content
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
        description="Phase 0.5 Step 6: Assumption Validation & Output Assembly",
    )
    parser.add_argument("--profile", required=True, help="Path to cube_profile.json")
    parser.add_argument("--segments", required=True, help="Path to segment_report.json")
    parser.add_argument("--retention", required=True, help="Path to retention_report.json")
    parser.add_argument("--unit-econ", required=True, help="Path to unit_econ_report.json")
    parser.add_argument("--concentration", required=True, help="Path to concentration_report.json")
    parser.add_argument("--seller-assumptions", default=None,
                        help="Path to seller model assumptions JSON (optional)")
    parser.add_argument("--deal-name", default="[Deal Name]", help="Deal name for report header")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")

    args = parser.parse_args()

    with open(args.profile) as f:
        profile = json.load(f)
    with open(args.segments) as f:
        segment_report = json.load(f)
    with open(args.retention) as f:
        retention_report = json.load(f)
    with open(args.unit_econ) as f:
        unit_econ_report = json.load(f)
    with open(args.concentration) as f:
        concentration_report = json.load(f)

    seller_assumptions = None
    if args.seller_assumptions:
        with open(args.seller_assumptions) as f:
            seller_assumptions = json.load(f)

    report = run_output_assembly(
        profile, segment_report, retention_report,
        unit_econ_report, concentration_report,
        seller_assumptions=seller_assumptions,
        deal_name=args.deal_name,
        output_dir=args.output_dir,
    )

    report_path = os.path.join(args.output_dir, "output_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nOutput assembly report saved: {report_path}")


if __name__ == "__main__":
    main()
