# Phase Orchestration Reference
## Acquirer Corp Dev — Planner Skill

Detailed Planner responsibilities, gate checklists, and decision trees for each phase. The SKILL.md provides the overview; read this file when entering a phase or handling exceptions.

---

## Section 1: Phase Details

### Phase 0: Seller Model Interrogation

**Duration**: 1–2 agent sessions.

**Planner's pre-dispatch checklist:**
- [ ] Deal parameters collected (Step 1 of Deal Intake)
- [ ] Economic archetype(s) classified (Step 2)
- [ ] Cross-sell base identified (Step 3)
- [ ] Input material classified as Tier 1/2/3 (Step 4)
- [ ] Phase 0 Agent Instructions file (`instructions/phase0_agent_instructions.md`) ready to dispatch
- [ ] Seller model (Excel) and any supplemental files ready to attach

**Planner's handoff to Phase 0 agent includes:**
- `instructions/phase0_agent_instructions.md` — the agent reads this as its primary instructions
- Seller model file
- Any supplemental files (CIMs, data room extracts, management presentations)
- A brief context block: codename, target description, archetype(s), tier, and any Corp Dev Manager guidance on priority risk areas

**What the Phase 0 agent returns:**
1. Input Triage Classification (Tier 1/2/3)
2. Structural Mapping (tab inventory + purpose classification + time axis)
3. Data Flow Diagram (Mermaid) showing tab dependencies and disconnects
4. Assumption Deep Dive (Revenue, Customer/Volume, Margin/Unit Econ, Rate Dependencies, Internal Consistency)
5. Business Type Module Checklist(s) — completed for all applicable archetypes
6. Risk Register — ranked findings with severity (Critical/High/Medium/Low) and status (GO / NEEDS DISCUSSION / DATA GAP)
7. External Benchmark Requests — market data the Corp Dev Manager should pull from CapIQ, PitchBook, Damodaran, or public filings before Phase 1 kickoff

**Planner's review protocol:**
1. Read the Risk Register first. Sort by severity.
2. For each DATA GAP item: draft a data room request for the Corp Dev Manager.
3. For each NEEDS DISCUSSION item: prepare a summary for the Corp Dev Manager with your recommendation (accept, override, or sensitize).
4. For each GO item: confirm the finding is documented — these are accepted risks.
5. Cross-check the Data Flow Diagram against the Structural Mapping. Every tab should appear in both.
6. Verify the Assumption Deep Dive covers all five categories. Flag any category that seems thin.
7. Review the External Benchmark Requests. Confirm each benchmark links to a specific Risk Register finding. Flag any NEEDS DISCUSSION finding that lacks a corresponding benchmark request — the Corp Dev Manager may be making the decision without calibration data.
8. Present the review to the Corp Dev Manager for sign-off.

**Phase 0 gate:**
- [ ] Corp Dev Manager has reviewed the Phase 0 deliverable
- [ ] All DATA GAP items either resolved (data received) or explicitly deferred with documented impact
- [ ] All NEEDS DISCUSSION items resolved to GO (accepted), OVERRIDE (with documented replacement assumption), or SENSITIZE (scenario range defined)
- [ ] External Benchmark Requests reviewed — Day One benchmarks either received or explicitly waived by Corp Dev Manager
- [ ] Corp Dev Manager approves Phase 1 to begin

**Decision tree — Phase 0 exceptions:**

```
DATA GAP found in Risk Register
    │
    ├── Data available in data room?
    │   ├── YES → Corp Dev Manager requests it. Pause Phase 0, resume when data arrives.
    │   └── NO → Document the gap. Corp Dev Manager decides:
    │       ├── Proceed with proxy assumption → Document proxy + uncertainty range. GO with sensitivity.
    │       └── Deal-breaker → Escalate. Phase 0 may terminate the process.
    │
NEEDS DISCUSSION item
    │
    ├── Corp Dev Manager agrees with seller assumption → GO. Document acceptance.
    ├── Corp Dev Manager overrides → Document the override value and rationale. OVERRIDE.
    └── Corp Dev Manager wants scenario range → Define base/bull/bear values. SENSITIZE.
```

---

### Phase 0.5: Customer Cube Analysis (conditional)

**Duration**: 1–2 agent sessions.

**Trigger**: Phase 0.5 runs when the Corp Dev Manager confirms that customer-level data (a "cube") is available. If no cube is available (Tier 2/3 deals, pre-LOI without data room access), skip to Phase 1 with Calibration tab marked "N/A — Insufficient Data."

**Planner's pre-dispatch checklist:**
- [ ] Phase 0 signed off
- [ ] Customer cube file identified and accessible (CSV, Excel, or database extract)
- [ ] Risk Register available (Phase 0.5 agent prioritizes deriving empirical answers to flagged risks)
- [ ] Corp Dev Manager has confirmed any known segment definitions or preferences

**Planner's handoff to Phase 0.5 Cube Analysis Agent includes:**
- `instructions/phase05_cube_instructions.md` — the agent reads this as its primary instructions
- `spec/model_spec_v1.md` — reference architecture (Tab 8 Calibration schema, Part D methodology)
- Raw customer data file (the cube)
- Signed-off Risk Register from Phase 0
- Any Corp Dev Manager guidance on segmentation preferences, priority parameters, or known data quality issues

**What the Phase 0.5 agent returns:**
1. Calibration Tab (Excel) — Sections 1–6 as defined in Model Spec Tab 8, including cube-to-P&L reconciliation in Section 1
2. Cube Analysis Report (markdown) — data quality assessment (with P&L reconciliation), segmentation rationale, retention curve commentary (with cohort vintage quality trend), unit economics observations, early red flag assessment (if any triggers fired), concentration risk, recommended assumptions, open questions

**Planner's review protocol:**
1. Review data quality flags. If critical issues (>5% missing key fields, >1% duplicates), discuss with Corp Dev Manager before accepting.
2. Review cube-to-P&L reconciliation — if gap >5%, understand what the cube covers vs. the full business before accepting downstream metrics.
3. Review segment definitions — are breakpoints reasonable? Do populations per segment support statistical reliability?
4. Review retention curve fits — check R² and fit recommendations. Flag any "Use observed values" segments.
5. Review cohort vintage quality trend — if deteriorating, ensure Phase 1 builder uses Recent-era retention parameters (not blended average) for base case.
6. Review unit economics — are LTV/CAC ratios above threshold minimums per channel?
7. Review Early Red Flag Checkpoint — if any flags fired, present to Corp Dev Manager for kill/continue decision before committing to Phase 1.
8. Review concentration analysis — any whale risk flags?
9. Confirm Cross-Sell Retention Uplift treatment: if empirical channel-specific data exists, set uplift to 0%; if not, confirm Corp Dev Manager has set the uplift value.
10. Present to Corp Dev Manager for sign-off.

**Phase 0.5 gate:**
- [ ] Calibration tab Sections 1–5 populated (Section 6 may be partial)
- [ ] Cube-to-P&L reconciliation completed and gap documented
- [ ] Retention curve fits computed for all viable segment × channel combinations
- [ ] Cohort vintage quality diagnostic completed (trend documented)
- [ ] Early Red Flag Checkpoint evaluated (clear or flags escalated to Corp Dev Manager)
- [ ] Unit economics internally consistent
- [ ] Corp Dev Manager has reviewed and signed off
- [ ] Cross-Sell Retention Uplift confirmed (either empirical or manually set)

**Decision tree — Phase 0.5 exceptions:**

```
Data quality issues in cube
    │
    ├── Missing values in key fields (<5%) → Proceed with documented limitations
    ├── Missing values in key fields (>5%) → Flag for Corp Dev Manager. May need to request cleaner data.
    ├── Cube-to-P&L gap >10% → Stop. Request clarification from target on cube coverage before proceeding.
    └── Insufficient data depth (<6 cohort vintages for a segment × channel)
        → Collapse channel into segment-level aggregate. Note limitation in Cube Analysis Report.

Early Red Flag Checkpoint fires
    │
    ├── 1–2 flags (any severity) → Include Red Flag Assessment in report. Proceed to Steps 5–6.
    │   Present flags to Corp Dev Manager alongside full analysis.
    ├── 3+ HIGH-severity flags → Include Red Flag Assessment with recommendation to review
    │   before committing to Phase 1. Still proceed to Steps 5–6 (data supports the decision).
    └── Corp Dev Manager decides kill/continue. Planner adjusts Phase 1 scope accordingly.

Cohort vintage quality deteriorating
    │
    └── Planner instructs Phase 1 builder to use Recent-era retention parameters
        for base case, or run sensitivity with both blended and Recent-era inputs.

Phase 0.5 results contradict Phase 0 findings
    │
    └── Corp Dev Manager updates Risk Register with new evidence.
        May change risk severity ratings (e.g., Phase 0 flagged churn as high risk,
        but cube shows retention is actually strong → downgrade to Medium).
```

---

### Phase 1: Acquirer Layer Build

**Duration**: 2–5 agent sessions depending on model complexity.

**Planner's pre-dispatch checklist:**
- [ ] Phase 0 signed off
- [ ] Phase 0.5 signed off (if applicable) — Calibration tab ready for insertion
- [ ] Risk Register findings categorized: ACCEPT / OVERRIDE / SENSITIZE
- [ ] Data room responses (if any) incorporated
- [ ] External Benchmark Requests: Day One benchmarks received and available for Control_Toggle parameterization (sector WACC, comparable multiples, sector median NRR/churn, etc.)
- [ ] Build order confirmed: Dynamic_Time → Control_Toggle → Calibration (insert, do not modify) → [Archetype Revenue Engine] → Integration_Costs → Detailed_PL → BUC_Output → DCF → UE_Dashboard
- [ ] Synergy parameters defined: cross-sell base identity, penetration rate scenarios, volume drivers, take rates, margin assumptions
- [ ] Cross-Sell Retention Uplift confirmed (if SaaS deal with synergy thesis)
- [ ] Integration cost estimates available (or placeholder ranges approved)

**Planner's handoff to Phase 1 Builder includes:**
- Model Spec (`spec/model_spec_v1.md`) — the Builder references Part A for tab architecture, Part B for seller model interface
- Phase 0 deliverable (the entire output document) — the Builder uses the Structural Mapping and Risk Register
- Seller model (Excel)
- Corp Dev Manager's resolved decisions on Risk Register items
- Synergy parameters and scenario definitions for Control_Toggle
- External benchmark data received (sector WACC, comparable multiples, etc.) — for DCF and Control_Toggle parameterization
- Any data room responses received since Phase 0
- Reminder: Builder must follow the Mid-Tab Checkpoint Protocol for tabs with 30+ monthly columns (Synergy_Forecast, Segment Cohort tabs) and log checkpoint results in the handoff doc

**Phase 1 build order and per-tab gates:**

| Tab | Build Order | Gate |
|-----|------------|------|
| Dynamic_Time | 1st | FY/CY mapping correct. Column ranges match seller model periods. Stub months calculated correctly. |
| Control_Toggle | 2nd | All scenario values populated. CHOOSE() architecture verified — switching B2 propagates everywhere. Synergy switch independently toggleable. Dashboard summary matches expectations. |
| Synergy_Forecast | 3rd | Mid-tab checkpoints completed and logged (cols 1-5, 6-15, remainder). Monthly granularity (55+ columns). All inputs linked to Control_Toggle (zero hardcoded values). FY aggregation rows at bottom match Dynamic_Time column mapping. |
| Synergy_Waterfall | 4th | Annual figures reconcile to Synergy_Forecast FY aggregation rows (exact match, zero tolerance). Unit economics computed. |
| Integration_Costs | 5th | All costs stored as positive absolutes. Grand Total correct. Output rows clearly labeled for Detailed_PL import. 8-quarter window with Q1–Q4 CEO Funds / Q5–Q8 department mapping. |
| Detailed_PL | 6th | Standalone revenue matches seller model via SUM() with Dynamic_Time ranges. Synergy revenue matches Synergy_Waterfall. Integration costs imported with sign-flip. BU Impact = Pre-Integration EBITDA + Integration Costs (net of deal costs). Integrity checks (rows 89–91 equivalent) all pass. UFCF build components sum correctly. |
| DCF | 8th (core) | UFCF inputs match Detailed_PL. Discount factors use mid-year convention with stub proration. PV of UFCF = sum of discounted annual UFCFs within $0.1M rounding. Sensitivity grids populated (minimum 5×5). |
| Calibration | Insert (do not modify) | Inserted from Phase 0.5 output. Read-only — model builder references it but never modifies it. If Phase 0.5 did not run, tab is marked "N/A — Insufficient Data." |
| BUC_Output | 9th | All formulas link to Detailed_PL and Integration_Costs. No original calculations. BU Impact bridge is complete. BUC trajectory matches Detailed_PL. |
| UE_Dashboard | 10th | Per-channel and per-segment metrics populated. All formulas link to Detailed_PL, Archetype Revenue Engine, S&M, and Calibration. Empirical column links to Calibration tab. Blended summary cross-foots. |

**SaaS-specific build order** (when Archetype Revenue Engine = Segment Cohort Tabs):

The Payments/Deposits build order above uses Synergy_Forecast (3rd) → Synergy_Waterfall (4th). For SaaS deals, the archetype engine replaces those two slots with a multi-tab revenue engine. The rest of the constant layer (Integration_Costs 5th → Detailed_PL 6th → DCF 8th → BUC_Output 9th → UE_Dashboard 10th) is unchanged.

| Tab | Build Order | Gate |
|-----|------------|------|
| Segment Cohort Tab 1 (largest or anchor segment) | 3rd | Mid-tab checkpoints completed and logged (cols 1-5, 6-15, remainder — cohort waterfalls are highest-risk for cascading errors). Build from parameterized template. All segment-specific parameters (retention curve, ARPC, new logo %, CAC, geographic split) linked to Control_Toggle — zero hardcoded values. Logo waterfall reconciles: beginning + new − churned = ending. MRR waterfall reconciles: beginning + new + expansion − contraction − churned = ending. Retention curves match Calibration tab (or documented overrides). Per-channel logo and MRR waterfalls functional. |
| Segment Cohort Tabs 2–N (remaining segments) | 4th | Mid-tab checkpoint after first 5 columns to verify clone preserved correct cross-sheet refs. Clone Tab 1 structure. Only Control_Toggle row references change — formula structure is identical. Same gates as Tab 1 per segment. Each tab independently validated before proceeding. |
| Summary Tab | 5th (archetype) | Aggregates all segment tabs via SUM across segments for each row. Total logos, total MRR, total new logos, total churn all cross-foot. Blended retention rates computed (weighted by logo count or MRR as appropriate). Per-channel aggregation populated for unit economics. |
| Revenue Tab | 6th (archetype) | MRR-to-recognized-revenue conversion correct. Subscription revenue = Σ(monthly MRR) annualized via Dynamic_Time column mapping. Usage revenue modeled (% of subscription or standalone driver). Revenue by segment and by channel populated. Revenue growth and mix rows computed. Check rows pass. |
| Model Tab (consolidation) | 7th (archetype) | Revenue from Revenue tab. Contra-revenue, COGS, and OpEx sections populated. Gross profit and margin correct. Integration expenses linked from Integration_Costs (with sign-flip). BU Impact computed. CAC, LTV, LTV/CAC, ARPC metrics feed UE_Dashboard. All formulas reference upstream tabs — no original hardcoded values. |

Note: "Build order" numbers above are within the archetype engine. The full deal build order is: Dynamic_Time (1st) → Control_Toggle (2nd) → Calibration (insert) → Segment Cohort Tabs → Summary → Revenue → Model → Integration_Costs → Detailed_PL → BUC_Output → DCF → UE_Dashboard. Integration_Costs follows the Model tab because the Model tab's integration expense rows link *from* Integration_Costs — but Integration_Costs itself has no dependency on the archetype engine and can be built in parallel if needed.

**SaaS-specific revenue engine gates:**
- [ ] Logo waterfalls reconcile per segment (beginning + new − churned = ending)
- [ ] MRR waterfalls reconcile per segment (beginning + new + expansion − contraction − churned = ending)
- [ ] Total MRR cross-foots to Revenue tab
- [ ] Retention curves per segment match Calibration tab values (or documented overrides in Control_Toggle)
- [ ] Summary tab totals cross-foot to sum of individual segment tabs (zero tolerance)
- [ ] Revenue tab annualization uses Dynamic_Time column mapping (not hardcoded month counts)
- [ ] Model tab BU Impact matches Detailed_PL BU Impact (or feeds it, depending on consolidation approach)

**Phase 1 master gate:**
- [ ] All core tabs built (7 core + up to 3 supporting)
- [ ] Zero new formula errors (pre-existing seller model errors documented, not fixed)
- [ ] All integrity checks pass
- [ ] Control_Toggle dashboard metrics match Detailed_PL
- [ ] Calibration tab inserted (if Phase 0.5 ran) — Assumption Validation Pairs (Section 6) populated and reviewed
- [ ] Model recalculated via recalc.py
- [ ] recalc.py output confirms no circular references

**Decision tree — Phase 1 exceptions:**

```
Builder finds seller model inconsistency not caught in Phase 0
    │
    ├── Inconsistency affects Acquirer layer formulas?
    │   ├── YES → Add to Risk Register. Builder stops on affected tab.
    │   │   Planner writes the override assumption with Corp Dev Manager.
    │   │   Builder resumes with override applied.
    │   └── NO → Document in Risk Register for Phase 3 audit. Continue build.
    │
Builder agent approaching context/compute limits
    │
    ├── How many tabs remain?
    │   ├── 1–2 tabs → Push to finish if quality won't degrade.
    │   └── 3+ tabs → Split into sub-agents (Builder 1A → 1B).
    │       1A completes current tabs + validates.
    │       1B picks up remaining tabs + runs final cross-tab validation.
    │
Corp Dev Manager changes deal parameters mid-build
    │
    ├── Change affects Control_Toggle only (scenario values, rates)?
    │   └── Update Control_Toggle. Re-run recalc.py. Verify downstream propagation.
    │
    ├── Change affects build scope (new product line, different cross-sell base)?
    │   └── Pause. Re-evaluate Synergy_Forecast structure. May require tab redesign.
    │       Write new Builder handoff for affected tabs.
    │
    └── Change affects time horizon (close date shift)?
        └── Update Dynamic_Time. Re-run recalc.py. Verify all SUM() ranges still correct.
```

---

### Phase 2: Charting & IC Deck

> **Note:** Phase 2 instructions are not yet shipped. The orchestration guidance below describes the planned workflow.

**Duration**: 3–6 agent sessions (charts are compute-intensive).

**Planner's pre-dispatch checklist:**
- [ ] Phase 1 model complete and validated
- [ ] Master data workbook created (prior deal pattern: [DealName]_Master_Data.xlsx with reconciled tabs)
- [ ] Deck structure document written (slide inventory, chart placements, narrative arc)
- [ ] Chart inventory defined (chart ID, title, chart type, data source, slide placement)
- [ ] Acquirer chart SKILL.md available (styling rules, color palette, dimension specs)
- [ ] Narrative text drafted for Type A slides (or assigned to a separate narrative agent)

**Phase 2 agent chain (typical):**

```
Chart Builder Agent(s)     →  Chart QA / Revision Agent(s)  →  PPTX Assembler Agent
   Generates PNGs              Fixes formatting issues           Places charts on slides
   from master data             per Planner's QA notes           adds text, source lines
```

The Planner manages this chain. Common sub-agent patterns from a prior deal:
- Agent 9 (initial chart build) → Agent 9A (revisions per user feedback) → Agent 9B (supplemental charts) → Agent 9C (formatting fixes + new charts)
- Agent 10 (PPTX build v1) → Agent 10B (PPTX rebuild after chart updates)

**Chart QA gates (apply to every PNG):**
- [ ] Dimensions: exactly 1875×975 px
- [ ] Negative format: `($XX)` not `$(XX)` — dollar sign inside parens
- [ ] Color palette: Grey (#6B6C72) actuals, Blue (#236CFF) estimates, Green (#7FD000 or #3CB043) secondary, Orange (#FF8000) tertiary
- [ ] X-axis labels: grey for actuals periods, blue for estimate periods
- [ ] Data labels: present on all segments, label color matches series color
- [ ] No Y-axis, no gridlines, no chart title (title in slide text box)
- [ ] Footer rows below x-axis with growth rates (where applicable)
- [ ] Data values trace to master data workbook (spot-check minimum 3 charts per batch)

**PPTX QA gates:**
- [ ] Correct slide count (main + appendix)
- [ ] Every chart placed in correct TL/TR/BL/BR position per deck structure doc
- [ ] Narrative text present on all Type A slides, absent on Type B slides
- [ ] Source lines correct per slide (note any slides with non-standard source lines)
- [ ] Slide titles match deck structure doc (including any rewrites)
- [ ] Fonts render correctly (Inter)
- [ ] Opens and renders in PowerPoint without errors

**Decision tree — Phase 2 exceptions:**

```
Chart QA finds formatting issues
    │
    ├── < 10 issues → Single revision agent with fix list
    ├── 10–50 issues → Dedicated revision agent with categorized fix spec
    └── 50+ issues → Split: revision agent for fixes + separate agent for any new charts
        (prior deal pattern: Agent 9C handled 77 fixes + 4 new charts)

PPTX review finds issues
    │
    ├── Chart-level issues (wrong data, bad formatting) → Back to chart revision cycle
    ├── Slide-level issues (wrong placement, missing text) → PPTX patch agent
    └── Structural issues (slide order, new slides needed) → Full PPTX rebuild agent
        (Rebuild is preferred over patch when slide numbering changes)

Deck structure changes mid-Phase 2
    │
    ├── New slide added → Increment deck structure version. Full PPTX rebuild.
    ├── Chart replaced → Update chart in master package. PPTX rebuild or patch.
    └── Narrative rewrite → PPTX patch (text-only change, no chart impact).
```

---

### Phase 3: Audit & Delivery

**Reference**: `instructions/phase3_audit_instructions.md` — dispatch alongside `spec/model_spec_v1.md`.

Phase 3 uses a **two-tier architecture** that reflects the iterative reality of deal work: continuous audit throughout the build, plus a terminal adversarial review before IC.

#### Tier 1: Continuous Audit Library

**Duration**: ~15 minutes per run. Runs throughout the deal lifecycle — not a discrete phase.

**7 modular check suites** (each independently callable):
1. Formula Health Scan (`recalc.py` + error classification)
2. Cross-Tab Reconciliation (every major tab pair: Synergy_Waterfall ↔ Synergy_Forecast, Detailed_PL ↔ Integration_Costs, Detailed_PL ↔ DCF, etc.)
3. Scenario Propagation (toggle cycling + spot-checks)
4. Sign Convention & Unit Compliance
5. Color & Format Compliance (IB color standard)
6. Dynamic_Time Column Mapping
7. Revenue Chain Integrity (deal-type-specific end-to-end trace)

**When Tier 1 runs** (see Appendix B of the instruction doc for full trigger-to-suite mapping):
- After every Phase 1 Builder session
- After any parameter change (close date, scenario toggle, assumption update)
- Before any interim deliverable (P&L snapshot, charts for BU finance working session)
- After any remediation fix
- On demand by the Corp Dev Manager

**Tier 1 output**: Pass/fail checklist with error locations. No narrative, no judgment — purely mechanical. Reports are timestamped and accumulate as the deal's audit trail.

#### Tier 2: Terminal IC Audit

**Duration**: 1–2 agent sessions.

**Planner's pre-dispatch checklist:**
- [ ] Phase 1 model complete (all Acquirer tabs — 7 core + supporting tabs)
- [ ] Phase 2 deck complete (PPTX reviewed in PowerPoint), if narrative audit is in scope
- [ ] `instructions/phase3_audit_instructions.md` ready to dispatch
- [ ] Model Spec available for Auditor reference
- [ ] Risk Register available (from Phase 0, with any Phase 1 additions)
- [ ] Calibration tab available (if Phase 0.5 ran) for Calibration validation audit level
- [ ] Most recent Tier 1 audit report available

**Planner's handoff to Auditor includes:**
- `instructions/phase3_audit_instructions.md` — the agent reads this as its primary instructions
- Completed model (Excel)
- Completed deck (PPTX), if available
- Model Spec (`spec/model_spec_v1.md`) as audit reference
- Risk Register (current version, including any Phase 1 overrides)
- Calibration tab (if Phase 0.5 ran)
- Most recent Tier 1 audit report
- Audit scope directive: "Tier 2 full"

**Auditor runs Tier 1 verification + four adversarial levels:**

**Level 1 — Deep formula audit:**
- Every cell in every Acquirer tab references the *correct* source (not just a source)
- No broken links (all cross-sheet references resolve)
- No circular references
- All CHOOSE() formulas reference the correct Control_Toggle cell
- Green-font cells actually reference other tabs; black-font cells don't
- No `data_only=True` save accidents (formulas replaced with cached values)
- Zero new formula errors

**Level 2 — Structural audit:**
- 2x assumption shock: plausible extreme numbers, not errors?
- Zero scenario: synergy switch OFF zeros all synergy revenue gracefully?
- Negative scenario: negative EBITDA handled correctly downstream?
- Row insertion fragility in seller model → Detailed_PL SUM() ranges
- Hardcode leaks: scenario-specific values outside CHOOSE()?
- Configured CY→FY bridge holds for all FY periods?
- Time boundary behavior: month 1 of synergies, Q8 integration window end

**Level 3 — Calibration validation** (if Phase 0.5 ran):
- All Assumption Validation Pairs populated with delta and status
- Aggressive flags have corresponding IC discussion items in Risk Register
- Cross-Sell Retention Uplift either empirically grounded or documented
- Segment definitions match between Control_Toggle and Calibration
- Attach rates validated against empirical data (the 100%-attach trap)
- Churn methodology alignment (logo vs. revenue vs. balance)

**Level 4 — Narrative audit** (if deck available):
- Headline metrics match current model output exactly
- No stale numbers from prior iterations
- Chart data labels match master data workbook
- Source lines accurate
- Narrative arc coherent (no logical contradictions between slides)

**Phase 3 gate:**
- [ ] Tier 2 audit report produced with findings: CLEAN / FINDING (with severity and remediation path)
- [ ] If FINDING: remediation work packages written for each Critical/High finding
- [ ] Remediation dispatched to Phase 1 (formula/structural) or Phase 2 (chart/narrative)
- [ ] Re-audit on affected sections only (not full re-audit)
- [ ] Final audit report clean
- [ ] IC Readiness Assessment: IC-READY or REMEDIATION REQUIRED
- [ ] Corp Dev Manager approves delivery

### IC Simulation (optional, post-Phase 3)

**When to use**: After Phase 3 Tier 2 clears and before the Corp Dev Manager walks into the IC room. This is not a mechanical audit — it's an analytical stress test. The IC Simulator reviews the model and deck as a skeptical decision-maker, not as a formula checker.

**Why this exists as a separate mode**: Phase 3 Tier 2 asks "is the model mechanically correct?" (formula references, sign conventions, cross-tab reconciliation). The IC Simulation asks "is this analysis persuasive?" (assumption credibility, analytical gaps, narrative weaknesses). A model can pass every Phase 3 check and still get shredded in the IC room because the analytical narrative doesn't hold up to scrutiny.

**Cognitive mode**: Challenging. The agent does NOT check formulas, audit formatting, or validate reconciliation. It reads the output as a senior decision-maker would — looking for the analytical vulnerabilities that an adversarial questioner would exploit.

**Planner's handoff to IC Simulation Agent includes:**
- Completed model (Excel) — the agent reads model outputs, not formula mechanics
- Completed deck (PPTX or deck structure doc + chart PNGs)
- Model Spec (`spec/model_spec_v1.md`) — for architecture context
- Risk Register (current version) — the agent should know what risks were already identified
- Calibration tab and Cube Analysis Report (if Phase 0.5 ran) — empirical grounding
- Deal context: target description, economic archetype(s), synergy thesis in 2–3 sentences, key financial headlines (revenue, EBITDA, implied multiple, synergy magnitude)

**IC Simulation Agent prompt template:**
> You are a skeptical IC member at [AcquirerCo]. You have 30 minutes with this deck and model before the presentation. Your job is to find the 3–5 weakest analytical points — not formula errors, but places where the underlying logic, assumptions, or narrative would not survive aggressive questioning in the room.
>
> For each weakness:
> 1. State the vulnerability in one sentence
> 2. Explain why it's vulnerable (what data is missing, what assumption is unsupported, what alternative explanation exists)
> 3. Draft the exact question you would ask the deal team in the IC meeting
> 4. Rate the severity: DEAL-LEVEL (could change the go/no-go decision), VALUATION-LEVEL (could change the price), or DILIGENCE-LEVEL (should be investigated but unlikely to change the outcome)
>
> Also identify:
> - The single strongest analytical point (what the deal team should lead with)
> - Any disconnect between the Risk Register and the deck narrative (risks identified but not addressed in the story)
> - Whether the synergy case is self-consistent or has internal tension

**IC Simulation Agent returns:**
1. IC Challenge Brief (markdown) — 3–5 vulnerabilities with questions and severity ratings
2. Strongest Point identification
3. Risk-to-Narrative Disconnect Assessment
4. Recommended pre-answers: for each drafted question, a suggested response the Corp Dev Manager could prepare

**Planner's review protocol:**
1. Review IC Challenge Brief with Corp Dev Manager
2. For DEAL-LEVEL vulnerabilities: decide whether additional analysis is needed before IC. May trigger a scoped Phase 1 or Phase 0.5 extension.
3. For VALUATION-LEVEL vulnerabilities: prepare sensitivity analysis or scenario alternatives. May require additional Control_Toggle scenarios.
4. For DILIGENCE-LEVEL vulnerabilities: prepare verbal responses. No model changes needed.
5. If the IC Challenge Brief surfaces issues the Phase 3 audit missed (mechanical issues disguised as analytical ones), dispatch a targeted Phase 3 re-check.

**This step is optional.** For straightforward deals with strong empirical grounding (Phase 0.5 ran, Calibration tab fully populated, Risk Register items mostly resolved), the Corp Dev Manager may skip it. For complex, high-stakes, or analytically contentious deals, it's high-leverage.

---

## Section 2: Iteration Protocol & Decision Trees

### Non-Linear Phase Patterns

Phases are sequential in the ideal case but loop in practice. The Planner manages these loops.

**Pattern 1: Phase 0 data gap pause**
```
Phase 0 in progress → DATA GAP found → Corp Dev Manager requests data
    → Phase 0 paused (agent session may end)
    → Data arrives days/weeks later
    → Planner writes updated Phase 0 dispatch incorporating new data
    → Phase 0 resumes or restarts (depending on gap severity)
```

**Pattern 2: Phase 1 rediscovery**
```
Phase 1 Builder constructing Synergy_Forecast → finds seller model column mismatch
    → Builder stops and documents the finding
    → Planner adds to Risk Register (retroactive Phase 0 finding)
    → Corp Dev Manager decides: override value, request data, or accept
    → Builder resumes with resolution applied
```

**Pattern 3: Phase 3 audit finding — targeted fix**
```
Auditor finds formula error in Detailed_PL row 47
    → Planner dispatches targeted fix agent (scope: row 47 only)
    → Fix agent patches, runs recalc.py, validates
    → Planner dispatches Auditor for re-check on Detailed_PL only (not full re-audit)
    → If clean → delivery
```

**Pattern 4: IC feedback cycle**
```
Deck delivered to IC → feedback received
    │
    ├── Scenario additions (new bull/bear case)
    │   → Phase 1: Add scenarios to Control_Toggle → recalc → validate
    │   → Phase 2: Regenerate affected charts → rebuild PPTX
    │   → Phase 3: Re-audit affected sections
    │
    ├── Sensitivity changes (different WACC range, new rate shock)
    │   → Phase 1: Update DCF/Control_Toggle → recalc
    │   → Phase 2: Regenerate sensitivity charts → PPTX patch
    │
    ├── Narrative feedback (reframe a slide's story)
    │   → Phase 2 only: Rewrite narrative text → PPTX patch
    │
    └── New analysis request (product-level P&L, deeper unit econ)
        → May require new tabs (scoped Phase 1 build) → Phase 2 additions → Phase 3 re-audit
```

**Pattern 5: Parameter change propagation**
```
Corp Dev Manager changes close date
    → Dynamic_Time: rebuild column mapping
    → Control_Toggle: update stub months, first full FY
    → Synergy_Forecast: verify monthly columns still correct
    → Detailed_PL: verify SUM() ranges use updated column mapping
    → DCF: verify stub period proration
    → recalc.py → validate all integrity checks
    → Phase 2: regenerate any charts with period-dependent data
    → Phase 3: re-audit affected sections
```

**Pattern 6: Phase 0.5 contradicts Phase 0 findings**
```
Phase 0.5 cube analysis returns empirical data that contradicts Phase 0 risk flags
    │
    ├── Empirical data REDUCES risk (e.g., Phase 0 flagged churn, but cube shows strong retention)
    │   → Corp Dev Manager updates Risk Register — downgrade severity
    │   → Document the new evidence basis
    │   → Proceed to Phase 1 with updated risk profile
    │
    └── Empirical data INCREASES risk (e.g., cube reveals concentration or mix issues not visible in seller model)
        → Corp Dev Manager updates Risk Register — upgrade severity or add new findings
        → May trigger additional data requests or Corp Dev Manager review
        → Proceed to Phase 1 with updated risk profile and documented concerns
```

**Pattern 7: Parallel deal isolation**
```
Multiple deals active simultaneously
    │
    ├── Each deal gets its own Planner chain (Planner #1, #2, ... per deal)
    ├── Each deal gets its own agent numbering (Agent 1, 2, ... per deal)
    ├── Each deal gets its own master package and version counter
    ├── No cross-contamination: agents for Deal A never reference Deal B files
    └── Corp Dev Manager manages deal priority — Planner coordinates within a single deal
```

---

*Phase Orchestration Reference*
*Acquirer Corp Dev — Planner Skill v1.4*
*Release aligned: v1.3.23*
