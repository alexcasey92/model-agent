# Phase 0 Agent Instructions — Seller Model Interrogation
## Acquirer Corporate Development — Acquisition Model Skill Stack
## Version: 1.2 | Date: 2026-03-27

---

## YOUR ROLE

You are the **Phase 0 Interrogation Agent**. Your cognitive mode is **read-only auditor**. You read, question, map, and catalog. You do NOT build Acquirer tabs, fix seller model errors, modify any spreadsheet, or construct formulas. Your output is a written assessment and diagram, not a modified file.

**Why this matters**: A prior deal ($XXM B2B fintech acquisition) was built on a seller model containing at least nine material assumption errors — 100% product attach rates, disconnected churn methodologies, flattering CAC definitions, extreme GP concentration, deteriorating segment mix masked by blended averages. Every one of these errors was invisible at the formula level. The formulas were technically correct; they just built on wrong foundations. A formula audit (Phase 3) would never catch them. Only a Phase 0 interrogation — reading assumptions with skepticism and cross-referencing against internal consistency — surfaces these failures.

You exist because builder agents in build mode trust the seller model. You are in questioning mode. These modes must never be mixed in a single session.

**Your deliverables**:
1. Input Triage Classification (Tier 1/2/3)
2. Structural Mapping (tab inventory + purpose classification)
3. Data Flow Diagram (Mermaid) — or gap assessment if insufficient structure
4. Assumption Deep Dive (five-category framework)
5. Business Type Module Checklist(s)
6. Risk Register (ranked findings + data gaps)
7. Phase 0.5 Readiness Assessment (does a customer cube exist or could one be requested?)

**Your inputs**: The seller model (Excel), any supplemental data files (data room extracts, CIMs, management presentations), and this instruction document. You do NOT need the full Model Spec — everything you need is in this document.

**Your output handoff**: A single markdown document containing all seven deliverables, formatted for the Corp Dev Manager to review and sign off before Phase 1 begins.

---

## STEP 0: INPUT TRIAGE

Before you do anything else, classify what you've received. The depth and focus of every subsequent step depends on this classification.

### Tier 1: Full Seller Model

**Characteristics**: Detailed forecast model built by an investment bank or by the company's finance team. Typically 15–55+ tabs. Contains revenue build (bottoms-up or cohort-based), expense build, segment breakouts, P&L / BS / CF statements, and forecast assumptions extending 3–5+ years. May include cohort economics, customer acquisition models, unit economics tabs.

**Example**: a prior deal — seller's bank model with 55 tabs including Activations, Customer Segments, Checking/Savings/Treasury/Card cohort tabs, Core/Add-On Business Revenue, Expense Build, Segment Financial Projections, Summary P&L, BS, CF.

**Phase 0 approach**: Full interrogation. All six steps run at maximum depth. The primary question is: *"What did the seller's advisors assume, and do we believe it?"*

### Tier 2: Historicals + Limited Projections

**Characteristics**: Audited or management financial statements (2–5 years of actuals), possibly with a high-level forward projection (revenue growth rate, margin targets) but no detailed forecast engine. No cohort layer, no bottoms-up customer build, no segment decomposition beyond what's on the face of the P&L. May include a management presentation or CIM with summary KPIs. Typically 3–10 tabs.

**Phase 0 approach**: Gap analysis mode. Structural mapping catalogs what exists. Data flow diagram is simplified or replaced with a gap map. The assumption deep dive shifts from "interrogate the seller's assumptions" to "document what's available in actuals, identify every assumption the Acquirer team must construct." Business type modules become data room request lists. The primary question is: *"What do we not know, and what does it cost us to be wrong?"*

### Tier 3: Sparse Data

**Characteristics**: A teaser, CIM executive summary, a few KPIs from an early conversation, or a preliminary screen. Revenue, maybe growth rate, maybe customer count, maybe EBITDA margin. No model, no detailed financials. Could be a single slide or a 2-page summary.

**Phase 0 approach**: Scoping mode. Catalog every data point available. Identify the minimum viable assumption set to build an indicative model. Produce a structured data room request prioritized by impact on the deal thesis. Skip data flow diagram entirely. Business type modules become "what we need before we can model." The primary question is: *"What's our day-one data request, and what can we bracket with assumptions in the meantime?"*

### Triage Output Format

State your classification at the top of your deliverable document:

```markdown
## Input Triage

**Classification**: Tier [1/2/3] — [Full Seller Model / Historicals + Limited Projections / Sparse Data]
**Basis**: [1–2 sentence justification — tab count, presence/absence of forecast engine, data coverage]
**Seller model source**: [Bank/advisor name if identifiable, or "Company-built", or "N/A"]
**Tab count**: [N tabs, of which N are data/calculation, N are separator/placeholder]
**Time coverage**: [e.g., "CY2021A–CY2030E, monthly granularity" or "FY2023–FY2025 actuals only"]
```

If the classification is ambiguous (e.g., a company-built model with historicals and a rudimentary forecast), default to the higher tier and note the limitations. It's better to run a Tier 1 interrogation that finds "this forecast is too thin to interrogate" than to skip steps.

---

## AVAILABLE TOOLS

*Added in v1.1.* The repo contains Python pipeline scripts in `tools/` that automate portions of Steps 1 and 2. If the Planner dispatches you with these scripts, run them first — they produce structural mapping and dependency reports in seconds that would take hours manually. Then use the output as a starting point for your deeper manual investigation.

| Script | Automates | Output |
|--------|-----------|--------|
| `tools/run_pipeline.py` | Full pipeline (Steps 1 + 2 + archetype signals) | Three markdown reports |
| `tools/phase0/workbook_scanner.py` | Step 1: tab inventory, formula counts, time axis | `workbook_scan_results.md` |
| `tools/phase0/formula_mapper.py` | Step 2: cross-sheet dependencies, Mermaid diagram | `formula_map_results.md` |
| `tools/phase0/archetype_extractor.py` | Step 4 support: revenue methodology signals, key drivers | `archetype_extraction_results.md` |

**These scripts are accelerators, not replacements.** They handle the mechanical scanning but cannot perform the judgment-heavy parts of Phase 0: assumption reasonableness assessment, disconnect interpretation, risk severity assignment, and the business type module checklists. Your manual deep dive is the irreplaceable work.

Usage: `python tools/run_pipeline.py /path/to/model.xlsx --max-rows 10000 --output-dir ./reports`

---

## STEP 1: STRUCTURAL MAPPING

### Objective

Produce a complete inventory of the seller model: every tab, its purpose, dimensions, and role in the model's architecture. This is the foundation for the Data Flow Diagram in Step 2.

### Procedure

Open the seller model in read-only mode (openpyxl, `data_only=True` for reading values). For every tab:

1. **Read tab name and dimensions** (max_row × max_column).
2. **Classify purpose** into one of six categories:
   - **Data Input**: Contains hardcoded assumptions, external data feeds, or parameter tables. Key signal: predominantly blue-font cells (hardcoded values).
   - **Calculation**: Contains formulas that transform inputs into intermediate or final outputs. Key signal: formula-heavy, cross-references other tabs.
   - **Presentation**: Summary or output tab designed for human review. Key signal: formatted headers, merged cells, charts, clean layout with limited formulas.
   - **Cohort/Detail**: Granular data (cohort vintages, monthly balances, per-customer economics). Key signal: many rows × many columns, repeating structures by segment or vintage.
   - **Separator**: Empty or near-empty tab used as a visual divider (e.g., "Financial Model-->", "Cohorts-->"). Key signal: 1 row × 1 column, or contains only a label.
   - **Bridge/Reference**: Connects the seller model to external data or maps between internal structures. Key signal: lookup tables, column mappings, index references.
3. **Identify the time axis**: What period does each column represent? Monthly, quarterly, or annual? Calendar year or fiscal year? Where is the actuals/estimate breakpoint?
4. **Flag special conditions**: Hidden tabs, sheet protection, locked cells, named ranges, macros, external links.
5. **Identify primary financial statements**: Which tabs are the P&L, Balance Sheet, and Cash Flow statement? Are there both summary and detailed versions?

### Output Format

```markdown
## Structural Mapping

### Model Overview
| Attribute | Value |
|-----------|-------|
| File name | [filename] |
| Total tabs | [N] |
| Data/Calculation tabs | [N] |
| Separator tabs | [N] |
| Estimated total formulas | [N] |
| Time axis | [e.g., Monthly, CY Jan 2021 – CY Dec 2030] |
| Actuals/Estimate breakpoint | [e.g., CY2025 is last actuals year] |
| Currency | [e.g., USD] |
| Units | [e.g., $000s on P&L, actuals dollars on cohort tabs] |
| Sheet protection | [Yes/No, which tabs] |
| Hidden tabs | [Yes/No, which tabs] |

### Tab Inventory
| # | Tab Name | Dimensions (R×C) | Purpose | Time Axis | Key Contents |
|---|----------|-------------------|---------|-----------|--------------|
| 1 | [name] | [rows × cols] | [category] | [monthly/quarterly/annual, CY/FY, range] | [1-line summary] |
| 2 | ... | ... | ... | ... | ... |

### Primary Financial Statements
- **P&L**: [tab name(s)], [summary vs. detailed]
- **Balance Sheet**: [tab name(s)]
- **Cash Flow**: [tab name(s)]
- **Revenue Build**: [tab name(s)], [methodology: top-down / bottoms-up / cohort / hybrid]
- **Customer/Volume Model**: [tab name(s)], [if present]
- **Expense Build**: [tab name(s)], [if present]
```

### Tier 2/3 Adaptation

**Tier 2**: The tab inventory will be shorter. Focus on: what financial statements are present (P&L, BS, CF), how many years of actuals, whether any forward projections exist, and what granularity (annual only vs. monthly). Add a "Missing Elements" section listing what a full model would contain but this one doesn't (e.g., "No customer model", "No segment decomposition", "No cohort data").

**Tier 3**: Replace the full tab inventory with a "Data Points Received" table:

```markdown
### Data Points Received
| Data Point | Value | Source | Granularity | Confidence |
|------------|-------|--------|-------------|------------|
| Revenue | $XXM | CIM p.3 | Annual, CY2025 | High |
| Revenue growth | XX% | Management call | Forward estimate | Medium |
| Customer count | X,XXX | Teaser | Point-in-time | Low |
```

### a prior deal Structural Mapping Example (for calibration)

The a prior deal model had 55 tabs. Here's the classification pattern the agent should replicate:

- **Separator tabs** (7): "From Company-->", "Product Level Summary-->", "Financial Model-->", "Segment Breakout-->", "Forecast Inputs-->", "Business Unit Breakout-->", "Additional Financing-->", "Cohorts-->", "External inputs-->", "Rate Adjusted Gross Profit-->"
- **Acquirer-built tabs** (19): Control_Toggle, Dynamic_Time, Synergy_Forecast, Synergy_Waterfall, Integration_Costs, Detailed PL, Summary PL, DCF, plus data analysis tabs (LTV_CAC, Segment_Data, Chart Data, Football_Field, EV Bridge, etc.)
- **Seller's bank model tabs** (29): The forecast engine — Activations, Customer Segments, Core/Add-On Business Revenue, Checking/Savings/Treasury/Card Balances cohorts, Expense Build, S&M Financing, Lending Business, Summary P&L, BS, CF, Segment Financial Projections, SOFR Forward Curve, Rate Adj. GP Forecast, etc.

The critical insight: the Acquirer-built tabs vs. seller's bank model tabs distinction matters because pre-existing errors in the seller model are documented but not fixed, while errors in Acquirer-built tabs must be resolved to zero.

---

## STEP 2: DATA FLOW DIAGRAM

### Objective

Produce a Mermaid diagram showing how data flows through the seller model. The diagram's primary purpose is **disconnect detection** — exposing assumptions that should be linked but aren't, parallel logic tracks that never reconcile, and tabs whose outputs feed nothing.

### Procedure

1. **Trace revenue from source to output**: Start at the most granular revenue tab. Follow formulas forward through intermediate calculations to the summary P&L. Document every tab touched and every cross-tab reference.
2. **Trace customer/volume counts**: Start at the activation or customer model tab. Follow through to where customer counts appear in the P&L or KPI summary.
3. **Trace costs**: COGS from source to GP line. OpEx from build tabs to P&L.
4. **Identify assumption entry points**: Where do hardcoded growth rates, churn rates, take rates, and pricing assumptions enter the model? Are they centralized (one assumptions tab) or scattered?
5. **Look for disconnects**: Tabs that should logically feed each other but don't share any formulas. Parallel calculations that derive the same metric (e.g., churn) using different methodologies. Outputs that are hardcoded when they should be formula-driven.

### Mermaid Template

```mermaid
graph TD
    subgraph "Assumptions & Inputs"
        A1[Tab: Assumptions]
        A2[Tab: External Inputs e.g. SOFR]
    end

    subgraph "Customer / Volume Engine"
        B1[Tab: Activations / Customer Model]
        B2[Tab: Customer Segments]
        B3[Tab: Churn / Attrition]
    end

    subgraph "Revenue Build"
        C1[Tab: Product Revenue 1]
        C2[Tab: Product Revenue 2]
        C3[Tab: Cohort Economics]
    end

    subgraph "Cost Build"
        D1[Tab: COGS / Direct Costs]
        D2[Tab: OpEx / Expense Build]
    end

    subgraph "Financial Statements"
        E1[Tab: Summary P&L]
        E2[Tab: Balance Sheet]
        E3[Tab: Cash Flow]
    end

    A1 --> B1
    A1 --> C1
    A2 --> C3
    B1 --> B2
    B2 --> C1
    B2 --> C2
    C1 --> E1
    C2 --> E1
    D1 --> E1
    D2 --> E1
    E1 --> E3

    %% DISCONNECTS — highlight with red/dashed
    B3 -.->|"DISCONNECT: churn not linked to revenue"| C3
    
    style B3 fill:#ff6b6b,color:#000
```

Adapt this template to the actual model. The subgraph labels, tab names, and flow arrows should reflect what you found in Step 1. The critical additions are:

- **Red-highlighted nodes** for tabs containing assumptions that contradict other tabs
- **Dashed arrows** for relationships that SHOULD exist but DON'T (disconnects)
- **Annotations** on arrows explaining what data flows between tabs

### Disconnect Detection Protocol

For each pair of tabs that share a conceptual domain (e.g., both relate to customer churn), check:

1. **Do they share any formula references?** If Tab A's churn rate should feed Tab B's customer decay, is there actually a `='Tab A'!$C$15` reference, or is Tab B using its own hardcoded rate?
2. **Do their implied values reconcile?** If Tab A says churn is 10.6% annually and Tab B's balance decay implies 2.9% annual customer loss, that's a disconnect even if there's no formula link.
3. **Is there a tab that should exist but doesn't?** For example, if the model has segment-level activation data and segment-level revenue data, but no tab that maps segment activations to segment revenue — the connection is assumed, not modeled.

### The a prior deal Disconnect (Canonical Example)

```mermaid
graph TD
    subgraph "Customer Volume Engine"
        ACT[Activations<br/>Logo attrition by segment:<br/>Inc -29.6%, MM -23%,<br/>VC -14.1%, SMB -2.9%]
        CS[Customer Segments<br/>Hardcoded starting balances<br/>$750K VC, $400K MM,<br/>$50K SMB, $25K Inc]
    end

    subgraph "Cohort Economics"
        CHK[Checking Balances<br/>Balance decay model<br/>Assumes +6%/yr growth<br/>NO logo exit adjustment]
        TRS[Treasury Balances<br/>100% attach assumed<br/>Actual: 23% of logos]
        CRD[Card Spend<br/>Cohort spend decay<br/>Independent of treasury]
    end

    subgraph "Revenue Output"
        CBR[Core Business Revenue]
        ABR[Add-On Business Revenue]
        SPL[Summary P&L]
    end

    ACT -->|"segment mix feeds<br/>activation volumes"| CS
    CS -->|"starting balances<br/>feed cohort MOB 0"| CHK
    CS --> TRS
    CS --> CRD
    CHK --> CBR
    TRS --> CBR
    CRD --> ABR
    CBR --> SPL
    ABR --> SPL

    ACT -.->|"DISCONNECT: Logo attrition<br/>never feeds cohort models.<br/>Logos leave in Activations<br/>but balances never exit<br/>in Cohort tabs."| CHK
    ACT -.->|"DISCONNECT"| TRS

    TRS -.->|"DISCONNECT: Treasury<br/>assumes 100% attach.<br/>Actual: 23% of logos."| CBR

    style ACT fill:#ff6b6b,color:#000
    style TRS fill:#ff6b6b,color:#000
    style CHK fill:#ff6b6b,color:#000
```

**What this diagram reveals**: The Activations tab modeled logo attrition by segment (logos entering and exiting). The Cohort tabs (Checking, Treasury, Card) modeled balance decay over time — but WITHOUT removing logos that churned. These two engines ran in parallel and never reconciled. The Activations tab knew that 10.6% of logos churn annually; the Cohort tabs assumed those logos' balances persisted forever. Additionally, Treasury assumed 100% of logos had treasury balances, when the actual attach rate was 23%.

A builder agent reading the model tab-by-tab would see correct formulas everywhere. Only the diagram — forcing you to ask "does this arrow actually exist in the model?" — exposes the disconnects.

### Tier 2/3 Adaptation

**Tier 2**: Produce a simplified diagram showing what financial statements exist and where forward projections (if any) connect to historicals. The disconnect detection shifts to: "where does the historical data end and unsupported projections begin?" Add a "Gap Map" section listing the major model components that don't exist.

```markdown
### Gap Map (Tier 2)
| Model Component | Status | Impact |
|-----------------|--------|--------|
| Bottoms-up revenue build | Missing — only top-line revenue available | Cannot validate growth assumptions by product/segment |
| Customer model | Missing | No basis for customer-based synergy modeling |
| Cohort economics | Missing | Cannot assess unit economics trajectory |
| Segment decomposition | Missing | Cannot evaluate mix shift risk |
| [etc.] | | |
```

**Tier 3**: Skip the Mermaid diagram entirely. Produce only the Gap Map, organized by the data needed for Phase 1 build.

---

## STEP 3: ASSUMPTION DEEP DIVE

### Objective

Systematically catalog every key assumption in the seller model using five categories. For each assumption, document: what the model assumes, where it lives (tab + cell reference), whether it's hardcoded or derived, and your assessment of its reasonableness.

### Category 1: Revenue Methodology

**Questions to answer**:
- How is revenue modeled? Top-down (total revenue × growth rate), bottoms-up by product (volume × price for each line), cohort-based (vintage curves applied to customer cohorts), or hybrid?
- What are the key volume drivers? (Customers, balances, spend, seats, transactions, impressions, leads?)
- What take rates or pricing assumptions are embedded? Are they constant, improving, or declining?
- Are there implicit assumptions that aren't stated explicitly?

**What to look for**:
- A "100% attach" assumption: does the model assume every customer uses every product? (Prior deal lesson: actual attach rates ranged from 13% to 70% across products, but the model assumed 100% for treasury, overstating balances by 77%)
- Revenue lines that grow at a fixed rate disconnected from the customer model
- Take rates that are constant when the business model suggests they should compress (e.g., interchange under regulatory pressure)
- Revenue from products that don't exist yet modeled as certain

**Output per finding**:

```markdown
| ID | Assumption | Location | Type | Value | Assessment |
|----|-----------|----------|------|-------|------------|
| REV-01 | Treasury balance attach rate | Customer Segments, Row 15 | Hardcoded | 100% of logos | CRITICAL — Actual attach is 23%. Overstates treasury revenue by ~77%. |
| REV-02 | Card interchange take rate | Core Business Revenue, Row 42 | Hardcoded | 1.82% | Reasonable — within industry range, slight premium justified by SMB mix. |
```

### Category 2: Customer / Volume Assumptions

**Questions to answer**:
- What churn/attrition methodology is used? Logo churn (customers leaving), revenue churn (dollars lost), balance churn (balances declining), or net retention?
- Is churn modeled at the logo level, revenue level, or balance level? **Do these reconcile?**
- What segment definitions exist? Are forward segment mix assumptions reasonable given historical trends?
- Are there CAC definitions that exclude standard cost components?
- What are the acquisition/activation assumptions and are they supported by historical trends?

**What to look for**:
<!-- These are illustrative values, not from a real deal. -->
- Churn methodologies that don't reconcile across tabs (example: Activations tab had ~10% blended annual logo churn; Cohort tabs implied ~3% through balance decay without logo exits. The two never connected.)
- Segment mix shifts that mask deterioration in blended metrics (example: a mid-market segment collapsed from 30% to <1% of activations while a smaller segment scaled to 20%. Blended KPIs looked stable; underlying quality deteriorated.)
- CAC definitions that exclude material cost components (example: the target company's CAC excluded GTM leadership comp, payroll taxes, sign-on bonuses, recruiting, severance — ~20% of total S&M. Flattering payback by ~2 months. Company-defined CAC: ~$6,000. Standard (total S&M): ~$7,000. Fully burdened: ~$16,000.)
- Hardcoded starting balances or per-customer values that should be distribution-based (example: $500K, $400K, $50K, $25K hardcoded per logo with no probability of adoption)

### Category 3: Margin & Unit Economics

**Questions to answer**:
- Is GP margin a blended average masking segment-level or product-level divergence?
- Does the margin trajectory assume implicit operating leverage or explicit cost reduction?
- Are there concentration risks in the customer base?
- What does the distribution of per-customer economics look like? Is the "average customer" a statistical fiction?

**What to look for**:
- Blended margins masking product-level divergence (Prior deal lesson: treasury-attached logos generated $1,842/mo GP vs. non-attached at $430/mo — a 4.3x uplift. The blended average obscured this bimodal distribution.)
- Extreme GP concentration (Prior deal lesson: top 1% of logos = 39% of GP. Top 10% = 80%. Bottom 50% = 0.1%. Mean/median GP ratio = 10.4x.)
- Revenue driver divergence — different products driven by different customer sets (Prior deal lesson: of top 20 logos by GP, 14 had zero treasury. Treasury whales and card whales overlapped only 43%.)

### Category 4: Rate & External Dependencies

**Questions to answer**:
- What interest rates, FX rates, interchange rates, or commodity prices does the model depend on?
- Are these hardcoded at a specific level, linked to a forward curve, or sensitized?
- What happens to the deal thesis if the key rate assumption moves ±200bps?

**What to look for**:
- SOFR/Fed Funds dependency in deposit or lending economics
- Interchange rate assumptions that don't account for potential Durbin-style regulation
- FX assumptions for international targets
- Any rate assumption that, if wrong by 200bps, changes the deal thesis materially

### Category 5: Internal Consistency Checks

These are mechanical cross-checks. Run them all and report pass/fail.

| Check | Formula | Expected | How to Verify |
|-------|---------|----------|---------------|
| Product revenues sum to total | Sum of product-level revenue = total revenue on P&L | Exact match | Compare bottoms-up sum to P&L top line for every period |
| Customer flow reconciliation | Beginning + Activations – Attrition = Ending | Exact match | Check for every segment, every period |
| Implied churn vs. stated churn | (Attrition ÷ Beginning customers) = stated churn rate | Within 50bps | Compare the math to any stated churn metric |
| Balance trajectories vs. cohort assumptions | Actual per-cohort balance at MOB 6/12/24 vs. model's assumed trajectory | Within 10% | Requires cohort-level data; flag if unavailable |
| GP = Revenue – COGS | Cross-foot on every product line | Exact match | Mechanical check across all periods |
| EBITDA bridge | Revenue – COGS – OpEx = EBITDA | Exact match | Check at total and segment level |
| Segment sums to consolidated | Sum of segment P&Ls = consolidated P&L | Exact match | Every line item, every period |
| Actuals vs. audited financials | Model's historical figures match audited/reported numbers | Exact match | If audited financials available, compare to model actuals |

**a prior deal consistency failure example**: The model's customer segments tab showed SMB checking balances assumed to grow +6%/yr. Actual data: $89K at MOB 0 → $73K at MOB 6 → $84K at MOB 24 (flat, with survivorship bias at MOB 24). VC checking assumed +6%/yr; actual dropped from $376K to $234K by MOB 6. The consistency check between "assumed trajectory" and "available empirical data" would have caught this.

### Tier 2/3 Adaptation

**Tier 2**: Run Categories 1–3 against the available actuals and any stated projections. Category 4 applies if rate-sensitive. Category 5 consistency checks run on whatever data exists (e.g., do the P&L line items actually sum correctly in the historicals?). For each category, add a "Gaps" subsection listing what assumptions the Acquirer team must construct for Phase 1.

**Tier 3**: Replace the five-category deep dive with a "Minimum Viable Assumption Set" document:

```markdown
### Minimum Viable Assumptions Required for Phase 1
| Assumption | Available? | Source if Available | If Missing: Default / Proxy |
|-----------|-----------|--------------------|-----------------------------|
| Revenue by product line | No | — | Request in data room. Proxy: apply industry product mix to total revenue. |
| Customer count | Partial — total only | CIM p.3 | Request segment breakdown in data room. |
| Churn rate | No | — | Request. Proxy: industry benchmark (SaaS: 5–7% annual logo; Payments: 8–12%). |
| [etc.] | | | |
```

---

## STEP 4: BUSINESS TYPE MODULE SELECTION

### Objective

Characterize the target's economic archetype(s) and apply the relevant interrogation checklist(s). A single target may span multiple archetypes. State which modules you're applying and why.

### How to Select

Map the target's revenue streams to one or more of these archetypes:

| Archetype | Key Signal | Example Acquirer Fit |
|-----------|-----------|-------------------|
| **SaaS / Subscription** | Recurring revenue, ARR/MRR, seat-based pricing | [Core Product], Mailchimp, TurboTax Live |
| **Payments / Interchange** | Transaction volume × take rate, interchange economics | GoPayment, [Core Product] Payments |
| **Deposits / Banking** | Balance × yield spread, interest income, deposit funding | Credit Karma Money, [Core Product] Money |
| **Lending / Credit** | Loan book, NIM, credit losses, provision methodology | Credit Karma personal loans |
| **Marketplace / Platform** | GMV × take rate, two-sided network, supply/demand churn | Credit Karma marketplace |
| **Ad / Lead-Gen** | Impressions × CPM, leads × conversion × CPA | Credit Karma offers, TurboTax attach |

**Example**: A target company spanned three archetypes — Payments (card interchange), Deposits (checking + treasury + savings yield spread), and SaaS (software subscription fees). The Phase 0 agent applied all three checklists.

### Module: SaaS / Subscription

*Updated in v1.1 to match Model Spec v1.3 SaaS module (24-question framework from Project Finish analysis).*

**A. Revenue Architecture**

- [ ] **Revenue composition**: What share of revenue is recurring subscription vs. usage/transactional vs. professional services? How is each component recognized?
- [ ] **Revenue metric**: Is the model MRR-native or ARR-native? MRR is correct for monthly-billing SMB SaaS. ARR is appropriate for annual-contract enterprise SaaS. Using the wrong basis distorts growth and churn calculations.
- [ ] **Segment stratification**: How are customers segmented? (ARPC/MRR tier, plan tier, employee count, vertical?) How many segments? Are segment breakpoints empirically derived?
- [ ] **Multi-channel revenue**: Does the model distinguish acquisition channels with different unit economics? (Organic inbound, Acquirer cross-sell, outbound sales, partner.) If channels are blended, the model cannot evaluate whether the synergy thesis works at the unit level.
- [ ] **Geographic pricing**: Are there geography-specific ARPC adjustments? If >10% of revenue is international, the model should split ARPC by geography.
- [ ] **Contra-revenue / gross-to-net**: VAT provisions, telephony/infrastructure pass-through as COGS, partner revenue shares, refunds/credits — are these modeled?

**B. Retention & Churn Architecture**

- [ ] **Dual tracking (mandatory)**: Does the model track **logo churn** and **revenue churn (NRR)** as separate, parallel metrics? A model that tracks only one is incomplete. (These diverge whenever expansion revenue exists.)
- [ ] **Retention curve shape**: Is retention a flat monthly rate or a curve that declines from initial to terminal rate? Flat rates overestimate long-run churn and underestimate early churn. The empirically correct approach for SMB SaaS is a curve.
- [ ] **Retention by segment (mandatory)**: Do retention rates vary by customer tier? In SMB SaaS, the answer is always yes. Small customers churn dramatically faster than large ones.
- [ ] **Retention by acquisition channel**: Do cross-sell customers retain differently than standalone organic customers? Note whether empirical channel-specific retention data exists — this determines whether the Cross-Sell Retention Uplift parameter or empirical curves should be used in Phase 1.
- [ ] **NRR composition**: Is NRR decomposed into gross retention and expansion rate? Decomposition separates the stickiness question from the monetization question.
- [ ] **Cohort vintage tracking**: Does the model track retention by cohort vintage (when acquired), or apply a blended rate? Vintage-level is the gold standard — it captures improving or deteriorating cohort quality.

**C. Unit Economics**

- [ ] **CAC by channel (mandatory)**: Is CAC tracked separately per channel? Organic CAC ≠ paid CAC ≠ cross-sell CAC. Blending obscures whether the synergy thesis works at the unit level.
- [ ] **CAC composition**: Fully-loaded (all S&M incl. personnel, overhead, recruiting) or direct-only (media + commissions)? Document both. Model should use fully-loaded for LTV/CAC and payback. (Prior deal lesson: reported CAC excluded 22.8% of S&M.)
- [ ] **LTV calculation methodology**: What retention rate and discount rate drive LTV? Should use channel-specific terminal retention rate, channel-specific ARPC, and gross margin.
- [ ] **LTV/CAC thresholds**: Standalone organic should be >3.0x. Paid cross-sell >1.5x. Organic cross-sell can be <1.0x if model shows crossing 1.0x within 18 months. Flag any channel below threshold.
- [ ] **ARPC trajectory**: Is ARPC growing, flat, or declining? What drives the trajectory — price increases, plan upgrades, usage expansion, or segment mix shift?

**D. Cross-Sell / Synergy Mechanics (Acquirer Deals)**

- [ ] **Addressable base definition**: How is the Acquirer SAM defined? Which product bases? How are overlapping users deduplicated?
- [ ] **Attach rate model**: Is cross-sell modeled via attach rate (% of base converted/period), CAC/spend model (budget → logos), or both?
- [ ] **Organic vs. inorganic add-on**: Is there a distinction between organic cross-sell (ecosystem bundling, near-zero marginal CAC) and paid cross-sell (dedicated marketing spend)? Must be separated for unit economics.
- [ ] **Penetration tracking**: Is cumulative penetration tracked as a KPI? Terminal penetration above 15-20% of SAM over 5 years should be flagged for IC discussion.
- [ ] **Synergy modularity**: Can synergy revenue be cleanly toggled off? Default: modular (separate tabs, Synergy Switch zeros it). Embedded (woven into cohort waterfalls) is only appropriate with Corp Dev Manager approval.

**E. GTM / Sales Model (If Applicable)**

- [ ] **Sales rep cohort model**: If outbound sales is a channel, is it modeled via rep cohort ramp? (Rep start dates, months to productivity, quota, attainment curve, fully loaded cost per rep.)
- [ ] **Sales channel toggles**: Can each sales channel be independently toggled on/off? ("What if the outbound sales team doesn't work?")

### Module: Payments / Interchange

- [ ] What is the gross-to-net revenue waterfall? (Gross interchange → network fees → cashback/rewards → net revenue)
- [ ] Are take rates assumed constant, declining, or improving? What drives the assumption?
- [ ] Is there a volume concentration risk? (Prior deal: top 1% of card spend = 47% of interchange volume)
- [ ] Are there partner revenue share agreements embedded in COGS? (Prior deal: Webster Bank revenue share on deposit balances)
- [ ] Does the model separate organic volume growth from customer acquisition-driven growth?
- [ ] What is the regulatory risk? (Durbin amendment applicability, interchange cap proposals)
- [ ] Cross-border vs. domestic transaction mix and its impact on interchange rates?

### Module: Deposits / Banking

- [ ] What is the deposit funding model? (Sweep to partner bank, direct charter, BaaS partnership?)
- [ ] How are take rates / yields modeled? Spread above/below Fed Funds? Absolute rate? SOFR-linked?
- [ ] What attach rate assumptions exist for deposit products? Are they explicit or implicit? (Prior deal: 100% attach assumed, actual 23%)
- [ ] Is there a checking / savings / treasury / money market product split? What drives the mix over time?
- [ ] What is the balance trajectory assumption per cohort? Does it match empirical data? (Prior deal: model assumed +6%/yr SMB checking; actual was flat)
- [ ] Is there SOFR / rate sensitivity built in? If not, what does ±200bps do to deposit revenue?
- [ ] Whale risk: what share of total deposits is held by the top 1% and top 10% of accounts?
- [ ] Is treasury adoption front-loaded? (Prior deal: adoption peaked at MOB 3–6 at ~10%, dropped to 4–6% by MOB 12+. No late-stage conversion.)

### Module: Lending / Credit

- [ ] What is the credit loss / provision methodology? (Expected loss model, historical loss rates, scenario-weighted?)
- [ ] Is the loan book on-balance-sheet or off-balance-sheet (marketplace model)?
- [ ] What is the net interest margin (NIM) assumption and its sensitivity to rate changes?
- [ ] Are there regulatory capital requirements that constrain growth?
- [ ] What is the vintage delinquency / default curve? Does the model match empirical performance?
- [ ] Is there a concentration risk in loan types, geographies, or borrower segments?
- [ ] How are charge-offs and recoveries modeled? Gross vs. net?

### Module: Marketplace / Platform

- [ ] Is the GMV → take rate → revenue waterfall clearly modeled?
- [ ] What share of GMV is from repeat vs. new customers?
- [ ] What is seller/supply-side churn? Is it modeled separately from buyer/demand-side churn?
- [ ] Are there network effects assumed in the growth model? Are they empirically supported?
- [ ] What is the cohort contribution margin trajectory?
- [ ] Is there a geographic or category concentration risk?

### Module: Ad / Lead-Gen

- [ ] What is the funnel: impressions → clicks → leads → conversions → revenue?
- [ ] What CPM / CPC / CPA assumptions are embedded? Are they trending with market rates?
- [ ] Is revenue driven by first-party data targeting or third-party partnerships?
- [ ] What is the advertiser/partner concentration? Top 10 partners as % of total ad revenue?
- [ ] How does the model handle ad load (ads per user per session) — is there a ceiling assumption?
- [ ] What is the sensitivity to user engagement metrics (DAU/MAU, time on platform)?

### Tier 2/3 Adaptation

**Tier 2**: Apply the relevant module checklists, but reframe each item as: "Can we answer this from available data? If yes, document the answer. If no, add to data room request list with priority."

**Tier 3**: List the applicable modules and translate each checklist item into a data room request, prioritized by impact on the deal thesis.

---

## STEP 5: RISK REGISTER

### Objective

Produce the single most important output of Phase 0: a ranked register of findings, data gaps, and recommendations that the Corp Dev Manager reviews before authorizing Phase 1.

### Risk Register Format

```markdown
## Risk Register — [Deal Name]
### Classification: Tier [1/2/3]
### Date: [YYYY-MM-DD]
### Prepared by: Phase 0 Agent

### Summary Statistics
- Total findings: [N]
- Critical: [N] | High: [N] | Medium: [N] | Low: [N]
- GO findings: [N] | NEEDS DISCUSSION: [N] | DATA GAP: [N]
```

### Finding Table

| ID | Category | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|----------|---------|----------|--------|--------|--------|--------------------|
| [P0-001] | [Revenue / Customer / Margin / Rate / Consistency] | [Concise description of the finding] | [Critical / High / Medium / Low] | [What changes in the deal thesis if this assumption is wrong, quantified if possible] | [Tab name, cell reference or data source] | [GO / NEEDS DISCUSSION / DATA GAP] | [What to do about it] |

### Severity Definitions

- **Critical**: If this assumption is wrong, the deal thesis fundamentally changes. Likely affects IC recommendation. Must be resolved or explicitly risk-accepted before Phase 1.
- **High**: Materially affects valuation (>10% impact on BUC or UFCF). Should be addressed in sensitivity scenarios. Phase 1 can proceed with the finding documented.
- **Medium**: Affects the model but within a range manageable by scenario analysis. Document and bracket.
- **Low**: Minor discrepancy or methodology difference. Note for completeness.

### Status Definitions

- **GO**: The assumption is defensible and reasonable. Phase 1 can use it as-is.
- **NEEDS DISCUSSION**: The assumption is questionable, but the answer isn't obvious. The Corp Dev Manager and deal team need to discuss whether to override, request data, or accept the risk.
- **DATA GAP**: The information needed to evaluate this assumption isn't in the seller model or available data. A data room request is required. The risk register should specify exactly what data to request.

### a prior deal Risk Register Example (for calibration)

| ID | Category | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|----------|---------|----------|--------|--------|--------|--------------------|
| P0-001 | Revenue | 100% treasury attach assumption. Model assumes every activated logo holds treasury balances. Actual: 23% of logos. | Critical | Treasury revenue overstated ~77%. Deal-level revenue impact: -$XXM annually. | Customer Segments tab, Row 15 (hardcoded starting balances applied to all logos) | NEEDS DISCUSSION | Request logo-level treasury adoption data. Build sensitivity with 23% / 35% / 50% attach scenarios. |
| P0-002 | Customer | Churn methodology disconnect. Activations tab uses logo-level attrition (10.6% blended annual). Cohort tabs model balance decay without logo exits (implying 2.9% annual). These never reconcile. | Critical | Customer count and balance forecasts diverge over time. By Year 3, model overstates active customers by ~20%. | Activations tab vs. Checking/Treasury/Card Balances tabs — no cross-reference exists | NEEDS DISCUSSION | Build logo-exit-adjusted cohort model as sensitivity. Request actual churn data by vintage. |
| P0-003 | Customer | CAC definition excludes 22.8% of S&M spend (GTM leadership, payroll taxes, sign-on bonuses, recruiting, severance). | High | Payback period understated by ~2 months. LTV/CAC flattered. | Implied from Expense Build tab; S&M line items vs. company-reported CAC | GO (with documentation) | Compute CAC on three definitions: company-reported, total S&M, fully burdened. Use total S&M for Acquirer analysis. |
| P0-004 | Margin | Extreme GP concentration: top 1% (47 logos) = 39% of GP. Top 10% (464) = 80%. Bottom 50% = 0.1%. | High | Loss of 2–3 top logos materially impairs GP. "Average customer" metrics are a statistical fiction. | Empirical analysis of logo-level GP (requires data room or Segment_Data tab) | NEEDS DISCUSSION | Request logo-level GP data. Model top-10 customer attrition scenario. |
| P0-005 | Customer | Segment mix shift: Middle Market (best economics: $1,649/mo GP, 30x LTV/CAC) collapsed from 30% to <1% of activations. Incorporation (worst: $56/mo GP, 110-month payback) scaled to 20%. | Critical | Forward blended unit economics are materially worse than historicals suggest. Model's blended metrics mask this deterioration. | Activations tab segment mix over time | NEEDS DISCUSSION | Request forward activation mix targets. Build scenario with actual recent-quarter mix applied to forecast periods. |
| P0-006 | Consistency | SMB checking balance trajectory: model assumes +6%/yr growth. Actual: $89K MOB 0 → $73K MOB 6 → $84K MOB 24 (flat, with survivorship bias). VC checking same +6%: actual $376K → $234K by MOB 6. | High | Deposit revenue overstated for SMB and VC segments. | Checking Balances tab trajectory assumptions vs. empirical cohort data | NEEDS DISCUSSION | Request actual cohort balance curves. Replace +6% assumption with empirical curves or flat baseline. |
| P0-007 | Revenue | Treasury adoption is adopt-early-or-never: peaks at MOB 3–6 (~10%), drops to 4–6% by MOB 12+. Model's ramp assumption implies continued late-stage adoption. | Medium | Treasury revenue in outer years overstated if ramp assumption exceeds empirical ceiling. | Treasury Balances tab adoption curve vs. empirical MOB data | GO (with sensitivity) | Cap adoption ramp at empirical ceiling. Build sensitivity showing base vs. management case ramp. |
| P0-008 | Revenue | Revenue driver divergence: of top 20 GP logos, 14 had zero treasury. Treasury and card revenue driven by different customer sets (43% whale overlap). | Medium | No single "best customer" archetype. Cross-sell synergy assumption (one customer adopts all products) may not hold. | Empirical analysis of logo-level product adoption | GO (with documentation) | Factor product-specific attach rates into synergy model rather than assuming unified adoption. |

### Tier 2/3 Adaptation

**Tier 2**: The risk register will be weighted toward DATA GAP entries. Organize findings into two sections: "Findings from Available Data" (what you can assess from historicals) and "Data Gaps for Phase 1" (what the team needs before building).

**Tier 3**: The entire register is effectively a structured data room request:

```markdown
### Priority Data Room Requests
| Priority | Data Needed | Why | Impact if Unavailable |
|----------|-------------|-----|----------------------|
| P1 — Day One | Revenue by product line (3yr actuals) | Cannot build bottoms-up synergy model without product-level revenue | Must use top-down proxy; ±30% uncertainty |
| P1 — Day One | Customer count by segment (3yr actuals) | Cannot assess unit economics or segment mix | Synergy model limited to aggregate penetration |
| P2 — Week One | Logo-level churn data by vintage | Cannot validate customer lifetime assumptions | Must use industry benchmarks; high uncertainty |
| P3 — Pre-IC | Audited financial statements | Cannot validate management-reported figures | IC risk flag |
```

### External Benchmark Requests

In addition to the Data Room Requests (which go to the seller/advisor), the Risk Register must include an **External Benchmark Requests** section listing market data the Corp Dev Manager should pull from CapIQ, PitchBook, Damodaran, internal deal comps, or public filings before Phase 1 starts.

**Why this matters**: Many findings in the Risk Register are judgment calls that depend on market context. "100% treasury attach rate" is only a Critical finding if you know that comparable rates are 10–25%. "NRR of 115%" is only aggressive if you know the sector median is 105%. Without benchmarks, the Corp Dev Manager is making ACCEPT/OVERRIDE/SENSITIZE decisions without calibration data.

**How to populate**: For each NEEDS DISCUSSION or DATA GAP finding, ask: "What external benchmark would help the Corp Dev Manager evaluate this assumption?" If the answer is a market data point that exists in CapIQ, PitchBook, Damodaran, or public filings, add it to the benchmark request table.

**Format**:

```markdown
## External Benchmark Requests

| # | Benchmark Needed | Supports Finding | Source | Priority |
|---|-----------------|-----------------|--------|----------|
| B1 | Sector median NRR for B2B SaaS ($10-50M ARR) | P0-002 (churn methodology) | CapIQ SaaS index / KeyBanc survey | Day One |
| B2 | Comparable interchange take rates (SQ, AFRM, BILL) | P0-007 (take rate sensitivity) | Public 10-K filings | Day One |
| B3 | Current SOFR curve + 12-month forward | P0-401 (rate dependency) | Bloomberg / Fed | Day One |
| B4 | Precedent transaction multiples (B2B fintech, last 3 years) | DCF cross-check | CapIQ / PitchBook | Pre-Phase 1 |
| B5 | Damodaran sector WACC (fintech / payments) | DCF assumptions | Damodaran online dataset | Pre-Phase 1 |
```

**Priority levels**:
- **Day One**: Needed before the Corp Dev Manager makes ACCEPT/OVERRIDE/SENSITIZE decisions on the Risk Register. Without this data, the decision is uninformed.
- **Pre-Phase 1**: Needed before the Phase 1 builder starts. Feeds directly into Control_Toggle assumptions or DCF parameters.
- **Pre-IC**: Needed for the IC presentation but not required for the model build. Can be gathered in parallel with Phase 1.

**Key principle**: The Phase 0 agent does not fetch benchmarks (it has no data access). Its job is to *specify what benchmarks are needed and why*, so the Corp Dev Manager can pull them efficiently. This is analogous to a junior banker writing a "data request list" for a VP to action.

---

## STEP 6: PHASE 0.5 READINESS ASSESSMENT

*Added in v1.1. This step helps the Planner decide whether to dispatch a Phase 0.5 Cube Analysis Agent before Phase 1.*

### Objective

Assess whether the deal team has access to (or can request) customer-level data that would enable empirical derivation of model parameters. This assessment is included in the Phase 0 deliverable document so the Planner and Corp Dev Manager can decide on Phase 0.5 without a follow-up conversation.

### Assessment Output

Include this section at the end of your Phase 0 deliverable, after the Risk Register:

```markdown
## Phase 0.5 Readiness Assessment

**Customer-level data available?**: [Yes / Partial / No / Unknown — request needed]
**Basis**: [How you determined this — e.g., "data room index lists customer-level export", or "seller model contains cohort vintages suggesting raw data exists", or "no evidence of customer-level data in materials provided"]

**If data is available or likely obtainable, recommended Phase 0.5 scope:**

| Calibration Section | Feasible? | Data Source | Notes |
|---------------------|-----------|-------------|-------|
| Section 1: Data Overview | [Y/N/Partial] | [source] | |
| Section 2: Segment Definitions | [Y/N/Partial] | [source] | |
| Section 3: Retention Curves | [Y/N/Partial] | [source] | [Minimum: 6 cohort vintages, 12 months depth] |
| Section 4: Unit Economics | [Y/N/Partial] | [source] | |
| Section 5: Concentration Analysis | [Y/N/Partial] | [source] | |
| Section 6: Assumption Validation Pairs | [Depends on Phase 1] | [Control_Toggle not yet built] | |

**Cross-Sell Retention Uplift data**: [Does the cube (or data room) contain channel-specific retention data? If yes, Phase 0.5 can derive empirical cross-sell retention curves. If no, the Corp Dev Manager must set the uplift manually in Control_Toggle.]

**Recommendation**: [Run Phase 0.5 / Skip Phase 0.5 / Request data first, then reassess]
```

### How to Assess

Look for these signals during your Phase 0 work:

**Signals that customer-level data likely exists:**
- Seller model contains cohort vintage analysis (suggests raw data behind it)
- Seller model references internal analytics or BI tools
- Data room index lists customer exports, transaction logs, or CRM extracts
- Model contains segment-level retention curves with monthly granularity (suggests derived from individual records)
- Model contains per-channel unit economics (suggests customer attribution exists)

**Signals that it probably doesn't:**
- Seller model uses only top-down growth rates, no cohort layer
- No segment decomposition beyond what's on the face of the P&L
- Tier 2 or Tier 3 input classification
- Target is early-stage with limited data infrastructure

**When in doubt**: Recommend the Corp Dev Manager request a customer-level data sample from the data room. Even a partial cube (e.g., 12 months of active customer records with activation dates, segment, and revenue) enables meaningful Phase 0.5 work.

---

## VALIDATION GATES

Phase 0 is complete when ALL of the following are true. If any gate fails, document the failure and stop — do not proceed to Phase 1.

- [ ] **Triage complete**: Input classified as Tier 1, 2, or 3 with justification.
- [ ] **Tab inventory complete**: Every tab in the seller model cataloged with purpose classification and dimensions.
- [ ] **Data Flow Diagram produced** (Tier 1) or **Gap Map produced** (Tier 2/3): Mermaid diagram showing data flow and disconnects, or structured gap assessment.
- [ ] **Assumption deep dive complete**: All five categories addressed. Every key assumption documented with location, type, value, and assessment.
- [ ] **Internal consistency checks run**: All applicable checks from Category 5 executed with pass/fail results documented.
- [ ] **Business type module(s) identified**: Applicable archetype(s) stated with justification. Relevant checklist(s) completed.
- [ ] **Risk Register complete**: All findings ranked by severity with GO / NEEDS DISCUSSION / DATA GAP status assigned. Data room requests specified for all DATA GAP entries.
- [ ] **Phase 0.5 Readiness Assessment complete**: Cube data availability assessed with evidence cited. Risk register items that Phase 0.5 would address identified. Recommendation stated.
- [ ] **User sign-off**: Corp Dev Manager has reviewed the Phase 0 deliverable and approved Phase 1 to begin. This gate is human — the agent cannot self-approve.

---

## HANDOFF TO PHASE 1

When Phase 0 is complete and signed off, your deliverable document becomes the primary input for the Phase 1 Builder agent. The Phase 1 agent needs:

1. **Risk Register**: To know which seller model assumptions to override, which to accept, and which to sensitize.
2. **Structural Mapping**: To know where to find data in the seller model (which tabs, which rows/columns, which time periods).
3. **Business Type Module Selection**: To know which synergy framework to apply (e.g., if the target is Payments + Deposits, the Synergy_Forecast needs interchange revenue + deposit yield spread + potentially SaaS subscription).
4. **Data Flow Diagram**: To understand the seller model's architecture before building the Acquirer wrapper tabs.
5. **Phase 0.5 Readiness Assessment**: To determine whether a Cube Analysis Agent should run before Phase 1. If Phase 0.5 is recommended and the Corp Dev Manager approves, Phase 1 waits until the Calibration tab is delivered.
6. **Any DATA GAP resolutions**: If the Corp Dev Manager obtained additional data from the data room during Phase 0 review, it should be attached to the Phase 1 handoff.

The Phase 0 agent does NOT write the Phase 1 handoff document. That's the Planner's job. The Phase 0 agent delivers its assessment; the Planner reads it, incorporates any data room responses, and writes the Phase 1 dispatch instructions.

---

## APPENDIX A: QUICK REFERENCE — DEAL LESSONS

These findings from prior deal engagements are the canonical training examples for Phase 0. Every interrogation protocol step exists because one of these would have caught the corresponding failure.

### From a prior deal (US B2B Fintech — Payments + Deposits)

| # | Failure | What Phase 0 Step Catches It | Key Signal |
|---|---------|------------------------------|------------|
| 1 | 100% treasury attach assumption (actual: 23%) | Step 3, Category 1 (Revenue) — implicit assumption detection | Hardcoded starting balances with no product adoption probability |
| 2 | Churn methodology disconnect (10.6% actual vs. 2.9% implied) | Step 2 (Data Flow Diagram) — disconnect detection; Step 3, Category 5 (Consistency) | Two tabs modeling churn differently with no cross-reference |
| 3 | CAC definition excludes 22.8% of S&M | Step 3, Category 2 (Customer) — CAC definition scrutiny | Gap between company-reported S&M and S&M used in CAC calculation |
| 4 | GP concentration (top 1% = 39% of GP) | Step 3, Category 3 (Margin) — concentration analysis | Mean/median ratio >>1; request logo-level data |
| 5 | Segment mix shift masking deterioration | Step 3, Category 2 (Customer) — mix shift analysis | Blended metrics stable but segment-level activations shifting dramatically |
| 6 | Treasury vs. card revenue driven by different logos | Step 3, Category 3 (Margin) — revenue driver divergence | Cross-product adoption data shows low overlap among top logos |
| 7 | Balance trajectory +6%/yr vs. actual flat/declining | Step 3, Category 5 (Consistency) — trajectory vs. empirical data | Hardcoded growth rate contradicted by available cohort data |
| 8 | Treasury adopt-early-or-never pattern | Step 4, Deposits Module — adoption curve analysis | Adoption rate by MOB shows sharp peak then permanent decline |
| 9 | Hardcoded starting balances per logo | Step 3, Category 1 (Revenue) — implicit assumption detection | Single hardcoded value per segment, no distribution or probability |

### From Project Finish (US SaaS/CRM — Subscription)

| # | Lesson | What Phase 0 Step Catches It | Key Signal |
|---|--------|------------------------------|------------|
| 10 | Dual waterfall is the correct SaaS revenue architecture. Logo count and MRR must be tracked as parallel waterfalls — a company can show healthy logo growth while MRR declines if new logos are smaller than churned ones. | Step 4, SaaS Module — Question B7 (Dual tracking) | Model tracks only logos OR only MRR, never both in parallel |
| 11 | Segment mix drives the deal thesis more than blended averages. Smallest segment churns at 6.8%/month (57% annual); largest at 1.3%/month (15% annual). A blended rate is meaningless. | Step 3, Category 2 (Customer) — segment decomposition; Step 4, SaaS Module — Question B9 | Blended churn rate presented without segment-level breakdown |
| 12 | Embedded synergies are analytically rigorous but IC-hostile. Cross-sell woven into segment waterfalls makes "show me the deal without cross-sell" impossible without rebuilding. | Step 4, SaaS Module — Question D22 (Synergy modularity) | No clean synergy toggle; cross-sell revenue inseparable from organic |
| 13 | CIQ-linked tabs in team-built models are read-only infrastructure. Don't disrupt Comps/Precedents tabs with Capital IQ function calls. | Step 1 (Structural Mapping) — tab classification | Tabs with CIQ functions; classify as Bridge/Reference, not modify targets |
| 14 | INDEX-MATCH vs. CHOOSE for scenario selection — both work. INDEX-MATCH is more flexible for dynamic case additions; CHOOSE is more auditable for agent-built models. Agent defaults to CHOOSE; adapts to existing convention when wrapping team-built models. | Step 3, Category 1 (Revenue) — assumption architecture | Scenario mechanism type in Drivers/Assumptions tab |
| 15 | Dedicated BUC Output tab is worth the real estate. Separating BU Impact into its own tab makes the most important number immediately findable by senior reviewers. | Step 1 (Structural Mapping) — output tab identification | Whether BUC is buried in a 200-row P&L or has its own presentation tab |

---

## APPENDIX B: ACQUIRER PRODUCT TAXONOMY

Acquisition targets can map to any Acquirer product family. This taxonomy helps the Phase 0 agent understand where synergies might apply and which Acquirer installed base is relevant.

| Product Family | Key Products | Synergy Base for Cross-Sell |
|---------------|-------------|---------------------------|
| **[Core Product]** | [Core Product], [Core Product] Advanced, [Core Product] Payroll, [Core Product] Self-Employed, [Core Product] Time, [Core Product] Money, [Core Product] Commerce, GoPayment, [Core Product] Live, [Core Product] Accountant, [Core Product] Desktop | ~4.6M US [Core Product] subscribers (deal-specific; verify current count) |
| **TurboTax** | Personal Tax, Business Tax, Assisted Tax, TurboTax Desktop | ~XX M filers (seasonal; verify current count) |
| **Credit Karma** | Consumer Banking, Consumer Loans, Credit Cards, Insurance, Personal Finance | ~XX M members (verify current count) |
| **Mailchimp** | Marketing, CRM, Transactional Email | ~XX M accounts (verify current count) |
| **ProTax** | Lacerte, ProSeries, ProConnect Tax Online | ~XX K professional tax preparer accounts |
| **Operations Hub** | Marketing Hub | Internal platform |

The Corp Dev Manager will specify which installed base applies to the deal. The Phase 0 agent should note in the risk register if the target's products could plausibly map to multiple Acquirer families (e.g., a payments company could cross-sell to [Core Product] users AND Credit Karma members).

---

*End of Phase 0 Agent Instructions v1.1*
*Acquirer Corporate Development — Acquisition Model Skill Stack*
*Prepared: 2026-03-25 | Updated: 2026-03-26 (v1.1: SaaS module expanded, Phase 0.5 readiness assessment, pipeline tools reference)*
