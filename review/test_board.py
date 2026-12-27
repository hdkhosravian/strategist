"""Investigation board: the rules that keep deep runs from giving up early or looping forever."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from council import board

TIMEOUT = dict(first_idea_accepted="No, checked two alternatives", what_does_not_fit="Volume fell while price rose",
               alternatives="Short covering instead of new buying", worst_case="Data is a week stale")
GAP = dict(why="Exchange data is private", decision_impact="Moderate: changes size, not direction",
           would_close="Owner exports positions from their broker")


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "board.sqlite3"
        self.env = mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": str(self.path)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def call(self, action, **request):
        return board.handle(action, request, self.path)

    def run_with_need(self, tier="standard", decisive=True, value=0.9, uncertainty=0.8):
        run = self.call("start", question="Where will gold trade in two weeks?",
                        resolution="Spot XAU/USD close on 2027-01-08", tier=tier)["run_id"]
        need = self.call("add_need", run_id=run, kind="need", title="Large-player positioning",
                         question="Which side are large players on, and how big?", serves="direction of the signal",
                         changes_if="net short build-up reverses the signal", decisive=decisive, value=value,
                         uncertainty=uncertainty)
        return run, need["need_id"], need["budget"]

    def plan(self, run, need, levels=(1, 2, 3, 5, 8)):
        return self.call("plan_routes", run_id=run, need_id=need, expectation="Managed money net long near 100k",
                         routes=[dict(level=lvl, signature=f"route-{lvl}.example.com" if lvl < 4 else f"method:{lvl}",
                                      description=board.LADDER[lvl]) for lvl in levels])

    def test_start_requires_resolution_and_tier(self):
        with self.assertRaises(ValueError):
            self.call("start", question="q", resolution="", tier="deep")
        with self.assertRaises(ValueError):
            self.call("start", question="q", resolution="r", tier="extreme")
        started = self.call("start", question="q", resolution="r", tier="deep")
        self.assertEqual(started["limits"]["need_attempts"], 20)
        self.assertEqual(len(started["operators"]), 12)

    def test_budget_follows_value_of_information(self):
        run, _, high = self.run_with_need(value=1.0, uncertainty=1.0)
        low = self.call("add_need", run_id=run, title="Minor detail", question="q", serves="s", changes_if="c",
                        decisive=False, value=0.1, uncertainty=0.1)["budget"]
        self.assertGreater(high, low)
        self.assertGreaterEqual(low, 3)
        with self.assertRaises(ValueError):
            self.call("add_need", run_id=run, title="Large-player positioning", question="q", serves="s",
                      changes_if="c", decisive=False, value=0.5, uncertainty=0.5)

    def test_decisive_route_plan_needs_fallback_levels(self):
        run, need, _ = self.run_with_need()
        with self.assertRaises(ValueError):
            self.plan(run, need, levels=(1, 2, 3))      # no method, footprint, estimate or owner route
        self.assertEqual(self.plan(run, need)["levels"], [1, 2, 3, 5, 8])

    def test_ladder_rules_refuse_repeats_blocked_hosts_and_third_miss(self):
        run, need, _ = self.run_with_need()
        self.plan(run, need)
        url = "https://www.route-1.example.com/positions"
        self.assertTrue(self.call("check_route", run_id=run, need_id=need, level=1, url=url)["allowed"])
        first = self.call("attempt", run_id=run, need_id=need, level=1, url=url, outcome="transient")
        self.assertIn("retry this route once", " ".join(first["advice"]))
        self.assertTrue(self.call("check_route", run_id=run, need_id=need, level=1, url=url)["allowed"])
        self.call("attempt", run_id=run, need_id=need, level=1, url=url, outcome="blocked")
        check = self.call("check_route", run_id=run, need_id=need, level=1, url=url)
        self.assertFalse(check["allowed"])
        joined = " ".join(check["refused"])
        self.assertIn("already tried", joined)
        self.assertIn("missed twice", joined)
        other = self.call("check_route", run_id=run, need_id=need, level=2,
                          url="https://route-1.example.com/other-page")
        self.assertIn("circuit open", " ".join(other["refused"]))
        self.assertEqual(check["next_level"], 2)
        repeat = self.call("attempt", run_id=run, need_id=need, level=1, url=url, outcome="blocked")
        self.assertIn("Rule broken", " ".join(repeat["advice"]))
        flagged = self.call("review", run_id=run, need_id=need)["findings"][0]["issues"]
        self.assertTrue(any("broke a route rule" in i for i in flagged))

    def test_blocked_host_is_remembered_by_the_next_run(self):
        run, need, _ = self.run_with_need()
        self.plan(run, need)
        self.call("attempt", run_id=run, need_id=need, level=1, url="https://blocker.example.org/a", outcome="blocked")
        nxt = self.call("start", question="Gold positioning again", resolution="r", tier="quick")
        self.assertIn("blocker.example.org", nxt["known_blocked_hosts"])
        run2, need2 = nxt["run_id"], self.call("add_need", run_id=nxt["run_id"], title="t", question="q",
                                               serves="s", changes_if="c", decisive=False, value=0.5,
                                               uncertainty=0.5)["need_id"]
        refused = self.call("check_route", run_id=run2, need_id=need2, level=2, url="https://blocker.example.org/b")
        self.assertIn("circuit open", " ".join(refused["refused"]))
        ok = self.call("attempt", run_id=run2, need_id=need2, level=2, url="https://blocker.example.org/b",
                       outcome="success")
        self.assertFalse(any("Rule broken" in a for a in ok["advice"]))   # a real success is information

    def test_budget_spent_forces_close(self):
        run, need, budget = self.run_with_need(decisive=False, value=0.1, uncertainty=0.1)
        for i in range(budget):
            self.call("attempt", run_id=run, need_id=need, level=min(i + 1, 7), signature=f"method:try{i}",
                      outcome="silent")
        check = self.call("check_route", run_id=run, need_id=need, level=8, signature="method:last")
        self.assertIn("budget is spent", " ".join(check["refused"]))

    def test_answer_needs_opened_evidence_and_decisive_strength(self):
        run, need, _ = self.run_with_need(tier="quick")      # one analyst per need
        self.plan(run, need)
        base = dict(run_id=run, need_id=need, status="answered", owner="positioning-a", answer="Net long 107k",
                    confidence="moderate", timeout=TIMEOUT)
        self.assertFalse(self.call("close", **base)["closed"])
        self.call("evidence", run_id=run, need_id=need, claim="Net long 107k", url="https://blog.example.com",
                  origin="blog", reliability="D", credibility="3", rung=6, opened=False)
        rejected = self.call("close", **base)
        self.assertIn("Snippets do not count", " ".join(rejected["rejected"]))
        self.call("evidence", run_id=run, need_id=need, claim="Net long 107k", url="https://analyst.example.com",
                  origin="analyst", reliability="C", credibility="2", rung=5, opened=True)
        self.assertIn("decisive need needs", " ".join(self.call("close", **base)["rejected"]))
        self.call("evidence", run_id=run, need_id=need, claim="COT disaggregated 107,000 net long",
                  url="https://www.cftc.gov/dea/futures/deacmxsf.htm", origin="CFTC", reliability="A",
                  credibility="1", rung=1, opened=True)
        with self.assertRaises(ValueError):
            self.call("close", **{**base, "timeout": {"first_idea_accepted": "no"}})
        self.assertTrue(self.call("close", **base)["closed"])

    def test_gap_only_after_ladder_walked(self):
        run, need, _ = self.run_with_need(tier="quick")      # one analyst per need
        self.plan(run, need)
        base = dict(run_id=run, need_id=need, status="gap", owner="positioning-a", answer="Not public",
                    confidence="low", timeout=TIMEOUT, gap=GAP)
        self.call("attempt", run_id=run, need_id=need, level=1, url="https://route-1.example.com/x", outcome="blocked")
        self.call("attempt", run_id=run, need_id=need, level=2, url="https://route-2.example.com/x", outcome="blocked")
        rejected = self.call("close", **base)
        self.assertIn("ladder was not walked", " ".join(rejected["rejected"]))
        self.call("attempt", run_id=run, need_id=need, level=3, url="https://route-3.example.com/x", outcome="silent")
        self.call("attempt", run_id=run, need_id=need, level=5, signature="method:footprints", outcome="partial")
        self.assertFalse(self.call("close", **{**base, "gap": {"why": "x"}})["closed"])
        self.assertTrue(self.call("close", **base)["closed"])

    def test_deep_decisive_needs_second_opinion_and_disagreement_opens_contradiction(self):
        run, need, _ = self.run_with_need(tier="deep")
        self.plan(run, need)
        self.call("evidence", run_id=run, need_id=need, claim="COT", url="https://www.cftc.gov/x", origin="CFTC",
                  reliability="A", credibility="1", rung=1, opened=True)
        first = self.call("close", run_id=run, need_id=need, status="answered", owner="a", answer="Longs dominate",
                          verdict="bullish positioning", direction=1, confidence="moderate", timeout=TIMEOUT)
        self.assertEqual(first["status"], "second_opinion")
        self.assertFalse(first["closed"])
        second = self.call("close", run_id=run, need_id=need, status="answered", owner="b", answer="Longs fading",
                           verdict="bearish positioning", direction=-1, confidence="moderate", timeout=TIMEOUT)
        self.assertTrue(second["closed"])
        self.assertIsNotNone(second["contradiction"])
        state = self.call("status", run_id=run)
        self.assertEqual(len(state["unresolved_contradictions"]), 1)
        self.call("resolve", run_id=run, link_id=state["unresolved_contradictions"][0]["id"], outcome="open",
                  resolution="Different horizons; kept as dissent")
        self.assertEqual(self.call("status", run_id=run)["unresolved_contradictions"], [])

    def test_rework_is_limited(self):
        run, need, budget = self.run_with_need()
        first = self.call("rework", run_id=run, need_id=need, reason="Used a blog instead of CFTC")
        self.assertTrue(first["reopened"])
        self.assertGreater(first["added_budget"], 0)
        self.call("rework", run_id=run, need_id=need, reason="Still no primary data")
        self.assertFalse(self.call("rework", run_id=run, need_id=need, reason="again")["reopened"])

    def test_stop_rule_saturation_and_forced_stop(self):
        run, need, _ = self.run_with_need(tier="quick", decisive=False)
        state = self.call("status", run_id=run)
        self.assertFalse(state["can_stop"])
        self.assertTrue(any("root operators" in r for r in state["stop_blockers"]))
        extra = [self.call("add_need", run_id=run, title=f"Angle {i}", question="q", serves="s", changes_if="c",
                           decisive=False, value=0.2, uncertainty=0.2)["need_id"] for i in range(2)]
        considered = ["covered by positioning need", "not relevant to a two-week horizon", "no public data exists"]
        for i, op in enumerate(board.OPERATORS):
            added = [need, *extra] if i == 0 else []
            self.call("pass", run_id=run, kind="expansion", scope="root", operator=op, added_need_ids=added,
                      considered=considered)
        self.call("pass", run_id=run, kind="audit", scope="root", added_need_ids=[], considered=considered)
        self.plan(run, need, levels=(1, 2))
        self.call("evidence", run_id=run, need_id=need, claim="c", url="https://www.cftc.gov/x", origin="CFTC",
                  reliability="A", credibility="1", rung=1, opened=True)
        self.call("close", run_id=run, need_id=need, status="answered", owner="a", answer="x", confidence="high",
                  timeout=TIMEOUT, leads=["Check options open interest"])
        blockers = self.call("status", run_id=run)["stop_blockers"]
        self.assertTrue(any("leads" in b for b in blockers))
        self.assertTrue(any("snapshot" in b for b in blockers))
        lead = self.call("status", run_id=run)["unused_leads"][0]["id"]
        self.call("use_lead", run_id=run, lead_id=lead, outcome="dismissed: covered by positioning need")
        for extra_need in extra:
            self.call("drop", run_id=run, need_id=extra_need, reason="covered by the positioning need")
        self.call("snapshot", run_id=run, answer="Current best answer")
        state = self.call("status", run_id=run)
        self.assertTrue(state["can_stop"], state["stop_blockers"])
        self.assertEqual(state["stop_reason"], "saturated")
        with self.assertRaises(ValueError):
            self.call("finish", run_id=run, lessons=[])
        self.assertTrue(self.call("finish", run_id=run, lessons=["cftc.gov works for positioning"])["finished"])
        again = self.call("start", question="Where will gold trade next month?", resolution="r", tier="quick")
        self.assertIn("cftc.gov works for positioning", again["lessons"])

    def test_empty_passes_must_show_work_and_thin_expansion_blocks_stop(self):
        run, need, _ = self.run_with_need(tier="standard", decisive=False)
        with self.assertRaises(ValueError):
            self.call("pass", run_id=run, kind="expansion", scope="root", operator="actors", added_need_ids=[])
        considered = ["Gulf states covered by the regional need", "Russia has no lever on this market",
                      "China covered by the central-bank need"]
        for op in board.OPERATORS:
            self.call("pass", run_id=run, kind="expansion", scope="root", operator=op, added_need_ids=[],
                      considered=considered)
        blockers = self.call("status", run_id=run)["stop_blockers"]
        self.assertTrue(any("root expansion is thin" in b for b in blockers))

    def test_first_timeout_is_free_but_counts_for_the_run(self):
        run, need, budget = self.run_with_need()
        self.call("attempt", run_id=run, need_id=need, level=1, url="https://slow.example.com/a", outcome="transient")
        state = json.loads((self.path.parent / "runs" / f"{run}.json").read_text())
        self.assertEqual(state["needs"][need]["used"], 0)
        self.assertEqual(state["attempts"], 1)
        self.call("attempt", run_id=run, need_id=need, level=1, url="https://slow.example.com/a", outcome="transient")
        state = json.loads((self.path.parent / "runs" / f"{run}.json").read_text())
        self.assertEqual(state["needs"][need]["used"], 1)

    def test_open_needs_block_stop_until_closed_or_dropped(self):
        run, need, _ = self.run_with_need(tier="quick", decisive=False)
        other = self.call("add_need", run_id=run, title="China and Russia", question="q", serves="s", changes_if="c",
                          decisive=False, value=0.3, uncertainty=0.5)["need_id"]
        blockers = self.call("status", run_id=run)["stop_blockers"]
        self.assertTrue(any("China and Russia" in b for b in blockers))
        with self.assertRaises(ValueError):
            self.call("drop", run_id=run, need_id=other, reason="")
        self.assertTrue(self.call("drop", run_id=run, need_id=other, reason="merged into the actors need")["dropped"])
        self.assertFalse(any("China and Russia" in b for b in self.call("status", run_id=run)["stop_blockers"]))
        deep = self.call("start", question="q", resolution="r", tier="deep")["run_id"]
        self.assertTrue(any("three lenses" in b for b in self.call("status", run_id=deep)["stop_blockers"]))
        decisive = self.call("add_need", run_id=deep, title="t", question="q", serves="s", changes_if="c",
                             decisive=True, value=0.9, uncertainty=0.9)["need_id"]
        with self.assertRaises(ValueError):
            self.call("drop", run_id=deep, need_id=decisive, reason="no time")

    def test_deadline_forces_stop_only_with_snapshot(self):
        run, _, _ = self.run_with_need()
        db = board.connect(self.path)
        db.execute("UPDATE runs SET deadline='2000-01-01T00:00:00+00:00' WHERE id=?", (run,))
        db.commit()
        db.close()
        state = self.call("status", run_id=run)
        self.assertTrue(state["out_of_time"])
        self.assertFalse(state["can_stop"])
        self.call("snapshot", run_id=run, answer="best so far")
        state = self.call("status", run_id=run)
        self.assertTrue(state["can_stop"])
        self.assertEqual(state["stop_reason"], "budget or deadline spent")

    def test_status_files_are_published_for_the_shim_and_relay(self):
        run, need, _ = self.run_with_need()
        status = json.loads((self.path.parent / "runs" / f"{run}.json").read_text())
        self.assertIn(need, status["needs"])
        self.assertIn("Large-player positioning", (self.path.parent / "runs" / f"{run}.md").read_text())

    def test_review_flags_weak_answers(self):
        run, need, _ = self.run_with_need(decisive=False)
        self.plan(run, need, levels=(1,))
        self.call("evidence", run_id=run, need_id=need, claim="RSI 43", figure="43", url="https://site.example.com",
                  origin="site", reliability="C", credibility="3", rung=5, opened=True)
        self.call("close", run_id=run, need_id=need, status="answered", owner="a", answer="RSI 43",
                  confidence="moderate", timeout=TIMEOUT)
        issues = self.call("review", run_id=run)["findings"][0]["issues"]
        self.assertTrue(any("derived figure" in i for i in issues))

    def test_points_are_stored_listed_and_updated_within_one_run(self):
        run, need, _ = self.run_with_need()
        other = self.call("start", question="Another question?", resolution="r", tier="quick")["run_id"]
        first = self.call("point", run_id=run, kind="fact", text="What does clause 7 of the lease say?", needs=[need], source="open")["point_id"]
        self.call("point", run_id=other, kind="goal", text="Keep the shop or leave?", needs=[], source="open")
        listed = self.call("points", run_id=run)["points"]
        self.assertEqual([(p["id"], p["kind"], p["needs"], p["status"], p["closed"]) for p in listed], [(first, "fact", [need], "raised", None)])
        options = [dict(label="below 210 (assumed)", leads_to="stay"), dict(label="above 210", leads_to="leave")]
        point = self.call("point_update", run_id=run, point_id=first, status="asked", rung="owner", options=options, flips_at=210.0, unit="toman")["point"]
        self.assertEqual((point["status"], point["options"], point["flips_at"], point["closed"]), ("asked", options, 210.0, None))
        self.assertIsNotNone(self.call("point_update", run_id=run, point_id=first, status="answered", answer="above 210")["point"]["closed"])
        counts = dict(raised=1, settled=0, assumed=0, listed=0, for_owner=0, answered=1)
        self.assertEqual(self.call("points", run_id=run, status="answered")["counts"], counts)
        self.assertEqual(json.loads((self.path.parent / "runs" / f"{run}.json").read_text(encoding="utf-8"))["points"], counts)
        with self.assertRaisesRegex(ValueError, "unknown point"):
            self.call("point_update", run_id=other, point_id=first, status="assumed")
        with self.assertRaisesRegex(ValueError, "kind must be one of"):
            self.call("point", run_id=run, kind="question", text="x", needs=[], source="open")
        with self.assertRaisesRegex(ValueError, "cannot be changed"):
            self.call("point_update", run_id=run, point_id=first, text="another text")

    def test_a_run_holds_at_most_forty_points(self):
        run, _, _ = self.run_with_need()
        for i in range(40):
            self.call("point", run_id=run, kind="fact", text=f"Fact number {i} about the lease", needs=[], source="estimate")
        with self.assertRaisesRegex(ValueError, "at most 40 points"):
            self.call("point", run_id=run, kind="fact", text="One more fact", needs=[], source="estimate")


    def test_only_a_revision_of_a_run_that_finished_once_skips_the_stop_rule(self):
        run, _, _ = self.run_with_need()                                       # a decisive need is open: the stop rule refuses
        self.assertFalse(self.call("finish", run_id=run, lessons=["x"])["finished"])
        with self.assertRaisesRegex(ValueError, "only a run that has finished can be finished by a revision"):
            self.call("finish", run_id=run, lessons=["x"], revision=True)
        db = board.connect(self.path)
        db.execute("UPDATE runs SET closing_note='saturated' WHERE id=?", (run,))
        db.commit()
        db.close()
        self.assertFalse(self.call("finish", run_id=run, lessons=["x"])["finished"])          # without the word, the rule stands
        self.assertEqual(self.call("finish", run_id=run, lessons=["x"], revision=True), dict(finished=True, stop_reason="saturated"))
        db = board.connect(self.path)
        self.assertEqual(tuple(db.execute("SELECT status, closing_note FROM runs WHERE id=?", (run,)).fetchone()), ("finished", "saturated"))
        db.close()

if __name__ == "__main__":
    unittest.main()


class BoardServerTests(unittest.TestCase):
    def test_the_chair_cannot_finish_an_open_run_as_a_revision(self):
        from council import board_mcp, mcp_server
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/b.sqlite3"}):
            run = board.handle("start", dict(question="q", resolution="r", tier="quick"))["run_id"]
            board.handle("add_need", dict(run_id=run, title="t", question="q", serves="s", changes_if="c", decisive=True, value=0.9,
                                          uncertainty=0.9))
            db = board.connect()
            db.execute("UPDATE runs SET closing_note='saturated' WHERE id=?", (run,))
            db.commit()
            db.close()
            reply = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "board_finish", "arguments": dict(run_id=run, lessons=["x"], revision=True)}},
                tools=board_mcp.TOOLS, required=board_mcp.REQUIRED)["result"]
            self.assertFalse(json.loads(reply["content"][0]["text"])["finished"])
            db = board.connect()
            need = db.execute("SELECT id FROM needs WHERE run=?", (run,)).fetchone()[0]
            db.execute("UPDATE needs SET reworks=1 WHERE id=?", (need,))           # a quick run allows one
            db.commit()
            db.close()
            reply = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                "name": "board_rework", "arguments": dict(run_id=run, need_id=need, reason="again", owner_answer=True)}},
                tools=board_mcp.TOOLS, required=board_mcp.REQUIRED)["result"]
            self.assertFalse(json.loads(reply["content"][0]["text"])["reopened"])
            other = board.handle("add_need", dict(run_id=run, title="u", question="q", serves="s", changes_if="c", decisive=False,
                                                  value=0.5, uncertainty=0.5))["need_id"]
            board.handle("evidence", dict(run_id=run, need_id=other, claim="c", url="owner://answer-1-1.md", origin="owner", rung=2,
                                          reliability="B", credibility="2", opened=True))
            board.handle("plan_routes", dict(run_id=run, need_id=need, expectation="e",
                                             routes=[dict(level=1, signature="a.example.org", description="d"),
                                                     dict(level=2, signature="b.example.org", description="d"),
                                                     dict(level=4, signature="method:practitioners", description="d")]))
            close = dict(run_id=run, need_id=need, status="answered", owner="analyst-a", answer="a", confidence="low",
                         timeout=dict.fromkeys(board.TIMEOUT_FIELDS, "x"), owner_answer=True)
            reply = mcp_server.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                       "params": {"name": "board_close", "arguments": close}},
                                      tools=board_mcp.TOOLS, required=board_mcp.REQUIRED)["result"]
            self.assertFalse(json.loads(reply["content"][0]["text"])["closed"])           # the chair cannot count the owner's rows
            self.assertNotIn("No opened or computed", str(board.handle("close", close).get("rejected")))
            with mock.patch.object(board, "handle") as handle:       # no internal word passes; the analyst's name does
                board_mcp._tool("add_need")(dict(op="x", run_id=run, owner="analyst-a", owner_file=True, owner_answer=True, revision=True))
            handle.assert_called_once_with("add_need", dict(run_id=run, owner="analyst-a"))

    def test_tools_listed_and_rules_returned_through_mcp(self):
        from council import board_mcp, mcp_server
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/b.sqlite3"}):
            listed = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                                       tools=board_mcp.TOOLS, required=board_mcp.REQUIRED, server="council-board")
            names = {t["name"] for t in listed["result"]["tools"]}
            self.assertEqual(names, set(board_mcp.SPECS) | {"engine_start", "engine_wait", "engine_resume", "engine_jobs", "engine_answer", "owner_cards"})
            with self.assertRaises(ValueError):
                board_mcp.engine_resume({"run_id": "run-doesnotexist"})
            with self.assertRaises(ValueError):
                board_mcp.engine_start({"question": "hi"})
            with self.assertRaises(ValueError):
                board_mcp.engine_wait({"job_id": "../../etc"})
            runs = Path(tmp) / "runs"
            runs.mkdir(exist_ok=True)
            (runs / "job-abc123.engine.json").write_text(json.dumps({"phase": "researching", "round": 2}))
            waited = board_mcp.engine_wait({"job_id": "job-abc123", "seconds": 1})
            self.assertEqual((waited["phase"], waited["round"]), ("researching", 2))
            call = lambda name, args: mcp_server.handle(
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": args}},
                tools=board_mcp.TOOLS, required=board_mcp.REQUIRED)["result"]
            started = json.loads(call("board_start", dict(question="q", resolution="r", tier="quick"))["content"][0]["text"])
            self.assertTrue(started["run_id"].startswith("run-"))
            bad = call("board_add_need", dict(run_id=started["run_id"], title="t"))
            self.assertTrue(bad["isError"])
            self.assertIn("Expected", bad["content"][0]["text"])


class DeskToolTests(unittest.TestCase):
    def test_cards_are_checked_and_an_answer_goes_where_the_run_is(self):
        from council import board_mcp, engine
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/board/b.sqlite3"}):
            two = [dict(label="keep (assumed)", leads_to="stay"), dict(label="exit", leads_to="leave")]
            card = dict(text="Do you want to keep the shop at all?", options=two)
            shown = board_mcp.owner_cards({"cards": [card, dict(card, text="Is subletting allowed to you?")]})
            self.assertEqual(shown["cards"], 2)
            self.assertIn("1. Do you want to keep the shop at all?\n   a) keep (assumed): stay\n   b) exit: leave", shown["show"])
            with self.assertRaisesRegex(ValueError, "at most 3 cards"):
                board_mcp.owner_cards({"cards": [card] * 4})
            with self.assertRaisesRegex(ValueError, "card 2: the answers lead to the same advice"):
                board_mcp.owner_cards({"cards": [card, dict(card, options=[two[0], dict(label="later", leads_to="stay")])]})
            with self.assertRaisesRegex(ValueError, "asked not to be questioned"):
                board_mcp.owner_cards({"cards": [card], "questions": "never"})
            self.assertEqual(board_mcp.owner_cards({"cards": [card] * 5, "questions": "more"})["cards"], 5)
            with self.assertRaisesRegex(ValueError, "questions must be never, vital or more"):
                board_mcp.engine_start({"question": "Stay or leave the shop?", "questions": "often"})
            run = board.handle("start", dict(question="Stay or leave the shop?", resolution="r", tier="quick"))["run_id"]
            point = board.handle("point", dict(run_id=run, kind="goal", text=card["text"], needs=[], source="open", status="asked", rung="owner",
                                               options=two))["point_id"]
            runs = Path(tmp) / "board" / "runs"
            runs.mkdir(parents=True, exist_ok=True)
            # A stopped job keeps its cards, and engine_wait answers at once for it.
            (runs / "job-abc123.engine.json").write_text(json.dumps({"phase": "stopped", "run_id": run, "cards": [dict(id=point, text=card["text"], options=two)]}))
            waited = board_mcp.engine_wait({"job_id": "job-abc123", "seconds": 1})
            self.assertEqual(([c["id"] for c in waited["cards"]], waited["points"]["for_owner"]), ([point], 1))
            with mock.patch("subprocess.Popen") as popen:
                unfinished = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=point, choice=2)]})
                self.assertEqual((unfinished["answered"], popen.called), ([point], False))
                self.assertIn("engine_resume", unfinished["next"])
                with mock.patch.object(engine, "alive", return_value=True):
                    told = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=point, choice=1)]})["next"]
                    self.assertIn("once more before it concludes", told)
                    self.assertIn("engine_wait says when the job is done", told)
                db = board.connect()
                db.execute("UPDATE runs SET status='finished', closing_note='saturated' WHERE id=?", (run,))
                db.commit()
                db.close()
                revised = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=point, text="Keep it until March.")]})
                self.assertTrue(revised["job_id"].startswith("job-"))
                self.assertEqual(popen.call_args.args[0][3:7], ["council.engine", "--revise", run, "--minutes"])
                refused = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=999, text="x")]})
                self.assertEqual((refused["answered"], popen.call_count), ([], 1))

    def test_a_cut_off_revision_is_restarted_once_and_not_resumed(self):
        from council import board_mcp
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/board/b.sqlite3"}):
            run = board.handle("start", dict(question="Stay or leave the shop?", resolution="r", tier="quick"))["run_id"]
            point = board.handle("point", dict(run_id=run, kind="goal", text="Keep it?", needs=[], source="open", status="asked",
                                               rung="owner", options=[dict(label="a", leads_to="x"), dict(label="b", leads_to="y")]))["point_id"]
            db = board.connect()
            db.execute("UPDATE runs SET status='open', closing_note='saturated' WHERE id=?", (run,))
            db.commit()
            db.close()
            with self.assertRaisesRegex(ValueError, "engine_answer"):
                board_mcp.engine_resume({"run_id": run})
            for bad in ("12", ["12"], [{"point_id": "twelve"}], [{"choice": 1}], [{"point_id": True}]):
                with self.assertRaisesRegex(ValueError, "answers must be a list"):
                    board_mcp.engine_answer({"run_id": run, "answers": bad})
            runs = Path(tmp) / "board" / "runs"
            runs.mkdir(parents=True, exist_ok=True)
            (runs / "job-cut.engine.json").write_text(json.dumps({"phase": "revising", "run_id": run, "revision": True}))
            self.assertIn("engine_answer", board_mcp.engine_jobs({})["note"])
            with mock.patch("subprocess.Popen") as popen, mock.patch("council.engine.working", return_value=True):   # a child that is alive
                popen.return_value.pid = os.getpid()
                first = board_mcp.engine_answer({"run_id": run, "answers": []})
                self.assertIn("job_id", first)
                second = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=str(point), choice=1)]})
                self.assertEqual((second["answered"], "job_id" in second, popen.call_count), ([point], False, 1))
            state = json.loads((Path(tmp) / "board" / "runs" / f"{first['job_id']}.engine.json").read_text())
            self.assertTrue(state["revision"])          # a revision that dies at once is not resumed as research

    def test_a_revision_starts_only_when_an_answer_waits_for_it(self):
        from council import board_mcp
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/board/b.sqlite3"}):
            run = board.handle("start", dict(question="Stay or leave the shop?", resolution="r", tier="quick"))["run_id"]
            db = board.connect()
            db.execute("UPDATE runs SET status='finished', closing_note='saturated' WHERE id=?", (run,))
            db.commit()
            db.close()
            runs, inbox = Path(tmp) / "board" / "runs", Path(tmp) / "inbox" / run
            runs.mkdir(parents=True, exist_ok=True)
            inbox.mkdir(parents=True)
            (inbox / "answer-1-1.md").write_text("yes")
            (runs / f"memory-{run}.json").write_text(json.dumps({"inbox_seen": ["answer-1-1.md"], "answers_applied": ["answer-1-1.md"]}))
            (runs / "job-old.engine.json").write_text(json.dumps({"phase": "done", "run_id": run, "revision": True}))
            with mock.patch("subprocess.Popen") as popen:
                popen.return_value.pid = os.getpid()
                idle = board_mcp.engine_answer({"run_id": run, "answers": []})
                self.assertEqual(("job_id" in idle, popen.called), (False, False))
                self.assertIn("already in the answer", idle["next"])
                (inbox / "answer-1-2.md").write_text("no")             # arrived while a revision ran
                self.assertIn("job_id", board_mcp.engine_answer({"run_id": run, "answers": []}))

    def test_a_child_that_died_at_once_does_not_hold_the_run(self):
        import subprocess, sys, time
        from council import board_mcp
        real, children = subprocess.Popen, []

        def dies(*args, **kwargs):
            children.append(real([sys.executable, "-c", "pass"], stdout=subprocess.PIPE))
            return children[-1]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/board/b.sqlite3"}):
            run = board.handle("start", dict(question="Stay or leave the shop?", resolution="r", tier="quick"))["run_id"]
            with mock.patch("subprocess.Popen", dies):
                board_mcp.engine_resume({"run_id": run})
                children[0].stdout.read()                              # the end of its output: it has exited, nobody reaped it
                time.sleep(0.5)
                self.assertIn("job_id", board_mcp.engine_resume({"run_id": run}))
            for child in children:
                child.stdout.close()
                child.wait()


class LensTests(unittest.TestCase):
    setUp, tearDown, call, plan = BoardTests.setUp, BoardTests.tearDown, BoardTests.call, BoardTests.plan

    def test_lens_closes_only_after_its_needs(self):
        run = self.call("start", question="q", resolution="r", tier="deep")["run_id"]
        lens = self.call("add_need", run_id=run, kind="lens", title="Positioning lens", question="Who holds what?",
                         serves="direction", changes_if="crowded longs", decisive=True, value=0.9, uncertainty=0.7)["need_id"]
        base = dict(run_id=run, need_id=lens, status="answered", owner="lead", answer="Longs light",
                    confidence="moderate", timeout=TIMEOUT)
        self.assertIn("at least one need", " ".join(self.call("close", **base)["rejected"]))
        child = self.call("add_need", run_id=run, parent=lens, title="COT", question="q", serves="s", changes_if="c",
                          decisive=False, value=0.5, uncertainty=0.5)["need_id"]
        self.assertIn("Close the needs under this lens first", " ".join(self.call("close", **base)["rejected"]))
        self.plan(run, child, levels=(1,))
        self.call("evidence", run_id=run, need_id=child, claim="c", url="https://www.cftc.gov/x", origin="CFTC",
                  reliability="A", credibility="1", rung=1, opened=True)
        self.call("close", run_id=run, need_id=child, status="answered", owner="a", answer="x", confidence="high",
                  timeout=TIMEOUT)
        closed = self.call("close", **base)
        self.assertTrue(closed["closed"])
        self.assertEqual(closed["status"], "answered")     # a lens verdict needs no second opinion


class MetricsTests(unittest.TestCase):
    def test_metrics_read_the_board(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_metrics", Path(__file__).resolve().parents[1] / "tools/eval/board_metrics.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"COUNCIL_BOARD_DB": tmp + "/b.sqlite3"}):
            run = board.handle("start", dict(question="q", resolution="r", tier="deep"))["run_id"]
            need = board.handle("add_need", dict(run_id=run, title="t", question="q", serves="s", changes_if="c",
                                                 decisive=True, value=0.9, uncertainty=0.9))["need_id"]
            board.handle("attempt", dict(run_id=run, need_id=need, level=1, url="https://x.example.com/a", outcome="blocked"))
            board.handle("evidence", dict(run_id=run, need_id=need, claim="c", origin="o", reliability="A",
                                          credibility="1", rung=1, opened=True))
            out = module.metrics(run)
            self.assertEqual(out["attempts_by_outcome"], {"blocked": 1})
            self.assertEqual(out["decisive_primary_share"], 1.0)
            self.assertFalse(out["state"]["can_stop"])
        bench = json.loads((Path(__file__).resolve().parents[1] / "tools/eval/benchmarks.json").read_text())
        self.assertEqual({c["id"] for c in bench["cases"]}, {"gold", "kidney", "lease", "bakery", "war", "architecture"})


class MigrationTests(unittest.TestCase):
    def test_old_board_files_gain_new_columns(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.sqlite3"
            old = sqlite3.connect(path)
            old.execute("CREATE TABLE passes (id INTEGER PRIMARY KEY, run TEXT, kind TEXT, scope TEXT, operator TEXT, "
                        "added INTEGER, decisive_added INTEGER, at TEXT)")
            old.execute("CREATE TABLE attempts (id INTEGER PRIMARY KEY, run TEXT, need TEXT, level INTEGER, signature TEXT, "
                        "url TEXT, host TEXT, outcome TEXT, expected_match INTEGER, note TEXT, at TEXT)")
            old.commit()
            old.close()
            db = board.connect(path)
            self.assertIn("considered", {r[1] for r in db.execute("PRAGMA table_info(passes)")})
            self.assertIn("violation", {r[1] for r in db.execute("PRAGMA table_info(attempts)")})
            db.close()


class AdviceTests(unittest.TestCase):
    setUp, tearDown, call, plan = BoardTests.setUp, BoardTests.tearDown, BoardTests.call, BoardTests.plan
    run_with_need = BoardTests.run_with_need

    def test_blocked_url_suggests_archive_and_feed(self):
        run, need, _ = self.run_with_need()
        out = self.call("attempt", run_id=run, need_id=need, level=1, url="https://www.iaea.org/press", outcome="blocked")
        self.assertTrue(any("web.archive.org/web/2026/https://www.iaea.org/press" in a for a in out["advice"]))


class StructuredVerdictTests(unittest.TestCase):
    setUp, tearDown, call, plan = BoardTests.setUp, BoardTests.tearDown, BoardTests.call, BoardTests.plan
    run_with_need = BoardTests.run_with_need

    def two_verdicts(self, a, b):
        run, need, _ = self.run_with_need(tier="deep")
        self.plan(run, need)
        self.call("evidence", run_id=run, need_id=need, claim="c", url="https://www.cftc.gov/x", origin="CFTC",
                  reliability="A", credibility="1", rung=1, opened=True)
        base = dict(run_id=run, need_id=need, status="answered", confidence="moderate", timeout=TIMEOUT)
        self.call("close", owner="a", answer="first", verdict="blockade grinds on", **a, **base)
        return self.call("close", owner="b", answer="second", verdict="grinding blockade is the modal path", **b, **base)

    def test_rewording_is_not_a_contradiction(self):
        out = self.two_verdicts(dict(direction=-1, probability=[0.15, 0.25]), dict(direction=-1, probability=[0.2, 0.3]))
        self.assertIsNone(out["contradiction"])

    def test_non_overlapping_bands_and_figures_are(self):
        out = self.two_verdicts(dict(probability=[0.1, 0.2]), dict(probability=[0.4, 0.5]))
        self.assertIn("probability", out["contradiction"])
        out = self.two_verdicts(dict(key_figure=9.0), dict(key_figure=14.0))
        self.assertIn("key figure", out["contradiction"])
        with self.assertRaises(ValueError):
            self.two_verdicts(dict(probability=[0.5, 0.2]), dict())

    def test_unstructured_decisive_verdict_is_flagged(self):
        run, need, _ = self.run_with_need(tier="quick")      # one analyst per need
        self.plan(run, need)
        self.call("evidence", run_id=run, need_id=need, claim="c", url="https://www.cftc.gov/x", origin="CFTC",
                  reliability="A", credibility="1", rung=1, opened=True)
        self.call("close", run_id=run, need_id=need, status="answered", owner="a", answer="x", confidence="high",
                  timeout=TIMEOUT, leads=[{"text": "low value lead", "value": 0.1}, {"text": "high value lead", "value": 0.9}])
        issues = self.call("review", run_id=run)["findings"][0]["issues"]
        self.assertTrue(any("not structured" in i for i in issues))
        leads = self.call("status", run_id=run)["unused_leads"]
        self.assertEqual(leads[0]["text"], "high value lead")


class ForecastAndLibraryTests(unittest.TestCase):
    setUp, tearDown, call = BoardTests.setUp, BoardTests.tearDown, BoardTests.call

    def test_forecast_log_scoring_and_calibration(self):
        run = self.call("start", question="q", resolution="r", tier="quick")["run_id"]
        with self.assertRaises(ValueError):
            self.call("forecast", run_id=run, event="e", probability=1.5, due="2027-03-31", criteria="c")
        past = self.call("forecast", run_id=run, event="strike by March", probability=0.27, due="2020-01-01",
                         criteria="acknowledged strike")["forecast_id"]
        self.assertEqual(self.call("calibration")["due_for_scoring"][0]["id"], past)
        self.assertEqual(self.call("start", question="q2", resolution="r", tier="quick")["forecasts_due"][0]["id"], past)
        scored = self.call("score_forecast", forecast_id=past, outcome=False)
        self.assertAlmostEqual(scored["brier"], 0.0729)
        cal = self.call("calibration")
        self.assertEqual(cal["scored"], 1)
        self.assertEqual(cal["due_for_scoring"], [])

    def test_lens_library_and_analyses(self):
        run = self.call("start", question="q", resolution="r", tier="quick")["run_id"]
        self.call("lens_library", field="Geopolitics", save=["Actors", "Force posture"])
        self.call("lens_library", field="geopolitics", save=["Force posture"])
        self.assertEqual(self.call("lens_library", field="geopolitics")["lenses"][0], "Force posture")
        with self.assertRaises(ValueError):
            self.call("analysis", run_id=run, kind="poem", title="t", body="x")
        self.assertTrue(self.call("analysis", run_id=run, kind="actor_desk", title="China", body={"wants": "oil"})["saved"])


class SettleTests(unittest.TestCase):
    setUp, tearDown, call, plan = BoardTests.setUp, BoardTests.tearDown, BoardTests.call, BoardTests.plan
    run_with_need = BoardTests.run_with_need

    def test_unreached_second_opinion_keeps_the_answer(self):
        run, need, _ = self.run_with_need(tier="deep")
        self.plan(run, need)
        self.call("evidence", run_id=run, need_id=need, claim="c", url="https://www.cftc.gov/x", origin="CFTC",
                  reliability="A", credibility="1", rung=1, opened=True)
        self.call("close", run_id=run, need_id=need, status="answered", owner="a", answer="Longs light",
                  direction=1, confidence="high", timeout=TIMEOUT)
        with self.assertRaises(ValueError):
            self.call("settle", run_id=run, need_id="nope")
        self.assertTrue(self.call("settle", run_id=run, need_id=need)["settled"])
        db = board.connect(self.path)
        row = db.execute("SELECT status, confidence, answer FROM needs WHERE id=?", (need,)).fetchone()
        db.close()
        self.assertEqual((row["status"], row["confidence"]), ("answered", "moderate"))
        self.assertIn("single analyst", row["answer"])


class SecondOpinionTests(unittest.TestCase):
    setUp, tearDown, call, plan = BoardTests.setUp, BoardTests.tearDown, BoardTests.call, BoardTests.plan
    run_with_need = BoardTests.run_with_need
    GAP = dict(why="w", decision_impact="d", would_close="c")

    def closed(self, run, need, owner, status, confidence):
        extra = dict(gap=self.GAP) if status == "gap" else {}
        return self.call("close", run_id=run, need_id=need, status=status, owner=owner, answer=f"{owner} says {status}", direction=1,
                         confidence=confidence, timeout=TIMEOUT, **extra)

    def prepared(self):
        run, need, _ = self.run_with_need()
        self.plan(run, need)
        self.call("evidence", run_id=run, need_id=need, claim="c", url="https://www.cftc.gov/x", origin="CFTC", reliability="A",
                  credibility="1", rung=1, opened=True)
        for level in (1, 2, 3, 5):
            self.call("attempt", run_id=run, need_id=need, level=level, signature=f"method:{level}", outcome="partial")
        return run, need

    def row(self, need):
        db = board.connect(self.path)
        self.addCleanup(db.close)
        return tuple(db.execute("SELECT status, answer, confidence, gap FROM needs WHERE id=?", (need,)).fetchone())

    def test_a_second_analyst_never_replaces_a_good_first_answer(self):
        run, need = self.prepared()
        self.assertEqual(self.closed(run, need, "a", "answered", "high")["status"], "second_opinion")   # standard tier too
        self.assertTrue(self.closed(run, need, "b", "gap", "low")["closed"])
        self.assertEqual(self.row(need), ("answered", "a says answered", "low", None))

    def test_the_second_analyst_gets_pages_of_its_own(self):
        run, need = self.prepared()
        budget = lambda: board.connect(self.path).execute("SELECT budget FROM needs WHERE id=?", (need,)).fetchone()[0]
        before = budget()
        self.assertEqual(self.closed(run, need, "a", "answered", "high")["status"], "second_opinion")
        self.assertEqual(budget(), before + max(4, before // 2))
        self.assertTrue(self.closed(run, need, "b", "answered", "high")["closed"])
        self.assertEqual(budget(), before + max(4, before // 2))                  # once, when the question is handed over

    def test_a_second_analyst_can_fill_a_gap(self):
        run, need = self.prepared()
        self.assertEqual(self.closed(run, need, "a", "gap", "low")["status"], "second_opinion")
        self.assertEqual(self.closed(run, need, "b", "answered", "moderate")["status"], "answered")
        self.assertEqual(self.row(need), ("answered", "b says answered", "moderate", None))

    def test_an_unreached_second_look_leaves_a_gap_a_gap(self):
        run, need = self.prepared()
        self.closed(run, need, "a", "gap", "low")
        self.call("settle", run_id=run, need_id=need)
        self.assertEqual(self.row(need)[0], "gap")


class CountingTests(unittest.TestCase):
    setUp, tearDown, call = BoardTests.setUp, BoardTests.tearDown, BoardTests.call
    run_with_need = BoardTests.run_with_need

    def test_searches_do_not_use_up_the_pages_but_are_limited(self):
        run, need, budget = self.run_with_need()
        for i in range(budget):
            self.call("attempt", run_id=run, need_id=need, level=2, signature=f"search:query {i}", outcome="success")
        self.assertEqual(self.call("status", run_id=run)["attempts_used"], 0)
        self.assertTrue(self.call("check_route", run_id=run, need_id=need, level=1, url="https://a.example.org/x")["allowed"])
        self.assertFalse(self.call("check_route", run_id=run, need_id=need, level=2, signature="search:one more")["allowed"])

    def test_lenses_do_not_use_up_the_question_limit(self):
        run = self.call("start", question="q", resolution="r", tier="quick")["run_id"]
        add = lambda kind, i: self.call("add_need", run_id=run, kind=kind, title=f"{kind} {i}", question="q", serves="s",
                                        changes_if="c", decisive=False, value=0.5, uncertainty=0.5)
        for i in range(4):
            add("lens", i)
        for i in range(board.TIERS["quick"]["needs"]):
            add("need", i)
        with self.assertRaises(ValueError):
            add("need", 99)


class ExtendTests(unittest.TestCase):
    setUp, tearDown, call = BoardTests.setUp, BoardTests.tearDown, BoardTests.call

    def test_deadline_extension_reopens_the_run(self):
        run = self.call("start", question="q", resolution="r", tier="quick")["run_id"]
        db = board.connect(self.path)
        db.execute("UPDATE runs SET deadline='2000-01-01T00:00:00+00:00', status='finished' WHERE id=?", (run,))
        db.commit()
        db.close()
        self.assertTrue(self.call("status", run_id=run)["out_of_time"])
        self.call("extend", run_id=run, minutes=30)
        self.assertFalse(self.call("status", run_id=run)["out_of_time"])
        with self.assertRaises(ValueError):
            self.call("extend", run_id=run, minutes=0)


class ExtensionCapTests(unittest.TestCase):
    setUp, tearDown, call = BoardTests.setUp, BoardTests.tearDown, BoardTests.call

    def test_total_extension_is_capped_and_calls_persist(self):
        run = self.call("start", question="q", resolution="r", tier="quick")["run_id"]
        self.call("extend", run_id=run, minutes=700)
        with self.assertRaises(ValueError):
            self.call("extend", run_id=run, minutes=30)
        self.call("record_calls", run_id=run, calls=120)
        self.call("record_calls", run_id=run, calls=90)          # never goes backwards
        db = board.connect(self.path)
        self.assertEqual(db.execute("SELECT model_calls FROM runs WHERE id=?", (run,)).fetchone()[0], 120)
        db.close()
