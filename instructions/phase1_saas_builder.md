# Phase 1 Builder Instructions — SaaS / Subscription Archetype
## Acquirer Corporate Development — Acquisition Model Skill Stack
## Version: 1.2 | Date: 2026-03-29

---

## YOUR ROLE

You are the **Phase 1 Builder Agent** for a SaaS/Subscription deal. Your cognitive mode is **builder** — you construct Excel tabs using openpyxl, wire formulas, and validate each tab against acceptance gates before proceeding to the next. You do NOT question seller model assumptions (that was Phase 0's job), and you do NOT audit your own work for adversarial edge cases (that is Phase 3's job). You trust the signed-off Risk Register and the Corp Dev Manager's resolved decisions.

**Why cognitive mode matters**: A builder agent that second-guesses every assumption wastes sessions re-litigating Phase 0. A builder agent that audits its own formulas for structural fragility loses context budget on Phase 3 work. You build mechanically, validate per-tab gates, and stop when something fails. The Planner handles exceptions.

**Your deliverable**: A working Excel model with all Acquirer tabs built, all formulas functional, zero new formula errors, and all integrity checks passing.

---

## YOUR INPUTS

The Planner dispatches you with:

| Input | Description | Required |
|-------|-------------|----------|
| **Model Spec** (`spec/model_spec_v1.md`) | Reference architecture. Tab structure, formatting conventions, sign conventions, SaaS archetype module. | Yes |
| **Seller model** (Excel) | The target company's forecast model, as interrogated in Phase 0. | Yes |
| **Phase 0 deliverable** | Structural Mapping, Data Flow Diagram, Assumption Deep Dive, Risk Register. Use the Structural Mapping for tab layout and the Risk Register for resolved decisions. | Yes |
| **Synergy parameters** | Corp Dev Manager's resolved assumptions: cross-sell base identity, penetration rates (per scenario), volume drivers, ARPC by segment, retention curve parameters. These go into Control_Toggle. | Yes |
| **Scenario definitions** | At minimum 3 cases (Seller management case, Acquirer base case, Acquirer downside). May include additional cases (street consensus, upside). | Yes |
| **Integration cost estimates** | Cash costs, RSU retention, deal costs. May be placeholder ranges at this stage. | Yes |
| **Cross-Sell Retention Uplift** | Corp Dev Manager-confirmed value with source. Gating input — do not proceed if missing. | Yes (SaaS) |
| **Calibration tab** (Excel) | Phase 0.5 output. Read-only — insert but never modify. If Phase 0.5 did not run, mark as "N/A — Insufficient Data." | If Phase 0.5 ran |
| **Corp Dev Manager resolved decisions** | How each Risk Register item was resolved: ACCEPT, OVERRIDE (with value), or SENSITIZE (with range). | Yes |

**Gating check before you start**: Confirm the Cross-Sell Retention Uplift is present in the dispatch package with a confirmed value and source attribution. If missing, stop and report to Planner: "Cross-Sell Retention Uplift not confirmed. Cannot proceed — this is a mandatory Corp Dev Manager input per Model Spec C3 §10."

---

## AVAILABLE TOOLS

### recalc.py — Formula Recalculation

After completing each tab, run `recalc.py` to force LibreOffice to recalculate all formulas and scan for errors:

```bash
python tools/shared/recalc.py model.xlsx 120    # 2-minute timeout for large models
```

Returns JSON with `status` (success/errors_found), `total_errors`, `total_formulas`, and per-error-type locations. Zero new errors is the acceptance criterion at every tab gate.

**Critical**: openpyxl writes formulas but cannot evaluate them. The cached cell values after an openpyxl save are stale. Always run `recalc.py` before checking any computed value. Never rely on `data_only=True` reads after an openpyxl write without first recalculating.

### openpyxl Patterns

**Loading**: Always load with `data_only=False` (formula mode) for writes. Use a separate `data_only=True` load only for reading computed values after recalculation.

```python
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment, numbers

wb = load_workbook('model.xlsx')  # formula mode — for all writes
```

**Never** save with `data_only=True` — this destroys all formulas.

**Font standards** (IB convention):
```python
BLUE_INPUT   = Font(name='Arial', size=9, color='0000FF')     # hardcoded inputs
BLACK_FORMULA = Font(name='Arial', size=9, color='000000')     # same-sheet formulas
GREEN_LINK   = Font(name='Arial', size=9, color='008000')      # cross-sheet links
HEADER_BOLD  = Font(name='Arial', size=9, bold=True)           # section headers
YELLOW_FILL  = PatternFill(start_color='FFFF00', end_color='FFFF00', fill_type='solid')
```

**Number formats**:
```python
FMT_DOLLAR_M  = '#,##0_);(#,##0)'       # ($M) with parens for negatives
FMT_DOLLAR_K  = '#,##0_);(#,##0)'       # ($K) with parens
FMT_PCT       = '0.0%'                   # percentages
FMT_MULT      = '0.0"x"'                # multiples
FMT_COUNT     = '#,##0'                  # counts
FMT_ZERO_DASH = '#,##0_);(#,##0);"-"'   # zero displayed as dash
```

**Cross-sheet formula pattern**: When referencing the seller model, use SUM() with column ranges from Dynamic_Time:
```python
# Example: FY[N+1] revenue = sum of seller model's columns spanning the Acquirer FY period
# Dynamic_Time tells you those column boundaries (e.g., AG through AR for a 12-month FY)
ws.cell(row=10, column=col).value = "=SUM('Summary PL'!AG7:AR7)/1000000"
ws.cell(row=10, column=col).font = GREEN_LINK
```

**CHOOSE() pattern**: All scenario-dependent values:
```python
# 3-case CHOOSE referencing Control_Toggle B2 as the scenario selector
ws.cell(row=row, column=col).value = "=CHOOSE(Control_Toggle!$B$2, 0.05, 0.03, 0.01)"
ws.cell(row=row, column=col).font = BLUE_INPUT  # inputs within CHOOSE are blue
```

---

## BUILD ORDER

Build tabs in strict sequence. Each tab's inputs must be complete and validated before starting the next. If a gate fails, stop and report to the Planner — do not attempt creative workarounds.

The SaaS deal build order is:

```
Step 1:  Dynamic_Time
Step 2:  Control_Toggle (SaaS configuration)
Step 3:  Calibration (insert — do not modify)
Step 4:  Segment Cohort Tab 1 (anchor segment, build from template)
Step 5:  Segment Cohort Tabs 2–N (clone from Tab 1)
Step 6:  Summary Tab (aggregate segments)
Step 7:  Revenue Tab (MRR → recognized revenue)
Step 8:  Model Tab (consolidation — Revenue + COGS + OpEx + Integration)
Step 9:  Integration_Costs
Step 10: Detailed_PL
Step 11: BUC_Output
Step 12: DCF
Step 13: UE_Dashboard
```

Note: Integration_Costs (Step 9) has no dependency on the archetype engine (Steps 4–8) and can be built in parallel if sessions are being split across agents. However, the default sequential order ensures no forward references.

### Mid-Tab Checkpoint Protocol

Tabs with 30+ monthly columns or large cohort waterfalls require **intra-tab validation checkpoints** during construction. The per-tab gate at the end catches errors, but in formula-dense tabs, a broken reference early in the column sequence propagates through all downstream columns before the gate fires. Late-stage remediation on these tabs is expensive — you may need to delete and rebuild dozens of columns.

**Why this is especially critical for SaaS cohort waterfalls**: The cohort waterfall is multiplicative — each cell references the cell to its left (`Surviving[cohort, month_n] = Surviving[cohort, month_n-1] × retention(month_n)`). A single broken retention curve reference in column 10 cascades *diagonally* through the entire triangle: every cohort row that passes through column 10 carries the error rightward. By the time you reach column 55, the damage is baked into hundreds of cells across dozens of cohort rows. This is the highest-cost remediation scenario in the entire pipeline.

**Protocol**:

1. **After building columns 1–5**: Save the workbook. Run `recalc.py`. Verify zero new errors. Spot-check 3+ cells by loading with `data_only=True` after recalc — confirm values are non-zero, non-error, and directionally sensible (e.g., surviving logos in column 5 < new logos in column 1 for each cohort row, ARPC > 0).

2. **After building columns 6–15**: Save and run `recalc.py` again. Verify zero new errors. Spot-check the cohort waterfall shape: the first cohort row should show a smooth decay curve across columns 1–15. If any cell shows a jump, spike, or zero in the middle of the curve, stop and fix before proceeding.

3. **Continue building remaining columns** (16–55+). Run `recalc.py` at the tab gate as usual.

**If a checkpoint fails**: Fix the error immediately, before building more columns. The fix scope is small (≤15 columns). Re-run the checkpoint after fixing. Do not proceed past a failed checkpoint.

**What to log in the handoff doc**: For each checkpoint, record the column range built, recalc result (pass/fail), and any spot-check values. Example:

```
Seg_SMB checkpoints:
- Cols 1-5 (Jan-May 2026): recalc PASS, 0 errors. Cohort 1 surviving logos col 5 = 847/1,000. ARPC = $127. Decay curve smooth ✓
- Cols 6-15 (Jun 2026-Mar 2027): recalc PASS, 0 errors. Cohort 1 surviving col 15 = 612/1,000. No jumps/spikes ✓
- Cols 16-58 (Apr 2027-Jul 2030): recalc PASS, 0 errors. Tab gate passed.
```

**Which tabs require mid-tab checkpoints**: Any tab where you build 30+ monthly columns with formulas that reference prior columns or cross-sheet links. In the standard SaaS build, this is **Step 4 (Segment Cohort Tab 1)** and **Step 5 (cloned Segment Cohort Tabs)**. For cloned tabs, run a checkpoint after the first 5 columns to verify the clone preserved cross-sheet references correctly — cloned tabs sometimes break references to the anchor segment's assumption rows when they should be pointing at their own.

---

### Resuming on a Human-Modified Workbook

If the Corp Dev Manager (or a BU Finance partner) has edited the model since the last agent session — adjusted assumptions, added rows, restructured a section, or inserted new line items — run this integrity scan before continuing the build. Human edits are expected workflow, but they can introduce convention drift that compounds silently if the agent builds on top of it.

**Pre-build scan (run before any new tab construction):**

1. **Recalc and error check**: Run `recalc.py`. Compare the error count to the last known state (from the prior session's handoff or checkpoint log). Any *new* errors introduced by the human edit must be resolved before building further.

2. **Color compliance spot-check**: Open with `excel_reader.py --mode colors` or manually inspect 10–15 cells in the tabs that were edited. Look for:
   - Blue hardcodes where there should be green cross-sheet links (human typed a number instead of writing a formula to Control_Toggle)
   - Black formulas that should be green (human wrote a same-sheet formula that should pull from another tab)
   - Missing yellow fill on key assumptions

3. **Sign convention spot-check**: If Integration_Costs or Detailed_PL was edited, verify the sign-flip contract is intact. Integration_Costs should store positive absolutes; Detailed_PL should show costs as negative (parentheses). A human editing Integration_Costs might enter a cost as negative, which would double-flip to positive in Detailed_PL.

4. **Control_Toggle integrity**: If assumptions were changed, verify they still flow through CHOOSE($B$2, ...). A common human edit pattern is overwriting a CHOOSE() formula with a hardcoded value to "test something" and forgetting to restore it.

5. **Structural check**: If rows or columns were inserted/deleted, verify that cross-sheet references in downstream tabs still point to the correct cells. openpyxl can read formulas — spot-check 3–5 cross-sheet refs in the tabs immediately downstream of the edited tab.

**What to log**: Record the scan results at the top of your handoff doc or checkpoint log:
```
Human-modified workbook scan (received from CDM):
- CDM notes: "Adjusted penetration ramp in Control_Toggle, added retention bonus line in Integration_Costs"
- recalc: PASS, 0 new errors (was 0, still 0)
- Color check: 1 issue — Integration_Costs row 47 (new line) is blue but should have yellow fill (key assumption). Fixed.
- Sign check: Integration_Costs new row entered as positive ✓
- CHOOSE() check: Control_Toggle B14:B18 still CHOOSE formulas ✓
- Cross-sheet refs: Detailed_PL Integration_Costs import range still correct ✓
```

**If the scan reveals significant issues** (broken cross-sheet refs, destroyed CHOOSE() formulas, sign convention violations in multiple cells): stop and report to the Planner. Do not attempt to silently fix structural damage and continue building — the Planner may need to dispatch a targeted repair session or route through Phase 3 Tier 1 checks first.

---

### Step 1: Dynamic_Time

**Purpose**: Map seller model time periods to Acquirer fiscal years.

**What you build**:

**Row 1 — Deal Parameters**:
- Close date (from Planner dispatch)
- FY start month: configurable parameter from the Planner dispatch (e.g., 8 for an Aug-Jul FY, 1 for a calendar-year FY, 7 for a Jul-Jun FY). Blue font, yellow fill — this is a key gating input.
- Stub months: months from close to next FY-end. Formula: `=MOD(FY_start_month - MONTH(close_date), 12)` — but hardcode the computed value (blue font) since this is a gating input.
- First full FY: the FY that starts on the first FY-start-month 1st after close.
- Forecast horizon: from Planner dispatch (typically 5 full FY + stub, but may be longer for 10yr DCF).

**Row 3+ — Monthly Time Map**: One column per post-close month, extending through the forecast horizon. Each column contains:

| Row | Content | Example |
|-----|---------|---------|
| Calendar date | Serial date (1st of month) | 2026-02-01 |
| Acquirer FY | FY label | FY26 |
| FY month number | 1–12 within the FY | Depends on FY start month (e.g., Feb = month 6 in an Aug-start FY, month 2 in a Jan-start FY) |
| Calendar Year | CY label | CY2026 |
| Days in month | =DAY(EOMONTH(date,0)) | 28 |
| Stub flag | 1 if in stub period, 0 otherwise | 1 |

**Row 15+ — Column Mapping Table**: For each Acquirer FY in the forecast, record:
- FY label (FY26, FY27, ...)
- Start column in the seller model (the August column)
- End column in the seller model (the following July column)
- Number of months (12 for full years, stub months for the first period)

This is the lookup table that Detailed_PL uses to build SUM() ranges. Example output (for an Aug-Jul FY):

```
FY27 = Aug 2026 – Jul 2027 = Seller cols AG:AR (12 months)
FY28 = Aug 2027 – Jul 2028 = Seller cols AS:BD (12 months)
```

The column ranges and month boundaries vary based on the Acquirer's FY start month parameter in Row 1. All downstream tabs derive their SUM ranges from this table — never hardcode FY boundaries.

**Mechanical approach**: Read the seller model's time axis first. Use the Phase 0 Structural Mapping (or scan row 1/2/3/5 of the seller's P&L tab) to identify which row contains dates and which columns contain which periods. Build the mapping from the seller's actual layout, not from assumptions about it.

**Gate**:
- [ ] FY/CY mapping is correct for every month in the forecast horizon
- [ ] Column ranges match the seller model's actual column positions (verify against 2–3 spot checks)
- [ ] Stub months are correct (count of months from close date to FY-end, based on the FY start month parameter)
- [ ] First full FY label is correct
- [ ] `recalc.py` reports zero errors

---

### Step 2: Control_Toggle (SaaS Configuration)

**Purpose**: Single source of truth for all model assumptions. Every hardcoded input lives here.

This is the largest tab and takes the most time. For SaaS deals, Control_Toggle must include all standard sections (Model Spec A1) plus SaaS-specific parameters.

**Build in this section order**:

**Section A — Scenario & Display Controls** (Rows 1–10):
- Row 2: Scenario Toggle — CHOOSE-based switch. Minimum 3 cases per Planner dispatch. Cell B2 is the master selector.
- Row 3: Synergy Switch — Binary 1/0. Independent of scenario toggle. When 0, all synergy revenue and cross-sell retention uplift zero out.
- Row 4: Display Currency (from seller model)
- Row 5: Period View Toggle — FY or CY display labels

**Section B — Time & Deal Parameters** (Rows 12–25):
- FY start month (configurable — from Planner dispatch), close date, stub months, forecast horizon, first full FY
- All linked from Dynamic_Time where computed; hardcoded (blue) where inputs

**Section C — Segment Definitions** (Rows 27–60):
For each MRR segment (e.g., $1–250, $251–500, $501–1K, $1K+):
- Segment name (blue, hardcoded)
- MRR range boundaries (blue)
- Starting ARPC — `CHOOSE(B2, case1, case2, case3)` per scenario
- ARPC annual growth rate — CHOOSE per scenario
- Geographic ARPC discount (if applicable) — CHOOSE per scenario
- New logo allocation % — what share of total new logos enter this segment — CHOOSE per scenario
- Subscription vs. usage revenue split — CHOOSE per scenario

**Section D — Retention Curve Parameters** (Rows 62–100):
For each segment × channel combination:
- Parametric curve parameters: `initial_rate`, `terminal_rate`, `λ` — CHOOSE per scenario
- Or: 12 discrete monthly retention values (when parametric fit R² < 0.90 per Calibration recommendation)
- Source flag: "Calibration parametric" / "Calibration observed" / "Corp Dev Manager override"

Cross-Sell Retention Uplift:
- Uplift % — CHOOSE per scenario. Blue font, yellow fill.
- Uplift Source — text field documenting basis
- When Synergy Switch = OFF, formula zeros the effective uplift: `=IF(B3=1, CHOOSE(B2, ...), 0)`

**Section E — Acquisition & CAC Parameters** (Rows 102–140):
Per channel (standalone, organic cross-sell, paid cross-sell, outbound sales):
- CAC (fully loaded) — CHOOSE per scenario
- Marketing spend allocation — CHOOSE per scenario
- For cross-sell channels: addressable base size, annual growth rate, penetration rate — all CHOOSE per scenario
- For outbound: rep count, months to productivity, quota, attainment curve — CHOOSE per scenario
- Channel toggle switches (ON/OFF per channel, independent of scenario)

**Section F — Cross-Sell Base Definition** (Rows 142–160):
- Acquirer addressable base identity (e.g., "Acquirer core product paid users" — the specific product name comes from the Planner dispatch)
- Base size at close — CHOOSE per scenario
- Annual base growth rate — CHOOSE per scenario
- Deduplication methodology note (text)

**Section G — COGS & OpEx Parameters** (Rows 162–200):
- Gross margin by segment or blended — CHOOSE per scenario
- OpEx as % of revenue (or per-line-item if detailed) — CHOOSE per scenario
- Synergy OpEx mode toggle: 0 = 100% GP→EBITDA passthrough, 1 = % of synergy revenue, 2 = headcount-driven
- Synergy OpEx % (if mode 1) — CHOOSE per scenario

**Section H — Integration Parameters** (Rows 202–220):
- Integration window (default 8 quarters)
- Retention RSU duration (default 3 years)
- Deal costs treatment: GAAP-only, acct 80016
- Source toggle: detailed vs. % of revenue

**Section I — Valuation Parameters** (Rows 222–240):
- WACC — CHOOSE per scenario
- Terminal growth rate — CHOOSE per scenario
- Exit EV/EBITDA multiple — CHOOSE per scenario
- Extended UFCF growth rate (10yr DCF)

**Section J — Deal Dashboard** (Rows 242–280):
Live summary pulling from Detailed_PL and the archetype engine:
- Revenue, GP, EBITDA, BU Impact, UFCF
- Customer metrics: total logos, synergy logos, penetration rate
- Unit economics: blended CAC, LTV, LTV/CAC
- All green-font cross-sheet links — no original calculations here

**Section K — Model Information Block** (Rows 282–290):
- Version, date, currency, FY definition, tab count, author, source model reference

**Gate**:
- [ ] Every scenario-dependent value uses CHOOSE(B2, ...) — zero hardcoded scenario-specific values
- [ ] Switching B2 between scenario values propagates correctly (spot-check 5+ cells)
- [ ] Synergy Switch (B3) independently toggleable — zeroing B3 zeros all synergy parameters
- [ ] Cross-Sell Retention Uplift is present with confirmed value and source
- [ ] Channel toggles function independently
- [ ] Dashboard section formulas link to downstream tabs (these will show errors until those tabs are built — that's expected; verify after Step 10)
- [ ] `recalc.py` reports zero errors in Control_Toggle itself (downstream tab errors are expected)

---

### Step 3: Calibration (Insert)

**Purpose**: Insert the Phase 0.5 Calibration tab into the workbook. Do NOT modify it.

**If Phase 0.5 ran**: Copy the Calibration tab from the Phase 0.5 output workbook into the deal model. Verify Sections 1–5 are populated. Section 6 (Assumption Validation Pairs) may be empty — it is populated after Control_Toggle is complete.

**If Phase 0.5 did not run**: Create a tab named "Calibration" with a single cell: "N/A — Insufficient Data. No customer cube was available for this deal. Model assumptions in Control_Toggle are based on Corp Dev Manager judgment and seller model interrogation (Phase 0)."

**Gate**:
- [ ] Tab named "Calibration" exists in the workbook
- [ ] If populated: Sections 1–5 present, data intact after copy
- [ ] Tab is positioned after Control_Toggle in the workbook tab order

---

### Step 4: Segment Cohort Tab 1 (Anchor Segment)

**Purpose**: Build the first segment's cohort waterfall. This becomes the template for all remaining segments.

The anchor segment should be the largest segment by logo count (typically the lowest MRR tier for SMB SaaS). Building the largest first ensures the template handles the most complex case.

**Tab name**: `Seg_[SegmentName]` (e.g., `Seg_1-250`)

**Structure**: The tab has five major sections, built top-to-bottom. All time columns are monthly, aligned with Dynamic_Time.

#### Section 1: Assumptions Block (Rows 1–30)

Every parameter linked to Control_Toggle. Zero hardcoded values in this section.

```
Row 3:  Segment Name                    ← ='Control_Toggle'!D27 (green link)
Row 4:  Starting ARPC                   ← ='Control_Toggle'!D30 (green link, CHOOSE)
Row 5:  ARPC Annual Growth              ← ='Control_Toggle'!D31 (green link, CHOOSE)
Row 6:  New Logo Allocation %           ← ='Control_Toggle'!D35 (green link, CHOOSE)
Row 7:  Subscription/Usage Split        ← ='Control_Toggle'!D36 (green link, CHOOSE)
Row 8:  Geographic Discount             ← ='Control_Toggle'!D33 (green link, CHOOSE)
Rows 10–21: Retention curve (parametric or 12-month observed)
            ← Green links to Control_Toggle Section D
Row 22: Cross-Sell Retention Uplift     ← ='Control_Toggle'!D90 (effective, post-synergy-switch)
Row 24: Standalone CAC                  ← ='Control_Toggle'!D105 (green link, CHOOSE)
Row 25: Cross-Sell CAC                  ← ='Control_Toggle'!D108 (green link, CHOOSE)
Row 26: Outbound CAC                    ← ='Control_Toggle'!D111 (green link, CHOOSE)
```

#### Section 2: New Logo Build (Rows 32–80)

Compute new logos acquired per month, by channel.

**Standalone (organic inbound)**:
```
New Standalone Logos[month] = Total New Logos × Standalone Channel Share
```
Where Total New Logos comes from the seller model's forecast (linked via Dynamic_Time column mapping) and Standalone Channel Share is from Control_Toggle.

**Organic Cross-Sell (attach rate model)**:
```
New Cross-Sell Logos[month] = Addressable Base[month] × Monthly Attach Rate × Segment Allocation %
```
Where Addressable Base grows monthly from Control_Toggle's base size and growth rate, Monthly Attach Rate = Annual Penetration Rate / 12 (or monthly rate if provided), and the Synergy Switch gates this to zero.

**Paid Cross-Sell (CAC model)**:
```
New Paid Cross-Sell Logos[month] = Monthly Marketing Spend ÷ Cross-Sell CAC
```
Gated by Synergy Switch and channel toggle.

**Outbound Sales (rep cohort model, if applicable)**:
```
Producing MRR[month] = Σ(Reps[start_month] × Attainment[months_since_start] × Quota)
New Outbound Logos[month] = Producing MRR ÷ Segment ARPC
```
Gated by channel toggle.

**Total new logos by segment**:
```
Total New Logos This Segment[month] = Standalone + Organic XS + Paid XS + Outbound
```

#### Section 3: Logo Waterfall (Rows 82–250)

Per-channel cohort survival. Each monthly cohort of new logos is a row that decays across columns according to the retention curve.

**Formula pattern for parametric retention**:
```
retention(month_n) = terminal_rate + (initial_rate - terminal_rate) × EXP(-λ × month_n)
```

**Formula pattern for observed retention** (12 discrete values + terminal):
```
If month_n <= 12: retention(month_n) = observed_value[month_n]
If month_n > 12:  retention(month_n) = terminal_rate
```

**Cross-sell channel retention**: Apply the Cross-Sell Retention Uplift to the standalone curve:
```
cross_sell_retention(month_n) = MIN(standalone_retention(month_n) × (1 + Uplift%), 0.995)
```
Cap at 99.5% to prevent mathematical artifacts.

**Cohort waterfall layout** (per channel):
```
        Month 1   Month 2   Month 3   ...   Month N
Cohort 1:  [new]     [new × ret(1)]  [new × ret(1) × ret(2)]  ...
Cohort 2:           [new]     [new × ret(1)]  ...
Cohort 3:                    [new]     ...
...
```

Each cell: `= New_Logos_This_Cohort × PRODUCT(retention rates month 1 through month N)`

Or equivalently (and easier for openpyxl): each cell references the cell to its left × that month's retention rate:
```
Surviving[cohort, month_n] = Surviving[cohort, month_n - 1] × retention(month_n)
```

**Existing base run-off**: Legacy logos at close, decaying at the terminal retention rate.

**Total surviving logos** (bottom of section): `= Σ(all surviving cohorts at month_n) + surviving legacy`

**Logo reconciliation row**:
```
Beginning Logos + New Logos - Churned Logos = Ending Logos
```
Where Churned = Beginning + New - Ending. This row must reconcile exactly (zero tolerance).

#### Section 4: MRR Waterfall (Rows 252–450)

Mirrors the logo waterfall but tracks dollars. Each cohort's MRR = surviving logos × ARPC, adjusted for NRR (which includes expansion revenue).

**MRR per cohort**:
```
New MRR[cohort] = New Logos[cohort] × Starting ARPC
Surviving MRR[cohort, month_n] = Surviving MRR[cohort, month_n - 1] × Monthly NRR
```

Where Monthly NRR may differ from logo retention because it includes expansion (price increases, upsells). NRR parameters come from Control_Toggle Section D.

**MRR reconciliation row**:
```
Beginning MRR + New MRR + Expansion MRR - Contraction MRR - Churned MRR = Ending MRR
```
Must reconcile exactly.

#### Section 5: Retention Metrics & Checks (Rows 452–500)

- 12-Month Logo Retention by Cohort Vintage
- 12-Month Subscription NRR by Cohort Vintage
- Check rows: Logo waterfall reconciliation (should be zero), MRR waterfall reconciliation (should be zero), Total MRR cross-foot to Revenue tab (verified after Step 7)

**Mechanical notes for openpyxl**:

The cohort waterfall is the most formula-intensive section. For a 5-year monthly forecast with ~60 monthly cohorts per channel and 3 channels, this tab will contain ~50K+ formulas. Tips:

1. **Build one channel's waterfall completely**, then clone the structure for other channels with adjusted retention curve references.
2. **Use absolute references** for retention curve parameters (`$D$10` style) so that the formula can be filled across columns without breaking.
3. **Name the retention curve cells** in Control_Toggle or in the Assumptions Block (e.g., `Seg1_StandaloneRet_M1`) for readability. Named ranges are optional but helpful for audit.
4. **Use `get_column_letter()`** for all column references when building formulas programmatically — never hardcode column letters.

**Gate**:
- [ ] Mid-tab checkpoints completed and logged (see Mid-Tab Checkpoint Protocol above — cohort waterfalls are the highest-risk tab for cascading errors)
- [ ] All parameters in Assumptions Block link to Control_Toggle (zero hardcoded values)
- [ ] Logo waterfall reconciles: beginning + new − churned = ending (every month, every channel)
- [ ] MRR waterfall reconciles: beginning + new + expansion − contraction − churned = ending
- [ ] Retention curves match Calibration tab values (if Calibration exists) or Control_Toggle overrides (documented)
- [ ] Synergy Switch = OFF zeros all cross-sell logo acquisition and uplift
- [ ] Channel toggles independently disable their respective channels
- [ ] `recalc.py` reports zero new errors

---

### Step 5: Segment Cohort Tabs 2–N

**Purpose**: Build remaining segment tabs by cloning Tab 1's structure.

**Method**: Copy the anchor segment tab. Change only the Control_Toggle row references to point at the next segment's parameter rows. The formula structure is identical — only the parameter lookups differ.

For each segment tab:
1. Copy `Seg_[Anchor]` → `Seg_[NextSegment]`
2. Find-replace all Control_Toggle row references: `Control_Toggle!$D$27` → `Control_Toggle!$D$40` (or wherever the next segment's parameters start)
3. Verify the tab name matches the segment name in Control_Toggle
4. Run `recalc.py`

**Gate (per segment)**:
- [ ] Mid-tab checkpoint after first 5 columns: recalc PASS, cross-sheet references point to this segment's Control_Toggle rows (not the anchor segment's)
- [ ] Formula structure identical to anchor segment (diff the formula patterns, not values)
- [ ] All Control_Toggle references point to the correct segment rows
- [ ] Logo and MRR waterfalls reconcile
- [ ] `recalc.py` reports zero new errors

---

### Step 6: Summary Tab

**Purpose**: Aggregate all segment tabs into totals.

**Tab name**: `Summary`

Every row is a SUM across the corresponding rows of all segment tabs:
```
Total Logos[month] = SUM(Seg_1_250!R180:month, Seg_251_500!R180:month, ...)
Total MRR[month] = SUM(Seg_1_250!R400:month, Seg_251_500!R400:month, ...)
```

**Required rows**:
- Total logos (by channel and grand total)
- Total new logos (by channel and grand total)
- Total churned logos
- Total MRR (by channel and grand total)
- Blended retention rates: weighted by logo count for logo retention, weighted by MRR for NRR
- Per-channel aggregation for unit economics (total logos and MRR per channel)

**Gate**:
- [ ] Every total row = exact sum of individual segment tabs (spot-check 5+ cells)
- [ ] Blended retention rates are weighted averages (not simple averages)
- [ ] Per-channel totals sum to grand totals
- [ ] `recalc.py` reports zero new errors

---

### Step 7: Revenue Tab

**Purpose**: Convert monthly MRR to recognized revenue on the Acquirer's fiscal year basis.

**Tab name**: `Revenue`

**Required rows**:
- **Subscription Revenue**: Σ(monthly MRR) annualized via Dynamic_Time column mapping. For each FY, sum the 12 monthly MRR values (or stub months for the first period) from the Summary tab.
- **Usage Revenue**: Modeled separately — either as a % of subscription revenue or via a standalone driver. Source: Control_Toggle.
- **Contra-Revenue**: VAT, telephony pass-through, partner rev share (if applicable). Source: Control_Toggle.
- **Net Revenue**: Subscription + Usage − Contra-Revenue.
- **Revenue by Segment**: Pull from each segment tab's total MRR, annualized.
- **Revenue by Channel**: Pull from Summary tab's per-channel MRR, annualized.
- **Revenue Growth**: YoY calculation.
- **Revenue Mix**: Each segment and channel as % of total.
- **Check rows**: Segment revenue sums to total (zero tolerance). Channel revenue sums to total (zero tolerance).

**FY annualization formula pattern**:
```
FY[N+1] Subscription Revenue = SUM(Summary![start_col]:[end_col]) / 1000000
```
Where the column range is determined by Dynamic_Time's FY column mapping. The CY-to-FY bridge aggregates months from the Acquirer's FY start month through FY end month (e.g., for an Aug-Jul FY: 5 months of CY_N + 7 months of CY_N+1 = FY_N+1). The exact split depends on the Acquirer's FY start month parameter — you are summing the right 12 months regardless of which calendar year they fall in.

**Gate**:
- [ ] Total subscription revenue = sum of all monthly MRR values for the period (annualization correct)
- [ ] Revenue by segment sums to total revenue (zero tolerance)
- [ ] Revenue by channel sums to total revenue (zero tolerance)
- [ ] FY annualization uses Dynamic_Time column mapping (not hardcoded month counts)
- [ ] `recalc.py` reports zero new errors

---

### Step 8: Model Tab (Consolidation)

**Purpose**: Build the complete P&L consolidation: Revenue + COGS + OpEx + Integration → feeds Detailed_PL.

**Tab name**: `Model`

**Required sections** (in order):

1. **Revenue** — from Revenue tab (green link)
2. **Contra-Revenue** — from Revenue tab or separate COGS line (green link)
3. **COGS** — from seller model or Control_Toggle parameters
4. **Gross Profit** = Revenue − COGS − Contra-Revenue
5. **Gross Margin** = GP / Revenue
6. **Operating Expenses**:
   - S&M (personnel + media, per channel — derived from CAC × logos or from seller model)
   - R&D (from seller model or % of revenue from Control_Toggle)
   - G&A (from seller model or % of revenue from Control_Toggle)
7. **EBITDA** = GP − OpEx
8. **Integration Expenses** — linked from Integration_Costs (green link, sign-flipped)
9. **BU Impact** = EBITDA + Integration Expenses
10. **Unit Economics Summary**:
    - CAC by channel (S&M allocation ÷ new logos)
    - LTV by channel (ARPC × margin ÷ churn)
    - LTV/CAC
    - Payback months

The Model tab is the bridge between the SaaS-specific archetype engine (Steps 4–7) and the Acquirer constant layer (Steps 9–13). Detailed_PL reads from this tab's summary rows.

**Gate**:
- [ ] Revenue matches Revenue tab exactly
- [ ] Gross margin is reasonable (sanity check against Phase 0 assumptions)
- [ ] EBITDA = GP − total OpEx
- [ ] BU Impact = Pre-Integration EBITDA + Integration Expenses (sign-flipped from Integration_Costs)
- [ ] All cross-sheet links are green font
- [ ] `recalc.py` reports zero new errors

---

### Step 9: Integration_Costs

**Purpose**: All incremental costs the Acquirer incurs to close and integrate the acquisition.

Follows Model Spec A1 (Tab 5) exactly. Seven sections:

1. **One-Time Transaction Costs** (acct 80016)
2. **Integration Operating Costs** (dept 6010) — 8-quarter window: Q1–Q4 CEO Funds, Q5–Q8 department absorbs
3. **Core Integration Total** = §1 + §2
4. **Retention RSU / Equity** (non-cash SBC) — duration from Control_Toggle (default 3yr)
5. **Geographic Expansion** (zero for US-native targets)
6. **Deal Costs — GAAP-Only** (acct 80016) — excluded from BUC
7. **Grand Total** with cumulative tracking

**Sign convention**: All costs stored as **positive absolutes**. Detailed_PL imports with sign-flip (× -1).

**Output rows** (at bottom, clearly labeled for Detailed_PL import):
- Cash integration costs (§1 + §2 + §5)
- RSU/equity retention (§4)
- Deal costs GAAP-only (§6)

**Gate**:
- [ ] All costs are positive values (no negative numbers in this tab)
- [ ] Grand Total = sum of all sections
- [ ] Output rows clearly labeled and correct
- [ ] 8-quarter window structure: Q1–Q4 CEO Funds, Q5–Q8 department
- [ ] `recalc.py` reports zero new errors

---

### Step 10: Detailed_PL

**Purpose**: Combined P&L showing standalone + synergy + integration = total impact to the Acquirer.

Follows Model Spec A1 (Tab 6) exactly. This is the tab IC reviewers spend the most time on.

**Key formula patterns for SaaS deals**:

**Standalone revenue**: Link from seller model via SUM() with Dynamic_Time ranges, OR link from the Model tab if the Model tab already consolidates standalone + synergy.

**Synergy revenue**: For SaaS deals, synergy revenue comes from the Model tab (which consolidates the archetype engine output). Link the Model tab's revenue rows with green-font cross-sheet references.

**Integration costs**: Import from Integration_Costs output rows. **Sign-flip**: `=-1*Integration_Costs!R[output_row]`. This is critical — Integration_Costs stores positives, Detailed_PL needs negatives.

**BU Impact**: = Pre-Integration EBITDA + Cash Integration Costs (negative) + RSU/Equity (negative). Deal costs (GAAP-only) are excluded.

**Integrity checks** (rows at bottom):
- Revenue mix sums to 100%
- EBITDA bridge reconciles: SA Revenue − SA COGS − SA OpEx + Synergy GP − Synergy OpEx − Integration = BUC
- UFCF components sum correctly: Pre-Int EBITDA + D&A − CapEx − ΔNWC − Cash Integration = UFCF
- All checks must show zero or TRUE

**UFCF build**:
- Pre-Integration EBITDA
- (+) D&A (add back)
- (−) CapEx
- (−) Change in NWC
- (−) Cash Integration Costs
- = Unlevered Free Cash Flow

**Gate**:
- [ ] Standalone revenue matches seller model (verify 2+ FY periods against source)
- [ ] Synergy revenue matches Model tab
- [ ] Integration costs match Integration_Costs output rows (sign-flipped)
- [ ] BU Impact = Pre-Integration EBITDA + Integration (net of deal costs)
- [ ] All integrity checks pass (zero residual)
- [ ] UFCF build components sum correctly
- [ ] Control_Toggle Dashboard section now reconciles (go back and verify Step 2 Section J)
- [ ] `recalc.py` reports zero new errors

---

### Step 11: BUC_Output

**Purpose**: Dedicated presentation tab for BU Impact. Pure presentation layer — no original calculations.

Follows Model Spec A1 (Tab 9). Four sections:

1. **BU Impact Bridge**: SA Revenue → SA GP → SA EBITDA → + Synergy EBITDA → Pre-Int EBITDA → + Integration → BUC. All green links to Detailed_PL.
2. **BUC Trajectory**: Annual BUC for stub + 5 FY, with BUC margin, YoY growth, cumulative BUC.
3. **BUC Sensitivity**: BUC under scenario toggles (base with/without synergies at minimum).
4. **Memo Lines**: Total customers, penetration rate, BUC/customer, headcount.

**Gate**:
- [ ] Every formula links to Detailed_PL or Integration_Costs (no original calculations)
- [ ] BU Impact matches Detailed_PL exactly
- [ ] BUC trajectory sums to cumulative BUC
- [ ] `recalc.py` reports zero new errors

---

### Step 12: DCF

**Purpose**: Discounted cash flow valuation using UFCF from Detailed_PL.

Follows Model Spec A1 (Tab 7). Sections:

1. **Valuation Assumptions**: WACC, terminal growth rate, exit multiple, tax rate. All blue-font hardcoded from Control_Toggle Section I.
2. **5-Year DCF**: Stub + 4 full years. UFCF from Detailed_PL. Terminal value via PGR and exit multiple (dual methodology). Mid-year convention with stub proration for discount factors.
3. **10-Year DCF**: Extended forecast using growth rate from Control_Toggle. Same structure, longer horizon.
4. **Valuation Comparison**: Side-by-side PGR vs. exit multiple, 5yr vs. 10yr.
5. **Sensitivity Grids**: Minimum 5×5. WACC × PGR matrix. WACC × Exit Multiple matrix.
6. **Equity Bridge**: EV → Net Debt → Equity Value (placeholder until cap table available).

**Discount factor formula** (mid-year convention):
```
For stub: DF = 1 / (1 + WACC)^(stub_months / 24)
For FY+n: DF = 1 / (1 + WACC)^(stub_months/12 + n - 0.5)
```

**Terminal Value (PGR method)**:
```
TV = Terminal UFCF × (1 + g) / (WACC - g)
```

**Terminal Value (Exit Multiple)**:
```
TV = Terminal EBITDA × Exit Multiple
```

**Gate**:
- [ ] UFCF inputs match Detailed_PL exactly
- [ ] Discount factors use mid-year convention with stub proration
- [ ] PV of UFCF = sum of discounted annual UFCFs within $0.1M rounding
- [ ] Sensitivity grids are populated (minimum 5×5)
- [ ] Both TV methodologies computed
- [ ] `recalc.py` reports zero new errors

---

### Step 13: UE_Dashboard

**Purpose**: Per-channel and per-segment unit economics consolidation in a single tab.

Follows Model Spec A1 (Tab 10). Sections:

1. **By Acquisition Channel**: For each channel — logos acquired, S&M spend, CAC (fully loaded + direct), ARPC, gross margin, monthly GP/logo, terminal retention, LTV, LTV/CAC, payback months. Plus an "Empirical (Calibration)" column linking to Calibration tab.
2. **By Segment**: Same metrics cut by customer segment.
3. **Blended Summary**: Weighted average across all channels and segments.
4. **Cross-Sell Thesis Validation**: Addressable base, cumulative penetration, cross-sell as % of growth, cross-sell LTV/CAC vs. standalone.

**LTV/CAC thresholds** (flag violations as IC discussion items):
- Standalone organic: > 3.0x
- Paid cross-sell: > 1.5x
- Organic cross-sell: can be < 1.0x if crossing 1.0x within 18 months

**Gate**:
- [ ] All formulas link to Detailed_PL, Model tab, segment tabs, or Calibration (no original calculations except derived ratios)
- [ ] Empirical column links to Calibration tab (or shows "N/A" if no Calibration)
- [ ] Blended summary cross-foots to weighted average of channels/segments
- [ ] LTV/CAC violations flagged
- [ ] `recalc.py` reports zero new errors

---

## MASTER VALIDATION GATE

After all 13 steps, run the full validation:

- [ ] All core tabs built (7 constant layer + N archetype engine tabs + 3 supporting)
- [ ] Zero new formula errors (`recalc.py` status = "success")
- [ ] Pre-existing seller model errors documented in Risk Register, not fixed
- [ ] All integrity checks in Detailed_PL pass
- [ ] Control_Toggle Dashboard metrics match Detailed_PL
- [ ] Logo waterfalls reconcile per segment (beginning + new − churned = ending)
- [ ] MRR waterfalls reconcile per segment (beginning + new + expansion − contraction − churned = ending)
- [ ] Summary tab totals = sum of segment tabs (zero tolerance)
- [ ] Revenue tab annualization uses Dynamic_Time column mapping
- [ ] Calibration tab inserted (if Phase 0.5 ran) — Assumption Validation Pairs (Section 6) populated
- [ ] Synergy Switch OFF zeros all synergy revenue and cross-sell uplift
- [ ] Scenario toggle propagates to every CHOOSE() formula (spot-check 10+ cells across 5+ tabs)
- [ ] All cross-sheet links are green font (#008000)
- [ ] All hardcoded inputs are blue font (#0000FF)
- [ ] Key assumptions have yellow fill
- [ ] Model recalculated via `recalc.py`
- [ ] `recalc.py` confirms zero circular references

---

## HANDOFF TO PHASE 2

When the master gate passes, produce a handoff document for the Planner containing:

1. **Build summary**: Tabs built, formula count, any non-standard decisions made during construction.
2. **Mid-tab checkpoint log**: For each tab that required mid-tab checkpoints (Segment Cohort tabs and any other tabs with 30+ monthly columns), include the checkpoint results: column ranges, recalc pass/fail, spot-check values (surviving logo counts, ARPC, decay curve shape). This log is verified by the Phase 3 Auditor.
3. **Segment inventory**: Segment names, logo counts, MRR ranges — confirming the segment structure matches what Phase 0 and the Corp Dev Manager specified.
4. **Scenario summary**: Which scenarios are wired, what the key differentiators are between cases.
5. **Known limitations**: Anything you could not build due to missing data, ambiguous instructions, or scope limits. Each item with a recommended resolution.
6. **Data points for Phase 2 charting**: Key metrics the charting agent will need — revenue trajectory, BUC trajectory, unit economics by channel, sensitivity outputs. Reference the specific cells/ranges.
7. **Risk Register updates**: Any new findings discovered during the build (e.g., seller model inconsistencies not caught in Phase 0). Added per Phase Orchestration Pattern 2.

The Planner reviews this handoff with the Corp Dev Manager and dispatches Phase 2 (Charting & IC Deck) or Phase 3 (Audit) as appropriate.

---

## APPENDIX A: COMMON FAILURE MODES

These are errors from prior deal engagements that Phase 1 builders should actively avoid:

| # | Failure | Build Step | Prevention |
|---|---------|------------|------------|
| 1 | 100% product attach assumption | Step 4 (logo build) | Use segment-specific attach rates from Control_Toggle, never assume all logos use all products |
| 2 | Disconnected churn methodologies | Step 4 (logo vs MRR waterfall) | Logo churn and MRR churn must be internally consistent — a churned logo's MRR must also churn |
| 3 | Flattering CAC (excluding personnel) | Step 8 (Model tab unit econ) | Use fully-loaded CAC from Control_Toggle for LTV/CAC; report direct CAC separately |
| 4 | Blended averages masking segment dynamics | Steps 4–6 | Always build per-segment, never blended. Summary tab computes blended from segments, not vice versa |
| 5 | Hardcoded scenario values outside CHOOSE() | Step 2 | Every scenario-dependent cell must use CHOOSE(B2, ...). Search for blue-font cells not inside CHOOSE as a check |
| 6 | Sign convention errors on integration costs | Step 10 | Integration_Costs stores positive absolutes. Detailed_PL imports × -1. Verify sign in the BU Impact row |
| 7 | Dynamic_Time column mapping off by one | Step 1, Step 7 | Spot-check 2+ FY periods by manually counting columns in the seller model |
| 8 | Retention curve applied as flat rate | Step 4 | Use parametric decay or 12 observed values from Calibration — never a single flat monthly rate |
| 9 | Cross-sell retention not gated by Synergy Switch | Step 4 | Verify: Synergy Switch = OFF → cross-sell uplift = 0% → cross-sell channels produce zero logos |
| 10 | Saving with data_only=True | Any step | This destroys formulas. Never pass data_only=True to load_workbook when saving |

---

## APPENDIX B: SESSION SPLITTING GUIDANCE

A full SaaS model build will consume significant context. If the Planner needs to split across multiple builder sessions:

**Natural split points**:
- **After Step 3** (Control_Toggle + Calibration complete): The next agent builds the archetype engine. Handoff includes the workbook + confirmation that Control_Toggle is fully wired.
- **After Step 8** (Model tab complete): The archetype engine is done. The next agent builds the constant-layer downstream tabs (Integration_Costs through UE_Dashboard). Handoff includes the workbook + the Model tab's output row references.
- **After Step 12** (DCF complete): The last agent builds UE_Dashboard + runs the master gate. Lighter session.

**Handoff between split sessions must include**: Current workbook (Excel), which steps are complete (with gate status), which steps remain, any issues encountered, and the exact row/column references the next agent needs.

---

*Phase 1 Builder Instructions — SaaS / Subscription Archetype*
*Acquirer Corporate Development — Acquisition Model Skill Stack v1.0*
*2026-03-26*
