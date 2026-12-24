"""Measured data for a question, read and computed by code before the analysts start.

A desk returns sections: dict(topic, url, observed, text). Fields without a desk still get the specialist's checks and
the case arithmetic (calc.py); a desk is added where a free data source answers the same questions again and again.
"""
import json
import math
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from . import market_desk, web_mcp

PORTWATCH = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?where=portname%3D%27{}%27"
             "&outFields=date,n_total,n_tanker&orderByFields=date%20DESC&resultRecordCount=800&f=json")
STRAITS = {"Strait of Hormuz": r"iran|hormuz|persian gulf|ایران|هرمز|خلیج فارس", "Bab el-Mandeb Strait": r"yemen|houthi|red sea|یمن|حوثی|دریای سرخ",
           "Suez Canal": r"suez|egypt|سوئز", "Taiwan Strait": r"taiwan|تایوان", "Bosporus Strait": r"ukrain|black sea|turk|اوکراین|دریای سیاه|ترکیه",
           "Malacca Strait": r"malacca|south china sea|مالاکا", "Panama Canal": r"panama|پاناما"}
TGJU = "https://api.tgju.org/v1/market/indicator/summary-table-data/{}?lang=fa&order_dir=desc&start=0&length=800"
RIAL = {"price_dollar_rl": "Free-market US dollar in Iran, rials", "sekee": "Emami gold coin in Iran, rials",
        "geram18": "One gram of 18-carat gold in Iran, rials"}
CPI = "https://api.worldbank.org/v2/country/IRN/indicator/FP.CPI.TOTL.ZG?format=json&per_page=5"
CRISIS_FUNDS = ("XLE", "USO", "GLD", "ITA", "SPY", "UUP")
NAMES = dict(market_desk.FUNDS, ITA="aerospace and defence shares")


def _json(url):
    return json.loads(market_desk._get(url))


def _section(topic, url, observed, lines):
    return dict(topic=topic, url=url, observed=str(observed)[:10], text="\n".join(lines))


def shipping(strait):
    rows = sorted((f["attributes"] for f in _json(PORTWATCH.format(quote(strait)))["features"]), key=lambda r: r["date"])
    mean = lambda key, part: statistics.mean(r[key] or 0 for r in part)
    last = datetime.fromisoformat(rows[-1]["date"])
    year_ago = [r for r in rows if abs((last - timedelta(days=365) - datetime.fromisoformat(r["date"])).days) <= 15]
    lines = [f"Ships through the {strait}, counted by satellite signals (IMF PortWatch), to {rows[-1]['date']}: last 7 days {mean('n_total', rows[-7:]):.0f} a day, of "
             f"them {mean('n_tanker', rows[-7:]):.0f} tankers; 30 days before that {mean('n_total', rows[-37:-7]):.0f} ({mean('n_tanker', rows[-37:-7]):.0f} tankers)."]
    if year_ago:
        lines.append(f"The same weeks a year earlier: {mean('n_total', year_ago):.0f} a day, {mean('n_tanker', year_ago):.0f} tankers. "
                     f"Middle day of the whole record since {rows[0]['date']}: {statistics.median(r['n_total'] for r in rows):.0f}.")
    lines.append("Ships that switch their signal off are not counted, so a low number can also mean hidden traffic.")
    months = {}
    for r in rows:
        months.setdefault(r["date"][:7], []).append(r["n_total"] or 0)
    lines.append("Daily mean by month: " + ", ".join(f"{m} {statistics.mean(v):.0f}" for m, v in list(months.items())[-13:]) + ".")
    return _section(f"Ship traffic, {strait}", PORTWATCH.format(quote(strait)), rows[-1]["date"], lines)


def crisis_markets(today):
    with ThreadPoolExecutor(6) as pool:
        histories = dict(zip(CRISIS_FUNDS, pool.map(lambda t: _quiet(market_desk.fund_history, t, 10, today), CRISIS_FUNDS)))
    lines, newest = [], ""
    for ticker, bars in histories.items():
        if not bars or len(bars) < 130:
            continue
        close, newest = [b[4] for b in bars], max(newest, bars[-1][0])
        usual = statistics.stdev(math.log(b / a) for a, b in zip(close[-121:], close[-120:]))
        size = lambda n: math.log(close[-1] / close[-1 - n]) / (usual * math.sqrt(n))
        lines.append(f"- {NAMES[ticker]} ({ticker}): 5 days {close[-1] / close[-6] - 1:+.1%} ({size(5):+.1f} usual moves), 20 days {close[-1] / close[-21] - 1:+.1%} "
                     f"({size(20):+.1f}), 60 days {close[-1] / close[-61] - 1:+.1%} ({size(60):+.1f}); volume of the last 5 days "
                     f"{statistics.mean(b[5] for b in bars[-5:]) / statistics.mean(b[5] for b in bars[-61:-1]):.2f} times usual.")
    if not lines:
        raise ValueError("no price history answered")
    long = {t: b for t, b in histories.items() if b and len(b) >= 1500}
    lines += ["The last 10 days beside the sharpest shocks of ten years (likeness 1 the same pattern, 0 unrelated, -1 the opposite):",
              *market_desk.shock_lines(market_desk.shocks(long), "energy shares")] if "XLE" in long else []
    return _section("What prices say about the danger", "https://www.nasdaq.com/market-activity/etf", newest, [
        "A move beyond about two usual moves is unusual. Rising oil, gold and defence shares together would show fear of a war; prices that "
        "stay calm contradict a story of imminent war.", *lines])


def rial_bars(name):
    """Days of a price in Iran as event_moves reads them: date, open, high, low, close. This source has no volume."""
    number = web_mcp._number
    return sorted((r[6].replace("/", "-"), number(r[0]), number(r[2]), number(r[1]), number(r[3]), 1) for r in _json(TGJU.format(name))["data"] if number(r[3]))


def rial(name):
    rows = sorted((datetime.strptime(r[6], "%Y/%m/%d").date(), web_mcp._number(r[3])) for r in _json(TGJU.format(name))["data"])
    rows = [r for r in rows if r[1]]
    last_day, last = rows[-1]
    past = lambda days: next(v for d, v in reversed(rows) if d <= last_day - timedelta(days=days))
    moves = [math.log(b[1] / a[1]) for a, b in zip(rows[-61:], rows[-60:])]
    return _section(RIAL[name], f"https://www.tgju.org/profile/{name}", last_day, [
        f"{RIAL[name]}: {last:,.0f} on {last_day}; 30 days {last / past(30) - 1:+.1%}, 90 days {last / past(90) - 1:+.1%}, 180 days {last / past(180) - 1:+.1%}, "
        f"one year {last / past(365) - 1:+.1%}, "
        f"two years {last / past(730) - 1:+.1%}. A usual day moves {statistics.stdev(moves):.1%}. Highest in the record {max(v for _, v in rows):,.0f}."])


def inflation():
    rows = [(r["date"], r["value"]) for r in _json(CPI)[1] if r["value"] is not None]
    return _section("Consumer inflation in Iran, yearly", CPI, f"{rows[0][0]}-12-31", [
        "World Bank, change of consumer prices in a year: " + ", ".join(f"{y} {v:.0f} %" for y, v in rows) + "."])


def _quiet(build, *args):
    try:
        return build(*args)
    except (web_mcp.FetchFailure, ValueError, KeyError, TypeError, IndexError, ArithmeticError, StopIteration, statistics.StatisticsError):
        return None


def measure(frame, question, now=None):
    """dict(sections, missing) for this question, or None when no desk fits it."""
    now, fields = now or datetime.now(timezone.utc), {frame.get("field"), frame.get("also")}
    text = " ".join([question, frame.get("event") or "", *(frame.get("terms_en") or []), *(frame.get("terms_fa") or [])]).casefold()
    jobs = {}
    if "markets" in fields:
        jobs["markets"] = lambda: market_desk.report(text, now)
    if "geopolitics" in fields:
        jobs["crisis markets"] = lambda: crisis_markets(now.date())
        jobs.update({name: (lambda n=name: shipping(n)) for name, words in STRAITS.items() if re.search(words, text)})
    if "iran_economy" in fields or ({"law", "business"} & fields and re.search(r"iran|ایران|تومان|ریال|تهران", text)):
        jobs.update({RIAL[name]: (lambda n=name: rial(n)) for name in RIAL})
        jobs["Iran inflation"] = inflation
    if not jobs:
        return None
    with ThreadPoolExecutor(len(jobs)) as pool:
        found = dict(zip(jobs, pool.map(lambda job: _quiet(job), jobs.values())))
    sections, missing = [], [name for name, result in found.items() if not result]
    for result in filter(None, found.values()):
        sections += result.get("sections", [result])
        missing += result.get("missing", [])
    return dict(sections=sections, missing=missing) if sections else None


def event_section(events, frame, question, today):
    """How the market of the question moved on the dates of the events that the research found."""
    market = market_desk.market_of(question + " " + " ".join(frame.get("terms_en") or []))
    funds = [market_desk.MARKETS[market]["fund"]] if market and "markets" in (frame.get("field"), frame.get("also")) else ["USO", "GLD"]
    histories = [(NAMES[fund], _quiet(market_desk.fund_history, fund, 3, today), True) for fund in funds]
    if "iran_economy" in (frame.get("field"), frame.get("also")):
        histories.append((RIAL["price_dollar_rl"], _quiet(rial_bars, "price_dollar_rl"), False))
    lines = []
    for name, bars, traded in histories:
        for e in market_desk.event_moves(events, bars) if bars else []:
            later = "" if e["after_5"] is None else f", next 5 days {e['after_5']:+.1%}"
            volume = f", volume {e['volume']:.1f} times usual" if traded else ""
            lines.append(f"- {e['date']} {e['event'][:160]}: {name} {e['day']:+.1%} on {e['traded']} ({e['times_usual']:+.1f} usual moves{volume}){later}.")
    return _section("How the market moved on the dates of these events", "https://www.nasdaq.com/market-activity/etf", today, [
        "Below about two usual moves the event did not stand out from an ordinary day. Other news of the same day is not separated.", *lines]) if lines else None


def as_text(measured):
    parts = [f"### {s['topic']} (to {s['observed']}, {s['url']})\n{s['text']}" for s in measured["sections"]]
    return "\n".join(parts + ([f"Not available: {'; '.join(measured['missing'])}"] if measured["missing"] else []))
