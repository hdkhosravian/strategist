// Local OpenAI-compatible endpoint that answers with headless Claude Code (`claude -p`).
// Claude Code's own tools, MCP servers, settings and session storage are disabled, so the
// model can only return text or tool calls for Hermes to execute under Hermes's own policy.
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { randomUUID, timingSafeEqual } from "node:crypto";

const MODELS = { "claude-code-sonnet": "sonnet", "claude-code-opus": "opus", "claude-code-haiku": "haiku" };
const SCHEMA = JSON.stringify({
  type: "object",
  properties: {
    content: { type: "string" },
    tool_calls: {
      type: "array",
      items: {
        type: "object",
        properties: { name: { type: "string" }, arguments: { type: "object" } },
        required: ["name", "arguments"],
      },
    },
  },
  required: ["content", "tool_calls"],
});
const MAX_BODY = 8 * 1024 * 1024;

function text(content) {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) return content.map((p) => (p && p.type === "text" ? p.text : "")).join("");
  return content == null ? "" : JSON.stringify(content);
}

// Flatten an OpenAI chat request into one system prompt and one transcript.
export function render({ messages = [], tools = [] }) {
  const system = [];
  const turns = [];
  for (const m of messages) {
    if (m.role === "system" || m.role === "developer") system.push(text(m.content));
    else if (m.role === "tool") turns.push(`[tool result ${m.tool_call_id ?? ""}]\n${text(m.content)}`);
    else if (m.role === "assistant") {
      const body = text(m.content);
      if (body) turns.push(`[assistant]\n${body}`);
      for (const c of m.tool_calls ?? []) {
        turns.push(`[assistant tool call ${c.id}] ${c.function?.name} ${c.function?.arguments ?? "{}"}`);
      }
    } else turns.push(`[${m.role}]\n${text(m.content)}`);
  }
  const catalog = tools
    .filter((t) => t.type === "function" && t.function?.name)
    .map((t) => `- ${t.function.name}: ${t.function.description ?? ""}\n  parameters: ${JSON.stringify(t.function.parameters ?? {})}`);
  system.push(
    catalog.length
      ? "You are the model behind an agent runtime. Reply in the required JSON shape. " +
          "To call tools, list them in tool_calls with arguments matching the schema and leave content empty " +
          "unless you also have text for the user. Only these tools exist; you cannot run anything yourself:\n" +
          catalog.join("\n")
      : "Reply in the required JSON shape with tool_calls empty. You cannot run tools.",
  );
  turns.push("[instruction]\nWrite the next assistant turn.");
  return { system: system.join("\n\n"), prompt: turns.join("\n\n") };
}

// Map Claude's structured reply to an OpenAI chat completion.
export function completion(model, reply) {
  const calls = (reply.tool_calls ?? []).map((c) => ({
    id: "call_" + randomUUID().replace(/-/g, "").slice(0, 24),
    type: "function",
    function: { name: String(c.name), arguments: JSON.stringify(c.arguments ?? {}) },
  }));
  const message = { role: "assistant", content: reply.content || (calls.length ? null : "") };
  if (calls.length) message.tool_calls = calls;
  return {
    id: "chatcmpl-" + randomUUID(),
    object: "chat.completion",
    created: Math.floor(Date.now() / 1000),
    model,
    choices: [{ index: 0, message, finish_reason: calls.length ? "tool_calls" : "stop" }],
    usage: { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 },
  };
}

function ask(model, system, prompt) {
  const bin = process.env.CLAUDE_BIN || "claude";
  const dir = mkdtempSync(join(tmpdir(), "claude-shim-"));
  const file = join(dir, "system.txt");
  writeFileSync(file, system, { mode: 0o600 });
  const args = ["-p", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
    "--no-session-persistence", "--output-format", "json", "--model", model,
    "--json-schema", SCHEMA, "--system-prompt-file", file];
  return new Promise((resolve, reject) => {
    // Empty working directory: no CLAUDE.md or project files are discovered.
    const child = spawn(bin, args, { cwd: dir, stdio: ["pipe", "pipe", "pipe"] });
    let out = "", err = "";
    const timer = setTimeout(() => child.kill("SIGTERM"), Number(process.env.SHIM_TIMEOUT_MS || 280000));
    child.stdout.on("data", (d) => (out += d));
    child.stderr.on("data", (d) => (err += d));
    child.on("error", reject);
    child.on("close", (code) => {
      clearTimeout(timer);
      rmSync(dir, { recursive: true, force: true });
      try {
        const result = JSON.parse(out);
        if (code !== 0 || result.is_error || !result.structured_output) throw new Error(result.result || "no structured output");
        resolve(result.structured_output);
      } catch (e) {
        reject(new Error(`claude exited ${code}: ${String(e.message || e).slice(0, 300)} ${err.slice(0, 300)}`));
      }
    });
    child.stdin.end(prompt);
  });
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, { "content-type": "application/json", ...headers });
  res.end(typeof body === "string" ? body : JSON.stringify(body));
}

export function server() {
  const key = process.env.SHIM_KEY;
  return createServer((req, res) => {
    if (key) {
      const given = Buffer.from(req.headers.authorization ?? "");
      const want = Buffer.from(`Bearer ${key}`);
      if (given.length !== want.length || !timingSafeEqual(given, want)) return send(res, 401, { error: { message: "unauthorized" } });
    }
    if (req.method === "GET" && req.url.startsWith("/v1/models")) {
      return send(res, 200, { object: "list", data: Object.keys(MODELS).map((id) => ({ id, object: "model", owned_by: "local" })) });
    }
    if (req.method !== "POST" || !req.url.startsWith("/v1/chat/completions")) return send(res, 404, { error: { message: "not found" } });
    let raw = "";
    req.on("data", (d) => {
      raw += d;
      if (raw.length > MAX_BODY) req.destroy();
    });
    req.on("end", async () => {
      let body;
      try { body = JSON.parse(raw); } catch { return send(res, 400, { error: { message: "invalid JSON" } }); }
      const model = MODELS[body.model] ? body.model : "claude-code-sonnet";
      try {
        const { system, prompt } = render(body);
        const result = completion(model, await ask(MODELS[model], system, prompt));
        if (!body.stream) return send(res, 200, result);
        // Minimal stream: one delta chunk carrying the whole message, then the finish chunk.
        const { message, finish_reason } = result.choices[0];
        const delta = { role: "assistant", content: message.content ?? "" };
        if (message.tool_calls) delta.tool_calls = message.tool_calls.map((c, index) => ({ index, ...c }));
        const chunk = (choice) => `data: ${JSON.stringify({ id: result.id, object: "chat.completion.chunk", created: result.created, model, choices: [choice] })}\n\n`;
        res.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-cache" });
        res.end(chunk({ index: 0, delta, finish_reason: null }) + chunk({ index: 0, delta: {}, finish_reason }) + "data: [DONE]\n\n");
      } catch (e) {
        send(res, 502, { error: { message: String(e.message || e) } });
      }
    });
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const port = Number(process.env.SHIM_PORT || 8787);
  server().listen(port, "127.0.0.1", () => console.log(`claude shim on http://127.0.0.1:${port}/v1`));
}
