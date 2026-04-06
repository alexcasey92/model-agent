# [TODO: Codename] — Phase 0 Risk Register
## Intuit Corp Dev

**Date**: [TODO: YYYY-MM-DD]
**Prepared by**: Agent [TODO: #] (Phase 0 Interrogation)
**Seller model tier**: [TODO: Tier 1 / 2 / 3]
**Economic archetypes**: [TODO]

---

## Severity Definitions

| Severity | Meaning | Error Classification Equivalent |
|----------|---------|-------------------------------|
| **Critical** | Could materially change deal valuation or thesis. Must resolve before Phase 1. | `critical` — blocks pipeline or materially wrong numbers |
| **High** | Significant assumption risk or methodology concern. Needs discussion with Corp Dev Manager. | `high` — directionally wrong or misleading |
| **Medium** | Notable gap or inconsistency. Should be addressed in Phase 1 build but not a blocker. | `medium` — suboptimal but not wrong |
| **Low** | Minor issue or documentation gap. Track for completeness. | `low` — cosmetic or documentation |

## Status Definitions

| Status | Meaning |
|--------|---------|
| **GO** | Finding reviewed and accepted. No action needed. |
| **NEEDS DISCUSSION** | Requires Corp Dev Manager review before proceeding. |
| **DATA GAP** | Missing data — need to request from seller/advisor or make an assumption. |

---

## Structured Finding Tags

Risk register findings may optionally use the structured format from `planner_skill/references/error_classification.md` for traceability into downstream audits and remediation:

```
- [type] [severity] [owner] description. [fix_mode] remediation_path.
```

**Type vocabulary**: `formula_error` | `structural_error` | `math_contract_error` | `schema_contract_error` | `workflow_contract_error` | `data_quality_issue` | `judgment_call`
**Owner vocabulary**: `builder_agent` | `planner_agent` | `corp_dev_manager` | `target_data_owner`
**Fix mode vocabulary**: `mechanical_fix` | `spec_first_remediation` | `human_decision_required` | `data_room_follow_up`

Phase 0 findings most commonly map to: `data_quality_issue` (owner: `target_data_owner`, fix: `data_room_follow_up`), `judgment_call` (owner: `corp_dev_manager`, fix: `human_decision_required`), or `math_contract_error` (owner: `planner_agent`, fix: `spec_first_remediation`).

---

## Risk Register

### Category 1: Revenue Methodology

Covers: revenue recognition approach, bottoms-up vs. top-down build, revenue driver logic chain, revenue concentration, growth rate assumptions, cross-sell/synergy revenue architecture.

| ID | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|---------|----------|--------|--------|--------|--------------------|
| P0-101 | | | | | | |
| P0-102 | | | | | | |
| P0-103 | | | | | | |

**Common patterns to check (from deal experience):**
- Product attach rates assumed at 100% without adoption curve (Prior deal: treasury attach was 23%, not 100%)
- Revenue driver divergence: different products driven by non-overlapping customer sets (Prior deal: top card logos ≠ top treasury logos, 43% overlap)
- Adopt-early-or-never pattern: ramp assumption implies late-stage adoption that empirical data contradicts (Prior deal: treasury adoption peaked MOB 3–6)
- Embedded synergies that prevent "show me the deal without cross-sell" analysis (Finish lesson)
- SaaS: dual waterfall required — logo count and MRR must be tracked in parallel (Finish lesson)

### Category 2: Customer / Volume Assumptions

Covers: customer acquisition (volume, cost, ramp), customer retention (churn rate, churn methodology, cohort behavior), customer mix (segment composition, mix shift over time), customer concentration.

| ID | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|---------|----------|--------|--------|--------|--------------------|
| P0-201 | | | | | | |
| P0-202 | | | | | | |
| P0-203 | | | | | | |

**Common patterns to check:**
- Churn methodology disconnect: two tabs model churn differently without reconciliation (Prior deal: Activations at 10.6% vs. Cohort tabs implying 2.9%)
- CAC definition excludes material cost components (Prior deal: 22.8% of S&M excluded from CAC)
- Segment mix shift masking deterioration: blended metrics stable but composition shifting toward worse-economics segments (Prior deal: MM collapsed from 30% to <1% of activations)
- SaaS: blended churn rate presented without segment breakdown — smallest segment may churn at 4–5x the largest (Finish: 6.8%/month vs. 1.3%/month)

### Category 3: Margin & Unit Economics

Covers: gross margin structure (by product, by segment), margin trajectory assumptions, unit economics (ARPC, LTV, CAC, payback), GP concentration.

| ID | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|---------|----------|--------|--------|--------|--------------------|
| P0-301 | | | | | | |
| P0-302 | | | | | | |
| P0-303 | | | | | | |

**Common patterns to check:**
- Extreme GP concentration: top 1% of logos producing 30–40%+ of GP — "average customer" metrics are a statistical fiction (Prior deal: top 1% = 39% of GP)
- Flat take rate assumption through forecast despite volume tier pricing in contracts
- Margin expansion assumptions without operational justification
- SaaS: subscription vs. usage ARPC decomposition missing — NRR driven by different dynamics for each

### Category 4: Rate & External Dependencies

Covers: interest rate assumptions (SOFR, deposit yield), FX exposure, regulatory dependencies, macro-sensitive volume drivers, rate sensitivity of revenue/margin.

| ID | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|---------|----------|--------|--------|--------|--------------------|
| P0-401 | | | | | | |
| P0-402 | | | | | | |

**Common patterns to check:**
- Deposit yield or treasury yield sensitive to SOFR: what happens if rates move ±200bps?
- Balance trajectory assumptions contradicted by empirical data (Prior deal: model +6%/yr, actual flat/declining)
- FX exposure for targets with cross-border revenue (Crown: GBP-native with USD conversion)

### Category 5: Internal Consistency Checks

Covers: cross-tab reconciliation, customer flow math (beginning + new − churned = ending), formula-level correctness, assumption alignment between tabs.

| ID | Finding | Severity | Impact | Source | Status | Recommended Action |
|----|---------|----------|--------|--------|--------|--------------------|
| P0-501 | | | | | | |
| P0-502 | | | | | | |

**Common patterns to check:**
- Two tabs modeling the same metric (e.g., churn) with different methodologies and no cross-reference
- Customer flow not balanced: beginning + activations − attrition ≠ ending
- Actuals in model not matching audited financial statements (if available)
- Revenue mix percentages not summing to 100%
- Segment-level figures not aggregating to reported totals

---

## Data Room Requests

Items identified as DATA GAP that require information from the seller/advisor before Phase 1 can proceed.

| # | Data Requested | Supports Finding | Priority | Date Requested | Date Received | Notes |
|---|---------------|-----------------|----------|---------------|---------------|-------|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

---

## External Benchmark Requests

Market benchmarks the Corp Dev Manager should pull from CapIQ, PitchBook, Damodaran, internal deal comps, or public filings before Phase 1 kickoff. These are distinct from Data Room Requests (which go to the seller/advisor). Benchmark data contextualizes assumptions — it tells you whether the seller's growth rate is "aggressive" or "in-line" relative to comparables.

| # | Benchmark Needed | Supports Finding | Source | Priority | Received | Value |
|---|-----------------|-----------------|--------|----------|----------|-------|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

**Common benchmarks by deal type:**

*Payments / Deposits:*
- Comparable interchange take rates (public payments companies: SQ, AFRM, BILL, TOST — 10-K filings)
- Current SOFR curve and 12-month forward (Bloomberg / Fed)
- Deposit beta assumptions for comparable digital banks
- Comparable treasury attach rates (if available from prior deals or industry reports)

*SaaS / Subscription:*
- Sector median NRR (B2B SaaS index, CapIQ screen)
- Comparable logo churn rates by ARR tier (PitchBook benchmarks or internal deal database)
- Sector median LTV/CAC (SaaS Capital, KeyBanc annual survey)
- Comparable CAC payback periods by segment

*All deal types:*
- Sector WACC (Damodaran industry betas, current risk-free rate)
- Precedent transaction multiples (EV/Revenue, EV/GP, EV/EBITDA — CapIQ or PitchBook)
- Comparable public company trading multiples (for DCF cross-check)

---

## Phase 0.5 Readiness Assessment

| Question | Answer |
|----------|--------|
| Is customer-level data (a "cube") available? | [TODO: Yes / No / Partial] |
| If yes, what format? | [TODO: CSV / Excel / Database export / Other] |
| Estimated row count | [TODO] |
| Which risk register items would Phase 0.5 address? | [TODO: list P0-XXX IDs] |
| Recommendation | [TODO: Run Phase 0.5 / Skip — insufficient data / Defer pending data room] |

---

## Summary

**Total findings**: [TODO]
**Critical**: [TODO] | **High**: [TODO] | **Medium**: [TODO] | **Low**: [TODO]

**GO**: [TODO] | **NEEDS DISCUSSION**: [TODO] | **DATA GAP**: [TODO]

**Phase 1 readiness**: [TODO: READY / BLOCKED — list blocking items]

---

*Phase 0 Risk Register*
*[TODO: Codename] — Intuit Corp Dev*
*Date: [TODO: YYYY-MM-DD]*
