# Question Desk and Council Method Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The council puts at most three questions to its owner before a run and two during it, settles or assumes every other open point in writing, applies an answer only to the work that depends on it, and gains six additions to its method: the owner's intent in the frame, options tested against marks set in advance, one register of assumptions with signs, a blind answer, evidence for a change of mind, and a wording rule.

**Architecture:** One new module, `council/asking.py`, owns every point that could go to the owner. Steps raise points into a new board table, `points`; a gate at two fixed moments classifies them with one model call and decides by code. An answer enters through the existing inbox as the owner's evidence. Every method addition is a new step or a new optional field beside what exists.

**Tech Stack:** Python 3.12 standard library, sqlite3 (the board), `unittest` with the fake model of `review/test_engine.py`, pyflakes.

**Spec:** `docs/superpowers/specs/2026-12-23-question-desk-and-council-method-design.md`. The evidence behind it: `reports/Question desk and strategy team methods.md`.

## Global Constraints

- Additive only. No existing table, column, board action, analysis kind, score criterion, prompt rule or test assertion is removed. Where an existing test changes, the task names the line and the reason.
- No live model call, no live run and no scoring run in Tasks 1 to 12. Every test uses `FakeModel` or `mock.patch.object(eng.model, "ask", ...)`. Task 13 waits for the owner's word.
- Limits, as the spec fixes them: `START_CARDS = 3`, `RUN_CARDS = 2`, `CLOSING_LINES = 5`, at most 40 points a run. Under `questions="more"`: 5 before, 3 during. Under `questions="never"`: none.
- No card after half of the run's time. The gate and the draft case model are skipped when less than 15% of the call budget is left.
- Privacy. What the owner said or supplied (`frame["owner_said"]`, `frame["intent"]`, a card's answers, an answer file, the blind answer's text) is shown only to steps whose output never becomes a web query: the gate, the case model, the chair of the meeting, the rankers of options, the blind answer, the red team's ruling, the writer and the editor. A run that holds a file of the owner offers no point to research.
- Prompts live in `council/prompts.py` and keep its voice: plain sentences, every reply field named in its instruction, every `{name}` filled by the caller, none of the words MUST, NEVER, ALWAYS, CRITICAL, IMPORTANT (`review/test_prompts.py` refuses them).
- What a run teaches later runs is a fixed code in `prompts.WEAKNESSES`, never free text.
- New code follows `council/committee.py`: module functions that take `eng`. `asking.py` imports `_similar` from `council.engine` inside the function that needs it, because `engine` imports `asking`.
- Need ids are text (`"n" + 8 hex digits`); point ids are integers.
- **The gate before every commit.** Run it from the repository root. It takes about a minute, prints no line that starts with `FAILED`, counts at least the 619 tests of the start (2026-12-23), and pyflakes adds nothing to the five lines about unused imports that it prints today:

```bash
export TMPDIR="$(cd "${TMPDIR:-/tmp}" && pwd -P)" PYTHONPATH=review:.
logs="$(mktemp -d)"
ls review/test_*.py | xargs -n1 basename | sed 's/\.py$//' | xargs -P 6 -I{} sh -c 'python3.12 -B -m unittest {} >"$0/{}.log" 2>&1 || echo "FAILED {}  $0/{}.log"' "$logs"
cat "$logs"/*.log | awk '/^Ran [0-9]+ test/{n+=$2; g++} END{print g " modules, " n " tests"}'
uvx -q pyflakes council tools review
```

- Use `python3.12`; the system's `python3` is 3.9. On macOS `TMPDIR` lies behind a link, and 19 tests of the installer refuse a linked folder, so the first line of the gate resolves it. A single test class runs with `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.DoorTests -v`.
- Commits go to `qa/story-audit` and are pushed, one per task, with the message given in the task.

## Review Focus

Inputs that the spec implies and that are most likely to bite, each pinned by a test in the task that owns the code:

1. The gate's model names a point that does not exist, names one twice, or says a point is the same as itself: nothing else changes and the run goes on (Task 3, `test_a_reply_about_unknown_or_repeated_points_changes_nothing_else`).
2. The owner answers a card twice, answers a point of another run, or picks a choice that the card does not have: the second answer replaces the first, the other two are refused by name, and a refused reply writes nothing (Task 5, `test_an_answer_is_written_to_the_inbox_and_a_wrong_one_is_refused`).
3. The same point comes back in Persian with other spacing or a half-space: it is merged (Task 2, `test_a_point_is_raised_once_however_it_is_worded`).
4. The case cannot be computed, so there is no draft case model: the gate still judges by the answers alone and asks no numeric card (Task 3, same test as 1, and `test_a_run_that_holds_a_file_of_the_owner_offers_nothing_to_research`).
5. A run that was opened before this change, with no `owner_said`, no intent and no points, is concluded, resumed or revised: no error, and the answer keeps its present closing list (Task 4, `test_the_writer_gets_the_block_and_an_old_run_keeps_its_list`; Task 7).

## Files

| File | Responsibility | Change |
|---|---|---|
| `council/asking.py` | the question desk: door, gate, close, answers, register | create |
| `council/board.py` | table `points`, three actions, counts in the published state; a revision may finish a run again | modify |
| `council/engine.py` | writers go through the desk; draft case model; gate, close and revision in the run; an interrupted revision is not resumed as research; intent; options; blind answer | modify |
| `council/committee.py` | first figures in the count; signs that cover assumptions; the rival reading | modify |
| `council/prompts.py` | `GATE`, `ANSWER_POINTS`, `OPTIONS`, `RULE`, `RANK`, `CHALLENGER` and additions to `SHARPEN`, `DECISION`, `FINAL`, `EDIT`, `WEAKNESSES` | modify |
| `council/board_mcp.py` | tools `owner_cards` and `engine_answer`; `questions` on `engine_start`; cards in `engine_wait` | modify |
| `tools/webui/relay.py` | the desk's part of the live line | modify |
| `tools/eval/desk_replay.py` | replay over stored runs, no model | create |
| `skills/strategy-council/references/method.md`, `skills/strategy-council/SKILL.md`, `hermes/SOUL.md` | at most three cards, through the tool | modify |
| `review/test_asking.py` | tests of the desk and of the method additions | create |
| `review/test_board.py`, `review/test_engine.py`, `review/test_desks.py`, `review/test_prompts.py`, `review/test_relay.py` | added tests and fake replies | modify |

---

## Phase 1: the question desk

### Task 1: The board keeps points

**Files:**
- Modify: `council/board.py` (`SCHEMA`, `_publish` near line 1043, `ACTIONS` near line 1060)
- Test: `review/test_board.py` (class `BoardTests`)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `board.POINT_KINDS = ("goal", "limit", "risk", "fact", "authority", "world", "supply")`
  - `board.POINT_STATUSES = ("raised", "settled", "assumed", "listed", "asked", "answered", "expired", "withdrawn")`
  - `board.POINT_RUNGS = ("merged", "said", "found", "research", "same_advice", "undoable", "not_owner", "over_budget", "late", "bad_card", "owner")`
  - `board.handle("point", dict(run_id, kind, text, needs=[str], source, status="raised", rung=None, options=None, input=None, flips_at=None, unit=None, sign=None)) -> dict(point_id=int)`
  - `board.handle("points", dict(run_id, status=None)) -> dict(points=[dict], counts=dict)`; a point is `dict(id, run, kind, text, needs, options, input, flips_at, unit, sign, source, status, rung, answer, created, closed)` with `needs` and `options` decoded; ordered by id.
  - `board.handle("point_update", dict(run_id, point_id, **changes)) -> dict(point=dict)`; `changes` may hold only `kind, needs, options, input, flips_at, unit, sign, status, rung, answer`.
  - `board.point_counts(db, run_id) -> dict(raised, settled, assumed, listed, for_owner, answered)`: `raised` is every point of the run, `settled` is `settled` plus `withdrawn`, `for_owner` is `asked` plus `expired`. `_publish` adds it to the published state under `points`.

- [x] **Step 1: Write the failing tests**

```python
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
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_board.BoardTests -v`
Expected: both new tests fail with `KeyError: 'point'`.

- [x] **Step 3: Add the table and the three actions**

Add to `SCHEMA`:

```sql
CREATE TABLE IF NOT EXISTS points (id INTEGER PRIMARY KEY, run TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL,
  needs TEXT NOT NULL DEFAULT '[]', options TEXT, input TEXT, flips_at REAL, unit TEXT, sign TEXT, source TEXT,
  status TEXT NOT NULL DEFAULT 'raised', rung TEXT, answer TEXT, created TEXT NOT NULL, closed TEXT);
```

`add_point(db, request)`, `list_points(db, request)`, `update_point(db, request)` and `point_counts(db, run_id)`, registered in `ACTIONS` as `point`, `points`, `point_update`. Text passes `_text(..., 300)`. `closed` is set when the status is anything but `raised` or `asked`, and cleared when it returns to one of them. `add_point` and `update_point` call `_publish`. Messages, as the tests pin them: `kind must be one of ...`, `A run holds at most 40 points`, `unknown point`, `<field> cannot be changed`.

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_board -v`
Expected: `OK`.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/board.py review/test_board.py
git commit -m "Keep the points that could go to the owner on the board"
```

### Task 2: One door; the three writers go through it

**Files:**
- Create: `council/asking.py`, `review/test_asking.py`
- Modify: `council/engine.py` (import line 32; `open()` line 467; `ask_owner()` line 729; `estimate()` line 1276)

**Interfaces:**
- Consumes: Task 1's actions.
- Produces, in `council/asking.py`:

```python
START_CARDS, RUN_CARDS, CLOSING_LINES = 3, 2, 5
MORE = dict(start=5, run=3)                    # the limits when the owner asked for more questions
MODES = ("never", "vital", "more")
OWNER_KINDS = ("goal", "limit", "risk", "fact", "authority")

def raise_point(eng, text: str, kind: str = "fact", needs: tuple = (), source: str = "", input: str | None = None) -> int | None
def supply(eng, need: dict) -> int | None
def points(eng, status: str | None = None) -> list[dict]
def summary(eng) -> dict                        # the board's counts
```

  - `raise_point` cuts the text to 300 characters and returns `None` for an empty one. A text that `_similar` matches to any point of the run, in any state, adds `needs` to that point and returns its id. A `supply` point is stored as `listed`, a `world` point as `assumed` with rung `not_owner`, every other kind as `raised`. A refused 41st point returns `None` after `eng.note_error("point", exc)`. It calls no model.
  - `supply` files one `supply` point per need: text `need["question"]`, needs `[need["id"]]`, source `"estimate"`.
  - `Engine.open()` keeps `context[:8000]` as `frame["owner_said"]` before the frame is saved, and raises a point (source `"open"`) for each of `owner_facts[:5]`. It still writes its one `owner_request` note.
  - `Engine.ask_owner()` raises a point (source `"select"`) for each new fact and still writes its note.
  - `Engine.estimate()` calls `asking.supply(self, need)` in place of writing an `owner_request` note. Its line in the route log stays.

- [x] **Step 1: Write the failing tests** (`review/test_asking.py`)

```python
"""The question desk: what may reach the owner, and what the council settles or assumes itself. No model is called."""
from datetime import timedelta
import json
from pathlib import Path
import unittest
from unittest import mock

from council import asking, board, engine, web_mcp
from test_engine import EngineCase, FakeModel, PAGE

TWO = [dict(label="keep (assumed)", leads_to="stay"), dict(label="exit", leads_to="leave")]
SAME = [dict(label="yes (assumed)", leads_to="stay"), dict(label="no", leads_to="Stay ")]


class DeskCase(EngineCase):
    def start(self, context="", **frame):
        self.eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        self.eng.open("The rent is 45 million a month. Stay or leave?", "standard", 60, context)
        self.eng.frame.update(frame)
        return self.eng

    def need(self, title="cost"):
        need_id = board.handle("add_need", dict(run_id=self.eng.run_id, title=title, question="What does leaving cost?", serves="s", changes_if="c",
                                                decisive=True, value=0.9, uncertainty=0.9))["need_id"]
        return next(n for n in self.eng.open_needs() if n["id"] == need_id)


class DoorTests(DeskCase):
    def test_a_point_is_raised_once_however_it_is_worded(self):
        eng = self.start()
        first = asking.raise_point(eng, "What does clause 7 of the lease say?", needs=("n1",), source="open")
        again = asking.raise_point(eng, "  what does clause 7 of the LEASE say  ", needs=("n2",), source="select")
        persian = asking.raise_point(eng, "اجاره‌نامه بند ۷ چه می‌گوید؟")
        self.assertEqual((again, asking.raise_point(eng, "اجاره نامه بند ۷ چه می گوید؟")), (first, persian))
        self.assertIsNone(asking.raise_point(eng, "   "))
        self.assertEqual([(p["id"], p["needs"], p["source"]) for p in asking.points(eng)], [(first, ["n1", "n2"], "open"), (persian, [], "")])

    def test_what_the_owner_said_is_kept_and_the_facts_asked_at_the_start_are_points(self):
        reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), owner_facts=["What does clause 7 of the lease say?", "How much cash is in reserve?"])
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(eng.model, "ask", return_value=reply):
            eng.open("Stay or leave?", "standard", 60, "I want to keep the shop. Reserve: six months.")
        self.assertEqual(eng.frame["owner_said"], "I want to keep the shop. Reserve: six months.")
        self.assertEqual([(p["text"], p["source"], p["status"]) for p in asking.points(eng)],
                         [("What does clause 7 of the lease say?", "open", "raised"), ("How much cash is in reserve?", "open", "raised")])
        self.assertEqual(asking.summary(eng), dict(raised=2, settled=0, assumed=0, listed=0, for_owner=0, answered=0))
        self.assertNotIn("keep the shop", eng.board_text(public=True) + eng.digest(public=True) + eng.measured_text())

    def test_a_question_that_selection_passes_on_is_a_point_and_keeps_its_note(self):
        eng = self.start()
        eng.ask_owner(["What does clause 7 of the lease say?", " "])
        eng.ask_owner(["What does clause 7 of the lease say?"])
        self.assertEqual([p["source"] for p in asking.points(eng)], ["select"])
        self.assertEqual(eng.frame["owner_facts"], ["What does clause 7 of the lease say?"])

    def test_a_gap_becomes_one_line_for_documents_and_no_note_on_the_board(self):
        eng = self.start()
        need = self.need()
        with mock.patch.object(eng, "_log_quiet") as log:
            eng.estimate(need)
            eng.estimate(need)
        self.assertEqual([(p["kind"], p["text"], p["needs"]) for p in asking.points(eng, "listed")], [("supply", "What does leaving cost?", [need["id"]])])
        self.assertIn(mock.call(need, 7, "method:owner", "partial", "listed as an owner request"), log.call_args_list)
        db = board.connect()
        notes = db.execute("SELECT COUNT(*) FROM analyses WHERE run=? AND kind='owner_request'", (eng.run_id,)).fetchone()[0]
        db.close()
        self.assertEqual(notes, 0)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking -v`
Expected: `ImportError: cannot import name 'asking' from 'council'`.

- [x] **Step 3: Write `council/asking.py` with the four functions above, and change the three writers**

The module's docstring says what the desk is for, in two sentences. `points()` and `summary()` read the board action `points`.

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_engine.MapTests test_engine.CaseDepthTests -v`
Expected: `OK`. The existing test `test_proposals_without_room_come_back_and_a_question_for_the_owner_goes_to_the_owner` still finds exactly one `owner_request` note.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/asking.py council/engine.py review/test_asking.py
git commit -m "Send every request to the owner through one door, and list gaps once"
```

### Task 3: The gate

**Files:**
- Modify: `council/asking.py`, `council/prompts.py` (new `GATE`), `council/engine.py` (`case_model()` line 1464; `_run()` after `self.examine()` near line 1906; `open()`, `run()`, `_run()` and `main()` for `questions`)
- Test: `review/test_asking.py`, `review/test_engine.py` (`FakeModel.reply`, `CaseDepthTests`), `review/test_prompts.py` (`calls()`)

**Interfaces:**
- Consumes: `raise_point`, `points`, the board actions.
- Produces:

```python
GATE = {"points": [{"id": "int", "kind": "str", "said?": "str", "found?": "str", "researchable": "bool", "undoable": "bool",
                    "sign?": "str", "input?": "str", "same_as?": "int", "options": [{"label": "str", "leads_to": "str"}]}]}

def check_card(card: dict) -> list[str]                    # card: dict(text, options); [] when it may be shown
def numeric_options(value: float, flips_at: float, unit: str) -> list[dict]
def half_passed(eng) -> bool                               # more than half of the time between the run's start and its deadline is gone
def gate(eng) -> dict                                      # dict(asked=[id], assumed=[id], settled=[id])
```

  - `Engine.case_model(self, draft: bool = False, fresh: bool = False) -> str`. With `draft` the result is stored under the title `"Case model draft"` and the title `"Case model"` is neither read nor written. With `fresh` a stored `"Case model"` is ignored and replaced.
  - `Engine.open(self, question, tier, minutes, context="", questions="vital")` stores `frame["questions"]`; `Engine.run(..., questions="vital")` and `_run` pass it on; `main()` gains `--questions` with `choices=asking.MODES`.
  - `prompts.GATE`, used without `.format`.

**The gate's rules** (the order is the spec's table; code decides, the model only classifies):

1. If a draft case model is stored, raise a point (kind `fact`, source `"case_model"`, text `f"{name}: {meaning}"`, `input=name`) for each of its inputs whose `from` is `"assumption"`. The waiting points are those with status `raised`. With none waiting, return the empty result and call no model.
2. One call: `eng.model.ask("mid", prompts.GATE, GATE, context)`. The context holds the question, the resolution, `WHAT THE OWNER SAID` (`frame.get("owner_said", "")`), the waiting points as `id | text`, the titles of the answered needs, the draft's text and `eng.lessons_text()`. An `EngineError` is noted with `eng.note_error("gate", exc)` and ends the gate; the points stay waiting.
3. Take each reply item whose `id` is a waiting point, the first item for an id only, and stop at the first rule that applies:
   - `same_as` names another point of the run that this reply has not withdrawn: status `withdrawn`, rung `merged`, and its needs pass to that point.
   - `said`, with whitespace collapsed and case folded, stands in the owner's own text (the question, `owner_said`, and the claims of evidence rows whose address starts with `owner://`): `settled`, `said`, the quote kept as `answer`.
   - `found`, case folded, is the title of a need of the run whose status is `answered`: `settled`, `found`.
   - `researchable`, and `eng.owner_material() == 0`: `settled`, `research`, and `eng.backlog` gains `("assumptions", dict(lens="Case inputs", title=text[:150], question=text, serves=resolution[:500], changes_if="the result of the case model crosses its threshold", decisive=False, value=0.9 if the point has a flip value else 0.6, uncertainty=0.8))`.
   - The point's `input` (its own, or the reply's when it names an input of the draft) has a swing in the draft: with `flips_at` empty, `assumed`, `same_advice`; otherwise store `flips_at`, the draft's unit and `numeric_options(value, flips_at, unit)`. A point without such an input whose answers have fewer than two different `leads_to` (whitespace collapsed, case folded): `assumed`, `same_advice`; otherwise store the reply's `options`.
   - `undoable`: `assumed`, `undoable`, `sign` stored.
   - The reply's `kind` is stored; a kind outside `OWNER_KINDS`: `assumed`, `not_owner`.
4. Rank what is left: points with a flip value first, then by the largest `value * uncertainty` of their needs (0.5 without needs), then by id. If `half_passed(eng)`, all of them become `assumed`, `late`. Otherwise walk the ranking: a point whose card passes `check_card` becomes `asked`, `owner` until the limit is reached; one that fails becomes `assumed`, `bad_card`; the rest become `assumed`, `over_budget`. The limit is 0 for `never`, `RUN_CARDS` for `vital`, `MORE["run"]` for `more`, less the cards that the run has asked before.
5. `eng.save_state(cards=[dict(id=..., text=..., options=...) for each asked point])`.

`check_card` returns every problem that applies, in this order and wording: `"one question per card"` (more than one `?` or `؟` in the text), `"a card has two to four answers"`, `"every answer says what it leads to"` (an answer without a label or without `leads_to`), `"the answers lead to the same advice"` (fewer than two different non-empty `leads_to`, whitespace collapsed and case folded).

`numeric_options` returns two answers, first the side on which `value` lies: `dict(label=f"{side} {T} {unit} (assumed: {V})", leads_to="the advice as written")`, then `dict(label=f"{other} {T} {unit}", leads_to="the advice changes")`, with `side` `"below"` when `value < flips_at` and `"above"` otherwise, and numbers shown as `case_model()` shows them (`f"{x:,.0f}"` from 1,000, else `f"{x:.4g}"`).

In `_run()`, after `self.examine()` and only in round 1 with `self.budget_left() >= 0.15`: `self._safe(self.case_model, True)` and then `self._safe(asking.gate, self)`.

- [x] **Step 1: Write the failing tests** (append to `review/test_asking.py`, before the `__main__` lines)

```python
CASE = dict(
    request=dict(unit="toman", threshold=0.0, inputs=[
        dict(name="offer", value=300e6, low=0.0, high=600e6, meaning="what the landlord pays", **{"from": "assumption"}),
        dict(name="months", value=6.0, low=3.0, high=6.0, meaning="months until the lease ends", **{"from": "assumption"}),
        dict(name="rent", value=45e6, meaning="present rent", **{"from": "question"})]),
    result=dict(threshold=0.0, swings=[
        dict(name="offer", low=0.0, high=600e6, at_low=210e6, at_high=-390e6, flips_at=210e6),
        dict(name="months", low=3.0, high=6.0, at_low=-195e6, at_high=-90e6, flips_at=None)]),
    text="CASE MODEL, computed by the council's code: net cost of leaving early = -90,000,000 toman.\n")


class GateTests(DeskCase):
    def judge(self, eng, said):
        """A reply of the gate's model: `said` maps a point's text to the fields that differ from the plain case."""
        ids = {p["text"]: p["id"] for p in asking.points(eng)}
        plain = dict(kind="fact", researchable=False, undoable=False, options=TWO)
        return dict(points=[dict(plain, id=ids[text], **{k: ids[v] if k == "same_as" else v for k, v in fields.items()}) for text, fields in said.items()])

    def test_a_card_is_one_question_with_answers_that_differ(self):
        card = dict(text="Does the owner want to keep the shop at all?", options=TWO)
        self.assertEqual(asking.check_card(card), [])
        self.assertEqual(asking.check_card(dict(card, text="Keep the shop? And until when?")), ["one question per card"])
        self.assertEqual(asking.check_card(dict(card, text="مغازه را نگه می‌دارید؟ تا کی؟")), ["one question per card"])
        self.assertEqual(asking.check_card(dict(card, options=TWO[:1])), ["a card has two to four answers", "the answers lead to the same advice"])
        self.assertEqual(asking.check_card(dict(card, options=SAME)), ["the answers lead to the same advice"])
        self.assertEqual(asking.check_card(dict(card, options=TWO + [dict(label="later", leads_to="")])), ["every answer says what it leads to"])
        self.assertEqual(asking.numeric_options(300e6, 210e6, "toman"),
                         [dict(label="above 210,000,000 toman (assumed: 300,000,000)", leads_to="the advice as written"),
                          dict(label="below 210,000,000 toman", leads_to="the advice changes")])
        self.assertEqual(asking.numeric_options(0.04, 0.07, "a year")[0]["label"], "below 0.07 a year (assumed: 0.04)")

    def test_each_point_stops_at_the_first_test_that_settles_it(self):
        eng = self.start("The landlord offered nothing in writing. I can pay the rent from savings for six months.")
        need = self.need("cost")
        db = board.connect()
        db.execute("UPDATE needs SET status='answered' WHERE id=?", (need["id"],))
        db.commit()
        db.close()
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model draft", body=CASE)
        for text, kind in (("How long can the rent be paid from savings?", "fact"), ("What does leaving cost in fees?", "fact"),
                           ("What is the usual notice period in such leases?", "fact"), ("Would a small sign on the door be a problem?", "fact"),
                           ("Which bank holds the deposit?", "fact"), ("Will the central bank raise rates this quarter?", "fact"),
                           ("Does the owner want to keep the shop at all?", "goal"), ("Is the owner allowed to sublet?", "authority"),
                           ("What will the landlord pay for leaving?", "fact")):
            asking.raise_point(eng, text, kind, source="open")
        said = {"How long can the rent be paid from savings?": dict(said="i can pay the rent  from savings for six months"),
                "What does leaving cost in fees?": dict(found="Cost"),
                "What is the usual notice period in such leases?": dict(researchable=True),
                "Would a small sign on the door be a problem?": dict(options=SAME),
                "Which bank holds the deposit?": dict(undoable=True, sign="the first statement names the bank"),
                "Will the central bank raise rates this quarter?": dict(kind="world"),
                "Does the owner want to keep the shop at all?": dict(kind="goal"),
                "Is the owner allowed to sublet?": dict(kind="authority"),
                "What will the landlord pay for leaving?": dict(same_as="offer: what the landlord pays"),
                "offer: what the landlord pays": dict(input="offer"),
                "months: months until the lease ends": dict(input="months")}
        with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, said)) as ask:
            done = asking.gate(eng)
        self.assertEqual({p["text"]: (p["status"], p["rung"]) for p in asking.points(eng)}, {
            "How long can the rent be paid from savings?": ("settled", "said"),
            "What does leaving cost in fees?": ("settled", "found"),
            "What is the usual notice period in such leases?": ("settled", "research"),
            "Would a small sign on the door be a problem?": ("assumed", "same_advice"),
            "Which bank holds the deposit?": ("assumed", "undoable"),
            "Will the central bank raise rates this quarter?": ("assumed", "not_owner"),
            "Does the owner want to keep the shop at all?": ("asked", "owner"),
            "Is the owner allowed to sublet?": ("assumed", "over_budget"),
            "What will the landlord pay for leaving?": ("withdrawn", "merged"),
            "offer: what the landlord pays": ("asked", "owner"),
            "months: months until the lease ends": ("assumed", "same_advice")})
        self.assertEqual(ask.call_count, 1)
        self.assertIn("The landlord offered nothing in writing", ask.call_args.args[3])
        offer = next(p for p in asking.points(eng) if p["input"] == "offer")
        goal = next(p for p in asking.points(eng) if p["kind"] == "goal")
        self.assertEqual((offer["flips_at"], offer["unit"], offer["options"]), (210e6, "toman", asking.numeric_options(300e6, 210e6, "toman")))
        self.assertEqual(done["asked"], [offer["id"], goal["id"]])
        self.assertEqual([(operator, item["title"], item["value"]) for operator, item in eng.backlog],
                         [("assumptions", "What is the usual notice period in such leases?", 0.6)])
        self.assertEqual([card["id"] for card in eng.progress["cards"]], done["asked"])

    def test_a_reply_about_unknown_or_repeated_points_changes_nothing_else(self):
        eng = self.start()
        with mock.patch.object(eng.model, "ask") as ask:
            self.assertEqual(asking.gate(eng), dict(asked=[], assumed=[], settled=[]))
        ask.assert_not_called()                                               # nothing waits: no call
        first = asking.raise_point(eng, "Does the owner want to keep the shop at all?", "goal")
        reply = dict(points=[dict(id=999, kind="fact", researchable=True, undoable=False, options=[]),
                             dict(id=first, kind="goal", researchable=False, undoable=False, same_as=first, options=TWO),
                             dict(id=first, kind="goal", researchable=False, undoable=True, options=TWO)])
        with mock.patch.object(eng.model, "ask", return_value=reply):
            done = asking.gate(eng)
        self.assertEqual((done["asked"], eng.backlog, asking.points(eng)[0]["flips_at"]), ([first], [], None))

    def test_the_limit_follows_the_owner_and_the_clock(self):
        texts = ["Does the owner want to keep the shop at all?", "Is the owner allowed to sublet?", "May a partner sign the lease?"]
        for frame, late, asked, rungs in ((dict(), False, 2, {"over_budget"}), (dict(questions="more"), False, 3, set()),
                                          (dict(questions="never"), False, 0, {"over_budget"}), (dict(), True, 0, {"late"})):
            eng = self.start(**frame)
            for text in texts:
                asking.raise_point(eng, text, "goal")
            with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, {t: dict(kind="goal") for t in texts})), \
                    mock.patch.object(asking, "half_passed", return_value=late):
                done = asking.gate(eng)
            self.assertEqual((len(done["asked"]), {p["rung"] for p in asking.points(eng, "assumed")}), (asked, rungs), frame)
            eng.release()

    def test_half_of_the_time_is_read_from_the_board(self):
        eng = self.start()
        self.assertFalse(asking.half_passed(eng))
        db = board.connect()
        db.execute("UPDATE runs SET created=?, deadline=? WHERE id=?", (board._iso(board._now() - timedelta(minutes=50)),
                                                                     board._iso(board._now() + timedelta(minutes=10)), eng.run_id))
        db.commit()
        db.close()
        self.assertTrue(asking.half_passed(eng))

    def test_a_run_that_holds_a_file_of_the_owner_offers_nothing_to_research(self):
        eng = self.start()
        (eng.inbox() / "lease.txt").write_text(PAGE, encoding="utf-8")
        eng.read_inbox()
        text = "What is the usual notice period in such leases?"
        asking.raise_point(eng, text)
        with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, {text: dict(researchable=True)})):
            asking.gate(eng)
        self.assertEqual((eng.backlog, [p["rung"] for p in asking.points(eng)]), ([], ["owner"]))
```

In `review/test_engine.py`, move lines 1029 to 1037 of `test_the_case_is_computed_and_shows_where_the_answer_changes` (the need, the evidence row and the request `good`) into a helper `def case_request(self):` on `CaseDepthTests` that returns `good`, use it in that test, and add:

```python
    def test_a_draft_of_the_case_model_never_stands_in_for_the_final_one(self):
        eng = self.start()
        good = self.case_request()
        with mock.patch.object(eng.model, "ask", side_effect=[good]):
            draft = eng.case_model(draft=True)
        self.assertEqual(set(eng.bodies("case_model")), {"Case model draft"})
        with mock.patch.object(eng.model, "ask", side_effect=[good]) as ask:
            self.assertEqual(eng.case_model(), draft)
        self.assertEqual((ask.call_count, set(eng.bodies("case_model"))), (1, {"Case model draft", "Case model"}))
        with mock.patch.object(eng.model, "ask", side_effect=[good]) as ask:
            eng.case_model(fresh=True)
        self.assertEqual(ask.call_count, 1)
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.GateTests test_engine.CaseDepthTests -v`
Expected: `AttributeError: module 'council.asking' has no attribute 'check_card'`, and `TypeError: case_model() got an unexpected keyword argument 'draft'`.

- [x] **Step 3: Write the gate, the instruction and the draft**

Write `prompts.GATE` in the file's voice. It tells the model that it sorts open points for a person who wants to be asked only what is vital, and explains each field of `GATE` by name: `points`, `id`, `kind` (the seven kinds, in words), `said` (the person's own words, copied exactly, when they already answer the point), `found` (the title of the need that answers it), `researchable` (a public source could answer it without any detail of the person), `undoable` (a wrong guess is cheap to undo and shows in time), `sign` (what would show the guess failing), `input` (the name of the case model's input it corresponds to), `same_as` (the id of another point that asks the same), `options`, `label`, `leads_to` (two to four answers, the first being the council's own assumption, each with the advice it leads to).

- [x] **Step 4: Let the fake model and the prompt checks know the new call**

In `FakeModel.reply` (`review/test_engine.py`) add `if schema is engine.asking.GATE: return dict(points=[])`. In `review/test_prompts.py` import `asking`, add `("council/asking.py", asking)` to the loop of `calls()`, and resolve the schema with `getattr(module, schema, None) or getattr(committee, schema, None) or getattr(asking, schema)`.

- [x] **Step 5: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_prompts test_engine.CaseDepthTests test_engine.EngineRunTests -v`
Expected: `OK`.

- [x] **Step 6: Run the gate and commit**

```bash
git add council/asking.py council/prompts.py council/engine.py review/test_asking.py review/test_engine.py review/test_prompts.py
git commit -m "Ask the owner only what passes five tests, at most twice in a run"
```

### Task 4: The close, the answer's closing list and the record

**Files:**
- Modify: `council/asking.py`, `council/prompts.py` (`ANSWER_POINTS`, `WEAKNESSES`, rule 13 of `EDIT`), `council/engine.py` (`_run()` concluding phase near line 1946; `write_answer()` line 1681; `record()` line 2069)
- Test: `review/test_asking.py`, `review/test_prompts.py`

**Interfaces:**
- Consumes: the point fields that Task 3 sets.
- Produces:

```python
def close(eng) -> str              # the block for the writer; "" when the run has nothing for its closing list
def ledger(eng) -> str             # the record's section; "" without points
def lessons(eng) -> list[str]      # [f"WEAKNESS general {field} assumed_point_decided"] when a point is `expired` with rung `late`, else []
```

  - `Engine.write_answer(self, forecast, integration, red, meeting="", case="", points="")`.
  - `prompts.ANSWER_POINTS`, exact text: `" End the details with a short list, headed as a request to the reader, built from OWNER POINTS and in their order: first what the reader is asked to confirm, then what was assumed, each with the assumption and the value or the answer at which the advice changes. Add nothing to that list that is not in OWNER POINTS."`
  - `prompts.WEAKNESSES["assumed_point_decided"] = ("a fact that only the owner has was assumed and then decided the answer", "Test every fact that only the owner has against the case model before assuming it.")`
  - Rule 13 of `prompts.EDIT`, exact text: `"13. A sentence that gives the chance of an event and, in the same sentence, how sure the research is: split it. The chance stays a number in one sentence; how good the evidence is stands in the next."`

**The close's rules:**

1. Every point of an owner kind that is still `raised` becomes `assumed`, `late`. Every `asked` point becomes `expired` and keeps the rung `owner`.
2. With a stored `"Case model"`: each point whose `input` has a swing there gets that swing's `flips_at` and the unit. A point that is `assumed` with rung `same_advice` and now has a flip value becomes `expired`, `late`, with `numeric_options(...)` as its answers. This is the case `lessons()` reports.
3. The lines, at most `CLOSING_LINES`, in this order: `expired` with rung `owner`, `expired` with rung `late`, `assumed` with rung `over_budget`, then `late`, then `bad_card`, then `undoable`; last, if a line is free, the `listed` point with the most valuable need that is decisive and a gap. Points with rung `same_advice` or `not_owner` are never shown.
4. A line reads `- {text} Assumed: {first answer's label}.` followed by ` It changes the answer past {flips_at} {unit}.` when the point has a flip value, else by ` Otherwise: {second answer's leads_to}.`; a point without answers reads `- {text} Not confirmed by you.`; a document line reads `- A document would settle: {text}`.
5. The block is `"OWNER POINTS, for the closing list of the details, in this order:\n"` plus the lines; then `eng.save_state(cards=[])`.

`ledger()` begins with `## What was asked, assumed and settled`, then one line of counts from `summary()`, then `Asked {a}; answered {b}; answers that differed from the assumption {c}.`, then `Assumed points that the final case model showed to decide the answer: {d}.`, then one line per point that is not `listed`: `- [{status}/{rung}] {text}` with the answer where there is one. Last, under the line `Documents that would settle a gap:`, the three `listed` points whose needs are worth most (`value * uncertainty`), one line each; the others are counted in the first line only.

In `_run()`: `points = self._safe(asking.close, self) or ""` after `committee.decide` and before `write_answer`, passed as `points`; `record()` ends with `asking.ledger(self)`; the list given to the board's `finish` gains `asking.lessons(self)`. In `write_answer()`: `facts=prompts.ANSWER_POINTS if points else prompts.ANSWER_FACTS if facts else ""`, and `points` stands in the context before `case`.

- [x] **Step 1: Write the failing tests**

```python
class CloseTests(DeskCase):
    def make(self, eng, text, status, rung, **more):
        return board.handle("point", dict(run_id=eng.run_id, kind="fact", text=text, needs=[], source="open", status=status, rung=rung, **more))["point_id"]

    def test_the_closing_list_holds_what_can_change_the_answer_and_nothing_else(self):
        eng = self.start()
        self.make(eng, "Does the owner want to keep the shop at all?", "asked", "owner", options=TWO)
        self.make(eng, "offer: what the landlord pays", "assumed", "same_advice", input="offer")
        self.make(eng, "months: months until the lease ends", "assumed", "same_advice", input="months")
        self.make(eng, "Which bank holds the deposit?", "assumed", "undoable", options=TWO)
        self.make(eng, "Is the owner allowed to sublet?", "assumed", "over_budget", options=TWO)
        self.make(eng, "How much cash is in reserve?", "raised", None)
        self.make(eng, "Will the central bank raise rates?", "assumed", "not_owner", options=TWO)
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        self.assertEqual(asking.close(eng).splitlines(), [
            "OWNER POINTS, for the closing list of the details, in this order:",
            "- Does the owner want to keep the shop at all? Assumed: keep (assumed). Otherwise: leave.",
            "- offer: what the landlord pays Assumed: above 210,000,000 toman (assumed: 300,000,000). It changes the answer past 210,000,000 toman.",
            "- Is the owner allowed to sublet? Assumed: keep (assumed). Otherwise: leave.",
            "- How much cash is in reserve? Not confirmed by you.",
            "- Which bank holds the deposit? Assumed: keep (assumed). Otherwise: leave."])
        states = {p["text"]: (p["status"], p["rung"]) for p in asking.points(eng)}
        self.assertEqual(states["offer: what the landlord pays"], ("expired", "late"))
        self.assertEqual(states["months: months until the lease ends"], ("assumed", "same_advice"))
        self.assertEqual(states["How much cash is in reserve?"], ("assumed", "late"))
        self.assertEqual(asking.lessons(eng), [f"WEAKNESS general {eng.frame['field']} assumed_point_decided"])
        self.assertIn("Assumed points that the final case model showed to decide the answer: 1.", asking.ledger(eng))
        self.assertEqual(eng.progress["cards"], [])

    def test_the_writer_gets_the_block_and_an_old_run_keeps_its_list(self):
        eng = self.start()
        eng.frame["owner_facts"] = ["What does the landlord offer for leaving?"]
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, points="OWNER POINTS, for the closing list of the details, in this order:\n- x\n")
        self.assertIn("built from OWNER POINTS and in their order", ask.call_args_list[0].args[1])
        self.assertIn("OWNER POINTS, for the closing list", ask.call_args_list[0].args[3])
        del eng.frame["owner_said"]                                          # a run that was opened before the desk existed
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None)
        self.assertIn("the facts that only the reader has and that would change the answer", ask.call_args_list[0].args[1])
        self.assertEqual((asking.close(eng), asking.ledger(eng), asking.lessons(eng)), ("", "", []))
        with mock.patch.object(eng.model, "ask") as ask:
            asking.gate(eng)
        ask.assert_not_called()


class RunTests(EngineCase):
    def test_a_whole_run_asks_the_gate_once_and_goes_on(self):
        model = FakeModel()
        eng = engine.Engine(model=model, state_dir=Path(self.tmp.name) / "runs", job_id="job-test000002")
        real, seen = model.reply, []
        sharpen = dict(real(engine.SHARPEN, "", 0), owner_facts=["How much cash is in reserve?"])
        with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: seen.append(schema) or (sharpen if schema is engine.SHARPEN else real(schema, task, n))):
            answer = eng.run("Will there be a war between Iran and the US?", tier="deep", minutes=60)
        self.assertTrue(answer)
        self.assertEqual(seen.count(asking.GATE), 1)
        self.assertEqual([(p["status"], p["rung"]) for p in asking.points(eng) if p["source"] == "open"], [("assumed", "late")])
        record = (Path(self.tmp.name) / "runs" / f"{eng.run_id}.record.md").read_text(encoding="utf-8")
        self.assertIn("## What was asked, assumed and settled", record)
```

Add to `test_the_hooks_that_other_code_relies_on_are_in_place` in `review/test_prompts.py`:

```python
        self.assertIn("13. A sentence that gives the chance of an event", prompts.EDIT)
        self.assertIn("assumed_point_decided", prompts.WEAKNESSES)
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.CloseTests test_asking.RunTests test_prompts -v`
Expected: `AttributeError: module 'council.asking' has no attribute 'close'`.

- [x] **Step 3: Write `close`, `ledger`, `lessons`, the prompt texts above and the four changes in the engine**

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_prompts test_engine -v`
Expected: `OK`.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/asking.py council/prompts.py council/engine.py review/test_asking.py review/test_prompts.py
git commit -m "Close every point, and build the answer's closing list from the desk"
```

### Task 5: An answer, whenever it comes

**Files:**
- Modify: `council/asking.py`, `council/board.py` (`finish()` line 913), `council/engine.py` (`conclude()` line 1210; `_run()` after `read_inbox` near line 1895; `save_state()` and `resume()` for one more remembered list; new `reconclude()` and `revise()`; `interrupted()`; `main()`)
- Test: `review/test_asking.py`, `review/test_board.py`

**Interfaces:**
- Consumes: Tasks 1 to 4.
- Produces:

```python
def answer(run_id: str, replies: list[dict]) -> dict        # dict(answered=[point id], refused=[str]); needs no engine
def apply(eng) -> list[str]                                 # the ids of the needs that were concluded again
```

  - A reply is `dict(point_id=int, choice=int)` (the number of one of the point's answers, from 1) or `dict(point_id=int, text=str)` (at most 2,000 characters). A point may be answered while it is `asked`, `assumed`, `expired` or `answered`. `answer()` writes `<inbox>/answer-<point id>-<n>.md`, where `<inbox>` is `board._db_path().parent.parent / "inbox" / run_id` (created when missing) and `n` counts the answers to that point from 1; the file holds the point's text, a line break, `The owner's answer: <label or text>` and a line break. The point becomes `answered` with rung `owner` and the answer's words. Refusals, exactly: `point <id>: not a point of this run`, `point <id>: choice must be 1 to <count>`, `point <id>: give choice or text`.
  - `apply()` works from the answer files that `read_inbox()` has read (`eng.progress["inbox_seen"]`) and that are not in `eng.progress["answers_applied"]`; it calls `eng.reconclude(...)` with the needs of their points and remembers the file names. `save_state()` writes `answers_applied` into the memory file beside `inbox_seen`, and `resume()` reads it back.
  - `Engine.conclude(self, need, owner, rows, plan, depth=0, followed=False, private=False)`: with `private` the verdict's leads are dropped, as they are for a file of the owner.
  - `Engine.reconclude(self, need_ids: list[str]) -> list[str]`: for each need of the run that is not owner material: board `rework` with the reason `"The owner answered a point that this need depends on."`; when reopened, `self.conclude(need, "analyst-a", rows, dict(expectation="The owner's answer"), 2, True, private=True)` with the need's own evidence rows and every row whose address starts with `owner://`; if the board then asks for a second opinion, `self.b("settle", ...)` at once. A refused rework is noted with `note_error` and the need stays as it is. No search and no fetch.
  - `board.handle("finish", dict(run_id, lessons, revision=True))`: for a run that has finished once (its row has a closing note) the stop rule is not checked, the earlier closing note is kept and the result is `dict(finished=True, stop_reason=<the earlier note>)`. For a run that never finished it raises `ValueError("only a run that has finished can be finished by a revision")`. Without `revision` the action is unchanged. The reason: a revision adds no research, so the stop that held before still holds, and a run that ended on its deadline could otherwise never be finished again once the deadline is extended.
  - `Engine.revise(self, run_id: str, minutes: int = 20) -> str | None`. It works on a run that has finished once; for any other it raises `EngineError("only a run that has finished can be revised")` before anything changes. Its steps, in order:
    1. load the run as `resume()` does, which reopens it and extends the deadline; if the board refuses the extension, save `phase="stopped"` with the board's message and return `None`;
    2. `save_state(phase="revising", revision=True)`;
    3. `read_inbox()` and `asking.apply(self)`;
    4. close what is still open as `tidy()` closes it (a second opinion is settled, a decisive need becomes a gap, any other is dropped) and dismiss the leads that are left with `use_lead`, as `tidy()` does; no need is worked and no lens is expanded;
    5. `case_model(fresh=True)`;
    6. `committee.meet`, which reuses the saved papers, objections and finals and so searches for no dispute;
    7. the saved bodies `"Independent estimates of the key event"` (kind `forecast_inputs`), `"Integration and deception check"` (kind `integrator`) and `"Red team"` (kind `red_team`), in place of new calls;
    8. `committee.decide`, `asking.close`, `write_answer`, a snapshot, the answer file and the record file; the review of the answer is not run again;
    9. board `finish` with `revision=True` and `lessons=self.lessons_learned() + asking.lessons(self)`;
    10. `save_state(phase="done", revised=True, finished=True, answer_path=..., record_path=...)`.
    A stop is saved and the lock released as `run()` does. `main()` gains `--revise RUN_ID`, which calls `revise(run_id, args.minutes or 20)`.
  - `engine.interrupted()` leaves out a job whose state holds `revision`: a revision that was cut off is not continued as research when the stack starts. The owner's answer stays in the inbox, and the next `engine_answer` starts the revision again.
  - In `_run()`: `self._safe(asking.apply, self)` right after `self._safe(self.read_inbox)`.

- [x] **Step 1: Write the failing tests**

```python
class AnswerTests(DeskCase):
    def card(self, eng, needs=()):
        return board.handle("point", dict(run_id=eng.run_id, kind="goal", text="Does the owner want to keep the shop at all?", needs=list(needs),
                                          source="open", status="asked", rung="owner", options=TWO))["point_id"]

    def test_an_answer_is_written_to_the_inbox_and_a_wrong_one_is_refused(self):
        eng = self.start()
        card = self.card(eng)
        other = board.handle("start", dict(question="Another question?", resolution="r", tier="quick"))["run_id"]
        foreign = board.handle("point", dict(run_id=other, kind="goal", text="Sell or hold?", needs=[], source="open"))["point_id"]
        done = asking.answer(eng.run_id, [dict(point_id=card, choice=2), dict(point_id=foreign, text="hold"), dict(point_id=card, choice=3), dict(point_id=card)])
        self.assertEqual(done, dict(answered=[card], refused=[f"point {foreign}: not a point of this run", f"point {card}: choice must be 1 to 2",
                                                              f"point {card}: give choice or text"]))
        self.assertEqual([p.name for p in eng.inbox().iterdir()], [f"answer-{card}-1.md"])
        self.assertEqual((eng.inbox() / f"answer-{card}-1.md").read_text(encoding="utf-8"), "Does the owner want to keep the shop at all?\nThe owner's answer: exit\n")
        asking.answer(eng.run_id, [dict(point_id=card, text="Keep it, but only until March.")])
        point = asking.points(eng, "answered")[0]
        self.assertEqual((point["answer"], point["rung"]), ("Keep it, but only until March.", "owner"))
        self.assertIn(f"answer-{card}-2.md", [p.name for p in eng.inbox().iterdir()])

    def test_an_answer_reaches_only_the_needs_it_names_and_never_a_search(self):
        eng = self.start()
        named, untouched = self.need("cost"), self.need("notice")
        asking.answer(eng.run_id, [dict(point_id=self.card(eng, [named["id"]]), choice=2)])
        searches = web_mcp.search_web.call_count + web_mcp.fetch.call_count
        eng.read_inbox()
        self.assertEqual((asking.apply(eng), asking.apply(eng)), ([named["id"]], []))           # an answer is applied once
        self.assertEqual(web_mcp.search_web.call_count + web_mcp.fetch.call_count, searches)
        db = board.connect()
        judged = {r[0] for r in db.execute("SELECT need FROM verdicts WHERE run=?", (eng.run_id,))}
        leads = db.execute("SELECT COUNT(*) FROM leads WHERE run=? AND need=? AND text NOT LIKE 'REWORK:%'", (eng.run_id, named["id"])).fetchone()[0]
        db.close()
        self.assertIn(named["id"], judged)
        self.assertNotIn(untouched["id"], judged)
        self.assertEqual(leads, 0)                                                              # a lead would be researched on the web
        eng.save_state()
        memory = json.loads((Path(eng.state_dir) / f"memory-{eng.run_id}.json").read_text(encoding="utf-8"))
        self.assertEqual(len(memory["answers_applied"]), 1)


class RevisionTests(EngineCase):
    def test_a_late_answer_rewrites_the_answer_without_new_research(self):
        model = FakeModel()
        eng = engine.Engine(model=model, state_dir=Path(self.tmp.name) / "runs", job_id="job-test000003")
        real = model.reply
        sharpen = dict(real(engine.SHARPEN, "", 0), owner_facts=["How much cash is in reserve?"])
        with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: sharpen if schema is engine.SHARPEN else real(schema, task, n)):
            eng.run("Will there be a war between Iran and the US?", tier="deep", minutes=60)
        point = next(p["id"] for p in asking.points(eng) if p["source"] == "open")
        asking.answer(eng.run_id, [dict(point_id=point, text="Six months of costs.")])
        seen, searches = [], web_mcp.search_web.call_count + web_mcp.fetch.call_count
        again = engine.Engine(model=model, state_dir=Path(self.tmp.name) / "runs", job_id="job-test000004")
        with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: seen.append(schema) or real(schema, task, n)):
            self.assertTrue(again.revise(eng.run_id))
        for schema in (engine.PLAN, engine.NEEDS, engine.FORECAST, engine.REDTEAM, engine.committee.PAPER):
            self.assertNotIn(schema, seen)
        for schema in (engine.CASE, engine.committee.DECISION, engine.ANSWER):
            self.assertIn(schema, seen)
        self.assertEqual(web_mcp.search_web.call_count + web_mcp.fetch.call_count, searches)
        db = board.connect()
        forecasts = db.execute("SELECT COUNT(*) FROM forecasts WHERE run=?", (eng.run_id,)).fetchone()[0]
        status = db.execute("SELECT status FROM runs WHERE id=?", (eng.run_id,)).fetchone()[0]
        db.close()
        self.assertEqual((forecasts, status), (1, "finished"))
        self.assertEqual(asking.points(again, "answered")[0]["answer"], "Six months of costs.")
        self.assertEqual(json.loads((Path(self.tmp.name) / "runs" / "job-test000004.engine.json").read_text())["phase"], "done")

    def test_a_run_that_never_finished_is_not_revised(self):
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        eng.open("The rent is 45 million a month. Stay or leave?", "standard", 60)
        eng.release()
        deadline = board.handle("status", dict(run_id=eng.run_id))["deadline"]
        with self.assertRaisesRegex(engine.EngineError, "only a run that has finished can be revised"):
            engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name).revise(eng.run_id)
        self.assertEqual(board.handle("status", dict(run_id=eng.run_id))["deadline"], deadline)      # nothing was reopened or extended

    def test_an_interrupted_revision_is_not_resumed_as_research(self):
        runs = Path(self.tmp.name) / "runs"
        runs.mkdir()
        (runs / "job-rev0000001.engine.json").write_text(json.dumps(dict(phase="revising", revision=True, run_id="run-0000000001")))
        self.assertIsNone(engine.interrupted(runs))
        (runs / "job-res0000001.engine.json").write_text(json.dumps(dict(phase="researching", run_id="run-0000000002")))
        self.assertEqual(engine.interrupted(runs), ("job-res0000001", "run-0000000002"))
```

In `review/test_board.py`, class `BoardTests`:

```python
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
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.AnswerTests test_asking.RevisionTests test_board.BoardTests -v`
Expected: `AttributeError: module 'council.asking' has no attribute 'answer'`, `AttributeError: 'Engine' object has no attribute 'revise'`, and in the board test no `ValueError` is raised.

- [x] **Step 3: Write `answer`, `apply`, `reconclude`, `revise`, the board's `revision` and the four small changes in the engine**

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_engine test_board -v`
Expected: `OK`.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/asking.py council/board.py council/engine.py review/test_asking.py review/test_board.py
git commit -m "Apply an answer of the owner to the needs it names, also after the run"
```

### Task 6: The chair's tools and wording, and the live line

**Files:**
- Modify: `council/board_mcp.py` (`engine_start` line 130; `engine_wait` line 157; new `owner_cards`, `engine_answer`; `TOOLS`, `REQUIRED`), `tools/webui/relay.py` (`board_line` line 144), `skills/strategy-council/references/method.md` (line 14 and the line of stage 2), `skills/strategy-council/SKILL.md` (where `engine_start` is listed), `hermes/SOUL.md` (line 3)
- Test: `review/test_board.py` (after `BoardServerTests`), `review/test_relay.py` (`BoardLineTests`)

**Interfaces:**
- Consumes: `asking.check_card`, `asking.answer`, `asking.MODES`, `asking.START_CARDS`, `asking.MORE`, `engine.alive`, `Engine.revise` through `--revise`.
- Produces:
  - `board_mcp.owner_cards(request) -> dict(cards=int, show=str, next=str)`. `request["cards"]` is a list of `dict(text, options)`; `request["questions"]` is a mode, `vital` when absent. `show` numbers the cards, letters the answers (`a)`, `b)`, ...), each as `label: leads_to`, and ends with `Reply with the letters, or with "proceed" to run on the assumptions.` Refusals: `at most <limit> cards` (3, or 5 under `more`), `card <n>: <problem>` for each problem of `check_card`, and under `never` `The owner asked not to be questioned: state the assumptions and proceed.`
  - `board_mcp.engine_start`: optional `questions`; refused with `questions must be never, vital or more` before anything is written or started; passed to the engine as `--questions`.
  - `board_mcp.engine_wait`: the result gains `cards` (from the job's state) and `points` (the board's counts) when the state names a run.
  - `board_mcp.engine_answer(request) -> dict`: `run_id`, `answers` (the replies of `asking.answer`), optional `minutes` (5 to 120, default 20). It returns `answered`, `refused` and `next`. With an engine alive on the run, `next` says the run reads the answer at its next round. For a run that has finished once (its row has a closing note) it starts `python -B -m council.engine --revise <run> --minutes <n> --job <job>`, with a job state file and a log as `engine_start` makes them, and also returns `job_id`. Otherwise `next` names `engine_resume`. When every reply was refused nothing is started.
  - `relay.board_line(state)`: when `state["points"]["raised"]` is above zero the line ends with ` · questions: {raised} raised, {settled} settled without you, {assumed} assumed, {for_owner} for you`.

- [x] **Step 1: Write the failing tests**

In `review/test_board.py`, change the expected names in `test_tools_listed_and_rules_returned_through_mcp` to `set(board_mcp.SPECS) | {"engine_start", "engine_wait", "engine_resume", "engine_jobs", "engine_answer", "owner_cards"}` (two tools are added; none is removed), and add:

```python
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
                    self.assertIn("next round", board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=point, choice=1)]})["next"])
                db = board.connect()
                db.execute("UPDATE runs SET status='finished', closing_note='saturated' WHERE id=?", (run,))
                db.commit()
                db.close()
                revised = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=point, text="Keep it until March.")]})
                self.assertTrue(revised["job_id"].startswith("job-"))
                self.assertEqual(popen.call_args.args[0][3:7], ["council.engine", "--revise", run, "--minutes"])
                refused = board_mcp.engine_answer({"run_id": run, "answers": [dict(point_id=999, text="x")]})
                self.assertEqual((refused["answered"], popen.call_count), ([], 1))
```

In `review/test_relay.py`, class `BoardLineTests`:

```python
    def test_board_line_shows_what_the_desk_did(self):
        counts = dict(raised=9, settled=4, assumed=3, listed=1, for_owner=1, answered=0)
        self.assertIn("questions: 9 raised, 4 settled without you, 3 assumed, 1 for you", relay.board_line({"needs": {}, "points": counts}))
        self.assertNotIn("questions", relay.board_line({"needs": {}, "points": dict(counts, raised=0)}))
        self.assertNotIn("questions", relay.board_line({"needs": {}}))
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_board.DeskToolTests test_board.BoardServerTests test_relay.BoardLineTests -v`
Expected: `AttributeError: module 'council.board_mcp' has no attribute 'owner_cards'`.

- [x] **Step 3: Write the two tools, the two additions and the line**

- [x] **Step 4: Change the chair's wording**

In `method.md`, stage 1: replace `**three to five decisive questions**. Each question must say why it matters and how each likely answer changes the recommendation.` with `**at most three question cards, and often none**. Build them with the tool `owner_cards`: it refuses a card that is not one question with two to four answers, where each answer says what it leads to and the first is your own assumption. Show the cards as the tool returns them, in the owner's language.` The two sentences that follow (the offer to run on stated assumptions, and never asking what can be looked up) stay.

In `method.md`, stage 2, add: `Pass the owner's answers and the assumptions that stand as `context` to `engine_start`, and as `questions` their wish about being asked (never, vital or more) when they stated one. While the engine runs, do not end your turn for its cards: they come with the answer, under what to confirm. When the owner answers one, call `engine_answer`.`

In `hermes/SOUL.md` line 3: replace `three to five decisive questions, each with what its answer changes` with `at most three question cards, each with answers that say what they change`. In `SKILL.md`, name `owner_cards` and `engine_answer` beside `engine_start`.

- [x] **Step 5: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_board test_relay test_setup -v`
Expected: `OK`.

- [x] **Step 6: Run the gate and commit**

```bash
git add council/board_mcp.py tools/webui/relay.py skills/strategy-council hermes/SOUL.md review/test_board.py review/test_relay.py
git commit -m "Give the chair checked question cards and a way to pass on an answer"
```

---

## Phase 2: the council's method

### Task 7: The owner's intent is part of the frame (B1)

**Files:**
- Modify: `council/engine.py` (`SHARPEN` schema line 327; `open()`; `case_model()` context; `write_answer()`; new `intent_text()`), `council/asking.py` (the gate's context), `council/committee.py` (`decide()` context), `council/prompts.py` (`SHARPEN`, new `ANSWER_INTENT`)
- Test: `review/test_asking.py`

**Interfaces:**
- Consumes: `asking.raise_point`.
- Produces:
  - `SHARPEN` gains `"intent?": {"objective": "str", "success": "str", "keep": ["str"], "risk": "str", "default": "str", "irreversible": "str", "assumed": ["str"]}`.
  - `Engine.intent_text(self) -> str`: `""` without an intent; otherwise one block that starts `OWNER'S INTENT:` and holds `objective: ...`, `success: ...`, `must keep: ...`, `risk: ...`, `if nothing is done: ...`, `cannot be undone: ...`, and, when the list is not empty, `Assumed, not stated by the owner: <names>`.
  - `open()` raises one point (source `"intent"`) for each name in `intent["assumed"]` that is a field of the intent, in that order: kind `goal` for `objective`, `success`, `default`; `limit` for `keep`, `irreversible`; `risk` for `risk`. The text is `f"{label}: {value}"` with the labels `The outcome you want`, `How you would measure success`, `What you are not willing to lose`, `How much risk you accept`, `What happens if you do nothing`, `What cannot be undone`; a list is joined with `"; "`.
  - `intent_text()` is added to the context of: the gate, `case_model()`, `committee.decide()` and `write_answer()`. It is not added to `committee._context()`, which also serves the objections that write searches.
  - `prompts.ANSWER_INTENT`, exact text, appended to the writer's `views` part when the run has an intent: `" Where the material holds the OWNER'S INTENT, the advice says how it serves the stated objective and what it does to each thing the owner will not lose; a part of the intent that is marked as assumed is written as an assumption."`

- [x] **Step 1: Write the failing test**

```python
class IntentTests(DeskCase):
    INTENT = dict(objective="keep the shop for five more years", success="rent under 30% of sales", keep=["the location", "the staff"],
                  risk="no loan", default="the lease ends in March", irreversible="giving up the key money", assumed=["risk", "success", "colour"])

    def test_the_owners_intent_reaches_the_decision_and_never_a_search(self):
        reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), intent=self.INTENT)
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(eng.model, "ask", return_value=reply):
            eng.open("Stay or leave?", "standard", 60, "I want to keep the shop for five more years.")
        self.assertEqual([(p["kind"], p["text"], p["source"]) for p in asking.points(eng)],
                         [("risk", "How much risk you accept: no loan", "intent"), ("goal", "How you would measure success: rent under 30% of sales", "intent")])
        self.assertIn("objective: keep the shop for five more years", eng.intent_text())
        self.assertIn("Assumed, not stated by the owner: risk, success", eng.intent_text())
        self.assertNotIn("keep the shop for five", eng.board_text(public=True) + eng.digest(public=True) + eng.measured_text())
        with mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
            engine.committee.decide(eng, room, None, None, None)
        for call in ask.call_args_list:
            context = (call.args[3:] or ("",))[0]
            self.assertEqual("OWNER'S INTENT" in context, call.args[2] is engine.committee.DECISION, call.args[2])
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None)
        self.assertIn("OWNER'S INTENT", ask.call_args_list[0].args[3])
        self.assertIn("how it serves the stated objective", ask.call_args_list[0].args[1])
        del eng.frame["intent"]                                               # a run from before this field
        self.assertEqual(eng.intent_text(), "")
```

- [x] **Step 2: Run it and see it fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.IntentTests -v`
Expected: the fake reply is refused by nothing yet, and the test fails with `AttributeError: 'Engine' object has no attribute 'intent_text'`.

- [x] **Step 3: Add the field, the points, `intent_text()` and the instruction**

In `prompts.SHARPEN` add one bullet for `intent` that names every field (`objective`, `success`, `keep`, `risk`, `default`, `irreversible`, `assumed`) and says: take them from the person's own words; where the person did not say one, give the most likely reading and list its name under `assumed`; leave the whole field out for a pure forecast with no decision behind it.

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_prompts test_engine -v`
Expected: `OK`.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/engine.py council/asking.py council/committee.py council/prompts.py review/test_asking.py
git commit -m "Keep the owner's objective and limits in the frame, away from searches"
```

### Task 8: Options first, tested against marks set in advance (B2)

**Files:**
- Modify: `council/board.py` (`ANALYSIS_KINDS` gains `"options"` and `"challenger"`), `council/engine.py` (schemas; new `option_checks()`, `rule_options()`, `borda()`; `expand()` line 495; `_run()` concluding phase; `write_answer()`), `council/prompts.py` (`OPTIONS`, `RULE`, `RANK`, `ANSWER_TESTED`)
- Test: `review/test_asking.py`, `review/test_engine.py` (`FakeModel.reply`)

**Interfaces:**
- Consumes: `Engine.intent_text()`.
- Produces:

```python
OPTIONS = {"options": [{"name": "str", "what": "str", "family": "str", "must_hold": "str", "test": "str", "pass_mark": "str"}]}
RULE = {"rulings": [{"option": "str", "status": "str", "evidence": "str"}]}
RANK = {"order": ["str"], "why": "str"}

def borda(orders: list[list[str]], names: list[str]) -> dict[str, int]      # module function in engine.py
Engine.option_checks(self) -> list[tuple[str, dict]]                        # proposals for select(); [] for a forecast or a quick run
Engine.rule_options(self, case: str = "", stored: bool = False) -> str     # text for the chair and the writer; "" without options
```

  - `option_checks()` asks once (`"strong"`, `prompts.OPTIONS`) for four to six options and stores them as analysis kind `options`, title `"Options"`; a second call reads the stored ones. Its context holds the question, the resolution and the hypotheses, and nothing the owner said beyond the question, because the tests become searches. Each option becomes the proposal `("strategy", dict(lens="Options", title=f"Test of the option: {name}"[:150], question=f"{test} Pass mark, set before the search: {pass_mark}"[:1500], serves=resolution[:500], changes_if=f"{name} fails its condition: {must_hold}"[:500], decisive=False, value=0.9, uncertainty=0.7))`.
  - In `expand()`: `proposals += self._safe(self.option_checks) or []` before `self.select(...)`. They are proposals, not required checks, so the field's standard topics keep their room; what finds no room returns in the second wave through `self.backlog`, as today.
  - `rule_options(case)`: one call (`"mid"`, `prompts.RULE`) with the options, their conditions and pass marks and `self.board_text(120000)`; a status other than `met` or `failed` counts as `open`, and an option without a ruling is `open`. Then three calls (`"strong"`, `"mid"`, `"strong"`, `prompts.RANK`), each with a context that begins with the options in a different rotation (the i-th call starts at the i-th option), followed by the rulings, `self.intent_text()`, `case` and `self.digest(20000)`. `borda()` gives each name `len(names) - position` points per order, nothing for a missing name, and ignores unknown names. The pooled order is by points, ties in the options' own order, with every `failed` option after the others. Stored as kind `options`, title `"Ranking"`: `dict(order=[...], points={...}, rulings={name: status}, agree=bool)`, where `agree` says that all three put the same option first. The text starts `OPTIONS, TESTED against marks set before the research:`. With `stored` no model is asked: the text is built from the saved `"Ranking"`, and is `""` when there is none.
  - In `_run()`: `tested = self._safe(self.rule_options, case) or ""` after the case model; `tested` is appended to the text that `committee.decide` gets as `case` and to the `meeting` text of `write_answer`. In `revise()` the same, with `self.rule_options(case, stored=True)`: a revision reuses the ranking.
  - `prompts.ANSWER_TESTED`, exact text, appended to the writer's `decision` part when the meeting text holds `OPTIONS, TESTED`: `" The table of options is built from OPTIONS, TESTED: the same options in the pooled order, each with its condition, the mark that was set before the research and whether the evidence met it. Say which option not to take, and why."`

- [x] **Step 1: Write the failing tests**

```python
class OptionTests(DeskCase):
    OPTIONS = dict(options=[
        dict(name="Stay and renegotiate", what="ask for a three-year lease", family="the owner's idea", must_hold="the landlord accepts under 55 million",
             test="What did comparable shops on this street renew at this year?", pass_mark="at least two renewals under 55 million"),
        dict(name="Leave now", what="move before March", family="exit", must_hold="a comparable shop costs under 60 million",
             test="What do comparable shops nearby cost?", pass_mark="three listings under 60 million"),
        dict(name="Do nothing", what="let the lease run out", family="do nothing", must_hold="the rent cannot be raised before March",
             test="Can the rent be raised within the term?", pass_mark="the law bars it"),
        dict(name="Sublet half", what="share the space", family="not mentioned", must_hold="subletting is allowed",
             test="Is subletting allowed without consent?", pass_mark="the law allows it")])

    def test_options_come_first_and_their_tests_join_the_map_as_proposals(self):
        eng = self.start(is_forecast=False, intent=IntentTests.INTENT)
        with mock.patch.object(eng.model, "ask", return_value=self.OPTIONS) as ask:
            checks = eng.option_checks()
            self.assertEqual(eng.option_checks(), checks)                    # a resumed run does not ask again
        self.assertEqual(ask.call_count, 1)
        self.assertNotIn("OWNER'S INTENT", ask.call_args.args[3])
        operator, first = checks[0]
        self.assertEqual((len(checks), operator, first["lens"], first["title"]), (4, "strategy", "Options", "Test of the option: Stay and renegotiate"))
        self.assertIn("Pass mark, set before the search: at least two renewals under 55 million", first["question"])

    def test_a_forecast_and_a_quick_run_get_no_options(self):
        for frame, tier in ((dict(is_forecast=True), "standard"), (dict(is_forecast=False), "quick")):
            eng = self.start(**frame)
            eng.tier = tier
            with mock.patch.object(eng.model, "ask") as ask:
                self.assertEqual((eng.option_checks(), eng.rule_options()), ([], ""))
            ask.assert_not_called()
            eng.release()

    def test_the_ranking_is_pooled_by_code_and_a_failed_option_is_last(self):
        eng = self.start(is_forecast=False)
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=self.OPTIONS)
        rulings = dict(rulings=[dict(option="Stay and renegotiate", status="met", evidence="two renewals at 52"), dict(option="Leave now", status="failed", evidence="listings at 80"),
                                dict(option="Do nothing", status="unclear", evidence="-"), dict(option="No such option", status="met", evidence="-")])
        orders = [dict(order=["Leave now", "Stay and renegotiate", "Sublet half", "Do nothing"], why="w"),
                  dict(order=["Stay and renegotiate", "Sublet half", "Do nothing", "Leave now", "Invented"], why="w"),
                  dict(order=["Sublet half", "Stay and renegotiate", "Leave now"], why="w")]
        with mock.patch.object(eng.model, "ask", side_effect=[rulings, *orders]) as ask:
            text = eng.rule_options("")
        saved = eng.bodies("options")["Ranking"]
        self.assertEqual(saved["order"], ["Stay and renegotiate", "Sublet half", "Do nothing", "Leave now"])
        self.assertEqual(saved["points"], {"Stay and renegotiate": 10, "Sublet half": 9, "Leave now": 7, "Do nothing": 3})
        self.assertEqual(saved["rulings"], {"Stay and renegotiate": "met", "Leave now": "failed", "Do nothing": "open", "Sublet half": "open"})
        self.assertFalse(saved["agree"])
        self.assertTrue(text.startswith("OPTIONS, TESTED against marks set before the research:"))
        self.assertEqual(eng.rule_options("", stored=True), text)                    # a revision reads the ranking back and asks nobody
        shown = [call.args[3] for call in ask.call_args_list[1:]]
        self.assertEqual({s.index("Leave now") < s.index("Sublet half") for s in shown}, {True, False})     # each ranker sees another order
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, text)
        self.assertIn("built from OPTIONS, TESTED", ask.call_args_list[0].args[1])
```

In `FakeModel.reply` add replies for the three schemas: `OPTIONS` returns two options (`"Wait"` and `"Act"`, with any text in the other fields), `RULE` returns `dict(rulings=[])`, `RANK` returns `dict(order=["Wait", "Act"], why="w")`.

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.OptionTests -v`
Expected: `AttributeError: 'Engine' object has no attribute 'option_checks'`.

- [x] **Step 3: Write the two methods, `borda`, the three instructions and the hooks**

`prompts.OPTIONS` asks for four to six options that a person in this position really has: doing nothing, the person's own idea, a smaller or staged version, and at least one that the question does not mention and that most advice would not give. For each: `name`, `what`, `family`, `must_hold` (the one condition it depends on most), `test` (the observation that would show whether the condition holds, worded as a question that public sources can answer and that carries no detail of the person), `pass_mark` (what result counts as met, fixed now). `prompts.RULE` explains `rulings`, `option`, `status` (met, failed or open, judged only against the mark that was set) and `evidence`. `prompts.RANK` explains `order` (every option, best first, for this person's intent) and `why`.

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_prompts test_engine test_board -v`
Expected: `OK`.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/board.py council/engine.py council/prompts.py review/test_asking.py review/test_engine.py
git commit -m "List the options first and test each against a mark set before the research"
```

### Task 9: One register of assumptions, each with a sign (B3)

**Files:**
- Modify: `council/asking.py` (`register`, `register_text`), `council/committee.py` (`DECISION` schema; `decide()`; new `uncovered()`), `council/engine.py` (`red_team()` line 1531; `_run()`; `write_answer()`), `council/prompts.py` (`DECISION`, new `ANSWER_UNSIGNED`)
- Test: `review/test_asking.py`

**Interfaces:**
- Consumes: `raise_point` with kind `world`; the stored `"Case model"`.
- Produces:

```python
def register(eng) -> list[dict]                     # asking.py: the assumptions the decision rests on, by id
def register_text(points: list[dict]) -> str        # asking.py
def uncovered(decision: dict, ids: list[int]) -> list[int]      # committee.py
def decide(eng, room, forecast, integration, red, case="", register=())     # committee.py
```

  - `red_team()` raises the attack's `weakest_assumption` as a `world` point with source `"red_team"`.
  - `register()` first raises a `world` point (source `"case_model"`, `input=name`, text `f"{name}: {meaning}"`) for each assumed input of the stored `"Case model"` whose swing has a flip value and that no point has as its `input`, and stores the flip value and the unit on the point that has. It returns the points that are `assumed` or `expired` and either come from the red team or have a flip value.
  - `register_text()` starts with `ASSUMPTIONS THE DECISION RESTS ON, each needs a sign in reverses that covers its number:` and lists each as `[{id}] {text}`, with ` (the answer changes past {flips_at} {unit})` where there is a flip value.
  - `DECISION`: an item of `reverses` gains `"covers?": ["int"]`. `prompts.DECISION` gains the format name `again` at its end and one sentence that names `covers`: the numbers of the listed assumptions that this sign would show failing.
  - `decide()` shows `register_text(register)` to the chair. If `uncovered()` is not empty it asks once more with `again` set to `"\n\nA first draft left assumptions without a sign: no sign covers the assumptions {ids}. Add a sign for each, or say under unknown that none can be observed in time."` (`{ids}` joined with `", "`), and what is still uncovered is stored as `decision["unsigned"]`.
  - In `_run()` and in `revise()`: `register = self._safe(asking.register, self) or []` after the red team (in a revision, after its saved body is read) and before `committee.decide`, which gets it.
  - `prompts.ANSWER_UNSIGNED`, exact text, appended to the writer's `stand` part when the meeting text holds `"unsigned"`: `" Where DECISION lists unsigned assumptions, the answer says for each that no early sign of its failure was found."`

- [x] **Step 1: Write the failing test**

```python
class RegisterTests(DeskCase):
    def test_every_assumption_the_decision_rests_on_needs_a_sign(self):
        eng = self.start()
        world = asking.raise_point(eng, "posture stays", "world", source="red_team")
        asking.raise_point(eng, "How much cash is in reserve?")                # waits for the owner: not in the register
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        register = asking.register(eng)
        offer = next(p["id"] for p in asking.points(eng) if p["input"] == "offer")
        self.assertEqual([p["id"] for p in register], [world, offer])
        self.assertEqual([p["id"] for p in asking.register(eng)], [world, offer])     # asked again, nothing is raised twice
        text = asking.register_text(register)
        self.assertEqual(text.splitlines()[0], "ASSUMPTIONS THE DECISION RESTS ON, each needs a sign in reverses that covers its number:")
        self.assertIn(f"[{offer}] offer: what the landlord pays (the answer changes past 210,000,000 toman)", text)
        decision = FakeModel().reply(engine.committee.DECISION, "", 1)
        self.assertEqual(engine.committee.uncovered(decision, [world, offer]), [world, offer])
        covered = dict(decision, reverses=[dict(sign="a written offer arrives", threshold="any sum", by="2027-01-10", covers=[offer, 999])])
        room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
        with mock.patch.object(eng.model, "ask", side_effect=[decision, covered]) as ask:
            made = engine.committee.decide(eng, room, None, None, None, register=register)
        self.assertEqual(ask.call_count, 2)
        self.assertIn("ASSUMPTIONS THE DECISION RESTS ON", ask.call_args_list[0].args[3])
        self.assertIn(f"no sign covers the assumptions {world}, {offer}", ask.call_args_list[1].args[1])
        self.assertEqual(made["unsigned"], [world])
        with mock.patch.object(eng.model, "ask", side_effect=[covered]) as ask:
            self.assertNotIn("unsigned", engine.committee.decide(eng, room, None, None, None, register=[p for p in register if p["id"] == offer]))
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, engine.committee.as_text(room, made))
        self.assertIn("no early sign of its failure was found", ask.call_args_list[0].args[1])
```

Add to `RunTests.test_a_whole_run_asks_the_gate_once_and_goes_on`:

```python
        self.assertEqual([(p["text"], p["status"], p["rung"]) for p in asking.points(eng) if p["source"] == "red_team"], [("posture stays", "assumed", "not_owner")])
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.RegisterTests test_asking.RunTests -v`
Expected: `AttributeError: module 'council.asking' has no attribute 'register'`.

- [x] **Step 3: Write the register, the cover check and the two prompt additions**

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_prompts test_engine test_desks -v`
Expected: `OK`. The existing calls `committee.decide(eng, room, None, None, None)` make one call, as before.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/asking.py council/committee.py council/engine.py council/prompts.py review/test_asking.py
git commit -m "Keep one register of assumptions and require a sign for each"
```

### Task 10: A blind answer beside the team's (B4)

**Files:**
- Modify: `council/engine.py` (schema `CHALLENGER`; new `challenger()`; `red_team()`; `_run()`), `council/committee.py` (new `rival()`; `limit()`; `decide()`), `council/prompts.py` (`CHALLENGER`; one sentence in `DECISION`)
- Test: `review/test_asking.py`, `review/test_engine.py` (`FakeModel.reply`)

**Interfaces:**
- Consumes: `Engine.intent_text()`; analysis kind `challenger` (added in Task 8).
- Produces:

```python
CHALLENGER = {"answer": "str", "stance": "int", "probability?": "float", "because": "str", "differs_if": "str"}
RIVAL_NOTE = "An independent reading of the same evidence came out on the other side: look for what would make that side right."

Engine.challenger(self, case: str = "") -> dict | None       # one "strong" call; stored as kind "challenger", title "Blind answer"; read back on a second call
Engine.red_team(self, leading, rival: bool = False)
def rival(room: dict, blind: dict) -> str                    # committee.py; "" when the blind answer is on the team's side
def decide(eng, room, forecast, integration, red, case="", register=(), rival="")
```

  - `challenger()` sees the question, the resolution, `intent_text()`, `case` and `self.board_text(120000)`. It sees no paper, no objection and no decision.
  - `rival()` returns `""` when the blind stance has the sign of the median of the vote's stances and, where both give a probability, they differ by less than `SPLIT`. Otherwise it returns `f"BLIND ANSWER, written from the whole evidence without the team's papers: {answer} Because: {because} It would change if: {differs_if}\n"`.
  - `red_team(leading, rival=True)` adds `RIVAL_NOTE`, and nothing of the blind answer's own text, to what the attack is shown; the attack writes searches.
  - In `_run()`, after the meeting: `blind = self._safe(self.challenger, case)`, `rival = committee.rival(room, blind) if room and blind else ""`, `room["vote"]["rival"] = bool(rival)`, `red = self.red_team(..., rival=bool(rival))`; `rival` goes to `committee.decide` and is appended to the `meeting` text of `write_answer`. In `revise()` the blind answer is only read back (`self.bodies("challenger").get("Blind answer")`): a run that has none gets no rival and no new call.
  - `limit()` adds the reason `"an independent reading of the evidence came out on the other side"` when `vote.get("rival")`.
  - `prompts.DECISION`, in the line for `dissent`: `Where the material holds a BLIND ANSWER, either adopt it or say under why_not what it missed.`

- [x] **Step 1: Write the failing test**

```python
class BlindAnswerTests(DeskCase):
    BLIND = dict(answer="Leave before March.", stance=-2, probability=0.7, because="comparable shops cost less.", differs_if="the landlord drops the rent.")

    def test_a_blind_answer_that_differs_reaches_the_chair_and_limits_the_size(self):
        eng = self.start(field="geopolitics")
        room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
        with mock.patch.object(eng.model, "ask", return_value=self.BLIND) as ask:
            blind = eng.challenger("CASE MODEL, computed\n")
            self.assertEqual(eng.challenger(), blind)
        self.assertEqual(ask.call_count, 1)
        self.assertNotIn("PAPERS", ask.call_args.args[3])
        rival = engine.committee.rival(room, blind)
        self.assertTrue(rival.startswith("BLIND ANSWER, written from the whole evidence without the team's papers: Leave before March."))
        self.assertEqual(engine.committee.rival(room, dict(self.BLIND, stance=1, probability=0.3)), "")
        vote = dict(room["vote"], split=False, stops={}, rival=True)
        self.assertEqual(engine.committee.limit(dict(size="large", has_edge=True), vote)["size_limited_by"],
                         ["an independent reading of the evidence came out on the other side"])
        with mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            engine.committee.decide(eng, room, None, None, None, rival=rival)
        self.assertIn("BLIND ANSWER", ask.call_args.args[3])
        with mock.patch.object(eng, "probe", return_value=(None, [])), mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            eng.red_team("The shop should stay.", rival=True)
        self.assertIn(engine.RIVAL_NOTE, ask.call_args_list[0].args[3])
        self.assertNotIn("Leave before March", ask.call_args_list[0].args[3])
```

In `FakeModel.reply` add: `CHALLENGER` returns `dict(answer="a", stance=1, probability=0.3, because="b", differs_if="d")`.

- [x] **Step 2: Run it and see it fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.BlindAnswerTests -v`
Expected: `AttributeError: 'Engine' object has no attribute 'challenger'`.

- [x] **Step 3: Write `challenger`, `rival`, the two small additions and `prompts.CHALLENGER`**

`prompts.CHALLENGER` tells the model that it answers the question alone from the evidence, that a team is answering the same question and that it is not shown their view on purpose; it explains `answer`, `stance` (-2 to 2, as the seats use it), `probability`, `because` and `differs_if`.

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking test_prompts test_engine test_desks -v`
Expected: `OK`.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/engine.py council/committee.py council/prompts.py review/test_asking.py review/test_engine.py
git commit -m "Write one answer without the team's view and put a difference to the chair"
```

### Task 11: A change of mind counts only with evidence (B5)

**Files:**
- Modify: `council/committee.py` (`tally()` line 90; `meet()`, where a seat's final answer is stored, near line 196; new `grounded()`), `council/prompts.py` (`FINAL`, the line for `moved_by`)
- Test: `review/test_desks.py` (beside the tests of `tally`), `review/test_engine.py` (one assertion)

**Interfaces:**
- Consumes: `committee.LINK`, `committee.SPLIT`.
- Produces:
  - `committee.grounded(final: dict, paper: dict, shown: str) -> bool`: true when the final's stance and probability equal the paper's, or when `moved_by` holds a link (trailing `.,;:` stripped, as `unsupported()` strips it) that stands in `shown`.
  - `meet()` stores the result with the answer: `final["grounded"] = grounded(final, papers[name], shown)`, where `shown` is what the seat was given for its answer: the objections against it, the new evidence found for it and its own material. Because the flag is stored, a resumed or revised run counts the same way without searching again.
  - `tally(papers, finals) -> dict`: the signature stays. The result holds two more keys, `moved_without_evidence` (the seats whose final has `grounded` set to false) and `spread_before` (among the papers that give a probability, the largest less the smallest, rounded to three places; `None` with fewer than two). A listed seat is counted with its paper's figures: `median` is taken from the counted figures, and `split` is true when the last figures are split, as today, or the counted figures are. `stances`, `probabilities`, `stops` and `changed_after_objections` stay what the seats said last. A final without the key, from a run before this rule, is counted as it was said.
  - `prompts.FINAL`: `- moved_by: the fact that changed the figure, with the link where it stands (in an objection, in NEW EVIDENCE or in this seat's material), or "nothing". A figure that changes without such a link is counted as it stood in the paper.`

- [x] **Step 1: Write the failing test** (`review/test_desks.py`)

```python
    def test_a_seat_that_moves_without_evidence_is_counted_with_its_first_figures(self):
        papers = dict(A=dict(stance=1, probability=0.7), B=dict(stance=1, probability=0.3), C=dict(stance=1, probability=0.35))
        shown = "OBJECTIONS: see https://data.example.org/report"
        moved = dict(stance=1, probability=0.4, moved_by="the others are probably right")
        cited = dict(stance=1, probability=0.4, moved_by="the count in https://data.example.org/report.")
        self.assertEqual([committee.grounded(moved, papers["A"], shown), committee.grounded(cited, papers["B"], shown),
                          committee.grounded(dict(cited, moved_by="see https://other.example.org/x"), papers["B"], shown),     # a link the seat was never shown
                          committee.grounded(dict(papers["C"], moved_by="nothing"), papers["C"], shown)], [False, True, False, True])
        vote = committee.tally(papers, dict(A=dict(moved, grounded=False), B=dict(cited, grounded=True)))
        self.assertEqual((vote["moved_without_evidence"], vote["spread_before"], vote["probabilities"]["A"]), (["A"], 0.4, 0.4))
        self.assertEqual((vote["median"], vote["split"]), (0.4, True))          # counted: 0.7, 0.4 and 0.35
        old = committee.tally(papers, dict(A=moved, B=cited))                   # answers stored before this rule: counted as they were said
        self.assertEqual((old["split"], old["median"], old["moved_without_evidence"]), (False, 0.4, []))
```

In `test_the_meeting_keeps_evidence_apart_and_records_who_changed` (`review/test_engine.py`) add, after the assertion on `changed_after_objections`:

```python
        self.assertEqual(room["vote"]["moved_without_evidence"], ["Precedents"])
        self.assertFalse(eng.bodies("final_position")["Precedents"]["grounded"])      # stored, so a resumed run counts the same
```

- [x] **Step 2: Run them and see them fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_desks test_engine.CaseDepthTests -v`
Expected: `AttributeError: module 'council.committee' has no attribute 'grounded'`, and `KeyError: 'moved_without_evidence'`.

- [x] **Step 3: Write `grounded`, store the flag in `meet`, extend `tally`, change the line in `prompts.FINAL`**

- [x] **Step 4: Run the tests and see them pass**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_desks test_engine test_prompts test_weekly -v`
Expected: `OK`. In the meeting test the team is still split and the size is still cut to small: the seat's last figures stay in the vote, and the split is the wider of the two readings.

- [x] **Step 5: Run the gate and commit**

```bash
git add council/committee.py council/prompts.py review/test_desks.py review/test_engine.py
git commit -m "Count a seat's first figures when it moves without naming evidence"
```

---

## Phase 3: checks without a model, then the live comparison

### Task 12: Replay over the stored runs, and the documents

**Files:**
- Create: `tools/eval/desk_replay.py`
- Modify: `docs/qa/score-80-plan.md` (one new section), `tools/webui/README.md` (the two new tools and the `questions` setting)
- Test: `review/test_asking.py`

**Interfaces:**
- Consumes: the board file, read only; `asking.CLOSING_LINES`.
- Produces: `desk_replay.replay(path=None) -> list[dict(run, written, from_gaps, distinct, shown)]` and a `main()` that prints one line per run and a last line with the largest `shown`. `written` is the number of `owner_request` notes of the run; `from_gaps` those whose body starts with `Anything you can supply on:`; `distinct` the number left after merging lines that `engine._similar` matches (each `- ` line of a note counts as one); `shown` is `min(distinct, CLOSING_LINES)`. It calls no model and writes nothing.

- [x] **Step 1: Write the failing test**

```python
class ReplayTests(DeskCase):
    def test_the_replay_counts_what_was_written_and_what_the_desk_would_show(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("desk_replay", Path(__file__).resolve().parents[1] / "tools/eval/desk_replay.py")
        desk_replay = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(desk_replay)
        eng = self.start()
        note = lambda title, body: eng.b("analysis", run_id=eng.run_id, kind="owner_request", title=title, body=body)
        note("Facts only the owner has", "- What is the lot size of the contract?\n- How much cash is in reserve?\nDrop files in /x.")
        note("Facts only the owner has", "- what is the LOT size of the contract\nDrop files in /x.")
        for i in range(9):
            note(f"need {i}", f"Anything you can supply on: What does source number {i} say about fees? (export, report, screenshot, contact's answer). Drop files in /x.")
        row = next(r for r in desk_replay.replay() if r["run"] == eng.run_id)
        self.assertEqual(row, dict(run=eng.run_id, written=11, from_gaps=9, distinct=11, shown=5))
```

- [x] **Step 2: Run it and see it fail**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.ReplayTests -v`
Expected: `FileNotFoundError` for `tools/eval/desk_replay.py`.

- [x] **Step 3: Write `tools/eval/desk_replay.py`**

A note's body is stored as JSON text; decode it before reading its lines. A line that starts with `Drop files in` is not a request.

- [x] **Step 4: Run the test, then the replay on the stored board**

Run: `PYTHONPATH=review:. python3.12 -B -m unittest test_asking.ReplayTests -v`
Expected: `OK`.

Run: `python3.12 -B tools/eval/desk_replay.py`
Expected: one line for each of the stored runs, and a last line in which the largest `shown` is 5 or less. The largest `written` is 60 (the run that the spec measured).

- [x] **Step 5: Write the documents**

In `docs/qa/score-80-plan.md` add a section "Question desk and method additions" that states, in a few lines each: what changed, the replay's result, and that the effect on scores is not measured until Task 13. In `tools/webui/README.md` describe `owner_cards`, `engine_answer`, the `questions` setting and the desk's part of the live line.

- [x] **Step 6: Run the gate and commit**

```bash
git add tools/eval/desk_replay.py docs/qa/score-80-plan.md tools/webui/README.md review/test_asking.py
git commit -m "Replay the stored runs through the desk and describe the new tools"
```

### Task 13: The live comparison (waits for the owner's word)

If the plan `2026-12-24-council-thinking.md` is carried out first, its Task 12 takes the place of this one.

Live runs, rewrites and scoring have been stopped by the owner since 2026-12-23. Nothing in this task starts until the owner allows it. It adds no code.

**Files:**
- Modify: `docs/qa/score-80-plan.md` (the results)

- [ ] **Step 1: Ask the owner for permission to run the stored cases live, and state the cost**

Say how many runs (the cases of the last scored comparison, each once), the model tiers they use, and the model calls the last comparison took.

- [ ] **Step 2: Run each stored case once on the changed engine, with the default `questions="vital"` and no answers given**

Use the commands of the last scored comparison in `docs/qa/score-80-plan.md`. A run must not wait for anyone.

- [ ] **Step 3: Score the runs as before, and compare aspect by aspect with the stored scores**

Pass marks, set now: no aspect falls by more than 2 points against the stored score of the same case; `independence`, `actionability`, `insight` and `depth` do not fall at all on the gold case (`run-580ba707c8`, 85.9); every answer's closing list has at most 5 lines; no run asks more than 2 cards.

- [ ] **Step 4: Read the record of each run**

Check the section "What was asked, assumed and settled": the count of assumed points that decided the answer, and whether any card asked was one that the question already answered.

- [ ] **Step 5: Write the results into `docs/qa/score-80-plan.md`, with the aspects that moved, and commit**

If a pass mark fails, the addition that caused it is named, switched off for that case by its own condition (for example options only from the standard tier), and reported to the owner. Nothing is tuned by looking at one run's score alone.

```bash
git add docs/qa/score-80-plan.md
git commit -m "Record the live comparison of the question desk and the method additions"
```

---

## What this plan leaves out, on purpose

- A branch of work that waits for the owner during a run. The spec gives the trigger for adding it: more than 10% of a run's model calls spent on needs that a late answer overturned.
- Answering cards from the live map. The table and the job's state already hold what the map needs.
- A store of the owner's facts across runs. The chair keeps passing them in `context`.
- Scoring forecasts and signs that have come due. It needs outcomes, and outcomes need time.

## Decisions during implementation

Task 1: `answer` may hold 4000 characters; `input`, `unit`, `sign` and `source` hold at most 300, like `text`.
Task 2: a point raised with no source is stored with an empty one, so the board's `point` action no longer requires `source`.
Task 2: looking for a point and adding it are one step under a lock, because needs are worked in threads.
Task 2: `test_asking.py` imports only what Task 2 uses, so pyflakes adds no line; later tasks add their imports.
Task 3: the gate's context also holds the claims of the owner's files under WHAT THE OWNER SAID, as the design says, so a quote from a file can settle a point.
Task 3: a draft case model without a threshold has no value at which the advice changes, so its inputs are judged by their answers like any other point, not closed as `same_advice`.
Task 3: the reply's kind is stored on every judged point; a kind the board does not know leaves the old one and ends as `not_owner`.
Task 3: the number format of the case model moved to `calc.show`, so the card and the case model share it.
Task 3: the gate's research items go to the front of the backlog, because the second wave offers its first thirty and drops the rest.
Task 3: a point goes to research only when no word, name, code or figure of its text stands in the owner's context, unless the question has it too or it is a function word (`asking.COMMON_WORDS`); over-refusing is accepted, the point goes on to the next tests. Words can only be compared within one script, so a point in another script than any sentence of what the owner said (owner_said and the intent) is refused whole, and a Latin point already for one word of the owner in Arabic script (final review). Not caught, when the gate's model also wrongly calls the point researchable: a detail reworded in the same script, and a few Latin words inside a longer Persian sentence that a Persian point repeats in Persian (Persian text often holds Latin names, so that direction goes by the main script of the sentence).
Task 3: an owner's quote settles a point only when it has at least two words and stands as whole words.
Task 4: an input point's answers are rewritten from the final case model (unless already answered), so the closing line never names the draft's threshold.
Task 4: a point the gate never judged, when the final case model gives its input a threshold, becomes `expired`, `late` with numeric answers and counts for the lesson; without a threshold it reads "Not confirmed by you".
Task 4: a threshold that the final case model no longer has is cleared with its answers; an assumed or `expired`/`late` point becomes `assumed`, `same_advice`, a card stays `expired`, an answered point stays as it is.
Task 4: a run opened before the desk has no closing list, record section or lesson from it; a run with points of an owner kind and nothing to show gets no list of owner facts either.
Task 4: only whole words and separator parts of the question are free for research; the digit and letter runs inside a word only detect.
Task 4: "differed" counts the answered points that have answers and whose answer is not the first of them.
Task 5: a reply to a point in any other state, or with no integer id, is refused as "not a point of this run"; both choice and text, blank text or over 2,000 characters as "give choice or text".
Task 5: a need that was concluded with an answer (marked by its rework lead, which is used at once) is left out of every public board text, and the red team and the disputes treat it like owner material.
Task 5: an answer counts as applied only when every need of its point got its new verdict; otherwise the need keeps its earlier verdict, the failure is noted and the file is tried on a later call.
Task 5: a need that a stopped answer left reopened is concluded without a second rework, and an inbox file whose reading was stopped is read again.
Task 5: a named need that was never concluded is concluded from the owner's evidence alone, without research.
Task 5: a revision whose writing step fails or stops leaves the earlier answer and record files and saves `phase="stopped"`; it uses the measured data as saved.
Task 5: a file of the owner gets its need past the tier's cap (`owner_file`, which the chair's tools cannot send); an answer file without an evidence row is not applied and is read again.
Task 5: an answer file for a point of the run is stored by code, with no extraction: as an on-record statement (rung 4, A, 2), the claim keeping what was asked apart from the owner's words and a part missing after a stop stored on the next read, under one shared need "Owner material: answers", closed without a model; the label "answer n" says which is latest. Other files of the owner are read as before.
Task 5: an unfinished answer concludes only the needs that have not had its verdict, at most twice per need in one process; later tries wait for the next start.
Task 5: a revision that crashes saves `phase="failed"` with the error.
Task 5: an owner's answer reopens a need whatever the rework limit (`owner_answer`, which the chair's tools cannot send) and does not add to the run's own count beyond one; a need that cannot be reopened leaves the file unapplied for a later call.
Task 5: a need concluded on the owner's answer counts the run's `owner://` rows as its own evidence (`close` with `owner_answer`), so an answer can close a gap.
Task 6: engine_resume keeps reopening a run when force_finished is true (the owner's explicit wish); without it any run with a closing note is refused and engine_answer is named.
Task 6: engine_answer starts a revision only when the run's newest revision job is not `done` or an answer file is in neither `inbox_seen` nor `answers_applied`, or when the stored answer is the note that the writer failed (final review).
Task 6: a new engine's pid is written to the run's lock at once (engine_resume and engine_answer), so a second call does not start a second process; a revision's first job state already says `revision`.
Task 6: engine_wait answers at once for a failed job and names engine_answer for a revision that ended early.
Task 7: a point whose source is `intent` never goes to research, whatever the gate's model says.
Task 7: the case model sees the intent only in its final run, not as a draft, because the draft's inputs become points that may be researched. For the same reason the draft gets neither the open owner facts nor rows of the owner's files and answers (final review).
Task 7: for the research test the intent's values count as the owner's words, beside `owner_said`; the list under `assumed` holds field names and does not count.
Task 7: an assumed field with an empty value raises no point; values are put on one line.
Task 7: the schema takes `intent` as any value and `asking.clean_intent` keeps only the filled fields before the frame is stored, so a gap in it cannot refuse the frame; the field names and their types are told to the model by the prompt alone.
Task 8: an option with an empty name, or one already listed (case and outer spaces aside), is left out, and at most six are read; fewer than two give no table. Rulings and rankers' names are matched the same way.
Task 8: a failed ranking call is left out of the pool; with no ranking the options keep their own order, failed ones last. The saved ranking also holds the case model text, and a run asks again only when that text changed (a revision always reuses it).
Task 8: the rankers are also given the question, after the rulings, since a run without an intent would not tell them what is asked.
Task 8: tested options without a meeting do not turn on the writer's parts about the team (ANSWER_STAND, ANSWER_VIEWS).
Task 8: when the call that rules the conditions fails, every option counts as open and is still ranked; a later resume does not repeat it.
Task 8: each ruling's evidence (one line, at most 300 characters) is saved with the ranking and shown on the option's line.
Task 8: a revision adds one line after the reused table: the ranking was made before the owner's new answer, and a changed condition has to be named.
Task 9: asking.close runs before the register and the chair (in _run and in revise), so that every point has its last state; close never changes the status of a point the red team or the register raised (rung not_owner without answers), which therefore never turns into a closing-list question.
Task 9: register() adds nothing on a run opened before the desk, and counts a flip value only when the current case model has it (a fresh model in a revision may drop an input).
Task 9: two points with different case-model inputs are never merged as "the same words", and a point that the gate merges away hands its input to the point that stays.
Task 9: the writer gets the unsigned assumptions as text under DECISION, not only as numbers; a second draft is kept only if it has a verdict, keeps signs and leaves no more uncovered than the first; an "unsigned" sent by the chair is dropped.
Task 9: a red-team assumption that no listed or answered point holds joins the register unstored as number 0; covers is read as "any" and only whole numbers in it count.
Task 10: the blind answer's board is board_text(blind=True): no red-team analysis, and the Disputes and red-team needs show only their evidence, so that a resumed run's stored views stay out. A stance past -2..2 is read by its sign, a probability past 0..1 is ignored, an empty answer is not stored.
Task 11: an address counts as a ground when the whole of it, `http(s)` or `owner://`, stands in what the seat was shown; scheme and host case, one trailing slash, closing punctuation and Persian words run on after a Latin address are ignored. An owner's file name may hold spaces and ends at an extension that `read_inbox` takes.
Task 11: the sign test of the blind answer reads `counted_stances`, the stances behind the counted figures; `stances` stays what the seats said last.
Task 12: a board that is missing or lacks `runs` or `analyses` replays as an empty list; a gap note counts as its question alone, without the fixed wording around it; every stored run gets a line, also one with no request.
Final review: a point settled by `research` or `found` whose input the final case model still assumes, with a flip value, becomes `expired`, `late`, like one judged `same_advice`; such a point keeps the input that the gate's model named, so that the close can find it. One settled by the owner's own words stays settled.
Final review: `engine_wait` on a done job names `engine_answer(run_id, answers=[])` when an answer of the owner is not in the text yet and no engine works the run.
Final review: `asking.apply` marks the final case model as stale (`case_stale` in the run's memory file) when it meets an answer for the first time; storing a new final model clears the mark. The ranking follows, because it compares the model's text.
Final review: a done job returns `open_points`: the closing list in its order, then the other expired and assumed points, ten at most. A `listed` point can be answered, in the owner's own words.
Final review: a merged point keeps in `sign` the id of the point that stays, so that an owner fact counts as given when that point is answered; `asking.open_facts` is the one place that says which facts are still open.
Final review: a point made from an input of the case model reads as the input's meaning (its value where the meaning is empty), never with the internal name; the answer on the other side of the threshold carries the model's `decides`. A point already open in the same words takes the input over.
Final review: an answer leaves a point's rung as it was, so `owner` marks only points that were shown as cards: they alone count for "Asked" and for the limit on cards.
Final review: when the writer fails in a first run, the text and `engine_wait` name `engine_answer(run_id, answers=[])`; `engine_resume` still refuses a finished run.
Final review: a run opened before the desk makes no draft case model.
Final review, known limit: owner facts, points of the intent and inputs of the case model carry no need. An answer to one of them works through the case model, the chair and the writer, not through a need that is concluded again.
Final review: one input of the case model has one point. When a point on it is answered, the close merges the others into it (all but one settled by the owner's own words); when several would take a line, the one that comes first in the order of the closing list stays, so a shown card stays before a point that was not shown. The gate does the same before it makes a card.
Final review: a final case model that becomes impossible or is refused by the calculator is replaced by an empty one, which clears `case_stale`; while the mark is set the close and the register use no final model. The figures of a point whose input the final model no longer has are cleared, and it reads "Not confirmed by you".
Final review: a revision whose writing step failed is saved with `stopped="writer"`, and `engine_wait` says to tell the owner and to start it again only when they ask.
