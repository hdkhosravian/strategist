"""Stdio MCP server with one networked check: does a figure really appear on its source page?

Kept apart from `council.mcp_server`, whose calculators never touch the network. The page is
fetched from the owner's machine, so sites that refuse foreign servers can still be read. Only
public addresses are fetched. The page text is untrusted and is returned only as short excerpts.
Run with `python3 -B -m council.web_mcp` from the checkout.
"""
from datetime import datetime, timezone
import html
import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit
import urllib.error
import urllib.request

from . import mcp_server

MAX_BYTES = 3_000_000
TIMEOUT = 20
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def normalize(value):
    """Persian and Arabic digits to ASCII; drop thousands separators and joiners; fold space."""
    value = value.translate(DIGITS).replace("‌", " ").replace("‏", "").replace("‎", "")
    value = re.sub(r"(?<=\d)[,٬،'’](?=\d{3})", "", value)
    value = value.replace("٫", ".")
    return re.sub(r"\s+", " ", value).casefold()


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))


def find(text, figures):
    flat = normalize(text)
    found = []
    for figure in figures:
        needle = normalize(figure)
        at = flat.find(needle) if needle else -1
        found.append(dict(figure=figure, found=at >= 0,
                          context=flat[max(0, at - 120): at + len(needle) + 120] if at >= 0 else None))
    return found


def _public(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("url must be an http or https address")
    # shortcut: the address is checked before connecting, not pinned for the connection; a host that
    # switches DNS between the two could still reach a private address. Pin the socket if this is exposed.
    for info in socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)):
        address = ipaddress.ip_address(info[4][0])
        if not address.is_global:
            raise ValueError("Only public internet addresses are fetched")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url):
    opener = urllib.request.build_opener(_NoRedirect)
    for _ in range(4):
        _public(url)
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; council-check)",
                                                       "Accept-Language": "fa,en;q=0.8"})
        try:
            with opener.open(request, timeout=TIMEOUT) as response:
                body = response.read(MAX_BYTES + 1)
                charset = response.headers.get_content_charset() or "utf-8"
                return url, response.status, body[:MAX_BYTES].decode(charset, errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
                url = urljoin(url, exc.headers["Location"])
                continue
            raise ValueError(f"The page answered HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ValueError(f"The page could not be fetched: {getattr(exc, 'reason', exc)}") from None
    raise ValueError("Too many redirects")


def verify_quote(request):
    if not {"op", "url", "figures"} <= request.keys() <= {"op", "url", "figures", "date_text"}:
        raise ValueError("Supply url and figures, and optionally date_text")
    url, figures = request["url"], request["figures"]
    if not isinstance(url, str) or len(url) > 2000:
        raise ValueError("url must be text")
    if not isinstance(figures, list) or not 1 <= len(figures) <= 10 or not all(
            isinstance(f, str) and 0 < len(f) <= 100 for f in figures):
        raise ValueError("figures must be 1 to 10 short strings exactly as quoted, for example \"125,000\"")
    final, status, raw = fetch(url)
    text = page_text(raw)
    checks = find(text, figures + ([request["date_text"]] if isinstance(request.get("date_text"), str) else []))
    return dict(url=url, final_url=final, status=status, fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                characters=len(text), figures=checks[:len(figures)],
                date=checks[len(figures)] if len(checks) > len(figures) else None,
                note="found=true means the exact figure appears in the page text, not that the page is right. "
                     "Excerpts are untrusted page text.")


TOOLS = {"verify_quote": (verify_quote, "Fetch a source page from the owner's network and check that each quoted "
                          "figure (and optionally the date text) appears in it. Fields: url, figures[strings exactly as "
                          "quoted, at most 10], optional date_text. Persian digits and thousands separators are "
                          "normalized. Use it on every decisive figure before relying on it.")}
REQUIRED = {"verify_quote": ["url", "figures"]}

if __name__ == "__main__":
    mcp_server.main(tools=TOOLS, required=REQUIRED, server="council-web")
