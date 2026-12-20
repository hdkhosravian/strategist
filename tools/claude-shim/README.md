# Claude Code shim for local QA

A zero-dependency Node server that exposes an OpenAI-compatible `/v1/chat/completions` endpoint on `127.0.0.1` and answers each request with headless Claude Code (`claude -p`). It lets Hermes use a Claude Code subscription without an Anthropic API key.

Each call runs `claude -p` in an empty temporary directory with built-in tools, MCP servers, settings sources and session persistence disabled. Claude returns structured JSON (`content` plus `tool_calls`). The shim converts it to OpenAI tool calls, and Hermes executes them under its own policy. Claude Code never runs a tool itself.

## Run

```sh
node tools/claude-shim/server.mjs          # SHIM_PORT=8787 by default
node --test tools/claude-shim/server.test.mjs
```

Optional environment: `SHIM_KEY` requires `Authorization: Bearer <key>`; `CLAUDE_BIN` overrides the CLI path; `SHIM_TIMEOUT_MS` defaults to 600000; `SHIM_TOOL_RESULT_MAX` (default 12000) keeps the head and tail of very long tool results so a call stays inside the timeout.

Model names: `claude-code-sonnet` (default), `claude-code-opus`, `claude-code-haiku`.

## Point a Strategist profile at it

Append to `~/.hermes-strategist/config.yaml` (the owner's local profile, not the repository copy):

```yaml
model:
  provider: custom
  base_url: http://127.0.0.1:8787/v1
  default: claude-code-sonnet
  api_key: local-shim
  streaming: false
  context_length: 200000
```

Then run `python3 strategist.py chat`, or one query:

```sh
cd ~/.hermes-strategist/workspace
HERMES_HOME=~/.hermes-strategist hermes chat --cli --skills strategy-council \
  --toolsets skills,clarify,delegation --oneshot -Q -q "…"
```

## Limits

- Prompts still go to Anthropic through Claude Code. Use synthetic cases only.
- Every turn is a fresh `claude -p` call with the whole transcript, so long sessions cost more of the weekly allowance and take about 10–70 seconds per turn.
- Token usage is estimated from character counts (about 3.5 characters per token) so Hermes can budget context and analyst summaries. It is not a billing figure, and Hermes cannot enforce a spending ceiling on this route.
- Delegated workers use the delegation model (Sonnet). A brief containing `[council-reviewer]` runs on Opus instead, so the challenger differs from the analysts, but all are Claude models and are not independent providers.
