"""Networked quote check: figure matching, private-address refusal and the MCP surface (no real network)."""
import unittest

from council import mcp_server, web_mcp


class WebCheckTests(unittest.TestCase):
    def test_persian_digits_and_separators_match(self):
        html = "<html><script>var x=1</script><p>قیمت شکر ۱۲۵٬۰۰۰ تومان در ۲۹ آذر ۱۴۰۵</p></html>"
        found = web_mcp.find(web_mcp.page_text(html), ["125,000", "125000", "130,000", "29 آذر 1405"])
        self.assertEqual([f["found"] for f in found], [True, True, False, True])
        self.assertIn("125000", found[0]["context"])
        self.assertNotIn("var x", web_mcp.page_text(html))

    def test_private_and_bad_urls_are_refused(self):
        for url in ("http://127.0.0.1:8642/v1/models", "http://localhost/", "file:///etc/passwd", "ftp://example.com/x"):
            with self.assertRaises(ValueError):
                web_mcp.verify_quote(dict(op="verify_quote", url=url, figures=["1"]))
        with self.assertRaises(ValueError):
            web_mcp.verify_quote(dict(op="verify_quote", url="https://example.com", figures=[]))

    def test_hostile_pages_and_peers(self):
        import time
        start = time.monotonic()
        text = web_mcp.page_text("<script>" * 20000 + "x" * 100000)
        self.assertLess(time.monotonic() - start, 2)
        self.assertNotIn("x" * 10, text)
        self.assertEqual(web_mcp._decode("سلام".encode(), "no-such-charset"), "سلام")

        class Sock:
            closed = False
            def __init__(self, peer): self.peer = peer
            def getpeername(self): return (self.peer, 80)
            def close(self): self.closed = True
        private = Sock("10.1.2.3")
        with self.assertRaises(ValueError):
            web_mcp._check_peer(private)
        self.assertTrue(private.closed)
        web_mcp._check_peer(Sock("93.184.215.14"))

    def test_read_page_validates_and_refuses_private(self):
        for bad in (dict(url="http://192.168.1.1/"), dict(url="https://example.com", max_chars=10), dict(url="https://example.com", extra=1),
                    dict(url="https://example.com/?q=" + "a" * 500), dict(url="https://example.com", max_chars=30000)):
            with self.assertRaises(ValueError):
                web_mcp.read_page(dict(op="read_page", **bad))

    def test_served_as_its_own_mcp_tool_set(self):
        listed = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                                   tools=web_mcp.TOOLS, required=web_mcp.REQUIRED, server="council-web")
        self.assertEqual(sorted(t["name"] for t in listed["result"]["tools"]),
                         ["fetch_series", "fetch_table", "read_page", "read_pdf", "verify_quote"])
        refused = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                     "params": {"name": "verify_quote", "arguments": {"url": "http://10.0.0.1/", "figures": ["1"]}}},
                                    tools=web_mcp.TOOLS, required=web_mcp.REQUIRED)
        self.assertTrue(refused["result"]["isError"])


class DataToolTests(unittest.TestCase):
    def test_classify_walls_and_empty_pages(self):
        self.assertEqual(web_mcp.classify("")[0], "silent")
        self.assertEqual(web_mcp.classify("Attention Required! Verify you are human " + "x" * 300)[0], "blocked")
        self.assertEqual(web_mcp.classify("Please enable JavaScript to continue " + "x" * 300)[0], "silent")
        self.assertEqual(web_mcp.classify("Gold net long 107,000 contracts " + "x" * 300, expect="107,000")[0], "success")
        self.assertEqual(web_mcp.classify("Gold net long 99,000 contracts " + "x" * 300, expect="107,000")[0], "silent")

    def test_series_csv_and_json(self):
        header, rows = web_mcp.parse_series(b"date,close\n2026-12-17,3650.5\n2026-12-18,3657.75\n")
        self.assertEqual(header, ["date", "close"])
        self.assertEqual(rows[-1], ["2026-12-18", "3657.75"])
        header, rows = web_mcp.parse_series(b'{"data": [{"d": "a", "v": 1}, {"d": "b", "v": 2}]}', "application/json")
        self.assertEqual(rows, [["a", "1"], ["b", "2"]])

    def test_tables(self):
        parser = web_mcp._Tables()
        parser.feed("<table><tr><th>Trader</th><th>Long</th></tr><tr><td>Managed money</td><td>131,231</td></tr></table>")
        self.assertEqual(parser.tables[0], [["Trader", "Long"], ["Managed money", "131,231"]])

    def test_tracked_fetch_asks_the_board_and_logs_the_outcome(self):
        import os, tempfile
        from unittest import mock
        from council import board
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/b.sqlite3"}):
            run = board.handle("start", dict(question="q", resolution="r", tier="quick"))["run_id"]
            need = board.handle("add_need", dict(run_id=run, title="t", question="q", serves="s", changes_if="c",
                                                 decisive=False, value=0.5, uncertainty=0.5))["need_id"]
            tool = web_mcp.TOOLS["read_page"][0]
            args = dict(url="https://blocked.example.com/p", run_id=run, need_id=need, level=1)
            with mock.patch.object(web_mcp, "fetch", side_effect=web_mcp.FetchFailure("HTTP 403", "blocked")):
                first = tool(dict(args))
            self.assertFalse(first["fetched"])
            self.assertEqual(first["outcome"], "blocked")
            second = tool(dict(args, url="https://blocked.example.com/other"))
            self.assertIn("circuit open", " ".join(second["refused"]))
            page = "Managed money net long 107,000 contracts in gold futures. " * 10
            with mock.patch.object(web_mcp, "fetch", return_value=("https://ok.example.com", 200, page)):
                ok = tool(dict(args, url="https://ok.example.com", level=2, expect="107,000"))
            self.assertEqual(ok["outcome"], "success")
            self.assertNotIn("_text", ok)
            with mock.patch.object(web_mcp, "fetch", return_value=("https://ok.example.com", 200, page)):
                plain = tool(dict(url="https://ok.example.com"))
            self.assertNotIn("_text", plain)


if __name__ == "__main__":
    unittest.main()
