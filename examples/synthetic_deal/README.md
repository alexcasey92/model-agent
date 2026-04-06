# Synthetic Deal Pack

This folder is the repo-owned dry run for the normal Planner workflow.

Use it when you want to test the repo with synthetic data instead of a live deal:

1. Attach the synthetic seller workbook in `inputs/`.
2. Attach the synthetic customer cube in `inputs/`.
3. Paste `planner_kickoff_prompt.md` into a Planner session.
4. Run the normal workflow exactly as you would with real materials.

For local validation outside an agent session:

```bash
python3 tools/run_synthetic_deal_flow.py
```

That command regenerates the pack if needed, runs Phase 0 on the workbook, extracts seller P&L, and runs the full Phase 0.5 pipeline through `calibration.xlsx` and `cube_analysis_report.md`.

All files in this folder are synthetic and safe for onboarding, demos, and process rehearsal.
