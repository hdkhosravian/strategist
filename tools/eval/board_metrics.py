#!/usr/bin/env python3
"""Behavioural metrics of one board run, and an optional blind lens-coverage judgement of the answer.

    python3 tools/eval/board_metrics.py RUN_ID [--case gold --answer answer.md]

Board metrics come straight from the board database: needs, operators run, attempts by outcome and ladder
level, rule violations, reworks, second opinions, contradictions, gaps, evidence rungs and the share of
decisive evidence that is primary or computed. With --case and --answer, a headless Claude Code call
(Sonnet, medium effort, no tools) marks which checklist items of tools/eval/benchmarks.json the answer
covers with substance. Use synthetic cases only: the answer goes to Anthropic.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from council import board  # noqa: E402

BENCH = Path(__file__).with_name("benchmarks.json")


def metrics(run_id, path=None):
    db = board.connect(path)
    run = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if run is None:
        raise SystemExit(f"unknown run {run_id}")
    needs = db.execute("SELECT * FROM needs WHERE run=?", (run_id,)).fetchall()
    attempts = db.execute("SELECT * FROM attempts WHERE run=?", (run_id,)).fetchall()
    evidence = db.execute("SELECT * FROM evidence WHERE run=?", (run_id,)).fetchall()
    passes = db.execute("SELECT * FROM passes WHERE run=?", (run_id,)).fetchall()
    links = db.execute("SELECT * FROM links WHERE run=? AND relation='contradicts'", (run_id,)).fetchall()
    decisive = {n["id"] for n in needs if n["decisive"]}
    decisive_ev = [e for e in evidence if e["need"] in decisive]
    primary = [e for e in decisive_ev if (e["rung"] <= 2 and e["opened"]) or e["computed"]]
    lens_scopes = {p["scope"] for p in passes if p["kind"] == "expansion" and p["scope"] != "root"}
    out = dict(
        run=run_id, tier=run["tier"], status=run["status"], closing=run["closing_note"],
        needs=len(needs), lenses=sum(n["kind"] == "lens" for n in needs), decisive=len(decisive),
        needs_by_status=dict(Counter(n["status"] for n in needs)),
        root_operators=sorted({p["operator"] for p in passes if p["kind"] == "expansion" and p["scope"] == "root"}),
        lens_expansions=len(lens_scopes), audits=sum(p["kind"] == "audit" for p in passes),
        attempts=len(attempts), attempts_by_outcome=dict(Counter(a["outcome"] for a in attempts)),
        attempts_by_level=dict(sorted(Counter(a["level"] for a in attempts).items())),
        violations=sum(1 for a in attempts if a["violation"]),
        reworks=sum(n["reworks"] for n in needs),
        second_opinions=db.execute("SELECT COUNT(*) FROM (SELECT need FROM verdicts WHERE run=? GROUP BY need "
                                   "HAVING COUNT(DISTINCT owner) > 1)", (run_id,)).fetchone()[0],
        contradictions=len(links), contradictions_resolved=sum(1 for c in links if c["outcome"]),
        evidence=len(evidence), evidence_by_rung=dict(sorted(Counter(e["rung"] for e in evidence).items())),
        decisive_primary_share=round(len(primary) / len(decisive_ev), 3) if decisive_ev else None,
        computed=sum(e["computed"] for e in evidence),
        snapshots=db.execute("SELECT COUNT(*) FROM snapshots WHERE run=?", (run_id,)).fetchone()[0],
        state=board._status(db, run),
    )
    db.close()
    return out


def coverage(case_id, answer):
    case = next(c for c in json.loads(BENCH.read_text(encoding="utf-8"))["cases"] if c["id"] == case_id)
    items = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(case["checklist"]))
    prompt = (f"You audit a strategy answer against an expert checklist. For each item, decide whether the answer "
              f"covers it with substance (specific facts, figures or reasoning), not just a mention.\n\nQUESTION:\n"
              f"{case['prompt']}\n\nCHECKLIST:\n{items}\n\nANSWER:\n{answer}\n\nReturn only JSON: "
              f'{{"covered": [item numbers], "mentioned_only": [item numbers], "missing": [item numbers]}}')
    run = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "medium", "--output-format", "json",
                          "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"],
                         input=prompt, capture_output=True, text=True, timeout=900, check=True)
    text = json.loads(run.stdout)["result"]
    verdict = json.loads(text[text.index("{"): text.rindex("}") + 1])
    total = len(case["checklist"])
    name = lambda nums: [case["checklist"][n - 1] for n in nums if 1 <= n <= total]
    return dict(case=case_id, coverage=round(len(verdict.get("covered", [])) / total, 3),
                covered=name(verdict.get("covered", [])), mentioned_only=name(verdict.get("mentioned_only", [])),
                missing=name(verdict.get("missing", [])))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id", nargs="?")
    parser.add_argument("--case")
    parser.add_argument("--answer")
    args = parser.parse_args(argv)
    result = {}
    if args.run_id:
        result["board"] = metrics(args.run_id)
    if args.case and args.answer:
        result["coverage"] = coverage(args.case, Path(args.answer).read_text(encoding="utf-8"))
    json.dump(result, sys.stdout, ensure_ascii=False, indent=1, default=str)
    print()


if __name__ == "__main__":
    main()
