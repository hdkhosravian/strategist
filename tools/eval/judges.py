"""Judges for benchmark answers from two model families, through the owner's own logins and without tools.

The council's answers are written by Claude, so a Claude judge may favour them: in published tests every judge
ranked its own family higher, and hiding the author changed little. The headline score therefore comes from the
other family (GPT, through the Codex CLI and its ChatGPT login); Claude's marks are shown beside it, and the
difference is the visible bias. Synthetic cases only: the text goes to the judge's provider.
"""
import json
import os
import subprocess
import tempfile

FAMILIES = ("gpt", "claude")


def parse(text):
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def _claude(prompt, folder):
    done = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "medium", "--output-format", "json", "--tools", "",
                           "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"],
                          input=prompt, capture_output=True, text=True, timeout=600, check=True, cwd=folder)
    return json.loads(done.stdout)["result"]


def _gpt(prompt, folder):
    out = os.path.join(folder, "reply.txt")
    subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--ignore-user-config",
                    "--ignore-rules", "-c", 'model_reasoning_effort="medium"', "-c", 'web_search="disabled"', "-C", folder,
                    "-o", out, "-"], input=prompt, capture_output=True, text=True, timeout=600, check=True)
    with open(out, encoding="utf-8") as handle:
        return handle.read()


def ask(family, prompt):
    """One judge call that must answer with a JSON object; one retry for a broken reply."""
    call = {"claude": _claude, "gpt": _gpt}[family]
    for attempt in (1, 2):
        with tempfile.TemporaryDirectory() as folder:
            try:
                return parse(call(prompt, folder))
            except (ValueError, OSError, subprocess.SubprocessError):
                if attempt == 2:
                    raise
