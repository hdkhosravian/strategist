# Sharper steps for the council: design

Status: approved and built on 2026-12-24 (Tasks 1 to 11 of the plan), tested with a fake model only. The live comparison (Task 12) has not been approved or run, so no gain is shown yet. The evidence is in `reports/Strategy team thinking and problem types.md` and the six notes in `research_notes/Strategy team thinking and problem types/`; `claim_check.md` there overrules the others. The plan is `docs/superpowers/plans/2026-12-24-council-thinking.md`.

## Intent

The owner wants the council to think and check more exactly than today, on the model of real strategy teams, and to answer better. The system must not get weaker.

The research gives one direction. General instructions ("think deeper", "consider the other side", "what is missing?") mostly failed when tested. Narrow steps that must hand over something checkable did better. The council has enough seats and debate. This design changes what its present steps must hand over, and adds five small steps and one test bench.

Almost all of the evidence comes from people. Each change is therefore a hypothesis about this system, and has a test that can reject it.

## Where the council is weak today

Scores of the last gold run (`run-580ba707c8`, 85.9 in total):

| Aspect | Score | Cause seen in the code or the answer |
|---|---|---|
| Independence | 55 / 70 | 0.6 of the score is the share of decisive needs whose two analysts read different origins. Nobody shows the chair how many origins stand behind a finding |
| Actionability | 68.2 | The first reversal sign was "spot reaches 3,685 by 7 January", while the same answer gave a 65 to 70% chance of touching it, and the sign led only to "a fresh look" |
| Insight | 70.7 | `INTEGRATE` asks for 5 to 7 non-obvious findings. No step checks that they are not obvious, and "the usual view holds" is not an accepted result |
| Depth | 75.8 | Every kind of question gets the same moves; only `is_forecast` changes anything |
| Reproducibility | 77.8 | Measured as overlap of lens names between two runs. Whether two runs give the same *advice* is not measured |

## Principles

1. Additive. No step, table, score criterion or prompt rule is removed. One prompt is reworded (the actor desk) because its present form is the condition that failed in 25 experiments.
2. A label adds moves and never switches a check off.
3. Every new step is optional for the run: when it fails, the run goes on as today.
4. Nothing the owner said reaches a web query. A new step that can lead to a search reads the question and the resolution only.
5. The computed or listed thing decides, not a model's confidence in itself.
6. The answer does not get longer.

## The changes

### A. A test bench for the last phase

Today a change can be judged only by a whole live run. `tools/eval/replay_close.py` copies the board to a new folder, removes the stored decision (and, when asked, the integration) from the copy, and lets the engine write the answer again from the same research. No web search, about ten model calls for a run that holds a stored meeting, against 375 to 592 in the last three live runs. An older run without one, such as the lease and kidney runs, holds a new meeting too, which adds about 25. Old and new version then see identical evidence, so a difference comes from the change.

It uses model calls, so it runs only with `--live`, after the owner has agreed. It cannot judge B, F, G, H and I in full, because they act before or during the research.

### B. An expectation written before the research

One strong call right after `open()`, stored as `Beforehand`. It reads the question and the resolution only:

- `usual_answer` and `usual_points`: what a well-read adviser would say without research. Sealed until D.
- `signs`: up to 4 observations that should exist if the usual answer were true, each worded as a public question. At most 3 become research needs. This gives the table "present, looked for and absent, not looked for".
- `must_cover`: up to 8 things a complete answer to this question contains. Used in E.
- `also_matters`: at least five objectives that people in this position usually have and leave out. They are shown to the ranking and the chair as "not stated by the owner".

Evidence: listing the expected items first is what helped language models find omissions; asking "what is missing?" afterwards was near chance (Fox 2026, preprint). Being told that one lists under half, with a number to add, raised objectives from +0.55 to +3 to +5 (Bond 2010).

### C. Signs that hold

`reverses` gets three optional fields: `then` (the act that follows, not "look again"), `false_alarm` (how likely the sign is to appear although the decision is right) and `lock` (what makes the act happen: automatic, another person, or a dated appointment, which is called weak). A sign without an act counts as uncovered, and the chair is asked once more, in the call that already exists.

Evidence: 46 of 57 people who reached a limit they could move went past it (Heimer). None of 14 executives stopped by their own rule; 43% did by an outsider's rule, 55% when another person decided (Boulding; small cells).

### D. An insight gate

One mid call after `integrate()`. For each finding under `non_obvious` it says whether the sealed usual points already hold it, which fact of the case carries it, what in the choice, size, timing or safeguard changes without it, and whether the sentence stays true with another person's case. Code marks a finding `new` only when all four hold. The others stay as findings, in second place, and the writer does not present them as news. When none is new, the material says that the usual view stands. No rewording and no second try.

### E. A cold reader and an itemised check

One cheap call before the editor. The reader sees the question, the list `must_cover` and the finished answer, and nothing of the research. It returns the purpose, the first act, its date, the stop sign with its act, one thing that surprised it, and for each item of `must_cover` the passage that covers it or "absent". Code checks that a quoted passage stands in the answer. What is missing goes to the present editor as a list; the editor corrects only from the research and within its present limit of 350 added words.

The writer's brief gets one paragraph on order: purpose in one sentence; one first act with verb, amount and date; at most two later acts, each with its start condition; what normal looks like in the first days, bad news included; the signs with their acts; how to repair a missed step; one common piece of advice that does not fit this person, and why.

### F. Kinds of question that add moves

`SHARPEN` returns `kinds`: one or two of ten. Code maps five of them to extra moves, each a set of proposals in the present selection:

| Kind | Added move |
|---|---|
| diagnosis | what was seen, before any cause; candidate causes from a manual, register or past cases, with "none of these"; the one fact that separates the leading two |
| other side | the other party's own words, past acts, rules and deadlines |
| timing | the price of waiting and the sign that ends it |
| fact check | the original record, and which decision hangs on it |
| how-to | what the goal serves, and what already runs that it can be attached to |

The other five (single proposal, choice, forecast, values, open direction) are recorded and add nothing: the council's options, forecast and objectives already cover them. An unknown kind adds nothing. No kind removes anything. `SHARPEN` also returns `asked_need`: the need behind the question in one sentence, used by the writer. If the question rests on a wrong assumption, the answer still answers it as asked first.

### G. The actor desk rests on what the actor said and did

"Take the place of this actor" becomes "reconstruct this actor from its own words, acts, rules and limits". Every likely move names its ground, or is marked as a guess. Evidence: imagining another's view lowered accuracy slightly (d = -0.23), asking raised it (Eyal 2018).

### H. A second reading of the figures that decide

Code finds the sourced inputs of the case model where the smallest relative change, up to 50%, turns the answer, and takes the three closest. For each, a cheap call gets the source page again with the question "what is this quantity, for whom, for which period, in which unit?", without the first value. Code compares. A difference is shown to the chair, the writer and the editor as an open conflict; nobody's figure is replaced silently. Owner files are not reread. Evidence: separate work from the source beats a second look at the same page, though second checkers still shared misses about three times as often as chance (Ulery 2011).

### I. How many origins stand behind a finding

`board_text()` adds to each need "N rows, M origins", counted by code over a normalised origin name. The chair and the verdicts see that seven citations are two sources. No row is dropped.

### J. Where the advice fails, in two figures at once

`calc.study()` already gives the value of each single assumption at which the answer changes. It adds one line for the two assumptions with the largest effect: with the second at its bad end, the first turns the answer already at X. No sampling, no probability.

### K. A frozen forecast of our own advice

At the end of a run code stores one row: decision, size, signs with dates, assumptions, the base rate and the market's figure where there is one, and the version of the code. Nothing is asked of a model. It makes a later review possible that separates bad luck from bad reasoning. `engine_jobs` lists signs whose date has passed, so that the chair can ask the owner four short questions (was the first act done, did a sign appear, was it acted on, what happened).

## Cost

About five calls a run (one strong, two mid, two cheap), up to three cheap calls and pages for H, and up to two mid calls for F. The needs that B and F propose compete for the places that exist; the caps on needs do not rise.

## How each change could weaken the system, and what would show it

| Change | Danger | Guard | Rejected when |
|---|---|---|---|
| B | The first guess anchors the team | Sealed: no seat, analyst or integrator reads the usual answer | `usual_answer` appears in any prompt before D (test) |
| B, F | New proposals push out better ones | Same caps, same selection | Coverage of required topics falls |
| C | Made-up false-alarm chances | Labelled as judgement unless computed trade odds give it | The chair's second call fails more often |
| D | A true, plain and vital point is played down | It keeps its place in the answer; only the label "new" goes | The decision differs from the old version's without a new fact |
| E | The editor pads the text | Present limits stay; add only from the research | Answers get longer or score lower on clarity |
| F | Wrong label | Labels only add | n/a by construction |
| G | Drier, less imaginative desks | Guesses stay allowed, marked | Fewer hidden traces that led to evidence |
| H | False conflicts lead to hedging | Compared by code with a tolerance; shown, not applied | More than one in three conflicts is false on hand check |
| I | One origin under two names counts twice | Only a count is shown; no row or weight changes | Hand check of one run differs by more than a fifth |

## Test before trust

1. Offline tests for each change, with the fake model.
2. With the owner's consent: the bench on the stored runs, old against new, C, D, E and J; each pair judged blind by `ab_judge.py` in both orders. The advice itself is compared too: same first act, same size, same side.
3. The scorer's noise first: the same stored answer rated three times. A difference smaller than that spread is not an improvement.
4. With the owner's consent: whole runs for B, F, G, H and I, in place of the open Task 13 of the plan of 2026-12-23, so that one set of live runs answers both.
5. A change that loses in step 2 or 4 is taken out, not tuned until it wins.

## Left out, and why

- Reversible/irreversible doors, Cynefin and strategy palettes as switches: no outcome test found.
- Percentages for rival causes, one overall confidence number, loop diagrams, scenarios to improve forecasts: false precision or no gain.
- A closing question "what is missing?", more discussion, showing seats the best answer: near chance for models, or agreement without accuracy.
- Failure rates of strategies (Nutt and others), "planning pays more under uncertainty", the percentages of the "trendslop" study: they fell in the claim check.

Later, each with its own reason to start:
- Fingerprints on links, so that a changed fact flags its conclusions: when revisions become frequent.
- A status for each objection: when objections are found lost in the records.
- Role-play between separate parties: after F shows how often "other side" occurs; support is eight or nine conflicts without independent replication.
- Stopping when the range is clear of the threshold: it saves cost and can stop too early, so it needs planted errors first.
- Watching signs by itself on a schedule: needs the owner's explicit consent, because it runs without them.
