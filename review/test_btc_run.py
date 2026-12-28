"""What the bitcoin run of 2026-12-26 got wrong: no trade count, refused settings, a stale step, a zombie taken for a live engine."""
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from council import board_mcp, calc, engine, market_desk, web_mcp


def hours(closes, wick=0.0):
    out, last = [], closes[0]
    for i, c in enumerate(closes):
        out.append((f"h{i:05d}", last, max(last, c) * (1 + wick), min(last, c) * (1 - wick), c, 1.0))
        last = c
    return out


def walk(n, seed=4, drift=0.0):
    rng, out = random.Random(seed), [100.0]
    while len(out) < n:
        out.append(out[-1] * math.exp(rng.gauss(drift, 0.005)))
    return out


class TradeCountTests(unittest.TestCase):
    def count(self, bars, **more):
        return market_desk.count_trades(bars, **{**dict(side="long", stop_pct=1.5, target_pct=3.0, hours=48, cost_pct=0.0), **more})

    def test_a_market_without_an_edge_gives_the_break_even_rate(self):
        found = self.count(hours(walk(9000), 0.001), hours=240)
        settled = found["base"]["target_first"] / (found["base"]["target_first"] + found["base"]["stop_first"])
        self.assertAlmostEqual(settled, 1 / 3, delta=0.07)
        self.assertAlmostEqual(sum(found["base"][k] for k in ("target_first", "stop_first", "neither")), 1, places=3)

    def test_direction_counts(self):
        up = hours(walk(4000, drift=0.002), 0.001)
        self.assertGreater(self.count(up)["base"]["target_first"], self.count(up, side="short")["base"]["target_first"] + 0.3)

    def test_both_touched_in_one_bar_is_a_loss(self):
        wide = hours([100.0] * 400, 0.05)
        found = self.count(wide)["base"]
        self.assertEqual((found["target_first"], found["stop_first"]), (0.0, 1.0))

    def test_condition_counts_separate_episodes_and_says_when_too_few(self):
        bars = hours(walk(9000), 0.001)
        found = self.count(bars, condition=dict(above_sma=200))["condition"]
        self.assertLess(found["episodes"], 9000 / 2)
        self.assertGreaterEqual(found["episodes"], 30)
        self.assertLess(found["target_first_low"], found["target_first"])
        few = self.count(bars, condition=dict(rsi_below=12))["condition"]
        self.assertLess(few["episodes"], 30)
        self.assertIn("too small", few["verdict"])

    def test_the_condition_never_sees_the_future(self):
        bars = hours(walk(3000), 0.001)
        for key, value in dict(above_sma=50, rsi_below=40, return_above_pct=1.0, above_high=24, below_low=24).items():
            full, cut = (market_desk.condition_states(b, {key: value}) for b in (bars, bars[:2000]))
            self.assertEqual(full[:2000], cut, key)
            self.assertTrue(any(full), key)

    def test_costs_lower_the_result(self):
        bars = hours(walk(3000), 0.001)
        self.assertLess(self.count(bars, cost_pct=0.2)["base"]["mean_result_r"], self.count(bars)["base"]["mean_result_r"])

    def test_bad_requests(self):
        bars = hours(walk(600))
        for bad in (dict(side="up"), dict(stop_pct=0), dict(hours=0), dict(hours=900), dict(condition=dict(moon=1)), dict(cost_pct=-1),
                    dict(condition=dict(above_sma=50, rsi_below=30)), dict(condition=dict(above_sma=0)), dict(stop_pct=float("nan"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.count(bars, **bad)

    def test_history_is_read_in_pages_without_the_open_bar(self):
        now = 1_798_000_000 // 3600 * 3600
        asked = []

        def get(url):
            asked.append(url)
            after = int(url.split("after=")[1].split("&")[0]) // 1000
            rows = [[str((after - 3600 * k) * 1000), "10", "11", "9", "10", "1", "1", "1", "0" if after - 3600 * k >= now else "1"] for k in range(1, 301)]
            return json.dumps(dict(data=rows))
        with mock.patch.object(market_desk, "_get", side_effect=get):
            bars, source = market_desk.hour_history("BTCUSDT", days=60, now=now + 600)
        self.assertIn("instId=BTC-USDT-SWAP", asked[0])
        self.assertIn("okx", source)
        self.assertEqual(len({b[0] for b in bars}), len(bars))
        self.assertEqual(bars, sorted(bars))
        self.assertGreaterEqual(len(bars), 60 * 24 - 1)
        self.assertLess(bars[-1][0], time.strftime("%Y-%m-%dT%H:%M", time.gmtime(now)))

    def test_served_as_a_tool(self):
        with mock.patch.object(market_desk, "hour_history", return_value=(hours(walk(3000), 0.001), "https://www.okx.com/x")):
            out = web_mcp.TOOLS["trade_test"][0](dict(op="trade_test", symbol="BTCUSDT", side="long", stop_pct=1.5, target_pct=3, hours=48))
        self.assertEqual(out["source"], "https://www.okx.com/x")
        self.assertIn("base", out)


class SettingTests(unittest.TestCase):
    ROWS = [dict(claim="The price is 49,600 dollars")]

    def run_it(self, formula, *inputs):
        return calc.compute(dict(formula=formula, inputs=[dict(name=n, value=v, **{"from": s}) for n, v, s in inputs]), self.ROWS, "Is there a trade?")

    def test_a_setting_of_the_method_is_no_claim_about_the_case(self):
        out = self.run_it("price / bars * hours", ("price", 49600, "row 1"), ("bars", 15, "setting"), ("hours", 4, "question"))
        self.assertAlmostEqual(out["value"], 49600 / 15 * 4)
        self.assertIn("bars 15 (setting)", out["assumed"])

    def test_a_constant_of_mathematics_needs_no_range(self):
        for source in ("setting", "assumption", "question"):
            self.assertAlmostEqual(self.run_it("price * z", ("price", 49600, "row 1"), ("z", 2.576, source))["value"], 49600 * 2.576)
        with self.assertRaises(ValueError):
            self.run_it("price * months", ("price", 49600, "row 1"), ("months", 6, "assumption"))

    def test_basis_points_are_a_unit(self):
        self.assertAlmostEqual(self.run_it("12 / 10000 * price", ("price", 49600, "row 1"))["value"], 59.52)
        for number in ("0.5", "5000"):
            with self.assertRaises(ValueError):
                self.run_it(f"{number} * price", ("price", 49600, "row 1"))
        with self.assertRaises(ValueError):          # an amount of money, not a unit
            self.run_it("price / budget", ("price", 49600, "row 1"), ("budget", 10000, "question"))

    def test_a_figure_of_the_case_is_still_refused(self):
        for value, source in ((49700, "question"), (0.37, "setting"), (49700, "setting"), (0.37, "question")):
            with self.assertRaises(ValueError):
                self.run_it("price * x", ("price", 49600, "row 1"), ("x", value, source))
        with self.assertRaises(ValueError):
            self.run_it("a * b", ("a", 15, "setting"), ("b", 4, "setting"))


class EngineStateTests(unittest.TestCase):
    def test_a_dead_engine_that_nobody_reaped_is_not_alive(self):
        child = subprocess.Popen([sys.executable, "-c", "pass"])
        try:
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "run-1.lock").write_text(str(child.pid))
                for _ in range(100):
                    if subprocess.run(["ps", "-o", "stat=", "-p", str(child.pid)], capture_output=True, text=True).stdout.strip().startswith("Z"):
                        break
                    time.sleep(0.05)
                self.assertFalse(engine.alive(d, "run-1"))
                (Path(d) / "run-1.lock").write_text(str(os.getpid()))
                self.assertTrue(engine.alive(d, "run-1"))
        finally:
            child.wait()

    def test_a_new_phase_clears_the_step_of_the_last_one(self):
        self.assertEqual(engine.moved(dict(phase="researching", round=1)), dict(phase="researching", round=1, step=None))
        self.assertEqual(engine.moved(dict(phase="done", step="x")), dict(phase="done", step="x"))
        self.assertEqual(engine.moved(dict(needs=3)), dict(needs=3))

    def test_a_second_engine_needs_the_word_of_the_owner(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, COUNCIL_BOARD_DB=str(Path(d) / "board.sqlite3")), \
                mock.patch.object(board_mcp, "_start", return_value="job-0000000000") as start:
            (Path(d) / "runs").mkdir()
            (Path(d) / "runs" / "run-1.lock").write_text(str(os.getpid()))
            state = Path(d) / "runs" / "job-1.engine.json"
            state.write_text(json.dumps(dict(run_id="run-1", phase="stopped")))
            board_mcp.engine_start(dict(question="Is there a trade?"))          # an old lock whose number was given out again
            start.reset_mock()
            state.write_text(json.dumps(dict(run_id="run-1", phase="researching")))
            with self.assertRaisesRegex(ValueError, "run-1"):
                board_mcp.engine_start(dict(question="Is there a trade?"))
            start.assert_not_called()
            self.assertEqual(board_mcp.engine_start(dict(question="Is there a trade?", parallel=True))["job_id"], "job-0000000000")
            (Path(d) / "runs" / "run-1.lock").write_text("999999999")
            board_mcp.engine_start(dict(question="Is there a trade?"))


class OfflineTests(unittest.TestCase):
    def test_a_lost_connection_pauses_the_run_and_the_call_is_sent_again(self):
        import io
        model, sent, pauses = engine.Model(url="http://127.0.0.1:1/x"), [], []
        model.on_pause = lambda kind, seconds: pauses.append(kind)

        def answer(request, timeout):
            sent.append(1)
            if len(sent) == 1:
                raise engine.urllib.error.HTTPError(request.full_url, 503, "held", {}, io.BytesIO(b'{"error": {"type": "offline"}}'))
            return io.BytesIO(b'{"choices": [{"message": {"content": "ok"}}]}')
        with mock.patch.object(engine.urllib.request, "urlopen", answer), mock.patch.object(model, "probe", return_value=True), \
                mock.patch.object(engine.time, "sleep"):
            self.assertEqual(model.complete("m", "s", "u"), "ok")
        self.assertEqual(pauses, ["offline", "offline"])


class SeriesFileTests(unittest.TestCase):
    def test_a_page_is_named_and_one_column_is_read(self):
        with self.assertRaisesRegex(ValueError, "web page"):
            web_mcp.parse_series(b"<!DOCTYPE html><html><body>Blocked</body></html>", "text/html")
        with self.assertRaisesRegex(ValueError, "no table"):
            web_mcp.parse_series(b"service unavailable")
        self.assertEqual(web_mcp.parse_series(b"value\n10\n11\n"), (["value"], [["10"], ["11"]]))


class MeasuredTests(unittest.TestCase):
    """What the run of 2026-12-27 lacked although the downloaded year of hours held it."""
    def bars(self, step=lambda i: 1.0):
        out, price = [], 100.0
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for i in range(24 * 120):
            new = price * step(i)
            out.append(((start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M"), price, max(price, new), min(price, new), new, 10.0))
            price = new
        return out

    def test_the_usual_size_of_a_move_the_volatility_and_the_hours_volume_are_counted(self):
        flat = self.bars()
        flat[-1] = (*flat[-1][:5], 25.0)
        text = "\n".join(market_desk.move_lines(flat))
        self.assertIn("2.50 times", text)
        self.assertIn("24 hours: half of all moves were under 0.0 %", text)
        rising = "\n".join(market_desk.move_lines(self.bars(lambda i: 1.001)))
        self.assertIn("24 hours: half of all moves were under 2.4 %, four in five under 2.4 %", rising)
        self.assertIn("48 hours: half of all moves were under 4.9 %", rising)
        for days in (20, 30, 60, 90):
            self.assertIn(f"{days} days", rising)

    def test_open_interest_accounts_and_funding_are_read_newest_last(self):
        hour = 3600000
        interest = [[str(i * hour), str(1e9 + i * 1e6), "5"] for i in range(100, 0, -1)]
        ratio = [[str(i * hour), str(1 + i / 100)] for i in range(100, 0, -1)]
        funding = [dict(fundingTime=str(i * 8 * hour), fundingRate="0.0001") for i in range(90, 0, -1)]
        text = "\n".join(market_desk.crowd_lines(interest, ratio, funding))
        self.assertIn("1.10 billion dollars", text)
        self.assertIn("+2.2% in 24 hours", text)
        self.assertIn("2.00 accounts long for each account short", text)
        self.assertIn("+0.0100 %", text)
        self.assertIn("a long held for 48 hours paid 0.060 %", text)

    def test_the_trade_count_names_the_funding_that_it_leaves_out(self):
        with mock.patch.object(market_desk, "hour_history", return_value=(self.bars(lambda i: 1.001 if i % 2 else 0.999), "u")), \
                mock.patch.object(market_desk, "funding_history", return_value=[(i * 8 * 3600000, 0.0001) for i in range(90)]):
            out = market_desk.trade_test(dict(symbol="BTCUSDT", side="long", stop_pct=1, target_pct=2))
            self.assertAlmostEqual(out["funding_pct"], 0.06)
            self.assertAlmostEqual(market_desk.trade_test(dict(symbol="BTCUSDT", side="short", stop_pct=1, target_pct=2, hours=24))["funding_pct"], -0.03)
        with mock.patch.object(market_desk, "hour_history", return_value=(self.bars(lambda i: 1.001 if i % 2 else 0.999), "u")), \
                mock.patch.object(market_desk, "funding_history", side_effect=ValueError("no")):
            self.assertIsNone(market_desk.trade_test(dict(symbol="BTCUSDT", side="long", stop_pct=1, target_pct=2))["funding_pct"])

    def test_the_start_of_a_run_and_the_size_of_a_step_say_what_they_need(self):
        self.assertIn("only when the owner set a time limit", board_mcp.TOOLS["engine_start"][1])
        self.assertIn("smallest order", engine.prompts.DECISION)


if __name__ == "__main__":
    unittest.main()
