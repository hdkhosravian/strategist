#!/usr/bin/env bash
# Stop the chat frontend, the Hermes API server and the Claude Code shim. Chat history stays
# in the strategist-webui Docker volume.
set -u
docker stop strategist-webui >/dev/null 2>&1 && echo "Stopped Open WebUI"
pkill -f "hermes gateway run" 2>/dev/null && echo "Stopped Hermes API server"
pkill -f "claude-shim/server.mjs" 2>/dev/null && echo "Stopped Claude Code shim"
exit 0
