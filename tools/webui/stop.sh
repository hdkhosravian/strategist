#!/usr/bin/env bash
# Stop the chat frontend, the relay, the Hermes API server and the Claude Code shim. Chat
# history stays in the strategist-webui Docker volume.
set -u
docker stop strategist-webui >/dev/null 2>&1 && echo "Stopped Open WebUI"
pkill -f "tools/webui/relay.py" 2>/dev/null && echo "Stopped council relay"
if pkill -f "hermes gateway run" 2>/dev/null; then
  # The gateway drains running turns for up to 30 seconds. Wait so a restart does not
  # mistake the draining process for a healthy one.
  for _ in $(seq 1 45); do
    pgrep -f "hermes gateway run" >/dev/null || break
    sleep 1
  done
  pkill -9 -f "hermes gateway run" 2>/dev/null
  echo "Stopped Hermes API server"
fi
pkill -f "claude-shim/server.mjs" 2>/dev/null && echo "Stopped Claude Code shim"
exit 0
