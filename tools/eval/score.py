#!/usr/bin/env python3
"""The twelve-criterion score (docs/qa/score-80-plan.md) for one run, out of 100.

    python3 tools/eval/score.py RUN_ID --case war --answer answer.md [--rerun RUN_ID_2]

Board-derived criteria are computed from the board database. The rest is judged by two model families
(tools/eval/judges.py), GPT and Claude. The headline is the mean of both; each family's own total is printed beside
it, because GPT marks the same text more generously. Three ratings are averaged per judge, because one rating of a
long report is unreliable. Coverage is checked against two checklists, one written by each family. The yes/no criteria are
reported next to the ratings. `old_ruler` is the score as it was computed until 2026-12-22 (Claude judge, first
checklist, primary sources as a share of rows). Use synthetic cases only: the answer goes to both providers.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from council import board  # noqa: E402
import board_metrics  # noqa: E402
import judges  # noqa: E402

WEIGHTS = dict(framing=6, breadth=12, access=14, depth=12, discipline=8, method=8, probability=10, insight=10,
               independence=6, honesty=4, actionability=6, reproducibility=4)
RATED = ("framing", "insight", "honesty", "actionability")
RATINGS = 3          # per judge


def board_criteria(run_id, rerun=None, path=None):
    db = board.connect(path)
    try:
        needs = db.execute("SELECT * FROM needs WHERE run=?", (run_id,)).fetchall()
        decisive = {n["id"] for n in needs if n["decisive"] and n["kind"] != "lens"}
        evidence = db.execute("SELECT * FROM evidence WHERE run=?", (run_id,)).fetchall()
        dec_ev = [e for e in evidence if e["need"] in decisive]
        # A computed series is arithmetic on a data file that may have nothing to do with the question, so it is not a second source.
        primary = [e for e in dec_ev if e["rung"] <= 3 and e["opened"] and e["reliability"] in "ABC" and not e["computed"]]
        verified = [e for e in dec_ev if e["opened"] or e["computed"]]
        origins = {n: {e["origin"] for e in primary if e["need"] == n} for n in decisive}
        owners = {n: {r[0] for r in db.execute("SELECT owner FROM verdicts WHERE need=?", (n,))} for n in decisive}
        urls, read = {}, {}
        for e in dec_ev:
            urls.setdefault((e["need"], e["by"]), set()).add(e["url"])
            if not e["computed"]:                 # a calculation on the shared measured data is not a page that an analyst read
                read.setdefault((e["need"], e["by"]), set()).add(e["url"])
        owners = {n: {o for o in names if urls.get((n, o))} for n, names in owners.items()}    # a view without evidence is no opinion

        def apart(pages):
            count = 0
            for need, names in owners.items():
                sets = [pages.get((need, o), set()) for o in names]
                count += len(sets) >= 2 and bool(sets[0]) and bool(sets[1]) and not (sets[0] & sets[1])
            return count
        # Two analysts are independent on a question when the pages they read do not overlap. `disjoint_rows` is the count
        # as it was made until 2026-12-23, when both analysts' calculations on the same measured data counted as a shared page.
        disjoint, disjoint_rows = apart(read), apart(urls)
        kinds = {r[0] for r in db.execute("SELECT DISTINCT kind FROM analyses WHERE run=?", (run_id,))}
        links = db.execute("SELECT outcome FROM links WHERE run=? AND relation='contradicts'", (run_id,)).fetchall()
        red = db.execute("SELECT body FROM analyses WHERE run=? AND kind='red_team'", (run_id,)).fetchone()
        forecast = db.execute("SELECT body FROM analyses WHERE run=? AND kind='forecast_inputs'", (run_id,)).fetchone()
        anchors = [n for n in needs if n["status"] == "answered" and re.search(
            r"base rate|market|forecast|prediction|analogue|history", n["title"], re.I)]
        lenses = {n["title"] for n in needs if n["kind"] == "lens"}
        rerun_lenses = {r[0] for r in db.execute("SELECT title FROM needs WHERE run=? AND kind='lens'", (rerun,))} if rerun else None
        rerun_forecast = db.execute("SELECT probability FROM forecasts WHERE run=?", (rerun,)).fetchone() if rerun else None
        this_forecast = db.execute("SELECT probability FROM forecasts WHERE run=?", (run_id,)).fetchone()
    finally:
        db.close()
    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0
    method = 25 * sum([
        bool(decisive) and all(len(o) >= 2 for o in owners.values()),
        all(l["outcome"] for l in links),          # every contradiction examined (vacuously true when none)
        "hypotheses" in kinds,
        bool(red) and json.loads(red["body"]).get("new_evidence", 0) > 0,
    ])
    probability = 0.0
    if forecast:
        body = json.loads(forecast["body"])
        width = body["interquartile"][1] - body["interquartile"][0]
        probability = 40 + min(len(anchors), 3) * 10 + max(0, 30 - width * 100)
        if rerun_forecast and this_forecast:
            probability = probability * 0.7 + 30 * max(0, 1 - abs(rerun_forecast[0] - this_forecast[0]) / 0.16)
    reproducibility = None
    if rerun_lenses is not None:
        union = lenses | rerun_lenses
        reproducibility = pct(len(lenses & rerun_lenses), len(union))
    # As in GRADE, certainty belongs to each question that carries the conclusion, not to the pile of citations: a share of
    # rows falls when the council reads more press beside the same documents.
    return dict(access=pct(sum(len(o) >= 2 for o in origins.values()), len(decisive)), access_rows=pct(len(primary), len(dec_ev)),
                discipline=pct(len(verified), len(dec_ev)), method=method,
                probability=round(min(probability, 100), 1),
                independence=round(0.6 * pct(disjoint, len(decisive)) + 0.4 * pct(sum(len(o) >= 2 for o in owners.values()),
                                                                                    len(decisive)), 1),
                independence_rows=round(0.6 * pct(disjoint_rows, len(decisive)) + 0.4 * pct(sum(len(o) >= 2 for o in owners.values()),
                                                                                              len(decisive)), 1),
                reproducibility=reproducibility)


def judge(family, case_prompt, answer):
    return judges.ask(family, (
        "Rate this strategy answer 0-100 on four criteria, as a demanding partner at a top strategy firm would. "
        "framing: the question is sharpened into something specific, dated and checkable. insight: non-obvious, "
        "decision-relevant findings, actor reasoning and a deception check. honesty: gaps, weak evidence and "
        "blocked sources are stated. actionability: triggers with thresholds and dates tied to the decision.\n\n"
        f"QUESTION:\n{case_prompt}\n\n{judges.data(answer)}\n\nReturn only JSON: "
        '{"framing": n, "insight": n, "honesty": n, "actionability": n, "reasons": "..."}'))


def passed(family, case_prompt, answer, dimension, criteria):
    """Share of one dimension's yes/no criteria that the answer meets; "unknown" counts as not met."""
    listing = "\n".join(f"{i}. {c['text']} (passes, for example: {c['pass_example']})" for i, c in enumerate(criteria, 1))
    reply = judges.ask(family, (
        f"Check one dimension of an answer: {dimension}. For each criterion say yes, no or unknown, judging only what the text "
        f"says. Length earns nothing.\n\nCRITERIA:\n{listing}\n\nQUESTION:\n{case_prompt}\n\n{judges.data(answer)}\n\n"
        'Return only JSON: {"verdicts": {"1": "yes", "2": "no", ...}, "failed": "one line on what is missing"}'))
    met = sum(str(reply["verdicts"].get(str(i), "")).lower() == "yes" for i in range(1, len(criteria) + 1))
    return round(100 * met / len(criteria), 1), reply.get("failed")


def asked(run_id):
    """The question the run was really given: an answer judged against another wording loses points for the difference."""
    db = board.connect()
    try:
        return db.execute("SELECT question FROM runs WHERE id=?", (run_id,)).fetchone()[0]
    finally:
        db.close()


def panel(case_id, answer, question):
    """Every judged criterion from both families, asked in parallel."""
    bench = json.loads(board_metrics.BENCH.read_text(encoding="utf-8"))
    case = next(c for c in bench["cases"] if c["id"] == case_id)
    with ThreadPoolExecutor(max_workers=12) as pool:
        ratings = {f: [pool.submit(judge, f, question, answer) for _ in range(RATINGS)] for f in judges.FAMILIES}
        cover = {(f, key): pool.submit(board_metrics.coverage, case_id, answer, f, key, question)
                 for f in judges.FAMILIES for key in ("checklist", "checklist_gpt")}
        checks = {(f, d): pool.submit(passed, f, question, answer, d, bench["criteria"][d]) for f in judges.FAMILIES for d in RATED}
        ratings = {f: [r.result() for r in runs] for f, runs in ratings.items()}
        cover, checks = ({k: v.result() for k, v in group.items()} for group in (cover, checks))
    result = {}
    for f in judges.FAMILIES:
        marks = {d: round(statistics.mean(float(r[d]) for r in ratings[f]), 1) for d in RATED}
        share = lambda key, *names: 100 * sum(len(cover[f, key][n]) for n in names) / len(case[key])
        both = ("checklist", "checklist_gpt")
        result[f] = dict(marks, breadth=round(statistics.mean(share(k, "covered", "mentioned_only") for k in both), 1),
                         depth=round(statistics.mean(share(k, "covered") for k in both), 1))
        result[f + "_detail"] = dict(
            ratings={d: [r[d] for r in ratings[f]] for d in RATED}, reasons=[r.get("reasons") for r in ratings[f]],
            coverage={k: dict(breadth=round(share(k, "covered", "mentioned_only"), 1), depth=round(share(k, "covered"), 1),
                              thin=cover[f, k]["mentioned_only"], missing=cover[f, k]["missing"]) for k in both},
            yes_no={d: checks[f, d][0] for d in RATED}, failed={d: checks[f, d][1] for d in RATED})
    return result


def combine(parts):
    """Weighted total over the criteria that were measured, rescaled to 100."""
    measured = {k: v for k, v in parts.items() if v is not None and k in WEIGHTS}
    weight = sum(WEIGHTS[k] for k in measured)
    return round(sum(WEIGHTS[k] * measured[k] for k in measured) / weight, 1) if weight else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id")
    parser.add_argument("--case", required=True)
    parser.add_argument("--answer", required=True)
    parser.add_argument("--rerun")
    args = parser.parse_args(argv)
    answer = Path(args.answer).read_text(encoding="utf-8")
    computed, judged = board_criteria(args.run_id, args.rerun), panel(args.case, answer, asked(args.run_id))
    scores = {f: dict(computed, **judged[f]) for f in judges.FAMILIES}
    panel_mean = dict(computed, **{k: round(statistics.mean(judged[f][k] for f in judges.FAMILIES), 1) for k in judged["gpt"]})
    first = judged["claude_detail"]["coverage"]["checklist"]
    old = dict(scores["claude"], access=computed["access_rows"], breadth=first["breadth"], depth=first["depth"])
    json.dump(dict(score=combine(panel_mean), parts=panel_mean, score_gpt_judge=combine(scores["gpt"]),
                   score_claude_judge=combine(scores["claude"]), parts_gpt=judged["gpt"], parts_claude=judged["claude"],
                   claude_minus_gpt={k: round(judged["claude"][k] - judged["gpt"][k], 1) for k in judged["gpt"]},
                   score_with_row_share=combine(dict(panel_mean, access=computed["access_rows"])), old_ruler=combine(old),
                   score_counting_shared_calculations=combine(dict(panel_mean, independence=computed["independence_rows"])),
                   weights=WEIGHTS, gpt=judged["gpt_detail"], claude=judged["claude_detail"]),
              sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
