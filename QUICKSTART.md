# Your First Deal — Operational Quickstart
## Current Deployment: Corp Dev / M&A

This guide is for human operators setting up the repo for the first time. If you are an agent session, start from [CLAUDE.md](CLAUDE.md) instead.

This guide walks you through running the current M&A deployment of the system. The broader pattern is phase-separated agent work with explicit handoffs, human approval gates, and adversarial audit; this document covers the acquisition-modeling implementation. It assumes you've read [Getting Started](wiki/Getting-Started.md) and know what the system does. This is the how-to.

Key acronyms used throughout: VDR (Virtual Data Room), BUC (Business Unit Contribution), DCF (Discounted Cash Flow), WACC (Weighted Average Cost of Capital), PGR (Perpetuity Growth Rate). See [Glossary](wiki/Glossary.md) for the full list.

---

## Before You Start

**You need:**
- Access to this repo
- One of: Claude Code, Cursor, or Claude App (Enterprise)
- The seller model (Excel) from the advisor
- Basic deal context: target name, what they do, which Acquirer BU is the buyer, economic archetype(s)

**Time estimate for a full deal cycle:**
- Phase 0 (Interrogation): 1 session, ~1–2 hours of agent work + your review
- Phase 0.5 (Cube, if applicable): 1 session, ~2–4 hours + your review
- Phase 1 (Build): 2–4 sessions depending on complexity
- Phase 2 (Charts & Deck): 1–2 sessions
- Phase 3 (Audit): Tier 1 checks run throughout the deal (~15 min each); Tier 2 terminal audit is 1 session

Your review time between phases is the gating factor, not agent speed.

---

## Step 1: Set Up Your Environment

**Optional dry run before your first live deal:**

```bash
python3 tools/run_synthetic_validation.py
```

This validates the repo with the repo-owned synthetic deal pack, the Phase 0.5 seed eval fixtures, and the synthetic workflow demo. It is the safest way to confirm your local setup before attaching real deal materials.

If you want an attachable fake deal for Planner rehearsal, use the repo-owned pack in `examples/synthetic_deal/` and paste `examples/synthetic_deal/planner_kickoff_prompt.md` into the session.

### Claude App (claude.ai / Enterprise)

1. Create a new Project: **"[Codename] — M&A Model Build"**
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
3. The `examples/` directory contains a generic handoff example for reference. Do not upload deal-specific materials.

### Claude Code

Use your local checkout or clone the public repository URL for this project once it is hosted. Point your project to the repo root. The Planner will find everything it needs.

### Cursor

Clone the repo into your workspace. Add `planner_skill/SKILL.md` as project-level context — it references all other files.

---

## Step 2: Start a Planner Session

Open a new conversation in your project. The first message should give the Planner everything it needs for deal intake:

> I'm starting a new deal. Here are the parameters:
>
> - **Codename**: [your codename]
> - **Target**: [company name — will be scrubbed to codename in all outputs]
> - **What they do**: [1–2 sentences]
> - **Buyer BU**: [Business Unit name or Cross-BU]
> - **Seller's advisor**: [bank name]
> - **Economic archetype(s)**: [SaaS / Payments / Deposits / Lending / Marketplace / Ad-Lead-Gen — can be multiple]
> - **Cross-sell base**: [Acquirer product line — whichever installed base we'd sell into]
> - **Customer cube available?**: [Yes / No]
> - **Seller model attached**: [attach the Excel file]

The Planner will classify the input tier (1/2/3), confirm archetype classification, and prepare Phase 0 dispatch.

---

## Step 3: Run Phase 0 (Interrogation)

**What happens**: The Planner writes a dispatch package for a Phase 0 agent. You open a **separate conversation** (separate session = separate cognitive mode), paste the dispatch, and attach the seller model.

**Your job during Phase 0**: Let it run. The agent will produce a structural mapping, data flow diagram, assumption deep dive, and risk register.

**Your job after Phase 0**: Review the risk register carefully. This is where you catch seller model issues before anyone builds on top of them. Key things to look for:
- **Critical** findings — these could change the deal thesis or valuation
- **DATA GAP** items — these need data room requests before Phase 1
- Any disconnect between tabs the agent flagged (e.g., two tabs modeling churn differently without reconciling)

**Sign off**: Once you've reviewed, tell the Planner the risk register is approved. This gate is human — the agent cannot self-approve.

---

## Step 4: Run Phase 0.5 (Cube Analysis — If Applicable)

**Skip this step** if no customer-level data is available. The Planner will note this and proceed to Phase 1 with the Calibration tab marked "N/A."

**If you have a cube**: The Planner dispatches a cube analysis agent using `instructions/phase05_cube_instructions.md`. New session again. The agent analyzes the raw customer data and produces:
- Calibration tab (Excel) with empirical segment definitions, retention curves, unit economics, and concentration analysis
- Cube Analysis Report (markdown)

**Your job after Phase 0.5**: Review the Calibration output. Confirm segment definitions make business sense. Check retention curves against your deal intuition. Set the Cross-Sell Retention Uplift parameter (or set it to 0% if empirical data exists). If Phase 0.5 results contradict Phase 0 risk flags (e.g., Phase 0 flagged churn as high risk but the cube shows strong retention, or the cube reveals concentration issues not visible in the seller model), update the Risk Register accordingly before signing off.

---

## Step 5: Run Phase 1 (Build)

**What happens**: The builder agent constructs the Acquirer financial layer — the 10-tab architecture that wraps the seller model. For SaaS deals, this follows the 13-step build order in `instructions/phase1_saas_builder.md`. For Payments/Deposits deals, this follows the 9-step build order in `instructions/phase1_payments_builder.md`.

**Session management**: Phase 1 is the longest phase. For complex deals (SaaS with multiple segments), it may require 2–4 sessions. The Planner or the builder doc will specify natural split points. Each session picks up from a handoff doc — the agent reads it and continues from exactly where the last session left off.

**Your job during Phase 1**: Spot-check outputs at each session boundary. Key things to verify:
- Control_Toggle has all scenarios and the CHOOSE switch works
- Dynamic_Time CY→FY bridge looks right
- Revenue engine ties to Calibration tab assumptions (if Phase 0.5 ran)
- Integration_Costs sign convention is correct (stored positive, flipped on import to Detailed_PL)
- BUC_Output matches Detailed_PL
- DCF WACC and PGR sensitivity grid is populated
- Zero formula errors after recalc

**Sign off**: When Phase 1 is complete, the Planner runs validation gates. You review the finished model.

---

## Step 6: Run Phase 2 (Charts & Deck)

Phase 2 (charting and deck generation) sits outside this release for now. Treat it as an optional downstream workflow, not part of the canonical shipped path.

**When available**: Charting agents will generate PNG charts following the corporate style (1875x975px, 500 DPI, Inter fonts). A deck agent will assemble them into the IC PPTX.

---

## Step 7: Run Phase 3 (Audit)

**What happens**: An independent agent reviews the model (and deck, if available) in adversarial mode. Phase 3 uses a **two-tier architecture**:

- **Tier 1 — Continuous Audit Library**: 7 modular check suites (formula health, cross-tab reconciliation, scenario propagation, sign/unit compliance, color/format compliance, Dynamic_Time mapping, revenue chain integrity). These run after every meaningful model change, before every interim meeting, and after every remediation fix. You'll accumulate 5–15 Tier 1 reports over the life of a deal.
- **Tier 2 — Terminal IC Audit**: The comprehensive pre-IC review. Includes Tier 1 verification plus deep formula audit (correct source, not just a source), structural stress testing (2x assumption shock, row insertion fragility), calibration validation (model vs. empirical data), and narrative audit (deck matches model exactly).

**Your job during the deal**: Run Tier 1 checks before any interim BU finance meeting. This gives you confidence the model is accurate before presenting.

**Your job pre-IC**: The Planner dispatches a full Tier 2 audit. Review the audit findings. Critical/High findings must be remediated before IC.

See `instructions/phase3_audit_instructions.md` for the full methodology, check suites, report templates, and remediation protocol.

---

## Step 8: Post-Deal Retrospective

After IC submission (or when the deal concludes), fill out the deal retrospective template (`templates/deal_retrospective_blank.md`). This captures what worked, what didn't, and what should change in the spec. Feed any new lessons learned back into the repo through the retrospective or Discussions workflow.

---

## Common Questions

**"Can I skip phases?"**
Phase 0 is strongly recommended — it catches seller model issues before you build on top of them. Phase 0.5 is already conditional. Phase 3 Tier 1 checks should run continuously throughout the build — they're lightweight and catch cascading errors early. The Tier 2 terminal audit can be compressed for time-sensitive deals but you're accepting risk.

**"What if the deal spans multiple archetypes?"**
Common (e.g., a fintech with both Payments and Deposits revenue). The Planner handles this — it selects the relevant business type modules and the builder constructs archetype engine tabs for each.

**"What if the seller model is terrible?"**
That's what input tiers are for. A Tier 3 input (sparse data) means Phase 0 will be short and Phase 1 will require more human operator input on assumptions. The system adapts.

**"How do I give feedback on the system?"**
See [How to Give Feedback](wiki/How-to-Give-Feedback.md) for details. The fastest path: fill out the deal retrospective template after your deal, or post in the repo Discussions tab.

**"I'm getting errors / the agent is confused."**
Check that your local checkout is on the latest version of the repo and that the Planner has access to `SKILL.md` and references. If the problem persists, open an issue or Discussion with the conversation export.

**"Can I test the repo without real deal data first?"**
Yes. Run `python3 tools/run_synthetic_validation.py` from the repo root. That uses only repo-owned synthetic cubes, the seed eval manifest, and the synthetic workflow demo.

---

*Your First Deal — Operational Quickstart*
*Current Deployment: Corp Dev / M&A*
