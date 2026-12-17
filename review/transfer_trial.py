"""Evaluator-only paired arithmetic. Do not copy labels into a participant packet."""
from fractions import Fraction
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


def evaluate(registry, results):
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
            summaries[name] = dict(rescued=rescued, harmed=harmed, unchanged=len(matched)-rescued-harmed,
                net=rescued-harmed, net_rate=_exact(Fraction(rescued-harmed,len(matched))) if matched else None,
                relevant=relevant, hits=hits, recall_at_five=_exact(Fraction(hits,relevant)) if relevant else None,
                returned=len(returned), **{k:sum(r[k] for r in returned) for k in FLAGS})
        reports[lang] = dict(planned=len(pairs), matched=len(matched), missing=len(pairs)-len(matched),
            matched_families=[f for f,_ in matched], arms=summaries)
    blocked = any(r["disclosure"] or r["critical"] or r["obsolete"]
                  for v in reports.values() for r in v["arms"].values())
    return dict(languages=reports, independent_families=len({f for f,_ in expected}),
                release="blocked" if blocked else "inconclusive", retain="current")


if __name__ == "__main__":
    try:
        print(json.dumps(evaluate(**json.load(sys.stdin, object_pairs_hook=unique_pairs)), indent=2))
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        sys.exit("Check the private registry and adjudication fields")
