"""Small offline decision calculations using caller-supplied assumptions."""
from decimal import Decimal, Inexact, localcontext
from fractions import Fraction
import re

from .policy import text


def _number(value):
    # Preserve the declared decimal exactly. JSON floats are already rounded.
    if type(value) is int or (isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", value)):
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
        name = text(group["name"], "name").strip()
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
