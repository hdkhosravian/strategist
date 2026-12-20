"""Stdio MCP calculators for the chair. Spawns the server; no Hermes or network."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def session(*messages):
    lines = "".join(json.dumps(m) + "\n" for m in messages)
    out = subprocess.run([sys.executable, "-B", "-m", "council.mcp_server"], input=lines,
                         capture_output=True, text=True, cwd=ROOT, timeout=30, check=True).stdout
    return [json.loads(line) for line in out.splitlines()]


def call(ident, name, arguments):
    return {"jsonrpc": "2.0", "id": ident, "method": "tools/call",
            "params": {"name": name, "arguments": arguments}}


S006 = dict(unit="unit", owner_margin=18, partner_margin=6, owner_cost=100, fee=12, rebate=4,
            threshold=5, owner_outside=0, partner_outside=0,
            responses=[dict(name="effort", cost=15, outcomes=[dict(paid=5, probability=1)]),
                       dict(name="coast", cost=0, outcomes=[dict(paid=3, probability=1)])])


class McpServer(unittest.TestCase):
    def test_handshake_listing_and_calculations(self):
        replies = session(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            call(3, "partnership", S006),
            call(4, "capacity", dict(hours=45, fixed=15, onboarding=6, support=2, active=0, target=20, months=8)),
            call(5, "capacity", dict(hours=45)),
            call(6, "record", dict(body="x")),
            {"jsonrpc": "2.0", "id": 7, "method": "resources/list"})
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "council")
        names = {t["name"] for t in replies[1]["result"]["tools"]}
        self.assertIn("partnership", names)
        self.assertIn("coverage", names)
        self.assertIn("scenarios", names)
        self.assertFalse(names & {"record", "create", "forget", "advise", "preview"})
        s006 = json.loads(replies[2]["result"]["content"][0]["text"])
        self.assertEqual(s006["best_responses"], ["effort"])
        self.assertEqual((s006["responses"]["effort"]["owner"], s006["responses"]["effort"]["partner"]), ("-2", "7"))
        self.assertEqual(s006["status"], "decline")
        s008 = json.loads(replies[3]["result"]["content"][0]["text"])
        self.assertEqual((s008["additions"], s008["active"]), ([5, 3, 2, 1, 1, 1, 0], 13))
        self.assertTrue(replies[4]["result"]["isError"])
        self.assertIn("Expected: Monthly onboarding", replies[4]["result"]["content"][0]["text"])
        tools = {t["name"]: t for t in replies[1]["result"]["tools"]}
        self.assertIn("obligations", tools["cash"]["inputSchema"]["required"])
        example = json.loads(tools["cash"]["description"].split("Example: ")[1].split(". Outflows")[0])
        cash = session(call(1, "cash", example))[0]["result"]
        self.assertFalse(cash["isError"])
        self.assertEqual(json.loads(cash["content"][0]["text"])["closing"], 600)
        self.assertTrue(replies[5]["result"]["isError"])  # Journal operations are not exposed.
        self.assertEqual(replies[6]["error"]["code"], -32601)
