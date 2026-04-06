# [AcquirerCo] Corp Dev — Acquisition Model Specification
## Reference Architecture for AI-Assisted M&A Financial Models

**Version**: 1.3
**Author**: Corp Dev Team
**Template Lineage**: Project Crown (UK payments) → a prior deal (US B2B fintech) → Project Finish (US SaaS/CRM)
**Last Updated**: 2026-03-26

---

## Purpose

This document defines the reference architecture for all acquisition models built by Acquirer Corp Dev. It serves three functions:

1. **For Corp Dev Managers**: The canonical spec for what a finished model must contain, how tabs connect, and what formatting/sign conventions to follow.
2. **For AI agents**: The system-of-record that Planner and Builder agents reference when constructing or auditing model tabs. If it's not in this spec, the agent doesn't assume it.
3. **For IC reviewers**: A map of the model's logic chain so Directors, VPs, and EVPs can trace any output back to its source assumptions.

The spec is organized into two layers: the **Acquirer Constant Layer** (tabs, conventions, and structures that are identical across every deal) and the **Seller Model Interface** (how to ingest, validate, and wrap whatever model the target's advisors provide).

---

## PART A: ACQUIRER CONSTANT LAYER

These tabs, conventions, and structures are deal-agnostic. They apply whether the target is SaaS, payments, banking, lending, or any other business model. The Acquirer layer wraps the seller's forecast model and produces Acquirer-basis financials.

### A1. Tab Architecture

The Acquirer layer consists of seven core tabs plus three supporting tabs (Calibration, BUC Output, Unit Economics Dashboard) that form a dependency chain. Every deal model must include the seven core tabs; the three supporting tabs are included in all new builds and recommended for existing models. Tabs are built in order — each tab's inputs must be complete before the next tab is started.

```
Dynamic_Time → Control_Toggle → Calibration → [Archetype Revenue Engine] → Integration_Costs → Detailed_PL → BUC_Output → DCF → UE_Dashboard
     │                │              │                    │                        │                  │             │         │           │
  FY/CY map       Scenarios &    Empirical basis     Archetype-specific        Deal expense       Combined     BUC bridge  Valuation  Per-channel
  + col refs      all assumptions from cube analysis   revenue build             8Q window          P&L + UFCF   for IC      5yr + 10yr unit econ
```

For SaaS deals, the Archetype Revenue Engine is: **Segment Cohort Tabs → Revenue Aggregation → Model Consolidation**.

For Payments/Deposits deals, it remains: **Synergy_Forecast → Synergy_Waterfall**.

**Tab numbering convention**: Tabs 1–2 (Control_Toggle, Dynamic_Time) and Tabs 5–10 (Integration_Costs through UE_Dashboard) are fixed across all archetypes. The Archetype Revenue Engine tabs replace the Tab 3–4 slot positionally and are numbered at the builder's discretion based on the number of segments and consolidation layers required. For Payments/Deposits deals, this is exactly two tabs (Synergy_Forecast = Tab 3, Synergy_Waterfall = Tab 4). For SaaS deals, it may be N segment cohort tabs + Summary + Revenue + Model — the builder assigns sequential numbers starting from Tab 3.

#### Tab 1: Control_Toggle

The single source of truth for all model assumptions. Every hardcoded input in the model lives here or links here. No other tab contains hardcoded assumptions.

**Required Sections** (in order):
- **Scenario Toggle** (Row 2): CHOOSE-based switch. Minimum 3 cases: Seller's management case, Acquirer base case, Acquirer downside. Additional cases (street consensus, upside) are deal-specific.
- **Synergy Switch** (Row 3): Binary ON/OFF for Acquirer cross-sell synergies. Must be independently toggleable from scenario selection.
- **Display Currency** (Row 4): Native currency of seller model. USD for US targets, GBP/EUR/etc. for international.
- **Period View Toggle** (Row 5): FY (Acquirer fiscal year) or CY (seller native). Controls display labels only — underlying data is always stored in both bases.
- **Time & Deal Parameters**: Close date, stub months, forecast horizon, first full FY post-close.
- **Synergy Parameters**: Acquirer cross-sell base definition (deal-specific — could be core product subscribers, secondary platform users, adjacent product accounts, etc.), penetration rates (per scenario), base size, growth rate, gross margin assumption, volume driver assumptions (deposits, spend, subscriptions, leads, etc.). All linked from here to Synergy_Forecast.
- **Standalone Parameters**: Summary of seller model's key metrics — customer count, revenue, GP, growth trajectory. These are *display-only summaries* that reference the seller model; they don't drive calculations.
- **Rate Sensitivity**: SOFR (or equivalent rate) override toggle, manual rate input, basis-point shock. Only relevant for rate-sensitive business models (deposits, lending).
- **Segment Mix Override**: Toggle to override seller's segment projections with manual assumptions. Useful when seller's mix assumptions are questionable.
- **Incremental Business Line Toggles**: Individual ON/OFF switches for each of the seller's product lines. Allows IC to evaluate the deal with/without speculative revenue streams.
- **Acquirer Expense Allocation**: Org mapping (deal-specific — maps to Acquirer's business unit structure), integration cost source toggle (detailed vs. % of revenue), integration window (8Q standard), retention RSU duration (3yr standard), deal costs treatment (GAAP-only, acct 80016).
- **Synergy OpEx Parameters**: Toggle between three modes — (0) 100% GP→EBITDA passthrough, (1) % of synergy revenue, (2) headcount-driven. Mode 0 for early-stage analysis, switch to 1 or 2 as integration planning matures.
- **Deal Dashboard**: Live summary pulling from Detailed_PL — revenue, GP, EBITDA, BU Impact, UFCF, customer metrics, per-customer economics. This is the "at a glance" panel that should match the IC deck's key metrics exactly.
- **Model Information Block**: Version, date, currency, FY definition, tab count, author, source model reference.

**Key Design Principle**: The CHOOSE() architecture. All scenario-dependent values use `CHOOSE(B2, case1, case2, case3, ...)` where B2 is the active scenario toggle. This means switching scenarios is a single cell change that propagates everywhere. Agents must NEVER hardcode scenario-specific values outside of CHOOSE() formulas.

#### Tab 2: Dynamic_Time

Maps the seller model's time periods to Acquirer fiscal years. This is the bridge between "the seller model thinks in calendar-year months" and "the acquirer reports on its own fiscal-year cadence."

**Required Sections**:
- **Deal Parameters**: Close date, FY start month (8=August), stub months, first full FY.
- **Monthly Time Map**: Every post-close month indexed with: calendar date, Acquirer FY, FY label, FY month number, CY, days in month, stub flag.
- **Column Mapping Table**: Maps each Acquirer FY to the seller model's column range. Example: "FY27 = Aug 2026 – Jul 2027 = seller model columns AG–AR." This is the critical reference when building SUM formulas in Detailed_PL.

**Why This Tab Exists**: Seller models are almost always calendar-year (Jan–Dec). The acquirer's FY start month is configurable. Every revenue, cost, and cash flow number must be re-aggregated on the acquirer's basis. Without this map, the SUM() ranges in Detailed_PL would be wrong. For an Aug-start FY, the bridge is 5 months of CY_N + 7 months of CY_N+1 = FY_N+1.

#### Tab 3: Synergy_Forecast

The monthly-granularity cross-sell revenue engine. This is where the actual synergy math lives — every customer, balance, spend, and revenue calculation at the monthly level.

**Required Sections**:
- **Assumptions Block**: All inputs linked to Control_Toggle. No hardcoded values.
- **Monthly Customer Build**: Acquirer installed base (deal-specific — e.g., core product subscribers, secondary platform users) × penetration rate × synergy switch = synergy customers per month. Penetration rates ramp according to the scenario-dependent schedule from Control_Toggle. Typically 55+ columns covering the post-close forecast horizon.
- **Monthly Revenue Build by Product**: For each cross-sellable product, compute at the monthly level: synergy customers × deal-specific volume driver (deposits, spend, subscriptions, ad impressions, leads, seats, transactions) × take rate or unit price = revenue. Monthly granularity captures seasonality, ramp timing, and the precise CY-to-FY aggregation required by Dynamic_Time.
- **Monthly Synergy GP**: Revenue × synergy margin assumption, computed monthly.
- **Monthly Synergy OpEx** (if toggled on): S&M, R&D, G&A allocations against synergy revenue, monthly.
- **FY Aggregation Summary Rows**: At the bottom of the tab, SUM() rows that aggregate monthly columns into Acquirer FY periods using Dynamic_Time column mapping. These summary rows are what Synergy_Waterfall references.

**Why Monthly**: CY→FY bridges require monthly precision. If synergy revenue starts in Aug 2026 (FY27 month 1) but the penetration rate ramps quarterly, the annual summary would miss the intra-year timing. Monthly also enables the Detailed_PL to pull precise stub-period values (e.g., 2 months of synergy in a Jun–Jul stub).

#### Tab 4: Synergy_Waterfall

The annual/FY summary of the synergy P&L. This tab presents the cross-sell story in a format readable by IC reviewers — annual periods, clean layout, unit economics.

**Required Sections**:
- **Assumptions Block**: All inputs linked to Control_Toggle (mirrored from Synergy_Forecast for readability). No hardcoded values.
- **Annual Customer Build**: Acquirer installed base × penetration rate × synergy switch = synergy customers per annual period. These should reconcile exactly to the FY aggregation rows in Synergy_Forecast.
- **Annual Revenue Build by Product**: For each cross-sellable product: volume driver × take rate = revenue. Annual figures that match the Synergy_Forecast monthly rollups.
- **Synergy P&L Summary**: Total synergy GR, GP (at synergy margin assumption), synergy OpEx (if applicable), synergy EBITDA contribution.
- **Unit Economics**: Per-synergy-customer metrics — revenue/customer, GP/customer, and deal-specific volume metrics (e.g., deposit balance/customer, spend/customer, subscriptions/customer, leads/customer).

**Relationship to Synergy_Forecast**: Synergy_Waterfall is the presentation layer; Synergy_Forecast is the computation layer. Synergy_Waterfall can either (a) pull directly from Synergy_Forecast's FY aggregation rows, or (b) independently compute the same math at annual granularity as a cross-check. Either approach works as long as the two tabs reconcile. If they don't reconcile, it's a model error.

**Design Principles**:
- Synergy revenue starts no earlier than the first full FY post-close (FY27 in a typical May close). No synergy in the stub period.
- Synergy is always additive — it never cannibalizes the seller's standalone forecast. If there's overlap risk (e.g., some Acquirer customers already use the target's product), the penetration rate should be adjusted downward, not modeled as displacement.
- The synergy margin assumption (typically 70%) is deliberately conservative relative to standalone margins because cross-sell economics differ from organic customer acquisition.

#### Tab 5: Integration_Costs

All incremental costs the Acquirer incurs to close and integrate the acquisition.

**Required Sections** (in order, matching the Acquirer's XFN template):
1. **One-Time Transaction Costs** (acct 80016): Legal, regulatory filings (HSR/CFIUS), due diligence, transfer taxes. Event-type costs at close.
2. **Integration Operating Costs** (dept 6010): Systems integration, data migration, rebranding/GTM, retention packages (cash), compliance/audit, customer migration. 8-quarter window: Q1–Q4 CEO Funds (zero-sum transfer), Q5–Q8 department absorbs.
3. **Core Integration Total**: Sum of Sections 1 + 2. Represents BUC-impacting integration expense.
4. **Retention RSU / Equity** (non-cash SBC): Separate from cash integration costs. Duration linked to Control_Toggle (default 3yr vest). Vesting schedule flags active/inactive periods.
5. **Geographic Expansion**: Only applicable for international targets requiring US + RoE buildout. US-native targets set this to zero.
6. **Deal Costs — GAAP-Only** (acct 80016): Seller advisory fees, buy-side advisory, escrow/D&O tail. Excluded from BU Impact and management budgets. Appears on GAAP P&L only.
7. **Grand Total**: Rollup of all sections with cumulative tracking.

**Sign Convention**: All costs stored as **positive absolutes** in this tab. The Detailed_PL imports them with a sign-flip (multiply by -1). This prevents sign errors and makes the Integration_Costs tab readable on its own.

**Output Rows for Detailed_PL Import**: The tab must end with clearly labeled summary rows that Detailed_PL references:
- Cash integration costs (Sections 1 + 2 + 5)
- RSU/equity retention (Section 4)
- Deal costs GAAP-only (Section 6)

#### Tab 6: Detailed_PL (a.k.a. EVP_PL)

The combined P&L that shows the full picture: standalone + synergy + integration costs = total impact to the Acquirer. This is the tab IC reviewers will spend the most time on.

**Required Sections** (in order, row references from a prior deal for illustration):
1. **Standalone Gross Revenue** — by product line, sourced from seller model via SUM() with Dynamic_Time column mapping.
2. **Revenue Adjustments** — Acquirer-basis adjustments (e.g., SOFR sensitivity, contra-revenue reclassification). Net standalone revenue = GR + adjustments.
3. **Synergy Revenue** — Linked from Synergy_Waterfall. Includes customer build, per-product revenue, GP.
4. **Total Combined Gross Revenue** — Standalone + Synergy.
5. **Gross Profit** — Standalone GP (from seller model) + Synergy GP + adjustments.
6. **Operating Expenses** — Standalone OpEx (from seller model) + Synergy OpEx (if toggled on in Control_Toggle) + Cost synergies.
7. **Pre-Integration EBITDA** — GP + OpEx. The "what does this business earn before we account for deal costs" line.
8. **Incremental Deal Expense** — Cash integration, RSU/equity, transaction costs (GAAP-only). All imported from Integration_Costs with sign-flip.
9. **BU Impact** — Pre-Integration EBITDA + Deal Expense. This is the Acquirer's primary M&A valuation metric. "What does this deal contribute to the business unit after all integration costs?"
10. **Bridge to GAAP Net Income** — BU Impact + GAAP-only items (deal costs, D&A, taxes).
11. **Unlevered Free Cash Flow (UFCF) Build** — Pre-Integration EBITDA + D&A – CapEx – ΔNWC – Cash Integration Costs. Feeds DCF tab.
12. **EBITDA Bridge** — Decomposition showing SA Revenue → SA COGS → SA OpEx → Synergy Rev → Synergy GP → Integration → BUC.
13. **Integrity Checks** — Cross-foot validations. Revenue mix sums to 100%, EBITDA bridge reconciles to BUC, UFCF components sum correctly. Zero errors is the acceptance criterion.
14. **Efficiency Metrics** — OpEx/Revenue %, S&M/R&D/G&A as % of revenue, operating leverage ratio.
15. **Deal Return Metrics** — UFCF/Revenue, UFCF growth, BUC/Revenue, Rule of 40 (Rev Growth + EBITDA Margin), cumulative UFCF, payback period flag.
16. **Key Operating Metrics** — Standalone customers, synergy customers, total customers, revenue/customer, GP/customer, EBITDA/customer.
17. **Revenue Mix** — % breakdown by product line.

**Formula Conventions**:
- Cross-sheet links to seller model use SUM() with the column ranges from Dynamic_Time. Example: `=SUM('Summary P&L'!AE7:AF7)/1000000` for a 2-month stub.
- All cross-sheet links are **green font** (#008000).
- Same-sheet formulas are **black font** (#000000).
- Hardcoded inputs are **blue font** (#0000FF) — but should be rare in Detailed_PL since inputs live in Control_Toggle.
- Yellow fill highlights key assumption cells.

#### Tab 7: DCF

Discounted cash flow valuation using UFCF from Detailed_PL.

**Required Sections**:
- **Valuation Assumptions**: WACC, terminal growth rate, exit EV/EBITDA multiple, extended UFCF growth rate (for 10yr version), tax rate. All hardcoded here (blue font) — these are the valuation team's inputs, not model-derived.
- **5-Year DCF** (Stub + 4 full years):
  - Period metrics: months, revenue, BU Impact, GAAP NI, UFCF, UFCF growth/margin, BUC margin.
  - Terminal value: dual methodology — PGR (perpetuity growth rate) and exit multiple. Both computed, Corp Dev Manager chooses which to weight.
  - Discount factors: mid-year convention, stub period prorated.
  - PV of UFCF + PV of TV = Enterprise Value.
- **10-Year DCF**: Extended forecast using growth rate assumption from row 8. Same structure, longer horizon.
- **Valuation Comparison**: Side-by-side PGR vs. exit multiple, 5yr vs. 10yr.
- **Purchase Price / Payback Analysis**: Placeholder for deal terms once available.
- **Sensitivity Grids**: WACC × PGR matrix, WACC × Exit Multiple matrix. Minimum 5×5 grid (±100bps WACC, ±50bps PGR / ±2x multiple).
- **Equity Bridge**: EV → Net Debt → Equity Value → Per-Share (if applicable). Placeholder until cap table is modeled.

#### Tab 8: Calibration

The empirical reference layer. This tab contains summary statistics derived from the target company's raw customer data (the "cube"), computed by the Phase 0.5 Cube Analysis Agent. It serves as the auditable bridge between "what the data says" and "what the model assumes."

**Why This Tab Exists**: A prior deal build revealed that seller model assumptions (churn rates, attach rates, ARPU trajectories) often diverge materially from empirical reality. The Finish build revealed that even Acquirer-built models contain hardcoded parameters (terminal churn, ARPC by segment, retention curves) whose provenance is undocumented. The Calibration tab closes this gap. Every key assumption in Control_Toggle has a paired empirical value in Calibration, enabling IC to see the delta between "what we assume" and "what the data shows."

The Calibration tab is **read-only during Phase 1**. The Cube Analysis Agent populates it in Phase 0.5; the Model Builder Agent reads from it but never modifies it. If the Corp Dev Manager overrides an empirical value (e.g., uses a higher churn rate as a conservative assumption), the override lives in Control_Toggle and the delta is visible by comparison.

**Required Sections** (in order):

**Section 1: Metadata Block**
```
Calibration Data Source:    [e.g., "Customer cube, Sep 2025 extract, 147,324 rows"]
Cube File Reference:        [filename and SHA256 hash]
Date Prepared:              [YYYY-MM-DD]
Prepared By:                [Phase 0.5 Cube Analysis Agent / Analyst name]
Segmentation Basis:         [e.g., "MRR tier at time of activation"]
Observation Window:         [e.g., "Jan 2021 – Sep 2025 (57 months)"]
Cohort Definition:          [e.g., "Month of first paid subscription"]
Currency / Units:           [e.g., "USD, monthly amounts unless noted"]
```

**Section 2: Segment Definition & Distribution**

The empirical basis for how the model segments customers. This section documents the breakpoints, population sizes, and revenue concentration that justify the segment structure.

| Parameter | Per Segment | Description |
|-----------|-------------|-------------|
| Segment name | Yes | Label used throughout the model (e.g., "$1-250 MRR") |
| MRR range | Yes | Lower and upper bound defining the segment |
| Logo count (current) | Yes | Number of active logos in this segment at cube extract date |
| % of total logos | Yes | Segment share of total logo base |
| % of total MRR | Yes | Segment share of total monthly recurring revenue |
| Median ARPC | Yes | Median monthly ARPC within the segment |
| Mean ARPC | Yes | Mean monthly ARPC (divergence from median signals skew) |
| P25 / P75 ARPC | Yes | Interquartile range — measures ARPC dispersion within segment |
| Subscription % of ARPC | Yes | Share of ARPC that is recurring subscription vs. usage/transactional |
| Geographic split | Yes | % of logos that are domestic vs. international (or by region) |

**Section 3: Retention Curves (Empirical)**

Observed monthly retention rates by segment, computed from cohort vintage analysis. These are the empirical values that Control_Toggle's retention assumptions should reference or approximate.

For each segment and acquisition channel (standalone, add-on/cross-sell, outbound/sales):

| Parameter | Granularity | Description |
|-----------|-------------|-------------|
| Monthly logo retention | Months 1–12 | Observed fraction of cohort logos surviving at each month |
| M12 logo retention | Single value | Empirical Kaplan-Meier survival rate at MOB 12 (from `survival_curve[mob==12].survival_rate`) |
| Monthly subscription NRR | Months 1–12 | Observed net subscription revenue retained per cohort at each month (includes expansion) |
| Terminal subscription NRR | Single value | Steady-state monthly NRR for mature cohorts |
| Cohort count | Single value | Number of cohort vintages used to compute the averages (confidence indicator) |
| Observation depth | Single value | How many months of post-activation data the oldest cohort provides |

**Parametric Curve Fit** (optional, recommended):

When the Corp Dev Manager elects to use a parametric retention curve rather than twelve discrete monthly values, the Cube Analysis Agent fits an exponential decay function and reports:

```
S(m) = asymptotic_survival + (initial_rate - asymptotic_survival) × e^(-λ × m)
```

`asymptotic_survival` is the long-run plateau of the fitted curve. It is **diagnostic only** — it describes the fitted shape but is NOT used in LTV calculations.

| Parameter | Per Segment × Channel | Description |
|-----------|----------------------|-------------|
| initial_rate | Yes | Fitted retention rate at month 0 (typically ~1.0) |
| asymptotic_survival | Yes | Fitted long-run survival floor. Diagnostic only — do not feed into LTV or churn derivations. |
| λ (decay speed) | Yes | Rate at which retention converges to terminal |
| R² (goodness of fit) | Yes | How well the parametric curve matches observed data |
| Max residual | Yes | Largest monthly deviation between fitted and observed |
| Fit recommendation | Yes | "Good fit" (R² ≥ 0.95) / "Acceptable" (0.90–0.95) / "Use observed values" (<0.90) |

If the fit recommendation is "Use observed values," the model builder should use the twelve discrete monthly retention values from the observed data rather than the parametric formula. The Calibration tab includes both regardless; the recommendation governs which set Control_Toggle references.

**Cross-Sell Retention Uplift Interplay**:

When the cube contains sufficient channel-specific data (i.e., the Cube Analysis Agent can compute separate retention curves for standalone vs. cross-sell logos with ≥6 cohort vintages per channel), the empirical channel-level curves are reported in this section and the Cross-Sell Retention Uplift in Control_Toggle should be set to 0% — the data speaks for itself.

When the cube lacks channel-specific retention data (e.g., the deal is pre-acquisition and no cross-sell customers exist yet), the Calibration tab should include:
- Standalone retention curves (empirical, from cube)
- A note: "No empirical cross-sell retention data available. Cross-sell retention derived from standalone curves × Cross-Sell Retention Uplift in Control_Toggle. Uplift value set by Corp Dev Manager based on current Acquirer multi-product retention benchmarks."

This ensures the Calibration tab always documents whether the cross-sell retention assumption has an empirical basis or is an applied uplift — and IC can see which it is.

**Section 4: Unit Economics (Empirical)**

Observed acquisition costs and lifetime value metrics derived from the cube, used to validate Control_Toggle's CAC and LTV assumptions.

| Parameter | Per Channel | Description |
|-----------|-------------|-------------|
| Observed CAC (fully loaded) | Yes | Total S&M attributable to channel ÷ logos acquired. Includes personnel, media, allocated overhead. |
| Observed CAC (direct only) | Yes | Direct media + commissions ÷ logos acquired. For comparison with company-reported CAC. |
| CAC delta (fully loaded vs. direct) | Yes | The gap — how much the company's reported CAC understates the true cost. (Prior deal lesson: 22.8% gap.) |
| `ltv_empirical_observed` | Yes | Σ S_empirical(m) × ARPU_active(m) over observed MOBs. Conservative floor — no extrapolation. |
| `ltv_36` | Yes | Finite-horizon LTV over 36 months: Σ(m=0..35) [S(m) × ARPU(m)]. ARPU held at last observed beyond observation window. |
| `ltv_60` | Yes | Finite-horizon LTV over 60 months. Note `months_observed` to understand extrapolation length. |
| LTV/CAC | Yes | Per-channel ratio. Minimum viable: >3.0x for standalone, >1.5x for paid cross-sell. |
| Payback months | Yes | Months to recover CAC from per-customer gross margin. |
| Revenue per logo (LTM) | Yes | Trailing twelve-month revenue per active logo at cube date. |
| GP per logo (LTM) | Yes | Trailing twelve-month gross profit per active logo. |

**Section 5: Concentration Analysis**

Empirical distribution data that surfaces whale risk and segment mix dynamics.

| Parameter | Description |
|-----------|-------------|
| Top 1% logo GP share | % of total GP generated by the top 1% of logos |
| Top 10% logo GP share | % of total GP generated by the top 10% of logos |
| Bottom 50% logo GP share | % of total GP generated by the bottom 50% of logos |
| Segment mix trend | Direction and magnitude of segment mix shift over the observation window |
| Geographic concentration | % of revenue from top 3 countries/regions |
| Single-product vs. multi-product | % of logos using 1 product vs. 2+ products (if applicable) |

**Section 6: Assumption Validation Pairs**

This is the core auditability feature. For each key assumption in Control_Toggle, this section lists the paired empirical value and the delta. This table is auto-generated by comparing Control_Toggle inputs against Calibration Sections 2–5.

| Control_Toggle Parameter | Row Ref | Assumed Value | Empirical Value | Calibration Source | Delta | Flag |
|--------------------------|---------|---------------|-----------------|-------------------|-------|------|
| [e.g., Terminal monthly churn, $1K+] | [e.g., D64] | [e.g., 0.77%] | [e.g., 0.65%] | [Section 3, row X] | [+12bps] | [Conservative] |

Flag values: **Conservative** (assumption is worse than empirical), **Aggressive** (assumption is better than empirical), **Aligned** (within ±10% of empirical), **No Data** (no empirical basis available).

**Key Design Principle**: The Calibration tab never drives formulas in the model. It is a reference and validation layer. All model formulas reference Control_Toggle. The Calibration tab exists so that a reviewer can open one tab and see, for every key assumption, what the model assumes vs. what the data says. If a deal lacks a customer cube (Tier 2 or Tier 3 input per Phase 0 classification), the Calibration tab is marked "N/A — Insufficient Data" and the Corp Dev Manager documents the basis for each assumption manually in Control_Toggle.

#### Tab 9: BUC Output

A dedicated presentation tab for the Acquirer's primary M&A valuation metric. Extracts the BU Impact calculation from Detailed_PL and presents it in a format optimized for Director/VP/EVP review.

**Why This Tab Exists**: BU Impact is the single most important number in the deal. In prior models, BUC was calculated within Detailed_PL — correct but buried in a 200+ row tab. Isolating BUC into a dedicated output tab means reviewers can find it immediately, the bridge from standalone EBITDA to BUC is explicit, and the tab can be printed or screenshotted for the IC one-pager.

**Required Sections** (in order):

1. **BU Impact Bridge** — The waterfall from standalone performance to BUC:
   - Standalone Revenue (from Detailed_PL)
   - Standalone COGS → Standalone GP
   - Standalone OpEx → Standalone EBITDA
   - Synergy Revenue (from Synergy_Waterfall or Archetype Revenue Engine)
   - Synergy GP
   - Synergy OpEx (if applicable)
   - Pre-Integration EBITDA (= Standalone EBITDA + Synergy EBITDA)
   - Cash Integration Costs (from Integration_Costs, sign-flipped)
   - **BU Impact** (= Pre-Integration EBITDA + Cash Integration Costs)
   - Memo: GAAP-only deal costs (acct 80016, excluded from BUC)

2. **BUC Trajectory** — Annual BU Impact for the forecast horizon (stub + 5 full years minimum), with:
   - BUC margin (BUC / Total Revenue)
   - YoY BUC growth
   - Cumulative BUC

3. **BUC Sensitivity** — Compact sensitivity table showing BU Impact under scenario toggles (at minimum: base case with and without synergies).

4. **Memo Lines** — Key operating metrics that contextualize BUC:
   - Total customers (standalone + synergy)
   - Penetration rate (synergy customers ÷ Acquirer addressable base)
   - BUC per customer
   - Headcount (current + incremental)

**All formulas link to Detailed_PL or Integration_Costs. No original calculations in this tab.** BUC Output is a pure presentation layer — its only job is to make the numbers easy to find, not to compute them.

#### Tab 10: Unit Economics Dashboard

A consolidation of per-channel and per-segment unit economics in a single tab. Designed for the Corp Dev Manager and IC to evaluate the acquisition thesis at the customer level.

**Why This Tab Exists**: Tracking CAC, LTV, LTV/CAC, and ARPC across multiple channels is essential, but when formulas are distributed across the Model tab, S&M, and segment tabs, the unit economics story is hard to read. Consolidating into one dashboard tab makes the story legible in a single view and pairs model-derived unit economics with empirical values from the Calibration tab.

**Required Sections** (in order):

1. **By Acquisition Channel**: For each channel (standalone front-door, paid cross-sell, organic cross-sell, outbound sales — as applicable to the deal):

   | Metric | FY_stub | FY+1 | FY+2 | FY+3 | FY+4 | FY+5 | Empirical (Calibration) |
   |--------|---------|------|------|------|------|------|-------------------------|
   | Logos Acquired | | | | | | | |
   | S&M Spend (Fully Loaded) | | | | | | | |
   | CAC (Fully Loaded) | | | | | | | |
   | CAC (Direct) | | | | | | | |
   | ARPC (Monthly) | | | | | | | |
   | Gross Margin | | | | | | | |
   | Monthly GP / Logo | | | | | | | |
   | Terminal Monthly Retention | | | | | | | |
   | LTV | | | | | | | |
   | LTV / CAC | | | | | | | |
   | Payback Months | | | | | | | |

   The "Empirical (Calibration)" column links to the Calibration tab for each metric, providing the data-derived benchmark next to the model's forward projection.

2. **By Segment** (if the model uses segment stratification): Same metrics as above, cut by customer segment rather than acquisition channel.

3. **Blended Summary**: Weighted average across all channels and segments. This is the "headline" unit economics row that matches the IC deck's summary metrics.

4. **Cross-Sell Thesis Validation**: Specific to Acquirer deals where cross-sell is the synergy thesis:
   - Addressable base (from Control_Toggle)
   - Cumulative penetration rate by year
   - Cross-sell logos as % of total logo growth
   - Cross-sell revenue as % of total revenue
   - Cross-sell LTV/CAC vs. standalone LTV/CAC

**All formulas link to Detailed_PL, the Archetype Revenue Engine, S&M, and Calibration. No original calculations except derived ratios.**

---

### A2. Formatting & Conventions

These apply to every cell in every tab. No exceptions.

#### Color Standard (IB convention)
| Element | Color | Hex | Rule |
|---------|-------|-----|------|
| Hardcoded inputs | Blue | #0000FF | Any value typed directly into a cell |
| Same-sheet formulas | Black | #000000 | Formula referencing only cells on the same tab |
| Cross-sheet links | Green | #008000 | Formula referencing cells on a different tab |
| Key assumptions | Yellow fill | #FFFF00 | Applied in addition to font color |
| Section headers | Bold, no color | — | Row labels for major sections |

#### Number Formats
| Type | Format | Example |
|------|--------|---------|
| Dollars ($M) | `#,##0` with parens for negatives | 1,234 or (56) |
| Dollars ($K) | `#,##0` with parens | 4,500 or (200) |
| Percentages | `0.0%` | 12.3% |
| Multiples | `0.0x` | 15.2x |
| Counts | `#,##0` | 5,576 |
| Zero values | `"-"` | — |
| Negative convention | Parentheses, never minus signs | ($30M) not -$30M |
| Dollar sign placement | Inside parens for negatives | ($30) not $(30) |

#### Sign Convention
- **Revenue**: Positive.
- **Costs / Expenses**: Negative in Detailed_PL. Stored as positive absolutes in Integration_Costs (sign-flipped on import).
- **GP / EBITDA / BUC**: Can be negative (parentheses) during loss periods. This is expected for pre-profitability targets.
- **UFCF**: Can be negative. Cumulative UFCF tracks payback.

#### Units
- All P&L figures in $M (or local currency M) unless explicitly labeled otherwise.
- Integration_Costs in $K (thousands) — more granular for line-item planning.
- Per-customer metrics in actual dollars.
- Units must appear in column headers, not inline. Example: column header "FY27 ($M)", not a cell containing "$30M".

#### Excel Workflow Rules
- **openpyxl** for all programmatic Excel work. Formulas and formatting in normal mode.
- **data_only=True** for reading calculated values. **NEVER save in data_only mode** — this destroys all formulas.
- **recalc.py** must be run after every change to ensure calculated values update.
- **Zero new formula errors** is the acceptance criterion for any model change. Pre-existing errors in the seller model are left as-is and documented.
- **str_replace over rewrites**: When patching existing files, use targeted edits. Never rewrite entire files — too many things break silently.

---

### A3. Acquirer Policy Defaults

These values come from acquirer policy or deal configuration. The fiscal calendar must match the current acquirer; the example below uses an Aug-start year.

| Parameter | Value | Source |
|-----------|-------|--------|
| Fiscal Year | Configurable by acquirer (example: Aug 1 – Jul 31) | Acquirer configuration |
| Integration Window | 8 quarters | M&A policy |
| Q1–Q4 Integration Funding | CEO Funds (zero-sum transfer) | M&A policy |
| Q5–Q8 Integration Funding | Department absorbs | M&A policy |
| Retention RSU Duration | 3 years (standard) | People team |
| Deal Costs Account | 80016 (GAAP-only) | Finance |
| Deal Costs in BUC | Excluded | M&A policy |
| BU Impact Definition | Pre-Integration EBITDA + Integration Costs (net of deal costs) | Finance |
| Primary Valuation Metric | BU Impact | Corp Dev |

---

## PART B: SELLER MODEL INTERFACE

The seller model is the variable input. It could be a bank-prepared 33-tab forecast, an advisory firm's model, a deck with a backing model, or a company-built spreadsheet. The Acquirer layer must ingest whatever arrives and produce standardized outputs.

### B1. What We Need to Extract

Regardless of who built the seller model or what format it takes, the Acquirer layer needs these data streams:

| Data Stream | Feeds Into | Granularity Needed |
|-------------|-----------|-------------------|
| Gross Revenue by product line | Detailed_PL Section 1 | Monthly (preferred) or quarterly, with actuals/estimates breakpoint |
| Cost of Revenue / COGS by product | Detailed_PL Section 5 (GP derivation) | Monthly or quarterly |
| Operating Expenses (S&M, R&D, G&A) | Detailed_PL Section 6 | Monthly or quarterly |
| Customer / Logo counts | Detailed_PL Section 16, Control_Toggle dashboard | Monthly or annual, by segment if available |
| Balance sheet (for NWC, D&A, CapEx) | Detailed_PL UFCF build | Monthly or quarterly |
| Cash flow statement | Detailed_PL UFCF build | Monthly or quarterly |
| Unit economics (if available) | Synergy calibration, IC narrative | Per-customer or per-cohort |
| Segment breakdowns | Control_Toggle segment override, Business Type Module | By customer segment, product, geography |

### B2. Seller Model Intake Checklist

When the seller model first arrives, the Corp Dev Manager (or agent) must complete this checklist before any Acquirer tabs are built:

**Structural Mapping**
- [ ] Identify all tabs and their purpose (data vs. calculation vs. presentation)
- [ ] Identify the primary P&L, BS, CF tabs
- [ ] Map the time axis: what period does each column represent? Monthly, quarterly, annual? CY or FY?
- [ ] Identify the actuals/estimate breakpoint (e.g., "CY25A is last actuals year, CY26E onward is forecast")
- [ ] Document any sheet protection, hidden tabs, or locked cells
- [ ] Count total tabs, total rows, total formulas — establish model scale

**Data Lineage**
- [ ] Trace revenue from its source (cohort model? top-down forecast? bottoms-up by product?) to the summary P&L
- [ ] Trace customer counts from activation/churn model to summary metrics
- [ ] Trace GP from revenue – COGS, verify COGS methodology (direct only? allocated overhead?)
- [ ] Identify all hardcoded assumptions vs. formula-driven values
- [ ] Map cross-tab dependencies: which tabs feed which?

**Assumption Inventory**
- [ ] List every key growth rate and its source (management guidance? historical extrapolation? comparable benchmarks?)
- [ ] List every margin assumption and whether it's a continuation, step-function, or mean-reversion
- [ ] List every customer/volume assumption (acquisition rate, churn, ARPU, attach rates)
- [ ] List every rate-dependent assumption (SOFR, interchange rates, FX)

---

## PART C: PHASE 0 — SELLER MODEL INTERROGATION

This is the most critical phase of any deal model build. It must be completed and signed off before any Acquirer layer tabs are constructed. Phase 0 exists because a prior deal build revealed that building on top of unexamined seller assumptions propagates errors through the entire model — errors that are invisible at the formula level because the formulas are technically correct, just built on wrong foundations.

### C1. Purpose

Phase 0 asks: **"What did the seller's advisors assume, and do we believe it?"**

This is a different cognitive mode than model building. The agent is in auditor brain — reading, questioning, mapping, cataloging. Not building, not fixing. The output is a written assessment, not a modified spreadsheet.

### C2. Required Deliverables

Phase 0 produces two artifacts:

**Artifact 1: Seller Model Data Flow Diagram**

A Mermaid diagram (or equivalent) showing:
- Every tab in the seller model and what it computes
- The flow of data between tabs (which cells feed which)
- Where key assumptions enter the model
- Where the model's outputs (revenue, GP, EBITDA, customers) are produced
- Any disconnects — tabs that should feed each other but don't

The Prior deal example: the Activations tab modeled segment-level logo attrition (Inc -29.6%, MM -23%, VC -14.1%, SMB -2.9%), but the cohort economics tabs (which drive balance and GP forecasts) modeled balance decay *without logo exits*. A data flow diagram would have shown two parallel tracks that never reconciled — the churn story and the revenue story were driven by disconnected logic.

**Artifact 2: Model Risk Register**

A structured document covering:

1. **Revenue Methodology Assessment**
   - How is revenue modeled? (Top-down, bottoms-up by product, cohort-based, hybrid?)
   - What are the key volume drivers? (Customers, balances, spend, seats, transactions?)
   - What take rates or pricing assumptions are embedded?
   - Are there implicit assumptions that aren't explicit? (e.g., 100% product attach)

2. **Customer / Volume Assumptions**
   - What churn/attrition methodology is used?
   - Is churn modeled at the logo level, revenue level, or balance level? Do these reconcile?
   - What segment definitions exist? Are forward segment mix assumptions reasonable given historical trends?
   - Are there CAC definitions that exclude standard cost components? (The Prior deal lesson: The target's CAC excluded 22.8% of total S&M)

3. **Margin & Unit Economics**
   - Is GP margin a blended average masking segment-level divergence? (Prior deal lesson: treasury-attached logos = $1,842/mo GP vs. non-attached = $430/mo — 4.3x uplift)
   - Does the margin trajectory require implicit operating leverage or explicit cost reduction assumptions?
   - Are there concentration risks? (Prior deal lesson: top 1% of logos = 39% of GP)

4. **Rate & External Dependencies**
   - What interest rates, FX rates, or commodity prices does the model depend on?
   - Are these hardcoded, linked to a forward curve, or sensitized?
   - What happens to the thesis if the key rate assumption moves ±200bps?

5. **Internal Consistency Checks**
   - Does the model's implied churn match its stated churn?
   - Do product-level revenues sum to total revenue?
   - Does the customer count at period end equal: beginning + activations – attrition?
   - Do balance trajectories match the cohort assumptions? (Prior deal lesson: model assumed +6%/yr SMB checking growth; actual was flat)

6. **Flags for IC Discussion**
   - Assumptions that meaningfully change the deal thesis if wrong (ranked by impact)
   - Data gaps that cannot be resolved from the model alone (require company data room)
   - Areas where the seller's methodology is defensible vs. areas where it's optimistic
   - Recommended sensitivity scenarios to bracket the risk

### C3. Business-Type Interrogation Checklists

These are additive to the universal checklist above. The Corp Dev Manager selects the relevant module(s) based on the target's business model. A single target may span multiple modules (e.g., a prior deal was payments + deposits).

#### Module: SaaS / Subscription

*Template lineage: Project Finish (US SaaS/CRM). The target is a CRM/sales engagement SaaS platform. The Finish model contains 56 tabs, ~599K formulas, a dual-waterfall cohort engine stratified across 4 MRR segments, per-channel unit economics (standalone, ecosystem add-on, mid-market outbound), monthly retention curves, and full headcount modeling. It is the deepest SaaS model in the Corp Dev portfolio and serves as the canonical reference for this archetype module.*

These questions are additive to the universal checklist in Part C2. Apply this module when the target derives the majority of its revenue from recurring software subscriptions (monthly or annual), with or without a usage/transactional revenue component.

**A. Revenue Architecture**

1. **Revenue composition**: What share of revenue is recurring subscription vs. usage/transactional vs. professional services? How is each component recognized? (Finish reference: ~83% subscription, ~17% usage/telephony in the $1-250 segment, varying by tier.)

2. **Revenue metric**: Is the model MRR-native (monthly recurring revenue) or ARR-native (annual recurring revenue divided by 12)? MRR is correct for monthly-billing SMB SaaS. ARR is appropriate for annual-contract enterprise SaaS. Using the wrong basis distorts growth rates and churn calculations. (Finish reference: MRR-native throughout, with annual figures derived from monthly.)

3. **Segment stratification**: How are customers segmented? Common bases: ARPC/MRR tier, plan tier (free/starter/pro/enterprise), employee count, industry vertical. How many segments? Are the segment breakpoints empirically derived or assumed? (Finish reference: 4 MRR tiers — $1-250, $251-500, $501-1K, $1K+ — with dramatically different churn and ARPC profiles per tier.)

4. **Multi-channel revenue**: Does the model distinguish acquisition channels with different unit economics? Typical channels: organic inbound ("front door"), Acquirer ecosystem cross-sell ("add-on"), outbound sales, partner/channel. If channels are blended, the model cannot evaluate whether the synergy thesis works at the unit economics level. (Finish reference: three distinct channels — standalone, ecosystem add-on, mid-market outbound — each with independent CAC, ARPC, and retention.)

5. **Geographic pricing**: Are there geography-specific ARPC adjustments? European SaaS customers often pay lower ARPC due to competitive dynamics, regulatory costs, or currency effects. If >10% of revenue is international, the model should split ARPC by geography. (Finish reference: European ARPC discount applied as a percentage haircut in Drivers.)

6. **Contra-revenue and gross-to-net**: Are there items deducted from gross revenue before recognizing net revenue? Common items: VAT provisions, telephony/infrastructure costs passed through as COGS, partner revenue shares, refunds/credits. (Finish reference: VAT reserve and telephony costs modeled as contra-revenue.)

**B. Retention & Churn Architecture**

7. **Dual tracking (mandatory)**: The model must track **logo churn** and **revenue churn (NRR)** as separate, parallel metrics. Logo churn measures customer count attrition. NRR measures dollar retention including expansion revenue. These diverge whenever expansion exists — a company can have 5% annual logo churn but 110% NRR if surviving customers expand. A model that tracks only one is incomplete. (Finish reference: dual waterfall — logo waterfall and MRR waterfall run in parallel through every segment tab, linked through ARPC but decaying at different rates.)

8. **Retention curve shape**: Is retention modeled as a flat monthly rate, or as a curve that declines from an initial rate to a terminal rate? The empirically correct approach for SMB SaaS is a curve: churn is highest in months 1–3 (the onboarding kill zone), then declines monotonically as surviving customers demonstrate product-market fit. A flat rate overestimates long-run churn and underestimates early churn. (Finish reference: 12-month monthly retention curves per segment in Drivers, converging to a terminal rate. The model builder should use the parametric decay function from the Calibration tab when the curve fit is acceptable — see Tab 8, Section 3.)

9. **Retention by segment (mandatory)**: Do retention rates vary by customer tier? In SMB SaaS, the answer is always yes. Small customers churn dramatically faster than large ones. (Finish reference: monthly churn ranges from 6.8% for $1-250 logos to 1.3% for $1K+ logos — a 5x spread. A blended rate would be meaningless.)

10. **Retention by acquisition channel**: Do cross-sell customers retain differently than standalone organic customers? Acquirer's internal data consistently shows that customers with multiple Acquirer products attached retain better and have higher ARPC than single-product customers.

    **Default behavior when the Synergy Switch is ON**: The model applies a **Cross-Sell Retention Uplift** to cross-sell/add-on customers' retention curves. This uplift is a multiplier applied to the standalone retention rate (e.g., a 15% uplift means cross-sell monthly retention = standalone monthly retention × 1.15, capped at 99.5% to prevent mathematical artifacts).

    **Control_Toggle implementation**: The uplift is a named, visible parameter in Control_Toggle with the following structure:
    - **Cross-Sell Retention Uplift (%)** — hardcoded input (blue font), scenario-toggleable via CHOOSE(). Default: the Corp Dev Manager sets this per deal based on the most current internal Acquirer multi-product retention data. There is no universal default baked into the spec — the right number changes as the Acquirer's product ecosystem evolves.
    - **Uplift Source** — text field documenting the basis (e.g., "Multi-product retention analysis, Q3 FY26, provided by [team]").
    - When Synergy Switch = OFF, the uplift is automatically zeroed regardless of the hardcoded value.

    **Agent behavior**: The Planner agent must flag the Cross-Sell Retention Uplift as a **mandatory Corp Dev Manager input** at deal intake. The agent never assumes or defaults this value on its own. The handoff doc for Phase 1 must include a line confirming: "Cross-Sell Retention Uplift set to X% per [source], confirmed by [Corp Dev Manager]." If the value has not been confirmed, the Phase 1 builder does not proceed — this is a gating input.

    If the Phase 0.5 cube analysis provides channel-specific empirical retention data, the Calibration tab's observed cross-sell retention supersedes the uplift approach entirely — the model uses the empirically-derived cross-sell curves directly, and the uplift parameter is set to 0% with a note: "Superseded by empirical channel-specific retention from Calibration."

11. **NRR composition**: Is NRR decomposed into **gross retention** (what you keep before expansion) and **expansion rate** (upsell + cross-sell + price increases)? Or is NRR a single net number? Decomposition is preferred because it separates the product stickiness question (gross retention) from the monetization question (expansion). (Finish reference: NRR tracked as a net number per segment. The model spec recommends decomposition where data permits.)

12. **Cohort vintage tracking**: Does the model track retention by cohort vintage (when the customer was acquired), or apply a blended rate to the entire base? Vintage-level tracking is the gold standard — it captures improving or deteriorating cohort quality over time. (Finish reference: full cohort vintage waterfall, with each monthly cohort's logos and MRR tracked independently through their survival curve.)

**C. Unit Economics**

13. **CAC by channel (mandatory)**: CAC must be tracked separately for each acquisition channel. Organic CAC ≠ paid CAC ≠ cross-sell CAC. Blending them obscures whether the synergy thesis is economically viable at the unit level. (Finish reference: standalone CAC, inorganic add-on CAC, and organic attributed cost per logo tracked independently.)

14. **CAC composition**: Is CAC computed on a fully-loaded basis (all S&M including personnel, allocated overhead, recruiting) or a direct basis (media + commissions only)? The Calibration tab should report both, with the delta documented. The model should use fully-loaded CAC for LTV/CAC and payback calculations. (Prior deal lesson: reported CAC excluded 22.8% of S&M. Finish reference: CAC split into personnel spend + media spend per channel.)

15. **LTV calculation methodology**: What retention rate and discount rate drive LTV? LTV should use the channel-specific terminal retention rate from the Calibration tab (or the parametric curve's terminal_rate), the channel-specific ARPC, and gross margin. Standard formula: `LTV = (Monthly ARPC × Gross Margin) / Monthly Churn Rate`. For precision, use the retention curve integral rather than the simple formula when curves are non-flat. (Finish reference: LTV computed per channel in Model tab rows 203–210.)

16. **LTV/CAC thresholds**: Minimum viable LTV/CAC ratios by channel. Standalone organic should be >3.0x (industry standard for healthy SaaS). Paid cross-sell should be >1.5x (lower threshold because cross-sell retention is structurally higher and ARPC growth compounds within the ecosystem). Organic cross-sell can be <1.0x at inception if the model shows it crossing 1.0x within 18 months as ecosystem integration matures. Flag any channel below its threshold as an IC discussion item.

17. **ARPC trajectory**: Is ARPC growing, flat, or declining? What drives the trajectory — price increases, plan upgrades, usage expansion, or segment mix shift? Is the ARPC growth assumption validated against historical trends in the Calibration tab? (Finish reference: ARPC growth modeled per segment per year in Drivers, with growth rates varying by case.)

**D. Cross-Sell / Synergy Mechanics (Acquirer Deals)**

18. **Addressable base definition**: How is the Acquirer SAM (serviceable addressable market) defined? Which product user bases are included? How are mutual/overlapping users deduplicated? (Example from a prior deal: core product paid users + secondary platform, deduplicated for mutual users → total paid users → assumed SAM within ICP.)

19. **Attach rate model**: Is cross-sell penetration modeled via an **attach rate** (% of addressable base converted per period), a **CAC/spend model** (marketing budget → logos via cost-per-acquisition), or both? The recommended approach is to model both mechanisms and allow them to be toggled independently. (Finish reference: organic cross-sell via attach rate on the ecosystem base, plus paid cross-sell via marketing spend.)

20. **Organic vs. inorganic add-on**: Is there a distinction between organic cross-sell (ecosystem integration / product bundling) and paid cross-sell (dedicated marketing spend targeting the Acquirer base)? These have fundamentally different cost structures: organic add-on has near-zero marginal CAC; paid add-on has a real, measurable CAC. The model must separate them for unit economics to be meaningful. (Finish reference: explicit separation with distinct logo acquisition paths and cost tracking for each.)

21. **Penetration tracking**: Is cumulative penetration of the Acquirer addressable base tracked as a KPI? What is the terminal penetration assumption? Penetration above 15–20% of SAM over a 5-year horizon should be flagged for IC discussion — it implies either a very strong product-market fit or an overly narrow SAM definition. (Finish reference: Penetration rate tracked as a memo line on the P&L.)

22. **Synergy modularity**: Can synergy revenue be cleanly toggled off to show the standalone deal? The recommended approach depends on the archetype:
    - **Modular** (prior deal pattern): Synergy revenue lives in Synergy_Forecast / Synergy_Waterfall. Synergy Switch in Control_Toggle zeros it out. Clean separation.
    - **Embedded** (Finish pattern): Cross-sell revenue is the "add-on" channel woven into segment cohort waterfalls. More analytically rigorous (cross-sell revenue goes through the same retention dynamics as organic), but harder to toggle off.
    - **Recommended default for the agent**: Build modular. When the Corp Dev Manager believes cross-sell customers behave identically to organic customers (same retention, same expansion), the agent can embed. When in doubt, modular — IC will ask for "show me the deal without synergies," and the answer should be one cell change.

**E. GTM / Sales Model (If Applicable)**

23. **Sales rep cohort model**: If outbound sales is an acquisition channel, is it modeled via a rep cohort ramp? Required elements: rep start date, months to full productivity, quota (fully producing MRR per rep), attainment curve (% of quota by month of ramp), fully loaded cost per rep. (Finish reference: MM Sales tab with rep cohort start dates, 6-month ramp to productivity, with attainment curve.)

24. **Sales channel toggles**: Can each sales channel be independently toggled on/off? This allows IC to evaluate the deal with and without speculative GTM motions (e.g., "what if the outbound sales team doesn't work?"). (Finish reference: "Include Mid-Market Sales?" toggle in Drivers.)

**F. Recommended Waterfall Architecture**

For any SaaS deal, the recommended revenue engine structure is a **per-segment cohort waterfall** with the following architecture. This replaces the generic Synergy_Forecast / Synergy_Waterfall for SaaS targets.

```
Per-Segment Tab (one per MRR tier or customer segment):
│
├── NEW LOGO BUILD
│   ├── S&M Spend Allocation (standalone vs. add-on, personnel vs. media)
│   ├── CAC by Channel (standalone, inorganic add-on, organic add-on)
│   ├── New Logos Acquired by Channel
│   │   ├── Standalone (organic inbound, split by geography if applicable)
│   │   ├── Organic Cross-Sell (attach rate × addressable base)
│   │   ├── Paid Cross-Sell (marketing spend ÷ add-on CAC)
│   │   └── Outbound Sales (rep cohort model, if applicable)
│   └── New Logo Split by Segment (% allocation from Control_Toggle)
│
├── LOGO WATERFALL (cohort × retention curve → surviving logos by month)
│   ├── Per-Channel Logo Waterfalls
│   │   ├── Standalone cohorts × standalone retention curve
│   │   ├── Cross-sell cohorts × cross-sell retention curve
│   │   └── Outbound cohorts × outbound retention curve
│   ├── Existing Base Run-Off (legacy logos × terminal retention rate)
│   └── Total Logos = Σ(surviving new) + surviving existing
│
├── MRR WATERFALL (cohort × NRR curve → surviving MRR by month)
│   ├── Per-Channel MRR Waterfalls (mirrors logo structure)
│   │   ├── New MRR = new logos × starting ARPC
│   │   └── Surviving MRR = prior MRR × monthly NRR
│   ├── Legacy MRR Run-Off
│   └── Total MRR = Σ(surviving new MRR) + surviving legacy MRR
│
├── RETENTION METRICS
│   ├── 12-Month Logo Retention by Cohort Vintage
│   ├── 12-Month Subscription NRR by Cohort Vintage
│   └── 12-Month Total Revenue Retention (subscription + usage)
│
└── CHECKS
    ├── Logo count reconciliation (beginning + new - churned = ending)
    ├── MRR reconciliation (beginning + new + expansion - contraction - churned = ending)
    └── Total MRR cross-foot to Revenue tab
```

```
Summary Tab:
│
└── Aggregate all segment tabs (SUM across segments for each row)
    ├── Total logos, total MRR, total new logos, total churn
    ├── Blended retention rates (weighted by logo count or MRR)
    └── Per-channel aggregation for unit economics
```

```
Revenue Tab:
│
└── Convert MRR to recognized revenue
    ├── Total Subscription Revenue = Σ(monthly MRR) annualized via Dynamic_Time
    ├── Usage Revenue (modeled separately — either as % of subscription or standalone driver)
    ├── Revenue by Segment
    ├── Revenue by Channel (standalone, add-on, platform)
    └── Revenue Growth, Mix, and Check rows
```

```
Model Tab (consolidation):
│
└── Revenue + COGS + OpEx + Integration → feeds Detailed_PL
    ├── Revenue (from Revenue tab)
    ├── Contra-Revenue (VAT, telephony pass-through, etc.)
    ├── COGS
    ├── Gross Profit + Margin
    ├── Operating Expenses (G&A, S&M, R&D — personnel + non-personnel)
    ├── Integration Expenses (from Integration_Costs)
    ├── BU Impact
    └── Other Metrics (CAC, LTV, LTV/CAC, ARPC — feeds UE_Dashboard)
```

**Parameterized Segment Generation**: The agent builds segment tabs from a common template. All segment-specific parameters (retention curve, ARPC, new logo %, CAC, geographic split) flow from Control_Toggle. The formula structure is identical across segment tabs — only the Control_Toggle row references differ. This means adding a new segment is a Control_Toggle configuration change, not a tab duplication.

**Headcount Depth — Phase-Gated**: Headcount modeling follows two modes:

- **Phase 1 (pre-LOI / indicative)**: Headcount is "$ per FTE × FTE count" or "% of revenue" in Control_Toggle. Fast, toggleable, sufficient for early analysis.
- **Phase 1 (post-LOI / definitive)**: The agent generates dedicated headcount tabs — Individual Headcount (position-by-position with fully loaded costs, start dates, departmental allocation) and Incremental Headcount (net new positions required for integration and growth). The Corp Dev Manager triggers the escalation.

The handoff doc for Phase 1 should specify which headcount mode to use.

#### Module: Payments / Interchange
- What is the gross-to-net revenue waterfall? (Gross interchange → network fees → cashback/rewards → net revenue)
- Are take rates assumed constant, declining, or improving? What drives the assumption?
- Is there a volume concentration risk? (Prior deal: top 1% of card spend = 47% of volume)
- Are there partner revenue share agreements embedded in COGS? (Prior deal: partner rev share on deposits)
- Does the model separate organic volume growth from customer acquisition-driven growth?

#### Module: Deposits / Banking
- What is the deposit funding model? (Sweep, direct, partnership?)
- How are take rates / yields modeled? Spread vs. absolute rate? Fed funds dependent?
- What attach rate assumptions exist for deposit products? Are they explicit or implicit?
- Is there a checking/treasury/savings product split? What drives the mix over time?
- What is the balance trajectory assumption per cohort? Does it match empirical data?
- Is there SOFR / rate sensitivity built in? If not, what does ±200bps do to deposit revenue?
- Whale risk: what share of total deposits is held by the top 1% and top 10% of accounts?

#### Module: Lending / Credit
- What is the credit loss / provision methodology? (Expected loss model, historical loss rates, scenario-weighted?)
- Is the loan book on-balance-sheet or off-balance-sheet (marketplace)?
- What is the net interest margin (NIM) assumption and its sensitivity to rate changes?
- Are there regulatory capital requirements that constrain growth?
- What is the vintage delinquency / default curve? Does the model match empirical performance?
- Is there a concentration risk in loan types, geographies, or borrower segments?

#### Module: Marketplace / Platform
- Is the GMV → take rate → revenue waterfall clearly modeled?
- What share of GMV is from repeat vs. new customers?
- What is seller/supply-side churn? Is it modeled separately from buyer/demand-side churn?
- Are there network effects assumed in the growth model? Are they empirically supported?
- What is the cohort contribution margin trajectory?

---

## PART D: WORKFLOW PHASES

### Phase 0: Seller Model Interrogation
- **Agent mode**: Auditor / Analyst (read-only, questioning)
- **Input**: Seller model (Excel), any supplemental data files
- **Output**: Data Flow Diagram + Model Risk Register
- **Gate**: User reviews and signs off before Phase 0.5 or Phase 1 begins. May trigger requests to the data room for additional information.
- **Duration**: 1–2 agent sessions

### Phase 0.5: Customer Cube Analysis (conditional)
- **Agent mode**: Analyst (statistical, empirical derivation)
- **Input**: Raw customer-level data file (the "cube"), signed-off Risk Register from Phase 0
- **Output**: Calibration tab (Excel) + Cube Analysis Report (markdown)
- **Gate**: Corp Dev Manager reviews and confirms empirical parameters.
- **Duration**: 1–2 agent sessions
- **Skip condition**: No customer-level data available (Tier 2/3 deals, pre-LOI without data room access)

**When Phase 0.5 Applies**:

| Deal Stage | Data Available | Phase 0.5? |
|------------|---------------|------------|
| Pre-LOI, Tier 1 seller model + cube | Yes | Run Phase 0.5 — derive parameters from cube, validate against seller model assumptions |
| Pre-LOI, Tier 1 seller model, no cube | No | Skip — use seller model assumptions with Phase 0 risk flags |
| Post-LOI, company provides raw data | Yes | Run Phase 0.5 — this is the highest-value application |
| Post-LOI, company provides summary data only | Partial | Run abbreviated Phase 0.5 — derive what's possible, mark gaps |
| No seller model (Acquirer builds from scratch) | Depends | If cube exists, Phase 0.5 is critical — the cube IS the basis for the model |

**Cube Analysis Methodology** (6 steps):

1. **Data Quality Assessment** — Validate the cube: row count, column inventory, date range, missing value rates, duplicate detection, date consistency. If critical quality issues exist (>5% missing in key fields, >1% duplicates), flag for Corp Dev Manager review before proceeding.

2. **Segmentation Analysis** — Derive the optimal segment structure: compute ARPC distribution, test candidate breakpoints, recommend the segmentation that maximizes between-segment behavioral differentiation while maintaining sufficient population per segment (minimum ~200 logos). Output: Calibration tab Section 2.

3. **Retention Curve Derivation** — For each segment × channel combination: compute monthly logo survival and NRR at months 1–12+, fit the parametric decay function (`retention(month) = terminal_rate + (initial_rate - terminal_rate) × e^(-λ × month)`), report goodness-of-fit and recommendation. Minimum 6 cohort vintages and 12 months observation depth for reliable fits. Output: Calibration tab Section 3.

4. **Unit Economics Derivation** — For each channel: compute fully-loaded CAC, direct-only CAC, LTV, LTV/CAC, payback months, GP per logo. Output: Calibration tab Section 4.

5. **Concentration Analysis** — Rank logos by GP contribution, compute cumulative GP share at 1st/10th/50th percentile, segment mix over time, geographic concentration. Output: Calibration tab Section 5.

6. **Assumption Validation Pairs** — For each key assumption, locate the corresponding empirical value and compute the delta. Flag as Conservative / Aggressive / Aligned / No Data. Output: Calibration tab Section 6.

**Phase 0.5 Output Contract**:
- **Artifact 1**: Calibration Tab (Excel) — Sections 1–6 as defined in Tab 8. Inserted directly into the deal model workbook by the Phase 1 builder.
- **Artifact 2**: Cube Analysis Report (markdown) — Data quality assessment, segmentation rationale, retention curve commentary, unit economics observations, concentration risk, recommended assumptions with confidence levels, open questions for Corp Dev Manager.

**Phase 0.5 Validation Gates**:
- [ ] Calibration tab Sections 1–5 populated (Section 6 may be partial if Control_Toggle not yet built)
- [ ] Retention curve fits computed for all segment × channel combinations with sufficient data
- [ ] Fit recommendations assigned ("Good fit" / "Acceptable" / "Use observed values")
- [ ] Unit economics internally consistent (LTV = ARPC × margin ÷ churn, within rounding)
- [ ] Concentration analysis complete
- [ ] Cube Analysis Report delivered
- [ ] Corp Dev Manager reviewed and signed off

**Iteration with Phase 0**: Phase 0.5 may run concurrently with Phase 0 (if the cube arrives alongside the seller model) or sequentially. If Phase 0.5 results contradict Phase 0 findings, the Corp Dev Manager should update the Risk Register to reflect the new evidence.

### Phase 1: Acquirer Layer Build
- **Agent mode**: Builder (formula construction, tab assembly)
- **Input**: Signed-off Risk Register, Calibration tab (if available), seller model (if applicable), Control_Toggle assumptions from deal team
- **Build order**: Dynamic_Time → Control_Toggle → Calibration (insert, do not modify) → [Archetype Revenue Engine] → Integration_Costs → Detailed_PL → BUC_Output → DCF → UE_Dashboard
- **Output**: Working Excel model with all Acquirer tabs
- **Gate**: Zero formula errors. All integrity checks pass. Dashboard metrics match Detailed_PL. Assumption Validation Pairs (Calibration Section 6) populated and reviewed.
- **Duration**: 2–5 agent sessions depending on model complexity

### Phase 2: Charting & IC Deck

**Status: Planned — not yet canonical.**

- **Agent mode**: Builder (chart generation, PPTX assembly)
- **Input**: Completed model, chart SKILL.md, deck structure doc
- **Output**: PNG chart package + PPTX deck
- **Gate**: All chart data traces to master data. All formatting passes QA gates (dimensions, colors, labels, negative conventions).
- **Duration**: 3–6 agent sessions (charts are compute-intensive)

### Phase 3: Audit & Delivery
- **Agent mode**: Auditor (adversarial review)
- **Input**: Completed model + deck
- **Checks**:
  - Formula-level: Every cell references the correct source. No broken links. No circular references.
  - Structural: What breaks if assumptions are 2x wrong? Where do cross-sheet links silently fail if a row is inserted? Are any scenario-1-specific values hardcoded outside of CHOOSE()?
  - Narrative: Do the deck's story and metrics match the model exactly? Are there stale numbers from a prior iteration?
  - Calibration validation: Do the model's assumptions in Control_Toggle align with the empirical values in Calibration? Are all deltas documented and defensible? Is any assumption flagged "Aggressive" without an IC discussion item?
- **Output**: Audit report with findings. Model marked as "IC-ready" or sent back to Phase 1/2 for remediation.
- **Gate**: Senior Corp Dev Manager sign-off.
- **Duration**: 1–2 agent sessions

### Iteration Protocol

Phases are not strictly linear. Common iteration patterns:
- Phase 0 reveals a data gap → pause, request from data room, resume Phase 0
- Phase 1 build reveals a seller model inconsistency not caught in Phase 0 → add to Risk Register, adjust model, document the assumption override
- Phase 3 audit finds a formula error → targeted fix in Phase 1, re-run Phase 3 on affected sections only
- IC feedback after delivery → new Phase 1 cycle (scenario additions, sensitivity changes) feeding into Phase 2 rebuild

---

## PART E: AGENT HANDOFF CONVENTIONS

### Handoff Document Structure

Every agent handoff must include:

1. **YOUR ROLE**: What this agent does. Cognitive mode (Planner / Builder / Auditor). Deal context in 2–3 sentences.
2. **WHAT JUST HAPPENED**: Summary of prior agent's work. What was built, what was delivered, what issues were found.
3. **WHAT YOU NEED TO DO**: Explicit task list with validation gates. Each task has specific expected values or outputs the agent can check.
4. **KEY FILES & LOCATIONS**: Exact file paths, descriptions, what's current vs. outdated.
5. **CRITICAL CONTEXT**: Deal-specific information that affects this agent's work. Formatting exceptions, data source notes, IC feedback to incorporate.
6. **OPEN ITEMS**: Deferred work. What's not this agent's problem but needs to be tracked.
7. **WORKFLOW**: What happens after this agent finishes. Who gets dispatched next, what they'll need.

### Validation Gates

Every agent task must have at least one validation gate — a specific, checkable criterion. Examples:
- "Chart 14 negatives must display as ($XX) not $(XX)"
- "Integration_Costs Grand Total must match Detailed_PL row 115 (sign-flipped)"
- "DCF PV of UFCF must equal sum of discounted annual UFCFs within $0.1M rounding"
- "All 75 PNGs must be exactly 1875×975 px"

Gates are pass/fail. If a gate fails, the agent documents the failure and stops — it does not attempt creative workarounds.

### Sub-Agent Splitting

When an agent risks crashing due to compute or context limits:
- Split into sequential sub-agents (A→B pattern)
- First sub-agent does heavy computation
- Second sub-agent does QA and packaging
- Each sub-agent gets its own handoff with focused scope

### Version Control

- Master packages are SHA256-tracked
- Each merge increments the version (v1 → v2 → v3)
- Handoff docs reference the specific version they apply to
- Outdated versions are explicitly marked as superseded

---

## APPENDIX: LESSONS LEARNED

### From a prior deal (US B2B Fintech)

These are real errors and discoveries from a prior deal build. They are included here so future deal teams don't repeat them.

1. **100% product attach assumption**: The seller model assumed every activated logo used every product (card, treasury, checking, savings). Actual attach rates: Card 70%, Treasury 23% of all logos, Expense Mgmt 31%, Accounting 35%, Bill Pay 13%. Treasury balances were 77% overstated against the full logo base. **Lesson**: Always ask "does this model assume 100% attach?" and validate against actual product adoption data.

2. **Churn methodology disconnect**: The Activations tab had segment-level logo attrition rates. The cohort economics tabs (which drive balance and GP forecasts) modeled balance decay without logo exits. The two approaches never reconciled. Empirical analysis from 24 cohort vintages showed 10.6% blended annual logo churn vs. the model's implied SMB rate of 2.9%. **Lesson**: Trace the churn story from end to end. If different tabs use different churn methodologies, flag the disconnect.

3. **CAC definition flattery**: The target's reported CAC excluded GTM leadership comp, payroll taxes, sign-on bonuses, recruiting, and severance — 22.8% of total S&M. This flattered payback by ~2 months. **Lesson**: Always compute CAC on both the company's definition and a fully-loaded basis.

4. **GP concentration**: Top 1% of logos (47) generated 39% of GP. Top 10% (464) generated 80%. Bottom 50% (2,318) generated 0.1%. The "average logo" was a statistical fiction. **Lesson**: Request logo-level GP distribution data. Blended averages mask existential concentration risk.

5. **Segment mix shift masking deterioration**: Middle Market (the best unit economics segment: $1,649/mo GP, 30x LTV/CAC) collapsed from 30% of activations to <1%. Incorporation (the worst: $56/mo GP, 110-month payback) was being deliberately scaled to 20% of forward activations. The blended metrics looked fine; the underlying mix was deteriorating. **Lesson**: Always decompose blended metrics by segment and track mix shift over time.

6. **Treasury vs. Card revenue driven by different logos**: Of the top 20 logos by GP, 14 had zero treasury. The treasury revenue story and the card revenue story were driven by almost entirely different customer sets. **Lesson**: Don't assume product revenue streams are correlated at the customer level.

### From Project Finish (US SaaS/CRM)

These are methodological observations from the Finish build. They are included alongside the a prior deal lessons so future deal teams benefit from both.

7. **Dual waterfall is the correct SaaS revenue architecture**: Tracking logo count and MRR as parallel but distinct waterfalls reveals dynamics that a single-track model misses. A company can show healthy logo growth while MRR declines (if new logos are smaller than churned logos), or vice versa. The Finish model's dual waterfall caught this by design. **Lesson**: For any SaaS deal, the revenue engine must track both logos and revenue at the cohort level. A model that only tracks one is incomplete.

8. **Segment mix drives the deal thesis more than blended averages**: The smallest segment (73% of logos) churns at 6.8%/month — effectively 57% annually. The largest segment (7% of logos) churns at 1.3%/month — 15% annually. A blended churn rate would be meaningless. More critically, the deal thesis depends on which segments grow: if growth comes entirely from the high-churn tier, the deal is a high-churn machine. If the low-churn tier grows its share, unit economics improve dramatically. **Lesson**: Always decompose SaaS metrics by segment and track mix shift. The blended average is the least important number.

9. **Embedded synergies are more analytically rigorous but less IC-friendly**: The Finish model wove cross-sell revenue ("add-on") into every segment tab's cohort waterfall. This means cross-sell logos go through the same retention dynamics as organic logos — analytically correct if cross-sell customers behave like organic ones. But it makes it very hard to answer "what does this deal look like without cross-sell?" — there's no single switch. **Lesson**: Default to modular synergy architecture (separate tabs, clean toggle) unless the Corp Dev Manager has empirical evidence that cross-sell customers behave identically to organic customers and explicitly requests embedded treatment.

10. **CIQ integration for comps is standard and should be preserved**: The Finish model included Capital IQ function calls feeding the Comps and Precedents tabs. This is standard practice on the team and the agent should not disrupt CIQ-linked tabs when building around a team-originated model. **Lesson**: When wrapping a team-built model, treat CIQ-linked tabs as read-only infrastructure, same as a seller model's protected sheets.

11. **INDEX-MATCH vs. CHOOSE for scenario selection**: The Finish model used INDEX-MATCH on a grid layout; the agent standard uses CHOOSE with inline values. Both work. INDEX-MATCH is more flexible for deals with dynamic case additions; CHOOSE is more auditable for agent-built models where case structure is fixed at build time. **Lesson**: The agent defaults to CHOOSE. When wrapping a team-built model that already uses INDEX-MATCH, the agent should not refactor the scenario mechanism — adapt to the existing convention.

12. **Dedicated BUC Output tab is worth the real estate**: The Finish model separated BU Impact into its own tab. This made the single most important number in the deal immediately findable by senior reviewers who don't want to scroll through a 200-row P&L. **Lesson**: BUC Output is now Tab 9 in the constant layer. Every deal model includes it.

---

*End of Model Specification v1.3*
*[AcquirerCo] Corp Dev*
