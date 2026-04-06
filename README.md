# Acquirer Corp Dev — M&A Acquisition Model Skill Stack

> This repo contains the skill stack that powers AI-assisted M&A acquisition models at Acquirer Corp Dev. It codifies our deal workflow — from initial seller model interrogation through CEO-ready model and deck delivery — into structured instructions that AI agents follow.
>
> The system was built from lessons learned on real deal experience across multiple Acquirer BUs. It handles any economic archetype (SaaS, Payments, Deposits, Lending, Marketplace, Ad/Lead-Gen).
>
> **New here?** Read this README for repo orientation. Starting a live deal? Go to [QUICKSTART.md](QUICKSTART.md). Starting a new agent session? Read [CLAUDE.md](CLAUDE.md) before dispatching any phase docs.

## What's in this repo

| File | Purpose |
|------|---------|
| `CLAUDE.md` | Agent session primer. Read this first when starting a new AI session against this repo. Covers repo layout, locked conventions, session workflow, and anti-patterns. |
| `CONVENTIONS.md` | One-page model formatting reference. Dual-use: hand it to a BU Finance partner editing the model, or load it as agent context. Covers color standard, number formats, sign conventions, and editing guidelines. |
| `spec/model_spec_v1.md` | Reference architecture. Tab structure, formatting conventions, sign conventions, business type modules, Acquirer policy constants. The "what a finished model must contain" doc. |
| `QUICKSTART.md` | Your First Deal — step-by-step operational guide for running a deal through the skill stack. Start here if you have a deal in hand. |
| `instructions/` | Dispatch-ready instruction docs for sub-agents. Each doc is self-contained or paired with the Model Spec. Currently: Phase 0 Interrogation (v1.2), Phase 0.5 Cube Analysis (v1.2), Phase 1 SaaS Builder (v1.2), Phase 1 Payments/Deposits Builder (v1.2), Phase 3 Audit (v1.1). |
| `planner_skill/SKILL.md` | Master orchestration skill. The Planner agent reads this to run a deal end-to-end. |
| `planner_skill/references/` | Supporting reference files loaded on demand: handoff templates, phase orchestration details, agent management patterns, locked design decisions registry. |
| `examples/` | Generic handoff example plus a repo-owned synthetic deal pack for safe Planner workflow rehearsal. Do not upload deal-specific examples or real target materials as project knowledge. |
| `templates/` | Blank-fillable templates for Planner handoffs, risk registers, agent dispatch packages, and deal retrospectives. |
| `tools/` | Python analysis tools. Phase 0 pipeline (workbook scanner, formula mapper, archetype extractor, P&L value extractor), Phase 0.5 cube analysis pipeline (6 tools: ingest → segment → retention → unit economics → concentration → output assembly; **supported end-to-end for long-format monthly cubes only — wide-format and contract-level are detected but not analyzed**), shared utilities (recalc, excel_reader). See `tools/README.md`. |
| `tests/` | pytest test suite. Unit tests (regression) and generalization tests (holdout set with marketplace, lending, opaque, and minimal cubes). |

## Synthetic Validation

Want to test the repo without any deal data? Run the repo-owned synthetic validation workflow:

```bash
python3 tools/run_synthetic_validation.py
```

This runs four safe checks:
- `pytest` over the synthetic regression/generalization suite
- the repo-owned synthetic deal flow (`examples/synthetic_deal/`) through Phase 0 and Phase 0.5
- the Phase 0.5 eval harness against `tools/eval/fixtures/phase05_seed_manifest.json`
- the workflow demo build/preview path, which uses synthetic charts only

Outputs from the eval harness land in `eval_output/phase05_seed_validation/` by default. This is the recommended first-run workflow for teammates before they touch a live deal.

## Deal Workflow

```mermaid
flowchart TD
    A["New Deal Arrives<br/>(seller model + deal context)"] --> B["Planner Session<br/>(reads SKILL.md)"]
    B --> B1["Collect deal parameters"]
    B --> B2["Classify economic archetype(s)"]
    B --> B3["Identify cross-sell base"]
    B --> B4["Classify input tier"]
    B --> C

    C["Phase 0: Seller Model Interrogation<br/>Auditor Mode"]
    C --> C1["Structural mapping & data flow diagram"]
    C --> C2["Assumption deep dive"]
    C --> C3["Risk register"]
    C --> C05

    C05{"Phase 0.5: Customer Cube Analysis<br/>(conditional)"}
    C05 -->|"cube available"| C051["Segmentation & retention curves"]
    C05 -->|"cube available"| C052["Unit economics derivation"]
    C05 -->|"cube available"| C053["Calibration tab output"]
    C05 -->|"no cube"| D
    C053 --> D

    D["Phase 1: Acquirer Layer Build<br/>Builder Mode"]
    D --> D1["Dynamic_Time → Control_Toggle → Calibration → Revenue Engine"]
    D --> D2["→ Integration_Costs → Detailed_PL → BUC_Output"]
    D --> D3["→ DCF → UE_Dashboard"]
    D --> E

    E["Phase 2: Charting & IC Deck (planned)<br/>Chart/Deck Mode"]:::planned
    classDef planned stroke-dasharray: 5 5
    E --> E1["Chart PNGs (corporate style)"]
    E --> E2["PPTX assembly"]
    E --> F

    F["Phase 3: Audit & Delivery<br/>Adversarial Mode"]
    F --> F1["Tier 1: Continuous audit (runs every iteration)"]
    F --> F2["Tier 2: Terminal IC audit (formula / structural / calibration / narrative)"]
    F --> G["IC-Ready Model + Deck"]

    style A fill:#1a1a2e,color:#fff
    style G fill:#16213e,color:#fff
```

## Key Concepts

**Cognitive Mode Separation** — Each phase runs in a separate AI session with a dedicated mental frame. Phase 0 = auditor (questions everything), Phase 1 = builder (constructs the model), Phase 3 = adversarial (finds faults). Modes never mix in a single session. This prevents builder agents from trusting seller model assumptions instead of questioning them.

**Economic Archetypes** — Business type modules are organized by how the target makes money (SaaS, Payments, Deposits, Lending, Marketplace, Ad/Lead-Gen), not by Acquirer BU. A single target can span multiple archetypes. The Planner identifies which apply during deal intake.

**The 7/12 Bridge** — Acquirer's fiscal year runs Aug–Jul; seller models are typically calendar year. Every number must re-aggregate through a 5/12 + 7/12 bridge (5 months of CY_N + 7 months of CY_N+1 = FY_N+1). This is why Dynamic_Time exists and Synergy_Forecast must be monthly granularity.

**BU Impact** — Acquirer's primary M&A valuation metric. Pre-integration EBITDA adjusted for integration costs, net of GAAP-only deal costs (acct 80016). This is what IC evaluates — not GAAP NI, not standalone EBITDA.

## Business Type Coverage

The skill stack handles targets across all Acquirer business units and economic archetypes:

| Archetype | Depth | Lineage | Example Acquirer Fit |
|-----------|-------|---------|-------------------|
| SaaS / Subscription | Deep | Project Finish | [Core Product] ecosystem, Mailchimp, ProTax cloud |
| Payments / Interchange | Deep | Multiple deals | GoPayment, QBMoney, [Core Product] Payments |
| Deposits / Banking | Deep | Multiple deals | Credit Karma Money, QBMoney deposits |
| Lending / Credit | Starter | — | Credit Karma personal loans |
| Marketplace / Platform | Starter | — | QBCommerce, Credit Karma marketplace |
| Ad / Lead-Gen | Starter | — | Credit Karma offers, TurboTax attach |

A single target can span multiple archetypes. The Planner identifies which apply during deal intake.

## Setup by Tool

### Claude Code

Clone this repo locally. Reference the skill directory in your Claude Code configuration:

```bash
git clone https://github.example.com/alexcasey92/model-agent.git
```

Point your project to the repo root. The Planner agent will read `planner_skill/SKILL.md` on session start and load reference files as needed. Dispatch `instructions/phase0_agent_instructions.md` to Phase 0 agents (Phase 0 is self-contained — it does not need the Model Spec). Phase 1 builders need the Model Spec.

### Cursor

Clone the repo into your project workspace or a shared reference directory:

```bash
git clone https://github.example.com/alexcasey92/model-agent.git
```

Add the files as project-level context or Cursor rules. The Planner SKILL.md is the entry point — it references everything else.

### Claude App (claude.ai / Enterprise)

Use exactly one onboarding path per release:

**Option A — Zip artifact (recommended):**
Upload the packaged release zip (e.g., `model-agent-v1_3_22.zip`) as project knowledge. This is the canonical artifact and includes all files the agent needs.

**Option B — Individual files from repo clone:**
If you prefer granular control, upload the files listed below from your local clone. Do not mix Option A and Option B.

1. Create a new Project: **"Acquirer Corp Dev — M&A Skill Stack"**
2. Upload these files as Project Knowledge:
   - `spec/model_spec_v1.md`
   - `instructions/phase0_agent_instructions.md`
   - `instructions/phase05_cube_instructions.md`
   - `instructions/phase1_saas_builder.md`
   - `instructions/phase1_payments_builder.md`
   - `instructions/phase3_audit_instructions.md`
   - `planner_skill/SKILL.md`
   - `planner_skill/references/handoff_templates.md`
   - `planner_skill/references/phase_orchestration.md`
   - `planner_skill/references/agent_patterns.md`
   - `planner_skill/references/locked_decisions.md`
3. The `examples/` directory contains a generic handoff template demonstrating the Planner-to-Builder format. Do not upload deal-specific examples or real target materials as project knowledge.
4. Start a new conversation in the Project to initialize a Planner session.

**Keeping up to date**: When the repo is updated, re-upload the changed files to your Project knowledge. Check the repo for version bumps before starting a new deal.

## Contributing

The skill stack is a team asset — it gets stronger with every deal and every piece of input. Here's how to get involved:

**Point me to great models.** I'm actively building out the remaining archetype modules (Lending, Marketplace, Ad/Lead-Gen) by studying the best models we've already built across the team. If you worked on a deal with a strong model in any of these areas, I'd love to take a look — reach out directly or post in the repo Discussions tab on GHE.

**Share what you know.** Each archetype has its own modeling patterns — how you think about churn in SaaS is different from how you model take rates in Payments. If you have opinions on what the interrogation checklists or risk patterns should include for a particular business type, that's exactly the kind of input that makes these modules better.

**Flag what's missing.** As you review the docs, if something is unclear, incomplete, or doesn't match how we actually work, let me know. See [How to Give Feedback](wiki/How-to-Give-Feedback.md) for details.

The SaaS/Subscription, Payments/Interchange, and Deposits/Banking modules are deep — built from real deal experience. The remaining archetypes (Lending, Marketplace, Ad/Lead-Gen) are in active development. Lessons learned from every deal get folded into the Model Spec appendix. The Phase 1 SaaS Builder doc (`instructions/phase1_saas_builder.md`) and Payments/Deposits Builder doc (`instructions/phase1_payments_builder.md`) cover the two deepest archetype modules. The Phase 0.5 Cube Analysis doc (`instructions/phase05_cube_instructions.md`) covers empirical parameter derivation from raw customer data. The Phase 3 Audit doc (`instructions/phase3_audit_instructions.md`) covers continuous and terminal adversarial audit with a two-tier architecture. Phase 2 charting instructions are planned but not yet included in this release — treat Phase 2 as not yet canonical.

## Version History

The repo carries a single release version (e.g., v1.3.23). Individual documents have their own version numbers reflecting their last substantive edit — see the compatibility matrix in `COMPATIBILITY.md` for the current mapping.

For the full release-by-release history starting at v1.0, see `CHANGELOG.md`. The table below keeps only the recent release context most users need when orienting to the current repo.

| Version | Date | Changes |
|---------|------|---------|
| v1.3.23 | 2026-03-30 | Repo-owned synthetic deal pack added (`examples/synthetic_deal/`) with attachable seller workbook, customer cube, kickoff docs, and schema override; new `run_synthetic_deal_flow.py` covers Phase 0 + full Phase 0.5 dry run; `run_synthetic_validation.py` and CI now validate pytest + synthetic deal flow + seed eval + demo build; fixed Calibration validation-pair retention lookup for current `retention_curves` shape. 173 tests (2 skipped), 66 locked decisions. |
| v1.3.22 | 2026-03-29 | Unit economics basis cleanup (pooled active-logo monthly ARPU separates descriptive from computational fields), P&L reconciliation improvements (resolved aggregate revenue, union-of-periods detail, weighted gap as primary gate metric), error classification framework expanded from stub to full taxonomy, Phase 0.5 eval harness implemented with 6 synthetic seed cases, 8 new locked decisions (#59-66). 171 tests (2 skipped), 66 locked decisions. |
| v1.3.21 | 2026-03-29 | Cube math remediation round 2: canonical calendar month arithmetic (replaces `days/30.44`), cohort revenue retention with ratio-of-sums aggregation, existing-book revenue waterfall with correct NDR (excludes new-logo revenue), vintage quality rebuilt on canonical cohort eligibility logic, 7 new locked decisions (#52–58), 19 new oracle/regression tests. 151 tests (2 skipped), 58 locked decisions. |
| v1.3.20 | 2026-03-29 | Cube math remediation (Codex deep math review): KM right-censoring fix (per-MOB n_eligible denominator), `terminal_rate` → `asymptotic_survival` (diagnostic only), perpetuity LTV removed in favor of finite-horizon `ltv_36`/`ltv_60`/`ltv_empirical_observed`, multi-revenue three-tier denominator disambiguation, grain gating (`long_format_monthly` only end-to-end), oracle test suite (4 hand-worked finance tests), scope narrowing in docs. 132 tests (2 skipped), 51 locked decisions. |
| v1.3.19 | 2026-03-29 | GHE readiness remediation: removed deal-specific examples (confidential data), unified onboarding paths (zip vs clone), marked Phase 2 as planned, expanded release lint (README counts, .pytest_cache check), Phase 0 dispatch correction, glossary early-surfacing. 118 tests (2 skipped), 46 locked decisions. |
