"""Descriptive calibration on one frozen cohort, with explicit abstentions."""
from collections import defaultdict
from datetime import datetime
from fractions import Fraction

from .analysis import _exact, _number
from .policy import key


def register(events, equal_coverage, abstention_cost):
    if type(equal_coverage) is not bool:
        raise ValueError("Declare the coverage policy")
    cost = None if abstention_cost is None else _number(abstention_cost)
    if cost is not None and cost < 0:
        raise ValueError("Supply nonnegative abstention loss on the same scale")
    if not any(isinstance(r, dict) and "analysts" in r for r in events):
        if equal_coverage or cost is not None:
            raise ValueError("No analysts to compare")
        return None
    names = None
    for row in events:
        votes = row.get("analysts") if isinstance(row, dict) else None
        if not isinstance(votes, dict) or len(votes) != 2 or (names and set(votes) != names):
            raise ValueError("Freeze the same two analyst aliases on every event")
        names = {key(name, "analyst") for name in votes}
        for vote in votes.values():
            if vote is None and not equal_coverage:
                continue
            if vote is None or not 0 <= _number(vote) <= 1:
                raise ValueError("Check probability or prospective coverage requirement")
    return dict(equal_coverage=equal_coverage, abstention_cost=None if cost is None else _exact(cost))


def bins(rows):
    groups = defaultdict(list)
    for due, p, y in rows:
        groups[due, p].append(y)
    return [dict(horizon_seconds=seconds, probability=_exact(p), count=len(outcomes),
                 frequency=_exact(Fraction(sum(outcomes), len(outcomes))))
            for (seconds, p), outcomes in sorted(groups.items())]


def summarize(frozen, rows):
    def horizon(row):
        delta = datetime.fromisoformat(row["due_at"]) - datetime.fromisoformat(frozen)
        return _exact(Fraction(delta.days * 86400 + delta.seconds) +
                      Fraction(delta.microseconds, 1000000))

    eligible = [(f, int(item["occurred"])) for f, item in rows if item["state"] == "resolved"]
    result = dict(calibration=bins((horizon(f), _number(f["probability"]), y) for f, y in eligible))
    first = rows[0][0]
    if "analysts" not in first:
        return result
    policy = first["comparison_policy"]
    paired = [(f, y) for f, y in eligible if None not in f["analysts"].values()]
    analysts = {}
    for name in first["analysts"]:
        def probability(f):
            return _number(f["analysts"][name])
        predicted = sum(f["analysts"][name] is not None for f, _ in rows)
        scored = [(f, y) for f, y in eligible if f["analysts"][name] is not None]
        skipped = len(eligible) - len(scored)
        cost = policy["abstention_cost"]
        analysts[name] = dict(predicted=predicted, registered=len(rows), scored=len(scored),
            coverage=_exact(Fraction(predicted, len(rows))), eligible_abstentions=skipped,
            abstention_loss=None if cost is None else _exact(skipped * _number(cost)),
            matched_loss=_exact(sum((probability(f) - y)**2 for f, y in paired) / len(paired))
            if paired else None,
            calibration=bins((horizon(f), probability(f), y) for f, y in scored))
    result["comparison"] = dict(policy=policy, matched=len(paired), analysts=analysts,
        matched_events=[f["event"] for f, _ in paired], ranking=None,
        conclusion="insufficient_for_future_ranking")
    return result
