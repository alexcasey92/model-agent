#!/bin/zsh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEMO_DIR="$SCRIPT_DIR/dist"
PORT="4174"

cd "$DEMO_DIR"

echo "Starting built Acquirer workflow demo..."
echo "The demo will open in your browser in a few seconds."
echo "Keep this Terminal window open while the demo is running."

python3 -m http.server "$PORT" --bind 127.0.0.1 &
SERVER_PID=$!

sleep 2
open "http://127.0.0.1:${PORT}/"

wait $SERVER_PID
