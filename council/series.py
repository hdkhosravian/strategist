"""Pure calculators for time series and for cross-lens judgement. No network, journal or model.

Agents fetch primary data (council-web fetch_series) and compute here instead of quoting a third party's
indicator values. Analytics use floats rounded to six places; money calculations stay in council.cash.
"""
import math
from random import Random
from statistics import NormalDist

ND = NormalDist()


def _numbers(values, field, minimum=2):
    if not isinstance(values, list) or len(values) < minimum or len(values) > 20000:
        raise ValueError(f"{field} must be a list of {minimum} to 20000 numbers, oldest first")
    out = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float, str)):
            raise ValueError(f"{field} must contain numbers")
        try:
            number = float(v)
        except ValueError:
            raise ValueError(f"{field} contains a value that is not a number: {v!r}") from None
        if not math.isfinite(number):
            raise ValueError(f"{field} contains a value that is not finite")
        out.append(number)
    return out


def _r(x):
    return None if x is None else round(x, 6)


def sma(values, n):
    return sum(values[-n:]) / n if len(values) >= n else None


def ema_series(values, n):
    if len(values) < n:
        return []
    k = 2 / (n + 1)
    out = [sum(values[:n]) / n]
    for v in values[n:]:
        out.append(v * k + out[-1] * (1 - k))
    return out


def rsi(values, n=14):
    """Wilder's RSI."""
    if len(values) <= n:
        return None
    gains = [max(values[i] - values[i - 1], 0) for i in range(1, len(values))]
    losses = [max(values[i - 1] - values[i], 0) for i in range(1, len(values))]
    avg_gain, avg_loss = sum(gains[:n]) / n, sum(losses[:n]) / n
    for g, l in zip(gains[n:], losses[n:]):
        avg_gain = (avg_gain * (n - 1) + g) / n
        avg_loss = (avg_loss * (n - 1) + l) / n
    if avg_loss == 0:
        return 100.0
    return 100 - 100 / (1 + avg_gain / avg_loss)


def atr(high, low, close, n=14):
    if len(close) <= n:
        return None
    trs = [max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1])) for i in range(1, len(close))]
    value = sum(trs[:n]) / n
    for tr in trs[n:]:
        value = (value * (n - 1) + tr) / n
    return value


def _returns(values):
    return [math.log(values[i] / values[i - 1]) for i in range(1, len(values)) if values[i - 1] > 0 and values[i] > 0]


def _stdev(xs):
    if len(xs) < 2:
        return None
    mean = sum(xs) / len(xs)
    return math.sqrt(sum((x - mean) ** 2 for x in xs) / (len(xs) - 1))


def series_stats(request):
    close = _numbers(request.get("close"), "close", 3)
    periods = request.get("periods_per_year", 252)
    if type(periods) is not int or not 1 <= periods <= 100000:
        raise ValueError("periods_per_year must be a whole number (252 trading days, 52 weeks, 12 months)")
    high = request.get("high")
    low = request.get("low")
    out = dict(count=len(close), last=close[-1])
    for n in (20, 50, 100, 200):
        out[f"sma_{n}"] = _r(sma(close, n))
        if out[f"sma_{n}"] is not None:
            out[f"distance_from_sma_{n}_pct"] = _r((close[-1] / out[f"sma_{n}"] - 1) * 100)
    e12, e26 = ema_series(close, 12), ema_series(close, 26)
    if e26:
        macd_line = [a - b for a, b in zip(e12[-len(e26):], e26)]
        signal = ema_series(macd_line, 9)
        out.update(macd=_r(macd_line[-1]), macd_signal=_r(signal[-1]) if signal else None,
                   macd_histogram=_r(macd_line[-1] - signal[-1]) if signal else None)
    out["rsi_14"] = _r(rsi(close, 14))
    if len(close) >= 20:
        window = close[-20:]
        mid, sd = sum(window) / 20, _stdev(window)
        out.update(bollinger_mid=_r(mid), bollinger_upper=_r(mid + 2 * sd), bollinger_lower=_r(mid - 2 * sd),
                   zscore_20=_r((close[-1] - mid) / sd) if sd else None)
    if high is not None and low is not None:
        high, low = _numbers(high, "high", 3), _numbers(low, "low", 3)
        if not len(high) == len(low) == len(close):
            raise ValueError("high, low and close must have the same length")
        out["atr_14"] = _r(atr(high, low, close, 14))
    rets = _returns(close)
    for n in (1, 5, 20, 60):
        if len(close) > n:
            out[f"return_{n}_pct"] = _r((close[-1] / close[-1 - n] - 1) * 100)
    for n in (20, 60):
        if len(rets) >= n:
            sd = _stdev(rets[-n:])
            out[f"volatility_{n}_annual_pct"] = _r(sd * math.sqrt(periods) * 100) if sd is not None else None
    window = close[-252:]
    out["percentile_rank_252"] = _r(sum(v <= close[-1] for v in window) / len(window) * 100)
    peak, drawdown = close[0], 0.0
    for v in close:
        peak = max(peak, v)
        drawdown = min(drawdown, v / peak - 1)
    out["max_drawdown_pct"] = _r(drawdown * 100)
    out["drawdown_from_high_pct"] = _r((close[-1] / max(close) - 1) * 100)
    return out


def touch_probability(request):
    """Chance a driftless lognormal price touches a level within a horizon (reflection principle)."""
    spot, level, vol = (float(request.get(k, 0)) for k in ("spot", "level", "volatility_annual"))
    days = request.get("days")
    year = request.get("days_per_year", 252)
    if spot <= 0 or level <= 0 or not 0 < vol < 10 or type(days) is not int or not 1 <= days <= 3650 \
            or type(year) is not int or year <= 0:
        raise ValueError("spot and level must be positive, volatility_annual a decimal such as 0.18, days a whole "
                         "number of trading days")
    t = days / year
    sigma = vol * math.sqrt(t)
    distance = abs(math.log(level / spot))
    touch = min(1.0, 2 * (1 - ND.cdf(distance / sigma)))
    finish = 1 - ND.cdf(math.log(level / spot) / sigma) if level > spot else ND.cdf(math.log(level / spot) / sigma)
    return dict(touch_probability=_r(touch), finish_beyond_probability=_r(finish),
                one_sigma_range=[_r(spot * math.exp(-sigma)), _r(spot * math.exp(sigma))],
                note="Assumes no drift and constant volatility; fat tails make real touch odds higher.")


def plan_odds(request):
    """Odds of a conditional order. Past moves are drawn at random in blocks of six, with their trend taken out, so the
    result shows what the levels alone give; an opinion about direction has to be added openly."""
    close = _numbers(request.get("close"), "close", 60)
    spot, entry, stop, target = _numbers([request.get(k) for k in ("spot", "entry", "stop", "target")], "spot, entry, stop, target", 4)
    side = 1 if target > entry else -1
    if min(spot, entry, stop, target, *close) <= 0 or side * (entry - stop) <= 0:
        raise ValueError("prices must be positive, with the entry between the stop and the target")
    steps, per_day = request.get("steps"), request.get("steps_per_day", 1)
    if type(steps) is not int or not 1 <= steps <= 1500 or type(per_day) is not int or per_day < 1:
        raise ValueError("steps must be a whole number from 1 to 1500 and steps_per_day at least 1")
    high = _numbers(request.get("high") or close, "high", 60)
    low = _numbers(request.get("low") or close, "low", 60)
    if not len(high) == len(low) == len(close):
        raise ValueError("high, low and close must have the same length")
    level, cancel = float(request.get("trigger") or entry), request.get("cancel")
    fair = math.exp(-math.log(close[-1] / close[0]) / (len(close) - 1))
    moves = [(high[i] / close[i - 1] * fair, low[i] / close[i - 1] * fair, close[i] / close[i - 1] * fair) for i in range(1, len(close))]
    rng, runs = Random(7), max(1000, min(5000, 1_000_000 // steps))
    filled = cancelled = won = lost = 0
    total = 0.0
    for _ in range(runs):
        price, held, at = spot, abs(level / spot - 1) < 0.001, 0
        filled += held
        for step in range(steps):
            if step % 6 == 0:
                at = rng.randrange(len(moves) - 5)
            up, down, end = (price * m for m in moves[at + step % 6])
            if held:
                if side * ((down if side > 0 else up) - stop) <= 0:      # both touched in one step: count the loss
                    lost += 1
                    total -= abs(entry - stop)
                    break
                if side * ((up if side > 0 else down) - target) >= 0:
                    won += 1
                    total += abs(target - entry)
                    break
            elif (up >= level) if level > spot else (down <= level):
                held = True
                filled += 1
            elif cancel is not None and (step + 1) % per_day == 0 and side * (end - float(cancel)) < 0:
                cancelled += 1
                break
            price = end
        else:
            total += side * (price - entry) if held else 0
    return dict(fills=_r(filled / runs), cancelled_before_fill=_r(cancelled / runs),
                target_first=_r(won / filled) if filled else None, stop_first=_r(lost / filled) if filled else None,
                still_open=_r((filled - won - lost) / filled) if filled else None,
                target_before_stop_when_one_is_hit=_r(won / (won + lost)) if won + lost else None,
                break_even=_r(abs(entry - stop) / abs(target - stop)), mean_result_per_unit=_r(total / runs), past_moves=len(moves),
                note="No trend assumed; spread, swap, slippage and gaps through the stop are not included.")

FEATURES = ("rsi_below", "rsi_above", "below_sma", "above_sma", "return_below_pct", "return_above_pct",
            "drawdown_below_pct", "return_window")


def analogues(request):
    """Past dates matching a condition, and what followed over a horizon."""
    values = _numbers(request.get("close"), "close", 60)
    dates = request.get("dates")
    if dates is not None and (not isinstance(dates, list) or len(dates) != len(values)):
        raise ValueError("dates must match close in length")
    condition = request.get("condition")
    horizon = request.get("horizon")
    if not isinstance(condition, dict) or not condition or set(condition) - set(FEATURES):
        raise ValueError(f"condition keys must be among {', '.join(FEATURES)}")
    if type(horizon) is not int or not 1 <= horizon <= 1000:
        raise ValueError("horizon must be a whole number of periods")
    window = condition.get("return_window", 20)
    hits, i, last_hit = [], 200, -10 ** 9
    while i < len(values) - horizon:
        past = values[:i + 1]
        ok = True
        if "rsi_below" in condition or "rsi_above" in condition:
            value = rsi(past[-300:], 14)
            ok &= value is not None and ("rsi_below" not in condition or value < condition["rsi_below"]) \
                and ("rsi_above" not in condition or value > condition["rsi_above"])
        for key, cmp in (("below_sma", lambda v, m: v < m), ("above_sma", lambda v, m: v > m)):
            if key in condition and ok:
                m = sma(past, condition[key])
                ok &= m is not None and cmp(past[-1], m)
        if ok and ("return_below_pct" in condition or "return_above_pct" in condition):
            r = (past[-1] / past[-1 - window] - 1) * 100
            ok &= ("return_below_pct" not in condition or r < condition["return_below_pct"]) \
                and ("return_above_pct" not in condition or r > condition["return_above_pct"])
        if ok and "drawdown_below_pct" in condition:
            ok &= (past[-1] / max(past[-252:]) - 1) * 100 < condition["drawdown_below_pct"]
        if ok and i - last_hit >= horizon:   # non-overlapping episodes
            hits.append(i)
            last_hit = i
        i += 1
    forward = [(values[h + horizon] / values[h] - 1) * 100 for h in hits]
    forward_sorted = sorted(forward)
    summary = dict(episodes=len(hits), horizon=horizon)
    if forward:
        summary.update(mean_pct=_r(sum(forward) / len(forward)), median_pct=_r(forward_sorted[len(forward) // 2]),
                       positive_share=_r(sum(f > 0 for f in forward) / len(forward)),
                       worst_pct=_r(forward_sorted[0]), best_pct=_r(forward_sorted[-1]))
    summary["dates"] = [dates[h] if dates else h for h in hits][-30:]
    summary["note"] = ("Few episodes mean weak evidence; check whether the regime then resembles now before "
                       "leaning on it.") if len(hits) < 10 else "Episodes are non-overlapping."
    return summary


def correlation(request):
    a, b = _numbers(request.get("a"), "a", 10), _numbers(request.get("b"), "b", 10)
    if len(a) != len(b):
        raise ValueError("a and b must have the same length and dates")
    use_returns = request.get("returns", True)
    x, y = (_returns(a), _returns(b)) if use_returns else (a, b)
    n = min(len(x), len(y))
    x, y = x[-n:], y[-n:]
    mx, my = sum(x) / n, sum(y) / n
    cov = sum((p - mx) * (q - my) for p, q in zip(x, y))
    sx, sy = math.sqrt(sum((p - mx) ** 2 for p in x)), math.sqrt(sum((q - my) ** 2 for q in y))
    return dict(correlation=_r(cov / (sx * sy)) if sx and sy else None, observations=n,
                on="log returns" if use_returns else "levels")


SCORES = {"CC": 2, "C": 1, "N": 0, "NA": 0, "I": -1, "II": -2}


def ach(request):
    """Analysis of competing hypotheses (Heuer): rank by weighted inconsistency, flag non-diagnostic evidence."""
    hypotheses = request.get("hypotheses")
    evidence = request.get("evidence")
    if not isinstance(hypotheses, list) or not 2 <= len(hypotheses) <= 12 or len(set(hypotheses)) != len(hypotheses):
        raise ValueError("hypotheses must be 2 to 12 distinct names")
    if not isinstance(evidence, list) or not 1 <= len(evidence) <= 200:
        raise ValueError("evidence must be a list of {id, weight, scores{hypothesis: CC|C|N|I|II}}")
    inconsistency = {h: 0.0 for h in hypotheses}
    consistency = {h: 0.0 for h in hypotheses}
    diagnostic, weak = [], []
    for item in evidence:
        scores, weight = item.get("scores"), item.get("weight", 1)
        if not isinstance(scores, dict) or set(scores) != set(hypotheses) or any(s not in SCORES for s in scores.values()):
            raise ValueError(f"evidence {item.get('id')!r} must score every hypothesis with CC, C, N, NA, I or II")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not 0 < weight <= 5:
            raise ValueError("weight must be a number above 0 and at most 5 (reflect rung and reliability)")
        values = [SCORES[scores[h]] for h in hypotheses]
        (diagnostic if len(set(values)) > 1 else weak).append(item.get("id"))
        for h in hypotheses:
            v = SCORES[scores[h]]
            if v < 0:
                inconsistency[h] += -v * weight
            else:
                consistency[h] += v * weight
    ranking = sorted(hypotheses, key=lambda h: (inconsistency[h], -consistency[h]))
    return dict(ranking=ranking, inconsistency={h: _r(v) for h, v in inconsistency.items()},
                consistency={h: _r(v) for h, v in consistency.items()}, diagnostic_evidence=diagnostic,
                non_diagnostic_evidence=weak,
                note="The least inconsistent hypothesis leads; consistency alone proves little. Seek evidence that "
                     "would be inconsistent with the leader, and re-check the most diagnostic items for deception.")


def composite(request):
    """Lens scorecard: weighted signal and agreement per horizon. Scores run from -2 (strongly against) to 2."""
    lenses = request.get("lenses")
    if not isinstance(lenses, list) or not 1 <= len(lenses) <= 60:
        raise ValueError("lenses must be a list of {name, weight, confidence, scores{horizon: -2..2}}")
    conf = {"high": 1.0, "moderate": 0.6, "low": 0.3}
    totals = {}
    for lens in lenses:
        name, weight, confidence, scores = lens.get("name"), lens.get("weight", 1), lens.get("confidence"), lens.get("scores")
        if not isinstance(name, str) or confidence not in conf or not isinstance(scores, dict) or not scores:
            raise ValueError("each lens needs name, confidence high|moderate|low and scores per horizon")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not 0 < weight <= 10:
            raise ValueError("weight must be above 0 and at most 10")
        for horizon, score in scores.items():
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not -2 <= score <= 2:
                raise ValueError("scores must be from -2 to 2")
            totals.setdefault(horizon, []).append((name, score, weight * conf[confidence]))
    result = {}
    for horizon, rows in totals.items():
        w = sum(r[2] for r in rows)
        mean = sum(r[1] * r[2] for r in rows) / w
        spread = math.sqrt(sum(r[2] * (r[1] - mean) ** 2 for r in rows) / w)
        against = [r[0] for r in rows if r[1] * mean < 0]
        result[horizon] = dict(signal=_r(mean), agreement=_r(max(0.0, 1 - spread / 2)), lenses=len(rows),
                               dissenting_lenses=against)
    return dict(horizons=result, note="Weights must be justified (track record, calibration or evidence rung), not "
                                      "preference. Dissenting lenses are findings to explain, not noise.")
