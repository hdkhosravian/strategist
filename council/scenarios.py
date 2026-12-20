"""Options across named futures in nominal and real money. Pure function: no journal, network or model.

The model owner turns ledger figures into monthly net cash flows for each option in each world
(month 0 is now). One stated inflation rate deflates every flow, so a nominal gain that loses
purchasing power shows as a loss, and the same rate applies to every option.
"""
from decimal import Decimal, localcontext
from fractions import Fraction

from .analysis import _exact, _label, _number
from .policy import text


def _real(flows, inflation):
    with localcontext() as ctx:
        ctx.prec = 34
        monthly = (Decimal(1) + inflation) ** (Decimal(1) / Decimal(12))
        total = sum(Decimal(flow.numerator) / Decimal(flow.denominator) / monthly ** month
                    for month, flow in enumerate(flows))
        return Fraction(total.quantize(Decimal(1)))


def scenarios(request):
    if request.keys() != {"op", "unit", "inflation_annual", "opening_cash", "floor", "worlds", "options"}:
        raise ValueError("Missing or unexpected scenarios fields")
    unit = text(request["unit"], "unit")
    inflation = _number(request["inflation_annual"])
    opening, floor = _number(request["opening_cash"]), _number(request["floor"])
    worlds, options = request["worlds"], request["options"]
    if not -1 < inflation <= 100:
        raise ValueError("inflation_annual is a decimal fraction, for example \"0.45\" for 45 percent")
    if not isinstance(worlds, dict) or not 1 <= len(worlds) <= 8 or not isinstance(options, dict) or not 1 <= len(options) <= 12:
        raise ValueError("Supply 1 to 8 worlds and 1 to 12 options")
    chances = {_label(name, "world"): _number(p) for name, p in worlds.items()}
    if len(chances) != len(worlds) or any(not 0 <= p <= 1 for p in chances.values()) or sum(chances.values()) != 1:
        raise ValueError("World labels must be unique and probabilities between 0 and 1 must sum to exactly 1")
    rate = Decimal(inflation.numerator) / Decimal(inflation.denominator)
    report, length = {}, None
    for label, by_world in options.items():
        name = _label(label, "option")
        if name in report or not isinstance(by_world, dict) or {_label(w, "world") for w in by_world} != chances.keys():
            raise ValueError("Option labels must be unique and every option must give flows for every world")
        rows = {}
        for world, flows in by_world.items():
            if not isinstance(flows, list) or not 1 <= len(flows) <= 121 or (length is not None and len(flows) != length):
                raise ValueError("Give 1 to 121 monthly flows, the same number for every option and world")
            length = len(flows)
            values = [_number(flow) for flow in flows]
            cash, lowest, lowest_month, breach = opening, opening, 0, None
            for month, flow in enumerate(values):
                cash += flow
                if cash < lowest:
                    lowest, lowest_month = cash, month
                if breach is None and cash < floor:
                    breach = month
            rows[_label(world, "world")] = dict(nominal=sum(values), real=_real(values, rate), lowest=lowest,
                                                lowest_month=lowest_month, breach_month=breach)
        report[name] = rows
    best = {w: max(rows[w]["real"] for rows in report.values()) for w in chances}
    result = {}
    for name, rows in report.items():
        regret = {w: best[w] - rows[w]["real"] for w in chances}
        result[name] = dict(
            worlds={w: dict(nominal_total=_exact(r["nominal"]), real_total=_exact(r["real"]),
                            lowest_cash=_exact(r["lowest"]), lowest_cash_month=r["lowest_month"],
                            breach_month=r["breach_month"]) for w, r in rows.items()},
            expected_real=_exact(sum(chances[w] * rows[w]["real"] for w in chances)),
            worst_world=min(chances, key=lambda w: rows[w]["real"]),
            max_regret=_exact(max(regret.values())),
            breaches=[w for w in chances if rows[w]["breach_month"] is not None and chances[w] > 0])
    safe = {n: r for n, r in result.items() if not r["breaches"]}
    robust = [n for n, rows in report.items() if all(rows[w]["real"] >= 0 for w in chances)]
    least = min((Fraction(r["max_regret"]) for r in safe.values()), default=None)
    return dict(unit=unit, inflation_annual=_exact(inflation), months=length, options=result,
                never_breach_floor=sorted(safe), robust_real_gain=sorted(robust),
                least_regret=sorted(n for n, r in safe.items() if Fraction(r["max_regret"]) == least),
                note="Real totals deflate month m by (1 + inflation_annual)^(m/12), rounded to whole units. "
                     "The result is only as good as the flows: each flow must trace to a ledger figure or a named assumption.")
