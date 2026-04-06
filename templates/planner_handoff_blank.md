# [TODO: Codename] — Planner #[TODO: N] Handoff
## Acquirer Corp Dev — [TODO: BU or "Cross-BU"] M&A

---

## YOUR ROLE

You are Planner #[TODO: N+1] in a multi-agent pipeline building [TODO: deliverable description] for [TODO: Codename] ([TODO: Target Name], [TODO: brief description]). You coordinate specialist agents, maintain the master package, validate deliverables, and manage the deck structure doc.

The user (Alex) is a Corp Dev Manager at Acquirer Corp Dev. Expects IB-tier quality, direct communication, no fluff. Uses separate Claude conversations as agents — you write handoff docs + chat start notes, Alex dispatches.

---

## FIRST ACTION — Handoff Clarity Check

After reading this handoff and the files in KEY FILES & LOCATIONS, but before starting any work, list 3–5 items across these categories:

1. **Ambiguities**: Where this handoff could mean two different things.
2. **Missing context**: Information assumed but not stated.
3. **Contradictions**: Handoff says X, a referenced file says Y.
4. **Implicit knowledge**: Things you'd need to have watched the prior session build.

Also check `references/locked_decisions.md` — flag any apparent conflicts between this handoff's direction and locked decisions.

Present to the Corp Dev Manager. Wait for review before proceeding.

---

## THE DEAL

| Field | Detail |
|-------|--------|
| **Codename** | [TODO] |
| **Target** | [TODO: Target Name] |
| **What they do** | [TODO: 1–2 sentence description] |
| **Buyer** | [AcquirerCo], via [TODO: BU] |
| **Seller's advisor** | [TODO: Bank/advisor] |
| **Stage** | [TODO: Current stage] |
| **Economic archetypes** | [TODO: SaaS / Payments / Deposits / Lending / Marketplace / Ad-Lead-Gen] |
| **Cross-sell base** | [TODO: [Core Product] / CK / Mailchimp / TurboTax / ProTax] |
| **Customer cube available?** | [TODO: Yes/No — if Yes, Phase 0.5 will run] |
| **Cross-Sell Retention Uplift** | [TODO: X% per {source}, confirmed by {Corp Dev Manager}] |

---

## WHAT JUST HAPPENED (Planner #[TODO: N] Session)

### Agents Dispatched & Completed
| Agent | Task | Status | Output |
|-------|------|--------|--------|
| [TODO: #] | [TODO: scope] | [TODO: status] | [TODO: output description] |

### Agents In-Flight
| Agent | Task | Status | Output Expected |
|-------|------|--------|-----------------|
| [TODO: #] | [TODO: scope] | [TODO: status] | [TODO: expected output] |

### What Planner #[TODO: N] Built
[TODO: Numbered list of deliverables this Planner session produced: handoff docs, structure docs, master package merges, dispatch packages, QA results.]

---

## WHAT YOU NEED TO DO

[TODO: Explicit prioritized task list for the incoming Planner. Start with the most immediate action.]

---

## CURRENT PHASE & STATUS

**Phase**: [TODO: 0 / 1 / 2 / 3]
**Model status**: [TODO: Not started / In progress / Complete / Under audit]
**Deck status**: [TODO: Not started / Structure defined / Charts in progress / PPTX built / Under review]
**Master package version**: v[TODO: N] — [TODO: total file count] files

---

## AGENT REGISTRY

[TODO: Complete history of every agent dispatched across all Planner sessions.]

| Agent | Scope | Planner | Status |
|-------|-------|---------|--------|
| [TODO] | [TODO] | [TODO] | [TODO] |

---

## MASTER PACKAGE INVENTORY

**Location**: [TODO: exact path]
**Version**: v[TODO: N]
**Contents**:
```
[TODO: directory tree of current master]
```

**What changed this session**: [TODO: list additions, modifications, deletions]

---

## DECK STRUCTURE (if Phase 2+)

[TODO: Current slide inventory with chart placements. Include version number of the deck structure doc. Delete this section if pre-Phase 2.]

---

## STRATEGIC CONTEXT

### Resolved Decisions
| ID | Decision | Resolution |
|----|----------|------------|
| D1 | [TODO] | [TODO] |

### Open Questions
| ID | Question | Status | Owner |
|----|----------|--------|-------|
| Q1 | [TODO] | [TODO] | [TODO] |

### Key Technical Decisions
[TODO: Decisions that have been made and implemented. Next Planner should not revisit unless Corp Dev Manager asks.]

---

## FINDINGS & ISSUES

All findings surfaced during this Planner session — from audits, agent handoffs, or manual review — must use the structured finding format defined in `planner_skill/references/error_classification.md`:

```
- [type] [severity] [owner] description. [fix_mode] remediation_path.
```

| # | Structured Finding | Status |
|---|-------------------|--------|
| F1 | `- [TODO: type] [TODO: severity] [TODO: owner] TODO: description. [TODO: fix_mode] TODO: remediation_path.` | [TODO: Open / Dispatched / Resolved] |
| F2 | | |
| F3 | | |

**Type**: `formula_error` | `structural_error` | `math_contract_error` | `schema_contract_error` | `workflow_contract_error` | `data_quality_issue` | `judgment_call`
**Severity**: `critical` | `high` | `medium` | `low`
**Owner**: `builder_agent` | `planner_agent` | `corp_dev_manager` | `target_data_owner`
**Fix mode**: `mechanical_fix` | `spec_first_remediation` | `human_decision_required` | `data_room_follow_up`

---

## OPEN ITEMS

[TODO: Deferred work not blocking current phase but tracked for future.]

1. [TODO: Item]: [TODO: description, why deferred, what unblocks it]

---

## KEY FILES & LOCATIONS

[TODO: Every file the next Planner needs, with exact paths and current/outdated status.]

| File | Path | Description | Status |
|------|------|-------------|--------|
| Locked Decisions Registry | planner_skill/references/locked_decisions.md | All locked design decisions — check for conflicts | Current |
| [TODO] | [TODO] | [TODO] | Current / Outdated |

---

## RED TEAM SELF-ASSESSMENT

*Run the Pre-Handoff Red Team Protocol (SKILL.md §6) against every deliverable this session before completing this section.*

### Deliverable: [TODO: name]

**Pragmatism over robustness**: [TODO: Where did you choose "good enough"? What would you do differently with unlimited context/compute?]

**Deal-specific assumptions**: [TODO: What assumptions came from a prior deal data shapes rather than generalizable logic?]

**Unhandled edge cases**: [TODO: What did you think about but decide not to handle? What inputs would produce wrong output?]

**Implicit knowledge gaps**: [TODO: Where would a fresh session misunderstand your intent without having watched you build it?]

[Repeat for each deliverable.]

---

## NEXT ACTIONS

[TODO: What the next Planner should do first, second, third. Be directive.]

1. [TODO]
2. [TODO]
3. [TODO]

---

*Planner #[TODO: N] Handoff*
*[TODO: Codename] — Acquirer Corp Dev*
*Prepared by Planner #[TODO: N]*
*Date: [TODO: YYYY-MM-DD]*
*Status: [TODO: summary of current state]*
