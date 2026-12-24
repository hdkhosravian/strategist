# Question desk and council method: design

Status: proposed on 2026-12-23, not approved, nothing built. It replaces the short section "Questions to the owner: the question desk" in `2026-12-23-live-council-map-design.md` with a full architecture, and adds the changes to the council's method that follow from the research in `reports/Question desk and strategy team methods.md` (eight research notes in `research_notes/Question desk and strategy team methods/`). The implementation plan is `docs/superpowers/plans/2026-12-23-question-desk-and-council-method.md`.

## Intent

The owner wants two things from one piece of work.

1. An agent that needs something clarified must not be able to start a flood or an endless loop of questions. The owner answers only what is vital. Everything else the system carries forward itself, and where it can, answers itself. It must be clear who waits while a question is open.
2. The council should think more like the best strategy, intelligence, forecasting and decision teams outside AI, so that its analysis is more exact and its answers better than today.

Both must improve the system that exists. Nothing that works today may get weaker: no existing step is removed, no score criterion loses its input, and every change is added beside what is there.

The owner accepted the proposed numbers: at most three questions before a run starts and at most two during a run. The owner did not answer whether a costly branch of work should wait for an answer. This design decides: by default nothing waits during a run.

## What exists today

### Questions to the owner (measured on the stored board, 21 runs)

- Three places in `council/engine.py` write a row of kind `owner_request`: `open()` (the framing step's `owner_facts`, up to 5), `ask_owner()` called from `select()` (up to 5 per call, 8 kept), and `estimate()` (one row for every need whose research found nothing, with no limit).
- 187 such rows stand in 14 of 21 runs. 180 of them come from `estimate()`. One run has 60. The gold run (`run-580ba707c8`) asks for the contract size of the same instrument three times in different words.
- Nothing waits. An answer reaches a run only as text in `context` when the chair starts the engine, or as a file dropped in `~/.hermes-strategist/inbox/<run>/`, which `read_inbox()` reads at the start of each research round.
- `context` is used once, inside the framing step. No later step sees what the owner said.
- The chair asks "three to five decisive questions" before a full council (`skills/strategy-council/references/method.md`, stage 1). An interactive question tool was taken out of the chat path earlier because a waiting question stalled the turn (`docs/qa/findings.md`).
- The final answer ends with a list of facts only the reader has, "each with the value at which it matters" (`prompts.ANSWER_FACTS`). The values come from `case_model()`, which computes with `calc.study()` at which value of each assumed input the answer changes (`flips_at`), or that it does not change inside the usual range. This runs only at the end of a run.
- No score criterion in `tools/eval/score.py` reads `owner_request` rows.

The flood the owner fears is therefore already in the record, and it has one source: a route of last resort ("with the owner's help", level 7 of the route ladder) that was built on purpose and writes a request per gap. The route is right. Writing each use of it as a question to the owner is the defect.

### Method the engine already has

The research below must not be read as a list of things to add. Most of the well-known practices are in the engine already.

| Practice | Where it lives today |
|---|---|
| A resolution that can be checked later; exclusive hypotheses and paths | `prompts.SHARPEN` |
| The best institution for the case, its rule, its questions, seats with different methods | `prompts.TEAM`, `council/houses.json` |
| Expectation written before looking; an eight-level route ladder | `prompts.PLAN` |
| Quote check, source rung, reliability and credibility kept apart, distinct origins | `prompts.EXTRACT`, `score.py` (`access`) |
| Two analysts on different pages for a decisive need | `select()`, `conclude()` |
| Base rate first, several independent estimates pooled in log odds, logged for scoring | `forecast()`, `ESTIMATORS` |
| Seats read different evidence and write before they hear each other; one objection, one final | `committee.meet()` |
| Size cut by code when there is no edge, a split or a stop | `committee.limit()` |
| Sensitivity of the case to each assumed input | `case_model()`, `calc.study()` |
| Pre-mortem, weakest assumption, counter-search | `red_team()` |
| Signs that reverse the decision, with threshold and date | `prompts.DECISION` (`reverses`) |
| Lessons kept as fixed codes, never as text | `prompts.WEAKNESSES`, `self_review()` |

### Gaps found by reading the code

- G1. The owner's objective, what must not be lost, the appetite for risk and what cannot be undone are not fields of the engine's frame. Only the chair's problem sheet has them, and the chair's sheet does not reach the engine as structure.
- G2. For a decision question the options are invented by the writer at the end (`prompts.ANSWER_OPTIONS`). They are not generated early, and no research is aimed at what would make each one right or wrong.
- G3. Assumptions are scattered: in the case model's text, in the red team's `weakest_assumption`, in needs of the depth operator `assumptions`. There is no one list, and nothing checks that a load-bearing assumption has a sign to watch.
- G4. The case model is computed once, after the research. It cannot steer the research or decide which owner fact is worth a question.
- G5. A seat may change its number after an objection without naming new evidence, and the vote is counted on the changed numbers.
- G6. The red team is an assigned opponent of the team's conclusion. No one writes an answer of their own from the whole evidence without seeing that conclusion.

## What the research says

Full text, evidence marks and links are in the report. The findings that shape this design:

| # | Finding | Strength as the report rates it |
|---|---|---|
| R1 | A question has value only if a plausible answer would change the choice (value of information; the test-treatment thresholds of medicine; Horvitz's two thresholds for software). | Logic firm; no field test of a whole rule |
| R2 | Prompts do not control asking. Across 14 models the best prompt moved the ask rate from 0.22 to 0.29. A separate agent that decides whether to ask solved 69.4% of underspecified tasks against 61.2%; the same scaffold on another model asked 8.71 questions per task. The cap must be in code. | Moderate, AI benchmarks |
| R3 | Answers about goals lose value as work proceeds (0.78 success when given at 10% of a run, 0.50 at 30%, the no-answer level near 70%). The claim that the value is gone after 10% is overstated. | Moderate, one benchmark family |
| R4 | Each repeated alert lowers acceptance; a batch works better than a stream; hearing nothing raises anxiety; cutting alerts carelessly caused harm in one project. | Moderate, field studies of people |
| R5 | A default sticks, and clarifying questions made people accept more wrong output unchanged. Silence must not be stored as a preference. | Moderate; one preprint |
| R6 | In multi-agent traces, repeating a step (15.7%) and not knowing when to stop (12.4%) are more common than failing to ask (6.8%). Loop control belongs in code. | Moderate |
| R7 | Staff doctrine: staff recommend, the commander designates; each information requirement is tied to a decision; planned decisions run without asking, unplanned ones go up. | Doctrine, untested |
| R8 | Averaging independent numeric estimates is the best-supported way to better judgement (error .23 to .09 with 50 analysts, most of it by three judges). Most of the gain from training is less random error, not less bias. | Strong for people; smaller for copies of one model |
| R9 | Agreement after debate is not evidence. One round of debate among AI judges raised unanimity from 39.5% to 95.2% with accuracy almost unchanged. Real dissent beats an assigned devil's advocate. | Moderate for people; preprints for AI |
| R10 | Analysis of Competing Hypotheses did not improve accuracy in the controlled trial (36% against 33%), and lowered the use of base rates. It did make people list all the evidence and test sensitivity. | Negative on accuracy |
| R11 | Founders taught to write falsifiable hypotheses and to set the pass mark before looking dropped weak ideas more often. This is the only strategy method with randomised trials. | Moderate; revenue claims rest on 17 firms |
| R12 | People find fewer than half of their own good options; several real options go with fewer failed decisions. Language models cluster on fashionable strategic answers and are swayed by the order of options; pooled over several runs their rankings track experts (r = .675). | Weak to moderate |
| R13 | Assumption-based planning: keep the assumptions that carry the plan and could fail; give each a sign that shows it failing and a hedge. | Doctrine, untested; cheap |
| R14 | Debriefing against outcomes is the best-supported team practice (d = .67 and d = .79 in two meta-analyses). | Strong for people; untested for agents |

Two cautions from the report apply to everything below. Almost all the evidence on team methods comes from people, not from AI agents. And no source tests the whole sequence: each step has to earn its place by the council's own scored results.

## Goals

- At most three questions before a run and two during it, enforced by code and not by an instruction. Often none.
- A question is put to the owner only if it passes every test: an answer would change the advice, the council cannot find it, a wrong guess is costly to undo, and only the owner knows.
- Everything else ends in one of three written states that the owner can read and correct: settled without the owner, assumed (with the value at which it would matter), or listed as a document that would help.
- An answer, whenever it comes, changes only the parts of the work that depend on it.
- The owner's objective and limits are part of the frame, options are generated early and tested against marks set before the research, every load-bearing assumption has a sign, and the vote does not count a change of mind without evidence.

## Non-goals

- No conversation between agents. Agents already pass questions to each other as leads, which one selection merges; that stays the only channel.
- No new memory of the owner's facts across runs. `skills/strategy-council/references/continuity.md` rules that nothing is persisted automatically; the chair keeps passing standing facts in `context`.
- No sending from the live map. The map will show the cards; answering from the map belongs to the map's later work.
- No branch of work that waits for the owner during a run (see "Who waits").
- No change to how any score criterion is computed.

## Anti-goals

- A quieter council that guesses in silence. Counting questions alone would reward it; so every point that was not asked is written down with its reason, and a point that was assumed and later turns out to decide the answer is reported.
- A form that is filled in and changes nothing. The research on analysis tools shows that optional boxes get plausible text. Every new field in this design is read by code that acts on it.
- Removing a step because its accuracy is unproven. The hypotheses matrix stays: it feeds a score criterion and gives coverage. It does not set a probability or choose an option today, and it will not.

## Approaches considered

1. **Questions only before the start.** The chair asks, then the engine never asks. Simple and cannot loop. It loses every gap that appears only during the work, and it does nothing about the 180 rows that `estimate()` writes.
2. **Any agent may wait for an answer.** Each step that lacks a fact asks and waits. This is what stalled the chat before, and it is the loop the owner fears: ten workers, each with a question, each holding a thread.
3. **A question desk** (chosen). No agent talks to the owner. Every open point goes to one desk, which settles most of them itself and passes on at most a fixed number, at fixed moments, in a fixed form. The run goes on under a written assumption.

Approach 3 is the only one that answers both halves of the request, and the research supports its three parts separately: one gatekeeper (R2), a cap in code (R2, R6), a batch at fixed moments (R3, R4).

## Part A: the question desk

### The principle

The written assumption is the normal case and the question is the exception. Every open point that only the owner could settle is first an assumption with a stated value and a stated reason. The desk then asks one thing of each: would another plausible value change the advice? Only then, and only for the few that matter most, the assumption is shown to the owner as a question whose first option is the assumption itself.

### The parts

```
steps of the engine                 the desk (council/asking.py)                         the owner
  open():     owner_facts  ─┐
  select():   ask_owner     ├─► raise_point() ─► table `points` ─► gate() at fixed moments
  estimate(): no evidence   │                                        │
  red team, case model     ─┘                                        ├─► settled   (said, found, sent to research)
                                                                     ├─► assumed   (value, reason, value at which it matters)
                                                                     ├─► listed    (a document that would help)
                                                                     └─► asked     (at most 3 before, 2 during) ─► card
  an answer ─► a file in the run's inbox ─► read_inbox() ─► evidence ─► the named needs are concluded again
```

- `raise_point()` is the only way a step can bring something to the owner's attention. It writes a row and returns. It never waits and never shows anything.
- The two writers that have a limit today (`open()` and `ask_owner()`, five lines each) keep their short note on the board, because the case model and the writer read it. They also raise a point for each line. The writer without a limit (`estimate()`) stops writing notes and only files a point.
- `gate()` is the only code that can turn a point into a card. It runs at fixed moments of a run, not when an agent wants it.
- The board gets one new table and three actions. No existing table or action changes.

### Data: the table `points`

| Column | Meaning |
|---|---|
| `id`, `run`, `created`, `closed` | as in the other tables |
| `kind` | `goal`, `limit`, `risk`, `fact`, `authority` (these five are the owner's); `world` (an assumption about the world, never asked); `supply` (a document that would close a gap) |
| `text` | the point as one question |
| `needs` | the needs it holds up, as a JSON list of need ids |
| `options` | two to four answers, each with `label` and `leads_to` (the advice under that answer); the first is the assumption |
| `input` | the name of the case-model input that the point corresponds to, when there is one |
| `flips_at`, `unit` | the value at which the advice changes, when the case model gives one |
| `sign` | the observation that would show the assumption failing, with its date |
| `source` | the step that raised it |
| `status` | `raised`, `settled`, `assumed`, `listed`, `asked`, `answered`, `expired`, `withdrawn` |
| `rung` | which test closed it: `merged`, `said`, `found`, `research`, `same_advice`, `undoable`, `not_owner`, `over_budget`, `late`, `bad_card`, `owner` |
| `answer` | the owner's words, when given |

Every point ends in exactly one final state. `expired` means: put to the owner and not answered by the end of the run, so the assumption stood. It is shown with the answer as "to confirm" and is never treated as the owner's choice (R5). `withdrawn` is the state of a point that was merged into an older one.

### The gate: five tests in a fixed order

The gate makes one model call of the middle tier (`prompts.GATE`) for all waiting points at once. The call classifies; code decides. The call sees the points, what the owner said (`context` and the owner's files), the board's findings and the draft case model. For each point it returns: a quote of the owner's own words if they already answer it, the title of a need that already answers it, whether research could find it, its kind, whether a wrong guess is cheap to undo, the options with what each leads to, the name of the case-model input it corresponds to, and which other point asks the same.

Code then applies, in this order:

| # | Test | Decided by | Result when the point stops here |
|---|---|---|---|
| 0 | Does another point ask the same? | the call's `same_as`, and the existing word-overlap test `_similar` | `withdrawn` (`merged`); its needs pass to the older point |
| 1 | Has the owner already said it? | the call returns a quote; code checks that the quote stands word for word in the owner's text | `settled` (`said`) |
| 2 | Does the board already answer it, or can research find it? | the call names a need; code checks the need exists and is answered. If research could find it, the point becomes a proposal for the second wave of the map. A run that holds a file of the owner offers no point to research, because a need becomes web queries | `settled` (`found` or `research`) |
| 3 | Would another answer change the advice? | numbers: `calc.study()` on the draft case model, `flips_at` is empty inside the usual range. Other points: fewer than two options with a different `leads_to` | `assumed` (`same_advice`) |
| 4 | Is a wrong guess cheap to undo and visible in time? | the call's `undoable`, with a sign to watch | `assumed` (`undoable`) |
| 5 | Is it the owner's to answer? | `kind` is one of the five owner kinds | otherwise `assumed` (`not_owner`), reported as an uncertainty |

What passes all five is ranked by the largest `value × uncertainty` of the needs it holds up, points with a computed flip value first. The first two (three before a start) become cards if they pass the card check; the rest are `assumed` (`over_budget`).

Test 3 is the centre. For numeric points it is arithmetic, not a judgement: the case model already computes it. This is why a draft of the case model is computed after the first research round (G4). A fact about which the owner was asked three times in the gold run would have been tested once, and asked at most once, with the threshold in the question.

A point that research could find and that also flips the draft case model is the best use of the next research round. It enters the proposals of the second wave with a high value. Research then goes where the answer hangs (R1).

### Budget and timing

| Moment | Who decides | Limit | What it may ask |
|---|---|---|---|
| Before a run (the chair's first take) | the chair, through the new tool `owner_cards` | 3 cards, often none | goals, limits, risk, authority, and facts that change what is researched |
| After the first research round | `gate()` | 2 cards in one batch | facts, until the run's deadline (changed 2026-12-24, see below) |
| Before the answer is written | `close()` | 0 new cards | open cards become `expired`; the closing list of the answer is built, at most 5 lines |

The limits are constants in code (`START_CARDS = 3`, `RUN_CARDS = 2`, `CLOSING_LINES = 5`). A run holds at most 40 points; beyond that a new point is refused and counted. The gate and the draft case model are skipped when less than 15% of the run's call budget is left; the waiting points are then assumed at the close.

The owner can set how much to be asked, per run or as a standing wish told to the chair: `never` (no cards at any time; every point is assumed and listed), `vital` (the default, as above), or `more` (5 before, 3 during, and the chair shows mid-run cards at once). The chair passes it as `questions` to `engine_start`.

Goals and limits are asked before the start because their value falls as the work proceeds (R3), and because that is the one moment when the owner is certainly present and nothing is running. Facts can still be used in the middle of a run.

**Changed on 2026-12-24: the cut-off at half of the time is gone.** It stood for "a card late in a run is not answered in time", but the clock was the wrong measure. In the five latest finished runs of 60 or 90 minutes the first round ended at 40 to 88% of the time, so the cut-off would have refused the cards of the gold (54%), kidney (63%) and lease (88%) runs. A later fraction would not have helped by itself: answers were read only at the start of a round, and in the gold run the last reading came about 3 minutes after the gate, while the run concluded 32 minutes after it. So the run now reads the inbox once more before it concludes, and a card is refused only after the deadline, when no further round comes. The last reading gives the gold, lease and kidney runs about 32, 13 and 13 minutes. In one field study people answered 54% of phone notifications within five minutes and 76% within an hour ([Heinisch et al. 2022](https://arxiv.org/pdf/2207.03405), about 18 people). Against this stands R3's source: in its benchmark, facts kept their value to about half of the work and later answers did harm. There the agent had to undo its work; here a late answer only has needs concluded again, without new research. The limit of two cards stays, and an answer after the conclusion still starts a revision.

### Who waits

| Moment | Who waits | If no answer comes | If the answer comes late |
|---|---|---|---|
| Before the start | The whole run, which has not begun and costs nothing. "Proceed" starts it on the stated assumptions. | Nothing runs until the owner writes again; the chair has already given its first take. | The run starts with the answers. |
| During a run | Nobody. Every worker goes on under the assumption printed on the card. | The card expires when the answer is written. The answer shows the assumption as not confirmed, with the value at which it would matter. | The answer is applied at the start of the next research round, or once more just before the run concludes; only the needs named on the card are concluded again. |
| After the answer | Nobody; the run is finished. | The answer stands as a conditional one: "if A, do X; if B, do Y" for the cards that mattered. | `engine_answer` reopens the run for a revision: the case model, the decision and the answer are redone; no research and no forecast is repeated. |

So the answer to "do all agents wait, or one branch?" is: before the start everyone, because nobody has begun; after the start, no one.

A branch that waits was considered and left out. It would save work only when two answers lead to different research, not merely to different conclusions, and that case is covered by asking such questions before the start. It can be added later if measurement shows waste: the trigger is more than 10% of a run's model calls spent on needs that a late answer then overturned.

Approvals of an action that cannot be undone are not questions in this sense. The council advises and does not act, so none arise today. If the council is ever given the means to act, such an approval waits for as long as needed and is never taken from silence.

### The form of a card

- One decision per card. Code refuses a card with more than one question mark or a joined question.
- What it changes: the needs it holds up, in plain words.
- Two to four answers. The first is the council's assumption and is marked as such. Each says what it leads to. For a numeric point code builds the answers from the threshold: first the side on which the assumed value lies, then the other side.
- Free text is always possible, and so is "you decide", for one card or for all.
- Code refuses a card with no assumption, with fewer than two answers, or whose answers all lead to the same advice.

This follows the staff rule of bringing a finished proposal instead of an open question (R7), and the finding that weak questions are worse than none.

### How a card reaches the owner

- Before the start: in the chair's first take, as today, now through `owner_cards`, which checks the cards and returns the text to show.
- During a run: the cards are written to the job's state file and to the board. `engine_wait` returns them. In the default setting the chair does not end its turn for them; they are shown with the answer under "to confirm". In `more` the chair ends its turn once to show them, and the run goes on.
- On the live map (later): a tray of open cards with their answers as buttons. This is the proper channel for answering during a run, and the table is built so that the map needs nothing more than to read it.

The chat always shows what the desk did, in one line of the run's progress: how many points agents raised, how many were settled without the owner, how many are assumed, how many are for the owner. A quiet desk that shows nothing would be read as a desk that does nothing (R4).

### Applying an answer

An answer is written as a small file into the run's inbox, and the existing path does the rest: `read_inbox()` turns it into evidence under the owner's own lens, where no step that writes a web query can see it. Three things are added:

1. The point is marked `answered` and keeps the owner's words.
2. Each need named on the card is concluded again, at the last depth, with the owner's evidence beside its own. No new search is made, so nothing the owner said can become a web query.
3. The saved case model is set aside so that the closing phase computes it again.

An owner may answer a card, correct any assumed point, or answer after the run has finished. In the last case the run is reopened for a revision only: read the inbox, conclude the named needs again, compute the case model again, let the chair of the meeting decide again on the saved papers, and write the answer again. The saved forecast, red team and papers are reused, so a revision costs a handful of model calls and does not log a second forecast. A revision adds no research, so the stop rule is not run again: the board lets a run that has finished once be finished again by a revision, and by nothing else. A revision that is interrupted is not continued by the start-up check that resumes interrupted runs; the owner's answer stays in the inbox, and `engine_answer` starts the revision again.

An answer about a goal that arrives during a run changes conclusions and not the research map. This is a limit accepted on purpose: goals are asked before the start, and what the owner says is kept away from the steps that write queries.

### Documents that would help

`estimate()` keeps its route of last resort and its line in the route log. Instead of a row per need it files one point of kind `supply` per need. At the end the three most valuable ones are named once in the research record, and one of them may take a line in the answer's closing list if its need is decisive and still a gap. This turns 180 rows into at most three lines, without removing the route.

### Loops

All in code (R6):

- Only the desk writes cards; a step can only raise a point.
- A point that resembles any point of the run, in any state, is merged into it. So a settled or assumed point cannot come back in other words.
- Handling an answer cannot raise a new point on the same needs.
- The gate runs at two fixed moments and makes one call each time. It is counted in the run's call budget.
- The caps are constants, and a card that fails the form check is not repaired by asking again; it becomes an assumption.

### What the owner sees

- In the answer, one closing block of at most five lines: first the cards to confirm, then the assumptions that would change the answer, each with its value; an assumed point that cannot change the answer is not shown.
- In the research record, the full list of points with the test that closed each one. This is the audit of what was not asked (R4).
- If a point that was assumed turns out, in the final case model, to change the answer, it is moved up to "to confirm", and the run leaves the lesson code `assumed_point_decided`, whose fixed text tells later runs to test every owner fact against the case model before assuming it.

### How the desk is judged

By two numbers kept apart, not by how few questions it asks: of the cards asked, how many had an answer that changed the output (precision); of the points that turned out to change the answer, how many were asked (recall). Both are written into the record of each run. Offline, matched pairs test the gate: the same point with a case model in which it flips the answer and one in which it does not.

## Part B: the council's method

Each item names the practice, how strong its evidence is, what the engine has, what changes, and which code reads the new field. Items are ordered by how directly they serve the scores that are below 80 today (independence, actionability, insight, depth).

### B1. The owner's intent is part of the frame (G1; R7)

Practice: commander's intent and the consulting problem sheet. Evidence: doctrine, untested. Reason to do it anyway: it is what lets the council settle a point without asking, and what ties the advice to what the owner wants.

Change: the framing step returns `intent`: objective, measure of success, what must be kept, appetite for risk, what happens if nothing is done, what cannot be undone, and the list of those fields that the owner did not state. Read by: the gate (a field the owner did not state is a point of kind `goal`, `limit` or `risk`), the case model, the chair of the meeting, the blind answer (B4) and the writer. Not shown to steps whose output becomes a web query.

### B2. Options first, with the test set before the search (G2; R11, R12)

Practice: "what would have to be true" and the scientific approach to strategy. Evidence: moderate for the pass mark set in advance; weak to moderate for several real options.

Change, for decision questions in the standard and deep tiers:
- After the framing, one step lists four to six options: doing nothing, the owner's own idea, a smaller or staged version, and at least one that the owner did not mention and that most advice would not give. Each option names the condition it depends on most, the observation that tests it, and the pass mark, written before any research.
- The conditions enter the first map as proposals of high value, beside the proposals of the expansion operators, so they are researched. They are not required checks: the field's standard topics and the team's own checks keep their room, and a condition that finds no room returns in the second wave. The step that lists the options is shown the question and not the owner's intent or other words, because its tests become searches; the rankers, which write no query, are shown the intent.
- After the research, each condition is ruled met, failed or open against its own mark, and three independent rankings of the options, each seeing them in a different order, are pooled by code.
- The writer's table of options is built on this, and the answer says what not to do.

Read by: `select()` (the proposals), the chair of the meeting and the writer (the table). The pass mark cannot move after the results are in, because it is stored before the search.

### B3. One register of assumptions, each with a sign (G3; R13)

Practice: assumption-based planning. Evidence: doctrine, untested; cheap.

Change: the table `points` is the register. Besides the owner's points it holds assumptions about the world (kind `world`): the red team's weakest assumption and the inputs that the case model had to assume. A `world` point is stored as assumed at once and never goes to the gate, because it is not the owner's to answer. The chair of the meeting must name, for each load-bearing assumption, a sign that would show it failing; `reverses` gains the field `covers`. Code checks the cover and asks once more for what is missing. An assumption that still has no sign is named as such in the answer.

Read by: `committee.decide()` and the writer.

### B4. A blind answer instead of an assigned opponent (G6; R9)

Practice: real dissent. Evidence: moderate for people, untested for agents.

Change: before the red team, one strong call writes its own answer from the whole evidence and the owner's intent, without the team's papers or conclusion. Code compares its side with the team's. Where it differs, the chair and the writer get the blind answer's text, the chair must adopt it or say what it missed, and the size of the advice is limited as it is for a split team. The red team's attack step writes web queries, so it is told only, in one fixed sentence, that an independent reading came out on the other side, and never the blind answer's words. Where the blind answer agrees, the red team attacks assumptions as today.

Read by: `red_team()`, `committee.decide()`, the writer.

### B5. A change of mind counts only with evidence (G5; R9)

Practice: private re-estimate after an exchange of reasons, never of tallies. Evidence: moderate for people; preprints for AI.

Change: a seat that changes its stance or its number after an objection must cite a link that stands in the objection, in the new evidence searched for the dispute, or in its own material. If it does not, the vote counts its first figures, and the seat is listed. Whether a change has such a ground is judged when the seat answers and is stored with its answer, so a resumed or revised run counts the same way, and an answer stored before this rule is counted as it was said. The median is taken from the counted figures. The team counts as split when either the last figures or the counted figures are split, so the rule can only make the advice more careful. What each seat said last stays in the record. The vote also reports how far apart the seats were before the exchange.

Read by: `committee.tally()` and so by `committee.limit()`, which already cuts the size when the team is split.

### B6. Likelihood and confidence in separate sentences (R8, ICD 203)

Practice: the reporting standard of US intelligence. Evidence: a standard; the finding that numbers beat verbal bands is moderate.

Change: one rule for the editor: the chance of an event is a number in one sentence; how good the evidence for it is stands in another.

### What stays out

- The hypotheses matrix is not given more weight (R10).
- Agreement of the seats is not reported as confidence (R9).
- Seats are not weighted by stated confidence; equal weights stay until there is a scored record.
- No "reason like a Bayesian" instruction; it lowered accuracy in the one study that tested it.

### Later, when time has passed

Debriefing against outcomes has the strongest evidence of all (R14), and the engine already logs each forecast with its date and each decision with its signs. Scoring them needs outcomes, and outcomes need time. With B3 every load-bearing assumption also has a dated sign. A later piece of work can list what has come due and compare it with what was expected; it is not part of this plan.

## Issues and where they are answered

| # | Issue | Source | Answered by |
|---|---|---|---|
| Q1 | 180 of 187 requests to the owner come from one path with no limit | board | "Documents that would help" |
| Q2 | The same fact is asked several times in other words | gold run | gate test 0 |
| Q3 | Nothing checks that an answer would change the advice | code | gate test 3, draft case model |
| Q4 | What the owner said is dropped after the framing | code | gate test 1; B1 |
| Q5 | Any agent could start asking | owner | `raise_point()` is the only door |
| Q6 | A loop of questions | owner, R6 | "Loops" |
| Q7 | Unclear who waits | owner | "Who waits" |
| Q8 | A waiting question stalled the chat before | `docs/qa/findings.md` | nothing waits during a run |
| Q9 | Too many questions before the start (3 to 5) | owner | `owner_cards`, limit 3 |
| Q10 | A quiet system may guess in silence | R4, report | record of every point; `assumed_point_decided`; precision and recall |
| Q11 | A default sticks | R5 | `expired` is never the owner's choice |
| Q12 | An owner's words could reach a web query | standing rule | answers enter as owner's evidence; no new search |
| M1–M6 | Gaps G1–G6 | code | B1, B2, B3, draft case model, B5, B4 |

## How this is checked

Without a model call:
- Unit tests with the fake model for every rule above (the plan lists them).
- A replay tool reads the stored runs and reports, per run, how many requests were written and how many lines the desk would show. The target is at most five lines per run, against 60 today in the worst run.
- The whole offline suite and the lint stay green after every task.

Not checkable offline: whether the answers get better. That needs live runs of the stored cases scored as before, and live runs are stopped until the owner says otherwise. The plan ends with that comparison as a step that waits for the owner.

## Order of work

1. The desk's table and door; the three writers go through it. This alone ends the flood and changes no behaviour of the research.
2. The draft case model and the gate; the closing list; answers and revisions; the chair's tool and wording.
3. The method: intent, options with tests, register with signs, blind answer, evidence for a change of mind, the editor's rule.
4. Replay check, documents, and the live comparison when the owner allows it.

## Left to the builder

- The wording of `prompts.GATE`, `prompts.OPTIONS`, `prompts.RULE`, `prompts.RANK` and `prompts.CHALLENGER`, within the fields named in the plan and in the style of `council/prompts.py`.
- The Persian wording of a card.
- How the one line about the desk is drawn in the chat's progress.

## Known limits

- The gate's test for points without a number rests on a model's reading of what each answer leads to. It is the weakest of the five tests; precision and recall will show how it does.
- Nothing here measures how many questions this owner will tolerate. The numbers 3 and 2 are the owner's choice.
- The evidence for B1 to B5 comes from people. Their effect on this council is unknown until runs are scored.
- An answer about a goal that arrives during a run does not change the research map.

## Sources

The report `reports/Question desk and strategy team methods.md` lists every source with a mark for how it was read. The ones this design leans on most: Horvitz 1999 (mixed-initiative interfaces); ADP 5-0 (critical information requirements, execution and adjustment decisions); Mandel et al. 2018 and Dhami et al. 2019 (what improves analysts' accuracy and what does not); Satopää et al. 2021 (noise as the main source of error); Camuffo et al. 2020 and 2024 (the scientific approach in startups); Dewar 2002 (assumption-based planning); Nemeth et al. 2001 (real against assigned dissent); Lu et al. 2012 (facts lost in discussion); Fitz et al. 2019 and Ancker et al. 2017 (batches and repeated alerts); Edwards and Schuster (a separate agent that decides whether to ask); MAST (failure modes of multi-agent systems); LHAW and arXiv 2605.07937 (missing information and the timing of clarification).
