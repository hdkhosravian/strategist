from datetime import datetime, timezone, timedelta
import unittest

from review.simulation_trial import freeze, score


def day(n):
    return (datetime(2025, 1, 1, tzinfo=timezone.utc) + timedelta(days=n)).isoformat()


def outcome(i, launch, lag):
    return dict(
        id=str(i),
        through=day(launch + 60),
        known=day(launch + 61),
        copied=day(launch + lag) if lag is not None else None,
    )


def document(alias, lag):
    return dict(
        id=alias, at=day(20), known=day(30), published=day(29), parents=[], origin=alias, lag=lag
    )


def fixture():
    launches = [
        dict(
            id=str(i),
            family="f" + str(i),
            organization="o" + str(i),
            actor="a" + str(i),
            at=day(t),
            imitable=True,
            documents=[] if t < 90 else [document("q", lag)],
        )
        for i, (t, lag) in enumerate(
            [(0, 14), (10, 100), (100, 60), (110, 8), (120, 80), (130, 21)]
        )
    ]
    return dict(
        origin="synthetic",
        population="launches",
        split=day(90),
        launches=launches,
        history=[outcome(0, 0, 14), outcome(1, 10, None)],
    )


def results():
    return [
        outcome(2, 100, 60),
        outcome(3, 110, None),
        outcome(4, 120, 11),
        dict(outcome(5, 130, None), through=day(150)),
    ]


class Trial(unittest.TestCase):
    def test_s058_exact_boundary_and_measured_failure(self):
        plan = fixture()
        frozen = freeze(plan)
        report = score(plan, frozen["digest"], results(), day(200))
        self.assertEqual((report["matched"], report["censored"]), (3, 1))
        sim = report["arms"]["simulation"]
        self.assertEqual((sim["misses"], sim["false_alarms"], sim["timing_mae"]), (1, 1, "0"))
        self.assertEqual(report["arms"]["simple"]["errors"], 1)
        self.assertEqual(report["arms"]["frequency"]["brier"], "0.25")
        self.assertEqual(report["retain"], "simple")
        self.assertEqual(report["arms"]["never"]["errors"], 2)
        self.assertEqual(report["analyst"], "unavailable")
        self.assertEqual(score(plan, frozen["digest"], [], day(200))["missing"], 4)
        plan["launches"][-1]["family"] = "changed"
        with self.assertRaises(ValueError):
            score(plan, frozen["digest"], results(), day(200))

    def test_leak_invalidates_dependent_inputs(self):
        spec = fixture()
        clean = freeze(spec)
        docs = spec["launches"][2]["documents"]
        docs.append(dict(document("release", 5), published=day(101), known=day(102)))
        docs.append(dict(document("rewrite", 5), parents=["release"]))
        docs.append(dict(document("copy", 60), origin="q"))
        replay = freeze(spec)
        self.assertEqual(replay["predictions"], clean["predictions"])
        self.assertEqual(replay["invalidated"], {"2": ["release", "rewrite"]})
        self.assertNotEqual(clean["digest"], replay["digest"])
        self.assertEqual(replay["origins"]["2"], 1)
        spec["launches"][2]["documents"] = docs[1:3]
        f = freeze(spec)
        self.assertEqual(score(spec, f["digest"], results(), day(200))["abstained"], 1)

    def test_groups_and_censoring(self):
        for field in ("actor", "organization", "family"):
            spec = fixture()
            spec["launches"][-1][field] = spec["launches"][0][field]
            with self.assertRaises(ValueError):
                freeze(spec)
        spec = fixture()
        pin = freeze(spec)["digest"]
        for rows in (results() * 2, [dict(results()[0], copied=day(99))]):
            with self.assertRaises(ValueError):
                score(spec, pin, rows, day(200))
        self.assertEqual(score(spec, pin, results(), day(159))["pending"], 4)
