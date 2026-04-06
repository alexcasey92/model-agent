# [TODO: Codename] — Agent [TODO: #] Handoff: [TODO: Task Title]
## Acquirer Corp Dev — [TODO: BU or "Cross-BU"] M&A

---

## 1. Agent Number & Role

**Agent**: [TODO: # — e.g., "Agent 5"]
**Role**: [TODO: e.g., "Phase 1 Builder", "Phase 0 Interrogator", "Chart Builder", "PPTX Assembler", "Phase 3 Auditor"]

---

## 2. Cognitive Mode

**Mode**: [TODO: Builder / Auditor / Chart Builder / PPTX Assembler / Interrogator / Challenger]

[TODO: Reminder of what this mode means — e.g., "Builder mode: you construct tabs, formulas, and code. Trust validated inputs, follow the Model Spec, produce output for the next agent."]

---

## 3. First Action — Comprehension Check

**Before writing any code, building any output, or starting any analysis**, restate your understanding in two paragraphs:

1. **What you've been asked to do**: Your task(s), inputs, and expected outputs. State the specific deliverable(s) and their format.
2. **What you will NOT do**: The boundary of your scope — what is explicitly outside your cognitive mode, what assumptions you will not revisit, what files you will not modify.

Wait for the Corp Dev Manager to confirm before proceeding.

---

## 4. Objective

[TODO: 1–2 sentence mission statement. What does this agent deliver and why does it matter?]

---

## 5. Input Files

[TODO: List every file this agent receives. Be explicit about paths.]

| File | Path | Description |
|------|------|-------------|
| [TODO] | [TODO] | [TODO] |

---

## 6. Reference Documents

[TODO: Which skill stack docs should the agent read for conventions and standards?]

| Document | What to use it for |
|----------|--------------------|
| [TODO: e.g., spec/model_spec_v1.md] | [TODO: e.g., Tab architecture, formatting conventions, sign conventions] |
| [TODO: e.g., instructions/phase0_agent_instructions.md] | [TODO: e.g., Interrogation methodology and checklist] |

*Note for Planner filling this template: Review `references/locked_decisions.md` and extract any locked decisions relevant to this agent's scope into the CRITICAL CONTEXT section below (§7). Agents do not read the full registry — the Planner curates what's relevant.*

---

## 7. Specific Instructions

[TODO: Task-level detail. Break into numbered steps or sub-tasks.]

### Task 1: [TODO: Task Name]

[TODO: Explicit description of what to build/do.]

### Task 2: [TODO: Task Name]

[TODO: ...]

---

## 8. Output Requirements

[TODO: What must the agent produce? Be specific about file names, formats, and locations.]

| Output | Format | Filename | Description |
|--------|--------|----------|-------------|
| [TODO] | [TODO] | [TODO] | [TODO] |

---

## 9. Validation Gates

[TODO: What must pass before output is accepted? Every gate needs a specific expected value.]

| Gate | Criterion | Expected Value |
|------|-----------|---------------|
| V1 | [TODO] | [TODO] |
| V2 | [TODO] | [TODO] |
| V3 | [TODO] | [TODO] |

---

## 10. Handoff Instructions

**Deliver output to**: [TODO: Planner / next agent / Corp Dev Manager]
**Output location**: [TODO: exact path]

**Document in your handoff**:
- [TODO: What was completed]
- [TODO: Any issues encountered]
- [TODO: Validation gate results]
- [TODO: Recommendations for next agent]

### Structured Remediation Log

If this agent is dispatched to fix findings, log each remediation using the structured format from `planner_skill/references/error_classification.md`:

```
- [type] [severity] [owner] description. [fix_mode] remediation_path.
```

| # | Original Finding (structured tag) | Remediation Action | Status |
|---|----------------------------------|--------------------|--------|
| R1 | `- [TODO: type] [TODO: severity] [TODO: owner] description. [TODO: fix_mode] path.` | [TODO: what was done] | [TODO: Fixed / Partial / Escalated] |
| R2 | | | |

**Type**: `formula_error` | `structural_error` | `math_contract_error` | `schema_contract_error` | `workflow_contract_error` | `data_quality_issue` | `judgment_call`
**Severity**: `critical` | `high` | `medium` | `low`
**Owner**: `builder_agent` | `planner_agent` | `corp_dev_manager` | `target_data_owner`
**Fix mode**: `mechanical_fix` | `spec_first_remediation` | `human_decision_required` | `data_room_follow_up`

---

**WORKFLOW**:
```
Agent [TODO: #] completes → delivers [TODO: output description]
    │
    ▼
Planner validates against gates
    │
    ▼
[TODO: Merge into master / Dispatch Agent [#+1] / Deliver to Corp Dev Manager]
```
