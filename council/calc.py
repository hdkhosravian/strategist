"""Case arithmetic for any field: the model proposes a formula and its inputs, this module checks and computes it.

Every input names where it comes from. A number said to come from an evidence row or from the question must really stand
there, otherwise the calculation is refused. An assumption needs a range, and the result is then a range as well. A
setting of the method itself (hours in a window, minutes in a bar) is named as one and counts as an assumption.
"""
import ast
from itertools import product
import math
import operator
import re

from . import web_mcp

Z = 1.959964


def _share(successes, trials, side):
    """95 % interval of a share (Wilson)."""
    if not 0 <= successes <= trials or trials <= 0:
        raise ValueError("a share needs 0 <= successes <= trials")
    p, extra = successes / trials, Z * Z / trials
    middle = (p + extra / 2) / (1 + extra)
    return middle + side * Z * math.sqrt(p * (1 - p) / trials + extra / (4 * trials)) / (1 + extra)


def _egfr(creatinine, age, female):
    """CKD-EPI 2021 creatinine equation (mL/min/1.73 m2); creatinine in mg/dL, female 1 or 0."""
    k, a = (0.7, -0.241) if female else (0.9, -0.302)
    return 142 * min(creatinine / k, 1) ** a * max(creatinine / k, 1) ** -1.2 * 0.9938 ** age * (1.012 if female else 1)


FUNCTIONS = {
    "sqrt": math.sqrt, "exp": math.exp, "log": math.log, "abs": abs, "min": min, "max": max,
    "normal": lambda z: (1 + math.erf(z / math.sqrt(2))) / 2,
    "chance_in_window": lambda events, observed, window: 1 - math.exp(-events / observed * window),
    "share_low": lambda k, n: _share(k, n, -1), "share_high": lambda k, n: _share(k, n, 1),
    "present_value": lambda amount, rate, periods: amount / (1 + rate) ** periods,
    "payment": lambda amount, rate, periods: amount * rate / (1 - (1 + rate) ** -periods) if rate else amount / periods,
    "bayes": lambda prior, sensitivity, specificity: prior * sensitivity / (prior * sensitivity + (1 - prior) * (1 - specificity)),
    "egfr": _egfr,
}
HELP = ("+ - * / ** and brackets; sqrt, exp, log, abs, min, max; normal(z); chance_in_window(events, observed_days, window_days) for a "
        "steady rate of events; share_low(k, n) and share_high(k, n), the 95 % range of k out of n; present_value(amount, "
        "rate_per_period, periods); payment(amount, rate_per_period, periods); bayes(prior, sensitivity, specificity); egfr(creatinine_mg_dl, "
        "age, female 1 or 0)")
# Numbers of counting and of units. Every other number says something about the case and has to be an input with its source.
CONSTANTS = frozenset({1.645, 1.96, 2.326, 2.576, 3.14, 3.1416, 3.14159, math.pi})     # of a normal curve and of a circle
PLAIN = CONSTANTS | frozenset({0, 1, 2, 3, 4, 7, 10, 12, 24, 30, 52, 60, 100, 365, 1000, 1e6, 1e9, 1e12, 31.1035, 31.1034768})     # the last two: grams in a troy ounce
# Lengths of bars, windows and averages that a method may choose, beside the numbers above.
SETTINGS = frozenset({5, 6, 8, 14, 15, 20, 48, 50, 72, 90, 168, 200, 252, 8760})
OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}


def _run(node, values):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in values:
        return values[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _run(node.operand, values)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = _run(node.left, values), _run(node.right, values)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("the exponent is too large")
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
        return FUNCTIONS[node.func.id](*(_run(a, values) for a in node.args))
    raise ValueError("only arithmetic, the listed functions and the named inputs are allowed")


def _stands_in(value, text):
    """Whether this number is written in the text, also as a percentage or in thousands, millions or billions."""
    for found, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(%|percent|درصد|thousand|هزار|million|میلیون|billion|میلیارد)?", web_mcp.normalize(text)):
        scale = {"%": (1, 0.01), "percent": (1, 0.01), "درصد": (1, 0.01), "thousand": (1, 1e3), "هزار": (1, 1e3), "million": (1, 1e6),
                 "میلیون": (1, 1e6), "billion": (1, 1e9), "میلیارد": (1, 1e9)}.get(unit, (1,))
        if any(math.isclose(abs(value), float(found) * s, rel_tol=1e-6) for s in scale):
            return True
    return False


WORDS = {"%": 0.01, "percent": 0.01, "درصد": 0.01, "thousand": 1e3, "هزار": 1e3, "k": 1e3, "million": 1e6, "میلیون": 1e6, "mn": 1e6, "m": 1e6,
         "billion": 1e9, "میلیارد": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12, "تریلیون": 1e12, "tn": 1e12}
WORD = "(?:" + "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True)) + r")(?!\w)"


def _factor(words):
    return math.prod(WORDS[word] for word in re.findall(WORD, words))


def amounts(value, text, unit=""):
    """What this number amounts to where it stands in the text, with "million", "bn" or "%" worked in; empty when it does not
    stand there. `unit` counts only where the text has no such word. A lone k, m or b may also be a metre: both are given."""
    found, value = set(), abs(value)
    named = re.search(rf"{WORD}(?:\s*{WORD})*", web_mcp.normalize(unit))
    for number, words in re.findall(rf"(\d+(?:\.\d+)?)((?:\s*{WORD})*)", web_mcp.normalize(text)):
        number, factor = float(number), _factor(words)
        if not any(math.isclose(value, x, rel_tol=1e-6) for x in (number, number * factor)):
            continue
        found.add(number * factor)
        if words.strip() in ("k", "m", "b"):
            found.add(number)
        if not words and named:
            found.add(number * _factor(named[0]))
    return found


def _parts(request, rows, question):
    """Check the inputs and the formula. Returns (tree, values, ranges of the assumptions, rows used, assumptions in words)."""
    inputs = request["inputs"]
    if not 1 <= len(inputs) <= 12:
        raise ValueError("a calculation needs 1 to 12 inputs")
    values, ranges, used, assumed = {}, {}, [], []
    for item in inputs:
        name, value = item["name"], float(item["value"])
        if not re.fullmatch(r"[A-Za-z_]\w{0,40}", name) or name in FUNCTIONS or name in values:
            raise ValueError(f"'{name[:40]}' is not a usable input name")
        if not math.isfinite(value):
            raise ValueError(f"{name} is not a number")
        source = str(item["from"]).strip().casefold()
        row = re.fullmatch(r"row\s*(\d+)", source)
        if row:
            index = int(row.group(1)) - 1
            if not 0 <= index < len(rows) or not _stands_in(value, f"{rows[index]['claim']} {rows[index].get('quote', '')}"):
                raise ValueError(f"{name} = {value:g} does not stand in the row it names")
            used.append(index)
        elif source == "question" and _stands_in(value, question):
            pass
        elif source in ("question", "setting") or value in CONSTANTS and item.get("low") is None:
            if value not in PLAIN | SETTINGS:       # a figure of the case under this name would be evidence without a source
                raise ValueError(f"{name} = {value:g} " + ("does not stand in the question" if source == "question" else
                                                           "is no setting of a method: name the row or give it a range"))
            assumed.append(f"{name} {value:g} (setting)")
        else:
            low, high = item.get("low"), item.get("high")
            if low is None or high is None or not low <= value <= high or low == high:
                raise ValueError(f"the assumption {name} needs a range around its value")
            ranges[name] = (float(low), float(high))
            assumed.append(f"{name} {low:g} to {high:g}" + (f" ({item['why']})" if item.get("why") else ""))
        values[name] = value
    if len(ranges) > 6:
        raise ValueError("more than six assumptions: the result would say nothing")
    if not used and len(assumed) == len(inputs):
        raise ValueError("every input is an assumption")
    formula = request["formula"].strip()
    if len(formula) > 400:
        raise ValueError("the formula is too long")
    try:
        tree = ast.parse(formula, mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError(f"the formula cannot be computed: {type(exc).__name__}") from None
    loose = sorted({n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) in (int, float) and n.value not in PLAIN | {10000}})     # 10000: basis points
    if loose:               # a figure written into the formula would pass as computed evidence without any source
        raise ValueError(f"the number {loose[0]:g} stands in the formula without a source: name it as an input")
    missing = set(values) - {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    if missing:
        raise ValueError(f"the formula does not use {', '.join(sorted(missing))}")
    return tree, values, ranges, sorted(set(used)), assumed


def _value(tree, values):
    try:
        result = _run(tree, values)
    except (TypeError, ArithmeticError, RecursionError) as exc:
        raise ValueError(f"the formula cannot be computed: {type(exc).__name__}") from None
    if isinstance(result, complex) or not math.isfinite(result):
        raise ValueError("the result is not a finite number")
    return result


def _span(tree, values, ranges):
    # An interval of a formula that rises or falls in each assumption lies at the ends of their ranges.
    results = [_value(tree, {**values, **dict(zip(ranges, ends))}) for ends in product(*ranges.values())] + [_value(tree, values)]
    return dict(value=results[-1], low=min(results), high=max(results))


def compute(request, rows, question):
    """Check the inputs, compute the formula, and return dict(value, low, high, used, assumed). ValueError names what is wrong."""
    tree, values, ranges, used, assumed = _parts(request, rows, question)
    return dict(_span(tree, values, ranges), used=used, assumed=assumed)


def at(request, changes):
    """The result of a formula that was checked before, with some of its inputs at other values. Unknown names are ignored."""
    values = {i["name"]: float(i["value"]) for i in request["inputs"]}
    try:
        tree = ast.parse(request["formula"].strip(), mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError(f"the formula cannot be computed: {type(exc).__name__}") from None
    return _value(tree, {**values, **{name: float(value) for name, value in changes.items() if name in values}})


def names(formula):
    """The names that a formula uses."""
    return set(re.findall(r"[A-Za-z_]\w*", formula)) - set(FUNCTIONS)


def show(x):
    """A figure as a person reads it."""
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.4g}"


def _flip(at, low, high, threshold):
    """The value between low and high at which at(value) crosses the threshold; None when both ends lie on one side."""
    a, b = at(low), at(high)
    if threshold is None or (a - threshold) * (b - threshold) >= 0:
        return None
    near, far = low, high                           # the result at `near` stays on the side of `a`
    for _ in range(60):
        middle = (near + far) / 2
        near, far = (middle, far) if (at(middle) - threshold) * (a - threshold) > 0 else (near, middle)
    return (near + far) / 2


def _limit(request):
    threshold = request.get("threshold")
    return float(threshold) if type(threshold) in (int, float) and math.isfinite(threshold) else None


def _pair(tree, values, ranges, swings, threshold):
    """The two assumptions that move the result most, taken together: with the second at its bad end, where the first turns
    the answer. None when that shows nothing."""
    if threshold is None or len(swings) < 2:
        return None
    first, second = swings[0]["name"], swings[1]["name"]
    side = _value(tree, values) - threshold         # above or below: the bad end is the one that leads toward the other side
    if not side:
        return None
    room = lambda end: (_value(tree, {**values, second: end}) - threshold) * side
    worst = min(ranges[second], key=room)
    flips = _flip(lambda x: _value(tree, {**values, second: worst, first: x}), *ranges[first], threshold)
    already = room(worst) < 0
    return dict(first=first, second=second, second_at=worst, flips_at=flips, already=already) if already or flips is not None else None


def study(request, rows, question):
    """compute(), and what the result hangs on: for each assumed input the result at both ends of its range and, when the
    request names a `threshold`, the value of that input at which the result crosses it while the others keep their value."""
    tree, values, ranges, used, assumed = _parts(request, rows, question)
    threshold = _limit(request)
    swings = []
    for name, (low, high) in ranges.items():
        at = lambda x: _value(tree, {**values, name: x})
        swings.append(dict(name=name, low=low, high=high, at_low=at(low), at_high=at(high), flips_at=_flip(at, low, high, threshold)))
    swings.sort(key=lambda s: -abs(s["at_high"] - s["at_low"]))
    try:
        pair = _pair(tree, values, ranges, swings, threshold)
    except ValueError:                              # a point where the formula breaks costs this line, not the whole model
        pair = None
    return dict(_span(tree, values, ranges), used=used, assumed=assumed, threshold=threshold, swings=swings, pair=pair)


def fragile(request, rows, question):
    """The inputs taken from an evidence row that turn the answer with a change of at most half, the smallest change first:
    dict(name, value, flips_at, change). These are the figures worth reading twice."""
    tree, values, _, _, _ = _parts(request, rows, question)
    threshold, found = _limit(request), []
    if threshold is None or _value(tree, values) == threshold:
        return []
    for name in (i["name"] for i in request["inputs"] if re.fullmatch(r"row\s*\d+", str(i["from"]).strip().casefold())):
        value, turns = values[name], []
        for end in (value * 0.5, value * 1.5):
            try:
                turns.append(_flip(lambda x: _value(tree, {**values, name: x}), value, end, threshold))
            except ValueError:                      # the formula has no value there
                continue
        turns = [turn for turn in turns if turn is not None]
        if value and turns:
            turn = min(turns, key=lambda t: abs(t - value))
            found.append(dict(name=name, value=value, flips_at=turn, change=turn / value - 1))
    return sorted(found, key=lambda f: abs(f["change"]))
