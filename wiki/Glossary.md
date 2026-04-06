# Glossary

Definitions for terms used throughout the M&A Skill Stack.

---

**80016** — Acquirer GL account code for M&A deal costs (advisory fees, etc.). Excluded from BU Impact because it's a GAAP-only item.

**BU Impact** — Business Unit Contribution Impact. Pre-integration EBITDA + integration costs, net of GAAP-only deal costs (acct 80016). Acquirer's primary M&A valuation metric — this is what IC evaluates.

**BUC Output** — Dedicated presentation tab (Tab 9) showing the BU Impact bridge and trajectory. Pure presentation layer — all formulas link to Detailed_PL and Integration_Costs.

**Calibration** — Tab 8 in the Acquirer Constant Layer. Contains empirical summary statistics derived from the customer cube (segment definitions, retention curves, unit economics, concentration analysis). Populated by the Phase 0.5 Cube Analysis Agent. Read-only during Phase 1 — the model builder references it but never modifies it.

**Cognitive Mode Separation** — Design principle: each AI agent session operates in exactly one mental frame (auditor, builder, adversarial). Modes never mix. Prevents the class of errors where builder agents trust seller model assumptions instead of questioning them.

**Control_Toggle** — The master input tab in every Acquirer acquisition model. Contains scenario selection, deal parameters, and all togglable assumptions.

**Cross-Sell Retention Uplift** — A visible, scenario-toggleable parameter in Control_Toggle that adjusts cross-sell customer retention rates relative to standalone curves. Set by the Corp Dev Manager per deal based on current Acquirer multi-product retention data. Zeroed when Synergy Switch is OFF or when empirical channel-specific data exists in the Calibration tab.

**Cross-sell Base** — The Acquirer installed customer base used for synergy modeling. Deal-specific — could be [Core Product] subscribers, Credit Karma members, Mailchimp accounts, TurboTax filers, or ProTax preparer accounts.

**Cube** — Raw customer-level data file (typically 100K–1M rows) sourced from the data room or target company management. Input to Phase 0.5. Contains individual customer records with activation dates, revenue, product usage, and segment attributes.

**Cube Analysis Report** — Markdown document produced by the Phase 0.5 Cube Analysis Agent alongside the Calibration tab. Contains the executive summary, data quality assessment, segmentation rationale, retention curve commentary, unit economics observations, concentration risk analysis, recommended assumptions, and open questions for the Corp Dev Manager.

**DCF** — Discounted Cash Flow tab. Runs both 5-year and 10-year horizons from the Detailed_PL output.

**Detailed_PL** — The combined P&L tab that layers synergy revenue, integration costs, and standalone financials into a consolidated view. Also includes EVP_PL (Executive Vice President-level summary).

**Dual Waterfall** — SaaS revenue architecture where logo count and MRR are tracked as parallel but distinct cohort waterfalls. Logos decay by the retention curve; MRR decays by NRR (which includes expansion). The two diverge whenever expansion revenue exists.

**Dynamic_Time** — Tab that maps calendar year periods to Acquirer fiscal year periods via the 7/12 + 5/12 bridge.

**Economic Archetype** — Classification of how a target company makes money. Six types: SaaS/Subscription, Payments/Interchange, Deposits/Banking, Lending/Credit, Marketplace/Platform, Ad/Lead-Gen. A target can span multiple.

**FY Bridge (7/12 + 5/12)** — Acquirer's fiscal year runs Aug–Jul. Seller models are typically calendar year. The bridge formula: 5 months of CY_N + 7 months of CY_N+1 = FY_N+1. Dynamic_Time manages this mapping.

**IB Color Standard** — Cell formatting convention: Blue = hardcoded inputs, Black = same-sheet formulas, Green = cross-sheet links, Yellow fill = key assumptions.

**IC** — Investment Committee. The internal Acquirer body that approves/rejects acquisitions.

**Integration_Costs** — Tab modeling 8-quarter post-close integration spend by XFN category. Costs stored as positive absolutes, sign-flipped on import to Detailed_PL.

**Layer 1 (Hardcode Layer)** — The first layer of the two-layer output architecture used in cube analysis and model construction. Python/pandas aggregation results written as blue-font hardcoded values via openpyxl. Layer 1 values are static snapshots — they do not update when upstream data changes.

**Layer 2 (Formula Layer)** — The second layer of the two-layer output architecture. Excel formulas that reference Layer 1 hardcodes or other tabs. Layer 2 provides dynamic calculations (ratios, cross-references, scenario toggles) that recalculate when inputs change. The separation ensures aggregation accuracy (Layer 1) while preserving Excel-native interactivity (Layer 2).

**NRR (Net Revenue Retention)** — The percentage of revenue retained from existing customers over a period, including expansion (upsells, cross-sells, price increases). NRR > 100% means existing customers are growing. Tracked separately from logo churn in the dual waterfall architecture.

**Master Package** — The versioned bundle of all deal files (model, deck, handoffs). Tracked via SHA256 hash for integrity.

**Phase 0 / 0.5 / 1 / 2 / 3** — The phases of a deal build. Phase 0 = Seller model interrogation. Phase 0.5 = Customer cube analysis (conditional). Phase 1 = Acquirer layer build. Phase 2 = Charting & IC deck. Phase 3 = Audit & delivery.

**Phase 0.5** — Customer Cube Analysis. Conditional workflow phase between Phase 0 (Interrogation) and Phase 1 (Build). The Cube Analysis Agent derives empirical model parameters from raw customer data and outputs the Calibration tab. Skipped when no customer-level data is available.

**Planner** — The strategic coordinator agent role. Dispatches sub-agents, validates output, writes handoffs. Never builds, audits, or charts directly.

**Retention Curve** — Monthly retention rates modeled as a curve declining from an initial rate to a terminal rate, rather than a flat monthly rate. Captures the empirical pattern that churn is highest in months 1–3 and declines as surviving customers demonstrate product-market fit. Can be parameterized as an exponential decay function.

**[Core Product] Penetration Rate** — The assumed percentage of [Core Product] subscribers (or other cross-sell base) that adopt the target's product post-acquisition. Key scenario-toggled lever in synergy modeling.

**Risk Register** — Phase 0 output. Ranked list of findings with severity (Critical/High/Medium/Low) and status (GO / NEEDS DISCUSSION / DATA GAP).

**Seller Model** — The financial model provided by the target's advisors (investment bank or company-built). The Acquirer layer wraps it; it is never modified directly.

**Synergy_Forecast** — Monthly-granularity tab (55+ columns) modeling post-acquisition synergy revenue. Must be monthly to support the FY bridge.

**Synergy_Waterfall** — Annual/FY summary tab that aggregates Synergy_Forecast output. Feeds into Detailed_PL.

**Tier 1 / 2 / 3** — Input classification. Tier 1 = full seller model (15–55+ tabs). Tier 2 = historicals + limited projections. Tier 3 = sparse data/teaser only.

**Unit Economics Dashboard** — Tab 10 in the Acquirer Constant Layer. Consolidates per-channel and per-segment unit economics (CAC, LTV, LTV/CAC, ARPC, payback months) in a single view, paired with empirical benchmarks from the Calibration tab.
