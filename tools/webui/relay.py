"""Local relay between Open WebUI and the Hermes API server that makes the council visible.

Hermes streams `hermes.tool.progress` events and records every delegated worker, but an
OpenAI-style chat client shows only the final text. This relay turns that activity into chat
content while the turn runs: what the chair reads and searches, which analysts were dispatched,
each analyst finishing, and each analyst's full findings in a collapsible block.

It also prepends the owner's standing permissions from `<home>/webui-standing.md`, and strips
earlier activity blocks from the history so they are not sent back to the model.
Reads only; binds to 127.0.0.1. Standard library only.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.request

HOME = Path(os.environ.get("STRATEGIST_HOME", Path.home() / ".hermes-strategist"))
UPSTREAM = os.environ.get("HERMES_API", "http://127.0.0.1:8642")
PORT = int(os.environ.get("RELAY_PORT", "8643"))
LIVE = HOME / "cache/delegation/live"
# Invisible markers around the analyst panels (the chat would show an HTML comment as text).
START, END = "\u2063\u2062\u2063", "\u2063\u2064\u2063"
ICONS = {"skill_view": "📚", "skills_list": "📚", "web_search": "🔍", "web_extract": "📄",
         "delegate_task": "👥", "tool_search": "🧰", "tool_describe": "🧰"}


def strip_activity(text):
    """Remove earlier activity blocks so the model is not fed its own progress log."""
    if not isinstance(text, str):
        return text
    return re.sub(re.escape(START) + r".*?" + re.escape(END), "", text, flags=re.S).strip()


def prepare(body):
    """Drop old activity from the history and prepend the owner's standing permissions."""
    messages = [dict(m, content=strip_activity(m.get("content"))) if m.get("role") == "assistant" else m
                for m in body.get("messages", [])]
    standing = HOME / "webui-standing.md"
    if standing.is_file():
        messages = [{"role": "system", "content": standing.read_text(encoding="utf-8")}] + messages
    return dict(body, messages=messages)


def safe(text):
    """Make model and web-derived text inert before the chat renders it.

    Worker findings and answers can quote web pages. Raw HTML and markdown images would let
    a page make the browser fetch an attacker's URL, so "<" is escaped (no tag can form) and
    every "!" directly before "[" is removed (no image can form, however many are stacked).
    """
    text = re.sub(r"[\u2062-\u2064]", "", str(text))  # Never let content forge the markers.
    return re.sub(r"!+(?=\[)", "", text.replace("<", "&lt;"))


class AnswerFilter:
    """Applies `safe` to a stream, holding back trailing "!" that may precede "[" next chunk."""

    def __init__(self):
        self.held = ""

    def feed(self, text):
        text = self.held + text
        kept = text.rstrip("!")
        self.held = text[len(kept):]
        return safe(kept)

    def flush(self):
        rest, self.held = self.held, ""
        return rest


def role_of(goal):
    """Short analyst label: the text before the first colon or sentence end."""
    head = re.split(r"[:.\n]", goal.strip(), maxsplit=1)[0].strip()
    return safe(head[:80]) or "Analyst"


def render(value, depth=0):
    """Readable markdown for a worker's structured (JSON) findings."""
    pad = "  " * depth
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            label = str(key).replace("_", " ")
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}- **{label}**")
                lines.append(render(item, depth + 1))
            else:
                lines.append(f"{pad}- **{label}:** {item}")
        return "\n".join(lines)
    if isinstance(value, list):
        return "\n".join(render(item, depth) if isinstance(item, (dict, list)) else f"{pad}- {item}"
                         for item in value)
    return f"{pad}{value}"


def findings(text):
    try:
        return render(json.loads(text))
    except (ValueError, TypeError):
        return text


def worker_outputs(since):
    """Final text of each sub-agent session started after `since`, keyed by its goal text."""
    path = HOME / "state.db"
    if not path.is_file():
        return {}
    outputs = {}
    try:
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2) as db:
            sessions = db.execute("SELECT id FROM sessions WHERE source='subagent' AND started_at>=? "
                                  "ORDER BY started_at", (since,)).fetchall()
            for (sid,) in sessions:
                rows = db.execute("SELECT role, content FROM messages WHERE session_id=? ORDER BY id",
                                  (sid,)).fetchall()
                first = next((c for r, c in rows if r == "user" and c), "")
                # Some workers put the report in an earlier turn; show the fullest assistant text.
                last = max((c for r, c in rows if r == "assistant" and c), key=len, default="")
                if first and last:
                    outputs[first] = last
    except sqlite3.Error:
        return {}
    return outputs


def output_for(goal, outputs):
    # Manifests keep the first 500 characters of a goal; match on nearly all of them so two chats
    # running briefs with the same opening are not confused.
    key = goal.strip()[:480]
    return next((text for prompt, text in outputs.items() if key and key in prompt), None)


BOARD_RUNS = HOME / "board" / "runs"


def board_line(state):
    """One live line: needs by status, budget, blocked hosts."""
    needs = state.get("needs", {}).values()
    count = lambda *names: sum(1 for n in needs if n.get("status") in names)
    blocked = state.get("blocked") or []
    points = state.get("points") or {}
    desk = (f" · questions: {points['raised']} raised, {points['settled']} settled without you, {points['assumed']} assumed, "
            f"{points['for_owner']} for you") if points.get("raised", 0) > 0 else ""
    return (f"**Board** · {len(state.get('needs', {}))} needs: {count('answered')} answered, "
            f"{count('working', 'open', 'second_opinion')} in progress, {count('gap', 'unreachable')} gaps · "
            f"attempts {state.get('attempts', 0)}/{state.get('limit', 0)}"
            + (f" · blocked: {', '.join(blocked[:6])}" if blocked else "") + desk)


class Watcher:
    """Follows Hermes delegation manifests created during this request."""

    def __init__(self, emit):
        self.emit, self.start, self.round, self.blocks = emit, time.time(), 0, []
        self.seen, self.done, self.shown = {}, set(), set()
        self.board_seen, self.board_at = {}, 0.0
        self.known = set(os.listdir(LIVE)) if LIVE.is_dir() else set()
        self.stop = threading.Event()
        self.lock = threading.Lock()
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while not self.stop.wait(1.0):
            self.poll()

    def boards(self):
        """Board status files written during this request (deep runs)."""
        if not BOARD_RUNS.is_dir():
            return []
        found = []
        for path in BOARD_RUNS.glob("run-*.json"):
            try:
                if path.stat().st_mtime >= self.start - 5:
                    found.append((path, json.loads(path.read_text(encoding="utf-8"))))
            except (OSError, ValueError):
                continue
        return found

    def poll_board(self):
        if time.time() - self.board_at < 8:
            return
        for path, state in self.boards():
            line = board_line(state)
            if self.board_seen.get(path.name) != line:
                self.board_seen[path.name] = line
                self.board_at = time.time()
                self.emit(f"\n🗺️ {line}\n")

    def board_block(self):
        """The readable board map as a collapsible block at the end of a deep run."""
        blocks = []
        for path, _ in self.boards():
            try:
                text = path.with_suffix(".md").read_text(encoding="utf-8")
            except OSError:
                continue
            blocks.append(f"<details>\n<summary>🗺️ Investigation board</summary>\n\n{safe(text)}\n\n</details>\n")
        return blocks

    def poll(self):
        self.poll_board()
        if not LIVE.is_dir():
            return
        with self.lock:
            for name in sorted(set(os.listdir(LIVE)) - self.known):
                try:
                    manifest = json.loads((LIVE / name / "manifest.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                tasks = manifest.get("tasks", [])
                if name not in self.seen:
                    self.round += 1
                    self.seen[name] = self.round
                    roles = "".join(f"\n   ⏳ {role_of(t.get('goal', ''))}" for t in tasks)
                    self.emit(f"\n👥 **Round {self.round} · {len(tasks)} analyst"
                              f"{'s' if len(tasks) != 1 else ''} working in parallel**{roles}\n")
                for task in tasks:
                    key = (name, task.get("index"))
                    if task.get("status") in ("completed", "failed") and key not in self.done:
                        self.done.add(key)
                        mark = "✅" if task["status"] == "completed" else "⚠️"
                        self.emit(f"\n{mark} {role_of(task.get('goal', ''))} — {task['status']}\n")

    def details(self):
        """Queue a collapsible block of full findings for every finished analyst and preview it live."""
        self.poll()
        outputs = worker_outputs(self.start - 5)
        with self.lock:
            for name, number in sorted(self.seen.items(), key=lambda item: item[1]):
                try:
                    tasks = json.loads((LIVE / name / "manifest.json").read_text(encoding="utf-8"))["tasks"]
                except (OSError, ValueError, KeyError):
                    continue
                for task in tasks:
                    key = (name, task.get("index"))
                    text = output_for(task.get("goal", ""), outputs)
                    if key in self.shown or not text:
                        continue
                    self.shown.add(key)
                    role, body = role_of(task.get("goal", "")), safe(findings(text))
                    preview = " ".join(body.split())[:280]
                    self.emit(f"\n💬 {role}: {preview}…\n")
                    self.blocks.append(f"<details>\n<summary>🧑‍💼 Round {number} · {role}</summary>\n\n{body}\n\n</details>\n")


class Relay(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def forward(self, data=None):
        headers = {k: v for k, v in self.headers.items()
                   if k.lower() in ("authorization", "content-type", "accept", "idempotency-key")}
        return urllib.request.urlopen(urllib.request.Request(
            UPSTREAM + self.path, data=data, headers=headers, method=self.command), timeout=1800)

    def plain(self, data=None):
        try:
            with self.forward(data) as upstream:
                payload, status = upstream.read(), upstream.status
                kind = upstream.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as error:
            payload, status, kind = error.read(), error.code, error.headers.get("Content-Type", "application/json")
        except OSError as error:
            payload, status, kind = json.dumps({"error": {"message": str(error)}}).encode(), 502, "application/json"
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.headers.get("Origin"):
            return self.send_error(403)
        self.plain()

    def do_POST(self):
        if self.headers.get("Origin"):
            return self.send_error(403)
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if not self.path.startswith("/v1/chat/completions"):
            return self.plain(raw)
        try:
            body = prepare(json.loads(raw))
        except ValueError:
            return self.send_error(400)
        data = json.dumps(body, ensure_ascii=False).encode()
        if not body.get("stream"):
            return self.plain(data)
        self.stream(data)

    def stream(self, data):
        meta = {"id": "chatcmpl-relay", "created": int(time.time()), "model": "hermes-agent"}
        write_lock = threading.Lock()
        state = {"activity": False, "answer": False}

        def chunk(delta, finish=None):
            packet = dict(meta, object="chat.completion.chunk",
                          choices=[{"index": 0, "delta": delta, "finish_reason": finish}])
            with write_lock:
                self.wfile.write(f"data: {json.dumps(packet, ensure_ascii=False)}\n\n".encode())
                self.wfile.flush()

        def activity(text):
            # Open WebUI renders reasoning_content as a live "Thinking" block that collapses
            # when the answer starts.
            if state["answer"]:
                return
            if not state["activity"]:
                state["activity"] = True
                chunk({"reasoning_content": "🧭 **Council at work**\n"})
            chunk({"reasoning_content": text})

        def open_answer():
            watcher.details()
            blocks = watcher.blocks + watcher.board_block()
            if blocks:
                chunk({"content": f"{START}\n" + "\n".join(blocks) + f"\n{END}\n\n---\n\n"})
            state["answer"] = True

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        watcher = Watcher(activity)
        answer = AnswerFilter()
        labels = {}
        try:
            with self.forward(data) as upstream:
                event = None
                for line in upstream:
                    line = line.decode("utf-8", "replace").rstrip("\n")
                    if line.startswith("event:"):
                        event = line[6:].strip()
                        continue
                    if not line.startswith("data:"):
                        if not line:
                            event = None
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        item = json.loads(payload)
                    except ValueError:
                        continue
                    if event == "hermes.tool.progress":
                        tool, ident = item.get("tool", ""), item.get("toolCallId")
                        if item.get("status") == "running":
                            labels[ident] = item.get("label") or tool
                            if tool != "delegate_task":
                                name = tool.replace("mcp__council__", "calculator: ")
                                icon = "🧮" if "council" in tool or tool == "tool_call" else ICONS.get(tool, "🔧")
                                label = safe(str(item.get("label") or name).replace("\n", " ")[:160])
                                activity(f"\n{icon} {label}\n")
                        elif tool == "delegate_task":
                            watcher.details()
                        continue
                    for choice in item.get("choices", []):
                        delta = choice.get("delta") or {}
                        if delta.get("content"):
                            if not state["answer"]:
                                open_answer()
                            cleaned = answer.feed(delta["content"])
                            if cleaned:
                                chunk({"content": cleaned})
                        if choice.get("finish_reason"):
                            meta.update(id=item.get("id", meta["id"]))
        except (OSError, urllib.error.URLError) as error:
            state["answer"] = True
            chunk({"content": f"\n\n⚠️ Council connection failed: {error}"})
        finally:
            watcher.stop.set()
        if not state["answer"]:
            open_answer()
        if answer.held:
            chunk({"content": answer.flush()})
        chunk({}, "stop")
        with write_lock:
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Relay)
    print(f"council relay on http://127.0.0.1:{PORT} -> {UPSTREAM}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
