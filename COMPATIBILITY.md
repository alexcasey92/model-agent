# Version Compatibility Matrix

Tracks which versions of each document work together. When updating one document, check this matrix to see if downstream documents need corresponding updates.

## Current Versions (v1.3.23)

| Document | Version | Last Updated | Depends On |
|----------|---------|-------------|-----------|
| Model Spec | v1.3 | 2026-03-26 | — (root document) |
| Phase 0 Agent Instructions | v1.2 | 2026-03-27 | Model Spec ≥ v1.3 (SaaS module, Phase 0.5) |
| Phase 0.5 Cube Agent Instructions | v1.3 | 2026-03-29 | Model Spec ≥ v1.3 (Phase 0.5 methodology, Calibration tab schema) |
| Phase 1 SaaS Builder Instructions | v1.2 | 2026-03-29 | Model Spec ≥ v1.3 (SaaS waterfall architecture), Phase Orchestration ≥ v1.4 (Mid-Tab Checkpoint Protocol, SaaS build order) |
| Phase 1 Payments Builder Instructions | v1.2 | 2026-03-29 | Model Spec ≥ v1.0 (Payments/Deposits modules), Phase Orchestration ≥ v1.4 (Mid-Tab Checkpoint Protocol, Payments build order) |
| Phase 3 Audit Instructions | v1.1 | 2026-03-27 | Model Spec ≥ v1.3 (tab architecture, formatting conventions), all Phase 1 builder docs ≥ v1.2 (for checkpoint log and human-modified workbook scan verification) |
| Planner Skill | v1.9 | 2026-03-27 | Model Spec ≥ v1.3, Phase 0 Instructions ≥ v1.2 |
| Phase Orchestration Reference | v1.4 | 2026-03-27 | Model Spec ≥ v1.3 |
| Agent Patterns Reference | v1.1 | 2026-03-27 | — (standalone patterns) |
| Handoff Templates Reference | v1.1 | 2026-03-27 | — (standalone templates) |
| Locked Decisions Registry | v1.0 | 2026-03-29 | — (standalone registry, 66 decisions, referenced by Planner Skill ≥ v1.7) |
| CLAUDE.md | v1.0 | 2026-03-29 | — (agent session primer, references all other docs) |
| CONVENTIONS.md | v1.0 | 2026-03-29 | Model Spec ≥ v1.3 Section A2 (formatting conventions source) |
| Pipeline Tools | v1.3.23 | 2026-03-30 | openpyxl ≥ 3.1.0, xlrd ≥ 2.0.0, pyarrow ≥ 10.0.0 |
| Synthetic Deal Pack | v1.0 | 2026-03-30 | Pipeline Tools ≥ v1.3.23, Phase 0 pipeline, Phase 0.5 pipeline |

## Compatibility Rules

**Model Spec is the root.** When the Model Spec changes (new tabs, new archetype modules, new phases), check all downstream documents:

- **Phase 0 Instructions** — Update if: new archetype module added, new interrogation questions, Phase 0 deliverables change, new tabs that Phase 0 should assess
- **Planner Skill** — Update if: phase structure changes, new agent types, build order changes, new dispatch patterns
- **Phase Orchestration** — Update if: per-tab gates change, new build order for archetypes, new decision trees
- **Pipeline Tools** — Update if: new keyword categories needed for new archetypes, structural changes to how models should be scanned
- **Phase 1 Builder Instructions** — Update if: tab architecture changes, build order changes, new formatting conventions, new gate criteria, new archetype engine patterns
- **Instruction Doc Paths** — All dispatch-ready instruction docs live in `instructions/`. When adding a new instruction doc, place it there and update: README file table, Planner SKILL companion docs table, COMPATIBILITY current versions, wiki/Getting-Started doc inventory, wiki/Home quick links.

## Planned Documents (not yet created)

| Document | Target Version | Depends On |
|----------|---------------|-----------|
| Phase 2 Charting Instructions | v1.0 | Acquirer Chart Engine SKILL.md |

---

*Version Compatibility Matrix — M&A Skill Stack*
*Last updated: 2026-03-30 (v1.3.23)*
