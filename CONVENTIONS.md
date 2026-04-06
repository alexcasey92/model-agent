# Model Formatting Conventions — Quick Reference

> One-page reference for anyone editing an Acquirer Corp Dev acquisition model.
> Applies to every cell in every Acquirer-layer tab. No exceptions.

## Cell Color Standard (IB Convention)

| What's In The Cell | Font Color | Hex | How to Tell |
|--------------------|------------|-----|-------------|
| A number you typed in | **Blue** | `#0000FF` | It's a hardcoded value, not a formula |
| A formula referencing this tab only | **Black** | `#000000` | All cell refs are on the same sheet |
| A formula pulling from another tab | **Green** | `#008000` | At least one ref points to a different sheet |
| A key assumption | Yellow fill | `#FFFF00` | Applied on top of font color (blue + yellow fill = hardcoded key assumption) |
| Section headers | Bold, no color | — | Row labels for major sections |

**Why this matters:** When reviewing a model, color tells you instantly whether a number is an input (blue), a calculation (black), or a cross-sheet link (green). If you see a blue number in a cell that should be a formula, that's a hardcode that needs to be fixed.

## Number Formats

| Type | Format | Example | Notes |
|------|--------|---------|-------|
| Dollars ($M) | `#,##0` | 1,234 or (56) | Units in column header, not in cell |
| Dollars ($K) | `#,##0` | 4,500 or (200) | Integration_Costs uses $K |
| Percentages | `0.0%` | 12.3% | One decimal place |
| Multiples | `0.0x` | 15.2x | One decimal place |
| Counts | `#,##0` | 5,576 | Customer counts, logo counts |
| Zero values | `"-"` | — | Not blank, not 0 |

## Negatives

**Parentheses, always.** Never minus signs.

| Right | Wrong |
|-------|-------|
| (30) | -30 |
| ($30M) | -$30M |
| ($30) | $(30) |

Dollar sign goes inside the parentheses: `($30)` not `$(30)`.

## Sign Convention

| Line Item | Sign in Detailed_PL | Sign in Integration_Costs |
|-----------|---------------------|---------------------------|
| Revenue | Positive | — |
| COGS / OpEx | **Negative** | — |
| GP / EBITDA / BUC | Positive (or negative in parens during loss periods) | — |
| Integration costs | **Negative** (imported with sign-flip) | **Positive** (stored as absolutes) |
| UFCF | Positive (or negative in parens) | — |

**The sign-flip rule:** Integration_Costs stores all costs as positive numbers for readability. Detailed_PL imports them with `× -1`. If you're editing Integration_Costs, enter costs as positive. If you're editing Detailed_PL, costs should be negative (in parentheses).

## Units

- P&L figures: **$M** (or local currency M) unless labeled otherwise
- Integration_Costs: **$K** (thousands) — more granular for line-item planning
- Per-customer metrics: **actual dollars** (not millions/thousands)
- Units go in **column headers** (e.g., "FY27 ($M)"), never inline in cells

## Key Structural Rules

**Control_Toggle is the single source of truth.** Every hardcoded assumption lives here or links here. No other tab contains hardcoded assumptions. If you need to change an assumption, change it in Control_Toggle — not in the downstream tab.

**CHOOSE() architecture:** All scenario-dependent values use `CHOOSE($B$2, case1, case2, case3, ...)`. Switching scenarios = changing one cell (B2). Never hardcode scenario-specific values outside CHOOSE() formulas.

**Dynamic_Time bridge:** The acquirer's FY start month is configurable. Seller models are usually calendar year. For an Aug-start FY, the bridge converts 5 months of CY_N (Aug–Dec) + 7 months of CY_N+1 (Jan–Jul) = FY_N+1.

**BU Impact** is the primary valuation metric. Pre-Integration EBITDA + Integration Costs (where costs are negative), net of GAAP-only deal costs (acct 80016). This is what IC evaluates.

## If You're Editing the Model

1. **Don't break formula links.** If you insert or delete rows/columns, check that formulas in other tabs still point to the right cells.
2. **Match the color standard.** If you type a number, make it blue. If you write a formula, make it black (same-sheet) or green (cross-sheet).
3. **Use parentheses for negatives.** Never minus signs.
4. **Put assumptions in Control_Toggle.** Don't hardcode a growth rate in a downstream tab — link it to Control_Toggle.
5. **Don't edit Calibration.** It's a reference tab from the cube analysis. If you disagree with a calibration value, override it via Control_Toggle, not by editing Calibration directly.
6. **Note what you changed.** When handing the model back for the next agent session, a quick note ("I added two rows to Integration_Costs for a new line item and adjusted the penetration ramp in Control_Toggle") saves significant re-orientation time.

---

*Quick Reference — Acquirer Corp Dev M&A Model Conventions*
*Source: Model Spec v1.3, Section A2*
