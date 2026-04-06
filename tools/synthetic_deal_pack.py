#!/usr/bin/env python3
"""
synthetic_deal_pack.py — Repo-owned synthetic deal pack generator.

Creates a safe, self-contained deal pack that teammates can use to rehearse
the normal Planner / Phase 0 / Phase 0.5 workflow without any real deal data.

Outputs:
  - seller workbook (.xlsx)
  - customer cube (.csv)
  - seller assumptions (.json)
  - deal brief (.md)
  - planner kickoff prompt (.md)
"""

from __future__ import annotations

import json
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


PACK_SLUG = "project_aurora"
DEFAULT_SEED = 20260330
DEFAULT_LOGOS = 180
DEFAULT_MONTHS = 18

SCHEMA_OVERRIDE = OrderedDict(
    [
        ("identifier", ["customer_id"]),
        ("temporal", ["month"]),
        ("segment", ["customer_segment"]),
        ("revenue", ["revenue"]),
        ("profit", ["gross_profit"]),
        ("status", ["is_active"]),
    ]
)

CONTEXT = OrderedDict(
    [
        ("codename", "Project Aurora"),
        ("target_name", "LumenFlow"),
        (
            "description",
            "Synthetic SMB SaaS platform for field-service businesses with "
            "subscription revenue, modest seat expansion, and improving gross margin.",
        ),
        ("buyer_bu", "Business Unit A"),
        ("advisor", "Synthetic Advisory Partners"),
        ("archetypes", ["SaaS / Subscription"]),
        ("cross_sell_base", "[Core Product]"),
        ("cube_available", "Yes"),
        ("start_month", "2024-01-01"),
        ("n_months", DEFAULT_MONTHS),
        ("n_logos", DEFAULT_LOGOS),
        (
            "usage_note",
            "This pack is fully synthetic. Safe for onboarding, demos, "
            "prompt testing, and process rehearsal.",
        ),
    ]
)


def find_repo_root() -> Path:
    current = Path(__file__).resolve().parent
    for _ in range(5):
        if (current / "CLAUDE.md").exists():
            return current
        current = current.parent
    raise RuntimeError("Could not locate repo root from synthetic_deal_pack.py")


def default_pack_dir(repo_root: Path | None = None) -> Path:
    repo_root = repo_root or find_repo_root()
    return repo_root / "examples" / "synthetic_deal"


def build_synthetic_cube(
    seed: int = DEFAULT_SEED,
    n_logos: int = DEFAULT_LOGOS,
    n_months: int = DEFAULT_MONTHS,
) -> pd.DataFrame:
    """Build a deterministic long-format monthly SaaS cube."""
    rng = np.random.default_rng(seed)
    months = pd.date_range(CONTEXT["start_month"], periods=n_months, freq="MS")
    segments = ["SMB", "Enterprise"]

    rows = []
    for idx in range(n_logos):
        segment = segments[idx % len(segments)]
        signup_idx = int(rng.integers(0, 6))
        churn_probability = 0.25 if segment == "SMB" else 0.12
        churn_idx = None
        latest_churn_start = signup_idx + 4
        if latest_churn_start < n_months and rng.random() < churn_probability:
            churn_idx = int(rng.integers(signup_idx + 4, n_months + 1))
            churn_idx = min(churn_idx, n_months)

        signup_month = months[signup_idx]
        base_revenue = 285 if segment == "SMB" else 930
        base_margin = 0.74 if segment == "SMB" else 0.81

        for month_idx, month in enumerate(months):
            if month_idx < signup_idx:
                continue

            active = churn_idx is None or month_idx < churn_idx
            months_live = month_idx - signup_idx
            trend = 1.0 + (0.012 if segment == "SMB" else 0.009) * months_live
            season = 1.0 + 0.025 * np.sin((month_idx % 12) / 12 * 2 * np.pi)
            revenue_noise = rng.normal(1.0, 0.05)
            margin_noise = rng.normal(1.0, 0.015)

            revenue = 0.0
            gross_profit = 0.0
            if active:
                revenue = max(0.0, base_revenue * trend * season * revenue_noise)
                gross_profit = max(0.0, revenue * base_margin * margin_noise)

            rows.append(
                OrderedDict(
                    [
                        ("customer_id", f"CUST_{idx + 1:04d}"),
                        ("month", month.strftime("%Y-%m-%d")),
                        ("signup_date", signup_month.strftime("%Y-%m-%d")),
                        ("customer_segment", segment),
                        ("revenue", round(revenue, 2)),
                        ("gross_profit", round(gross_profit, 2)),
                        ("is_active", str(bool(active)).lower()),
                    ]
                )
            )

    return pd.DataFrame(rows)


def build_seller_assumptions(cube_df: pd.DataFrame) -> OrderedDict:
    """Create plausible seller assumptions for calibration validation pairs."""
    active_df = cube_df[cube_df["revenue"] > 0].copy()
    assumptions = OrderedDict()

    for segment in ["SMB", "Enterprise"]:
        seg_df = active_df[active_df["customer_segment"] == segment]
        monthly_logo_avg = seg_df.groupby("month")["customer_id"].nunique().mean()
        monthly_rev_avg = seg_df.groupby("month")["revenue"].sum().mean()
        observed_arpc = monthly_rev_avg / monthly_logo_avg if monthly_logo_avg else 0
        assumptions[f"{segment} ARPC"] = round(observed_arpc * 1.04, 2)

    assumptions["SMB churn"] = 0.034
    assumptions["Enterprise churn"] = 0.016
    assumptions["SMB LTV"] = 9800
    assumptions["Enterprise LTV"] = 38200
    assumptions["logo growth"] = 0.11
    return assumptions


def build_monthly_pl(cube_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate cube data into a seller-style monthly P&L."""
    active_logos = cube_df[cube_df["revenue"] > 0].groupby("month")["customer_id"].nunique()
    monthly = (
        cube_df.groupby("month", as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .sort_values("month")
    )
    monthly["active_logos"] = monthly["month"].map(active_logos).fillna(0).astype(int)
    monthly["cogs"] = monthly["revenue"] - monthly["gross_profit"]
    monthly["opex"] = (monthly["revenue"] * 0.38 + 22000).round(2)
    monthly["ebitda"] = (monthly["gross_profit"] - monthly["opex"]).round(2)
    monthly["arpc"] = (
        monthly["revenue"] / monthly["active_logos"].replace({0: np.nan})
    ).fillna(0).round(2)
    monthly["gross_margin_pct"] = (
        monthly["gross_profit"] / monthly["revenue"].replace({0: np.nan})
    ).fillna(0).round(4)
    return monthly


def _style_header(ws, row: int, end_col: int) -> None:
    fill = PatternFill(fill_type="solid", fgColor="D9E8FB")
    bold = Font(bold=True)
    for col in range(1, end_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = fill
        cell.font = bold


def write_seller_model(path: Path, monthly_pl: pd.DataFrame) -> None:
    """Write a small synthetic seller workbook."""
    wb = Workbook()
    overview = wb.active
    overview.title = "Deal_Overview"
    overview["A1"] = "Project Aurora"
    overview["A2"] = "Synthetic seller model for repo-owned onboarding and testing."
    overview["A4"] = "Target"
    overview["B4"] = CONTEXT["target_name"]
    overview["A5"] = "Business"
    overview["B5"] = CONTEXT["description"]
    overview["A6"] = "Buyer BU"
    overview["B6"] = CONTEXT["buyer_bu"]
    overview["A7"] = "Cross-sell base"
    overview["B7"] = CONTEXT["cross_sell_base"]

    drivers = wb.create_sheet("Drivers")
    drivers["A1"] = "Metric"
    drivers["B1"] = "Value"
    _style_header(drivers, 1, 2)
    driver_rows = [
        ("Base SMB monthly revenue", 285),
        ("Base Enterprise monthly revenue", 930),
        ("SMB gross margin", 0.74),
        ("Enterprise gross margin", 0.81),
        ("Annual logo growth target", 0.11),
        ("Cross-sell uplift assumption", 0.08),
    ]
    for row_idx, (label, value) in enumerate(driver_rows, start=2):
        drivers[f"A{row_idx}"] = label
        drivers[f"B{row_idx}"] = value

    summary = wb.create_sheet("Summary P&L")
    bridge = wb.create_sheet("Revenue_Bridge")

    month_headers = [pd.Timestamp(m).strftime("%b-%y") for m in monthly_pl["month"]]

    summary["A1"] = "Line Item"
    bridge["A1"] = "Metric"
    for col_idx, header in enumerate(month_headers, start=2):
        summary.cell(row=1, column=col_idx, value=header)
        bridge.cell(row=1, column=col_idx, value=header)
    _style_header(summary, 1, len(month_headers) + 1)
    _style_header(bridge, 1, len(month_headers) + 1)

    line_map = OrderedDict(
        [
            ("Total Revenue", "revenue"),
            ("Cost of Revenue", "cogs"),
            ("Gross Profit", "gross_profit"),
            ("Operating Expenses", "opex"),
            ("EBITDA", "ebitda"),
        ]
    )

    for row_idx, (label, key) in enumerate(line_map.items(), start=2):
        summary.cell(row=row_idx, column=1, value=label)
        for col_idx, value in enumerate(monthly_pl[key], start=2):
            summary.cell(row=row_idx, column=col_idx, value=round(float(value), 2))

    bridge_rows = OrderedDict(
        [
            ("Active Logos", None),
            ("ARPC", None),
            ("Gross Margin %", None),
            ("Revenue Growth vs Prior Month", "formula"),
        ]
    )
    for row_idx, label in enumerate(bridge_rows.keys(), start=2):
        bridge.cell(row=row_idx, column=1, value=label)

    for col_idx, (_, row) in enumerate(monthly_pl.iterrows(), start=2):
        bridge.cell(row=2, column=col_idx, value=int(row["active_logos"]))
        bridge.cell(row=3, column=col_idx, value=f"='Summary P&L'!{_col(col_idx)}2/{_col(col_idx)}2")
        bridge.cell(row=4, column=col_idx, value=f"=IF('Summary P&L'!{_col(col_idx)}2=0,0,'Summary P&L'!{_col(col_idx)}4/'Summary P&L'!{_col(col_idx)}2)")
        if col_idx == 2:
            bridge.cell(row=5, column=col_idx, value=0)
        else:
            prev_col = _col(col_idx - 1)
            cur_col = _col(col_idx)
            bridge.cell(row=5, column=col_idx, value=f"=IF({prev_col}2=0,0,{cur_col}2/{prev_col}2-1)")

    for ws in (overview, drivers, summary, bridge):
        ws.freeze_panes = "B2"

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _col(index: int) -> str:
    """1-based Excel column index to letter."""
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def write_markdown_docs(
    pack_dir: Path,
    cube_path: Path,
    seller_model_path: Path,
    assumptions_path: Path,
    schema_override_path: Path,
) -> None:
    """Write the synthetic deal brief and kickoff prompt."""
    brief = f"""# {CONTEXT['codename']} — Synthetic Deal Brief

## Purpose

Use this pack to test the normal Planner workflow with safe synthetic data.
Nothing in this folder is derived from a real deal.

## Files To Attach

- `{seller_model_path.name}` — synthetic seller workbook for Phase 0
- `{cube_path.name}` — synthetic long-format monthly customer cube for Phase 0.5
- `{schema_override_path.name}` — deterministic schema mapping for local tool runs

## Deal Context

- Codename: {CONTEXT['codename']}
- Target: {CONTEXT['target_name']}
- Buyer BU: {CONTEXT['buyer_bu']}
- Advisor: {CONTEXT['advisor']}
- Archetype: {", ".join(CONTEXT['archetypes'])}
- Cross-sell base: {CONTEXT['cross_sell_base']}
- Cube available: {CONTEXT['cube_available']}

## Expected Use

1. Start a Planner session.
2. Paste the kickoff prompt from `planner_kickoff_prompt.md`.
3. Attach the synthetic seller workbook and cube.
4. Run the usual workflow exactly as if this were a real deal.

## Notes

- The cube is long-format monthly and should run end-to-end through the Phase 0.5 tools.
- Seller assumptions for Calibration Section 6 live in `{assumptions_path.name}`.
- A stable local-tool schema override lives in `{schema_override_path.name}`.
- For local verification outside an agent session, run `python3 tools/run_synthetic_deal_flow.py`.
"""

    kickoff = f"""I'm starting a new synthetic test deal. Here are the parameters:

- **Codename**: {CONTEXT['codename']}
- **Target**: {CONTEXT['target_name']}
- **What they do**: {CONTEXT['description']}
- **Buyer BU**: {CONTEXT['buyer_bu']}
- **Seller's advisor**: {CONTEXT['advisor']}
- **Economic archetype(s)**: {", ".join(CONTEXT['archetypes'])}
- **Cross-sell base**: {CONTEXT['cross_sell_base']}
- **Customer cube available?**: {CONTEXT['cube_available']}
- **Seller model attached**: `{seller_model_path.name}`
- **Customer cube attached**: `{cube_path.name}`

This is synthetic repo-owned test data. Use the standard Planner workflow, but treat the files as a dry run for onboarding and process rehearsal rather than a live deal.
"""

    (pack_dir / "synthetic_deal_brief.md").write_text(brief)
    (pack_dir / "planner_kickoff_prompt.md").write_text(kickoff)


def generate_pack(
    pack_dir: Path | None = None,
    *,
    seed: int = DEFAULT_SEED,
    n_logos: int = DEFAULT_LOGOS,
    n_months: int = DEFAULT_MONTHS,
) -> dict:
    """Generate the full synthetic deal pack and return created paths."""
    repo_root = find_repo_root()
    pack_dir = pack_dir or default_pack_dir(repo_root)
    inputs_dir = pack_dir / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)

    cube_df = build_synthetic_cube(seed=seed, n_logos=n_logos, n_months=n_months)
    monthly_pl = build_monthly_pl(cube_df)
    seller_assumptions = build_seller_assumptions(cube_df)

    cube_path = inputs_dir / f"{PACK_SLUG}_customer_cube.csv"
    cube_df.to_csv(cube_path, index=False)

    seller_model_path = inputs_dir / f"{PACK_SLUG}_seller_model.xlsx"
    write_seller_model(seller_model_path, monthly_pl)

    assumptions_path = pack_dir / "seller_assumptions.json"
    assumptions_path.write_text(json.dumps(seller_assumptions, indent=2))

    schema_override_path = pack_dir / "schema_override.json"
    schema_override_path.write_text(json.dumps(SCHEMA_OVERRIDE, indent=2))

    context_path = pack_dir / "deal_context.json"
    context_path.write_text(json.dumps(CONTEXT, indent=2))

    write_markdown_docs(
        pack_dir,
        cube_path,
        seller_model_path,
        assumptions_path,
        schema_override_path,
    )

    return {
        "pack_dir": str(pack_dir),
        "cube_path": str(cube_path),
        "seller_model_path": str(seller_model_path),
        "seller_assumptions_path": str(assumptions_path),
        "schema_override_path": str(schema_override_path),
        "deal_context_path": str(context_path),
    }


def main() -> int:
    paths = generate_pack()
    print(json.dumps(paths, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
