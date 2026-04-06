# Getting Started

## What This Is

`model-agent` is a phase-based agent system for high-stakes spreadsheet-centric workflows. The current deployment is acquisition modeling for Corp Dev, but the broader contribution is the reliability architecture: separate questioning, building, and auditing into distinct phases with explicit handoffs and human approval gates. It was built and validated across multiple real deal engagements spanning different archetypes (payments/deposits, SaaS) and codifies that methodology into a repeatable, AI-assisted workflow.

## How It Works (Plain English)

When a new deal arrives, a **Planner agent** coordinates the entire process. Think of it as a project manager that reads from a detailed playbook.

**Phase 0 — Interrogation.** The Planner dispatches a separate agent to interrogate the seller model before anyone builds anything. This is like having a second pair of eyes review every assumption, every formula dependency, and every growth rate in the seller's projections. The agent produces a risk register — a ranked list of every concern, from critical thesis-level issues down to minor data gaps. You review it and sign off before moving forward.

**Phase 0.5 — Cube Analysis (when available).** If the deal team has access to raw customer data, a separate agent analyzes it to derive empirical retention curves, unit economics, and segment breakpoints. These feed into the model as the Calibration tab — so every key assumption has a data-backed benchmark. This phase is conditional and skipped when no customer-level data is available.

**Phase 1 — Build.** A builder agent constructs the Acquirer financial layer: the 10-tab architecture (7 core + 3 supporting) that wraps whatever seller model the advisors provided. This includes the Calibration reference layer, synergy or cohort-based revenue forecasting, integration costs, the combined P&L, BUC Output, a DCF, and the Unit Economics Dashboard. Everything maps through the configured fiscal year bridge automatically.

**Phase 2 — Charts & Deck (outside the current release).** The target workflow is still clear: separate agents generate chart PNGs following the corporate style, then assemble them into the IC deck with narratives and formatting. The instructions for that stage are not part of the shipped release yet.

**Phase 3 — Audit.** An independent agent reviews the finished model and deck in adversarial mode — actively looking for formula errors, structural issues, and narrative inconsistencies. Phase 3 uses a two-tier architecture: a Continuous Audit Library (7 modular check suites) that runs after every meaningful model change throughout the deal lifecycle, and a Terminal IC Audit that adds deep structural stress testing, calibration validation, and narrative review before the model is marked IC-ready.

Each phase runs in a separate AI session so the agent is in the right mindset. The interrogation agent questions everything. The builder agent builds. The auditor looks for problems. They never mix — this is what prevents the class of errors where a builder trusts a seller model assumption instead of questioning it.

## What's in the Repo

| Document | What It Is |
|----------|-----------|
| [`CLAUDE.md`](../blob/main/CLAUDE.md) | Agent session primer. Read this first when starting a new AI session. Covers repo layout, locked conventions, session workflow, and anti-patterns. |
| [`CONVENTIONS.md`](../blob/main/CONVENTIONS.md) | One-page formatting reference. Hand it to a BU Finance partner editing the model, or load it as agent context. Covers color standard, number formats, sign conventions, and editing guidelines. |
| [`spec/model_spec_v1.md`](../blob/main/spec/model_spec_v1.md) | The reference architecture. Defines what a finished model must contain — tab structure, formatting, sign conventions, business type modules, and configurable policy parameters. |
| [`instructions/phase0_agent_instructions.md`](../blob/main/instructions/phase0_agent_instructions.md) | Instructions for the Phase 0 seller model interrogation agent. Self-contained — the agent reads this and knows how to interrogate any seller model. |
| [`instructions/phase05_cube_instructions.md`](../blob/main/instructions/phase05_cube_instructions.md) | Instructions for the Phase 0.5 cube analysis agent. Schema-agnostic workflow for deriving empirical parameters from raw customer data. Dispatch alongside the Model Spec. |
| [`instructions/phase1_saas_builder.md`](../blob/main/instructions/phase1_saas_builder.md) | Instructions for the Phase 1 builder agent on SaaS/Subscription deals. 13-step build order from Dynamic_Time through UE_Dashboard with per-tab acceptance gates. |
| [`instructions/phase1_payments_builder.md`](../blob/main/instructions/phase1_payments_builder.md) | Instructions for the Phase 1 builder agent on Payments/Deposits deals. 9-step build order with Synergy_Forecast monthly cross-sell engine and product-level revenue decomposition. |
| [`instructions/phase3_audit_instructions.md`](../blob/main/instructions/phase3_audit_instructions.md) | Instructions for the Phase 3 audit agent. Two-tier architecture: Tier 1 Continuous Audit Library (7 modular check suites) for every iteration, Tier 2 Terminal IC Audit (deep formula, structural, calibration, narrative) for pre-IC review. |
| [`planner_skill/SKILL.md`](../blob/main/planner_skill/SKILL.md) | The master orchestration skill. The Planner agent reads this to coordinate the entire deal lifecycle. |
| [`examples/`](../tree/main/examples) | The examples/ directory contains a generic Planner-to-Builder handoff template plus a repo-owned synthetic deal pack (`examples/synthetic_deal/`) for safe end-to-end workflow rehearsal. |
| [`templates/`](../tree/main/templates) | Blank-fillable templates for Planner handoffs, risk registers, and agent dispatch packages. |

## How to Use It

There are three ways to set up the system, depending on which AI tool you use:

- **Claude Code**: Clone the repo, point your project to the repo root. The Planner reads `SKILL.md` on session start.
- **Cursor**: Clone into your workspace, add files as project-level context. `SKILL.md` is the entry point.
- **Claude App (Enterprise)**: Upload the core files as Project Knowledge, then start a Planner session.

See the [Setup By Tool](../blob/main/README.md#setup-by-tool) section in the README for detailed instructions, then follow the [Your First Deal (QUICKSTART)](../blob/main/QUICKSTART.md) guide to run your first deal end-to-end.

## Current Coverage & What's Coming

The current release (v1.3.23) has deep coverage for three economic archetypes, with the remaining three in active development:

| Archetype | Status | Lineage |
|-----------|--------|---------|
| SaaS / Subscription | Deep | Prior SaaS deal |
| Payments / Interchange | Deep | Multiple real deal engagements |
| Deposits / Banking | Deep | Multiple real deal engagements |
| Lending / Credit | In development — studying existing team models | — |
| Marketplace / Platform | In development — studying existing team models | — |
| Ad / Lead-Gen | In development — studying existing team models | — |

**Calibration & Phase 0.5** (v1.3): The Calibration tab and Phase 0.5 (Customer Cube Analysis) allow the model to derive empirical retention curves, unit economics, and segment breakpoints from raw customer data — so every key assumption has a data-backed benchmark.

**How you can help:** If you've worked on a deal in any of the "in development" categories and the model was strong, share the pattern in the repo Discussions tab. The fastest way to build out these modules is to learn from strong real-world examples.

**Dispatch-ready instruction docs** now cover Phase 0 interrogation, Phase 0.5 cube analysis, Phase 1 SaaS builds, Phase 1 Payments/Deposits builds, and Phase 3 audit — all in the `instructions/` directory. Phase 2 charting remains outside the current release.
