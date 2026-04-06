# Error Classification Framework — Remediation Agents

> **Status:** Implemented (v1.3.22). Canonical taxonomy for tagging and routing remediation findings.

## Purpose

When a Phase 3 audit, Codex review, or automated oracle surfaces errors, remediation agents classify each finding using this framework. The classification determines fix routing, severity escalation, and ownership assignment.

## Taxonomy

### 1. Error Type

| Type | Description | Example |
|------|-------------|---------|
| `formula_error` | Wrong formula — incorrect reference, broken link, missing sign flip, wrong aggregation range | EVP_PL!D45 missing sign flip on integration cost import |
| `structural_error` | Model architecture violates spec — missing tab, wrong tab order, missing integrity rows | Missing gate rows in EVP_PL rows 89-91 |
| `math_contract_error` | Computational method violates a locked mathematical contract | Using `days / 30.44` for MOB instead of calendar month buckets (Decision #52) |
| `schema_contract_error` | Output schema violates the documented contract — missing fields, wrong types, wrong keys | Step 4 output missing `computational_basis` field |
| `workflow_contract_error` | Gate/pipeline workflow violated — wrong ordering, skipped gate, self-approved gate | Agent self-approved Phase 1 gate without human sign-off |
| `data_quality_issue` | Input data has problems that propagate through the model — gaps, stale values, outlier contamination | Seller P&L Q3 revenue is $0 — likely missing data |
| `judgment_call` | Methodology choice that is defensible but debatable — not a "fix" but a decision point | Direct-only CAC used for payback because fully-loaded CAC unavailable |

### 2. Severity

| Severity | Definition | Action |
|----------|------------|--------|
| `critical` | Blocks pipeline completion or produces materially wrong numbers | Must fix before any downstream work proceeds |
| `high` | Produces directionally wrong or misleading results | Must fix before deliverable |
| `medium` | Produces suboptimal but not wrong results; or missing metadata | Fix in current or next remediation cycle |
| `low` | Cosmetic, documentation, or minor output format issues | Fix when convenient |

### 3. Owner

| Owner | Scope |
|-------|-------|
| `builder_agent` | Formula errors, structural errors, schema contract errors — mechanical fixes the builder agent can resolve |
| `planner_agent` | Workflow contract errors, math contract errors — require spec-level reasoning to resolve |
| `corp_dev_manager` | Judgment calls, severity escalation decisions, kill/continue on red flags |
| `target_data_owner` | Data quality issues that require going back to the target's data room |

### 4. Fix Mode

| Mode | Description |
|------|-------------|
| `mechanical_fix` | Replace the formula, add the missing field, fix the schema. No judgment required. |
| `spec_first_remediation` | Write a build spec with the correct contract, then implement. Requires planner review. |
| `human_decision_required` | Surface to Corp Dev Manager with range of defensible values and sensitivity impact. Do not change without approval. |
| `data_room_follow_up` | Flag to Corp Dev Manager for target data room follow-up. Do not fabricate replacement values. |

## Structured Finding Format

Every finding in a remediation handoff, audit report, or risk register must include:

```
- [type] [severity] [owner] description. [fix_mode] remediation_path.
```

Example:
```
- [math_contract_error] [critical] [planner_agent] Step 4 LTV uses median-of-logo-means instead of pooled active-logo monthly ARPU. [spec_first_remediation] Rewrite compute_ltv to use _build_pooled_arpu_by_mob.
- [judgment_call] [medium] [corp_dev_manager] Direct-only CAC used for payback; fully-loaded CAC unavailable. [human_decision_required] Confirm whether direct CAC is acceptable or request fully-loaded from target.
- [data_quality_issue] [high] [target_data_owner] Seller P&L missing Q3 2024 revenue. [data_room_follow_up] Request updated P&L from target via VDR.
```

## Repo-Native Examples

These examples come from actual remediation cycles in this repo:

### Retention right-censoring bug (v1.3.20)
- **Type:** `math_contract_error`
- **Severity:** `critical`
- **Owner:** `planner_agent`
- **Description:** Logo retention survival curve counted right-censored logos (still active at panel end) as churned, understating M12 survival by 10-15pp.
- **Fix mode:** `spec_first_remediation`
- **Resolution:** Adopted Kaplan-Meier right-censoring (Decision #47). Censored logos removed from risk set, not counted as events.

### Waterfall NDR/new-logo mix-up (v1.3.21)
- **Type:** `math_contract_error`
- **Severity:** `critical`
- **Owner:** `planner_agent`
- **Description:** `compute_mrr_waterfall()` included new-logo revenue in `ending` when computing NDR. NDR = 140% when true existing-book NDR = 40%.
- **Fix mode:** `spec_first_remediation`
- **Resolution:** New `compute_revenue_waterfall()` excludes new-logo revenue from NDR denominator (Decision #55).

### Vintage panel-horizon fallback (v1.3.21)
- **Type:** `math_contract_error`
- **Severity:** `high`
- **Owner:** `builder_agent`
- **Description:** Vintage quality fell back to `max(activation_month)` as panel horizon. Activation max is not the observation horizon — overstates cohort eligibility.
- **Fix mode:** `mechanical_fix`
- **Resolution:** Returns `status="not_computable"` instead of using wrong fallback (Decision #57).

### Ambiguous revenue denominator (v1.3.22)
- **Type:** `schema_contract_error`
- **Severity:** `high`
- **Owner:** `builder_agent`
- **Description:** Cube has both `total_revenue` and component revenue columns. Using `revenue[0]` as denominator is arbitrary and may double-count.
- **Fix mode:** `mechanical_fix`
- **Resolution:** Three-tier resolution: allowlist match → sum components → fail closed with `ambiguous_requires_override` (Decision #62).

### Partial period overlap in reconciliation (v1.3.22)
- **Type:** `data_quality_issue`
- **Severity:** `medium`
- **Owner:** `corp_dev_manager`
- **Description:** Cube covers Jan-Jun but seller P&L covers Jan-Dec. Reconciliation can only match 6 of 12 periods.
- **Fix mode:** `human_decision_required`
- **Resolution:** New `partial_period_overlap` status (Decision #64). Corp Dev Manager decides whether to proceed with partial coverage.

### Direct-only CAC for payback (v1.3.22)
- **Type:** `judgment_call`
- **Severity:** `medium`
- **Owner:** `corp_dev_manager`
- **Description:** Target only provided direct CAC ($500). Fully-loaded CAC (including overhead allocation) would likely be $700-900 but is unavailable.
- **Fix mode:** `human_decision_required`
- **Resolution:** Payback computed with explicit `computed_degraded_direct_cac_only` status (Decision #61). Corp Dev Manager reviews sensitivity.
