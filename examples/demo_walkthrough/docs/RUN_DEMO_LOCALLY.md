# Run the demo locally

This runbook is for opening the Acquirer workflow demo in a browser window on this Mac.

## Fastest option

In Finder, go to:

`/Users/alex/Documents/Playground/model-agent-build/examples/demo_walkthrough`

Then double-click:

- `run_demo.command`

If you want the simplest no-build path, double-click:

- `run_built_demo.command`

That will:

- start the local Vite server
- open the demo in your default browser
- keep the Terminal window open while the demo is running

When finished:

- go back to the Terminal window
- press `Control + C`

## Manual Terminal option

1. Open Terminal.
2. Run:

```bash
cd /Users/alex/Documents/Playground/model-agent-build/examples/demo_walkthrough
PATH=/Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64/bin:$PATH /Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64/bin/npm run dev -- --host 127.0.0.1 --port 4173
```

3. Open this URL in a browser:

`http://127.0.0.1:4173/`

## What should appear

You should see:

- a light blue / white corporate style workflow shell
- a first-screen agent chain overview diagram
- left navigation with phases like `New deal arrives`, `Planner session`, `Phase 0`, `Phase 0.5`, `Human review gate`
- animated progression through the workflow
- synthetic interactive charts embedded in the planner, human gate, and final package screens
- presenter controls that let you pause and scrub through the sequence

## If it does not open

- Make sure the Terminal window is still open.
- If the browser says the site cannot be reached, rerun `run_demo.command`.
- If macOS warns about opening the script, right-click `run_demo.command` and choose `Open`.

## Notes

- The `.jsx` file does not need to be opened directly to run the demo.
- This demo was already verified locally with Vite and returns successfully at `http://127.0.0.1:4173/`.
