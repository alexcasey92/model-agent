# Locked Design Decisions Registry
## Acquirer Corp Dev — Planner Skill

This is the canonical list of design decisions that are locked across the M&A Skill Stack. "Locked" means: these were decided deliberately, usually after a costly failure or multi-session deliberation, and must not be silently overridden. If new work conflicts with a locked decision, the agent flags it to the Corp Dev Manager — it does not resolve the conflict itself.

**How to use this file:**
- **Planner agents**: Read this file when initializing. Before finalizing any deliverable (handoff doc, dispatch package, process change), scan for conflicts with these decisions. If a conflict exists, flag it explicitly in your output — state the decision number, what conflicts, and why. Do not silently override.
- **Builder/Auditor agents**: The Planner includes relevant locked decisions in agent handoffs under CRITICAL CONTEXT. Agents do not need to read this full file — but if they encounter ambiguity on any of these topics, they stop and ask rather than guess.
- **Updating this file**: When a new design decision is locked (by Corp Dev Manager agreement during a session), add it at the end with the next sequential number. Include the provenance — which session or deal it came from and why it was locked.

---

## Model Architecture Decisions

**1. The initial deal build is the template for all future deal models.**
The initial deal established the tab architecture (Control_Toggle → Synergy_Waterfall → Integration_Costs → EVP_PL → DCF) and the wrapping pattern for seller models. All new deals start from this template, not from scratch.
*Provenance: Initial deal build sessions. Locked because it was the first clean-sheet Acquirer layer build and the architecture proved sound through IC.*

**2. openpyxl for formulas/formatting; never save in data_only mode.**
`data_only=True` loads cached values instead of formulas. Saving in this mode destroys all formula definitions. Use `data_only=True` only for reading values (in a separate workbook load), never as the workbook you write back.
*Provenance: Initial deal build — early session accidentally saved in data_only mode and lost formula definitions. Locked immediately.*

**3. Integration_Costs stores positive absolutes; EVP_PL imports with sign-flip.**
Integration cost line items are stored as positive numbers in the Integration_Costs tab. EVP_PL references them with a negative sign to show them as expenses. This prevents double-negative confusion and makes the Integration_Costs tab readable as a standalone schedule.
*Provenance: Initial deal build architecture. Locked because the alternative (storing negatives) caused sign confusion in three separate agent sessions during a prior deal.*

**4. BU Impact = Pre-Integration EBITDA + Integration Costs (net of deal costs).**
BU Impact is Acquirer's primary M&A valuation metric. Integration costs are included (they're real cash costs). Deal costs (account 80016) are GAAP-only and excluded from BU Impact. This is Acquirer corporate policy, not a modeling choice.
*Provenance: Acquirer Corp Dev standard. Locked because it's institutional policy.*

**5. CHOOSE() architecture for scenario switching; B2 = active toggle.**
All scenario-dependent formulas use `CHOOSE($B$2, ...)` keyed to a single cell in Control_Toggle. This allows one-click scenario switching across the entire model. B2 is the canonical toggle cell.
*Provenance: Initial deal build. Locked because it enables the scenario comparison architecture and all downstream tabs depend on this convention.*

**6. IB color standard: Blue = hardcoded, Black = same-sheet formula, Green = cross-sheet link.**
Blue (#0000FF) = hardcoded inputs. Black (#000000) = formulas referencing same-sheet cells. Green (#008000) = formulas referencing other sheets. Yellow fill = key assumptions. No exceptions.
*Provenance: Investment banking industry standard. Locked because it's the universal readability convention for financial models.*

**7. Seller model errors: document, don't fix.**
Phase 0 agents document errors in the seller model but never modify the seller model itself. Fixes go in the Acquirer layer. The seller model is treated as a read-only input.
*Provenance: a prior deal Phase 0. Locked because fixing seller model errors creates a divergence between the version the deal team received and the version in the model — IC needs to know what the seller's advisors actually produced.*

## Pipeline Architecture Decisions

**8. Cognitive mode separation: one mode per agent session, never mix.**
Each agent session operates in exactly one cognitive mode (questioning, building, auditing, challenging, coordinating). A prior deal build's most costly errors came from builder agents that should have been questioning seller model assumptions.
*Provenance: a prior deal post-mortem. Locked because mode mixing is the root cause of the 100%-attach-rate error and the understated churn propagation.*

**9. Handoff doc IS the institutional memory — verbal summaries are not handoffs.**
If context isn't written in the handoff, the next session doesn't have it. There is no other mechanism for cross-session memory. Verbal summaries, chat recaps, and "the agent will remember" are not handoffs.
*Provenance: Initial deal build — a session was lost when verbal context wasn't captured. Locked immediately.*

**10. Zero new formula errors as acceptance criterion.**
Every model deliverable must pass recalc.py with zero new errors. Pre-existing seller model errors are left as-is and documented (see Decision #7). The distinction is between errors the agent introduced and errors that were already there.
*Provenance: Initial deal build. Locked because formula errors compound — one uncaught error in a source tab propagates to every downstream tab.*

**11. str_replace over file rewrites.**
When editing files, use targeted str_replace operations, not full file rewrites. Full rewrites risk introducing unintended changes in large files (1,000+ line instruction docs, multi-tab Python scripts).
*Provenance: Multiple sessions across early deals. Locked after a full rewrite silently dropped a 40-line section.*

**12. Separate agents for build/audit/remediation.**
The builder does not self-audit. The auditor does not fix what it finds. Remediation goes to a targeted fix agent. This enforces cognitive mode separation (Decision #8) at the dispatch level.
*Provenance: a prior deal Phase 3 design. Locked because self-audit produces lower-quality findings — the builder has sunk-cost bias toward its own output.*

**13. Sub-agent splitting at natural break points (5A→5B pattern).**
When scope exceeds a single session's capacity, split into sequential sub-agents at natural cognitive break points (computation → QA, heavy reads → analysis, first half of tabs → second half). Don't split mid-task.
*Provenance: a prior deal Agent 5A/5B split. Locked because it proved reliable across 9A–9C scope expansion as well.*

**14. SHA-256 tracked master packages with version increment on every deliverable merge.**
Every merge into the master package increments the version number and records a SHA-256 hash. Handoff docs reference specific versions. Outdated versions are explicitly marked as superseded.
*Provenance: a prior deal package management. Locked because version tracking is how the Planner detects stale inputs — without it, agents can unknowingly work from outdated packages.*

**15. Corp Dev Manager sign-off gates are human — agents cannot self-approve.**
Phase gates (Phase 0 sign-off, Phase 0.5 sign-off, Tier 2 audit acceptance) require explicit Corp Dev Manager confirmation. An agent passing its own validation gates does not constitute sign-off.
*Provenance: Pipeline design. Locked because human judgment is the check on agent blind spots — agents can verify mechanical correctness but not strategic judgment.*

**16. Planner never drops into build/audit/chart mode.**
The Planner coordinates, dispatches, validates, and writes handoffs. It never writes formulas, generates charts, modifies spreadsheets, or assembles PPTX files. If a task requires those modes, the Planner dispatches an agent.
*Provenance: a prior deal Planner discipline. Locked because Planner mode-mixing degrades handoff quality — the Planner starts optimizing for the build task instead of the coordination task.*

**17. Phase 0 instructions are self-contained — no model spec needed.**
The Phase 0 agent receives only `phase0_agent_instructions.md` and the seller model. It does not receive the Model Spec. This keeps the Phase 0 agent in pure interrogation mode without anchoring to the Acquirer model architecture.
*Provenance: Pipeline design. Locked because giving Phase 0 agents the model spec caused them to evaluate the seller model against Acquirer's framework rather than on its own terms — missing structural issues that don't map to Acquirer's tab architecture.*

**18. FY/CY bridge follows the configured acquirer fiscal year start month.**
Seller models are almost always calendar-year. Dynamic_Time must derive the CY→FY bridge from the configured FY start month. For an Aug-start FY, the bridge formula is 5 months of CY_N (Aug–Dec) + 7 months of CY_N+1 (Jan–Jul) = FY_N+1.
*Provenance: Framework design. Locked because hardcoding one corporate calendar breaks portability across acquirers.*

## Decisions from v1.3.7 Session

**19. Phase 3 uses two tiers (Continuous + Terminal), not four levels as originally scoped.**
Tier 1 is a 7-suite continuous audit library that runs throughout the deal. Tier 2 is a terminal IC audit with four adversarial levels. The original design had four audit "levels" as the whole structure — this was replaced because continuous auditing is more valuable than a single terminal pass.
*Provenance: v1.3.7 session — Phase 3 instruction doc design. Locked because the two-tier architecture reflects the iterative reality of deal work (1–2 months of model changes before IC).*

**20. Charting deprioritized below all other work (code exists in separate repo).**
Chart engine code lives in a separate repository. Charting instruction doc is planned but deprioritized below all Phase 0/0.5/1/3 instruction docs and pipeline tools.
*Provenance: v1.3.7 prioritization decision. Locked until all builder and audit docs are complete.*

**21. excel_reader.py is read-only by design — never saves workbooks.**
The shared utility reads and reports on workbooks but never modifies them. Write operations belong to the Builder and Auditor agents, not to shared tooling.
*Provenance: v1.3.7 tool design. Locked because a shared utility that writes creates a coupling risk — changes to the utility could silently alter builder or auditor behavior.*

**22. cube_ingest.py outputs (schema.json + cube_profile.json) govern all downstream Phase 0.5 tools.**
Steps 2–6 of Phase 0.5 consume the schema and profile from Step 0–1 (cube_ingest.py). They do not re-derive column classifications or grain type. This enforces consistency across the analysis pipeline.
*Provenance: v1.3.7 Phase 0.5 tool architecture. Locked because allowing downstream tools to reclassify columns would create conflicting segmentation logic.*

**23. Risk register template uses P0-Nxx numbering by category.**
Risk items are numbered by category prefix (P0-1xx for Revenue Methodology, P0-2xx for Customer/Volume, P0-3xx for Margin/Unit Economics, P0-4xx for Rate/External, P0-5xx for Internal Consistency) for cross-referencing between Phase 0 output, Phase 1 build decisions, and Phase 3 audit findings.
*Provenance: v1.3.7 template design. Locked because the numbering scheme enables traceability across phases.*

## Decisions from v1.3.8 Session

**24. Red team self-assessment is mandatory, not optional.**
Three enforcement layers: SKILL instruction, template fields, quality bar statement. A handoff without the RED TEAM SELF-ASSESSMENT section is explicitly defined as incomplete.
*Provenance: v1.3.8 session — Prompt #1 implementation. Locked because the producing session's self-critique is the highest-signal input for handoff quality.*

**25. Context budget manages work product, not instructions.**
Instructions at 6–15% of context are fixed cost. Work product is variable cost. The Planner estimates total session load before dispatch and pre-plans splits when the math exceeds 70%. Never trim instruction docs to save space.
*Provenance: v1.3.8 session — Prompt #2 implementation. Locked because trimming instructions is a false economy — a 15K payload that prevents one remediation loop is a net context saver.*

**26. Analysis Availability Matrix sits between Step 0 and Step 1 in Phase 0.5.**
After schema discovery and before analytical work. Explicitly maps cube characteristics (grain type, column availability, scale, temporal depth) to which analysis steps are available, degraded, or blocked.
*Provenance: v1.3.8 session — Prompt #3 implementation. Locked because it prevents agents from attempting analysis steps that the data doesn't support.*

**27. IC Simulation is an optional post-Phase 3 dispatch, not a new phase.**
Tests analytical persuasiveness (would IC approve?), not mechanical correctness (are formulas right?). "Challenging" cognitive mode. Three-tier severity: DEAL-LEVEL / VALUATION-LEVEL / DILIGENCE-LEVEL.
*Provenance: v1.3.8 session — Prompt #4 implementation. Locked because making it a phase would require it on every deal — it's highest-value on complex/contentious deals and unnecessary overhead on clean ones.*

**28. Comprehension check is a human gate.**
Agents restate understanding in two paragraphs before building. Corp Dev Manager confirms. Automated checks would only verify the section exists; human checks catch substantive misunderstanding.
*Provenance: v1.3.8 session — Prompt #5 implementation. Locked because the value is in the Corp Dev Manager reading the restatement, not in a template validator checking for the heading.*

## Decisions from v1.3.9 Session

**29. Handoff Clarity Check is a human gate, same as comprehension check.**
The receiving Planner surfaces confusion; the Corp Dev Manager reviews. An automated check would only verify the section exists — a human check catches whether the confusion items are genuine gaps or non-issues. Pairs with the red team self-assessment as a two-sided quality loop.
*Provenance: v1.3.9 session — Prompt #6 implementation. Locked because the pattern mirrors Decision #28 (comprehension check) — human judgment is the check, not template validation.*

**30. Locked decisions registry lives in references/, not templates/.**
It's a reference document that Planners read — not a template that gets filled in per-deal. Agents don't read it directly; the Planner curates relevant decisions into agent CRITICAL CONTEXT sections.
*Provenance: v1.3.9 session — Prompt #7 implementation. Locked because the file's role is read-only reference, not per-deal instantiation.*

**31. Challenger (role label) and Challenging (mode name) are both correct — convention is intentional.**
Role labels are nouns matching agent type names (Builder, Auditor, Challenger). Mode names are gerunds matching the cognitive orientation (Building, Auditing, Challenging). The handoff template uses role labels in YOUR ROLE; the agent patterns table uses mode names.
*Provenance: v1.3.9 session — consistency audit finding. Locked because this naming convention is documented in handoff_templates.md Field Guidance and changing either form would cascade across multiple files.*

---

## How to Add New Decisions

When a session locks a new design decision (by Corp Dev Manager agreement):

1. Add the decision at the end of this file with the next sequential number.
2. Write a one-paragraph description of what the decision is and why it matters.
3. Include provenance: which session or deal produced it, and why it was locked.
4. Group it under the appropriate session header (or create a new one).
5. Update the Planner handoff to reference the new decision count.

A decision is "locked" when it meets one or more of these criteria:
- It was learned from a costly failure (e.g., data_only save, mode mixing)
- It reflects institutional policy (e.g., BU Impact definition, FY calendar)
- It was deliberated across multiple sessions and resolved (e.g., two-tier audit)
- Reversing it would cascade changes across multiple documents (e.g., CHOOSE() architecture)

A decision can be **unlocked** only by explicit Corp Dev Manager direction. The unlocking should be documented here with the rationale and the date.

---

## Decisions from v1.3.10 Session

**32. Phase 0.5 tools consume upstream JSON, never re-derive.**
Steps 2–6 tools (cube_segment through cube_output) read schema.json and cube_profile.json from Step 0–1 (cube_ingest.py). They do not re-classify columns, re-detect grain, or re-compute data quality metrics. Extends Decision #22 from architectural principle to enforced tool behavior.
*Provenance: v1.3.10 tool implementation. Locked because re-derivation would create consistency bugs across the 6-tool pipeline — a segment boundary computed differently in Step 2 vs. Step 4 would make the Calibration tab internally contradictory.*

**33. Test suite uses synthetic cubes, not real deal data.**
conftest.py generates synthetic cubes with controlled distributions. Real deal cubes are never committed to the repo. Tests validate structural correctness and edge-case handling, not deal-specific accuracy.
*Provenance: v1.3.10 test infrastructure design. Locked because deal cubes contain confidential customer-level data that cannot be committed to a shared repo.*

## Decisions from v1.3.11 Session

**34. Cube-to-P&L reconciliation belongs in Step 1, not Step 6.**
Reconciliation is a data quality question, not an assumption question. If the cube covers only 60% of the business, every downstream metric is suspect. The >10% threshold triggers a hard stop before spending sessions on retention curves. Reconciliation runs after outlier scan (Step 1f), before the Step 1 acceptance gate.
*Provenance: v1.3.11 session — practitioner pain point analysis. Locked because placing it in Step 6 would mean running 4+ analysis steps on data whose coverage is unknown.*

**35. Vintage quality is a diagnostic, not a new analytical step.**
It's a different cut of data already computed in Step 3 (cohort × MOB retention). No new data aggregation needed. The Early/Middle/Recent era split is intentionally coarse (thirds) to avoid overfitting. The key output is a trend direction (stable/improving/deteriorating), not precise era-level parameters.
*Provenance: v1.3.11 session. Locked because adding fine-grained vintage parameters would create a false sense of precision on small cohort counts.*

**36. Red flags escalate, they don't kill.**
Every red flag trigger has legitimate explanations. An SaaS target with NRR <70% might work if the thesis is cross-sell into Acquirer's base. The checkpoint surfaces the signal; the Corp Dev Manager decides kill/continue. The Cube Agent always proceeds to Steps 5–6 even when flags fire — the concentration and assumption validation data inform the decision.
*Provenance: v1.3.11 session. Locked because auto-killing deals on heuristic thresholds removes Corp Dev Manager judgment from a judgment call.*

**37. Red flag evaluation lives in cube_output.py, not a separate tool.**
It reads outputs from Steps 1–4 (reconciliation from profile, vintage quality from retention_report, curves, waterfall, LTV, concentration). Running it standalone would require re-parsing all upstream JSON files. Since cube_output.py already ingests all upstream reports, it's the natural home.
*Provenance: v1.3.11 session — tool architecture decision. Locked because adding a standalone red_flag_check.py would either duplicate JSON parsing or create a new inter-tool dependency layer.*

## Decisions from v1.3.12 Session

**38. Mid-tab checkpoints are a build discipline, not a new tool.**
The checkpoint protocol (save/recalc/verify at columns 5 and 15 for wide tabs) is documented in the builder instruction docs, not implemented as a Python tool. The builder agent executes the protocol and logs results in the handoff doc. The Phase 3 auditor verifies the log exists.
*Provenance: v1.3.12 session — OpenBB/Dexter gap analysis. Locked because checkpoints are about when to verify, not how — recalc.py already handles the "how." A checkpoint tool would add process overhead without catching different errors.*

**39. External benchmark requests are a Phase 0 output, not a data integration.**
Phase 0 specifies what benchmarks are needed and why. The Corp Dev Manager pulls the data from CapIQ/PitchBook/Damodaran. The agent does not fetch benchmarks via API. This is a structured request list, not a data pipeline.
*Provenance: v1.3.12 session — OpenBB/Dexter gap analysis. Locked because the Corp Dev Manager IS the data layer for market benchmarks — they have the terminal access, the judgment on comparability, and the context on which comps are relevant for this specific deal.*

## Decisions from v1.3.13 Session

**40. CONVENTIONS.md is a dual-use reference — agents and human collaborators.**
The one-page formatting quick-reference (color standard, sign conventions, number formats, editing guidelines) is designed to be handed to a BU Finance partner editing the model *and* loaded as agent context. It sources from Model Spec Section A2 but is written for scan-ability. It is NOT a replacement for the Model Spec — the spec remains the canonical source. CONVENTIONS.md is a derived quick-reference.
*Provenance: v1.3.13 session — gap analysis against shanraisshan/claude-code-best-practice, mk-knight23/AGENTS-COLLECTION, and langchain-ai/langchain. Locked because the dual-use framing ensures BU Finance partners follow the same conventions agents enforce, reducing the cost of human-modified workbook re-entry.*

**41. The human-modified workbook scan is a pre-build protocol, not a new tool.**
When the Corp Dev Manager (or a BU Finance partner) edits the model between agent sessions, the Phase 1 builder runs a 5-point integrity scan before continuing: recalc, color compliance, sign convention, CHOOSE() integrity, and cross-sheet reference spot-check. This is documented in both Phase 1 builder instruction docs as "Resuming on a Human-Modified Workbook." It uses existing tools (recalc.py, excel_reader.py) — no new Python code required. If the scan reveals significant structural damage, the builder stops and reports to the Planner rather than silently fixing and continuing.
*Provenance: v1.3.13 session — gap analysis review of deal workflow. Locked because human edits are expected workflow (not edge cases), and building on top of convention drift without checking compounds silently. The scan uses existing tools to avoid adding process overhead.*

## Decisions from v1.3.14 Session

**42. pl_extractor.py is a separate tool from workbook_scanner.py — different data mode, different cognitive role.**
The scanner opens with `data_only=False` to map formula structure. The P&L extractor opens with `data_only=True` to read computed values. These are fundamentally different reads. They also serve different points in the Phase 0 workflow: the agent reviews the structural map first, then decides which tab to extract P&L values from. Keeping them as separate scripts mirrors the decision sequence and follows the existing Phase 0 pattern (scanner, formula_mapper, archetype_extractor — each does one thing). The extractor outputs a best-guess JSON + confidence report for human review, not a validated extraction.
*Provenance: v1.3.14 session. Locked because merging value extraction into the structural scanner would conflate two cognitive modes (structure vs. values) and force the scanner to load the workbook twice or change its operating mode based on a flag.*

## Decisions from v1.3.15 Session

**43. Intake gates must fail-safe — ambiguous or untestable states register as gate failures, not passes.**
When a gate check cannot run (e.g., missing columns for activity flag testing) or returns an ambiguous result, `ALL_GATES_PASS` must report `False`. The human reviews the gate report and overrides explicitly. This prevents the pipeline from silently overstating data readiness. The v1.3.14 `temporal_documented` gate had a debug `or True` that made it always pass; the `activity_flag_tested` gate treated `{"status": "not_testable"}` as truthy (pass). Both were fixed in v1.3.15 after an independent Codex audit flagged them.
*Provenance: v1.3.15 session — Codex (o3, xHigh) independent audit of v1.3.14 zip. Locked because false-positive gates undermine the repo's core promise of auditable, human-gated workflows.*

## Decisions from v1.3.16 Session

**44. `pl_reconciliation` gate uses four explicit states; only `reconciled` and `no_pl_data` pass `ALL_GATES_PASS`.**
The gate must distinguish "no data provided" (acceptable — cube-only analysis is a real workflow) from "data provided but unusable" (not acceptable — the user expects reconciliation to happen). Four states: `reconciled` (pass), `no_pl_data` (pass — cube-only workflow), `incompatible_periods` (fail — seller P&L provided but period keys don't match monthly cube periods), `not_reconcilable` (fail — periods matched but numbers don't tie out). A gate named `completed` that reports `True` when reconciliation was never attempted or silently failed is a contract violation (same class as Decision #43).
*Provenance: v1.3.16 session — Codex (o3, xHigh) audit of v1.3.15 reproduced the incompatible-periods false-positive with `{"CY2024": {"revenue": 36000}}`. Locked because false-positive safety gates undermine the repo's core promise of auditable, human-gated workflows.*

## Decisions from v1.3.17 Session

**45. `pl_reconciliation` gate uses six explicit states; empty seller P&L file and >10% gap both fail the gate.**
Extends Decision #44. Six states: `reconciled` (pass — numbers tie within threshold), `no_pl_data` (pass — cube-only workflow), `incompatible_periods` (fail — seller P&L period keys don't match cube monthly periods), `not_reconcilable` (fail — periods matched, revenue gap exceeds 10%), `missing_recon_columns` (fail — cube lacks temporal or revenue columns for reconciliation), `empty_seller_pl` (fail — seller P&L file explicitly provided but parsed to empty). Step 6 output assembly propagates upstream intake gate failures into its own gate verdict and deliverables. `not_reconcilable` semantic corrected: previously returned for missing columns (now `missing_recon_columns`); now correctly means "periods matched but numbers don't tie."
*Provenance: v1.3.17 session — Codex audit of v1.3.16 reproduced empty-file pass-through and Step 6 upstream-gate bypass. Locked because silent pass-through of known failures violates the repo's core promise of auditable, human-gated workflows.*

## Decisions from v1.3.18 Session

**46. Protected identifier patterns are exempt from the segment demotion heuristic in `classify_columns()`.**
Column names that end in `_id`, start with `id_`, or match canonical identifier forms (e.g., `customer_id`, `account_id`, `logo_id`) are never demoted from identifier to segment regardless of cardinality. The demotion heuristic (Decision era: pre-v1.3.13, undocumented) was designed for ambiguous partial keyword matches like `loan_type` matching "loan" — not for unambiguous entity key names. Small-panel cubes (≤50 logos) are legitimate diligence extracts that must pass intake without schema overrides.
*Provenance: v1.3.18 session — Codex audit of v1.3.17 reproduced the demotion on a 10-logo × 6-month cube where `customer_id` was classified as segment. Locked because breaking schema-agnostic intake on small cubes violates the tool's core contract.*

## Decisions from v1.3.20 Session

**47. Kaplan-Meier right-censoring for survival curves.**
For each MOB `m`, only logos whose vintage is old enough to have reached MOB `m` are in the denominator (`n_eligible(m) = count where (obs_window_end - first_obs) >= m months`). A right-censored active logo — one whose vintage hasn't reached MOB `m` — is in `n_censored`, not in `n_eligible` and not in `n_retained`. The observation window end snaps to the last day of the last observed month. This is the fundamental fix for the survival curve overstatement bug found in the Codex o3 deep math review of v1.3.19.
*Provenance: v1.3.20 session — Codex (o3, xHigh) deep math review reproduced the right-censoring bug. Approved Math Spec Rev 3 (Final). Locked because the old logic produced plausible-looking but systematically inflated survival rates that could misrepresent a deal's churn profile to IC.*

**48. `asymptotic_survival` is diagnostic only — not used in LTV or churn.**
The long-run plateau of the fitted exponential decay curve is renamed from `terminal_rate` to `asymptotic_survival` and tagged as diagnostic-only. No code path may read `asymptotic_survival` to derive a churn rate (e.g., `1 - asymptotic_survival`), raise it to a power, or feed it into a perpetuity formula. The old `terminal_rate**12` annualization in `cube_output.py` and the perpetuity LTV derivation in `cube_unit_econ.py` are both removed. Finite-horizon summation replaces perpetuity LTV.
*Provenance: v1.3.20 session — `terminal_rate` was used with at least two different meanings across tools (monthly retention in one, long-run floor in another). Prior deal lesson: perpetuity LTV overstated empirical LTV by 12x for SMB. Approved Math Spec Rev 3 (Final). Locked because misusing the asymptotic parameter as a monthly rate produces compounded errors in LTV.*

**49. Multi-revenue denominator uses exact allowlist matching — no substring matching.**
`AGGREGATE_REVENUE_ALLOWLIST = {"total_revenue", "revenue_total", "total_rev", "net_revenue", "gross_revenue", "revenue"}`. Three-tier resolution: (1) exactly one allowlist match → `single_column`; (2) no allowlist match → `summed_components`; (3) allowlist match AND non-allowlist revenue columns coexist → `ambiguous_requires_override`, `gp_margin = None`. `rev_processing` does NOT match the allowlist — it is a component, not an aggregate. The logic lives in `resolve_revenue_denominator()` in `cube_segment.py` and is called by both segment and unit_econ tools (no duplication).
*Provenance: v1.3.20 session — Codex reproduced margin overstatement: a payments cube with `rev_processing=150` + `rev_interchange=50` + `gp=120` reported margin = 0.80 (120/150) instead of 0.60 (120/200). Exact matching prevents false aggregate detection on component columns with "revenue" in the name. Locked because silent wrong-denominator margin errors could mislead IC without triggering any gate failure.*

**50. Unsupported grains gate all downstream steps with explicit status codes.**
`profile["grain"]` is a flat string set by `run_intake()`. Supported end-to-end: `long_format_monthly` only. Detected but not analyzed: `wide_format` (exits with `pipeline_status: unsupported_grain_wide_format`), `contract_level` (exits with `unsupported_grain_contract_level`), `unknown` (exits with `unsupported_grain_unknown`). The gate runs before `run_retention()`, `run_segmentation()`, `run_unit_economics()`, and `run_output_assembly()`. No silent fallthrough. Wide-format melt and contract-level retention are explicitly out of scope until trigger-gated in a future release.
*Provenance: v1.3.20 session — prior docs claimed broad cube shape support that the code could not deliver; contract-level cubes crashed rather than failing gracefully. Locked because misleading scope claims cause session failures when agents attempt unsupported paths, and silent fallthrough of unsupported grains produces garbage output.*

**51. `ltv_empirical_observed` = Σ S_empirical(m) × ARPU_active(m) over observed MOBs only.**
This is the conservative floor LTV — no extrapolation beyond the observation window. It is not annualized and is not per-logo cumulative. Finite-horizon LTV (`ltv_36`, `ltv_60`) extends beyond the window using `hold_last_observed` ARPU extension. The decision to use `S_empirical` (KM survival rates, not fitted curve values) for `ltv_empirical_observed` keeps the empirical metric free of model assumptions. Fitted curve values are used for `ltv_36` and `ltv_60` where MOBs exceed the observation window.
*Provenance: v1.3.20 session — Approved Math Spec Rev 3 (Final). Locked because the distinction between conservative empirical LTV and extrapolated horizon LTV is analytically critical: IC should see both, and the empirical value should not be contaminated by extrapolation assumptions.*

**52. Calendar month buckets are the canonical month arithmetic for supported monthly cubes.**
All retention-adjacent date-to-MOB and date-to-tenure paths use `period_month(d) = pd.Timestamp(d).to_period("M")` and `month_diff(end, start) = period_month(end) - period_month(start)`. Day-of-month is ignored. Same calendar month => 0, `2024-01-31 -> 2024-03-01` => 2. The old `days / 30.44` approximation is removed from all retention paths.
*Provenance: v1.3.21 session — Codex (o3) identified 9 sites in cube_retention.py using `days / 30.44` which can misplace logos across MOB buckets at month boundaries. Oracle tests M-1 through M-4 verify the contract. Locked because month-bucketing errors silently produce wrong denominators, eligibility, and churn timing.*

**53. Zero-tail churn boundary is `>= threshold`.**
`zero_tail_months >= threshold` means the logo is a churn candidate. `zero_tail_months < threshold` means active. This is a closed-boundary rule — a logo with exactly `threshold` zero months is churned, not active.
*Provenance: v1.3.21 session — boundary ambiguity identified during Codex month-arithmetic review. Locked because the direction of the inequality affects churn counts and survival curves.*

**54. Primary cohort revenue retention uses positive MOB 0 revenue base and ratio-of-sums aggregation.**
Denominator = positive MOB 0 revenue only; logos with `revenue <= 0` at MOB 0 are excluded. Aggregate retention at MOB m = `sum(revenue_c(m)) / sum(revenue_c(0))` across eligible cohorts — NOT an average of per-cohort rates. Default: fail closed with `not_computable_no_activation_date` unless activation date is available. Explicit override uses first observation as cohort start with degraded status `computed_degraded_first_obs_as_activation`.
*Provenance: v1.3.21 session — Codex found old NRR pooled revenue across all logos without per-cohort eligibility or positive-MOB-0 filtering. Average-of-rates vs ratio-of-sums produces materially different numbers when cohorts are different sizes. Oracle tests W-1, W-3, W-4 verify. Locked because an incorrectly aggregated NRR can make a deteriorating cohort mix look stable.*

**55. Existing-book waterfall NDR excludes new-logo revenue.**
`net_dollar_retention = ending_existing_book_revenue / beginning_revenue`. New-logo revenue is reported separately as growth, not retention. Book membership rule: `in_book(t) := revenue(t) > 0`. A logo with `revenue = 0` is churn, not contraction. Sign convention: `contraction_revenue` and `churned_revenue` stored as positive absolute values.
*Provenance: v1.3.21 session — Codex reproduced: the old waterfall defined `ndr = ending / beginning` where `ending` included new logos, reporting NDR=140% when true existing-book NDR=40%. Oracle tests W-2 and W-2b verify. Locked because mixing growth with retention in a single metric destroys its diagnostic value.*

**56. Default waterfall label is `revenue_waterfall`; use `mrr_waterfall` only for explicitly monthly recurring revenue.**
`ARR` is not sufficient for `mrr_waterfall` — ARR is annual, not monthly. NDR-based red flags may fire only when `label == "mrr_waterfall"`. On transactional or mixed revenue, the waterfall is informational only.
*Provenance: v1.3.21 session — conservative naming avoids implying the revenue metric has properties (recurring, contracted) that it may not have. Locked to prevent mislabeled waterfall metrics from triggering inappropriate red flags.*

**57. Vintage quality must reuse canonical cohort / month-bucket eligibility logic.**
The diagnostic computes M3/M6/M12 retention by first filtering to eligible cohorts (`month_diff(panel_end_month, cohort_month) >= m`), then computing retention only from eligible logos. No `is_active OR tenure >= m` shortcut across the full era. Panel horizon uses actual observation month, not `max(activation_month)`. Initial ARPC = median logo-level MOB 0 revenue (sum within MOB 0 month, then median across logos). Row order must not affect results.
*Provenance: v1.3.21 session — Codex reproduced two bugs: (1) too-young Recent cohorts inflated M6 from 0.75 to 0.8333 via `is_active` shortcut, (2) initial_arpc returned 514.5 instead of 114.5 due to row-order-dependent `idxmin`. Oracle tests VQ-1 and VQ-2 verify. Locked because the vintage diagnostic drives red flags that affect deal confidence.*

**58. Vintage quality requires at least 3 Recent vintages for a determinate trend verdict.**
If `len(Recent) < 3` (e.g., a 6-cohort cube splits 2/2/2), return `status = "indeterminate_insufficient_recent_vintages"`. A 2-vintage Recent era is not enough signal for a confident deterioration or improvement call.
*Provenance: v1.3.21 session — Codex recommended; confirmed by oracle test VQ-4. Locked because a sparse Recent era can produce false deterioration signals that inappropriately downgrade deal confidence.*

### v1.3.22 — Unit Economics, Reconciliation, and Quality Infrastructure (2026-03-29)

**59. Step 4 computational ARPU/ARPC basis uses pooled active-logo monthly values.**
Descriptive medians (median of logo-monthly averages) remain for human reading but are NOT used as computational inputs for LTV or payback. Computational basis = total metric over matched logo-months / count of active logo-months. Multiple rows within the same logo-month are summed before pooling.
*Provenance: v1.3.22 session — spec item WI-1. Pooled basis is materially different from median-of-means when logo sizes or observation counts are unequal. Oracle UE-1 demonstrates the divergence (155 vs 227.5). Locked because LTV/payback accuracy depends on it.*

**60. Step 4 uses the canonical calendar month-bucket helper for MOB computation.**
No `days / 30.44` in unit-econ month logic. Step 4 imports `to_month_period` and `month_diff` from `tools/shared/month_helpers.py`, the same module used by retention (Step 3).
*Provenance: v1.3.22 session — spec item WI-1.1. Handoff note from v1.3.21 flagged two remaining `days / 30.44` sites in `cube_unit_econ.py`. Oracle UE-2 verifies Jan 31 → Mar 1 = MOB 2. Locked to prevent month-arithmetic divergence between Steps 3 and 4.*

**61. Payback uses monthly GP pooled basis and explicit CAC basis metadata.**
Payback = `CAC_basis_used / monthly_gp_per_active_logo_pooled`. Fully-loaded CAC preferred. Direct-only CAC → `computed_degraded_direct_cac_only`. No GP basis → `not_computable_no_gp_basis`. Output includes `cac_basis_used`, `payback_status`, `payback_gp_basis`.
*Provenance: v1.3.22 session — spec item WI-1.5. Previously payback silently used `monthly_gp_arpc_median` which is directionally plausible but mathematically wrong. Oracles UE-3 through UE-5 verify. Locked because payback drives deal economics confidence.*

**62. Reconciliation uses resolved aggregate revenue, not first revenue column.**
Same three-tier denominator resolution (allowlist match → sum components → fail closed) as the rest of the repo. `ambiguous_requires_override` returns explicit `ambiguous_revenue_denominator` reconciliation status. CLI override via `--revenue-denominator <column>`.
*Provenance: v1.3.22 session — spec item WI-2.1. Previously used `schema["revenue"][0]` which could be a component column, creating false gaps. Oracle PR-1 through PR-3 verify. Locked because inaccurate reconciliation cascades into red flags.*

**63. Reconciliation detail is built on union-of-periods and uses weighted gap as primary gate metric.**
Detail covers all periods from both cube and seller P&L, each classified as `matched`, `cube_only`, or `pl_only`. Weighted gap = `sum(|cube_rev - pl_rev|) / sum(|pl_rev|)` over matched periods. Average/median/max gap remain diagnostics only.
*Provenance: v1.3.22 session — spec item WI-2.2/2.3. Simple average gap overweights tiny months. Oracle PR-5 demonstrates: weighted gap = 1.5% while avg gap = 25.5%. Locked because gate decisions must reflect materiality.*

**64. `partial_period_overlap` and `ambiguous_revenue_denominator` are explicit reconciliation failure states.**
Both fail the reconciliation gate. Conservative gate behavior retained: only `reconciled` and `no_pl_data` pass.
*Provenance: v1.3.22 session — spec item WI-2.4. Oracle PR-2 and PR-4 verify. Locked because silent acceptance of partial or ambiguous reconciliation masks data quality issues.*

**65. Remediation findings use structured error classification.**
Type (7 values), severity (4 levels), owner (4 roles), and fix mode (4 paths) are required in every finding across handoffs, audit reports, and risk registers. Format: `[type] [severity] [owner] description. [fix_mode] path.`
*Provenance: v1.3.22 session — spec item WI-3. Replaces ad hoc "Formula Error / Judgment Call / Data Quality" categories with a canonical taxonomy. Locked to ensure consistent routing and severity escalation across remediation cycles.*

**66. Eval framework is implemented Phase 0.5 first with synthetic fixtures.**
Real-deal manifests plug into the same harness later without committing private data to the repo. Harness at `tools/eval/run_phase05_eval.py`, seed manifest at `tools/eval/fixtures/phase05_seed_manifest.json`. 6 seed cases covering grain detection, retention, waterfall, unit-econ basis, and reconciliation.
*Provenance: v1.3.22 session — spec item WI-4. Locked because the eval harness is the foundation for regression tracking and quality gates.*

---

*Locked Design Decisions Registry*
*Acquirer Corp Dev — Planner Skill*
*66 decisions as of v1.3.23*
*Last updated: 2026-03-30*
