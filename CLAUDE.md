# CLAUDE.md — Agent Session Primer

> Read this first. It tells you what this repo is, where things live, what conventions are locked, and how sessions work.

## What This Is

A domain-specific M&A skill stack for Acquirer Corp Dev. It codifies the deal workflow — seller model interrogation through CEO-ready model and deck — into structured instruction docs, Python tools, and reference files that AI agents follow across separate sessions.

This is **not** a framework, not a library, not an open-source project. It's an internal tool for one team. The primary user is Alex Casey (Manager, Corp Dev) who orchestrates agents through this system. Key acronyms: VDR, BU Impact, DCF, WACC, PGR — see `wiki/Glossary.md` for definitions.

## Repo Layout

```
instructions/          ← Dispatch-ready docs for sub-agents (Phase 0, 0.5, 1 SaaS, 1 Payments, 3 Audit)
planner_skill/         ← Master orchestration skill (SKILL.md) + references/
  references/          ← locked_decisions.md, phase_orchestration.md, agent_patterns.md, handoff_templates.md
spec/                  ← model_spec_v1.md — the canonical reference architecture
tools/                 ← Python pipeline tools (phase0/, phase05/, shared/)
tests/                 ← pytest suite (unit + generalization)
templates/             ← Blank-fillable handoff, risk register, dispatch, retrospective templates
examples/              ← Generic handoff example (Planner-to-Builder format)
wiki/                  ← Getting Started, Glossary, How-to-Give-Feedback
```

**Entry points by role:**
- **Planner agent** → `planner_skill/SKILL.md` (loads references on demand)
- **Phase 0 agent** → `instructions/phase0_agent_instructions.md` (self-contained — does not need Model Spec)
- **Phase 0.5 agent** → `instructions/phase05_cube_instructions.md`
- **Phase 1 builder** → `instructions/phase1_saas_builder.md` or `phase1_payments_builder.md` + `spec/model_spec_v1.md`
- **Phase 3 auditor** → `instructions/phase3_audit_instructions.md` + `spec/model_spec_v1.md`
- **Development/repo work** → This file, `CHANGELOG.md`, `COMPATIBILITY.md`

## Session Workflow

This file is the canonical onboarding doc for agent sessions. Human operators should start from [README.md](README.md).

The canonical artifact is the **zip file** (`model-agent-v1_3_22.zip`). Claude.ai sessions start by uploading the zip. Claude Code handles GitHub Enterprise pushes. They must stay in sync — if they diverge, the most recently tested zip is authoritative.

**Typical deal flow:** NDA signed → VDR files downloaded → seller model uploaded to agent → Phase 0 → Phase 0.5 (conditional) → Phase 1 → Phase 2 (planned — instructions not yet shipped) → Phase 3 → CEO approval. For safe process rehearsal, use the repo-owned synthetic pack in `examples/synthetic_deal/`.

**Each phase runs in a separate session with a separate cognitive mode.** Phase 0 = auditor, Phase 1 = builder, Phase 3 = adversarial. Modes never mix. Handoff docs carry context between sessions.

**Human-in-the-loop is mandatory.** The Corp Dev Manager reviews and approves every phase gate. Agents cannot self-approve. The Corp Dev Manager may take the Excel offline, edit it manually (adjust assumptions, add rows, restructure), and re-upload the modified file for the agent to continue. This is expected workflow, not an edge case.

## Locked Conventions (Do Not Override)

These are enforced across all instruction docs and the Model Spec. See `locked_decisions.md` for the full registry (66 decisions with provenance).

**IB color standard:**
- Blue `#0000FF` = hardcoded inputs
- Black `#000000` = same-sheet formulas
- Green `#008000` = cross-sheet links
- Yellow fill = key assumptions

**Sign convention:** Integration_Costs stores positive absolutes; EVP_PL/Detailed_PL imports with sign-flip. Parentheses for negatives, never minus signs.

**Number formats:** `0.0%` for percentages, `0.0x` for multiples, `#,##0` with parens for negatives, `"-"` for zeros. Units in headers (e.g., "Revenue ($M)").

**Excel discipline:**
- openpyxl for formulas/formatting; `data_only=True` for reading values only — NEVER save in data_only mode
- Run `recalc.py` after every meaningful change
- Zero formula errors is a hard gate

**Model architecture:** Control_Toggle → Synergy_Waterfall/Forecast → Integration_Costs → EVP_PL/Detailed_PL → DCF. Dynamic_Time maps FY/CY periods (Acquirer FY = Aug–Jul; 5/12 + 7/12 bridge). All assumptions centralized in Control_Toggle; downstream tabs pull via cross-sheet refs. Never hardcode values that should be formula-linked.

**BU Impact** is the primary valuation metric — Pre-Integration EBITDA adjusted for integration costs, net of GAAP-only deal costs (acct 80016). Not GAAP NI, not standalone EBITDA.

**The Corp Dev Manager IS the data layer.** The agent specifies what benchmarks to pull and why. The human pulls from CapIQ/PitchBook/Damodaran. No API integration for market data. (Locked Decision #39.)

## What Not to Do

- Don't build data pipelines or API integrations for market data
- Don't mix cognitive modes (never build and audit in the same session)
- Don't approve phase gates without human sign-off
- Don't save openpyxl workbooks opened in data_only mode
- Don't use minus signs for negatives (use parentheses)
- Don't hardcode values that should be formula-linked to Control_Toggle
- Don't change key formats in `cube_concentration.py` or `cube_output.py` without updating the cross-file contract (see Locked Decision #37)

## Version Info

Current version: **v1.3.23** (2026-03-30). 173 passed, 2 skipped (optional engines). 66 locked decisions. See `CHANGELOG.md` for full history and `COMPATIBILITY.md` for the document dependency matrix.

## If You're Developing the Repo Itself

- Synthetic dry run: `python tools/run_synthetic_validation.py`
- Tests: `cd tools && python -m pytest ../tests/ -v`
- Phase 0.5 eval only: `python tools/eval/run_phase05_eval.py --manifest tools/eval/fixtures/phase05_seed_manifest.json --output-dir ../eval_output`
- All changes must pass the full test suite before creating a new zip
- Version bumps touch: COMPATIBILITY.md (header + footer), README.md version table, SKILL.md compatibility string + decision count, phase_orchestration.md footer, CHANGELOG.md, wiki/Home.md (version + test count + decision count), wiki/Getting-Started.md (version string)
- **Wiki links:** `wiki/*.md` files use `../blob/master/` relative paths. These resolve on GitHub Enterprise but NOT in zip-uploaded Claude.ai sessions. This is expected — wiki is a GHE-native feature. In zip sessions, navigate files by path instead.
- New locked decisions append to `locked_decisions.md` with sequential numbering, provenance, and date
- The CHANGELOG reconstructs session work — each entry should capture what changed, why, and what was tested
