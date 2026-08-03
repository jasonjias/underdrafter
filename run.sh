#!/usr/bin/env bash
# Run both services locally: API on :8000, UI on :3000. Ctrl-C stops both.
set -e
cd "$(dirname "$0")"
trap 'kill 0' EXIT

server/.venv/bin/uvicorn api.main:app --app-dir server --port 8000 &
npm --prefix web run dev &
wait
