"""Private evaluator. Pin a registry before opening outcomes. No solver imports."""

from datetime import datetime, timedelta
from fractions import Fraction
import json
from math import ceil, log, sqrt
from statistics import median_low
import sys

from council.analysis import _exact
from council.policy import key, timestamp, unique_pairs
from council.simulation.journal import digest
from council.simulation.market import copy_eligible, count, fields, flag

ARMS = ("simulation", "never", "frequency", "simple", "persistence")


def instant(t):
    return datetime.fromisoformat(timestamp(t))


def _documents(rows, cutoff):
    signals = {}
    seen = set()
    purged = []
    for row in rows:
        fields(row, "id at known published parents origin lag")
        alias = key(row["id"], "id")
        origin = key(row["origin"], "origin").casefold()
        if instant(row["known"]) < instant(row["published"]):
            raise ValueError("Public evidence cannot be known before publication")
        parents = row["parents"]
        if alias in seen or not isinstance(parents, list) or set(parents) - seen:
            raise ValueError("Document IDs must be unique and parents previously registered")
        seen.add(alias)
        if max(instant(row[k]) for k in ("at", "published", "known")) > cutoff or set(
            parents
        ).intersection(purged):
            purged.append(alias)
            continue
        lag = count(row["lag"], 1, 1000)
        if signals.setdefault(origin, lag) != lag:
            raise ValueError("Conflicting copies of one origin")
    return signals, purged


def _result(launch, row, as_of):
    end = launch + timedelta(days=60)
    if row is None:
        return ("pending" if as_of < end else "missing"), None
    fields(row, "id through known copied")
    through, known = instant(row["through"]), instant(row["known"])
    if not launch <= through <= known:
        raise ValueError("Invalid outcome chronology")
    day = None
    if row["copied"] is not None:
        at = instant(row["copied"])
        if not launch < at <= through:
            raise ValueError("Check first public copy time")
        if at <= end:
            day = ceil((at - launch) / timedelta(days=1))
    if as_of < end:
        return "pending", None
    if known > as_of:
        return "missing", None
    if through < end:
        return "censored", None
    return "eligible", day


def _index(rows, allowed):
    result = {}
    for row in rows:
        ref = key(row["id"], "id")
        if ref not in allowed or ref in result:
            raise ValueError("Unregistered or duplicate outcome")
        result[ref] = row
    return result


def freeze(registry):
    fields(registry, "origin population split launches history")
    key(registry["population"], "population")
    if registry["origin"] not in ("synthetic", "declared"):
        raise ValueError("Require explicit evaluation origin")
    split = instant(registry["split"])
    identities, ancestry = set(), set()
    past, future = {}, {}
    for item in registry["launches"]:
        fields(item, "id family organization actor at imitable documents", "links")
        links = item.get("links", [])
        if not isinstance(links, list) or len(links) > 64:
            raise ValueError("Bound launch relationships")
        roots = {key(v, "link").casefold() for v in links}
        # Synthetic v1 document aliases were scoped to each launch.
        if registry["origin"] == "declared":
            roots.update(key(d["origin"], "origin").casefold() for d in item["documents"])
        if roots & ancestry:
            raise ValueError("Group shared ancestry before registration")
        ancestry.update(roots)
        for field in ("id", "family", "organization", "actor"):
            token = field, key(item[field], field).casefold()
            if token in identities:
                raise ValueError("Group related launches and organizations before splitting")
            identities.add(token)
        launch = instant(item["at"])
        (past if launch < split else future)[item["id"]] = item
    history = _index(registry["history"], past)
    if not past or not future or history.keys() != past.keys():
        raise ValueError("Freeze the complete earlier history and later population")
    training = []
    for alias, row in past.items():
        launch = instant(row["at"])
        _documents(row["documents"], launch)
        state, day = _result(launch, history[alias], split)
        if state != "eligible":
            raise ValueError("Earlier launches need complete follow-up at split")
        training.append((launch, alias, day))
    training.sort()
    positives = [day for _, _, day in training if day]
    rate = Fraction(len(positives), len(training))
    predictions, invalidated, origins = {}, {}, {}
    for alias, row in future.items():
        signals, purged = _documents(row["documents"], instant(row["at"]))
        if purged:
            invalidated[alias] = purged
        origins[alias] = len(signals)
        lags = set(signals.values())
        simulated = "abstain"
        if len(lags) == 1:
            lag = lags.pop()
            simulated = next((d for d in range(1, 61) if copy_eligible(0, lag, d)), None)
        predictions[alias] = dict(
            simulation=simulated,
            never=None,
            simple=30 if flag(row["imitable"]) else None,
            frequency=median_low(positives) if rate >= Fraction(1, 2) else None,
            persistence=training[-1][2],
        )
    return dict(
        predictions=predictions,
        frequency=str(rate),
        origins=origins,
        invalidated=invalidated,  # legacy name for pre-exposure document purges
        purged=invalidated,
        digest=digest(["copy-60/1", registry, predictions]),
        level="Exploratory",
    )


def score(registry, pin, outcomes, as_of, exposed=None):
    locked = freeze(registry)
    if pin != locked["digest"]:
        raise ValueError("Registry or predictions changed. Re-register before scoring")
    observed = _index(outcomes, locked["predictions"])
    at = {r["id"]: instant(r["at"]) for r in registry["launches"]}
    states = dict(censored=0, pending=0, missing=0, eligible=0, abstained=0)
    exposed = [] if exposed is None else exposed
    if (not isinstance(exposed, list) or len(set(exposed)) != len(exposed)
            or set(exposed) - locked["predictions"].keys()):
        raise ValueError("Unknown exposed launch")
    pairs, eligible = [], []
    for alias, arms in locked["predictions"].items():
        status, day = _result(at[alias], observed.get(alias), instant(as_of))
        if alias in exposed:
            continue
        states[status] += 1
        if status == "eligible":
            eligible.append((arms, day))
            if arms["simulation"] == "abstain":
                states["abstained"] += 1
            else:
                pairs.append((arms, day))
    n = len(pairs)
    reports = {}
    for arm in ARMS:
        misses = false = ties = wins = breaches = 0
        timing = []
        loss = Fraction(0)
        for predictions, day in pairs:
            guess = predictions[arm]
            misses += bool(day) and not guess
            false += bool(guess) and not day
            if guess and day:
                timing.append(abs(guess - day))
            breaches += int(guess is not None and not 1 <= guess <= 60)
            sim_right = bool(predictions["simulation"]) == bool(day)
            right = bool(guess) == bool(day)
            ties += sim_right == right
            wins += sim_right and not right
            loss += (Fraction(locked["frequency"]) - int(bool(day))) ** 2
        losses = n - wins - ties
        bounds = None
        if n:
            radius = sqrt(2 * log(2 * 4 / 0.05) / n)
            diff = (wins - losses) / n
            bounds = [max(-1, diff - radius), min(1, diff + radius)]
        all_answers = [(a[arm], day) for a, day in eligible if a[arm] != "abstain"]
        mistakes = sum(bool(guess) != bool(day) for guess, day in all_answers)
        reports[arm] = dict(
            assessed=len(all_answers), all_errors=mistakes,
            abstained=len(eligible)-len(all_answers),
            loss_if_abstention_costs_one=mistakes+len(eligible)-len(all_answers),
            errors=misses + false,
            misses=misses,
            false_alarms=false,
            breaches=breaches,
            binary_regret=misses + false,
            timed=len(timing),
            timing_mae=_exact(Fraction(sum(timing), len(timing))) if timing else None,
            brier=_exact(loss / n) if arm == "frequency" and n else None,
            simulation_wins=wins,
            ties=ties,
            simulation_losses=losses,
            paired_interval=bounds,
        )
    return dict(
        **states,
        matched=n,
        planned=len(locked["predictions"]),
        arms=reports,
        invalidated=locked["invalidated"], purged=locked["purged"],
        exposed=sorted(exposed), invalidated_launches=len(exposed),
        comparison_valid=not exposed, independent_families=0, custody_verified=False,
        origin=registry["origin"],
        pin=pin,
        analyst="unavailable",
        level="Exploratory",
        retain="simple",
        release=False,
    )


if __name__ == "__main__":
    try:
        request = json.load(sys.stdin, object_pairs_hook=unique_pairs)
        result = freeze(**request) if "outcomes" not in request else score(**request)
        print(json.dumps(result, indent=2))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        sys.exit("Check registration, groups, knowledge dates and outcome fields")
