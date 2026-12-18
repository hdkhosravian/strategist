"""Small offline decision calculations using caller-supplied assumptions."""
from decimal import Decimal, Inexact, localcontext
from fractions import Fraction
import re
import unicodedata

from .policy import text


def _label(value, field):
    """Compare equivalent labels without folding distinct words or changing case."""
    return unicodedata.normalize("NFC", text(value, field).strip())


def _number(value):
    # Preserve the declared decimal exactly. JSON floats are already rounded.
    if (type(value) is int and value.bit_length() <= 213) or (isinstance(value, str) and len(value) <= 64 and re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", value)):
        return Fraction(value)
    raise ValueError("Supply an integer or a quoted decimal")


def _exact(value):
    """Emit finite decimals or an exact fraction for repeating values."""
    with localcontext() as ctx:
        ctx.prec = len(str(abs(value.numerator))) + 4 * len(str(value.denominator))
        ctx.traps[Inexact] = True
        try:
            return format(Decimal(value.numerator) / Decimal(value.denominator), "f")
        except Inexact:
            return str(value)


def information(request):
    """Compare acting now with buying one binary signal under risk neutrality."""
    required = {"op", "unit", "prior", "positive_if_strong", "positive_if_weak",
                "strong_payoff", "weak_payoff", "test_cost", "delay_cost"}
    if request.keys() - {"loss_limit"} != required:
        raise ValueError("Missing or unexpected information fields")
    unit = text(request["unit"], "unit")
    prior, hit, false_alarm = (_number(request[k]) for k in
                               ("prior", "positive_if_strong", "positive_if_weak"))
    if not all(0 <= p <= 1 for p in (prior, hit, false_alarm)):
        raise ValueError("Use probabilities between zero and one")
    strong, weak = _number(request["strong_payoff"]), _number(request["weak_payoff"])
    test, delay = _number(request["test_cost"]), _number(request["delay_cost"])
    limit = _number(request["loss_limit"]) if "loss_limit" in request else None
    if min(test, delay) < 0 or (limit is not None and limit < 0):
        raise ValueError("Costs and loss limit must be nonnegative")
    cost = test + delay

    def choose(p, spent):
        # Even a low-probability outcome is binding if it remains possible.
        if limit is not None and ((p > 0 and strong - spent < -limit)
                                  or (p < 1 and weak - spent < -limit)):
            return "abstain", Fraction(0)
        expected = p * strong + (1 - p) * weak
        if expected > 0:
            return "act", expected
        return ("tie" if expected == 0 else "abstain"), Fraction(0)

    action, now = choose(prior, 0)
    result = dict(unit=unit, now=dict(action=action, value=_exact(now)), cost=_exact(cost),
                  signals={}, choice="now", gross=None, net=None, advantage=None)
    if limit is not None and cost > limit:
        return dict(result, blocked="test_cost_exceeds_limit")

    gross = Fraction(0)
    for name, a, b in (("positive", hit, false_alarm), ("negative", 1 - hit, 1 - false_alarm)):
        chance = prior * a + (1 - prior) * b
        signal = dict(probability=_exact(chance), posterior=None, action=None)
        if chance:
            posterior = prior * a / chance
            action, payoff = choose(posterior, cost)
            signal.update(posterior=_exact(posterior), action=action)
            gross += chance * payoff
        result["signals"][name] = signal
    net = gross - cost
    choice = "test" if net > now else ("now" if net < now else "tie")
    return dict(result, gross=_exact(gross), net=_exact(net), advantage=_exact(net - now), choice=choice)


def _counts(pair):
    if (not isinstance(pair, list) or len(pair) != 2 or any(type(n) is not int for n in pair)
            or not 0 <= pair[0] <= pair[1] or pair[1] == 0):
        raise ValueError("Each group needs [successes, trials] with a positive denominator")
    return pair


def _rates(offer, baseline):
    return dict(offer=_exact(offer), baseline=_exact(baseline),
                difference_pp=_exact(100 * (offer - baseline)))


def compare_rates(request):
    """Compare raw rates and rates standardized to the same target mix."""
    if request.keys() != {"op", "assignment", "groups"}:
        raise ValueError("Missing or unexpected comparison fields")
    assignment = request["assignment"]
    if assignment not in ("selected", "randomized", "unknown"):
        raise ValueError("Specify selected, randomized or unknown assignment")
    groups = request["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("Provide at least one group")
    results = {}
    totals = {"offer": [0, 0], "baseline": [0, 0]}
    weighted = {"offer": Fraction(0), "baseline": Fraction(0)}
    mass = Fraction(0)
    for group in groups:
        if not isinstance(group, dict) or group.keys() != {"name", "weight", "offer", "baseline"}:
            raise ValueError("Missing or unexpected group fields")
        name = _label(group["name"], "name")
        weight = _number(group["weight"])
        if name in results or weight <= 0:
            raise ValueError("Groups need unique names and positive target weights")
        mass += weight
        rates = {}
        for arm in totals:
            successes, trials = _counts(group[arm])
            totals[arm][0] += successes
            totals[arm][1] += trials
            rates[arm] = Fraction(successes, trials)
            weighted[arm] += weight * rates[arm]
        results[name] = _rates(**rates)

    aggregate = {arm: Fraction(*counts) for arm, counts in totals.items()}
    standard = {arm: value / mass for arm, value in weighted.items()}
    reversal = (aggregate["offer"] - aggregate["baseline"]) * (standard["offer"] - standard["baseline"]) < 0
    check = ("Check randomization, attrition, interference and retained margin."
             if assignment == "randomized" else
             "Check selection within groups. Test assignment within prior groups and measure retained margin.")
    return dict(assignment=assignment, groups=results, aggregate=_rates(**aggregate),
                standardized=_rates(**standard), reversal=reversal,
                causality_established=False, next_check=check)


def _payoff_map(values):
    if not isinstance(values, dict) or not values:
        raise ValueError("Supply payoffs by named state")
    payoffs = {_label(state, "state"): _number(value) for state, value in values.items()}
    if len(payoffs) != len(values):
        raise ValueError("Duplicate state label")
    return payoffs


def _timed_payoffs(option):
    if not isinstance(option, dict) or option.keys() - {"timing"} != {"payoffs"}:
        raise ValueError("Missing or unexpected option fields")
    values = _payoff_map(option["payoffs"])
    if "timing" not in option:
        return values, False
    timing = option["timing"]
    days = {"signal_day", "lead_days", "deadline"}
    if (not isinstance(timing, dict) or timing.keys() != days | {"late_payoffs"}
            or any(type(timing[k]) is not int or timing[k] < 0 for k in days)):
        raise ValueError("Supply timing in whole nonnegative days and the late payoffs")
    late = _payoff_map(timing["late_payoffs"])
    if late.keys() != values.keys():
        raise ValueError("Late payoffs must cover the same states")
    if timing["signal_day"] + timing["lead_days"] > timing["deadline"]:
        return late, True
    return values, False


def regret(request):
    """Minimize worst regret relative to feasible, timely alternatives."""
    if request.keys() != {"op", "unit", "loss_limit", "options"}:
        raise ValueError("Missing or unexpected regret fields")
    unit = text(request["unit"], "unit")
    limit, options = _number(request["loss_limit"]), request["options"]
    if limit < 0 or not isinstance(options, dict) or not options:
        raise ValueError("Supply options and a nonnegative loss limit")
    feasible, excluded, late = {}, [], []
    states = None
    names = set()
    for label, option in options.items():
        name = _label(label, "option")
        if name in names:
            raise ValueError("Duplicate option label")
        names.add(name)
        values, delayed = _timed_payoffs(option)
        if states is None:
            states = values.keys()
        if values.keys() != states:
            raise ValueError("All options must cover the same states")
        if delayed:
            late.append(name)
        if min(values.values()) < -limit:
            excluded.append(name)
        else:
            feasible[name] = values
    worst = {}
    if feasible:
        best = {s: max(values[s] for values in feasible.values()) for s in states}
        worst = {name: max(best[s] - values[s] for s in states) for name, values in feasible.items()}
    minimum = min(worst.values(), default=None)
    return dict(unit=unit, late=sorted(late), excluded=sorted(excluded),
                worst_regret={name: _exact(value) for name, value in worst.items()},
                choices=sorted(name for name, value in worst.items() if value == minimum))
