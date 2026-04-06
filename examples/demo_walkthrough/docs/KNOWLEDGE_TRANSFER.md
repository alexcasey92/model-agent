# Knowledge transfer

## What this package is

This is a self-contained React/Vite demo that presents the model-agent workflow as a leadership-facing product experience in a corporate style visual system.

It is designed to do three things:

1. Explain the agent chain and governance model.
2. Show the phase-by-phase workflow in a timed or presenter-controlled walkthrough.
3. Provide a clean demo artifact with no embedded sensitive prior deal chart data.

## Current experience

The demo now includes:

- a first-screen interactive agent-chain overview
- a timed phase walkthrough across the workflow spine
- manual presenter controls with previous, next, and scrubber input
- synthetic interactive SVG charts instead of copied deal charts
- local launchers for both dev mode and built static mode

## File map

- `README.md`
  - top-level orientation
- `src/main.jsx`
  - React entry point
- `src/AcquirerWorkflowDemo.jsx`
  - main application component
  - phase definitions
  - intro tree
  - synthetic charts
  - styling
- `src/assets/fonts/`
  - `Inter` font assets
- `run_demo.command`
  - starts Vite dev server and opens browser
- `run_built_demo.command`
  - serves the built `dist/` output with Python and opens browser
- `dist/`
  - latest production build
- `docs/CREATIVE_AUDIT.md`
  - design rationale
- `docs/RHINO_STYLE_MEMORY.md`
  - what was borrowed from prior deal and what was intentionally excluded
- `docs/PREVIEW_SETUP.md`
  - build and verification details
- `docs/RUN_DEMO_LOCALLY.md`
  - CC-friendly run instructions
- `docs/STITCH_PROMPT.md`
  - optional prompt for parallel exploration, not required for current work

## Key product decisions

- Stitch is optional, not required.
  - The source of truth is now the local React app.
- Sensitive prior deal visuals were removed.
  - The current chart system is synthetic and interactive.
- The intro screen explains the operating model before the workflow animation begins.
- The demo can be used in two modes:
  - autoplay for cinematic walkthrough
  - manual scrub/pause for live presentation

## How to run

Recommended for non-technical users:

- double-click `run_built_demo.command`

Recommended for development:

- double-click `run_demo.command`

## What was verified

- `npm run build` succeeds under the local portable Node runtime
- the local dev launcher starts and serves successfully
- the built demo can be served as static output

## Good next steps

- add even more polished chart tooltip behavior or annotation callouts
- create 2-3 explicit presentation presets: autoplay, live demo, screenshot mode
- add a screenshot capture guide for leadership decks or Stitch references
- if desired, lift the chart primitives into a reusable `src/components/charts/` folder
