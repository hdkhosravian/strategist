# Sharper Steps for the Council Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The council's present steps hand over checkable things: signs with acts, findings that passed a novelty test, an answer that a stranger can carry out, second readings of the figures that decide, and moves that fit the kind of question.

**Architecture:** Every change is a new optional field or a small step in `council/engine.py`, `council/committee.py`, `council/calc.py` and `council/prompts.py`, each wrapped so that its failure leaves the run as it is today. A bench replays only the last phase of a stored run on a copy of the board, so old and new versions can be compared on identical evidence.

**Tech Stack:** Python 3.12 standard library, sqlite3, `unittest` with `FakeModel` of `review/test_engine.py`.

**Spec:** `docs/superpowers/specs/2026-12-24-council-thinking-design.md`. Evidence: `reports/Strategy team thinking and problem types.md`.

## Global Constraints

- Additive only. No step, table, column, score criterion or prompt rule is removed. Only `prompts.ACTOR` is reworded (Task 7).
- No live model call in Tasks 1 to 11. Task 12 waits for the owner's word.
- A new step that fails returns nothing and the run goes on: call it through `self._safe`.
- Privacy: a step whose output can become a web query reads the question and the resolution only, never `owner_said`, `intent` or an owner file.
- The stored board is never written by a test or by the bench. The bench works on a copy.
- Caps stay: needs per run, decisive needs, 25 corrections and 350 added words of the editor, about 1,800 words of the answer.
- An unfinished or older run without the new fields is resumed, concluded and revised without an error.
- Prompts keep the voice of `council/prompts.py`; `review/test_prompts.py` refuses the words MUST, NEVER, ALWAYS, CRITICAL, IMPORTANT.
- `FakeModel.reply` in `review/test_engine.py` gets a canned reply for every new schema, in the task that adds the schema.
- Gate before every commit: `bash .superpowers/sdd/2026-12-23-question-desk-and-council-method/gate.sh` prints no line starting with `FAILED`, counts at least 746 tests, and shows only the five known pyflakes lines. If that ignored folder is gone, use the gate in the plan of 2026-12-23.
- One commit per task on `qa/story-audit`, pushed.

## Review Focus

1. The model names a finding, item or sign number that does not exist, or names one twice: ignored, nothing else changes (Task 5, `test_a_judgement_of_an_unknown_finding_changes_nothing`).
2. A quoted passage does not stand in the answer: it counts as absent (Task 3, `test_a_passage_that_is_not_in_the_answer_counts_as_absent`).
3. A run from before this change is revised: no error, no new step invented for it (Task 5, `test_an_older_run_is_revised_without_the_gate`).
4. The case value is written as 4.2 million and the page says 4,200,000, or 12% against 0.12: no false conflict (Task 10, `test_the_same_figure_in_another_unit_is_no_conflict`).
5. A kind outside the list, three kinds, or Persian text in `kinds`: ignored beyond the first two known ones (Task 6, `test_an_unknown_kind_adds_nothing`).

## Files

| File | Change |
|---|---|
| `tools/eval/replay_close.py` | create: the bench |
| `council/engine.py` | `beforehand`, `sign_checks`, `insight_gate`, `cold_read`, `kind_checks`, `second_reading`, `freeze`; small changes in `_run`, `_revise`, `board_text`, `case_model`, `edit_answer` |
| `council/committee.py` | `toothless`, three optional fields of `reverses` |
| `council/calc.py` | `pair` in `study()`; `fragile()` |
| `council/prompts.py` | new prompts and additions named in the tasks |
| `council/board_mcp.py` | `signs_due` in `engine_jobs` |
| `review/test_thinking.py` | create: tests of this plan, built on `DeskCase` of `review/test_asking.py` |

---

### Task 1: The bench for the last phase

**Files:** Create `tools/eval/replay_close.py`; modify `council/engine.py` (`_revise`); test `review/test_thinking.py`.

**Interfaces:**
- Produces: `replay(run_id: str, out: Path, drop: tuple[str, ...] = ("decision",), live: bool = False, model=None) -> str | None`. Returns the path of the new answer, or `None` without `live`. Command line: `replay_close.py RUN_ID --out DIR [--drop decision,integrator] [--live]`.

- [ ] **Step 1: Write the failing tests**
  - `test_the_bench_writes_only_to_its_copy`: finish a run with `FakeModel`; keep the bytes of the board's `analyses` rows; call `replay(run, out, live=True, model=FakeModel())`; assert the source rows are unchanged, `(out / "board/board.sqlite3").exists()`, and the returned file exists under `out`.
  - `test_without_live_nothing_is_asked`: `replay(run, out, model=model)` returns `None` and `model.calls == 0`.
  - `test_a_dropped_integration_is_made_again`: with `drop=("decision", "integrator")` the fake model sees `engine.INTEGRATE` once; with the default it does not.
  - `test_an_out_folder_beside_the_real_board_is_refused`: `out` inside the source board's folder raises `ValueError`.
- [ ] **Step 2: Run** `PYTHONPATH=review:. python3.12 -B -m unittest test_thinking -v`. Expected: import error for `replay_close`.
- [ ] **Step 3: Implement.** Copy the board with `sqlite3.Connection.backup`, and `runs/memory-<run>.json`, `runs/<run>.answer.md` and `inbox/<run>/`. Set `COUNCIL_BOARD_DB` to `out/board/board.sqlite3` for the call and restore it after. Delete the analyses of the kinds in `drop` for this run in the copy only. Call `Engine(model, state_dir=out / "board/runs").revise(run_id)`. In `_revise`, make the stored integration fall back: `integration = self.bodies("integrator").get(...) or self.integrate(None, None, forecast)`.
- [ ] **Step 4: Run the tests and the gate.** Expected: OK.
- [ ] **Step 5: Commit** `Replay the last phase of a stored run on a copy of the board`.

### Task 2: Signs that hold

**Files:** Modify `council/committee.py` (`DECISION`, `decide`), `council/prompts.py` (`DECISION`, `ANSWER_STAND`); test `review/test_thinking.py`.

**Interfaces:**
- Produces: `reverses` entries with `"then?": "str", "false_alarm?": "str", "lock?": "str"`; `committee.toothless(decision: dict) -> list[int]`, the 1-based numbers of signs without an act.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_sign_that_only_says_look_again_has_no_act(self):
    signs = [dict(sign="s", threshold="t", by="2027-01-07", then=then) for then in
             ("sell half on that day", "take a fresh look", "Review the plan", "بررسی دوباره", "none", "")] + [dict(sign="s", threshold="t", by="d")]
    self.assertEqual(committee.toothless(dict(reverses=signs)), [2, 3, 4, 5, 6, 7])
```
  - `test_the_chair_is_asked_once_more_for_a_sign_without_an_act`: first decision has one sign without `then`, second has it: two calls, the second is stored, and the second prompt contains `sign 1`.
  - `test_a_second_draft_that_loses_an_act_is_dropped`: the first draft leaves an assumption uncovered and has every act; the second covers it but has an empty `then`: the first is kept.
- [ ] **Step 2: Run them.** Expected: `AttributeError: toothless`.
- [ ] **Step 3: Implement.** `toothless` treats an empty value, one of `NO_STOP`, and a text that matches `LOOK = re.compile(r"\W*(?:(?:take|have) (?:a|another) (?:fresh |new |second )?look|look|check|review|reassess|reconsider|monitor|watch|بررسی|بازبینی|مرور|بازنگری)", re.I)` at its start as no act. `decide` asks again when `uncovered` or `toothless` is not empty, still at most once, and keeps the second draft only when neither list grew. Text for `prompts.DECISION`, after the sentence on `covers`:

> then: the act that follows on that day, with its amount; "look again" is not an act. false_alarm: how likely the sign is to appear although this decision is right, with its ground; where computed trade odds are given, use them. A sign that will probably appear anyway is a poor sign: choose another threshold. lock: what makes the act happen, the strongest that this person really has: it runs by itself, another person decides, or a dated appointment, which is weak and is called weak. Where only a weak lock exists and the possible loss is large, the size is one step smaller.

  `ANSWER_STAND` gains: `Give each sign in reverses with its date, its act and its lock, and say when a sign often appears by chance.`
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Give every reversal sign an act, a false-alarm chance and a lock`.

### Task 3: The order of the page and a cold reader

**Files:** Modify `council/prompts.py` (`ANSWER`, new `READER`), `council/engine.py` (`READER`, `cold_read`, `write_answer`, `edit_answer`); test `review/test_thinking.py`.

**Interfaces:**
- Produces: `Engine.cold_read(text: str, must_cover: list[str] = ()) -> str`, lines for the editor, `""` when nothing is missing; `edit_answer(text, odds="", meeting="", reader="")`.
- Schema: `READER = {"purpose": "str", "first_act": "str", "by": "str", "stop_sign": "str", "stop_act": "str", "surprise": "str", "covers?": [{"item": "int", "passage": "str"}]}`.

- [ ] **Step 1: Write the failing tests**
  - `test_the_reader_sees_the_answer_and_nothing_of_the_research`: the context of the `READER` call holds the question and the answer, and not the text of a stored verdict nor of the decision.
  - `test_what_the_reader_could_not_find_reaches_the_editor`: reply with `by="not stated"`; the `EDITS` context contains `A reader who saw only the answer could not find: the date of the first act`.
  - `test_a_passage_that_is_not_in_the_answer_counts_as_absent`: `must_cover=["the notice period", "the deposit"]`, passages: one that stands in the text for item 1, one that does not for item 2; the result names `the deposit` and not `the notice period`.
  - `test_the_answer_is_edited_when_the_reader_fails`: `READER` raises `EngineError`; the editor is still asked and the answer returned.
- [ ] **Step 2: Run them.** Expected: `AttributeError: READER`.
- [ ] **Step 3: Implement.** Tier `cheap`. For a pure forecast (`is_forecast`) only `must_cover` is checked. The lines also give the reader's understanding of the first act and the stop sign, headed `What that reader understood; correct the text where this differs from DECISION`. `prompts.READER`:

> You are handed an advice written for someone else, and nothing besides it. Say what a person who follows it would do. Answer from the text only and write "not stated" where it does not say.
>
> - purpose: what the advice is meant to achieve.
> - first_act: the first thing to do, with its amount.
> - by: the date by which it is to be done.
> - stop_sign: what would make the person stop or turn back.
> - stop_act: what the person then does.
> - surprise: the point in the text that you did not expect or could not follow.
> - covers: for each numbered item of the list, when there is one, the item and a passage copied word for word from the text that covers it. Leave out an item that no passage covers.

  Paragraph for `prompts.ANSWER`, before "How the text is written", used only when `is_forecast` is false (as `ANSWER_ORDER`):

> Where the advice is something to do, it comes in this order: what it is for, in one sentence; one first act with verb, amount and date; at most two later acts, each with the condition that starts it and, where one exists, the thing already running that it attaches to; what is normal in the first days, bad news included; the signs that turn it round, each with its act; and how to repair a missed step. Name one common piece of advice that does not fit this person, and why. A number is given on one base throughout, the absolute figure first, and a range says whether it was measured, computed or judged.
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Order the advice for action and let a cold reader check it`.

### Task 4: An expectation written before the research

**Files:** Modify `council/engine.py` (`BEFOREHAND`, `beforehand`, `sign_checks`, `_run`, `expand`, `intent_text`), `council/prompts.py`; test `review/test_thinking.py`.

**Interfaces:**
- Produces: `Engine.beforehand() -> dict` (stored: kind `beforehand`, title `Beforehand`; `{}` in the quick tier); `Engine.sign_checks() -> list[tuple[str, dict]]`, at most 3 proposals with operator `footprints` and lens `Expected signs`.
- Schema: `BEFOREHAND = {"usual_answer": "str", "usual_points": ["str"], "signs": [{"sign": "str", "question": "str"}], "must_cover": ["str"], "also_matters": ["str"]}`.

- [ ] **Step 1: Write the failing tests**
  - `test_the_expectation_reads_the_question_only`: run opened with context `I want to keep the shop.`; the `BEFOREHAND` context does not contain it.
  - `test_the_usual_answer_stays_sealed`: `usual_answer="SEALED-1"`, `usual_points=["SEALED-2"]`; run to the end; no context before the `INSIGHT` call (Task 5) contains `SEALED`. Until Task 5 exists the assertion covers every call.
  - `test_expected_signs_become_proposals_for_the_same_places`: 5 signs give 3 proposals, and the number of needs stays within `_room`.
  - `test_objectives_are_marked_as_not_stated`: `intent_text()` contains `Often matters to people in this position, not stated by the owner:` and the items. It is `""` for an old run without an intent.
  - `test_a_resumed_run_does_not_ask_twice`.
- [ ] **Step 2: Run them.** Expected: `AttributeError: BEFOREHAND`.
- [ ] **Step 3: Implement.** Tier `strong`; called through `_safe` in `_run` right after `open()`, never in `resume` or `_revise`. `prompts.BEFOREHAND`:

> Before any research starts, write down what is to be expected. The council compares its findings with this list later, so that it notices what it did not find and does not present the well-known as news. You have general knowledge only; say what is usual, not what is true here.
>
> - usual_answer: the answer that a well-read adviser would give today without research, in two or three sentences.
> - usual_points: up to 8 points that such an adviser would make.
> - signs: up to 4 things that should be observable now if the usual answer holds, each with sign and question: a question that public sources can answer and that carries no detail of the person.
> - must_cover: up to 8 things that a complete answer to this question contains, each short and specific enough to be ticked off.
> - also_matters: objectives of a person in this position that the question does not name. People list fewer than half of what matters to them, so give at least five.
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Write down what is to be expected before the research starts`.

### Task 5: The insight gate

**Files:** Modify `council/engine.py` (`INSIGHT`, `insight_gate`, `_run`, `_revise`, `write_answer`), `council/prompts.py`; test `review/test_thinking.py`.

**Interfaces:**
- Consumes: `beforehand()` of Task 4; `cold_read(..., must_cover)` of Task 3.
- Produces: `Engine.insight_gate(integration: dict | None) -> dict | None`: the same integration, each judged finding with `new: bool`, new ones first, and `usual_view_stands: bool` (every finding judged, none new). Stored: kind `integrator`, title `Insight gate`.
- Schema: `INSIGHT = {"findings": [{"n": "int", "known": "bool", "carrier": "str", "changes": "str", "swap_true": "bool"}]}`.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_finding_is_new_only_when_all_four_hold(self):
    good = dict(known=False, carrier="clause 7 of the lease", changes="the date of leaving", swap_true=False)
    rows = [good, dict(good, known=True), dict(good, carrier="none"), dict(good, changes="none"), dict(good, swap_true=True)]
    done = self.gate(rows)                       # five findings f1..f5, judged in this order
    self.assertEqual([(f["finding"], f["new"]) for f in done["non_obvious"]],
                     [("f1", True), ("f2", False), ("f3", False), ("f4", False), ("f5", False)])
    self.assertFalse(done["usual_view_stands"])
```
  - `test_no_new_finding_is_a_valid_result`: all `known`: every finding is still there, `usual_view_stands` is true.
  - `test_a_judgement_of_an_unknown_finding_changes_nothing`: `n` of 0, 9 and a repeated 1: only the first judgement of finding 1 counts, the others have no key `new`.
  - `test_an_older_run_is_revised_without_the_gate`: no `Beforehand` stored: no `INSIGHT` call, the integration reaches the writer unchanged.
  - `test_the_required_items_reach_the_reader`: `must_cover` of the stored expectation is in the `READER` context.
- [ ] **Step 2: Run them.** Expected: `AttributeError: INSIGHT`.
- [ ] **Step 3: Implement.** Tier `mid`. Runs once after `integrate`; without a stored expectation it returns the integration as it is. `_revise` reads `Insight gate` back before the plain integration. `prompts.INSIGHT`:

> Each numbered finding below was put forward as something a well-read person would not already know. Beside them stands a list written before the research: what a well-read adviser would have said anyway. Judge each finding once, as it is worded. It is a normal result that none is new.
>
> - n: the number of the finding.
> - known: true when the earlier list already says it, also in other words.
> - carrier: the fact of this case on which it rests, or "none".
> - changes: what would be different without it in the choice, its size, its timing or its safeguard, or "none".
> - swap_true: true when the sentence would read just as true about another person's case.

  `ANSWER_NEW`, added to the writer's brief when the gate ran: `Only a finding marked new may be presented as something the reader would not expect. The others are used where they matter, as plain reasons. When usual_view_stands is true, say that the usual view holds here, and why that is worth knowing.`
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Call a finding new only when it passes four tests`.

### Task 6: Kinds of question that add moves

**Files:** Modify `council/engine.py` (`SHARPEN`, `KINDS`, `MOVES`, `kind_checks`, `open`, `expand`, `intent_text`), `council/prompts.py` (`SHARPEN`); test `review/test_thinking.py`.

**Interfaces:**
- Produces: `frame["kinds"]`, at most two names of `KINDS = ("diagnosis", "how_to", "proposal", "choice", "other_side", "forecast", "timing", "values", "direction", "fact_check")`; `frame["asked_need"]`; `Engine.kind_checks() -> list[tuple[str, dict]]`.

- [ ] **Step 1: Write the failing tests**
  - `test_an_unknown_kind_adds_nothing`: `kinds=["weather", "Diagnosis ", "timing", "how_to"]` gives `["diagnosis", "timing"]`; `["علت"]` gives `[]` and `kind_checks()` returns `[]` with no call.
  - `test_a_kind_never_removes_a_step`: the set of board operators asked for in `expand` is the same with `kinds=[]` and with `kinds=["fact_check"]`.
  - `test_a_kind_adds_proposals_and_no_places`: with `kinds=["diagnosis"]` the listing of `SELECT` contains the lens `Kind of question`; `room` is unchanged.
  - `test_the_need_behind_the_question_stays_out_of_searches`: `asked_need="SECRET NEED"` is in `intent_text()` and in no context of `EXPAND`, `SELECT`, `PLAN`, `OPTIONS` or `REDTEAM`.
- [ ] **Step 2: Run them.** Expected: `AttributeError: KINDS`.
- [ ] **Step 3: Implement.** `kind_checks` asks one `mid` call per kind that has a move, with `prompts.EXPAND` and the text of `MOVES` as `help`, and returns `("practitioner_method", need)` with the lens `Kind of question`; none in the quick tier. `MOVES`:

```python
MOVES = {
    "diagnosis": "what was observed, by whom, when and how much, and what is not affected, before any cause; then candidate causes taken from a "
                 "manual, a register or past cases of this kind, one unlikely cause that would be costly to miss, and the one fact that separates the leading two",
    "how_to": "what the goal itself serves, which other means reach it, what already runs in such a case that the step can be attached to, and where "
              "people who tried this usually got stuck",
    "other_side": "what the other party has said, done and signed in comparable cases, the rules, deadlines and incentives that bind it, and what it did "
                  "when nothing was agreed",
    "timing": "what waiting costs for each week or month, what would become known by waiting, and the observable sign that ends the wait",
    "fact_check": "the original record behind the claim, who first stated it, and which conditions were lost on the way",
}
```
  Lines for `prompts.SHARPEN`:

> - kinds: one or two words for what is being asked: diagnosis (why something happens), how_to (how to reach a goal), proposal (whether to do one named thing), choice (between named options), other_side (a rival, a dispute or a negotiation), forecast, timing (now or later), values (which of two duties or goods weighs more), direction (what to work on at all) or fact_check (whether a claim is true).
> - asked_need: what the person needs the answer for, in one sentence. Where the question rests on a cause or a label that nobody has shown, name it here as assumed. The question is still answered as it was asked.
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Let the kind of question add research moves`.

### Task 7: Actors from what they said and did

**Files:** Modify `council/prompts.py` (`ACTOR`); test `review/test_thinking.py`.

- [ ] **Step 1: Write the failing test** `test_an_actor_is_rebuilt_from_its_record`: `prompts.ACTOR` does not contain `first person` nor `Take the place`, contains `guess:`, and names every key of `engine.DESK`.
- [ ] **Step 2: Run it.** Expected: FAIL on `first person`.
- [ ] **Step 3: Replace the first paragraph and the last field.** The other fields stay word for word.

> Reconstruct this actor from its record in the material: what it has said, what it has done, the rules and deadlines that bind it, and what it gains or loses. Do not imagine how you would feel in its place; people who do that judge others slightly worse than those who look at the record. The council uses the result to see how the actors will answer one another and what each has reason to conceal.
>
> - likely_moves: its most likely next moves, each with the statement, act or rule on which it rests, and with the earliest date where the evidence gives one. A move without such a ground begins with "guess:".
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Rebuild each actor from its record instead of its imagined view`.

### Task 8: Origins behind each finding

**Files:** Modify `council/engine.py` (`_origin_key`, `board_text`); test `review/test_thinking.py`.

**Interfaces:**
- Produces: `_origin_key(row: dict) -> str`; in `board_text` the line `N rows from M origins` under each need with evidence.

- [ ] **Step 1: Write the failing tests**

```python
def test_one_origin_in_several_spellings_counts_once(self):
    names = ("Reuters", "reuters ", "The Reuters", "Reuters (via MSN)", "World Bank")
    self.assertEqual(len({engine._origin_key(dict(origin=n, url="https://a.org/x")) for n in names}), 2)
    self.assertEqual(engine._origin_key(dict(origin="", url="https://www.a.org/x")), engine._origin_key(dict(origin=None, url="https://a.org/y")))
```
  - `test_the_board_shows_rows_and_origins`: three rows, two of one origin: the text holds `3 rows from 2 origins`; with `public=True` a private need is still left out.
- [ ] **Step 2: Run them.** Expected: `AttributeError: _origin_key`.
- [ ] **Step 3: Implement** with `web_mcp.normalize`, `casefold`, brackets and their content removed, punctuation and a leading `the` dropped, and `_host(url)` without `www.` for an empty name. Computed rows are not counted. `prompts.VERDICT` gains under `confidence`: `Several rows from one origin count as one.` `prompts.DECISION` gains: `A finding with many rows and one origin rests on one source.` The scorer is not touched.
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Show how many origins stand behind each finding`.

### Task 9: Two figures at once, and the figures nearest to a turn

**Files:** Modify `council/calc.py` (`study`, new `fragile`), `council/engine.py` (`case_model` text); test `review/test_thinking.py`.

**Interfaces:**
- Produces: `study()` returns also `pair: dict(first, second, second_at, flips_at, already) | None`; `calc.fragile(request, rows, question) -> list[dict(name, value, flips_at, change)]`, sourced inputs only, smallest `abs(change)` first, at most 3, `change` between -0.5 and 0.5.

- [ ] **Step 1: Write the failing tests** on `gain = offer - rent * months`, threshold 0, rent 45 from row 1, offer 300 (0 to 600) and months 6 (3 to 9), all in millions:

```python
def test_the_second_assumption_moves_the_turning_point_of_the_first(self):
    pair = calc.study(REQUEST, ROWS, "")["pair"]
    self.assertEqual((pair["first"], pair["second"], pair["second_at"], pair["already"]), ("offer", "months", 9.0, True))
    self.assertAlmostEqual(pair["flips_at"], 405.0, places=3)

def test_a_sourced_figure_close_to_the_turn_is_named(self):
    found = calc.fragile(REQUEST, ROWS, "")
    self.assertEqual([f["name"] for f in found], ["rent"])
    self.assertAlmostEqual(found[0]["flips_at"], 50.0, places=3)
    self.assertAlmostEqual(found[0]["change"], 1 / 9, places=3)
```
  - `test_no_threshold_or_one_assumption_gives_no_pair`: `pair is None`; `fragile` returns `[]` without a threshold, for an input of value 0, and when the result stands on the threshold.
- [ ] **Step 2: Run them.** Expected: `KeyError: 'pair'`.
- [ ] **Step 3: Implement.** Move the bisection of `study` into `_flip(at, low, high, threshold) -> float | None` and use it three times. The bad end of the second assumption is the one at which the result lies further toward the other side of the threshold. `already` is true when the answer has turned at that end with the first assumption at its own value. `case_model` adds one line: `When months is at 9 as well, the answer already changes; offer would have to pass 405 to turn it back.` or, when not `already`, `When X is at Y as well, the answer changes when Z passes W.`
- [ ] **Step 4: Run the tests and the gate.** The stored text of older case models does not change.
- [ ] **Step 5: Commit** `Show where two assumptions together turn the answer`.

### Task 10: A second reading of the figures that decide

**Files:** Modify `council/engine.py` (`REREAD`, `second_reading`, `case_model`, `_run`), `council/prompts.py`; test `review/test_thinking.py`.

**Interfaces:**
- Consumes: `calc.fragile` of Task 9.
- Produces: `case_model` stores `sources: {input name: dict(need, url, claim)}` for sourced inputs; `Engine.second_reading() -> str`, text for the chair, the writer and the editor, appended to `case` in `_run`; `""` without a conflict. Stored: kind `second_reading`, title `Second reading`, with every reading.
- Schema: `REREAD = {"found": "bool", "value?": "float", "unit": "str", "whom": "str", "period": "str", "quote": "str"}`.

- [ ] **Step 1: Write the failing tests** (`web_mcp` is already patched by `EngineCase`)
  - `test_the_second_reader_is_not_shown_the_first_value`: the `REREAD` context holds the meaning of the input and the page, and neither the case value beside it nor the first claim. The page itself may contain the figure.
  - `test_a_different_figure_is_shown_and_not_applied`: value 45, reading 54 with a quote that stands on the page: the text names both figures and the address; the stored case model is unchanged.
  - `test_the_same_figure_in_another_unit_is_no_conflict`: 4,200,000 against `4.2 million`, 0.12 against `12%`: `""`.
  - `test_an_unproved_reading_is_ignored`: a quote that is not on the page, `found=False`, or a page that cannot be fetched: `""`, and no error ends the run.
  - `test_an_owner_file_and_a_revision_are_not_reread`: an `owner://` source, and a run with `progress["revision"]`: no call, no fetch.
- [ ] **Step 2: Run them.** Expected: `AttributeError: REREAD`.
- [ ] **Step 3: Implement.** At most 3 inputs; `self.fetch` with the need of the row; tier `cheap`. The quote must stand on the page and the value in the quote; agreement is `calc._stands_in(case value, quote)`. Text: `SECOND READING, by a reader who was not shown the first figure: {name} stands at {a} in the case model; the same page was read as {b} {unit} for {whom}, {period} ({url}). Settle which one the case needs, or say that the advice depends on it.` `prompts.REREAD`:

> Find one figure in this page and say exactly what it is. Someone else has read the same page; you are not told what they found, so that yours is a separate reading.
>
> What is sought: {meaning}
>
> - found: false when the page does not give it. Then the text fields hold "none".
> - value: the figure as a plain number in the unit you name.
> - unit, whom and period: its unit, whom or what it covers, and the date or period it belongs to.
> - quote: the passage that holds it, copied word for word.
- [ ] **Step 4: Run the tests and the gate.**
- [ ] **Step 5: Commit** `Read the figures that decide a second time, blind`.

### Task 11: A frozen copy of the advice, and the documents

**Files:** Modify `council/engine.py` (`freeze`, `_run`), `council/board_mcp.py` (`engine_jobs`), `skills/strategy-council/references/method.md`, `tools/webui/README.md`, `docs/qa/score-80-plan.md`; test `review/test_thinking.py`.

**Interfaces:**
- Produces: `Engine.freeze(decision, forecast, register) -> None`, one analysis of kind `frozen`, title `Advice as given`, body `dict(at, code, decision, size, signs, assumptions, base_rate, market)`; `code` is the first 12 hex digits of the SHA-256 of `engine.py`, `committee.py` and `prompts.py`. `engine_jobs()` returns also `signs_due: list[dict(run_id, sign, by, then)]`, at most 5, newest run first.

- [ ] **Step 1: Write the failing tests**
  - `test_the_advice_is_frozen_without_a_model_call`: a finished run holds one `frozen` row with the decision's signs; the count of model calls does not rise; a revision adds a second row and keeps the first.
  - `test_only_signs_with_a_past_date_are_due`: `by` of yesterday, tomorrow and `soon`: one is listed.
- [ ] **Step 2: Run them.** Expected: `AttributeError: freeze`.
- [ ] **Step 3: Implement.** Add to the method reference: when `signs_due` is not empty, the chair may ask once, in one message: was the first act done, did the sign appear, was its act carried out, what happened. The replies go back with `engine_answer` only when they change the advice. Describe the new steps in one paragraph each in the README and the QA plan, with their limits.
- [ ] **Step 4: Run the tests, the gate, and** `python3.12 -B tools/eval/desk_replay.py`. Expected: largest shown 5, as before.
- [ ] **Step 5: Commit** `Freeze the advice as given and list signs that are due`.

### Task 12: The comparison (waits for the owner's word)

It replaces Task 13 of `2026-12-23-question-desk-and-council-method.md`: one set of runs answers both.

- [ ] **Step 1: Ask the owner for consent and state the cost.** Bench: about ten calls a replay with a stored meeting, about 35 without, for the old and the new version, and the judge. Whole runs: the last three took 375, 397 and 592 calls.
- [ ] **Step 2: Measure the noise.** Rate one stored answer three times with `tools/eval/score.py`. The spread of each rated criterion is the smallest difference that counts.
- [ ] **Step 3: Bench.** Replay the gold, lease, kidney and war runs with the commit before Task 2 and with the head, `--drop decision,integrator`. Give the bench of the new version a stored expectation by calling `beforehand()` on the copy first. Compare each pair with `ab_judge.py`, both orders. Write down the first act, size and side of each version.
- [ ] **Step 4: Decide.** A change that loses, or that changes the advice without a new fact, is taken out. It is not tuned until it wins.
- [ ] **Step 5: Whole runs**, on the owner's word for this step alone: the same four questions, scored as before, with a hand check of the second readings and of the origin counts of one run.
- [ ] **Step 6: Write the results**, also the bad ones, into `docs/qa/score-80-plan.md` and commit.

## Order and stopping points

Tasks 1 to 3 stand alone and hit the weakest rated aspect, actionability. Tasks 4 and 5 belong together. Tasks 6 to 8 are independent of each other. Task 10 needs Task 9. The work can stop after any task with a working system.
