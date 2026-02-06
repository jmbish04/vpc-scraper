#!/usr/bin/env bash
set -euo pipefail

# Start the FastAPI server in the background
uvicorn app.main:app --host 0.0.0.0 --port 8080 &
API_PID=$!

# If a tunnel token is provided, start cloudflared
if [ -n "${TUNNEL_TOKEN:-}" ]; then
  echo "Starting cloudflared tunnel..."
  cloudflared tunnel run --token "$TUNNEL_TOKEN" &
  TUNNEL_PID=$!
fi

# Wait for either process to exit
wait $API_PID
