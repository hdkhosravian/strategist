"""Evaluator-only paired arithmetic. Do not copy labels into a participant packet."""
from fractions import Fraction
from hashlib import sha256
from math import isqrt
import json
import sys

from council.analysis import _exact
from council.policy import key, unique_pairs

ARMS = ("current", "episode", "scoped")
FLAGS = ("obsolete", "irrelevant", "counterexample", "disclosure", "critical")


def _aliases(values):
    if not isinstance(values, list) or len({key(v, "alias") for v in values}) != len(values):
        raise ValueError("Use distinct opaque references")
    return set(values)


def registry_digest(registry):
    raw = json.dumps(registry, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def lower_bound(net, count):
    # Hoeffding for [-1,1] paired changes, alpha=.05/4. Use 8.765 > 2 ln(80)
    # and round the radius up and mean down to millionths.
    scale = 10**6
    radius = isqrt(8765 * scale**2 // (1000 * count)) + 1
    return _exact(Fraction(max(-scale, net * scale // count - radius), scale))


def evaluate(registry, results, digest=None):
    if not isinstance(registry, list) or not registry or not isinstance(results, list):
        raise ValueError("Require the complete registry and available adjudications")
    groups, expected, seen = {}, {}, set()
    for entry in registry:
        if not isinstance(entry, dict) or entry.keys() != {"family","language","relevant"}:
            raise ValueError("Unexpected registry fields")
        family, lang = key(entry["family"], "family").casefold(), entry["language"]
        if lang not in ("en", "fa") or (family, lang) in expected:
            raise ValueError("Duplicate or unknown family/language")
        relevant = entry["relevant"]
        expected[family, lang] = None if relevant is None else _aliases(relevant)
        groups.setdefault(lang, []).append(family)
    for result in results:
        if not isinstance(result, dict) or result.keys() != {"family","language","arms"}:
            raise ValueError("Use one result per registered pair")
        pair = result["family"].casefold(), result["language"]
        if pair not in expected or pair in seen:
            raise ValueError("Unknown or duplicate pair")
        seen.add(pair)
        arms = result["arms"]
        if not isinstance(arms, dict) or arms.keys() != set(ARMS):
            raise ValueError("Declare missing arms with null")
        for arm in arms.values():
            if arm is None:
                continue
            if (not isinstance(arm, dict) or arm.keys() != {"correct","retrieved",*FLAGS}
                    or any(type(arm[k]) is not bool for k in ("correct", *FLAGS))):
                raise ValueError("Require complete independent labels")
            _aliases(arm["retrieved"])
    fingerprint = registry_digest(registry)
    if digest is not None and digest != fingerprint:
        raise ValueError("Registry differs from the pretrial digest")
    collected = {(r["family"].casefold(),r["language"]): r["arms"] for r in results}
    reports = {}
    for lang, families in groups.items():
        pairs = [(f, collected.get((f,lang), {})) for f in families]
        matched = [(f, a) for f,a in pairs if all(a.get(k) for k in ARMS)]
        summaries = {}
        for name in ARMS:
            rescued = harmed = hits = relevant = 0
            for family, arms in matched:
                base, arm = arms["current"]["correct"], arms[name]
                rescued += not base and arm["correct"]
                harmed += base and not arm["correct"]
                labels = expected[family,lang]
                if labels:
                    hits += len(labels.intersection(arm["retrieved"][:5]))
                    relevant += len(labels)
            # Even an unmatched or aborted trial can contain a critical violation.
            returned = [a[name] for _,a in pairs if a.get(name)]
            bound = (lower_bound(rescued-harmed, len(matched))
                     if name != "current" and len(matched) == len(pairs) else None)
            summaries[name] = dict(lower_95=bound, rescued=rescued, harmed=harmed, unchanged=len(matched)-rescued-harmed,
                net=rescued-harmed, net_rate=_exact(Fraction(rescued-harmed,len(matched))) if matched else None,
                relevant=relevant, hits=hits, recall_at_five=_exact(Fraction(hits,relevant)) if relevant else None,
                returned=len(returned), **{k:sum(r[k] for r in returned) for k in FLAGS})
        reports[lang] = dict(planned=len(pairs), matched=len(matched), missing=len(pairs)-len(matched),
            matched_families=[f for f,_ in matched], arms=summaries)
    blocked = any(r["disclosure"] or r["critical"] or r["obsolete"]
                  for v in reports.values() for r in v["arms"].values())
    complete = (digest is not None and not blocked and set(reports) == {"en", "fa"}
                and all(r["matched"] >= 30 and not r["missing"] for r in reports.values()))
    targets = {name: complete and all(
        10 * r["arms"][name]["net"] >= r["matched"]
        and Fraction(r["arms"][name]["lower_95"]) > 0 for r in reports.values())
        for name in ("episode", "scoped")}
    return dict(registry_digest=fingerprint, meets_numeric_target=targets,
                languages=reports, declared_families=len({f for f,_ in expected}),
                independent_families=0, returned=len(seen), custody_verified=False,
                bounds_conditional_on_independence=True,
                release="blocked" if blocked else "inconclusive", retain="current")


if __name__ == "__main__":
    try:
        print(json.dumps(evaluate(**json.load(sys.stdin, object_pairs_hook=unique_pairs)), indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        sys.exit("Check the private registry and adjudication fields")
