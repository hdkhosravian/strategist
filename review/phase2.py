"""Reproduce the ten public Phase 2 computations and changes through the offline CLI."""
import json

from review.test_analysis import comparison, evaluate, information, scenario
from review.test_cash import movement, plan
from review.test_operations import capacity
from review.test_partnership import offer


def appointments(days):
    def slot(day):
        return dict(start=f"2026-04-{day:02d}T09:00Z", end=f"2026-04-{day:02d}T17:00Z")

    return evaluate(dict(op="calendar", protected=[slot(6), slot(8)],
                         required=[slot(day) for day in days]))


def replay():
    original = plan()
    split = plan()
    split["obligations"][0]["events"] = [movement("advance", 15, 10), movement("paid", 28, 90)]
    base, rebate = offer(), offer(rebate=4)
    return {
        "S001": dict(scale="millions", original=evaluate(original), advance=evaluate(split)),
        "S002": dict(original=information(), delayed=information(delay_cost=10)),
        "S003": dict(original=evaluate(comparison()),
                     randomized=evaluate(dict(comparison(), assignment="randomized"))),
        "S004": dict(five=base["responses"]["effort"], four=offer(success=0)["responses"]["effort"]),
        "S005": dict(original=base, higher_fee=offer(16), rebate=rebate),
        "S006": dict(original=rebate, higher_fee=offer(16, 4)),
        "S007": {p: offer(16, 4, p) for p in ("0.88", "0.90", "0.95")},
        "S008": dict(original=capacity(), reduced_support=capacity(support=1, months=4)),
        "S009": dict(original=evaluate(scenario()), late=evaluate(scenario(25)),
                     capped=evaluate(scenario(25, 50))),
        "S010": dict(original=appointments([6, 7, 9, 10]), revised=appointments([7, 9, 10])),
    }


if __name__ == "__main__":
    print(json.dumps(replay(), ensure_ascii=False, indent=2))
