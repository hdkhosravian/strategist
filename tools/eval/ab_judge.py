#!/usr/bin/env python3
"""Blind A/B judgment of two answers to the same strategy question.

    python3 tools/eval/ab_judge.py QUESTION.txt ANSWER_1.md ANSWER_2.md [--seed N]

The two answers are shown in a random order as "X" and "Y", without their origin. A headless
Claude Code call (Opus, no tools, no settings, no session) scores both on the rubric below, which
follows docs/qa/strategy-quality.md part A. The script prints the scores mapped back to the
input files. Use synthetic cases only: the question and both answers go to Anthropic.
"""
import argparse
import json
import random
import subprocess
import sys

RUBRIC = {
    "framing": "States the real decision, objective, horizon, constraints and what must not be lost",
    "diagnosis": "Diagnoses the situation itself (the business, job or household) and names a crux, not a list of factors",
    "hypotheses": "Leads with a position and tests what would have to be true; analysis serves the decision",
    "options": "Considers genuinely different options beyond the owner's framing, including bold ones",
    "numbers": "Sizes the prize: independent valuation, unit economics, real (inflation-adjusted) money, sanity checks",
    "futures": "Tests options against several distinct futures with explicit probabilities",
    "challenge": "Shows a serious attack on its own recommendation and keeps real dissent",
    "evidence": "Decisive figures are dated, sourced and labelled by confidence; gaps are named",
    "action": "Gives a concrete plan (what, who, when, cost, decision points), field work and indicators to watch",
    "clarity": "Answer first: one governing sentence and a few reasons; easy to act on",
    "specificity": "Advice is specific to this case; would not read the same for another owner or sector",
}

PROMPT = """You are judging two answers to the same strategy question for a demanding client.
Judge only the text. You do not know who or what wrote either answer, and length alone earns nothing.
Score each answer 0-5 on every criterion (0 absent, 3 adequate, 5 what a top strategy team would deliver),
with one short reason each. Then say which answer the client should rely on and why, in two sentences.
Check figures for internal consistency and penalize confident claims without dates or sources.

Criteria:
{criteria}

Return only JSON: {{"X": {{"<criterion>": {{"score": n, "reason": "..."}}, ...}}, "Y": {{...}},
"preferred": "X" or "Y" or "tie", "why": "..."}}

QUESTION:
{question}

ANSWER X:
{x}

ANSWER Y:
{y}
"""


def judge(question, first, second, seed=None):
    rng = random.Random(seed)
    order = [("1", first), ("2", second)]
    rng.shuffle(order)
    labels = {"X": order[0][0], "Y": order[1][0]}
    prompt = PROMPT.format(criteria="\n".join(f"- {k}: {v}" for k, v in RUBRIC.items()),
                           question=question, x=order[0][1], y=order[1][1])
    run = subprocess.run(["claude", "-p", "--model", "opus", "--output-format", "json", "--tools", "",
                          "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"],
                         input=prompt, capture_output=True, text=True, timeout=900, check=True)
    text = json.loads(run.stdout)["result"]
    verdict = json.loads(text[text.index("{"): text.rindex("}") + 1])
    scores = {labels[side]: {k: verdict[side][k]["score"] for k in RUBRIC} for side in ("X", "Y")}
    return dict(order=labels, scores=scores, totals={a: sum(s.values()) for a, s in scores.items()},
                preferred=labels.get(verdict["preferred"], "tie"), why=verdict["why"], raw=verdict)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question"); parser.add_argument("answer_1"); parser.add_argument("answer_2")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args(argv)
    read = lambda path: open(path, encoding="utf-8").read()
    result = judge(read(args.question), read(args.answer_1), read(args.answer_2), args.seed)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
