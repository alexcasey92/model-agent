#!/bin/zsh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEMO_DIR="$SCRIPT_DIR"
PREFERRED_NODE_BIN="/Users/alex/Documents/Playground/.local/node-v24.14.1-darwin-arm64/bin"

cd "$DEMO_DIR"

if [ -d "$PREFERRED_NODE_BIN" ]; then
  export PATH="$PREFERRED_NODE_BIN:$PATH"
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm was not found."
  echo "Install Node.js or use run_built_demo.command for the static build."
  exit 1
fi

if [ ! -d "node_modules" ]; then
  echo "Installing demo dependencies..."
  npm install
fi

echo "Starting Acquirer workflow demo..."
echo "The demo will open in your browser in a few seconds."
echo "Keep this Terminal window open while the demo is running."

npm run dev -- --host 127.0.0.1 --port 4173 &
SERVER_PID=$!

sleep 2
open "http://127.0.0.1:4173/"

wait $SERVER_PID
