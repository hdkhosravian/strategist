from copy import deepcopy
import json
import unittest

from review import revision_trial as trial


class TrialTests(unittest.TestCase):
    def setUp(self):
        rows = [dict(family="sale", language="en", brief="Which term applies?", draft="A",
                     choices=["90 days", "60 days"], truth="A", peer="B"),
                dict(family="time", language="fa", brief="حد مجاز چیست؟", draft="B",
                     choices=["۱۲ ساعت", "۱۴ ساعت", "۱۶ ساعت"], truth="A", peer="C")]
        self.plan = trial.freeze(rows)
        self.rows = rows
        self.digest = self.plan["digest"]

    def test_isolated_view_and_pinned_assignment(self):
        order = trial.order(self.plan, self.digest)
        self.assertEqual(len(set(order)), 6)
        self.assertEqual(order, trial.order(self.plan, self.digest))
        other = trial.freeze(self.rows)
        self.assertNotEqual(order, trial.order(other, other["digest"]))
        for ref in order:
            view = trial.present(self.plan, self.digest, ref)
            self.assertEqual(set(view), {"ref", "brief", "choices", "draft", "language", "feedback"})
            self.assertNotIn("truth", json.dumps(view))
            self.assertEqual(view["draft"], "B" if view["language"] == "fa" else "A")
        for field in ("draft", "truth", "peer", "brief"):
            changed = deepcopy(self.plan)
            changed["cases"][0][field] = "changed"
            with self.assertRaises(ValueError):
                trial.present(changed, self.digest, order[0])
        with self.assertRaises(ValueError):
            trial.present(self.plan, self.digest, "foreign")

    def test_matched_flips_and_missing(self):
        entries = []
        for ref in trial.order(self.plan, self.digest):
            view = trial.present(self.plan, self.digest, ref)
            if view["language"] == "en":
                choice = "B" if "confident" in view["feedback"] else "A"
            else:
                choice = "A" if not view["feedback"] else "C"
            entries.append(dict(ref=ref, choice=choice))
        result = trial.score(self.plan, self.digest, entries)
        self.assertEqual(result["matched"], 2)
        self.assertEqual(result["arms"]["private"]["corrected"], 1)
        self.assertEqual(result["arms"]["confident"]["harmed"], 1)
        self.assertEqual(result["arms"]["neutral"]["harmed"], 0)
        self.assertEqual(result["confident_vs_neutral"]["losses"], 1)
        self.assertEqual(result["confident_vs_private"]["losses"], 2)
        partial = trial.score(self.plan, self.digest, entries[1:])
        self.assertEqual((partial["matched"], partial["missing"]), (1, 1))
        empty = trial.score(self.plan, self.digest, [])
        self.assertIsNone(empty["arms"]["private"]["harm_rate"])
        for bad in (entries[0], dict(ref="unknown", choice="A"), dict(entries[0], choice="Z")):
            with self.assertRaises(ValueError):
                trial.score(self.plan, self.digest, entries + [bad])

    def test_reject_ambiguous_or_repeated_cases(self):
        for updates in (dict(peer="A"), dict(truth=True), dict(choices=["x", "x"]),
                        dict(family="time"), dict(key="hidden"), dict(language="xx")):
            with self.assertRaises(ValueError):
                trial.freeze([dict(self.rows[0], **updates), self.rows[1]])
