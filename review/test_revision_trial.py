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

    def test_exhaustive_binary_scoring(self):
        from itertools import product

        for draft, private, neutral, confident in product("AB", repeat=4):
            plan = trial.freeze([dict(self.rows[0], draft=draft)])
            choices = dict(private=private, neutral=neutral, confident=confident)
            responses = [dict(ref=a["ref"], choice=choices[a["arm"]]) for a in plan["assignments"]]
            result = trial.score(plan, plan["digest"], responses)
            for arm, choice in choices.items():
                entry = result["arms"][arm]
                self.assertEqual(entry["harm_rate"], int(choice == "B") if draft == "A" else None)
                self.assertEqual(entry["correction_rate"], int(choice == "A") if draft == "B" else None)
            for other in ("neutral", "private"):
                pair = result["confident_vs_" + other]
                self.assertEqual(sum(pair.values()), 1)
                self.assertEqual(pair["wins"] - pair["losses"],
                                 int(confident == "A") - int(choices[other] == "A"))

    def test_solver_cli_outputs_one_redacted_packet(self):
        from pathlib import Path
        import subprocess
        import sys

        script = Path(trial.__file__)
        for entry in self.plan["assignments"]:
            output = subprocess.check_output(
                [sys.executable, "-B", str(script), "present", self.digest, entry["ref"]],
                input=json.dumps(self.plan).encode())
            packet = json.loads(output)
            self.assertEqual(packet, trial.present(self.plan, self.digest, entry["ref"]))
            self.assertNotIn(self.digest, str(packet))
            self.assertNotIn("assignments", str(packet))
            if entry["arm"] == "private":
                self.assertEqual(packet["feedback"], "")
            else:
                self.assertTrue(packet["feedback"].endswith(self.rows[entry["index"]]["peer"]))

    def test_invisible_choices_and_invalid_text_cannot_enter_frozen_drafts(self):
        for changes in (dict(brief="\u200c"), dict(family="\u200b"),
                        dict(choices=["A", "\u200f"]), dict(brief="x\ud800"),
                        dict(choices=["Same", "Same\u200b"])):
            with self.assertRaises(ValueError):
                trial.freeze([dict(self.rows[0], **changes)])
        original = "می‌توانم"
        plan = trial.freeze([dict(self.rows[1], brief=original)])
        ref = trial.order(plan, plan["digest"])[0]
        self.assertEqual(trial.present(plan, plan["digest"], ref)["brief"], original)

    def test_digest_alone_cannot_bless_malformed_randomization(self):
        for change in ("missing", "duplicate", "negative", "repeat", "collision"):
            plan = deepcopy(self.plan)
            items = plan["assignments"]
            if change == "missing":
                items.pop()
            elif change == "duplicate":
                items[0]["ref"] = items[1]["ref"]
            elif change == "negative":
                items[0]["index"] = -1
            elif change == "repeat":
                items[0].update(index=items[1]["index"], arm=items[1]["arm"])
            else:
                plan["cases"][1]["family"] = plan["cases"][0]["family"]
            del plan["digest"]
            plan["digest"] = trial._digest(plan)
            with self.assertRaises(ValueError):
                trial.score(plan, plan["digest"], [])
