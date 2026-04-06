# Project Aurora — Synthetic Deal Brief

## Purpose

Use this pack to test the normal Planner workflow with safe synthetic data.
Nothing in this folder is derived from a real deal.

## Files To Attach

- `project_aurora_seller_model.xlsx` — synthetic seller workbook for Phase 0
- `project_aurora_customer_cube.csv` — synthetic long-format monthly customer cube for Phase 0.5
- `schema_override.json` — deterministic schema mapping for local tool runs

## Deal Context

- Codename: Project Aurora
- Target: LumenFlow
- Buyer BU: Business Unit A
- Advisor: Synthetic Advisory Partners
- Archetype: SaaS / Subscription
- Cross-sell base: [Core Product]
- Cube available: Yes

## Expected Use

1. Start a Planner session.
2. Paste the kickoff prompt from `planner_kickoff_prompt.md`.
3. Attach the synthetic seller workbook and cube.
4. Run the usual workflow exactly as if this were a real deal.

## Notes

- The cube is long-format monthly and should run end-to-end through the Phase 0.5 tools.
- Seller assumptions for Calibration Section 6 live in `seller_assumptions.json`.
- A stable local-tool schema override lives in `schema_override.json`.
- For local verification outside an agent session, run `python3 tools/run_synthetic_deal_flow.py`.
