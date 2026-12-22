#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting TRUTHLENS AI backend on http://localhost:8000 ..."
(cd "$ROOT/backend" && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000) &
BACK_PID=$!

echo "Starting TRUTHLENS AI frontend on http://localhost:5173 ..."
(cd "$ROOT/frontend" && npm run dev -- --host 0.0.0.0 --port 5173) &
FRONT_PID=$!

trap "kill $BACK_PID $FRONT_PID 2>/dev/null || true" EXIT INT TERM
wait
