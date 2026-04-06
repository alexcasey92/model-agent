# Agent Management Patterns Reference
## Acquirer Corp Dev — Planner Skill

Proven patterns from a prior deal build, codified for reuse across all deals. The Planner reads this file when dispatching agents, splitting sub-agents, or managing the master package.

---

## 1. Agent Numbering Convention

### Rules

- Agents are numbered sequentially within a deal: Agent 1, Agent 2, Agent 3, ...
- Planners are numbered in their own sequence: Planner #1, Planner #2, ...
- Sub-agents use letter suffixes: Agent 9A, 9B, 9C
- Numbers never reset within a deal — Agent 10 follows Agent 9C, not Agent 1 again
- The agent registry in the Planner-to-Planner handoff tracks the full history

### Naming by Scope

Agents are execution-focused. Their numbering reflects dispatch order, not task type. But the Planner's handoff should always label the agent's scope clearly:

| Scope | Example | Handoff Title Format |
|-------|---------|---------------------|
| Model build (Phase 1) | Agent 3 | "Agent 3 Handoff: Synergy_Forecast Build" |
| Chart generation (Phase 2) | Agent 9 | "Agent 9 Handoff: Build 4 New Charts (0C4, 0C5, 0A5, P8)" |
| Chart revision | Agent 9A | "Agent 9A Handoff: Revise 3 Charts per User Feedback" |
| PPTX assembly | Agent 10 | "Agent 10 Handoff: Build PPTX Deck (v7, 18 Slides)" |
| Audit (Phase 3) | Agent 12 | "Agent 12 Handoff: Full Model Audit" |
| IC Simulation | Agent 13 | "Agent 13 Handoff: IC Challenge Simulation" |
| Targeted fix | Agent 14 | "Agent 14 Handoff: Fix Detailed_PL Row 47 Formula Error" |

---

## 2. Sub-Agent Splitting

### When to Split

Split an agent into sub-agents (A→B→C) when:

1. **Compute risk**: The task involves generating many files (e.g., 65+ PNGs at 500 DPI) and the agent may crash or degrade before finishing.
2. **Context risk**: The task requires reading large amounts of input AND producing large amounts of output in the same session, and the combined context may exceed limits.
3. **Mode transition**: The task has a natural break between a compute-heavy phase and a QA/packaging phase — splitting keeps each sub-agent focused.
4. **Scope creep during execution**: The Corp Dev Manager adds requirements mid-agent (e.g., "also do these 77 formatting fixes"). Rather than overloading the current agent, split the new work into a follow-on sub-agent.

### The 5A→5B Pattern (Proven)

From a prior deal: Agent 5A patched 14 data arrays + 5 historical arrays + 8 narrative blocks in generate_charts.py. Agent 5B ran the historical script + performed visual QA on all 65 PNGs.

**Why it works**: 5A was in precise-edit mode (targeted str_replace operations on a 1,358-line script). 5B was in visual-validation mode (generating PNGs, checking dimensions, verifying data labels). Different cognitive loads, different failure modes.

**Template for splitting:**

```
Agent [N]A — Computation
├── Heavy processing: builds, patches, generates
├── Delivers: modified scripts, intermediate files, partial output
├── Does NOT do: final QA, packaging, delivery
└── Handoff: documents exactly what was changed and where

Agent [N]B — QA & Packaging
├── Runs scripts that [N]A modified
├── Validates all output against gates
├── Packages deliverables for the Planner
└── Reports: pass/fail on each gate, any issues found
```

### The 9→9A→9B→9C Pattern (Scope Expansion)

From a prior deal: Agent 9 built 4 new charts. User feedback required revisions → Agent 9A revised 3 of those 4. Separate supplemental charts needed → Agent 9B built 2 more. Then a large batch of formatting fixes + 4 more new charts → Agent 9C.

**Why letter suffixes, not new numbers**: The work is all within the same scope domain (chart generation, Phase 2). Numbering them 9A–9C signals to the next Planner that these are related agents working on the chart package, not unrelated tasks.

**When to use a new number instead**: If the scope domain shifts. Agent 9C (charts) → Agent 10 (PPTX assembly) gets a new number because it's a different cognitive mode and different deliverable type.

---

## 3. Cognitive Mode Separation

### The Core Principle

Each agent session has ONE cognitive mode. The Planner enforces this by writing handoffs that set the mode explicitly in the YOUR ROLE section.

### Why This Matters

A prior deal build's most costly errors came from mode mixing. Builder agents in build mode trusted the seller model's assumptions (100% product attach, understated churn, flattering CAC) because they were optimized for construction, not interrogation. A builder's instinct is "how do I implement this?" — not "should I believe this?" That's why Phase 0 exists as a separate session with a separate agent in a separate mode.

### Mode Definitions

| Mode | Agent Type | Instinct | Red Flag if Violated |
|------|-----------|----------|---------------------|
| **Questioning** | Phase 0 Interrogator | "Do I believe this?" | Agent starts fixing seller model errors instead of documenting them |
| **Building** | Phase 1 Builder | "How do I implement this?" | Agent starts questioning assumptions that were already resolved in Phase 0 |
| **Charting** | Phase 2 Chart Builder | "Does this match the spec?" | Agent starts redesigning the chart layout instead of implementing the spec |
| **Assembling** | Phase 2 PPTX Builder | "Does this match the deck structure?" | Agent starts editing chart PNGs instead of placing them |
| **Auditing** | Phase 3 Auditor | "What's wrong here?" | Agent starts fixing errors instead of documenting them |
| **Challenging** | IC Simulation Agent | "Would IC approve this?" | Agent starts checking formulas instead of challenging the analytical narrative |
| **Coordinating** | Planner | "What's the next move?" | Planner starts writing formulas or generating charts |

### Enforcement in Handoffs

Every handoff's YOUR ROLE section must include:
1. The explicit cognitive mode label
2. What the agent DOES do (positive scope)
3. What the agent does NOT do (negative scope — the mode boundary)

Example from Phase 0:
> "Your cognitive mode is **read-only auditor**. You read, question, map, and catalog. You do NOT build Acquirer tabs, fix seller model errors, modify any spreadsheet, or construct formulas."

Example for a Builder:
> "Your cognitive mode is **builder**. You construct tabs, write formulas, and format cells per the Model Spec. You do NOT question assumptions that were resolved in Phase 0 — those decisions are documented in the Risk Register and are final."

Example for an IC Simulation Agent:
> "Your cognitive mode is **challenger**. You read the model outputs and deck narrative as a skeptical IC member. You find analytical vulnerabilities — assumption credibility gaps, narrative weaknesses, questions a hostile questioner would ask. You do NOT check formulas, audit formatting, validate reconciliation, or fix anything. Phase 3 already confirmed mechanical correctness. You are testing persuasiveness, not accuracy."

---

## 4. Master Package Version Control

### SHA256 Tracking Protocol

Every master package version is tracked by SHA256 hash. This ensures the Planner and agents are always working from the same baseline.

**When to compute SHA256:**
- After creating a new master package version
- Before dispatching any agent that receives the master package
- After merging agent output back into the master

**How to compute:**
```bash
sha256sum master_package_vN.zip
```

Record the hash in the Planner-to-Planner handoff under MASTER PACKAGE INVENTORY.

### Version Increment Rules

| Event | Action |
|-------|--------|
| Agent output merged into master | Increment version (v2 → v3) |
| New charts added to chart package | Increment version |
| Deck structure doc updated | Increment version of deck structure doc (v7 → v7.1) |
| Formatting fixes applied to existing files | Increment version |
| Scripts modified | Increment version |
| No file changes (review only) | No increment |

### Supersession Protocol

When a new version is created:
1. The new version becomes "current"
2. The prior version is marked "superseded by v[N+1]" in all future handoffs
3. Agent handoffs reference the current version only
4. The Planner-to-Planner handoff lists the current version and notes what changed

### Master Package Contents (Standard Structure)

```
master/
├── [codename]_agent_master/
│   ├── deck_structure_v[N].md
│   ├── SKILL.md                      ← Chart styling rules
│   ├── generate_charts.py            ← Primary chart script
│   ├── generate_charts_historical.py ← Historical chart script (if applicable)
│   ├── generate_[scope]_charts.py    ← Additional chart scripts as needed
│   ├── fonts/                        ← Required font files
│   ├── output_charts/                ← Main chart PNGs
│   └── output_charts_historical/     ← Historical chart PNGs (if applicable)
```

The master package is the single source of truth for all chart-related files. Agent packages are derived from the master (subset of files needed for the agent's task). Agent output is merged back into the master after validation.

### Merge Protocol

When merging agent output into the master:

1. **Validate first**: Run all applicable QA gates on the agent's output BEFORE merging.
2. **Overwrite modified files**: Copy agent's updated PNGs over existing PNGs in the master.
3. **Add new files**: Copy net-new files (new charts, new scripts) into the master.
4. **Add new scripts to master** (if the agent produced them): Include `generate_[scope]_charts.py` alongside existing scripts.
5. **Update inventory**: Recount total PNGs (main + historical). Update the Planner handoff.
6. **Compute SHA256**: Hash the new master zip.
7. **Increment version**: v[N] → v[N+1].

---

## 5. Context Monitoring & Graceful Handoff

### The Principle

A Planner session that produces one clean handoff is worth more than a session that produces three sloppy ones. Monitor your context/compute consumption and hand off before quality degrades.

### Warning Signals

Watch for these signs that you should write a handoff and end the session:

1. **Response latency increasing**: If you notice your processing is slowing, you're likely approaching context limits.
2. **Repetitive errors**: If you start making mistakes you wouldn't have made earlier in the session (wrong file paths, misremembered chart IDs), context is getting noisy.
3. **Large pending merge**: If you've dispatched multiple agents and are about to process a large batch of returned output, consider whether the merge + validation + next dispatch fits in remaining context.
4. **Session has been running long**: If you've dispatched 3+ agents, processed multiple returns, and built multiple handoff docs in one session, you've likely consumed significant context.

### Graceful Handoff Protocol

When you decide to hand off:

1. **Finish the current atomic task**: Don't hand off mid-validation or mid-merge. Complete the current discrete action.
2. **Write the Planner-to-Planner handoff**: Use the template from `references/handoff_templates.md`. Be exhaustive — the next Planner's quality depends entirely on your handoff.
3. **Package the current master**: If the master has been modified, zip it and deliver to the user.
4. **State explicitly**: "I'm approaching context limits. Here's the handoff for Planner #[N+1]. The next Planner should [first action]."

### What NOT to Do

- Do not "push through" with degraded quality. A sloppy merge or missed validation gate creates debt that costs the next Planner more than it saves.
- Do not hand off without writing the full Planner-to-Planner handoff. A verbal summary in chat is not a handoff.
- Do not leave an agent in-flight without documenting its expected output and what the next Planner should do when it returns.

---

## 6. Dispatch Package Construction

### What Goes in an Agent's Package

Agent packages are ZIP files containing everything the agent needs. They are derived from the master but trimmed to scope.

**For Chart Builder agents:**
- Chart scripts the agent will modify or run
- Spec docs (revision spec, chart addendum, handoff)
- Chart SKILL.md (styling rules)
- Fonts
- Reference PNGs (only if the agent needs to see existing charts for consistency)
- NOT: the full master of all PNGs (too large, not needed)

**For PPTX Assembler agents:**
- ALL chart PNGs (the assembler places every chart)
- Deck structure doc (current version)
- PPTX build handoff with exact coordinates, layout types, source lines
- Fonts
- NOT: chart scripts (the assembler doesn't generate charts)

**For Phase 1 Builder agents:**
- Model Spec (`spec/model_spec_v1.md`)
- Phase 0 deliverable (full output document)
- Seller model (Excel)
- Corp Dev Manager's resolved decisions
- NOT: chart files, deck structure, PPTX files

**For Phase 3 Auditor agents:**
- `instructions/phase3_audit_instructions.md` — primary instructions
- Completed model (Excel)
- Completed deck (PPTX), if narrative audit is in scope
- Model Spec (`spec/model_spec_v1.md`)
- Risk Register (current version)
- Calibration tab (if Phase 0.5 ran)
- Most recent Tier 1 audit report (if available)
- Audit scope directive from Planner: "Tier 1 full suite", "Tier 1 targeted [suites/tabs]", or "Tier 2 full"

### Package Size Management

Chart PNGs at 1875×975 px / 500 DPI are ~80–120KB each. A full 75-chart package is ~6–8MB. ZIP compression helps but the package is still large. Be mindful of upload limits when dispatching to agents.

If the package exceeds upload limits:
- Split chart PNGs into batches (e.g., main charts + historical charts as separate ZIPs)
- Or split the agent into sub-agents, each receiving a subset of charts

---

## 7. Context Budget Planning

### The Principle

Section 5 is reactive — monitor context and hand off gracefully when degrading. This section is proactive — estimate total session load **before dispatch** and pre-plan splits when the math doesn't fit.

Context window is working memory, not storage. Instruction docs loaded at the start are the cheapest tokens in the session — they're dense, high-signal, and they prevent the expensive remediation loops that actually blow context budgets. Never trim instructions to "save space." The expensive tokens are the agent's own work: openpyxl output, error traces, iterative formula writes, and file reads of 30–50 tab seller models.

### Dispatch Payload Baseline (~200K context window)

These are the standing instruction costs. They're fixed and non-negotiable — always load the full instruction set.

| Dispatch | Instructions | Model Spec | Handoff | Total | % of 200K |
|----------|-------------|-----------|---------|-------|-----------|
| Phase 0 | ~11K | — | ~1K | ~12K | 6% |
| Phase 0.5 | ~15K | ~14K | ~1K | ~30K | 15% |
| Phase 1 SaaS | ~8K | ~14K | ~1K | ~23K | 12% |
| Phase 1 Payments | ~8K | ~14K | ~1K | ~23K | 12% |
| Phase 3 Audit | ~8K | ~14K | ~1K | ~23K | 12% |

Instructions never exceed 15% of context. The remaining 85%+ is available for the agent's actual work.

### Work Product Cost Estimates

These are rough estimates based on prior deals experience. Actual costs vary by deal complexity.

| Activity | Estimated Tokens | Notes |
|----------|-----------------|-------|
| Reading a seller model tab (openpyxl scan) | 2–5K per tab | Varies with row/column count. 40-tab model = 80–200K for full read |
| Writing a single Acquirer tab (formulas + formatting) | 5–15K per tab | Includes iteration, error correction, validation |
| openpyxl error trace + fix cycle | 3–8K per cycle | Each formula error costs context on the read-diagnose-fix loop |
| Reading a cube file (CSV/Excel, profiling) | 5–20K | Depends on row count and column count |
| Phase 0 full interrogation (Tier 1 seller model) | 100–150K total | 40-tab read + risk register + structural mapping |
| Phase 1 full build (8–10 Acquirer tabs) | 120–170K total | Often needs A/B split |
| Phase 3 Tier 1 audit (single suite) | 15–30K | Focused check, few tabs read |
| Phase 3 Tier 2 full audit | 100–150K total | Reads every tab + stress testing |
| Chart generation (per chart PNG) | 1–2K per chart | Script modification + execution + validation |

### Pre-Dispatch Budget Check

Before dispatching any agent, the Planner estimates total context consumption:

```
Total = Instruction payload + Handoff doc + Estimated work product + Buffer (15%)
```

**Decision rules:**
- **Total < 70% of window** → Single agent, no split needed
- **Total 70–85%** → Single agent but flag as "monitor context, split if needed" in the handoff. Include a natural split point in the task list.
- **Total > 85%** → Pre-plan an A/B split. Define the split point in the handoff before dispatch. Agent A's deliverable becomes Agent B's input.

### Pre-Planned Split Points by Phase

When a split is needed, these are the natural break points:

| Phase | Split Point | Agent A Does | Agent B Does |
|-------|------------|-------------|-------------|
| Phase 0 | After Structural Mapping | Triage + Structural Mapping + Data Flow | Assumption Deep Dive + Risk Register |
| Phase 0.5 | After Step 3 (Retention) | Steps 0–3: Ingest + Segmentation + Retention | Steps 4–6: Unit Econ + Concentration + Output |
| Phase 1 | After Revenue Engine | Dynamic_Time → Control_Toggle → Revenue tabs | Integration_Costs → Detailed_PL → DCF → Dashboard |
| Phase 3 Tier 2 | After Level 2 | Tier 1 verify + Level 1 (formula) + Level 2 (structural) | Level 3 (calibration) + Level 4 (narrative) + report |

### What NOT to Do

- **Do not trim instructions to save context.** A 15K instruction payload that prevents one remediation loop (8K+ per cycle × multiple cycles) is a net context saver.
- **Do not load the model spec for Phase 0 agents.** Phase 0 instructions are self-contained by design. The model spec is only dispatched to Phase 0.5, Phase 1, and Phase 3 agents.
- **Do not have agents reference instruction sections by number instead of loading the full doc.** If the agent doesn't have the full instructions loaded, it will guess — and guessing costs more context on fixes than loading the doc upfront.
- **Do not estimate conservatively and then fail to split.** If the budget check says "borderline," pre-plan the split. An unnecessary split costs one extra handoff (~1K tokens). A context blowout mid-session costs the entire session's work.

---

*Agent Management Patterns Reference*
*Acquirer Corp Dev — Planner Skill v1.1*
