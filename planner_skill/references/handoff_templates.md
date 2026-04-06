# Handoff Templates Reference
## Acquirer Corp Dev — Planner Skill

This file contains the two core handoff templates: the Agent Handoff (dispatched to sub-agents) and the Planner-to-Planner Handoff (session continuity). Both templates are extracted from proven patterns in a prior deal build (Planner #5 and Planner #7 handoffs).

---

## Section 1: Agent Handoff Template

Every agent you dispatch receives a handoff doc with these eight sections. No section is optional. The handoff is the agent's entire context — if it's not in the handoff, the agent doesn't know it.

### Template

```markdown
# [Codename] — Agent [#] Handoff: [Task Title]
## Acquirer Corp Dev — [BU or "Cross-BU"] M&A

---

## YOUR ROLE

You are Agent [#] in a multi-agent pipeline for [Codename]. Your cognitive mode is **[Builder / Auditor / Chart Builder / PPTX Assembler / Interrogator / Challenger]**.

[2–3 sentence deal context: what the target does, what phase the deal is in, what this agent's work contributes to.]

The user (Alex) is a Corp Dev Manager at [AcquirerCo]. Expects IB-tier quality, direct communication, no fluff. Uses separate Claude conversations as agents — you receive this handoff, execute, and deliver output for the next agent.

---

## FIRST ACTION — Comprehension Check

Before writing any code, building any output, or starting any analysis, restate your understanding in two paragraphs:

1. **What you've been asked to do**: Your task(s), inputs, and expected outputs. State the specific deliverable(s) and their format.
2. **What you will NOT do**: The boundary of your scope — what is explicitly outside your cognitive mode, what assumptions you will not revisit, what files you will not modify.

Wait for the Corp Dev Manager to confirm before proceeding. If your restatement is wrong, the fix costs two paragraphs. If you build on a misunderstanding, the fix costs the entire session.

---

## WHAT JUST HAPPENED

[Summary of prior agent's work. Be specific:]
- What was built or delivered
- What issues were found
- What's been validated vs. what's still open
- Current state of the master package (version, file count)

[If this is the first agent in a phase, summarize the phase gate that was just passed instead.]

---

## WHAT YOU NEED TO DO

### Task 1: [Task Name]

[Explicit description of what to build/do.]

**Validation gates:**
- V1: [Specific checkable criterion with expected value]
- V2: [Another specific criterion]
- V3: [...]

### Task 2: [Task Name]

[...]

**Validation gates:**
- V1: [...]

[Continue for each task. Every task has at least one validation gate.]

---

## KEY FILES & LOCATIONS

| File | Path | Description | Status |
|------|------|-------------|--------|
| [filename] | [exact path] | [what it is] | Current / Outdated / Superseded by [version] |
| [...] | [...] | [...] | [...] |

[Include every file the agent needs to read, modify, or reference. Be explicit about which files are current vs. outdated.]

---

## CRITICAL CONTEXT

[Deal-specific information that affects this agent's work. Examples:]

- Formatting exceptions (e.g., "S2B source line differs from rest of deck")
- Data source notes (e.g., "S2B charts use Product_Attach tab, not GS model")
- IC feedback to incorporate (e.g., "S3 title rewritten per Corp Dev Manager")
- Conventions that differ from defaults (e.g., "S2B uses 3 periods, not 9")
- Color/label conventions (e.g., "Blue = estimates series, Grey = actuals series")

[This section prevents the agent from making assumptions. If there's a gotcha, put it here.]

---

## OPEN ITEMS

[Deferred work — not this agent's problem, but tracked for future planners.]

1. [Item]: [Brief description. Why deferred. What would unblock it.]
2. [...]

---

## WORKFLOW

[What happens after this agent finishes.]

```
Agent [#] completes → delivers [output description]
    │
    ▼
Planner validates against gates
    │
    ▼
[Merge into master / Dispatch Agent [#+1] / Deliver to Corp Dev Manager]
```
```

### Field Guidance

**YOUR ROLE — Cognitive mode matters.** State it explicitly because it sets the agent's mental frame for the entire session. The template uses role labels (Builder, Auditor, Challenger); the mode table in `agent_patterns.md` uses mode names (Building, Auditing, Challenging). Either form is correct — the important thing is that the agent understands its cognitive orientation:
- **Builder**: Constructing tabs, formulas, code, charts, slides. Trusts inputs, follows specs, produces output.
- **Auditor**: Reading, questioning, validating. Does NOT modify files. Produces a written assessment.
- **Chart Builder**: Generating PNGs from data. Follows SKILL.md styling rules. Produces image files.
- **PPTX Assembler**: Placing charts on slides, setting text, formatting. Produces a .pptx file.
- **Interrogator**: Phase 0 mode. Read-only skeptic. Produces risk register and data flow diagram.
- **Challenger**: IC Simulation mode. Tests analytical persuasiveness, not mechanical correctness. Produces IC Challenge Brief.

**FIRST ACTION — Comprehension check catches drift early.** The agent restates its understanding before building. When the Corp Dev Manager reads the echo-back, watch for these common drift signals:
- Agent includes tasks not in the handoff (scope creep)
- Agent omits tasks that are in the handoff (missed requirements)
- Agent describes outputs in a different format than specified (misunderstood deliverable)
- Agent's "will NOT do" section includes things it actually should do, or excludes things it shouldn't touch (mode boundary confusion)
- Agent assumes inputs it wasn't given (phantom context from prior training, not from the handoff)

If any of these appear, correct before authorizing work. The comprehension check is the cheapest point in the pipeline to catch misinterpretation.

**WHAT YOU NEED TO DO — Validation gates are mandatory.** Every task needs at least one gate with a specific expected value. Bad gate: "Chart looks correct." Good gate: "Chart 14 negatives display as ($XX) not $(XX)." Good gate: "CY25 total = 3,151." Good gate: "All 75 PNGs are exactly 1875×975 px."

**KEY FILES — Be exhaustive.** Include fonts, SKILL.md references, data files, scripts, master packages. If the agent needs it, list it. Mark outdated files explicitly so the agent doesn't use stale input.

**CRITICAL CONTEXT — This is where deals diverge.** Two agents building charts for different deals will use the same SKILL.md and the same charting conventions, but the critical context (source lines, period counts, title rewrites, formatting exceptions) is what makes each deal's output correct.

### Example: Chart Builder Handoff (from a prior deal)

Key patterns to replicate from the prior deal Agent 9C handoff:

- 77 formatting fixes mapped to exact chart filenames and fix types
- 4 new S2B charts with 8 specific validation gates (V1–V8) including expected values, visual behaviors, and pixel dimensions
- Three scripts to modify listed with exact paths and descriptions
- S2B source line specified as different from rest of deck
- Period convention specified (3 periods vs. 9) for the new charts
- Negative formatting convention reiterated: `($XX)` not `$(XX)`
- Label color = series color mapping: Blue (#236CFF) = estimates, Grey (#6B6C72) = actuals

### Example: PPTX Builder Handoff (from a prior deal)

Key patterns to replicate from the prior deal Agent 10 handoff:

- Complete chart inventory (75 PNGs) with exact filenames and slide placements
- Deck structure doc referenced with version number
- Two layout types defined with exact coordinates in inches
- Slide-by-slide chart placement map (TL/TR/BL/BR positions)
- Narrative text for Type A slides with word counts
- Source lines per slide (noting which slides differ)
- Fonts included in package with exact weight names

---

## Section 2: Planner-to-Planner Handoff Template

When your session ends, write this handoff so the next Planner picks up seamlessly. This is your institutional memory transfer.

### Template

```markdown
# [Codename] — Planner #[N] Handoff
## Acquirer Corp Dev — [BU or "Cross-BU"] M&A

---

## YOUR ROLE

You are Planner #[N+1] in a multi-agent pipeline building [deliverable description] for [Codename] ([Target Name], [brief description]). You coordinate specialist agents, maintain the master package, validate deliverables, and manage the deck structure doc.

The user (Alex) is a Corp Dev Manager at [AcquirerCo] Corp Dev. Expects IB-tier quality, direct communication, no fluff. Uses separate Claude conversations as agents — you write handoff docs + chat start notes, Alex dispatches.

---

## FIRST ACTION — Handoff Clarity Check

After reading this handoff and the repo files referenced in KEY FILES, but before starting any work, surface your confusion. List 3–5 items in these categories:

1. **Ambiguities**: Anything where the handoff could mean two different things and you'd have to guess which.
2. **Missing context**: Information the handoff assumes you have but doesn't state. Look for references to decisions, conversations, or deal context that aren't explained here.
3. **Contradictions**: Places where the handoff says one thing but a referenced file says another (e.g., version numbers, parameter values, status descriptions).
4. **Implicit knowledge**: Things you'd need to have watched the prior session build — patterns, rationales, or constraints that aren't written down but clearly shaped the output.

Present these to the Corp Dev Manager. Some will be genuine gaps (the handoff needs fixing), some will be answered by context you haven't loaded yet (the Corp Dev Manager will point you to the right doc), and some will be non-issues (dismiss and proceed). This check costs ~500 tokens. A misunderstanding discovered mid-session costs 50K+.

**Feedback loop**: Your confusion items are signal for the prior session's handoff quality. If you find genuine gaps, the Corp Dev Manager may update the handoff template or process to prevent recurrence. This check pairs with the RED TEAM SELF-ASSESSMENT at session close — together they form a two-sided quality loop: the producing session surfaces known weaknesses, the receiving session surfaces unknown ones.

Wait for the Corp Dev Manager to review your clarity check before proceeding to WHAT YOU NEED TO DO.

---

## THE DEAL

| Field | Detail |
|-------|--------|
| **Codename** | [Codename] |
| **Target** | [Target Name] |
| **What they do** | [1–2 sentence description] |
| **Buyer** | [AcquirerCo], via [BU] |
| **Seller's advisor** | [Bank/advisor] |
| **Stage** | [Current stage] |
| **Economic archetypes** | [SaaS / Payments / Deposits / etc.] |
| **Cross-sell base** | [[Core Product] / CK / Mailchimp / etc.] |

---

## WHAT JUST HAPPENED (Planner #[N] Session)

### Agents Dispatched & Completed
| Agent | Task | Status | Output |
|-------|------|--------|--------|
| [#] | [scope] | ✅ Complete | [output description] |

### Agents In-Flight
| Agent | Task | Status | Output Expected |
|-------|------|--------|-----------------|
| [#] | [scope] | 🔄 In-flight | [expected output] |

### What Planner #[N] Built
[Numbered list of deliverables this Planner session produced: handoff docs, structure docs, master package merges, dispatch packages, QA results.]

---

## WHAT YOU NEED TO DO

[Explicit prioritized task list for the incoming Planner. Start with the most immediate action (e.g., "Process Agent 9C output when it returns").]

---

## CURRENT PHASE & STATUS

**Phase**: [0 / 1 / 2 / 3]
**Model status**: [Not started / In progress / Complete / Under audit]
**Deck status**: [Not started / Structure defined / Charts in progress / PPTX built / Under review]
**Master package version**: v[N] — [total file count] files

---

## AGENT REGISTRY

[Complete history of every agent dispatched across all Planner sessions.]

| Agent | Scope | Planner | Status |
|-------|-------|---------|--------|
| 1 | [scope] | #1 | ✅ |
| 2 | [scope] | #1 | ✅ |
| ... | ... | ... | ... |
| [current] | [scope] | #[N] | 🔄 |

---

## MASTER PACKAGE INVENTORY

**Location**: [exact path]
**Version**: v[N]
**Contents**:
```
[directory tree of current master]
```

**What changed this session**: [list additions, modifications, deletions]

---

## DECK STRUCTURE (if Phase 2+)

[Current slide inventory with chart placements. Include version number of the deck structure doc.]

---

## STRATEGIC CONTEXT

### Resolved Decisions
| ID | Decision | Resolution |
|----|----------|------------|
| D1 | [decision] | [resolution] |

### Open Questions
| ID | Question | Status | Owner |
|----|----------|--------|-------|
| Q1 | [question] | [status] | [owner] |

### Key Technical Decisions
[Decisions that have been made and implemented. Next Planner should not revisit unless Corp Dev Manager asks.]

---

## OPEN ITEMS

[Deferred work not blocking current phase but tracked for future.]

1. [Item]: [description, why deferred, what unblocks it]
2. [...]

---

## KEY FILES & LOCATIONS

[Every file the next Planner needs, with exact paths and current/outdated status.]

*Always include `references/locked_decisions.md` — the receiving Planner must have access to the full locked decisions registry for the Handoff Clarity Check and for ongoing conflict detection.*

---

## RED TEAM SELF-ASSESSMENT

*Run the Pre-Handoff Red Team Protocol (SKILL.md §6) against every deliverable this session.*

### Deliverable: [name]

**Pragmatism over robustness**: [Where did you choose "good enough"? What would you do differently with unlimited context/compute?]

**Deal-specific assumptions**: [What assumptions came from a prior deal/Crown/Finish data shapes rather than generalizable logic?]

**Unhandled edge cases**: [What did you think about but decide not to handle? What inputs would produce wrong output?]

**Implicit knowledge gaps**: [Where would a fresh session misunderstand your intent without having watched you build it?]

[Repeat for each deliverable.]

---

## NEXT ACTIONS

[What the next Planner should do first, second, third. Be directive.]

---

*Planner #[N] Handoff*
*[Codename] — Acquirer Corp Dev*
*Prepared by Planner #[N]*
*Date: [YYYY-MM-DD]*
*Status: [summary of current state]*
```

### What Makes a Good Planner Handoff

Extracted from the prior deal Planner #5 and #7 handoffs:

**Planner #5 style** (early/mid-deal): Heavy on deal strategy, financial context, audience analysis, model architecture, and open analytical questions. Includes key financial headlines, audience mapping (who evaluates what at IC), and a "What's Next" section anticipating upcoming work. Best for Phase 0–1 transitions.

**Planner #7 style** (late-deal, Phase 2): Heavy on agent management, chart inventory, deck structure, formatting specs, and merge logistics. Includes validation gates with specific expected values, shared chart placement maps, and detailed workflow diagrams for the next processing step. Best for Phase 2–3 transitions.

Both styles share the same structural skeleton. The emphasis shifts based on where the deal is.

**Critical quality bar**: The incoming Planner should be able to discuss any aspect of the deal — financial, strategic, or operational — without asking the Corp Dev Manager for context. If the handoff requires a follow-up question to understand the current state, it's incomplete.

**Red team quality bar**: The RED TEAM SELF-ASSESSMENT section is mandatory for every Planner handoff. A handoff without it is incomplete regardless of how thorough the other sections are. The producing session knows where the bodies are buried — the receiving session never will unless this section surfaces them.

**Receiving-side quality bar**: The FIRST ACTION — Handoff Clarity Check is the mirror image of the red team self-assessment. The producing session surfaces *known* weaknesses; the receiving session surfaces *unknown* ones. Together they form a two-sided feedback loop on handoff quality. If the same type of confusion appears in multiple receiving sessions (e.g., version mismatches, missing decision context), that's a signal to improve the handoff template or process — not just to fix one handoff.

**Locked decisions check**: The receiving Planner should have access to `references/locked_decisions.md` and should flag any apparent conflicts between the handoff's direction and locked decisions as part of the Handoff Clarity Check.

---

*Handoff Templates Reference*
*Acquirer Corp Dev — Planner Skill v1.1*
