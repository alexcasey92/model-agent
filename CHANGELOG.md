# Changelog

All notable changes to the M&A Skill Stack will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).

## Latest Release: v1.3.23

Repo-owned synthetic deal rehearsal pack, end-to-end dry-run validation across
Phase 0 and Phase 0.5, and validation/CI hardening. See full details in the
v1.3.23 entry below.

## [1.3.23] — 2026-03-30

### Changed — Synthetic Deal Rehearsal and Validation Hardening

- Added a repo-owned synthetic deal pack under `examples/synthetic_deal/`
  with an attachable seller workbook, long-format monthly customer cube,
  seller assumptions, schema override, deal brief, and Planner kickoff prompt
- Added `tools/synthetic_deal_pack.py` to regenerate the synthetic inputs
  deterministically and keep the repo-owned artifacts refreshable
- Added `tools/run_synthetic_deal_flow.py` to run the synthetic workbook
  through the Phase 0 pipeline and the synthetic cube through the full
  Phase 0.5 pipeline to `calibration.xlsx` and `cube_analysis_report.md`
- Expanded `tools/run_synthetic_validation.py` so the canonical dry run now
  covers `pytest`, the synthetic deal flow, the Phase 0.5 seed eval harness,
  and the synthetic workflow demo build
- CI now runs the full synthetic validation workflow and triggers on
  `examples/demo_walkthrough/**` changes
- Fixed `cube_output.py` validation-pair retention lookup so seller-assumption
  comparisons work against the current `retention_curves` schema and legacy
  aggregate-only fallback shapes
- Added 2 synthetic deal flow tests and `.gitignore` coverage for `eval_output/`

**Total: 173 tests (2 skipped), 66 locked decisions.**

## [1.3.22] — 2026-03-29

### Changed — Unit Economics, Reconciliation, and Quality Infrastructure

**WI-1: Unit Economics Basis Contract (Step 4)**
- Separated descriptive ARPC fields (median/mean of logo monthly averages) from computational basis fields (pooled active-logo monthly values)
- New `monthly_gp_per_active_logo_pooled` and `monthly_revenue_per_active_logo_pooled` fields — downstream formulas (LTV, payback) must use these, not descriptive medians
- Extracted shared month helpers into `tools/shared/month_helpers.py` — both `cube_retention.py` and `cube_unit_econ.py` import the same canonical calendar month bucket logic
- LTV now uses pooled ARPU by MOB with calendar month buckets, not `days / 30.44`
- Payback uses pooled monthly GP basis with explicit CAC metadata (`cac_basis_used`, `payback_status`, `payback_gp_basis`)
- Fully-loaded CAC preferred; direct-only is explicit degraded mode (`computed_degraded_direct_cac_only`)
- Revenue-only cubes without GP basis get `not_computable_no_gp_basis` for payback
- Step 4 output includes `ltv_arpu_basis` and `month_diff_method` metadata

**WI-2: P&L Reconciliation Improvements**
- Reconciliation now uses resolved aggregate revenue (same three-tier logic as rest of repo) instead of first revenue column
- Ambiguous revenue denominator (aggregate + component columns without override) returns explicit `ambiguous_revenue_denominator` status
- New `--revenue-denominator` CLI override in `cube_ingest.py`
- Reconciliation detail built over union of cube and seller P&L periods, not just cube periods
- Each detail row has `period_status`: `matched`, `cube_only`, or `pl_only`
- Weighted gap is now the primary gate metric; avg/median/max gap remain diagnostics
- New reconciliation statuses: `partial_period_overlap`, `ambiguous_revenue_denominator`
- All new statuses propagate through `evaluate_gates()` and `cube_output.py`

**WI-3: Error Classification Framework**
- Expanded `planner_skill/references/error_classification.md` from design stub to full taxonomy
- 7 error types, 4 severity levels, 4 owners, 4 fix modes
- Structured finding format: `[type] [severity] [owner] description. [fix_mode] path.`
- 6 repo-native examples from actual remediation cycles (v1.3.20-v1.3.22)
- Updated audit instructions, handoff template, dispatch template, and risk register with aligned vocabulary

**WI-4: Eval Framework Build-Out**
- Implemented Phase 0.5-first eval harness at `tools/eval/run_phase05_eval.py`
- Manifest-driven case execution with gate checks, metric checks, and pipeline completion modes
- 6 synthetic seed cases: wide-format grain, contract-level grain, retention oracle, waterfall oracle, unit-econ pooled basis, reconciliation union-of-periods
- Output: `eval_results.json` and `eval_summary.md`
- Updated `spec/eval_framework.md` from design stub to implemented v1 documentation

### Added
- `tools/shared/month_helpers.py` — canonical month arithmetic shared module
- `tools/eval/run_phase05_eval.py` — Phase 0.5 eval harness
- `tools/eval/fixtures/phase05_seed_manifest.json` — seed benchmark cases
- 23 new oracle/regression tests (UE-1 through UE-6, PR-1 through PR-5, gate tests, eval harness tests)
- Locked decisions #59–66

**Total: 171 tests (2 skipped), 66 locked decisions.**

## [1.3.21] — 2026-03-29

### Changed — Cube Math Remediation Round 2 (Codex deep review, 3 risk areas)

**WI-1: Canonical Month Arithmetic**
- Replaced all `days / 30.44` month conversions in `cube_retention.py` (9 sites) with calendar month bucket helpers (`to_month_period`, `month_diff`, `month_diff_scalar`)
- Same calendar month => 0, `2024-01-31 -> 2024-03-01` => 2, day-of-month ignored
- Zero-tail churn boundary locked: `>= threshold` means churn candidate
- Oracle tests M-1 through M-4 verify month-bucket contract

**WI-2: Cohort Revenue Retention**
- New `compute_cohort_revenue_retention()` replaces old `compute_nrr_curves()` — now uses positive MOB 0 revenue base, per-cohort eligibility, and ratio-of-sums aggregation
- Fails closed without activation date (`not_computable_no_activation_date`) unless explicit override
- Pre-existing logos excluded from primary metric
- Output schema: `profile["revenue_retention"]` with `aggregate_curve`, `per_cohort_curves`

**WI-3: Existing-Book Revenue Waterfall**
- New `compute_revenue_waterfall()` replaces old `compute_mrr_waterfall()` — NDR now correctly excludes new-logo revenue
- Book membership rule: `in_book(t) := revenue(t) > 0` (zero revenue = churn, not contraction)
- Periods output as `YYYY-MM` calendar month strings
- Default label `revenue_waterfall`; `mrr_waterfall` only for explicit MRR; NDR red flags gated to `mrr_waterfall` only
- Output schema: `profile["revenue_waterfall"]` with component breakdown and derived rates

**WI-4: Vintage Quality Rebuild**
- Rebuilt `compute_vintage_quality()` to use canonical cohort/MOB eligibility (no `is_active OR tenure >= m` shortcut)
- Panel horizon from actual observation month, not `max(activation_month)`
- Initial ARPC uses MOB 0 revenue median (row-order independent)
- Reliability gate: `len(Recent) < 3` => `indeterminate_insufficient_recent_vintages`
- Output schema updated with structured `M3`/`M6`/`M12` dicts and `initial_arpc` with status/count/median

**WI-5: Docs and Locked Decisions**
- Added locked decisions #52–58
- Updated `cube_output.py` consumers for new `revenue_retention` and `revenue_waterfall` schema
- Updated all version references

### Oracle Tests Added
- M-1: same calendar month = MOB 0
- M-2: month boundary skip = two MOBs
- M-3: leap-year monthly chain
- M-4: zero-tail threshold boundary
- W-1: pre-existing logo excluded from cohort revenue retention
- W-2: NDR excludes new-logo revenue
- W-2b: zero-revenue row is churn, not contraction
- W-3: revenue retention aggregates as ratio of sums
- W-4: missing activation date fails closed
- VQ-1: partial recent-era eligibility excludes too-young cohorts
- VQ-2: initial ARPC uses MOB 0 revenue, not row order
- VQ-4: fewer than 3 Recent vintages => indeterminate

**Codex verification fixes (post-build):**
- Fixed `run_retention()` silently enabling first-observation cohorting when `act_col` is missing — now correctly fails closed per Decision #54
- Removed `max(activation_month)` fallback in `compute_vintage_quality()` panel horizon — now returns `not_computable` instead of producing false right-censoring
- Added regression tests for both fixes

**Total: 151 tests (2 skipped), 58 locked decisions.**

## [1.3.20] — 2026-03-29

### Changed — Cube Math Remediation (Codex o3 deep math review, approved Math Spec Rev 3)

- **[P0 BLOCKER] KM right-censoring fix (`cube_retention.py`)**: Survival curve denominator was systematically wrong — right-censored active logos (whose vintage hadn't reached MOB m) were counted as retained at MOB m. Fixed with Kaplan-Meier treatment: `n_eligible(m)` = count of logos where `(obs_window_end - first_obs) >= m months`. Per-MOB output schema now includes `n_eligible`, `n_retained`, `n_censored`, `survival_rate`. `obs_window_end` snaps to end of last observed month.
- **[P0 BLOCKER] `terminal_rate` → `asymptotic_survival` (diagnostic only)**: Renamed across all five Phase 0.5 tools and tests. The long-run plateau of the fitted curve is a diagnostic property — it is NOT fed into any LTV or churn calculation. All code that read `terminal_rate` for computation (including the `terminal**12` annualization in `cube_output.py`) was removed.
- **[P0] Finite-horizon LTV replaces perpetuity LTV**: `LTV_H = Σ(m=0..H-1) [S(m) × ARPU(m)]`. Outputs `ltv_36`, `ltv_60`, `ltv_empirical_observed`, `months_observed`, `arpu_extension_method = "hold_last_observed"`. Perpetuity formula removed from `cube_unit_econ.py` and docs.
- **[P1] Multi-revenue three-tier denominator disambiguation**: `AGGREGATE_REVENUE_ALLOWLIST` exact-match → `single_column`; no match, sum all → `summed_components`; allowlist + non-allowlist together → `ambiguous_requires_override`. No substring matching. Shared helper `resolve_revenue_denominator()` in `cube_segment.py`, called by both `cube_segment.py` and `cube_unit_econ.py`.
- **[P1] Grain gating**: `run_intake()` sets `profile["grain"]` as flat string (`long_format_monthly`, `wide_format`, `contract_level`, `unknown`) and `profile["pipeline_status"]`. Unsupported grains get `pipeline_status = "unsupported_grain_<grain>"` and block all downstream steps. `contract_level` detection fixed to recognize `contract_id` column presence regardless of temporal classification.
- **[P1] Grain taxonomy updated**: `logo_x_month` → `long_format_monthly`, `transaction_level`/`logo_snapshot` → `unknown`, `contract_level` added as new grain. Wide-format column detection extended to match prefixed date patterns (`rev_2024_01`).
- **[P1] Scope claims narrowed in docs**: `instructions/phase05_cube_instructions.md`, `README.md`, `planner_skill/SKILL.md`, `spec/model_spec_v1.md` all updated with approved language: supported end-to-end for long-format monthly only; wide-format/contract-level detected but not analyzed.
- **[BLOCKING] Oracle tests**: 4 hand-worked finance tests in `test_unit.py` encoding known-correct answers. Oracle 1: right-censored cohort survival (10 logos, 3 vintages, exact KM values). Oracle 2a/2b: multi-revenue margin disambiguation. Oracle 3: wide-format detection + graceful halt. Oracle 4: contract-level detection + graceful halt. Old broken survival tests removed.
- **[P2] Agent guidance updated**: `phase05_cube_instructions.md` updated to reference `asymptotic_survival`, per-MOB audit fields, finite-horizon LTV fields, `revenue_denominator_status`, grain/pipeline_status handling.
- Added 5 new locked decisions (#47–51).
- Total: 132 tests (2 skipped), 51 locked decisions.

## [v1.3.19] — 2026-03-29

### Changed — GHE Readiness Remediation (Codex GHE audit of v1.3.18, five blockers)

- **[BLOCKER] Removed deal-specific examples**: Deleted `examples/handoff_planner5_rhino.md` and `handoff_planner7_rhino.md` (contained real target identity and financials). Replaced with `examples/handoff_example_generic.md` using fictional target. Scrubbed all "Rhino" / "Rho" references from README and CLAUDE.md.
- **[BLOCKER] Unified onboarding paths**: Two canonical paths — zip artifact for agent sessions (CLAUDE.md), repo clone for human onboarding (README/QUICKSTART). Fixed clone URL to `model-agent-build.git`. Added Option A/B structure to Claude App setup.
- **[BLOCKER] Phase 2 marked as planned**: All Phase 2 references now explicitly say "planned but not yet included in this release."
- **[BLOCKER] Test count metadata corrected**: All surfaced docs updated to match actual test output (118 passed, 2 skipped in review env).
- **[BLOCKER] .pytest_cache exclusion**: Added to release_lint zip contamination check.
- **Release lint expanded**: README.md added to decision count validation. .pytest_cache zip contamination check added. README/wiki test count cross-check added.
- **Phase 0 dispatch correction**: CLAUDE.md and README.md no longer list Model Spec as Phase 0 dependency (Phase 0 is self-contained).
- **Glossary early-surfacing**: Key acronyms (VDR, BUC, DCF, WACC, PGR) surfaced in QUICKSTART and CLAUDE.md with glossary pointer.
- **CHANGELOG latest-release summary**: Added "Latest Release" section at top of CHANGELOG.
- **Version numbering explanation**: Added to README near version history.
- No new locked decisions. Total: 46 locked decisions. 118 tests (2 skipped).

## [1.3.18] — 2026-03-29

### Fixed — Identifier Demotion + Release Tooling + GHE Readiness

- **[P2] Decision #46 — Protected identifier patterns**: `classify_columns()` no longer demotes canonical identifier column names (`customer_id`, `account_id`, `*_id`, etc.) to segment at low cardinality. Ambiguous partial matches (e.g., `loan_type` matching "loan") are still demoted. Small-panel cubes (≤50 logos) now pass intake without schema overrides.
- **Release lint script**: New `tools/release_lint.py` validates version strings, decision counts, and zip structure across all surfaced docs before packaging. Catches the class of P2/P3 doc-drift bugs that Codex has flagged in three consecutive cycles.
- **GHE readiness**: Added `.gitignore`, wiki link documentation in CLAUDE.md, error classification reference stub, eval framework design stub.
- 8 new tests (4 identifier protection + 4 release lint). Total: 118 tests (2 skipped).
- Locked decision #46. Total: 46 locked decisions.

## [1.3.17] — 2026-03-29

### Fixed — Gate Contract Integrity (Codex audit of v1.3.16, three findings)

- **[P1] Decision #45 — Empty seller P&L silent pass**: An explicitly supplied but empty `seller_pl.json` (parsing to `{}`) was silently reclassified as `no_pl_data`, making the gate pass. New state `empty_seller_pl` added — gate now fails when file is provided but contains no period data.
- **[P1] Decision #45 — Step 6 ignores upstream gate failures**: `run_output_assembly()` never checked `profile["gates"]["ALL_GATES_PASS"]`. Added `upstream_intake_gates_passed` gate key to Step 6 verdict. Upstream failures now propagated into `calibration.xlsx` metadata, `cube_analysis_report.md`, and Step 6 `ALL_GATES_PASS`.
- **[P2] Decision #45 — `not_reconcilable` semantic drift**: Status was returned when cube lacked temporal/revenue columns (renamed to `missing_recon_columns`). Large numeric gaps (>10%) now correctly return `not_reconcilable` instead of `reconciled` with `threshold = "stop"` — gate fails as intended.
- **Loader format test coverage**: Added smoke tests for CSV, TSV, CSV.gz, Parquet, and XLS loaders.
- 11 new tests (2 skipped where optional engines unavailable). Total: 110 tests, 45 locked decisions.
- Locked decision #45. Total: 45 locked decisions.

## [1.3.16] — 2026-03-29

### Changed — Gate Contract Integrity + Multi-Sheet Support

- **Decision #44 — Four-state `pl_reconciliation` gate**: Gate now reports `reconciled` (pass), `no_pl_data` (pass — no seller P&L provided), `incompatible_periods` (fail — seller P&L provided but period keys don't match monthly cube periods), `not_reconcilable` (fail — periods matched, numbers don't tie). Human-visible warnings added for `no_pl_data` and `incompatible_periods` states. Instruction doc Step 1h language updated at both checklist locations.
- **Multi-sheet Excel warning + `--sheet` flag**: `load_cube()` now warns when loading from a multi-sheet workbook without explicit sheet selection. New `--sheet` CLI flag for explicit sheet targeting.
- **Format matrix doc alignment**: Module docstring and CLI help now list all six supported formats (CSV, TSV, CSV.gz, XLSX, XLS, Parquet).
- 8 new tests: 7 gate-level tests (Decision #43 + #44 coverage) + 1 multi-sheet Excel test. Total: 99 tests.
- Locked decision #44. Total: 44 locked decisions.

## [1.3.15] — 2026-03-29

### Fixed — Contract Integrity (Codex xHigh audit findings, two passes)

Ran the v1.3.14 zip + handoff through Codex (o3, xHigh) as an independent audit. Fixed v1.3.15 re-audited before push. All findings verified against source code before fixes were applied.

**Pass 1 (v1.3.14 audit):**
- **P1 — Intake gate `temporal_documented` hardcoded True**: `cube_ingest.py` line 1021 had `or True` debug leftover that made the gate always pass. Removed. Gate now fails when no temporal column is present, as intended.
- **P1 — Intake gate `activity_flag_tested` false-positive on non-testable**: `test_activity_flag()` returns `{"status": "not_testable"}` when required columns are missing. The gate checked `bool(dict)` — any non-empty dict is truthy. Fixed: gate now explicitly rejects `"not_testable"` status.
- **P1 — `.xls` file loading fails**: `cube_ingest.py` routed both `.xlsx` and `.xls` through `openpyxl`, which cannot read legacy `.xls` format. Split: `.xlsx` → `openpyxl`, `.xls` → `xlrd`. Added `xlrd>=2.0.0` to `requirements.txt`.
- **P2 — `pl_extractor` contract mismatch (partial)**: `build_seller_pl_json()` docstring rewritten to be explicit about monthly-only auto-compatibility.
- **P3 — Documentation drift**: CLAUDE.md stale zip reference, broken wiki/discussions links in README/QUICKSTART, IC → CEO-ready terminology in entry-point docs.
- Locked decision #43: intake gates must fail-safe — ambiguous or untestable states register as gate failures, not passes.

**Pass 2 (v1.3.15 re-audit):**
- **P1 — Parquet advertised but crashes on clean install**: `cube_ingest.py` routes `.parquet` to `pd.read_parquet()`, docs advertise Parquet support, but no `pyarrow` or `fastparquet` in `requirements.txt`. Added `pyarrow>=10.0.0`. Updated `tools/phase05/README.md` dependency lists (pyarrow no longer optional).
- **P2 — `pl_extractor` contract cleanup incomplete**: Module header (line 5) and `tools/README.md` still said "compatible with cube_ingest.py --seller-pl" without the monthly-only caveat. v1.3.14 CHANGELOG entry said "exact format." All three rewritten to be explicit about granularity-dependent compatibility.
- **P3 — `.pytest_cache` in canonical zip**: Test run before zipping left cache artifacts. Excluded from zip build.
- **Open design question (deferred):** `pl_reconciliation_completed` gate passes on `"no_pl_data"` when `--seller-pl` is omitted. Instruction doc says Step 1h "must be completed," but many cubes arrive without corresponding seller P&L data. See handoff for proposed resolution. Tracked for Decision #44.

### Changed
- `tools/requirements.txt`: Added `xlrd>=2.0.0` and `pyarrow>=10.0.0` dependencies.
- `tools/phase05/README.md`: Updated dependency lists (pyarrow, xlrd now required, not optional).
- Pipeline Tools version: v1.3.14 → v1.3.15.

## [1.3.14] — 2026-03-29

### Added — Seller P&L Value Extraction

- **`tools/phase0/pl_extractor.py`**: New Phase 0 tool that opens a seller model with `data_only=True`, auto-detects P&L tabs (dual scoring: tab name heuristics + row content matching), matches revenue/COGS/GP rows via general keyword patterns, detects period columns (monthly, quarterly, annual, A/E labels), and outputs `seller_pl.json` for cube reconciliation. Monthly sources produce JSON directly compatible with `cube_ingest.py --seller-pl`; annual/quarterly sources require manual redistribution to monthly keys. Also outputs `pl_extraction_report.md` with confidence-tagged mappings, units detection, ambiguity warnings, and a human review checklist. Supports `--tab` for explicit tab selection and `--list-tabs` for candidate enumeration. Designed with general heuristics (not deal-specific) to avoid overfitting to Rhino/Crown patterns.
- **`tests/test_pl_extractor.py`** (33 tests): Covers period normalization (13 tests), tab name scoring (6 tests), tab identification on synthetic workbooks (3 tests), period detection (2 tests), and full extraction pipeline (9 tests) including standard monthly, annual, ambiguous multi-tab, explicit tab override, indented labels, and JSON format compatibility with `reconcile_to_pl`.
- Locked decision #42: `pl_extractor.py` is a separate tool from `workbook_scanner.py` (different data mode — values vs. formulas — and different cognitive role in the workflow).
- Total test count: 91 (58 existing + 33 new).

### Changed
- `tools/README.md`: Added P&L Value Extraction section with usage examples and output descriptions.
- Pipeline Tools version: v1.3.12 → v1.3.14.

## [1.3.13] — 2026-03-29

### Added — Gap Analysis Sprint (repo infrastructure + human-in-the-loop workflow)

Catalyst: Analyzed three external repos (shanraisshan/claude-code-best-practice, mk-knight23/AGENTS-COLLECTION, langchain-ai/langchain) against model-agent v1.3.12 to identify structural gaps. Filtered findings through the actual Acquirer Corp Dev deal workflow to separate high-ROI additions from framework-scale infrastructure that doesn't apply to a single-domain tool.

- **CLAUDE.md** (88 lines): Agent session primer. Tells an AI agent what the repo is, where things are, what conventions are locked, and what to never do. Designed to be the first file read in any session. Covers repo layout, entry points by role, session workflow, locked conventions (IB color standard, sign conventions, number formats, Excel discipline), anti-patterns, and dev instructions. Replaces the need to read the full README for agent orientation.
- **CONVENTIONS.md** (87 lines): Dual-use formatting quick-reference. Written so it can be handed to a BU Finance partner editing the model AND loaded as agent context. Covers color standard with "why it matters" explanation, number formats, negative conventions with right/wrong examples, sign convention table, unit rules, key structural rules (Control_Toggle, CHOOSE(), Dynamic_Time bridge, BU Impact), and "If You're Editing the Model" section with 6 guidelines. Sources from Model Spec Section A2 but restructured for scan-ability.
- **"Resuming on a Human-Modified Workbook"** section in both Phase 1 builder docs: 5-point pre-build integrity scan for when the Corp Dev Manager or a BU Finance partner has edited the model between agent sessions. Checks: (1) recalc + error count comparison, (2) color compliance spot-check, (3) sign convention verification, (4) CHOOSE() formula integrity, (5) cross-sheet reference structural check. Includes log template for handoff docs. Escalation protocol if scan reveals significant structural damage.
- **`.github/workflows/tests.yml`** (30 lines): CI workflow — runs pytest on push/PR to main, triggered only when `tools/` or `tests/` change. Python 3.11, installs from `tools/requirements.txt`.
- **`.pre-commit-config.yaml`** (17 lines): Lightweight quality gates for Claude Code sessions. Hooks: trailing whitespace, merge conflict markers, JSON validation, YAML validation, ruff lint + format (scoped to `tools/` and `tests/` only).
- Locked decisions #40 (CONVENTIONS.md as dual-use reference) and #41 (human-modified workbook scan as pre-build protocol, not a new tool). Registry now at 41 decisions.

### Changed
- Phase 1 SaaS Builder Instructions: Bumped to v1.2. "Resuming on a Human-Modified Workbook" section added between Mid-Tab Checkpoint Protocol and Step 1.
- Phase 1 Payments Builder Instructions: Bumped to v1.2. Same section added at same location.
- SKILL.md: Footer compatibility string updated (Phase 1 builders v1.1→v1.2). Locked decisions count updated (31→41). Companion docs table updated with human-modified workbook resume protocol descriptions.
- Phase Orchestration Reference: Footer version corrected (was v1.3, should be v1.4 per COMPATIBILITY).
- README: File table expanded with CLAUDE.md and CONVENTIONS.md. Phase 1 builder versions updated (v1.1→v1.2). v1.3.13 version history entry added.
- COMPATIBILITY: Bumped to v1.3.13. Phase 1 builders v1.1→v1.2. CLAUDE.md and CONVENTIONS.md added. Phase 3 Audit dependency note updated (Phase 1 builders ≥ v1.2 for human-modified workbook scan verification). Pipeline Tools version corrected (was v1.3.9, now v1.3.12). Locked Decisions Registry date updated.

### Not Changed (gap analysis items evaluated and deferred)
- Secret detection hook: Deferred unless Claude Code sessions begin touching real deal files in the same workspace as the repo.
- MCP configuration (`.mcp.json`): Deferred until Claude Code becomes a primary development environment rather than a push mechanism.
- Named agent orchestration, Command→Agent→Skill layering, agent memory directories, composition primitives, callback/event system, multi-platform AI configs, dev containers, dependabot, CODEOWNERS: Evaluated and rejected — these solve framework-scale or multi-contributor problems that don't apply to a single-domain internal tool. See gap analysis notes in session handoff.

## [1.3.12] — 2026-03-27

### Added — Mid-Tab Checkpoint Protocol & External Benchmark Requests (from OpenBB/Dexter gap analysis)
- **Mid-Tab Checkpoint Protocol** (phase1_saas_builder.md, phase1_payments_builder.md): New section after BUILD ORDER requiring intra-tab save/recalc/verify at columns 5 and 15 for any tab with 30+ monthly columns. SaaS version includes specific guidance on cohort waterfall cascade risk (multiplicative diagonal error propagation). Checkpoint log required in builder handoff output (new item #2). Phase 3 Level 2 Structural Audit updated to verify checkpoint logs exist.
- **External Benchmark Requests** (phase0_agent_instructions.md, risk_register_blank.md): New section in Phase 0 risk register output specifying market benchmarks the Corp Dev Manager should pull from CapIQ, PitchBook, Damodaran, or public filings before Phase 1 kickoff. Includes common benchmarks by deal type (Payments, SaaS, all deals), priority levels (Day One / Pre-Phase 1 / Pre-IC), and worked example format. Phase 0 agent instructions updated with population guidance and rationale.
- `templates/seller_pl_example.json`: Example input format for `cube_ingest.py --seller-pl`. 18-month sample with format metadata. Planner agents use this to know how to extract seller P&L data for cube reconciliation.
- CHANGELOG entries for v1.3.10, v1.3.11, v1.3.12 (were missing since v1.3.9).
- Locked decisions #32–39 covering v1.3.10 (tool pipeline contract, synthetic test data), v1.3.11 (reconciliation placement, vintage quality as diagnostic, red flags escalate not kill, red flag evaluation location), v1.3.12 (checkpoints as discipline not tool, benchmarks as output not integration). Registry now at 39 decisions.
- 1 new unit test: `test_deteriorating_deep_obs_detected` — validates deterioration detection with 24-month observation depth where right-censoring doesn't apply.

### Changed
- Phase 1 SaaS Builder: Bumped to v1.1. Mid-Tab Checkpoint Protocol section added. Step 4 gate: checkpoint checkbox added. Step 5 gate: clone-verification checkpoint added. Handoff output: checkpoint log added as item #2.
- Phase 1 Payments Builder: Bumped to v1.1. Mid-Tab Checkpoint Protocol section added. Step 3 gate: checkpoint checkbox added. Handoff output: checkpoint log added as item #2.
- Phase 0 Agent Instructions: Bumped to v1.2. External Benchmark Requests section added after Step 5 Risk Register with format, population guidance, priority definitions, and worked example.
- Phase 3 Audit Instructions: Bumped to v1.1. Level 2 Structural Audit: mid-tab checkpoint log verification check added to Architecture Checks.
- Planner Skill: Bumped to v1.9. Version string updated.
- Phase Orchestration Reference: Bumped to v1.4. Phase 0 returns expanded (7 items, benchmark requests added). Planner review protocol expanded (8 steps, benchmark coverage review added). Phase 0 gate expanded (benchmark checkpoint added). Phase 1 pre-dispatch checklist expanded (benchmark data, checkpoint reminder). Phase 1 dispatch inputs expanded (benchmark data, checkpoint reminder). Synergy_Forecast and Segment Cohort gate descriptions updated with checkpoint requirements.
- `templates/risk_register_blank.md`: External Benchmark Requests section added with table format, common benchmarks by deal type (Payments, SaaS, all deals).
- COMPATIBILITY: Version bumps for all modified docs. Dependency notes updated (Phase 1 builders now require Phase Orchestration ≥ v1.4; Phase 3 Audit now requires Phase 1 builders ≥ v1.1).
- README: `instructions/` version references updated. Version history expanded. `docs/` row removed from file table.

### Fixed
- `cube_output.py`: Concentration red flag trigger #4 replaced brittle substring matching (`"5%" in pct_str`) with exact key lookups (`pct_shares.get("top_5%")`). Contract comment added to `cube_concentration.py` documenting the key format dependency.
- `cube_retention.py`: `compute_vintage_quality()` now enforces right-censoring. Computes max observation depth per era, marks unreachable M-milestones as right-censored (`M{N}_censored: true`), overrides verdict to "indeterminate" when Recent-era M6 is censored. Prevents false "deteriorating" verdicts on shallow cubes. Existing test updated to assert "indeterminate" on shallow synthetic data.

### Removed
- `docs/knowledge_transfer.md` and `docs/README.md` — superseded by CHANGELOG (which now has complete entries for v1.3.0–v1.3.12). The knowledge transfer doc was a session-by-session build narrative useful during development but redundant for end users.

## [1.3.11] — 2026-03-27

### Added — Cube Analysis Workflow Pressure Test (three new sections + tool implementations)
- **Step 1h — Cube-to-P&L Reconciliation** (phase05_cube_instructions.md): Inserted after Step 1g. Sums cube revenue/GP by month, compares to seller model P&L, produces variance table. Four tolerance tiers: <2% clean, 2-5% document, 5-10% escalate, >10% stop. Common gap source checklist.
- **Cohort Vintage Quality Diagnostic** (phase05_cube_instructions.md): Inserted in Step 3 after NRR methodology variants. Splits cohorts into Early/Middle/Recent eras, compares M3/M6/M12 retention and initial ARPC per era. Trend assessment: stable (±5%), improving, deteriorating, indeterminate.
- **Early Red Flag Checkpoint** (phase05_cube_instructions.md): New section between Steps 4 and 5. Seven triggers with explicit thresholds (P&L gap >10%, NRR <70%, vintage M6 deterioration >10pp, top 5% >80% GP, LTV/CAC <1.0x, perpetuity LTV >10x empirical, ≥2 blocked steps). Escalation protocol — flags, does NOT auto-kill.
- `reconcile_to_pl()` in cube_ingest.py (+180 lines): Aggregates cube by period, matches to seller P&L, computes gap% per period, assigns threshold tier. New CLI arg `--seller-pl`. New gate: `pl_reconciliation_completed`.
- `compute_vintage_quality()` in cube_retention.py (+244 lines): Splits vintages into era thirds, computes per-era retention metrics, detects deterioration, fires M6 red flag if >10pp. Graceful degradation for missing activation columns or insufficient cohorts.
- `evaluate_red_flags()` in cube_output.py (+335 lines): Evaluates all 7 triggers from upstream reports. Updated `write_analysis_report()` with 10-section structure (was 9), conditional Section 2 (Red Flag Assessment), new Section 10 (Schema Mapping Appendix).
- 13 new unit tests across TestReconcileTopl (4), TestVintageQuality (4), TestRedFlags (5). Total: 57 tests (36 unit + 21 generalization), all passing.

### Changed
- Phase 0.5 Cube Instructions: Bumped to v1.2. 1,757 → 2,030 lines.
- Planner Skill: Version string updated to Cube Instructions v1.2.
- Phase Orchestration: Phase 0.5 returns list expanded, review protocol expanded (7→10 steps), gate checklist expanded (5→8), decision tree expanded with 3 new branches.
- Phase 3 Audit Instructions: Level 3 Calibration Validation: 3 new checks (reconciliation documented, vintage quality reflected, red flags acknowledged).
- COMPATIBILITY: Version references updated.
- README: Version references updated.

### Fixed
- `cube_output.py`: `ret.get("path")` referenced undefined variable `ret` in `write_analysis_report()`. Replaced with `retention_report.get("churn_method", {}).get("method")`.

## [1.3.10] — 2026-03-27

### Added — Phase 0.5 Tool Implementations (Steps 2–6) & Test Suite
- `tools/phase05/cube_segment.py` (552 lines) — Step 2: Segmentation Analysis. Per-segment ARPC distributions, revenue composition, product attach rates. Optional derived segmentation when no segment column exists. Outputs segment_report.json for Calibration Section 2.
- `tools/phase05/cube_retention.py` (951 lines) — Step 3: Retention & Churn Derivation. Three churn detection paths (last-observation, zero-activity, explicit flag), cohort survival curves, parametric retention fit (terminal + decay), SaaS MRR waterfall decomposition, between-months marginal retention, NRR methodology variants, multi-dimensional retention, cross-sell assessment. Outputs retention_report.json for Calibration Section 3.
- `tools/phase05/cube_unit_econ.py` (470 lines) — Step 4: Unit Economics. Per-segment GP per logo, monthly ARPC, GP margin, dual LTV (empirical + perpetuity with overstatement gap flag), CAC passthrough, LTV/CAC, payback months. Outputs unit_econ_report.json for Calibration Section 4.
- `tools/phase05/cube_concentration.py` (599 lines) — Step 5: Concentration & Risk Analysis. GP/revenue concentration at key percentiles (top 1%, 10%, 50%), segment mix trends, product-level concentration, whale overlap matrices. Outputs concentration_report.json for Calibration Section 5.
- `tools/phase05/cube_output.py` (931 lines) — Step 6: Output Assembly. Assumption validation pairs, Calibration tab (Excel via openpyxl), Cube Analysis Report (9-section markdown). Reads all upstream JSON reports. Validation pair evaluation with tolerance thresholds and aggressive flags.
- `tests/conftest.py` (262 lines) — 6 synthetic cube generators (SaaS monthly, Payments deposits, wide-format, minimal, large-scale, edge-case).
- `tests/test_unit.py` (313 lines) — 23 unit tests covering column classification, grain detection, churn derivation, parametric fit, segmentation, dual LTV, concentration, native type conversion.
- `tests/test_generalization.py` (280 lines) — 21 generalization tests verifying tools handle archetype-agnostic inputs (non-Rhino/Finish data shapes, mixed column types, missing fields).

### Changed
- `tools/phase05/cube_ingest.py`: Refactored column classification to output `classification_detail` field in profile JSON (used by cube_output.py Section 10 Schema Mapping Appendix).
- `tools/phase05/README.md`: Updated from roadmap to full documentation of all 6 tools.
- `tools/README.md`: Phase 0.5 section updated with all tools.
- `tools/requirements.txt`: numpy >= 1.20.0 confirmed.

## [1.3.9] — 2026-03-27

### Added — Receiving Session Protocol & Locked Decisions Registry (Prompts #6 and #7)
- **Locked Design Decisions Registry** (`planner_skill/references/locked_decisions.md`): New file — canonical list of 31 locked design decisions with provenance, categories (Model Architecture, Pipeline Architecture, per-session), update/unlock protocol. Referenced by SKILL.md §1 and §8, handoff templates, agent dispatch template. Consolidates decisions previously scattered across session handoffs.
- **Handoff Clarity Check** (handoff_templates.md, planner_handoff_blank.md): New `## FIRST ACTION — Handoff Clarity Check` in Planner-to-Planner template. Receiving Planner surfaces 3–5 items (ambiguities, missing context, contradictions, implicit knowledge) before starting work. Includes locked decisions cross-check. Corp Dev Manager reviews before work proceeds.
- **Two-sided feedback loop documentation**: Receiving-side quality bar added to handoff_templates.md. Explicit connection between producing-side red team (Prompt #1, session close) and receiving-side clarity check (Prompt #6, session open) as complementary quality mechanisms.

### Changed
- Planner Skill: Bumped to v1.7. §1 updated with receiving session protocol (Handoff Clarity Check), locked decisions standing instruction. §8 updated with `locked_decisions.md` in reference files table.
- Handoff Templates Reference: Bumped to v1.1. Planner-to-Planner template updated with FIRST ACTION — Handoff Clarity Check, locked decisions in KEY FILES guidance, receiving-side quality bar, Challenger/Challenging naming clarification.
- Agent Patterns Reference: Bumped to v1.1 (footer correction — content was updated in v1.3.8 but version wasn't bumped).
- `templates/planner_handoff_blank.md`: FIRST ACTION — Handoff Clarity Check section added. Locked Decisions Registry pre-populated in KEY FILES table.
- `templates/agent_dispatch_blank.md`: §6 Reference Documents updated with Planner guidance to curate relevant locked decisions into agent CRITICAL CONTEXT.
- COMPATIBILITY: Bumped to v1.3.9. Version corrections: Phase Orchestration v1.2→v1.3, Agent Patterns v1.0→v1.1, Handoff Templates v1.0→v1.1, Pipeline Tools v1.3.6→v1.3.9. Locked Decisions Registry added as new row.
- `docs/knowledge_transfer.md`: Doc 8 (Locked Decisions Registry) added. Process Framework section added covering v1.3.8–v1.3.9 improvements. What's Next updated from v1.3.6 to v1.3.9.
- `wiki/Home.md`: Recently updated note refreshed to v1.3.9.
- `wiki/Getting-Started.md`: Version reference updated to v1.3.9.

### Fixed
- COMPATIBILITY version mismatches: Phase Orchestration, Agent Patterns, Handoff Templates, and Pipeline Tools versions now match actual content state (were stale from v1.3.8 session).
- Challenger/Challenging naming: Clarified that "Challenger" is the role label (used in YOUR ROLE sections) and "Challenging" is the mode name (used in mode tables) — both are correct, convention documented.

## [1.3.8] — 2026-03-27

### Added — Pipeline Process Improvements (from adversarial/reflective prompt review)
- **Pre-Handoff Red Team Protocol** (SKILL.md §6, handoff templates, planner_handoff_blank): Mandatory self-assessment before every Planner handoff. Four questions per deliverable: pragmatism shortcuts, deal-specific assumptions, unhandled edge cases, implicit knowledge gaps. New `## RED TEAM SELF-ASSESSMENT` section in both handoff templates. Enforcement: SKILL instruction + template fields + quality guidance.
- **Context Budget Planning** (agent_patterns.md §7): Proactive session load estimation before dispatch. Dispatch payload baseline table (measured token counts per phase), work product cost estimates calibrated from Rhino/Crown, pre-dispatch budget check with 70%/85% decision thresholds, pre-planned split points by phase. Added to SKILL.md §5 as quick reference.
- **Analysis Availability Matrix** (phase05_cube_instructions.md, between Step 0 and Step 1): Graceful degradation framework for cubes that don't match Rhino/Finish data shapes. Four lookup tables: by grain type, by column availability, by scale, by temporal depth. Explicit ✅/⚠️/⛔ indicators per analysis step. Degradation protocol: document, flag for Phase 1, proceed with available steps, report to Planner. Added data shape awareness note to SKILL.md Phase 0.5 dispatch.
- **IC Simulation Agent** (phase_orchestration.md, SKILL.md, agent_patterns.md): Optional post-Phase 3 analytical stress test. New "Challenging" cognitive mode — tests persuasiveness, not mechanical correctness. Full prompt template, three-tier severity framework (DEAL-LEVEL / VALUATION-LEVEL / DILIGENCE-LEVEL), dispatch checklist, Planner review protocol. Added to mode definitions, naming scope table, and enforcement examples.
- **Comprehension Check / Drift Detection** (handoff_templates.md, agent_dispatch_blank.md, SKILL.md §5): `## FIRST ACTION — Comprehension Check` section in all agent handoff templates. Agents restate task/inputs/outputs/scope boundaries in two paragraphs before building. Corp Dev Manager confirms before work begins. Planner-side drift signal guidance in Field Guidance section. agent_dispatch_blank.md renumbered (now 10 sections).

### Changed
- Planner Skill: §5 updated (IC Simulation cognitive mode, comprehension check protocol, context budget planning quick reference), §6 restructured (red team protocol + handoff content subsections), Phase 0.5 dispatch updated (data shape awareness), Phase 3 section updated (IC Simulation dispatch option). Now 227 lines.
- Agent Patterns Reference: Challenging mode added to §3 mode table and enforcement examples, IC Simulation added to §1 naming scope table. New §7 Context Budget Planning. Now 345 lines.
- Phase Orchestration Reference: IC Simulation section added after Phase 3 gate. Now 539 lines.
- Handoff Templates Reference: Agent template updated (Challenger mode, FIRST ACTION section), Field Guidance updated (Challenger mode, drift signal guidance), Planner template updated (RED TEAM SELF-ASSESSMENT section), quality bar updated (red team mandatory). Now 355 lines.
- Phase 0.5 Cube Instructions: Analysis Availability Matrix inserted between Step 0 and Step 1. Now 1,728 lines.
- `templates/agent_dispatch_blank.md`: Comprehension Check added as §3, Challenger added to mode list, sections renumbered 1–10. Now 118 lines.
- `templates/planner_handoff_blank.md`: RED TEAM SELF-ASSESSMENT section added before NEXT ACTIONS. Now 160 lines.

## [1.3.7] — 2026-03-27

### Added
- `tools/shared/excel_reader.py` — Safe openpyxl wrapper and audit toolkit. DualWorkbook (formula + value views), IB color standard compliance checks, cross-tab reconciliation helpers, CHOOSE() formula discovery, labeled row extraction, sheet scanning with configurable limits. CLI modes: scan, errors, choose, colors. Consolidates patterns from Phase 0 tools and Phase 3 audit code.
- `tools/phase05/cube_ingest.py` — Phase 0.5 Steps 0–1: Cube Intake & Data Quality Assessment. File profiling, column auto-classification (10 analytical categories via keyword heuristics), grain detection (logo×month, wide-format, transaction-level, snapshot), type coercion with corruption tracking, SHA-256 fingerprint, row cleaning, missing value assessment, segment distribution with thin-segment flags, temporal coverage analysis, Rhino-pattern activity flag retroactive stamping detection, outlier scan (flagged, not removed). Outputs `cube_profile.json` + `schema.json`. Evaluates all Step 0 + Step 1 acceptance gates from the instruction doc.

### Changed
- `templates/risk_register_blank.md` — Populated with five-category framework (Revenue Methodology, Customer/Volume, Margin/Unit Economics, Rate/External, Internal Consistency), archetype-specific risk patterns from Rhino/Finish, Data Room Requests tracker, and Phase 0.5 Readiness Assessment section. No longer blank.
- `tools/shared/README.md` — excel_reader.py documented with CLI usage, importable functions, and design decisions
- `tools/phase05/README.md` — Updated from scaffold to full documentation of cube_ingest.py + planned tools roadmap (Steps 2–6)
- `tools/README.md` — Shared Utilities and Phase 0.5 sections updated
- `tools/requirements.txt` — Added pandas >= 1.5.0, numpy >= 1.20.0
- `templates/README.md` — Risk register description updated

### Validated (no changes needed)
- `tools/shared/recalc.py` — Reviewed against all Phase 0/0.5/1/3 instruction doc references. Confirmed complete for scope: LibreOffice headless recalc, all 8 Excel error types including #CIRC!, JSON output with status/total_errors/total_formulas/error_summary. The only gap is openpyxl-level circular reference dependency tracing (Phase 3 Level 1 notes this as an independent check beyond recalc.py) — candidate for excel_reader.py enhancement in a future session.

## [1.3.6] — 2026-03-27

### Added
- `instructions/phase3_audit_instructions.md` — Phase 3 Audit Instructions (v1.0). Two-tier audit architecture: Tier 1 Continuous Audit Library (7 modular check suites that run after every meaningful model change) and Tier 2 Terminal IC Audit (deep formula audit, structural stress testing, calibration validation, narrative audit). Features: per-suite independence (run full suite or targeted subset), pre-meeting and post-iteration audit protocols, remediation dispatch with scoped re-audit, Tier 1/Tier 2 report templates, openpyxl code patterns for font color checks / reconciliation / scenario cycling. Appendix A: 14 common audit findings from Rhino and Finish. Appendix B: trigger-to-suite dispatch guide.

### Changed
- README: `instructions/` row updated, Claude App upload list updated, Contributing paragraph updated, Mermaid diagram Phase 3 node updated, v1.3.6 in version history
- COMPATIBILITY: header bumped to v1.3.6, Phase 3 Audit Instructions moved from Planned to Current Versions, Planner Skill bumped to v1.5
- QUICKSTART: Step 7 (Phase 3) updated with two-tier architecture, upload list updated
- Planner Skill: Phase 3 section updated with two-tier dispatch guidance, Phase 3 added to Companion Documents table, description line updated, footer updated to v1.5
- Phase Orchestration: Phase 3 section updated to reference instruction doc and two-tier architecture
- Agent Patterns: Phase 3 Auditor dispatch package updated
- Wiki Home: Phase 3 link added, recently updated note refreshed
- Wiki Getting-Started: Phase 3 added to doc inventory, development status updated
- docs/knowledge_transfer: Doc 7 (Phase 3 Audit) section added, What's Next updated

## [1.3.5] — 2026-03-27

### Added
- `instructions/phase05_cube_instructions.md` — Phase 0.5 Cube Analysis Agent Instructions (v1.1). Dispatch-ready instruction doc for the conditional customer cube analysis phase. 6-step analysis order with per-step acceptance gates. Features: schema-agnostic column classification, wide-format cube support (SaaS billing exports), three retention derivation paths, SaaS MRR waterfall decomposition with GDR/NDR, between-months marginal retention, NRR methodology variants, multi-dimensional retention (12+ segment axes), dual LTV methodology with overstatement trap detection, plan/tier migration analysis, two-layer output architecture, scale patterns for 20K–5M+ row cubes. Appendix A: 8 failure modes from Rhino and Finish. Appendix D SaaS Extension expanded from Project Finish cube analysis (v1.1).

### Changed
- README: `instructions/` row updated, Claude App upload list updated, Contributing paragraph updated, v1.3.5 in version history
- COMPATIBILITY: header bumped to v1.3.5, Cube Agent Instructions moved from Planned to Current Versions, Planner Skill bumped to v1.4
- Planner Skill: Cube Agent Instructions added to Companion Documents table, Phase 0.5 dispatch updated with instruction doc reference, footer updated
- Wiki Getting-Started: doc inventory and development status updated
- Wiki Home: quick links updated
- docs/knowledge_transfer: What's Next section updated

## [1.3.4] — 2026-03-26

### Added
- `instructions/phase1_payments_builder.md` — Phase 1 Builder Instructions for Payments/Interchange and Deposits/Banking deals (v1.0). Second dispatch-ready builder doc. 9-step build order (Dynamic_Time through UE_Dashboard) with Synergy_Forecast monthly cross-sell engine, product-level revenue decomposition (card interchange, checking/treasury/savings interest), per-tab acceptance gates, and common failure modes from Projects Crown and Rhino.

### Changed
- README: `instructions/` row updated, Claude App upload list updated, Contributing paragraph updated, v1.3.4 in version history
- COMPATIBILITY: header bumped to v1.3.4, Payments Builder moved from Planned to Current Versions, Planner Skill bumped to v1.3
- Planner Skill: Payments Builder added to Companion Documents table, Phase 1 dispatch updated for Payments/Deposits deals, footer updated
- Wiki Getting-Started: doc inventory and development status updated
- docs/knowledge_transfer: What's Next section updated

## [1.3.3] — 2026-03-26

### Added
- `QUICKSTART.md` — "Your First Deal" operational guide. Step-by-step walkthrough for running a deal through the skill stack, aimed at the ~10 teammates with repo access.
- `templates/deal_retrospective_blank.md` — Post-deal feedback loop template. Captures spec effectiveness, assumption failures, IC challenges, agent operational issues, and recommended spec updates. Feeds the Lessons Learned appendix.

### Changed
- Created `instructions/` directory — all dispatch-ready agent instruction docs now live here
- Moved `phase0_agent_instructions.md` → `instructions/phase0_agent_instructions.md`
- Moved `phase1_saas_builder.md` → `instructions/phase1_saas_builder.md`
- Updated cross-references in: README, CHANGELOG, COMPATIBILITY, Planner SKILL, phase_orchestration, wiki/Home, wiki/Getting-Started, docs/knowledge_transfer, templates/agent_dispatch_blank
- Planner Skill bumped to v1.2 (path updates only)

## [1.3.2] — 2026-03-26

### Added
- `phase1_saas_builder.md` — Phase 1 Builder Instructions for SaaS/Subscription deals (v1.0). First dispatch-ready builder doc. 13-step build order with per-tab acceptance gates, openpyxl mechanical patterns, session splitting guidance, and common failure modes appendix.
- `tools/shared/recalc.py` — Standalone Excel formula recalculation script. Forces LibreOffice headless recalc, scans for formula errors, returns JSON report. Works in Claude computer-use environments and standard Linux/Mac.
- SaaS-specific build order table in `phase_orchestration.md` — parallel to the existing Payments/Deposits table, with 5-tab archetype engine sequence and 7 gate items

### Changed
- Model Spec: Tab numbering convention paragraph added to A1 (clarifies archetype engine tab numbering)
- `COMPATIBILITY.md`: Phase 1 SaaS Builder moved from Planned to Current Versions
- `tools/shared/README.md`: recalc.py documented with usage examples
- `tools/README.md`: Shared Utilities section updated
- Planner Skill: Phase 1 SaaS Builder added to Companion Documents table, dispatch reference added
- README: `phase1_saas_builder.md` added to file table, Mermaid diagram Phase 1 corrected (Dynamic_Time added), v1.3.2 in version history
- Wiki Getting-Started: Phase 1 SaaS Builder added to doc inventory, development status updated

## [1.3.1] — 2026-03-26

### Added
- `tools/` directory with Phase 0 analysis pipeline scripts (workbook_scanner, formula_mapper, archetype_extractor, run_pipeline)
- `tools/README.md` with usage instructions, dependencies, and known limitations
- `tools/requirements.txt` (openpyxl ≥ 3.1.0)
- `tools/phase05/` placeholder for future cube analysis tools

### Changed
- Phase 0 Agent Instructions bumped to v1.1:
  - SaaS/Subscription module expanded from 8 questions to 24 (matching Model Spec v1.3 framework)
  - Added Available Tools section referencing pipeline scripts
  - Added Phase 0.5 Readiness Assessment (Step 6) with structured output format
  - Appendix A expanded: 6 Finish lessons added alongside 9 Rhino lessons (now 15 total)
  - Deliverable count corrected to seven
- Model Spec A1 dependency chain diagram corrected: Dynamic_Time → Control_Toggle (was reversed)
- CHANGELOG version ordering fixed (descending, newest first)

### Fixed
- Pipeline scripts: configurable `--max-rows` / `--max-cols` scan limits (was hardcoded 5,000 × 500)
- Pipeline scripts: truncation warnings when tabs exceed scan limits
- Pipeline scripts: column letter conversion for columns > 26 (formula_mapper)
- Pipeline scripts: removed unused data_only workbook load (workbook_scanner)
- Pipeline scripts: import mechanism supports subdirectory layout (run_pipeline)
- Archetype extractor: added Payments/Deposits/Marketplace unit economics keywords
- Pipeline scripts: output to current working directory by default (was script directory)

## [1.3.0] — 2026-03-26

### Added
- SaaS/Subscription archetype module — full 24-question interrogation framework with recommended waterfall architecture (from Project Finish analysis)
- Calibration tab (Tab 8) — empirical reference layer bridging customer cube data to model assumptions
- BUC Output tab (Tab 9) — dedicated presentation tab for BU Impact
- Unit Economics Dashboard tab (Tab 10) — per-channel and per-segment unit economics consolidation
- Phase 0.5: Customer Cube Analysis — conditional workflow phase for deriving model parameters from raw customer data
- Cross-Sell Retention Uplift parameter — visible, scenario-toggleable retention uplift for cross-sell customers in Control_Toggle
- Six new Lessons Learned from Project Finish (items 7-12 in Appendix)

### Changed
- Model Spec version bumped to v1.3
- Acquirer Constant Layer expanded from 7 tabs to 10 (7 core + 3 supporting)
- Phase 1 build order updated to include Calibration, BUC_Output, and UE_Dashboard
- Phase 3 audit checklist expanded with Calibration validation
- SaaS/Subscription checklist replaced (was 6 questions, now 24-question framework)
- Template lineage updated to include Project Finish
- README, wiki, and planner skill updated to reflect all changes
- Company names scrubbed per confidentiality policy

## [1.2.0] — 2026-03-26

### Changed
- README "Contributing" section rewritten to reflect active archetype development and invite team input
- Wiki "Getting Started" updated with archetype development status table
- Discussion #3 reframed from passive vote to active request for prior models and team input
- Discussion #2 updated with note about archetype development work

## [1.1.0] — 2026-03-26

### Added
- Wiki: Getting Started, Glossary, How to Give Feedback pages
- `docs/` directory with knowledge transfer document
- `templates/` directory with blank Planner handoff, risk register, and agent dispatch templates
- `CHANGELOG.md`
- Discussions enabled and seeded with welcome, feedback, and archetype priority threads

### Changed
- README restructured for non-technical audience: added Mermaid workflow diagram, Key Concepts section, Start Here guidance
- Repo description and topics added

## [1.0.0] — 2026-03-25

### Added
- Model Specification v1 (`spec/model_spec_v1.md`) — reference architecture for all Acquirer Corp Dev acquisition models
- Phase 0 Agent Instructions (`phase0_agent_instructions.md`) — dispatch-ready seller model interrogation agent
- Planner Skill (`planner_skill/SKILL.md`) with reference documents for handoff templates, phase orchestration, and agent patterns
- Example Planner handoffs from Project Rhino (Planner 5 and Planner 7)
- README with setup instructions for Claude Code, Cursor, and Claude App

### Notes
- Payments/Interchange and Deposits/Banking archetype modules are well-developed from Project Rhino
- SaaS/Subscription, Lending/Credit, Marketplace/Platform, and Ad/Lead-Gen modules are starter checklists — will deepen with future deals
- Phase 1/2/3 standalone agent instruction docs are planned for extraction when patterns repeat across deals
