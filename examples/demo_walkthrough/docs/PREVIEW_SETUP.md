# Preview setup

This directory now contains a self-contained Vite/React preview app for the workflow demo.

## Local Node toolchain

A portable Node runtime was installed under:

- `/Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64`

Use its binaries directly if `node` and `npm` are not on your shell path.

## Commands

From `/Users/alex/Documents/Playground/model-agent-build/examples/demo_walkthrough`:

```bash
PATH=/Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64/bin:$PATH npm install
PATH=/Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64/bin:$PATH npm run dev
```

To build for verification:

```bash
PATH=/Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64/bin:$PATH npm run build
```

To preview the built static app without Vite:

```bash
./run_built_demo.command
```

## Verified here

- `npm install` completed successfully with the portable local Node toolchain.
- `npm run build` completed successfully under Vite.
- `npm run dev -- --host 127.0.0.1 --port 4173` started cleanly and returned `HTTP/1.1 200 OK`.
- The current demo uses synthetic interactive charts, so no Rhino deal visuals are embedded in the served app.

## Why this helps

- It verifies JSX, image imports, and local font imports in a real React bundler.
- It gives you a concrete artifact to hand to Stitch instead of only a prompt.
- It makes it easier to capture screenshots or short screen recordings for a cleaner Stitch iteration loop.
