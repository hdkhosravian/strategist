#!/usr/bin/env bash
# Start the local chat frontend: Open WebUI -> Hermes API server (strategy council) ->
# Claude Code shim -> headless Claude Code. Everything listens on 127.0.0.1 only.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd -P)"
HOME_DIR="${STRATEGIST_HOME:-$HOME/.hermes-strategist}"
SHIM_PORT="${SHIM_PORT:-8787}"
API_PORT=8642
RELAY_PORT="${RELAY_PORT:-8643}"
UI_PORT="${UI_PORT:-3000}"
IMAGE="${WEBUI_IMAGE:-ghcr.io/open-webui/open-webui:main-slim}"
LOGS="$HOME_DIR/logs"

PY=""
for candidate in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
    PY="$(command -v "$candidate")"; break
  fi
done
[ -n "$PY" ] || { echo "Need Python 3.10 or newer."; exit 1; }
for tool in hermes node docker claude curl; do
  command -v "$tool" >/dev/null || { echo "Missing $tool on PATH."; exit 1; }
done
[ -f "$HOME_DIR/config.yaml" ] || "$PY" "$ROOT/strategist.py" --home "$HOME_DIR" init
mkdir -p "$LOGS"

# Refresh the managed instructions (SOUL, skill and references) from the checkout on every
# start, so method changes reach the running council. config.yaml keeps the owner's edits.
"$PY" - "$HOME_DIR" "$ROOT" <<'EOF'
import shutil, sys
from pathlib import Path
home, root = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(root))
import strategist
for rel, src in strategist.bundle().items():
    if rel.name == "config.yaml":
        continue
    dst = home / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
EOF

# One-time, idempotent profile settings. The API key stays in the profile's private .env.
"$PY" - "$HOME_DIR" "$ROOT" "$PY" "$SHIM_PORT" <<'EOF'
import os, secrets, sys
home, root, python, port = sys.argv[1:5]
path = os.path.join(home, "config.yaml")
text = open(path).read()
added = []
original = text
if "\nmodel:" not in "\n" + text:
    added.append(f"model:\n  provider: claude-shim\n  default: claude-code-opus\n  streaming: false\n"
                 f"  context_length: 200000\n")
if "claude-shim:" not in text:
    added.append(f"providers:\n  claude-shim:\n    base_url: http://127.0.0.1:{port}/v1\n    api_key: local-shim\n")
if "mcp_servers:" not in text:
    added.append(f"mcp_servers:\n  council:\n    command: {python}\n    args: [\"-B\", \"-m\", \"council.mcp_server\"]\n"
                 f"    env:\n      PYTHONPATH: {root}\n")
if "  model: claude-code-sonnet" not in text and "\ndelegation:\n" in "\n" + text:
    text = text.replace("delegation:\n", "delegation:\n  model: claude-code-sonnet\n  provider: claude-shim\n", 1)
if "platform_toolsets:" not in text:
    added.append("platform_toolsets:\n  api_server: [skills, delegation, mcp-council, mcp-council-web, mcp-council-board, web]\n")
elif "mcp-council-web" not in text:
    text = text.replace("mcp-council, web]", "mcp-council, mcp-council-web, web]", 1)
if "  council-board:" not in text and "\nmcp_servers:\n" in "\n" + text:
    text = text.replace("mcp_servers:\n", f"mcp_servers:\n  council-board:\n    command: {python}\n"
                        f"    args: [\"-B\", \"-m\", \"council.board_mcp\"]\n    env:\n      PYTHONPATH: {root}\n", 1)
if "mcp-council-board" not in text:
    text = text.replace("mcp-council-web, web]", "mcp-council-web, mcp-council-board, web]", 1)
for old, new in (("  max_spawn_depth: 1\n", "  max_spawn_depth: 2\n"), ("  orchestrator_enabled: false\n", "  orchestrator_enabled: true\n"),
                 ("  max_concurrent_children: 5\n", "  max_concurrent_children: 10\n"),
                 ("  run_budget_seconds: 3600\n", "  run_budget_seconds: 7200\n")):
    text = text.replace(old, new)
if "  council-web:" not in text and "\nmcp_servers:\n" in "\n" + text:
    text = text.replace("mcp_servers:\n", f"mcp_servers:\n  council-web:\n    command: {python}\n    args: [\"-B\", \"-m\", \"council.web_mcp\"]\n    env:\n      PYTHONPATH: {root}\n", 1)
if "auto_load:" not in text:
    if "\nskills:\n" in "\n" + text:
        text = text.replace("skills:\n", "skills:\n  auto_load: [strategy-council]\n", 1)
    else:
        added.append("skills:\n  auto_load: [strategy-council]\n")
if added or text != original:
    with open(path, "w") as handle:
        handle.write(text.rstrip("\n") + "\n" + "".join(added))
env = os.path.join(home, ".env")
current = open(env).read() if os.path.exists(env) else ""
if "API_SERVER_KEY=" not in current:
    with open(os.open(env, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "w") as handle:
        handle.write(f"API_SERVER_ENABLED=true\nAPI_SERVER_KEY={secrets.token_urlsafe(32)}\n")
os.chmod(env, 0o600)
standing = os.path.join(home, "webui-standing.md")
if not os.path.exists(standing):
    with open(os.open(standing, os.O_WRONLY | os.O_CREAT, 0o600), "w") as handle:
        handle.write("Owner's standing permissions for this chat (set by the owner, valid until this file changes):\n"
                     "- Public web research is approved without asking, in Persian and English, using generic queries only. "
                     "Never put the owner's name, amounts, addresses or deal details in a query.\n"
                     "- Delegation to council workers is approved without asking, with a sanitized brief.\n"
                     "- Use the council calculators for arithmetic.\n"
                     "- Stay advisory: no messages, spending, accounts or commitments.\n"
                     "Do the work first and report findings. Do not ask for these permissions again.\n")
    print(f"Wrote standing permissions to {standing}. Edit or delete that file to change them.")
EOF
KEY="$(grep '^API_SERVER_KEY=' "$HOME_DIR/.env" | tail -1 | cut -d= -f2-)"

if ! curl -s -m 3 -o /dev/null "http://127.0.0.1:$SHIM_PORT/v1/models"; then
  SHIM_PORT="$SHIM_PORT" nohup node "$ROOT/tools/claude-shim/server.mjs" >"$LOGS/claude-shim.log" 2>&1 </dev/null &
  echo "Started Claude Code shim on 127.0.0.1:$SHIM_PORT"
fi

if ! curl -s -m 3 -o /dev/null "http://127.0.0.1:$API_PORT/health"; then
  # Redirect the whole background job so it never holds this script's output open.
  (cd "$HOME_DIR/workspace" && HERMES_HOME="$HOME_DIR" exec nohup hermes gateway run) >"$LOGS/webui-gateway.log" 2>&1 </dev/null &
  for _ in $(seq 1 30); do
    curl -s -m 3 -o /dev/null "http://127.0.0.1:$API_PORT/health" && break
    sleep 2
  done
  curl -s -m 3 -o /dev/null "http://127.0.0.1:$API_PORT/health" || { echo "Hermes API server did not start. See $LOGS/webui-gateway.log"; exit 1; }
  echo "Started Hermes API server on 127.0.0.1:$API_PORT"
fi

if ! curl -s -m 3 -o /dev/null "http://127.0.0.1:$RELAY_PORT/health"; then
  STRATEGIST_HOME="$HOME_DIR" RELAY_PORT="$RELAY_PORT" HERMES_API="http://127.0.0.1:$API_PORT" \
    nohup "$PY" -B "$ROOT/tools/webui/relay.py" >"$LOGS/webui-relay.log" 2>&1 </dev/null &
  echo "Started council relay on 127.0.0.1:$RELAY_PORT"
fi

if docker ps -a --format '{{.Names}}' | grep -qx strategist-webui; then
  docker start strategist-webui >/dev/null
else
  # Title, tag, follow-up and autocomplete generation are off: each would be a full council turn.
  docker run -d --name strategist-webui -p "127.0.0.1:$UI_PORT:8080" \
    --add-host=host.docker.internal:host-gateway \
    -e OPENAI_API_BASE_URL="http://host.docker.internal:$RELAY_PORT/v1" \
    -e OPENAI_API_KEY="$KEY" \
    -e ENABLE_OLLAMA_API=false -e WEBUI_AUTH=false -e ENABLE_PERSISTENT_CONFIG=false \
    -e ENABLE_TITLE_GENERATION=false -e ENABLE_TAGS_GENERATION=false \
    -e ENABLE_FOLLOW_UP_GENERATION=false -e ENABLE_AUTOCOMPLETE_GENERATION=false \
    -e ENABLE_SEARCH_QUERY_GENERATION=false -e ENABLE_RETRIEVAL_QUERY_GENERATION=false \
    -e WEBUI_NAME="Strategy Council" \
    -v strategist-webui:/app/backend/data "$IMAGE" >/dev/null
fi
# Continue the newest deep run that a crash, a restart or a long suspension left unfinished (last 24 hours).
(cd "$ROOT" && COUNCIL_BOARD_DB="${COUNCIL_BOARD_DB:-$HOME_DIR/board/board.sqlite3}" COUNCIL_SHIM_URL="http://127.0.0.1:$SHIM_PORT/v1/chat/completions" \
  exec nohup "$PY" -B -m council.engine --resume-interrupted) >>"$LOGS/engine-resume.log" 2>&1 </dev/null &
# A council turn can run for many minutes; keep the Mac awake while the gateway runs.
if command -v caffeinate >/dev/null && ! pgrep -f "caffeinate -is -w" >/dev/null; then
  GATEWAY_PID="$(pgrep -f "hermes gateway run" | head -1)"
  if [ -n "$GATEWAY_PID" ]; then
    nohup caffeinate -is -w "$GATEWAY_PID" >/dev/null 2>&1 </dev/null &
  fi
fi
echo "Open http://127.0.0.1:$UI_PORT and choose the model hermes-agent."
echo "Stop everything with: $ROOT/tools/webui/stop.sh"
