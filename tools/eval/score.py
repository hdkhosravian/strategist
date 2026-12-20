#!/usr/bin/env python3
"""The twelve-criterion score (docs/qa/score-80-plan.md) for one run, out of 100.

    python3 tools/eval/score.py RUN_ID --case war --answer answer.md [--rerun RUN_ID_2]

Board-derived criteria are computed from the board database; breadth and depth come from the blind checklist
judge (tools/eval/board_metrics.py); framing, insight, honesty and actionability from a rubric judge (Claude
Code, Sonnet, medium effort, no tools). Use synthetic cases only: the answer goes to Anthropic.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from council import board  # noqa: E402

WEIGHTS = dict(framing=6, breadth=12, access=14, depth=12, discipline=8, method=8, probability=10, insight=10,
               independence=6, honesty=4, actionability=6, reproducibility=4)


def board_criteria(run_id, rerun=None, path=None):
    db = board.connect(path)
    try:
        needs = db.execute("SELECT * FROM needs WHERE run=?", (run_id,)).fetchall()
        decisive = {n["id"] for n in needs if n["decisive"] and n["kind"] != "lens"}
        evidence = db.execute("SELECT * FROM evidence WHERE run=?", (run_id,)).fetchall()
        dec_ev = [e for e in evidence if e["need"] in decisive]
        primary = [e for e in dec_ev if (e["rung"] <= 3 and e["opened"]) or e["computed"]]
        verified = [e for e in dec_ev if e["opened"] or e["computed"]]
        owners = {n: {r[0] for r in db.execute("SELECT owner FROM verdicts WHERE need=?", (n,))} for n in decisive}
        urls = {}
        for e in dec_ev:
            urls.setdefault((e["need"], e["by"]), set()).add(e["url"])
        disjoint = 0
        for need, names in owners.items():
            sets = [urls.get((need, o), set()) for o in names]
            if len(sets) >= 2 and sets[0] and sets[1] and not (sets[0] & sets[1]):
                disjoint += 1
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
    return dict(access=pct(len(primary), len(dec_ev)), discipline=pct(len(verified), len(dec_ev)), method=method,
                probability=round(min(probability, 100), 1),
                independence=round(0.6 * pct(disjoint, len(decisive)) + 0.4 * pct(sum(len(o) >= 2 for o in owners.values()),
                                                                                    len(decisive)), 1),
                reproducibility=reproducibility)


def judge(case_prompt, answer):
    prompt = ("Rate this strategy answer 0-100 on four criteria, as a demanding partner at a top strategy firm would. "
              "framing: the question is sharpened into something specific, dated and checkable. insight: non-obvious, "
              "decision-relevant findings, actor reasoning and a deception check. honesty: gaps, weak evidence and "
              "blocked sources are stated. actionability: triggers with thresholds and dates tied to the decision.\n\n"
              f"QUESTION:\n{case_prompt}\n\nANSWER:\n{answer}\n\nReturn only JSON: "
              '{"framing": n, "insight": n, "honesty": n, "actionability": n, "reasons": "..."}')
    run = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "medium", "--output-format", "json",
                          "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"],
                         input=prompt, capture_output=True, text=True, timeout=900, check=True)
    text = json.loads(run.stdout)["result"]
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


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
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import board_metrics
    answer = Path(args.answer).read_text(encoding="utf-8")
    parts = board_criteria(args.run_id, args.rerun)
    cover = board_metrics.coverage(args.case, answer)
    total = len(cover["covered"]) + len(cover["mentioned_only"]) + len(cover["missing"]) or 1
    parts["breadth"] = round(100 * (len(cover["covered"]) + len(cover["mentioned_only"])) / total, 1)
    parts["depth"] = round(100 * len(cover["covered"]) / total, 1)
    case = next(c for c in json.loads((Path(__file__).with_name("benchmarks.json")).read_text())["cases"] if c["id"] == args.case)
    rated = judge(case["prompt"], answer)
    for key in ("framing", "insight", "honesty", "actionability"):
        parts[key] = float(rated[key])
    json.dump(dict(score=combine(parts), parts=parts, weights=WEIGHTS, judge_reasons=rated.get("reasons"),
                   missing=cover["missing"]), sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
