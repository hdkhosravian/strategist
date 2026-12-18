"""Matched offline warnings. All observed arms and costs are supplied synthetic data."""
from time import monotonic_ns
from . import digest, key, require, timestamp

ARMS = ("first", "second", "both", "first_plus_dates", "dates")
FIELDS = set("family language deadline available expected first second miss_cost hold_cost "
             "first_ms second_ms budget_ms unit".split())


def register(now, identity, *, observations, expires, confirm):
    expires = timestamp(expires)
    require(now < expires and confirm == "synthetic-only")
    require(isinstance(observations, list) and 1 <= len(observations) <= 128)
    families, units, dependencies = set(), set(), set()
    for item in observations:
        require(isinstance(item, dict) and set(item) - {"links"} == FIELDS)
        require(item["language"] in ("fa", "en") and item["unit"] in ("rial", "toman", "USD", "EUR"))
        units.add(item["unit"])
        links = item.get("links", [])
        require(isinstance(links, list) and len(links) <= 16)
        ancestry = {digest(key(n, "source").casefold()) for n in [item["family"], *links]}
        require(not ancestry.intersection(dependencies))
        dependencies.update(ancestry)
        families.add(digest(key(item["family"], "family").casefold()))
        dependencies.add(digest(["warning", timestamp(item["deadline"]), timestamp(item["available"])]))
        for k in ("deadline", "available"):
            timestamp(item[k])
        for k in ("first", "second", "expected"):
            require(item[k] is None or type(item[k]) is bool)
        for k in ("miss_cost", "hold_cost", "first_ms", "second_ms", "budget_ms"):
            require(type(item[k]) is int and 0 < item[k] <= 10**12)
    require(len(units) == 1 and len(families) == len(observations))
    plan = dict(identity=identity, expires=expires, dependencies=sorted(dependencies),
                fixtures=digest(observations), families=sorted(families), planned=len(families),
                protocol="synthetic-warnings-v1", arms=list(ARMS), unit=units.pop())
    return dict(state="registered", kind="warnings", plan=plan, expires=expires,
                registration=digest(plan))


def score(data):
    report = dict(planned=len(data), missing=0, blocked=0, completed=0, decision="retain",
                  independent_families=0, inference="synthetic only")
    report["boundary"] = dict(changed=0, elapsed_ns=0, extra_holds=0, rescued=0)
    report["coverage"] = {}
    report["unique_rescues"] = {"first": [], "second": []}
    for arm in ARMS:
        report["coverage"][arm] = dict(completed=0, missing=0, blocked=0, misses=0,
                                        false_holds=0, cost=0, ms=0)
        report[arm] = dict(missed=0, false_holds=0, loss=0, ms=0, wins=0, losses=0, ties=0,
                           en=0, fa=0, severe_misses=[])
    for item in data:
        a, b, expected = (item[k] for k in ("first", "second", "expected"))
        x, y = item["first_ms"], item["second_ms"]
        started = monotonic_ns()
        available, deadline = timestamp(item["available"]), timestamp(item["deadline"])
        late, strict = available > deadline, available >= deadline
        report["boundary"]["elapsed_ns"] += monotonic_ns() - started
        if late != strict:
            report["boundary"]["changed"] += 1
            if expected is not None:
                report["boundary"]["rescued" if expected else "extra_holds"] += 1
        both = None if None in (a, b) else a or b
        combined = None if a is None else a or late
        for arm, answer, elapsed in zip(ARMS, (a, b, both, combined, late), (x, y, x+y, x+1, 1)):
            coverage = report["coverage"][arm]
            if answer is None or expected is None:
                coverage["missing"] += 1
            elif elapsed > item["budget_ms"]:
                coverage["blocked"] += 1
            else:
                coverage["completed"] += 1
                coverage["ms"] += elapsed
                miss, hold = expected and not answer, answer and not expected
                coverage["misses"] += miss
                coverage["false_holds"] += hold
                coverage["cost"] += item["miss_cost"] * miss + item["hold_cost"] * hold
        if None in (a, b, expected):
            report["missing"] += 1
            continue
        # A fixed one millisecond allowance is a synthetic cost assumption.
        if max(x + y, x + 1) > item["budget_ms"]:
            report["blocked"] += 1
            continue
        report["completed"] += 1
        if expected and a != b:
            report["unique_rescues"]["first" if a else "second"].append(digest(item["family"]))
        base = item["miss_cost"] if expected and not a else item["hold_cost"] if a and not expected else 0
        for arm, answer, elapsed in zip(ARMS, (a, b, a or b, a or late, late), (x, y, x+y, x+1, 1)):
            stats = report[arm]
            missed, held = expected and not answer, answer and not expected
            loss = item["miss_cost"] * missed + item["hold_cost"] * held
            stats["missed"] += missed
            stats["false_holds"] += held
            stats[item["language"]] += loss
            stats["ms"] += elapsed
            stats["loss"] += loss
            stats["wins" if loss < base else "losses" if loss > base else "ties"] += 1
            if missed:
                stats["severe_misses"].append(digest(item["family"]))
    return report


def step(row, action, args):
    if action == "invalidate":
        require(set(args) == {"family"} and digest(key(args["family"], "family").casefold()) in row["plan"]["families"])
        row.update(state="invalidated")
        row.pop("report", None)
        return dict(state="invalidated")
    require(row["state"] == "registered" and action == "score"
            and set(args) == {"observations", "registration"}
            and args["registration"] == row["registration"] == digest(row["plan"]))
    if digest(args["observations"]) != row["plan"]["fixtures"]:
        row.update(state="invalidated")
        return dict(state="invalidated")
    row.update(state="scored", report=score(args["observations"]))
    return row["report"]
