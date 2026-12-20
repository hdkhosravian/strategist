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
        self.assertEqual(sorted(t["name"] for t in listed["result"]["tools"]), ["read_page", "verify_quote"])
        refused = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                     "params": {"name": "verify_quote", "arguments": {"url": "http://10.0.0.1/", "figures": ["1"]}}},
                                    tools=web_mcp.TOOLS, required=web_mcp.REQUIRED)
        self.assertTrue(refused["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
