"""Market desk: the calculations a trading desk makes before anybody writes an opinion.

For a question about a traded market the engine calls `report()` once, before the analysts start. It reads free public
data (daily prices with volume for ten years, hourly bars, the option chain, trader positions, volatility indices) and
computes trend, volume, indicators on several timeframes, the drivers of the move, related markets, options and
positioning. Models read the result; they never do this arithmetic themselves.

Every section is independent: a source that does not answer costs its own section and is named in `missing`.
"""
import json
import math
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from itertools import accumulate
from zoneinfo import ZoneInfo

from . import calc, series, web_mcp

NASDAQ = "https://api.nasdaq.com/api/quote/{}/{}?assetclass=etf&"
OKX = "https://www.okx.com/api/v5/market/{}?instId={}&bar={}&limit=300"
CFTC = ("https://publicreporting.cftc.gov/resource/72hh-3qpy.json?cftc_contract_market_code={}"
        "&$order=report_date_as_yyyy_mm_dd%20DESC&$limit=156")
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"

# fund = an exchange-traded fund that follows the market and has real volume and options; swap = a 24-hour contract.
# drivers explain the market; related markets confirm or contradict it. A fund that holds the same thing is no driver.
FUNDS = {"GLD": "gold", "SLV": "silver", "GDX": "gold miners", "PPLT": "platinum", "CPER": "copper", "USO": "crude oil", "XLE": "energy shares",
         "SPY": "US shares", "QQQ": "US technology shares", "TLT": "long US Treasuries", "TIP": "inflation-linked Treasuries (real yields, inverse)",
         "HYG": "high-yield credit", "UUP": "US dollar", "FXE": "euro", "FXY": "yen", "IBIT": "bitcoin"}
MARKETS = {
    "gold": dict(words=r"gold|xau|طلا|اونس", fund="GLD", swap="XAU-USDT-SWAP", cftc="088691", vol="GVZ", drivers=("TIP", "UUP", "SPY", "USO"),
                 related=("SLV", "GDX", "PPLT", "CPER", "TLT", "HYG", "FXY", "IBIT")),
    "silver": dict(words=r"silver|xag|نقره", fund="SLV", swap="XAG-USDT-SWAP", cftc="084691", vol=None, drivers=("GLD", "UUP", "CPER", "TIP"),
                   related=("GDX", "PPLT", "SPY", "TLT", "HYG", "IBIT")),
    "oil": dict(words=r"\boil\b|brent|\bwti\b|crude|نفت", fund="USO", swap=None, cftc="067651", vol="OVX", drivers=("UUP", "SPY", "CPER"),
                related=("XLE", "GLD", "TLT", "HYG")),
    "bitcoin": dict(words=r"bitcoin|\bbtc\b|بیت ?کوین", fund="IBIT", swap="BTC-USDT-SWAP", cftc=None, vol=None, drivers=("QQQ", "UUP", "TIP"),
                    related=("GLD", "SPY", "HYG", "TLT")),
    "us shares": dict(words=r"s&p|\bspx\b|\bspy\b|nasdaq|us stocks|بورس آمریکا", fund="SPY", swap=None, cftc=None, vol="VIX",
                      drivers=("TLT", "HYG", "UUP"), related=("QQQ", "GLD", "USO", "IBIT")),
    "euro": dict(words=r"\beur\b|eurusd|\beuro\b|یورو", fund="FXE", swap=None, cftc=None, vol=None, drivers=("TLT", "SPY", "USO"),
                 related=("UUP", "GLD", "FXY", "HYG")),
}


FUNDING = "https://www.okx.com/api/v5/public/funding-rate-history?instId={}&limit=400"
RUBIK = "https://www.okx.com/api/v5/rubik/stat/contracts/{}?ccy={}&period=1H"


def market_of(text):
    """The market a question is about: the one named first."""
    found = [(m.start(), name) for name, spec in MARKETS.items() for m in [re.search(spec["words"], text.casefold())] if m]
    return min(found)[1] if found else None


# ---- reading -------------------------------------------------------------------------------------------------------

def _get(url):
    for attempt in (1, 2):
        try:
            return web_mcp.fetch_raw(url)[3].decode("utf-8", "replace")
        except web_mcp.FetchFailure as exc:
            if attempt == 2 or exc.outcome != "transient":
                raise


def _float(cell):
    return web_mcp._number(str(cell).replace(",", ""))


def fund_history(ticker, years=10, today=None, asset="etf"):
    """Daily (date, open, high, low, close, volume), oldest first. Closes are not adjusted for dividends. asset: etf or stocks."""
    today = today or date.today()
    url = NASDAQ.format(ticker, "historical").replace("assetclass=etf", f"assetclass={asset}") + f"limit=4000&fromdate={today - timedelta(days=round(years * 365.25))}&todate={today}"
    rows = json.loads(_get(url))["data"]["tradesTable"]["rows"]
    bars = []
    for r in rows:
        numbers = [_float(r[k]) for k in ("open", "high", "low", "close", "volume")]
        if None not in numbers and min(numbers[:4]) > 0:
            bars.append((datetime.strptime(r["date"], "%m/%d/%Y").date().isoformat(), *numbers))
    return sorted(bars)


def swap_bars(name, bar):
    """Finished bars (UTC start, open, high, low, close, volume in ounces or coins), oldest first."""
    rows = json.loads(_get(OKX.format("candles", name, bar)))["data"]
    return sorted((datetime.fromtimestamp(int(r[0]) / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M"), *map(float, r[1:5]), float(r[6]))
                  for r in rows if r[-1] == "1")


def hour_history(symbol, days=365, now=None):
    """(finished hourly bars of the last `days`, address of the source), oldest first: the USDT perpetual on OKX, else Binance spot."""
    base = re.fullmatch(r"([A-Z0-9]{2,15}?)-?USDT(-SWAP)?", str(symbol).upper())
    if not base:
        raise ValueError("symbol must be a USDT pair such as BTCUSDT")
    hour = int(now or datetime.now(timezone.utc).timestamp()) // 3600 * 3600       # the bar that began here is still open
    if (base[1], days, hour) in _histories:
        return _histories[base[1], days, hour]
    stamp = lambda ms: datetime.fromtimestamp(int(ms) / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M")

    def pages(size, address, rows):
        starts = range(hour - days * 86400, hour, size * 3600)
        with ThreadPoolExecutor(max_workers=4) as pool:
            got = [r for page in pool.map(lambda s: rows(json.loads(_get(address(s, min(hour, s + size * 3600))))), starts) for r in page]
        found = {stamp(r[0]): (stamp(r[0]), *map(float, r[1:6])) for r in got if hour - days * 86400 <= int(r[0]) // 1000 < hour}
        if len(found) < days * 24 * 0.9:
            raise ValueError(f"only {len(found)} hourly bars in {days} days")
        return sorted(found.values())
    swap = f"https://www.okx.com/api/v5/market/history-candles?instId={base[1]}-USDT-SWAP&bar=1H"
    spot = f"https://data-api.binance.vision/api/v3/klines?symbol={base[1]}USDT&interval=1h"
    try:
        result = pages(300, lambda a, b: f"{swap}&after={b * 1000}&limit=300", lambda page: [r for r in page["data"] if r[-1] == "1"]), swap
    except (web_mcp.FetchFailure, ValueError, KeyError, IndexError, TypeError):
        result = pages(1000, lambda a, b: f"{spot}&startTime={a * 1000}&endTime={b * 1000 - 1}&limit=1000", lambda page: page), spot
    _histories.clear()                              # one year of one market at a time
    _histories[base[1], days, hour] = result
    return result


_histories = {}


def funding_history(symbol):
    """(time in ms, rate as a share) of the last three months on OKX, oldest first. Longs pay a positive rate."""
    base = re.fullmatch(r"([A-Z0-9]{2,15}?)-?USDT(-SWAP)?", str(symbol).upper())
    rows = json.loads(_get(FUNDING.format(f"{base[1]}-USDT-SWAP")))["data"]
    return sorted((int(r["fundingTime"]), float(r["fundingRate"])) for r in rows)


def _held(funding, hours):
    """What a long paid in funding, in percent, over a holding time at the mean rate."""
    gaps = [(b - a) / 3600000 for (a, _), (b, _) in zip(funding, funding[1:])]
    return statistics.mean(r for _, r in funding) * 100 * hours / statistics.median(gaps)


# ---- calculations --------------------------------------------------------------------------------------------------

def adx(bars, n=14):
    """(ADX, +DI, -DI) by Wilder's method."""
    if len(bars) < 2 * n + 1:
        return None
    ranges, plus, minus = [], [], []
    for (_, _, ph, pl, pc, _), (_, _, h, low, _, _) in zip(bars, bars[1:]):
        up, down = h - ph, pl - low
        ranges.append(max(h - low, abs(h - pc), abs(low - pc)))
        plus.append(up if up > down and up > 0 else 0.0)
        minus.append(down if down > up and down > 0 else 0.0)
    smooth = [sum(x[:n]) for x in (ranges, plus, minus)]
    strengths, di = [], (0.0, 0.0)
    for i in range(n - 1, len(ranges)):
        if i >= n:
            smooth = [s - s / n + x[i] for s, x in zip(smooth, (ranges, plus, minus))]
        di = tuple(100 * s / smooth[0] for s in smooth[1:]) if smooth[0] else (0.0, 0.0)
        strengths.append(100 * abs(di[0] - di[1]) / sum(di) if sum(di) else 0.0)
    value = sum(strengths[:n]) / n
    for s in strengths[n:]:
        value = (value * (n - 1) + s) / n
    return value, *di


def _rsi_series(close, n=14):
    out, gain, loss = [None] * len(close), 0.0, 0.0
    for i in range(1, len(close)):
        change = close[i] - close[i - 1]
        up, down = max(change, 0), max(-change, 0)
        gain, loss = (gain + up / n, loss + down / n) if i <= n else ((gain * (n - 1) + up) / n, (loss * (n - 1) + down) / n)
        if i >= n:
            out[i] = 100.0 if not loss else 100 - 100 / (1 + gain / loss)
    return out


def _mean_series(values, n):
    out, total = [None] * len(values), 0.0
    for i, v in enumerate(values):
        total += v - (values[i - n] if i >= n else 0)
        if i >= n - 1:
            out[i] = total / n
    return out


def _histogram_series(close):
    out = [None] * len(close)
    fast, slow = series.ema_series(close, 12), series.ema_series(close, 26)
    line = [a - b for a, b in zip(fast[-len(slow):], slow)] if slow else []
    signal = series.ema_series(line, 9) if line else []
    for k in range(1, len(signal or []) + 1):
        out[-k] = line[-k] - signal[-k]
    return out


def divergence(bars, span=60, side=3):
    """Whether the last two swing lows (or highs) of the price and of the RSI disagree."""
    strength = _rsi_series([b[4] for b in bars])
    start, notes = max(side, len(bars) - span), []
    for name, pick, column in (("low", min, 3), ("high", max, 2)):
        points = [i for i in range(start, len(bars) - side)
                  if bars[i][column] == pick(b[column] for b in bars[i - side:i + side + 1]) and strength[i] is not None]
        if len(points) < 2:
            continue
        a, b = points[-2:]
        price, rsi = bars[b][column] - bars[a][column], strength[b] - strength[a]
        if name == "low" and price < 0 < rsi:
            notes.append(f"bullish divergence (price low of {bars[b][0]} below that of {bars[a][0]}, RSI higher)")
        elif name == "high" and rsi < 0 < price:
            notes.append(f"bearish divergence (price high of {bars[b][0]} above that of {bars[a][0]}, RSI lower)")
    return "; ".join(notes) or "no divergence between price and RSI at the last two swings"


def volume_profile(bars, bins=40, share=0.7):
    """Volume by price: the busiest price and the range that holds 70 % of the volume. A bar's volume is spread over its range."""
    low, high = min(b[3] for b in bars), max(b[2] for b in bars)
    if high <= low:
        return None
    width, held = (high - low) / bins, [0.0] * bins
    for b in bars:
        first, last = min(bins - 1, int((b[3] - low) / width)), min(bins - 1, int((b[2] - low) / width))
        for i in range(first, last + 1):
            held[i] += b[5] / (last - first + 1)
    top = held.index(max(held))
    a = z = top
    while sum(held[a:z + 1]) < share * sum(held):
        below, above = held[a - 1] if a else -1, held[z + 1] if z < bins - 1 else -1
        a, z = (a - 1, z) if below >= above else (a, z + 1)
    middle = low + (top + 0.5) * width
    return dict(busiest=middle, value_low=low + a * width, value_high=low + (z + 1) * width)


def volume_facts(bars):
    """What volume says about the move of the last 20 days."""
    closes, volumes, last = [b[4] for b in bars], [b[5] for b in bars], bars[-20:]
    usual = statistics.mean(volumes[-61:-1])
    up = sum(b[5] for p, b in zip(bars[-21:], last) if b[4] > p[4])
    down = sum(b[5] for p, b in zip(bars[-21:], last) if b[4] < p[4])
    heavy = sum(1 for p, b in zip(bars[-26:], bars[-25:]) if b[4] < p[4] * 0.998 and b[5] > p[5])
    flow, balance = 0.0, [0.0]
    for p, b in zip(bars, bars[1:]):
        flow += b[5] if b[4] > p[4] else -b[5] if b[4] < p[4] else 0
        balance.append(flow)
    money = [((b[4] - b[3]) - (b[2] - b[4])) / (b[2] - b[3]) * b[5] if b[2] > b[3] else 0.0 for b in last]
    return dict(last_vs_usual=volumes[-1] / usual, five_day_vs_usual=statistics.mean(volumes[-5:]) / usual,
                up_down=up / down if down else None, distribution_days=heavy,
                balance_20=balance[-1] - balance[-21], price_20=closes[-1] / closes[-21] - 1,
                chaikin=sum(money) / sum(b[5] for b in last))


def signal_history(bars, horizons=(5, 20)):
    """For each indicator state that holds today: what followed the same state in the past, against all days.

    Neighbouring days are one episode, so the chance test counts episodes and not days."""
    close = [b[4] for b in bars]
    rsi, histogram = _rsi_series(close), _histogram_series(close)
    fifty, long, volume = _mean_series(close, 50), _mean_series(close, 200), _mean_series([b[5] for b in bars], 60)
    band = lambda x, edges: sum(x >= e for e in edges)
    known = lambda i: None not in (rsi[i], histogram[i], fifty[i], long[i], volume[i])
    states = {
        "RSI(14) in the same band (edges 30, 40, 50, 60, 70)": lambda i: band(rsi[i], (30, 40, 50, 60, 70)),
        "MACD histogram on the same side of zero": lambda i: histogram[i] > 0,
        "price on the same side of its 50-day average": lambda i: close[i] > fifty[i],
        "price on the same side of its 200-day average": lambda i: close[i] > long[i],
        "distance from the 200-day average in the same band (edges -10 %, 0, 10 %)": lambda i: band(close[i] / long[i] - 1, (-0.1, 0, 0.1)),
        "volume in the same band (edges 0.75 and 1.5 times the 60-day average)": lambda i: band(bars[i][5] / volume[i], (0.75, 1.5)),
        "all of: same side of both averages, same MACD side, same RSI half": lambda i: (close[i] > fifty[i], close[i] > long[i],
                                                                                       histogram[i] > 0, rsi[i] > 50),
    }
    today, out = len(bars) - 1, []
    if not known(today):
        return out
    for name, state in states.items():
        now, row = state(today), dict(state=name)
        for h in horizons:
            days = [i for i in range(200, len(bars) - h) if known(i)]
            hits = [i for i in days if state(i) == now]
            episodes, last = 0, -10 ** 9
            for i in hits:
                if i - last >= h:
                    episodes, last = episodes + 1, i
            if episodes < 5:
                row[h] = dict(episodes=episodes)
                continue
            rose = lambda chosen: sum(close[i + h] > close[i] for i in chosen) / len(chosen)
            usual, share = rose(days), rose(hits)
            z = (share - usual) / math.sqrt(usual * (1 - usual) / episodes) if 0 < usual < 1 else 0.0
            row[h] = dict(episodes=episodes, rose=share, usual=usual, median=statistics.median(close[i + h] / close[i] - 1 for i in hits),
                          beyond_chance=abs(z) >= 1.96)
        out.append(row)
    return out


def _solve(matrix, right):
    """Least squares needs only a small symmetric system: Gauss-Jordan elimination with pivoting."""
    rows = [list(m) + [r] for m, r in zip(matrix, right)]
    for i in range(len(rows)):
        pivot = max(range(i, len(rows)), key=lambda k: abs(rows[k][i]))
        if abs(rows[pivot][i]) < 1e-15:
            return None
        rows[i], rows[pivot] = rows[pivot], rows[i]
        rows[i] = [x / rows[i][i] for x in rows[i]]
        for k in range(len(rows)):
            if k != i:
                rows[k] = [x - rows[k][i] * y for x, y in zip(rows[k], rows[i])]
    return [r[-1] for r in rows]


def _aligned(histories):
    """Daily log returns of several histories on the days that all of them share; a split-sized jump is left out."""
    closes = [{b[0]: b[4] for b in bars} for bars in histories]
    days = sorted(set.intersection(*(set(c) for c in closes)))
    out = []
    for a, b in zip(days, days[1:]):
        moves = [math.log(c[b] / c[a]) for c in closes]
        if max(map(abs, moves)) < 0.35:
            out.append((b, moves))
    return out


def drivers(histories, window=120, spans=(20, 60, 120)):
    """How much of the market's move its drivers explain: regression on the last `window` days, then the move split up."""
    names, rows = list(histories), _aligned(list(histories.values()))
    fit = rows[-window:]
    if len(fit) < 60:
        return None
    X, y = [[1.0, *m[1:]] for _, m in fit], [m[0] for _, m in fit]
    k = len(X[0])
    beta = _solve([[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)], [sum(r[i] * v for r, v in zip(X, y)) for i in range(k)])
    if beta is None:
        return None
    mean = statistics.mean(y)
    left = sum((v - sum(b * x for b, x in zip(beta, r))) ** 2 for r, v in zip(X, y))
    moves = {}
    for n in spans:
        part = rows[-n:]
        if len(part) == n:
            total = sum(m[0] for _, m in part)
            shares = {name: beta[i] * sum(m[i] for _, m in part) for i, name in enumerate(names[1:], 1)}
            moves[n] = dict(since=part[0][0], total=total, by_driver=shares, unexplained=total - sum(shares.values()))
    return dict(days=len(fit), r_squared=1 - left / sum((v - mean) ** 2 for v in y), beta=dict(zip(names[1:], beta[1:])), moves=moves)


CONDITIONS = ("rsi_below", "rsi_above", "below_sma", "above_sma", "return_below_pct", "return_above_pct", "above_high", "below_low")


def condition_states(bars, condition):
    """For every bar whether the condition held at its close, from that bar and earlier ones only."""
    keys = [k for k in condition if k != "return_window"]
    if len(keys) != 1 or keys[0] not in CONDITIONS:
        raise ValueError(f"condition must have exactly one of {', '.join(CONDITIONS)}")
    key, value = keys[0], condition[keys[0]]
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{key} must be a number")
    close, above = [b[4] for b in bars], "above" in key
    if key.startswith("rsi"):
        known, limit = _rsi_series(close), [value] * len(close)
    elif key.startswith("return"):
        n = condition.get("return_window", 24)
        if type(n) is not int or not 1 <= n <= 1000:
            raise ValueError("return_window must be a whole number of hours from 1 to 1000")
        known, limit = [None if i < n else (c / close[i - n] - 1) * 100 for i, c in enumerate(close)], [value] * len(close)
    else:
        n = value
        if type(n) is not int or not 2 <= n <= 1000:
            raise ValueError(f"{key} must be a whole number of hours from 2 to 1000")
        known = close
        if key.endswith("sma"):
            limit = _mean_series(close, n)
        else:
            limit = [None if i < n else (max(b[2] for b in bars[i - n:i]) if above else min(b[3] for b in bars[i - n:i])) for i in range(len(bars))]
    return [None not in (k, x) and (k > x if above else k < x) for k, x in zip(known, limit)]


def count_trades(bars, side, stop_pct, target_pct, hours=48, cost_pct=0.12, condition=None):
    """How often a trade of this shape reached its target before its stop when it was entered at the close of past bars.

    The distances are kept in units of the average true range: today's percentages say how many, each past bar how large.
    A bar that touches both levels counts as a loss. The base rate takes every bar. A condition is counted on separate
    episodes: the next one starts after the last trade has ended, so its number is a number of cases."""
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in (stop_pct, target_pct, cost_pct)) or not (
            0 < stop_pct < 50 and 0 < target_pct < 100 and 0 <= cost_pct < 5):
        raise ValueError("stop_pct and target_pct must be percentages above 0, cost_pct at least 0")
    if type(hours) is not int or not 1 <= hours <= 240:
        raise ValueError("hours must be a whole number from 1 to 240")
    if len(bars) < 300 + hours:
        raise ValueError("too few bars for a count")
    ranges = [bars[0][2] - bars[0][3]] + [max(b[2] - b[3], abs(b[2] - a[4]), abs(b[3] - a[4])) for a, b in zip(bars, bars[1:])]
    atr = [statistics.mean(ranges[:14])] * len(bars)
    for i in range(14, len(bars)):
        atr[i] = (atr[i - 1] * 13 + ranges[i]) / 14
    states = condition_states(bars, condition) if condition else None
    sign, unit = (1 if side == "long" else -1), bars[-1][4] / 100 / atr[-1]
    near, far, cost = stop_pct * unit, target_pct * unit, cost_pct * unit           # in ATR of today
    reward, first = (target_pct - cost_pct) / (stop_pct + cost_pct), 200

    def trade(i):
        """(+1 target, -1 stop, 0 neither; bars held; result in units of the net loss at the stop)"""
        entry, a = bars[i][4], atr[i]
        for held, (_, _, high, low, _, _) in enumerate(bars[i + 1:i + 1 + hours], 1):
            up, down = ((high - entry), (entry - low)) if sign > 0 else ((entry - low), (high - entry))
            if down >= near * a:
                return -1, held, -1.0
            if up >= far * a:
                return 1, held, reward
        return 0, hours, (sign * (bars[i + hours][4] - entry) / a - cost) / (near + cost)

    def summary(found):
        n = len(found)
        share = lambda kind: round(sum(f[0] == kind for f in found) / n, 4)
        return dict(target_first=share(1), stop_first=share(-1), neither=share(0), mean_result_r=round(statistics.mean(f[2] for f in found), 3))
    entries = range(first, len(bars) - hours)
    every = [trade(i) for i in entries]
    moves = [((max(b[2] for b in part) - bars[i][4]) / atr[i], (bars[i][4] - min(b[3] for b in part)) / atr[i])
             for i in entries for part in [bars[i + 1:i + 1 + hours]]]
    with_us, against = (0, 1) if sign > 0 else (1, 0)
    base = dict(summary(every), entries=len(every), separate_windows=len(every) // hours,
                moved_target_distance=round(sum(m[with_us] >= far for m in moves) / len(moves), 4),
                moved_stop_distance=round(sum(m[against] >= near for m in moves) / len(moves), 4))
    out = dict(side=side, stop_pct=stop_pct, target_pct=target_pct, hours=hours, cost_pct=cost_pct, first=bars[0][0], last=bars[-1][0], bars=len(bars),
               stop_in_atr=round(near, 2), target_in_atr=round(far, 2), net_reward_to_risk=round(reward, 3), break_even=round(1 / (1 + reward), 4) if reward > -1 else None,
               base=base)
    if condition:
        found, free = [], 0
        for i in entries:
            if states[i] and i >= free:
                found.append(every[i - first])
                free = i + every[i - first][1]
        n, held = len(found), dict(rule=condition, episodes=len(found), true_now=states[-1])
        if n:
            wins = sum(f[0] == 1 for f in found)
            low, high = (calc.FUNCTIONS[name](wins, n) for name in ("share_low", "share_high"))
            held.update(summary(found), target_first_low=round(low, 4), target_first_high=round(high, 4),
                        cautious_expectation_r=round(low * reward - (1 - low), 3))
        held["verdict"] = ("sample too small (fewer than 30 episodes)" if n < 30 else
                           "better than the base rate beyond chance" if held["target_first_low"] > base["target_first"] else
                           "worse than the base rate beyond chance" if held["target_first_high"] < base["target_first"] else
                           "no better than the base rate: the difference is within chance")
        out["condition"] = held
    out["note"] = ("A rough check on one year, no proof. Entry at the close of a finished hour; a bar that touches both levels counts as a loss; "
                   "funding, gaps and slippage beyond cost_pct are not included. Entries of the base rate overlap: separate_windows says how many do not.")
    return out


def trade_test(request):
    """count_trades() on the past year of a symbol."""
    allowed = {"symbol", "side", "stop_pct", "target_pct", "hours", "cost_pct", "condition"}
    if not {"symbol", "side", "stop_pct", "target_pct"} <= request.keys() <= allowed or not isinstance(request.get("condition") or {}, dict):
        raise ValueError("Supply symbol, side, stop_pct and target_pct, and optionally hours, cost_pct and condition")
    bars, source = hour_history(request["symbol"])
    try:
        funding = round(_held(funding_history(request["symbol"]), request.get("hours", 48)) * (1 if request["side"] == "long" else -1), 4)
    except (web_mcp.FetchFailure, ValueError, KeyError, TypeError, ArithmeticError):
        funding = None
    return dict(count_trades(bars, **{k: v for k, v in request.items() if k != "symbol"}), symbol=request["symbol"], source=source, funding_pct=funding,
                funding_note="mean funding of the last three months over the longest holding time, in percent, a minus sign is income; not in the count: add it to cost_pct to count it")


# Set before any result was seen, one from each family: with the trend, against an extreme, with a break.
SHAPES = {"long": (dict(above_sma=200), dict(rsi_below=30), dict(above_high=48)), "short": (dict(below_sma=200), dict(rsi_above=70), dict(below_low=48))}


def shape_lines(bars, hours=48):
    """What a two-day trade of usual proportions did in the past year, both ways, plain and under three rules each."""
    ranges = [max(b[2] - b[3], abs(b[2] - a[4]), abs(b[3] - a[4])) / b[4] * 100 for a, b in zip(bars[-15:], bars[-14:])]
    stop = round(statistics.mean(ranges) * 4, 3)
    lines = [f"{bars[0][0]} to {bars[-1][0]}, {len(bars)} hourly bars. Stop {stop:g} % and target {stop * 1.5:g} % from the entry (4 and 6 average hourly ranges), "
             f"at most {hours} hours, costs 0.12 %. Six rules were counted, so one can stand out by luck. A rough check, no proof."]
    for side, rules in SHAPES.items():
        counts = [count_trades(bars, side, stop, stop * 1.5, hours, condition=rule) for rule in rules]
        b = counts[0]["base"]
        lines.append(f"- {side}, entered at any hour: target first {b['target_first']:.0%}, stop first {b['stop_first']:.0%}, neither {b['neither']:.0%}; of the settled ones "
                     f"{b['target_first'] / ((b['target_first'] + b['stop_first']) or 1):.0%} won and {counts[0]['break_even']:.0%} would break even; mean result {b['mean_result_r']:+.2f} R.")
        for c in (c["condition"] for c in counts):
            rates = f"target first {c['target_first']:.0%} (95 % range {c['target_first_low']:.0%} to {c['target_first_high']:.0%}), " if c["episodes"] else ""
            lines.append(f"  - {side} when {', '.join(f'{k} {v}' for k, v in c['rule'].items())}: {rates}{c['episodes']} separate episodes, {c['verdict']}; "
                         f"the rule is {'met' if c['true_now'] else 'not met'} now.")
    return lines


def move_lines(bars):
    """How far the price usually moves in a day and in two, how much it swings, and whether the last hour was busy."""
    close = [b[4] for b in bars]
    lines = [f"{bars[0][0]} to {bars[-1][0]}, {len(bars)} hourly bars. Size of the move from close to close, up or down alike: it says nothing about the direction."]
    for h in (24, 48):
        for label, part in (("the whole period", close), ("the last 90 days", close[-90 * 24 - h:])):
            sizes = sorted(abs(b / a - 1) * 100 for a, b in zip(part, part[h:]))
            lines.append(f"- {h} hours: half of all moves were under {statistics.median(sizes):.1f} %, four in five under {sizes[int(len(sizes) * 0.8)]:.1f} % ({label}).")
    days = close[::-1][::24][::-1]
    swings = [f"{n} days {statistics.stdev(math.log(b / a) for a, b in zip(days[-n - 1:], days[-n:])) * math.sqrt(365):.0%}" for n in (20, 30, 60, 90) if len(days) > n]
    lines.append(f"- Realised volatility, a year's rate from daily closes: {', '.join(swings)}.")
    same = statistics.mean(b[5] for b in bars[-1 - 24 * 20:-1:24])
    if same:
        lines.append(f"- Volume of the last finished hour: {bars[-1][5] / same:.2f} times the mean of the same hour on the 20 days before.")
    return lines


def crowd_lines(interest, ratio, funding):
    """Open contracts, accounts on each side and funding on OKX, one exchange out of several."""
    interest, ratio = (sorted((int(r[0]), float(r[1])) for r in rows) for rows in (interest, ratio))
    funding = sorted((int(r["fundingTime"]), float(r["fundingRate"])) for r in funding)
    rates = [r for _, r in funding]
    change = lambda n: f"{interest[-1][1] / interest[-1 - n][1] - 1:+.1%} in {n} hours"
    return [f"On OKX only; other exchanges can differ. Open contracts {interest[-1][1] / 1e9:.2f} billion dollars, {change(24)}, {change(72)}. The value in dollars also moves with the price.",
            f"{ratio[-1][1]:.2f} accounts long for each account short, against {ratio[-25][1]:.2f} a day before; at or above {sum(v <= ratio[-1][1] for _, v in ratio) / len(ratio):.0%} "
            f"of the last {len(ratio)} hours. Accounts are counted, not money.",
            f"Funding, last {rates[-1] * 100:+.4f} % per period, at or above {sum(r <= rates[-1] for r in rates) / len(rates):.0%} of the last {len(rates)} periods; at the mean rate "
            f"a long held for 48 hours paid {_held(funding, 48):.3f} % (a minus sign: received)."]


def _normal(x):
    return (1 + math.erf(x / math.sqrt(2))) / 2


def _black(forward, strike, years, vol, rate, call):
    d1 = (math.log(forward / strike) + vol * vol * years / 2) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    sign = 1 if call else -1
    return math.exp(-rate * years) * sign * (forward * _normal(sign * d1) - strike * _normal(sign * d2)), _normal(sign * d1)


def _implied(price, forward, strike, years, rate, call):
    low, high = 0.01, 3.0
    if not _black(forward, strike, years, low, rate, call)[0] < price < _black(forward, strike, years, high, rate, call)[0]:
        return None
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if _black(forward, strike, years, middle, rate, call)[0] < price else (low, middle)
    return (low + high) / 2


def options(chain, now, rate=0.045):
    """Per expiry: implied volatility at the money, 25-delta skew, expected move, put/call ratio, large strikes, and the smile."""
    out, group = [], None
    groups = {}
    for r in chain:
        if r.get("expirygroup"):
            group = datetime.strptime(r["expirygroup"], "%B %d, %Y").date()
        elif group and r.get("strike"):
            groups.setdefault(group, []).append({k: _float(r.get(k)) for k in (
                "strike", "c_Bid", "c_Ask", "p_Bid", "p_Ask", "c_Openinterest", "p_Openinterest", "c_Volume", "p_Volume")})
    for expiry, rows in sorted(groups.items()):
        years = ((datetime(expiry.year, expiry.month, expiry.day, 21, tzinfo=timezone.utc) - now).total_seconds()) / 31557600
        both = [r for r in rows if None not in (r["c_Bid"], r["c_Ask"], r["p_Bid"], r["p_Ask"]) and r["c_Bid"] > 0 and r["p_Bid"] > 0]
        if years < 2 / 365 or len(both) < 5:
            continue
        middle = lambda r, side: (r[f"{side}_Bid"] + r[f"{side}_Ask"]) / 2
        near = min(both, key=lambda r: abs(middle(r, "c") - middle(r, "p")))
        forward = near["strike"] + math.exp(rate * years) * (middle(near, "c") - middle(near, "p"))     # put-call parity
        smile = []
        for r in rows:                                               # only the out-of-the-money side is traded actively
            call = r["strike"] >= forward
            side = "c" if call else "p"
            bid, ask = r[f"{side}_Bid"], r[f"{side}_Ask"]
            if not bid or not ask or ask > 2.5 * bid:
                continue
            vol = _implied((bid + ask) / 2, forward, r["strike"], years, rate, call)
            if vol:
                smile.append((r["strike"], vol, call, _black(forward, r["strike"], years, vol, rate, call)[1]))
        calls, puts = [s for s in smile if s[2]], [s for s in smile if not s[2]]
        if len(calls) < 3 or len(puts) < 3:
            continue
        at = min(smile, key=lambda s: abs(s[0] - forward))[1]
        open_calls, open_puts = (sum(r[f"{s}_Openinterest"] or 0 for r in rows) for s in "cp")
        large = lambda s: [(r["strike"], int(r[f"{s}_Openinterest"] or 0)) for r in sorted(rows, key=lambda r: -(r[f"{s}_Openinterest"] or 0))[:3]]
        out.append(dict(expiry=expiry.isoformat(), years=years, forward=forward, at_the_money=at,
                        skew=min(puts, key=lambda s: abs(s[3] - 0.25))[1] - min(calls, key=lambda s: abs(s[3] - 0.25))[1],
                        move=at * math.sqrt(years), put_call=open_puts / open_calls if open_calls else None, open_interest=int(open_calls + open_puts),
                        volume=int(sum((r["c_Volume"] or 0) + (r["p_Volume"] or 0) for r in rows)),
                        call_strikes=large("c"), put_strikes=large("p"), smile=[(s[0], s[1]) for s in smile]))
    return out


def chance_above(expiry, level):
    """The chance, as option prices imply it, that the fund ends above `level` on this expiry (risk-neutral)."""
    vol = min(expiry["smile"], key=lambda s: abs(s[0] - level))[1]
    spread = vol * math.sqrt(expiry["years"])
    return _normal(math.log(expiry["forward"] / level) / spread - spread / 2)


def positions(rows):
    """Managed-money position of the weekly report against its own three years, and what followed similar positions."""
    weeks = sorted((r["report_date_as_yyyy_mm_dd"][:10], *(float(r[k]) for k in (
        "m_money_positions_long_all", "m_money_positions_short_all", "open_interest_all"))) for r in rows)
    net = [long - short for _, long, short, _ in weeks]
    rank = lambda values: sum(v <= values[-1] for v in values) / len(values)
    # Holidays move the report day, and two reports can lie two days apart: compare with a report at least that much older.
    ago = lambda days: max(i for i, w in enumerate(weeks) if date.fromisoformat(w[0]) <= date.fromisoformat(weeks[-1][0]) - timedelta(days=days))
    week, quarter = ago(5), ago(90)
    return dict(through=weeks[-1][0], weeks=len(weeks), long=weeks[-1][1], short=weeks[-1][2], open_interest=weeks[-1][3], net=net[-1],
                net_rank=rank(net), short_rank=rank([w[2] for w in weeks]), interest_rank=rank([w[3] for w in weeks]),
                previous=weeks[week][0], net_change=net[-1] - net[week], interest_change=weeks[-1][3] - weeks[week][3],
                long_change=weeks[-1][1] - weeks[week][1], short_change=weeks[-1][2] - weeks[week][2],
                quarter=weeks[quarter][0], net_change_quarter=net[-1] - net[quarter], interest_change_quarter=weeks[-1][3] / weeks[quarter][3] - 1)


# Shock = the moves that must happen together. A minus sign: the fund falls.
SHOCKS = {"shares fall hard": ("-SPY",), "the dollar jumps": ("UUP",), "real yields jump": ("-TIP",), "oil jumps": ("USO",), "credit scare": ("-HYG",),
          "shares, long bonds and credit are sold together": ("-SPY", "-TLT", "-HYG"), "oil and gold jump while shares fall": ("USO", "GLD", "-SPY")}


def _spaced(order, gap, count):
    """The first `count` indexes of `order` that lie at least `gap` apart."""
    kept = []
    for i in order:
        if all(abs(i - k) >= gap for k in kept):
            kept.append(i)
            if len(kept) == count:
                break
    return kept


def shocks(histories, span=10, count=8):
    """What the first market did in the sharpest past shocks of each kind, and how much the last `span` days resemble them.

    The windows are chosen by the data, not from memory. `likeness` is the cosine between the present moves of all markets,
    each in units of its usual move, and the mean moves of the shock: 1 the same pattern, 0 unrelated, -1 the opposite.
    `strength` is the size of the present moves against the size of the shock's."""
    names, rows = list(histories), _aligned(list(histories.values()))
    if len(rows) < 1000:
        return []
    usual = [statistics.stdev(m[j] for _, m in rows) * math.sqrt(span) for j in range(len(names))]
    sums = [[sum(m[j] for _, m in rows[i - span + 1:i + 1]) for j in range(len(names))] for i in range(span - 1, len(rows))]
    scaled = [[x / u for x, u in zip(s, usual)] for s in sums]
    size, now, out = lambda v: math.sqrt(sum(x * x for x in v)), scaled[-1], []
    for name, legs in SHOCKS.items():
        tickers = [leg.lstrip("-") for leg in legs]
        if names[0] in tickers or not set(tickers) <= set(names):
            continue
        force = [min(z[names.index(t)] * (-1 if leg[0] == "-" else 1) for t, leg in zip(tickers, legs)) for z in scaled[:-span]]
        ends = _spaced(sorted(range(len(force)), key=lambda i: -force[i]), 2 * span, count)
        mean = [statistics.mean(scaled[i][j] for i in ends) for j in range(len(names))]
        during, after = [math.exp(sums[i][0]) - 1 for i in ends], [math.exp(sums[i + span][0]) - 1 for i in ends]
        out.append(dict(shock=name, windows=len(ends), rose=sum(d > 0 for d in during), median=statistics.median(during), worst=min(during), best=max(during),
                        after=statistics.median(after), dates=[rows[i + span - 1][0] for i in ends[:3]],
                        likeness=sum(a * b for a, b in zip(now, mean)) / (size(now) * size(mean)), strength=size(now) / size(mean)))
    return out


def alike(histories, horizons=(5, 20), count=25):
    """The past days whose whole state was closest to today's, and what the first market did after them, against all days."""
    names, rows = list(histories), _aligned(list(histories.values()))
    if len(rows) < 1000:
        return None
    paths = []
    for j in range(len(names)):
        level, path = 0.0, []
        for _, m in rows:
            level += m[j]
            path.append(level)
        paths.append(path)
    own, rsi = paths[0], _rsi_series([math.exp(x) for x in paths[0]])
    running = lambda values: [0.0, *accumulate(values)]
    squares, levels = running(m[0] ** 2 for _, m in rows), running(own)
    size = lambda i, n: math.sqrt((squares[i + 1] - squares[i + 1 - n]) / n)          # usual daily move of the last n days

    def state(i):
        return [own[i] - own[i - 5], own[i] - own[i - 20], own[i] - own[i - 60], own[i] - (levels[i + 1] - levels[i - 199]) / 200, rsi[i], size(i, 20) / size(i, 250),
                *(p[i] - p[i - n] for p in paths[1:] for n in (20, 60))]

    start, last = 250, len(rows) - 1
    states = {i: state(i) for i in range(start, len(rows))}
    scale = [statistics.pstdev(column) or 1.0 for column in zip(*states.values())]
    states = {i: [x / s for x, s in zip(v, scale)] for i, v in states.items()}
    usable = [i for i in states if i <= last - max(horizons)]
    distance = lambda i, k: math.dist(states[i], states[k])
    near = _spaced(sorted(usable, key=lambda i: distance(last, i)), 20, count)
    # How ordinary is today? The same mean distance for days spread over the history, each against days at least 20 away.
    typical = lambda i: statistics.mean(sorted(distance(i, k) for k in usable[::5] if abs(i - k) >= 20)[:10])
    sample = usable[::max(1, len(usable) // 100)]
    out = dict(days=len(rows), cases=len(near), dates=[rows[i][0] for i in near[:5]],
               stranger_than=sum(typical(i) < typical(last) for i in sample) / len(sample), after={})
    for h in horizons:
        results, usual = [math.exp(own[i + h] - own[i]) - 1 for i in near], [own[i + h] > own[i] for i in usable]
        share, base = sum(r > 0 for r in results) / len(results), sum(usual) / len(usual)
        z = (share - base) / math.sqrt(base * (1 - base) / len(results))
        ordered = sorted(results)
        out["after"][h] = dict(rose=share, usual=base, median=statistics.median(results), low=ordered[len(ordered) // 10], high=ordered[-1 - len(ordered) // 10],
                               beyond_chance=abs(z) >= 1.96)
    return out


def shock_lines(found, name, span=10):
    """The table of shocks in words, the closest to the present first."""
    return [f"- {s['shock']}: {name} rose in {s['rose']} of the {s['windows']} sharpest {span}-day cases, median {s['median']:+.1%} (worst {s['worst']:+.1%}, best {s['best']:+.1%}), "
            f"median {s['after']:+.1%} in the {span} days after; the last {span} days resemble it with {s['likeness']:+.2f}, at {s['strength']:.0%} of its size; sharpest cases ended "
            f"{', '.join(s['dates'])}." for s in sorted(found, key=lambda s: -s["likeness"])]


def big_days(bars, span=80, count=8):
    """The days that made the move of the last `span` days, largest first."""
    moves = [(b[0], math.log(b[4] / a[4]), b[5]) for a, b in zip(bars[-span - 1:], bars[-span:])]
    usual, volume = statistics.stdev(m for _, m, _ in moves), statistics.mean(v for _, _, v in moves)
    top = sorted(moves, key=lambda m: -abs(m[1]))[:count]
    return dict(since=moves[0][0], total=sum(m for _, m, _ in moves), of_these=sum(m for _, m, _ in top),
                days=[dict(date=d, move=m, times_usual=m / usual, volume=v / volume) for d, m, v in top])


def event_moves(events, bars):
    """How the market moved on the day of each dated event and over the next five days, in units of its usual daily move."""
    days, out = [b[0] for b in bars], []
    for event in events:
        i = next((k for k, day in enumerate(days) if day >= event["date"]), None)     # a weekend event trades on Monday
        if i is None or i < 61:
            continue
        moves = [math.log(b[4] / a[4]) for a, b in zip(bars[i - 61:i], bars[i - 60:i])]
        usual, day = statistics.stdev(moves), math.log(bars[i][4] / bars[i - 1][4])
        after = math.log(bars[i + 5][4] / bars[i][4]) if i + 5 < len(bars) else None
        out.append(dict(event, traded=days[i], day=day, times_usual=day / usual if usual else 0.0, after_5=after,
                        volume=bars[i][5] / statistics.mean(b[5] for b in bars[i - 60:i])))
    return out


# ---- the report ----------------------------------------------------------------------------------------------------

def _frame(name, bars, year):
    """One line of indicators for one timeframe."""
    high, low, close = [b[2] for b in bars], [b[3] for b in bars], [b[4] for b in bars]
    s = series.series_stats(dict(close=close, high=high, low=low, periods_per_year=year))
    show = lambda key: "n/a" if s.get(key) is None else f"{s[key]:,.6g}"
    trend, before = adx(bars), _histogram_series(close)[-4:]
    turn = "rising" if None not in before and before[-1] > before[0] else "falling"
    side = "" if trend is None else f"; ADX {trend[0]:.0f} (+DI {trend[1]:.0f}, -DI {trend[2]:.0f}: {'buyers' if trend[1] > trend[2] else 'sellers'} lead" \
        f"{', a real trend' if trend[0] >= 25 else ', a weak trend or a range'})"
    return (f"{name} ({len(bars)} bars to {bars[-1][0]}): last {close[-1]:,.6g}; averages 20/50/200 {show('sma_20')} / {show('sma_50')} / {show('sma_200')}; "
            f"RSI {show('rsi_14')}; MACD {show('macd')} against signal {show('macd_signal')}, histogram {turn}{side}; ATR {show('atr_14')}; "
            f"Bollinger {show('bollinger_lower')} to {show('bollinger_upper')}; {divergence(bars)}")


def report(text, now=None):
    """All sections for the market named in `text`, or None when no known market is named."""
    name = market_of(text)
    if name is None:
        return None
    spec, now = MARKETS[name], now or datetime.now(timezone.utc)
    fund, tickers = spec["fund"], (spec["fund"], *spec["drivers"], *spec["related"])
    chain_url = NASDAQ.format(fund, "option-chain") + (f"limit=6000&fromdate={now.date()}&todate={now.date() + timedelta(days=400)}"
                                                      "&excode=oprac&callput=callput&money=all&type=all")
    jobs = {ticker: (lambda t=ticker: fund_history(t, today=now.date())) for ticker in tickers}
    jobs["chain"] = lambda: json.loads(_get(chain_url))["data"]["table"]["rows"]
    if spec["swap"]:
        jobs.update({f"bars {bar}": (lambda b=bar: swap_bars(spec["swap"], b)) for bar in ("15m", "1H", "4H")})
        jobs["one year of hours"] = lambda: hour_history(spec["swap"], now=now.timestamp())
        if not spec["cftc"]:                       # no weekly report of trader positions: the exchange's own figures
            coin = spec["swap"].split("-")[0]
            jobs["crowd"] = lambda: [json.loads(_get(url))["data"] for url in (
                RUBIK.format("open-interest-volume", coin), RUBIK.format("long-short-account-ratio", coin), FUNDING.format(spec["swap"]))]
    if spec["cftc"]:
        jobs["positions"] = lambda: positions(json.loads(_get(CFTC.format(spec["cftc"]))))
    for index in filter(None, ("VIX", spec["vol"])):
        jobs[index] = lambda i=index: [_float(line.split(",")[-1]) for line in _get(CBOE.format(i)).splitlines()[1:] if line.strip()]
    got, missing = {}, []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for key, future in {key: pool.submit(job) for key, job in jobs.items()}.items():
            try:
                got[key] = future.result()
            except (web_mcp.FetchFailure, ValueError, KeyError, TypeError, IndexError) as exc:
                missing.append(f"{FUNDS.get(key, key)}: {type(exc).__name__} {str(exc)[:80]}")
    sections = []

    def add(topic, url, observed, lines):
        sections.append(dict(topic=topic, url=url, observed=str(observed)[:10], text="\n".join(lines)))

    def section(build):
        try:
            build()
        except (ValueError, KeyError, IndexError, TypeError, ArithmeticError, statistics.StatisticsError) as exc:
            missing.append(f"{build.__name__}: {type(exc).__name__} {str(exc)[:80]}")

    bars, page = got.get(fund) or [], f"https://www.nasdaq.com/market-activity/etf/{fund.lower()}/historical"
    hourly, four = got.get("bars 1H") or [], got.get("bars 4H") or []
    # Fund prices are turned into market prices with the hourly bar in which the US session closed on the fund's last day.
    close_hour = datetime.fromisoformat(f"{bars[-1][0]}T15:00").replace(tzinfo=ZoneInfo("America/New_York")).astimezone(timezone.utc) if bars else None
    match = [b[4] for b in hourly if close_hour and b[0] == close_hour.strftime("%Y-%m-%dT%H:%M")]
    scale = match[0] / bars[-1][4] if match else 1.0
    unit = f"{name} price (fund {fund} times {scale:.3f})" if match else f"price of the fund {fund}"
    price = lambda x: f"{x * scale:,.0f}" if x * scale >= 1000 else f"{x * scale:,.2f}"

    def trend():
        week = {}
        for b in bars:
            key = date.fromisoformat(b[0]).isocalendar()[:2]
            week[key] = b if key not in week else (b[0], week[key][1], max(week[key][2], b[2]), min(week[key][3], b[3]), b[4], week[key][5] + b[5])
        quarter = got.get("bars 15m") or []
        lines = [_frame(f"{spec['swap']} 15-minute", quarter, 35040)] if quarter else []
        lines += [_frame(f"{spec['swap']} 1-hour", hourly, 8760)] if hourly else []
        lines += [_frame(f"{spec['swap']} 4-hour", four, 2190)] if four else []
        lines += [_frame(f"{fund} daily", bars, 252), _frame(f"{fund} weekly", list(week.values()), 52)]
        year = bars[-252:]
        lines.append(f"Levels as {unit}: 52-week high {price(max(b[2] for b in year))}, low {price(min(b[3] for b in year))}; 20-day high "
                     f"{price(max(b[2] for b in bars[-20:]))}, low {price(min(b[3] for b in bars[-20:]))}; 50-day average "
                     f"{price(statistics.mean(b[4] for b in bars[-50:]))}, 200-day average {price(statistics.mean(b[4] for b in bars[-200:]))}.")
        add(f"Trend and indicators on {'five' if quarter else 'four'} timeframes", page, bars[-1][0], lines)

    def shapes():
        year, source = got["one year of hours"]
        add("What a trade of the usual shape did in the past year", source, year[-1][0], shape_lines(year))

    def moves():
        year, source = got["one year of hours"]
        add("How far the price usually moves in a day or two", source, year[-1][0], move_lines(year))

    def crowd():
        add("Open contracts, accounts and funding", RUBIK.format("open-interest-volume", spec["swap"].split("-")[0]), now.date(), crowd_lines(*got["crowd"]))

    def volume():
        v = volume_facts(bars)
        agree = "price and on-balance volume point the same way" if v["price_20"] * v["balance_20"] > 0 else \
            "on-balance volume contradicts the price"
        lines = [f"{fund} volume: last day {v['last_vs_usual']:.2f} times and last five days {v['five_day_vs_usual']:.2f} times the 60-day average. "
                 f"Volume on rising days is {v['up_down']:.2f} times that on falling days over 20 days; {v['distribution_days']} of the last 25 days fell on "
                 f"higher volume than the day before. Price over 20 days {v['price_20']:+.1%}; {agree}; Chaikin money flow {v['chaikin']:+.2f}."]
        for label, part, factor in ((f"last 60 days of {fund}", bars[-60:], scale), (f"last 252 days of {fund}", bars[-252:], scale),
                                    (f"last {len(hourly)} hours of {spec['swap']}", hourly, 1.0)):
            p = volume_profile(part) if part else None
            if p:
                low, high, top, last = p["value_low"] * factor, p["value_high"] * factor, p["busiest"] * factor, part[-1][4] * factor
                place = "below" if last < low else "above" if last > high else "inside"
                lines.append(f"Volume by price, {label}: most trading near {top:,.5g}; 70 % of volume between {low:,.5g} and {high:,.5g}; the last price {last:,.5g} is "
                             f"{place} that range.")
        add("Volume and volume by price", page, bars[-1][0], lines)

    def signals():
        lines = [f"Ten years of {fund}: how often the price was higher after the same state as today, against all days. 'Chance' means the "
                 "difference is within what luck gives for that number of separate episodes. Seven states are tested, so one can stand out by luck."]
        for row in signal_history(bars):
            parts = [f"{h} days: " + (f"only {r['episodes']} episodes" if "rose" not in r else
                                      f"higher {r['rose']:.0%} (usual {r['usual']:.0%}), median {r['median']:+.1%}, {r['episodes']} episodes, "
                                      f"{'BEYOND CHANCE' if r['beyond_chance'] else 'chance'}") for h, r in row.items() if h != "state"]
            lines.append(f"- {row['state']}: " + "; ".join(parts))
        add("What these indicator states were worth in the past", page, bars[-1][0], lines)

    def causes():
        d = drivers({t: got[t] for t in (fund, *spec["drivers"]) if t in got})
        lines = [f"Regression of daily {fund} returns on {', '.join(f'{FUNDS[t]} ({t})' for t in d['beta'])}, last {d['days']} days: R² {d['r_squared']:.0%}; "
                 + "; ".join(f"1 % in {t} goes with {b:+.2f} %" for t, b in d["beta"].items()) + "."]
        for n, m in d["moves"].items():
            lines.append(f"- {n} days since {m['since']}: {m['total']:+.1%} in all; " + "; ".join(f"{FUNDS[t].split(' (')[0]} {x:+.1%}" for t, x in m["by_driver"].items())
                         + f"; not explained by these {m['unexplained']:+.1%}.")
        add("What drove the move", page, bars[-1][0], lines)

    def largest():
        d = big_days(bars)
        add("The days that made the move", page, bars[-1][0], [
            f"Since {d['since']} {fund} moved {d['total']:+.1%}; the {len(d['days'])} largest days add up to {d['of_these']:+.1%}. An explanation of the move has to say what happened on these days:",
            *(f"- {x['date']}: {x['move']:+.1%} ({x['times_usual']:+.1f} usual moves), volume {x['volume']:.1f} times the mean" for x in d["days"])])

    def stress():
        long = {t: got[t] for t in tickers if len(got.get(t) or []) >= 1500}
        found = shocks(long) if fund in long else []
        if not found:
            raise ValueError("less than four years of shared history")
        add("What past shocks did to it, and whether one is under way", page, bars[-1][0], [
            f"Ten years of {len(long)} markets. The cases of each shock are the sharpest ones in the data. Likeness: 1 the same pattern of moves in all these markets as now, "
            "0 unrelated, -1 the opposite. Eight cases show what is possible, not what is likely.", *shock_lines(found, fund)])

    def past():
        a = alike({t: got[t] for t in (fund, *spec["drivers"]) if t in got})
        if not a:
            raise ValueError("less than four years of shared history")
        add("The past days most like today", page, bars[-1][0], [
            f"Out of {a['days']} days, the {a['cases']} separate days whose returns, volatility, RSI, distance from the 200-day average and moves of {', '.join(spec['drivers'])} were closest to "
            f"today's; nearest: {', '.join(a['dates'])}. Today's state is stranger than that of {a['stranger_than']:.0%} of past days"
            f"{': past patterns are a weak guide now' if a['stranger_than'] >= 0.9 else ''}.",
            *(f"- {h} days later: higher {r['rose']:.0%} (all days {r['usual']:.0%}), median {r['median']:+.1%}, one in ten below {r['low']:+.1%}, one in ten above {r['high']:+.1%}: "
              f"{'BEYOND CHANCE' if r['beyond_chance'] else 'within chance'}." for h, r in a["after"].items())])

    def related():
        lines = []
        for t in (*spec["drivers"], *spec["related"]):
            b = got.get(t)
            if not b or len(b) < 252:
                continue
            c, both = [x[4] for x in b], _aligned([bars, b])
            link = lambda n: series.correlation(dict(a=[m[0] for _, m in both[-n:]], b=[m[1] for _, m in both[-n:]], returns=False))["correlation"] or 0
            sides = "above" if c[-1] > statistics.mean(c[-50:]) else "below", "above" if c[-1] > statistics.mean(c[-200:]) else "below"
            lines.append(f"- {FUNDS[t]} ({t}): 5 days {c[-1] / c[-6] - 1:+.1%}, 20 days {c[-1] / c[-21] - 1:+.1%}, 60 days {c[-1] / c[-61] - 1:+.1%}; {sides[0]} its 50-day and "
                         f"{sides[1]} its 200-day average; volume {statistics.mean(x[5] for x in b[-5:]) / statistics.mean(x[5] for x in b[-61:-1]):.2f} times usual; "
                         f"daily correlation with {name} {link(60):+.2f} over 60 days, {link(2500):+.2f} over the whole history.")
            closes = {x[0]: x[4] for x in b}
            ratio = [closes[x[0]] / x[4] for x in bars if x[0] in closes]
            if t in ("SLV", "GDX", "CPER") and fund == "GLD":
                lines.append(f"  Ratio of {FUNDS[t]} to gold: higher than now on {sum(r > ratio[-1] for r in ratio) / len(ratio):.0%} of days in ten years, 60-day change {ratio[-1] / ratio[-61] - 1:+.1%}.")
        for index in filter(None, ("VIX", spec["vol"])):
            values = [v for v in got.get(index) or [] if v is not None]
            if values:
                lines.append(f"- Volatility index {index}: {values[-1]:.1f}, at or above {sum(v <= values[-1] for v in values[-252:]) / len(values[-252:]):.0%} of the last year.")
        add("Related markets", "https://www.nasdaq.com/market-activity/etf", bars[-1][0], lines)

    def option_market():
        found, close = [e for e in options(got["chain"], now) if e["put_call"] and e["open_interest"] >= 2000], [b[4] for b in bars]
        realised = statistics.stdev(math.log(b / a) for a, b in zip(close[-21:], close[-20:])) * math.sqrt(252)
        lines = [f"Options on {fund}, computed from bid and ask; strikes shown as {unit}. Realised volatility over 20 days {realised:.0%}."]
        wanted, chosen = (7, 14, 30, 90, 180, 365), []
        for days in wanted:
            nearest = min(found, key=lambda e: abs(e["years"] * 365 - days))
            if nearest not in chosen:
                chosen.append(nearest)
        for e in chosen:
            strikes = lambda key: ", ".join(f"{price(k)} ({n:,})" for k, n in e[key])
            levels = [round(e["forward"] * (1 + s * e["move"]), 2) for s in (-1, -0.5, 0.5, 1)]
            lines.append(f"- To {e['expiry']}: implied volatility {e['at_the_money']:.1%}, one-sigma move ±{e['move']:.1%}; 25-delta puts {e['skew'] * 100:+.1f} points against calls "
                         f"({'protection against a fall costs more' if e['skew'] > 0.005 else 'a rise is priced higher' if e['skew'] < -0.005 else 'balanced'}); put/call open interest "
                         f"{e['put_call']:.2f}; largest call strikes {strikes('call_strikes')}; largest put strikes {strikes('put_strikes')}; implied chance to end above "
                         + ", ".join(f"{price(k)}: {chance_above(e, k):.0%}" for k in levels) + ".")
        add("Options", f"https://www.nasdaq.com/market-activity/etf/{fund.lower()}/option-chain", now.date(), lines)

    def positioning():
        p = got["positions"]
        moved = "new money entered" if p["interest_change"] > 0 else "positions were closed"
        add("Positions of large traders", CFTC.format(spec["cftc"]), p["through"], [
            f"Weekly report of the US regulator to {p['through']}, against {p['weeks']} reports: managed money long {p['long']:,.0f}, short {p['short']:,.0f}, net {p['net']:,.0f} "
            f"(at or above {p['net_rank']:.0%} of the period); shorts at or above {p['short_rank']:.0%}; open interest {p['open_interest']:,.0f} (at or above {p['interest_rank']:.0%}).",
            f"Against {p['previous']}: long {p['long_change']:+,.0f}, short {p['short_change']:+,.0f}, net {p['net_change']:+,.0f}, open interest "
            f"{p['interest_change']:+,.0f} ({moved}). Against {p['quarter']}: net {p['net_change_quarter']:+,.0f}, open interest {p['interest_change_quarter']:+.0%}."])

    def season():
        ahead, returns = 7, []
        for back in range(1, 11):
            day = (now.date() - timedelta(days=round(365.25 * back))).isoformat()
            i = next((k for k, b in enumerate(bars) if b[0] >= day), None)
            if i and i + ahead < len(bars) and bars[i][0][:4] == day[:4]:
                returns.append((day[:4], bars[i + ahead][4] / bars[i - 1][4] - 1))
        add("The same calendar days in earlier years", page, bars[-1][0], [
            f"{fund} over the {ahead + 1} trading days from this date: rose in {sum(r > 0 for _, r in returns)} of {len(returns)} years, median "
            f"{statistics.median(r for _, r in returns):+.1%} ({', '.join(f'{y} {r:+.1%}' for y, r in returns)}). A sample this small proves nothing alone."])

    for build in (trend, *([shapes, moves] if "one year of hours" in got else []), *([crowd] if "crowd" in got else []), volume, signals, past, causes, largest, stress, related, option_market, *([positioning] if spec["cftc"] else []), season):
        section(build)
    return dict(market=name, fund=fund, scale=scale, sections=sections, missing=missing, bars=bars) if sections else None
