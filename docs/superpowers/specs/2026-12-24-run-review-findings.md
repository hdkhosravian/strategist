# What the first owner run after the thinking plan got wrong

One standard run of 2026-12-24 (a choice between buying a working asset on credit and holding a store of value, in Iran) was read
from its first call to its final answer. This page lists every defect, its root cause in the code, and what was done.
The owner's own figures and words are left out on purpose. The status column is kept up to date.

## A. Questions the council should have examined and did not

The owner's context named most of these. It is stored in `frame["owner_said"]`, which by design reaches no step that writes a
web query, so no step that draws the map or lists the options ever saw the request (defect 6).

| # | Topic | What the run did |
|---|---|---|
| a | Putting the money into the second partner's own trade | no option; three needs mention it in passing, one line in the answer |
| b | Buying a share of one asset instead of a whole one | no option |
| c | Splitting the money, as an option of its own | only as a remark |
| d | Other stores of value: bank deposit, fixed-income fund, dollar, property, shares | no need, no option |
| e | Repairing or upgrading the asset already owned, with its value and income | an option without a value; ranked second all the same |
| f | Renting the asset out instead of working it; another class of the same asset | no need |
| g | Prices at which used ones are really sold | no classifieds site was tried; list prices of the maker instead |
| h | What private loans really cost, also those owed in gold | six rows, none used in the model |
| i | A full ledger of yearly costs, overhaul included | one row on overhaul |
| j | The second horizon the question asked for | refused in one sentence |
| k | Each option under several futures | not done, though `must_cover` listed it |
| l | The papers of the asset: work permit, title, power of attorney | needs without an outcome in the answer |
| m | Demand for the work the asset does | no need |

## B. Defects

| # | Defect | Root cause | Status |
|---|---|---|---|
| 1 | Main assumptions rested on last year's inflation while the board held a newer and much higher one, and a market rate of credit | the case model saw 120 rows without their dates and none of the council's verdicts or estimates | fixed |
| 2 | Signs for buying that the case model itself contradicts | no check of a sign against the model | fixed |
| 3 | The main case used an income above the council's own estimate | as 1 | fixed |
| 4 | A cost that turned the result was not told to the reader | the writer is asked for one or two inputs only | fixed |
| 5 | The second-ranked option had no value | nothing values the options on one set of assumptions | fixed |
| 6 | Topics the owner asked for were missing (table A) | see above | fixed |
| 7 | A probability more exact than its estimates; two ranges mixed up | the prompt asks for the exact number and gives two pools | fixed |
| 8 | Too long; the leading option had not met its own mark and nothing explained why it leads | no length check; no rule for that case | fixed |
| 9 | The income that decides the result was not among the questions to the owner | the desk let a model reclassify a fact opened as the owner's own to "world" | fixed |
| 10 | Amounts the owner stated stood in 11 of 320 web queries | need titles are used as queries; nothing filters `_search` | fixed |
| 11 | English need titles used as queries on a Persian subject | `conclude` and `deeper` build queries from the title | fixed |
| 12 | Guessed inputs contradict figures on the same board | `calculate` sees the rows of its own need only | fixed |
| 13 | Useful calculations refused without a second try; unit constants refused | no correction round; no troy ounce or billions among the plain numbers | fixed |
| 14 | One calculation stored nine times | no comparison with what is on the board | fixed |
| 15 | Question cards were ready after an hour and shown at the end | `engine_wait` returns them without saying what to do with them | fixed |
| 16 | No six-month change and no price of 18-carat gold in the measured data; a lending rate of 2016 passed as data | not in the desk; no age limit on a pull | fixed |
| 17 | No market price for used assets | no classifieds site among the registered sources | fixed for asking prices (Divar, Bama, Hamrah Mechanic answered on 2026-12-24); prices really paid are still not public |
| 18 | One dead host was asked nine times | a host that keeps failing is only skipped in the next run | fixed |
| 19 | The progress counter stood still for an hour | written at phase changes only | fixed |
| 20 | The owner was asked the same thing in three wordings | the second selection does not see what was already asked | partly: selections no longer repeat themselves; a fact asked at the opening can still return in other words |
| 21 | No event study for an Iranian money question | limited to two fields | fixed |

## C. What "fixed" means here

Each fix has a regression test in `review/test_run_review.py` that failed before it. No live run was made, so whether the answers get
better is not shown. The table A topics are covered by one route: `asked` in the sharpened frame is carried into the map, the team's
checks, the options, the writer's brief and the cold reader. A topic the owner did not name still depends on the options step and the
standard topics of the field.

The full offline gate last passed on the first batch (814 tests). For the second and third batch only the tests that touch the changed
code were run (197 existing ones and the 35 new ones), at the owner's request not to start the tests from the beginning again.

## The bitcoin run of 2026-12-26

Found in the owner's run and fixed on 2026-12-27, each with a regression test (`review/test_btc_run.py`, `tools/claude-shim/server.test.mjs`).

| Defect | Cause | Fix |
|---|---|---|
| The last steps and the written answer failed with "model gateway stayed busy", in two runs and in the chat | The bridge kept the calls of callers that had left, beside their retries; waiting Opus calls held general slots; a full bridge refused calls | A call ends when its caller leaves, Opus calls wait outside the general slots, a full bridge lets calls wait, a hung process is ended by force |
| The chair started a second engine beside the first | Nothing stopped it | `engine_start` refuses unless `parallel` is true |
| No count of target before stop on one year | No code tool and no calculator | `trade_test` downloads a year of hourly candles and counts; the market desk and the odds of proposed trades use it |
| Plain settings such as hours in a window were refused | Only figures of the question or a row were allowed | The source `setting`, for a fixed list of usual lengths |
| Progress showed a step of an earlier phase | The step was never cleared | A new phase clears it |
| A dead engine blocked the resume | A process that ended but was not collected counted as alive | Its state is read |
| "Could not determine delimiter" | A web page or a message was read as a table | The error says what came back; one column is read |
| The rerun of 2026-12-27 lost most of its research when the internet was away from 13:03 to 21:21 | A lost connection counted as a failed step | It pauses the run for up to 12 hours; chat calls wait 8 minutes for it to pass |
| Constants such as 2.576 were refused in calculations | They had no source | A fixed list of constants is accepted |
| The run stopped with 12 questions open | The chair set 60 minutes although the owner set no limit; the tier gives 240 | The tool and the skill say to leave the time out unless the owner set one |
| The written answer asked the owner a question after "ask me nothing" | The mode `never` stopped the cards, not the closing list | The list is written as assumptions |
| The advised position was below the smallest order | Nobody compared the two | The decision compares its amount with the smallest order; no possible step means size none |
| Usual size of moves, volatility over 30 and 90 days, volume of the same hour, the 15-minute trend, open interest, account ratio and funding were missing | Nothing computed or fetched them | The market desk does, from OKX |
| The trade count left funding out without a figure | Funding was not read | `trade_test` returns it as `funding_pct` |

The same defects can appear on any question, so the rules are general since 2026-12-28 (no live run yet):

- The owner's limits, and the form they want for the answer, reach the decision, the writer and the editor in their own words (`Engine.said_text`). Before, only the question did. No step before the last search sees them.
- A form that the owner asks for comes before the three layers. A part without content says so and is not dropped.
- A step has to be possible for this person in any field: smallest quantity, fee, admission, notice period, opening date, permit, dose. Doing nothing is a full answer.
- What changes within hours or days carries the time it was read, and what to do when it has changed.
- The chat sets no limit, deadline or wish that the owner did not state.

Not fixed: Binance's futures candles and order book are not read by the desk, because its interface refuses this region; the figures come from OKX. The engine's own answer does not follow a layout that the owner asks for; the chat puts it into that layout. The fund IBIT is too young for the sections that need four years of history.
