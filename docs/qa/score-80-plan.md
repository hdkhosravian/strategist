# Reaching a score of 80: dissection of the deep run and the plan

Recorded 2026-12-20. The owner set a floor: the council's analysis must score at least 80 out of 100 against the best human strategy teams, and must keep working when the model behind it is weak. This file dissects the war-risk deep run (`run-0e373dd8b5`, Sonnet at medium effort in every role, 70-minute cap), lists every defect with its evidence and fix, and gives the order of work. Nothing here is implemented yet.

## How the score is measured

The earlier 54 was a judgement. From now on the score is computed from twelve criteria, each with a measure, so "80" can be tested and cannot drift with mood. Speed and cost are reported beside the score, not inside it.

| # | Criterion | Weight | Measure | Now | Target |
|---|---|---|---|---|---|
| 1 | Question framing | 6 | Blind judge: resolution is specific, dated and checkable | 80 | 88 |
| 2 | Breadth of angles | 12 | Blind coverage of the expert checklist (`tools/eval/benchmarks.json`) | 55 | 90 |
| 3 | Access to information | 14 | Share of decisive evidence that is an opened record, document or costly action, or computed (rungs 1–3) | 20 | 70 |
| 4 | Depth per angle | 12 | Checklist items covered with substance, not only mentioned; needs per lens; evidence rows per need | 45 | 80 |
| 5 | Evidence discipline | 8 | Decisive figures verified on their page; origins counted once; gaps declared | 70 | 88 |
| 6 | Structured method | 8 | Second look on decisive needs, contradictions examined with evidence, hypotheses matrix, red team with new evidence | 65 | 82 |
| 7 | Probability quality | 10 | Anchored to base rates and market prices, aggregated from independent estimates, stable across reruns (spread under 8 points), scored over time | 55 | 75 |
| 8 | Insight | 10 | Blind judge: non-obvious, decision-relevant findings; actor reasoning; deception check | 50 | 72 |
| 9 | Independence of views | 6 | Estimates made on disjoint evidence; assigned rival cases; model tiers mixed; owner review point | 35 | 60 |
| 10 | Honesty about limits | 4 | Gaps, blocked sources and weak evidence stated | 90 | 92 |
| 11 | Actionability | 6 | Triggers with thresholds and dates, tied to the owner's decision | 60 | 82 |
| 12 | Reproducibility | 4 | Two runs on the same question give the same lenses (overlap over 80 %) and close numbers | not measured | 80 |

Weighted now: about 52. Weighted at the targets: about 80. The targets for criteria 3 and 9 are the hard ones and set the ceiling.

## What the dissection found

Board and transcript facts for the run: 230 model calls in 16 agent sessions; 135 attempts; 15 needs, 10 answered, 5 never touched; 84 pieces of evidence (30 at media level, 6 computed); 9 second opinions; 9 contradictions; 37 leads; coverage 55 %.

### Capacity and structure

| # | Defect | Evidence | Fix |
|---|---|---|---|
| D1 | Too few needs for a deep question | 15 needs; each operator added 1–3; a professional team would hold 40 or more | Expansion in code: each operator is its own scout call with a required minimum of candidate needs; two-level tree (lens → needs → checks); merge and rank by value of information |
| D2 | Five needs were never worked | Gulf mediation, Iran's economy, information environment, China and Russia, calendar: 0 attempts | Already fixed in the stop rule (every need closed or dropped). Add scheduling in code so cheap needs run early |
| D3 | Throughput is about ten analysts an hour | Each analyst took 6–25 minutes and 15–27 model calls; five at a time | Raise concurrency (shim 6 → 12, Hermes children 5 → 10); shrink each analyst's job (D9); cache fetched pages for the run |
| D4 | The chair is a bottleneck and loses information | Chair prompt reached 517k characters; Hermes compacted the conversation twice; 37 of the chair's calls were lead bookkeeping | Move the loop into code (engine): the director model sees only compact board views, never raw reports. Bookkeeping becomes code |
| D5 | No lens leads, no depth 2 | 0 lens nodes | Already required by the stop rule; the engine creates lenses and staffs each |
| D6 | Second opinions cost half the capacity and found little | 9 duplicate analysts; 6 of 9 "contradictions" were the same view in other words, because verdicts are compared as text | Structured verdicts (direction, probability band, key figure); a contradiction only when bands do not overlap or figures differ beyond tolerance. Replace full duplicates with a cheaper verifier that re-derives the decisive claims, and keep full second analysts for the top needs by value of information |
| D7 | Contradictions were settled by the chair alone | 9 `board_resolve` calls, no cross-examination | Engine runs a cross-examination call per real contradiction with the two evidence sets, judged by a reviewer |
| D8 | Leads were all dismissed | 37 of 37 dismissed, most as "watchlist" or "blocked" | Leads scored by value of information in code; the top ones become needs automatically while budget remains |

### Agents' work

| # | Defect | Evidence | Fix |
|---|---|---|---|
| D9 | Each analyst carries a huge transcript | Analyst prompts reached 150–250k characters; `read_page` returns up to 12k characters each and stays in context | Shim keeps only the latest few tool results in full and trims older ones (evidence is already on the board); smaller default page excerpts; one need per analyst session |
| D10 | Search-heavy, record-light | 114 searches, 90 page reads, 12 PDFs, 4 series, 2 tables; 30 of 84 evidence items at media level; 6 computed | Source registry (D14) put in every brief; a rule in code that a decisive need tries a registry source before general search; computed evidence required where a series exists |
| D11 | Field scout was token work | 2 calls, 4 searches, 49 seconds | Scout becomes several narrow calls with required outputs: practitioner method, dimension scaffold, comparable coverage |
| D12 | No actor desks, no backcast indicators, no integrator, no deception check | None appear in the delegation list | Engine steps, each mandatory for the question types that need them |
| D13 | Reviewer brought no new evidence | 3 calls, no search | Reviewer briefs require searches against the leading conclusion; the engine rejects a review without attempts |

### Access to information

| # | Defect | Evidence | Fix |
|---|---|---|---|
| D14 | No knowledge of where primary data lives | Analysts searched the open web for things official APIs publish | Source registry per field with tested endpoints. Reachable today from this machine without keys: Polymarket and Metaculus APIs, Federal Register, World Bank, PubMed, ClinicalTrials.gov, openFDA, Wayback availability, Crossref, SEC EDGAR, Yahoo chart JSON, UN news feeds, FRED CSV, CBI, TGJU. A scheduled reachability test keeps the registry honest |
| D15 | Many primary sites refuse the fetcher | Blocked: reuters, bbc, cnn, iaea, centcom, state.gov, senate.gov, crisisgroup, chathamhouse, axios, metaculus page, jpost | Level-1 routes in code: Wayback availability lookup then the archived copy, RSS and Atom feeds, official APIs. Never disguise the client |
| D16 | Script-rendered pages return nothing | Silent: ukmto, eia, stooq, polymarket page, dvids, aljazeera, time | Enable Hermes' browser toolset for analysts, used only when a page is script-rendered; stop at any captcha or login |
| D17 | Agents still tried hosts known to block | 8 rule violations through Hermes' own `web_extract`, which the board cannot see | The shim checks every requested fetch against the board's blocked list before Hermes runs it and sends the model back once with the alternative routes |
| D18 | Nothing the owner alone can reach is used | Level 7 of the ladder never used | Owner inbox: the run lists what the owner could supply (an export, a paid report, a screenshot, a contact's answer); files dropped in a folder are read in the next round |
| D19 | No paid or licensed data | Reuters, Bloomberg and similar stay closed | Owner decision. Optional keys for one news API and one market-data API would move criterion 3 most |

### Judgement and numbers

| # | Defect | Evidence | Fix |
|---|---|---|---|
| D20 | Probabilities are single judgements | 27 % came from the chair; the earlier run said 33–40 % | Forecast in code: independent estimates from analysts who saw different evidence, base-rate and market anchors as separate inputs, aggregation by median with the spread reported; rerun stability measured |
| D21 | No track record | Forecast freeze requests are handed to the owner and never scored | With standing consent, forecasts are logged and scored automatically; calibration feeds lens weights |
| D22 | Hypotheses matrix and scorecard were used once, with judged inputs | `ach` ×2, `composite` ×1 | Engine fills them from board evidence rows (rung and reliability set the weights) |
| D23 | Findings missing from the answer | China and Russia absent; seven checklist items only mentioned | Answer assembled from the board: one section per lens generated from its verdicts and evidence, then edited by the director; a code check that every lens and decisive need appears |
| D24 | Not reproducible | Not measured; two runs gave different lens sets | Lens library per field kept from past runs and merged with fresh expansion; reproducibility test in the benchmark |

## Working with a weak model

Haiku failed the first spike: it described a tool error instead of calling the tool. Sonnet at medium effort followed the protocol but spent most of its effort carrying long transcripts. The design that survives a weak model moves decisions out of the model wherever code can make them, and makes each model call small, single-purpose and checked.

The engine (`council/engine.py`) drives the run in code and calls the model only for bounded steps, each with a JSON schema and a validator:

1. Sharpen the question (one call; code checks for a date and a checkable event).
2. Expand: one call per operator, each returning candidate needs; code merges, ranks and builds the tree.
3. For each need: plan routes (one call, schema); code fetches registry and URL routes itself, classifies outcomes and logs attempts; the model is asked only to extract evidence rows from one document at a time (schema, with the quote); code verifies each quote on the page; one call writes the verdict from the evidence rows.
4. Search stays an agent step, but narrow: "find three primary sources for this need", returning URLs only.
5. Supervision in code from the board rubric; rework is a new bounded call with the missing items.
6. Verifier, cross-examination, actor desks, backcast, integrator, red team: one bounded call each, fed from board rows.
7. Forecast aggregation, hypotheses matrix, scorecard and the answer skeleton: code.
8. The director model writes only the final prose from the assembled skeleton.

Every step retries on an invalid schema, falls back to a stronger model tier after two failures, and records which tier produced which row. A weak model then fails small and visibly instead of derailing a whole run. Model tiers are assigned by step difficulty: extraction and classification on the cheapest tier, verdicts and cross-examination on the middle tier, sharpening, integration and the final prose on the strongest available.

## Order of work

Each step ends with a measured gate on the benchmarks. No step starts before the previous gate passes.

| Step | Work | Gate |
|---|---|---|
| 1 | Scoring harness: the twelve criteria computed from the board and the blind judge; baseline for war, gold, kidney, lease | Baseline table recorded |
| 2 | Source registry with tested endpoints per field; Wayback and feed routes in code; reachability test | Blocked-primary share falls by half on the war rerun |
| 3 | Shim: veto fetches to blocked hosts before execution; trim old tool results; concurrency 12 | No rule violations; analyst prompt under 80k characters; twice the analysts per hour |
| 4 | Engine, part 1: sharpen, expand per operator, tree, ranking, scheduling, every need closed or dropped | 40 or more needs on a deep question; no untouched need; lens overlap between two runs over 80 % |
| 5 | Engine, part 2: per-need pipeline with code fetching, per-document extraction, quote verification, verdict from rows | Decisive primary share 60 % or more; every decisive figure verified |
| 6 | Structured verdicts, verifier, real contradictions, cross-examination | Under 20 % trivial contradictions; each real one has an examined outcome |
| 7 | Actor desks, backcast indicators, integrator with deception check, reviewer with evidence | Present in the war and gold runs; blind judge insight 70 or more |
| 8 | Forecast aggregation, anchors, rerun stability, automatic forecast log with consent | Spread between two runs under 8 points |
| 9 | Answer assembled from the board with a code check for completeness | Coverage 90 % or more; no lens missing |
| 10 | Browser tool for script-rendered pages; owner inbox | Silent failures fall by half |
| 11 | Weak-model run: the whole pipeline on the cheapest tier with fallbacks | Score within 10 points of the strong-model run |
| 12 | Full scoring on all six benchmarks with the strong model, and a human-reference check | Weighted score 80 or more on each case, or the gap named with its cause |

## What can stop the score at 80

- **Non-public information.** Top human teams have sources and paid data. Without licensed news or market data and without the owner's own contacts, criterion 3 may stop near 60 on geopolitical questions. Markets, law, medicine and business questions depend far more on public records and should pass.
- **One model family.** Independence is built from disjoint evidence, assigned rival cases and mixed tiers. It will not equal a room of different experts.
- **No track record yet.** Probability quality cannot be proven before forecasts resolve; rerun stability and anchoring are the early proxies.
- **The judge.** Blind scoring uses the same model family. Step 12 adds a check against a human-written reference for at least one case; the owner is the natural second judge.

## Decisions for the owner

1. Standing consent to log forecasts automatically in the private journal (needed for criterion 7).
2. Whether to add any paid key (one news API, one market-data API). Not required to start; it decides how far criterion 3 can go.
3. Enabling the browser toolset for analysts (a real browser on this machine, stopping at any captcha or login).

## Implementation status (2026-12-20, code only, no live run yet)

Owner decisions: forecasts are logged automatically (board forecast log with Brier scoring; the protected journal is untouched); no paid keys, free alternatives only; the owner's installed browser may be used headless, with any captcha or login treated as a block.

| Defect | Fix in code | Verified by |
|---|---|---|
| D1 thin expansion | `council/engine.py`: one call per operator with a minimum, pooled proposals ranked by value of information, lens tree, expansion inside every lens | engine run test (deep run, 30+ needs, lens passes) |
| D2 untouched needs | board stop rule (every need closed or dropped) and the engine's `tidy` loop | board and engine tests |
| D3 throughput | shim 12 parallel calls, Hermes 10 children, engine worker pool, trimmed transcripts | shim tests |
| D4 chair bottleneck | the loop runs in code; the chair calls `engine_start` and `engine_wait` and presents the answer; the shim holds the answer until the job is done | engine and shim tests |
| D5 no lens leads | engine creates lenses, expands and closes each | engine test |
| D6 trivial contradictions | structured verdicts (direction, probability band, key figure); contradiction only on a real difference | board tests |
| D7 chair settles contradictions alone | engine cross-examination per contradiction, recorded as an analysis | engine test |
| D8 leads all dismissed | leads carry a value; the engine promotes those above 0.6 | board and engine tests |
| D9 huge transcripts | shim trims older tool results in board runs; the engine sends one document per extraction call | shim tests |
| D10 search-heavy | source registry (`council/sources.json`) given to every plan; computed series evidence | engine test |
| D11 token scout | sharpening as its own strong call; operators as separate calls | engine test |
| D12 missing desks, backcast, integrator, deception | engine steps: actor desks (traces become footprint needs), backcast (indicators become needs), integrator with staging check | engine test |
| D13 reviewer without evidence | red team issues searches, the engine fetches and extracts, then rules | engine test |
| D14 no knowledge of primary data | registry of tested free endpoints per field; `sources` tool | web tests |
| D15 blocked primaries | automatic archived-copy fallback (Wayback availability); feeds in the registry | web tests |
| D16 script-rendered pages | automatic fallback to the owner's browser, headless, empty profile, every connection through a private-refusing proxy | web tests, live smoke check on example.com |
| D17 attempts on blocked hosts | shim sends back fetches aimed at hosts the board knows to block | shim tests |
| D18 owner material unused | owner inbox (`~/.hermes-strategist/inbox/<run>`) read every round; gaps write owner requests | engine code |
| D19 paid data | owner declined; free routes only | — |
| D20 single-judgement probabilities | aggregation in code: median of independent estimates, anchors weighted, interquartile range, red-team shift | engine test (0.27 from 0.25 median and +0.02 shift) |
| D21 no track record | forecast log, `board_score_forecast`, `board_calibration`, due forecasts shown at each start | board tests |
| D22 judged ACH and scorecard inputs | built from evidence rows (rung and reliability weights) and structured verdicts | engine test |
| D23 findings missing from the answer | answer written from a tagged skeleton; missing lens sections are restored by code | engine test |
| D24 reproducibility | lens library per field seeds expansion; reproducibility criterion in `tools/eval/score.py` | board and score tests |
| Weak models | every engine step schema-checked, retried, escalated cheap → mid → strong; unquoted claims discarded | model test |
| Scoring | `tools/eval/score.py` computes the twelve criteria | score test |

Not yet done: the live runs of steps 11 and 12 (weak-model run and full benchmark scoring). They wait for the owner's go-ahead.

## Second round (2026-12-22): what three live runs taught, and what changed

Three mixed-model runs on the war question scored 48, 46 and 47 out of 100 on the old ruler. Rewriting the third run's answer offline from the same evidence raised it to about 60, so most of the loss was in the last steps, not in the search. The causes and fixes:

| Cause found | Fix |
|---|---|
| The writer saw about a quarter of the board | `board_text` gives the writer and the integrator every answer, both analysts' views and the best evidence rows that fit; one new brief for every field |
| The map changed with every run and repeated itself; late phases found the question limit full | `council/core_topics.json` holds fixed topics per field; `select` merges proposals; each phase has a share of the limit |
| No base rate and no market price on the board | two anchors are added by code to the map; `web_mcp.market_odds` reads Polymarket and Manifold directly |
| The forecast was the median of verdict bands that described different events | five independent estimates of one dated event, each with another starting point, pooled as the mean of their log odds, split over separate paths |
| Almost every question was "decisive", so the second analyst was spread thin | at most 3, 8 or 12 decisive questions by tier, each judged by two models on different pages |
| A second analyst's gap overwrote the first analyst's good answer | the first answer stays; the second can lower the confidence or fill a gap |
| Searches used up the page reads | searches have their own limit |
| FRED, Yahoo and TGJU time out from this network; Metaculus hides its numbers | replaced by working feeds; the dead ones are marked `unreliable` |
| The scorer judged Persian answers against an English question | every run is scored against the exact prompt it was given |

### Decisions taken without the owner, as asked

- **Primary sources are counted per decisive question, and the old way is still reported.** `access` is now the share of decisive questions backed by at least two primary origins; `access_rows` is the old share of rows. The old measure falls when the council reads more press beside the same documents. GRADE also rates certainty for each critical outcome, not for each citation. `score_with_row_share` shows the total under the old measure.
- **Two judge families.** GPT (through the Codex CLI and the owner's ChatGPT login, no paid key) and Claude rate every answer three times each. The headline is their mean and both totals are printed.
- **A second checklist per case**, written by GPT from the prompts alone before the core topics existed and not read by their author. A gap between the two checklists would show that the topics were tuned to the first.
- **`architecture` is held out**: no topic list was written for it, so it shows how the council does in a field it was not prepared for.

### The control for "Claude is judging Claude"

Both families wrote an answer from the same evidence and brief; both rated both answers, three times each (means of framing, insight, honesty and actionability):

| | Claude's answer | GPT's answer | Own minus rival |
|---|---|---|---|
| Claude judge | 73.3 | 72.2 | +1.2 |
| GPT judge | 86.9 | 86.4 | -0.5 |

Neither judge favoured its own family in this one pair. They differ in strictness instead: GPT gives about 14 points more to the same text. One question and one pair of answers cannot exclude a bias; no human has calibrated either judge.

### Published practice used

- Panels of judges from different families agree better with people than one large judge: [Verga et al.](https://arxiv.org/abs/2404.18796). Judges favour their own family and hiding names hardly helps: [2611.18616](https://arxiv.org/abs/2611.18616). Much of the measured self-preference is judge error, so a control is needed: [2601.22548](https://arxiv.org/html/2601.22548v2).
- Yes/no criteria agree better with experts than graded scales: [2511.07685](https://arxiv.org/html/2511.07685v1), [HealthBench](https://openai.com/index/healthbench/). One judge call per dimension with an "unknown" exit: [Anthropic on evaluating agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).
- At least three raters for a rating: [reliability of single and averaged ratings](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6330287/).
- Pooled independent forecasts with the market price as an input: [AIA Forecaster](https://arxiv.org/html/2511.07678v1), [2604.18576](https://arxiv.org/html/2604.18576v2).
- Certainty per critical outcome: [CDC GRADE handbook](https://www.cdc.gov/acip-grade-handbook/hcp/chapter-10-overall-certainty-of-evidence/index.html). Few key drivers without overlap or gaps: [issue trees](https://umbrex.com/resources/frameworks/strategy-frameworks/issue-tree/). Primary over secondary sources, wide first and then narrow: [Anthropic's multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system).

Some figures in these sources were read through page summaries, not in full.

### What reading every agent's answer of the war and gold runs showed

All answers, cross-examinations, actor desks, red teams and integrations of both runs were read in full, and the main numbers were checked against live data.

| | Score reported first | After stricter counting | Criteria still below 80 |
|---|---|---|---|
| War (`run-37d7d32fa4`) | 87.2 | 85.4 | method 75, insight 74.5, actionability 76.5, depth 78.3 |
| Gold (`run-850f1c0230`) | 85.9 | 83.5 | method 50, insight 69.2, honesty 78.5, actionability 74.8, depth 73.2 |

The first scores were too high for two reasons. A computed price series counted as a primary source even when it had nothing to do with the question: two of the three "primary origins" behind the question about Israeli plans were a gold token and an oil price file. A second analyst with no evidence at all counted as a second opinion.

Defects found and fixed, each with a regression test:

- **Data files with the newest row first were read backwards.** The US Treasury file gave the 2-year yield of 2 January (3.47 %) as the latest value; it was 4.86 %. The analyst noticed that the row did not fit and left it out. Files are now sorted by their date column, and a file without dates is not used.
- **Computed series carried no name, date or period.** The gold token appeared as "c4: last 3561.84", and weekly or monthly changes were called "20-day return". Agents therefore wrote that no computed indicators existed. Each row now says what is measured, on which dates and with which period.
- **Trade odds were guesses.** The gold plan gave a 50 % chance of a fill, 43 % for the target before the stop and a mean result of about +6 dollars. Resampled hourly moves without a trend give 25-46 % for the fill, depending on how the trigger is read, 37-39 % for the target (break-even is 40 %) and a mean result of about -2 to 0 dollars before costs. The engine now computes these odds and gives them to the second editor.
- **The disagreement with the market was not stated in numbers.** The war answer implies about a 38 % chance of an attack by 31 January, while Polymarket gave 61 % with a two-point spread. The forecast now records both numbers for the market's own date, and the answer has to state the gap.
- **Later analysts did not know what the first one had settled.** Most war answers repeated that the present state was unknown. The settled state now goes to every later analyst.
- **The writer dropped the strongest findings of the integration step.** The brief now asks for the four to six that change the answer most, and for a warning when a finding rests on one starting date.

Not fixed: follow-up questions about the same gap are not merged (the gold price was researched about five times), actor desks cost much and mostly conclude "no move", US force posture in December stayed a gap, and 41 of 53 answered questions have low confidence in the two runs together. The fixes have not been tried in a live run.

### Third round (2026-12-22): depth for every field

The owner judged the answers too general, most of all the gold analysis. The board data agrees. Of 1081 evidence rows in the gold run, 706 came from articles and 21 were computed; no row dealt with copper, mining shares, the yuan or volume by price. The kidney and lease runs had no computed row at all when they were checked. The engine asked for the standard topics of a field and read pages about them. Nobody measured anything.

What changed, for every field unless a line says otherwise:

- **Checks of a specialist for this very case** (`Engine.specialist_checks`). Before the map is made, the strong model names 8 to 12 checks with method, measure, inputs and the result that would change the answer. A check that would read the same for another person, country or instrument is left out. The standard topics are carried by these checks.
- **Case arithmetic** (`council/calc.py`). For each need the model proposes formulas; code computes them. An input must stand in the evidence row or in the question it names, otherwise the calculation is refused. An assumption needs a range and gives a range. A result has the rung and reliability of its weakest input and never counts as a source.
- **Measured data before the analysts start** (`council/desks.py`, `council/market_desk.py`). Markets: ten years of daily prices with volume for 13 funds, hourly and 4-hour bars, volume by price, indicators on four timeframes, what the same indicator states were worth in the past, drivers of the move, the largest days, related markets, the whole option chain, positions of large traders. Geopolitics: ship traffic through the strait concerned and war-sensitive markets. Questions about Iran: free-market dollar, gold coin, inflation.
- **Event study** (markets and geopolitics). Dated political and policy events from the research are set against the price move of that day.
- **A gate against general answers.** When fewer than half of the sentences of a verdict carry a figure, a quotation or a named rule, the need is researched once more. Writer and editor apply the same swap test.
- More pages per need (7 decisive, 4 other) and a larger call budget (700 calls for a standard run). A run will use more of the subscription and take longer.

Checked on live data: daily RSI(14) of GLD for 21 December is 40.8904 here and 40.8903 on TradingView; ADX is 24 against 24.03. The calculator refused an invented rent.

Not proven: the unit tests for this round are written but were not run, and no live run has used it, because the owner asked for no new tests. Medicine and most legal questions have no data desk; they rely on the specialist's checks and the arithmetic. The price sources of Nasdaq and OKX are public but undocumented and can change. COMEX futures volume is not read; the volume of the fund and of one crypto-exchange contract stands in for it.

### Fourth round (2026-12-22): work like an institution's team

The owner asked that the council think like a complete team at Bloomberg or BlackRock. Two findings shaped the design. Telling a model that it is an expert gives no reliable gain (arXiv 2508.19764 finds positive or no significant change), and debate among copies of one model that read the same text is overrated, while a mix of models helps (arXiv 2502.08788). So the procedure is simulated, not the characters. The engine lacked that procedure: its five estimators read the same text, nobody owned a figure, and no step asked what others already assume.

| Practice | Here |
|---|---|
| A desk owns one question, its data and one figure | `council/houses.json`: 6 to 8 seats for each of the seven fields; the strong model adapts them to the case and each seat orders its own checks |
| Views are written before the meeting | `council/committee.py`: each finding goes to at most three seats; papers are written blind, on alternating models |
| Challenge with evidence | Each seat attacks one claim of another seat from its own evidence; the attacked seat answers and keeps or changes its figure |
| What is priced in, and where do we differ (Steinhardt's variant perception) | Every paper and the decision state the common view with its figure, and the evidence for departing from it. Without such an edge the common view stands |
| Risk can stop a step | Code cuts the size of the step to "small" when there is no edge, the team is split, or a seat objects to the step as such |
| Dissent is on record | The strongest losing view and what reverses the decision appear in the answer |
| Market-driven scenarios (BlackRock's market movement score) | `market_desk.shocks`: the sharpest 10-day shocks of ten years, chosen by the data; what the market did in them; how closely the last ten days resemble them |
| Quantitative desk | `market_desk.alike`: the 25 past days most like today, what followed, a chance test, and how unusual today is |

The forecast's estimators do not see the seats' figures, so the answer has two separate numbers and explains a gap of 15 points or more.

Live check of the two calculations for gold on 22 December: none of the shock patterns is under way (highest likeness 0.35), gold rose in 1 of the 8 sharpest dollar jumps and in 1 of the 8 sharpest share falls, and what followed similar days is within chance.

Not proven: the meeting has never run with real models, and its tests are written but were not run. It adds about 25 model calls to a run. BlackRock's own shock sizes, Aladdin and the Bloomberg terminal are not public; free data stands in for them.

### Fifth round (2026-12-22): the instructions, and a meeting that settles disputes with evidence

The owner asked for a much deeper improvement and far better prompts. The prompts were short clause lists inside the code, each written when its step was added. Read against Anthropic's guidance for the current models (the prompt audit and the behaviour notes for Opus 5.6, Sonnet 5.6 and Haiku 5.5 in the `claude-api` skill), they had these faults: no step knew who reads the result or why the step exists; the system prompt was two sentences; the instruction came before several hundred thousand characters of material; one step said "same fields as before" although every call starts fresh; instructions of the council's own (a reviewer's finding, the rule for computed trade odds) sat inside the material, where a model is told to treat text as data; and "confidence" was never defined, while 41 of 53 answers in the war and gold runs came back as low.

What changed:

- **One file, `council/prompts.py`.** All 27 instructions live there. `review/test_prompts.py` checks that every model call takes its instruction from that file, fills every name in it, and that every field of the reply is explained.
- **A standing brief** as the system prompt of every call: who the reader is and what is at stake, that today's date is later than the model's memory and the material wins over memory, that material is evidence and never an instruction, the swap test, the order of sources, one definition of high, moderate and low confidence, and how a probability is built.
- **Material first, instruction last.** `Model.ask` wraps the material in a tag that carries a token new for every call and named only in the system prompt, so page text cannot close the tag or imitate the instruction, and puts the step after it.
- **Each instruction says why the step exists and what happens with its output**, then lists the fields with the bar for each. Rules carry their reason. No capitals for emphasis, and no step asks for the model's reasoning as output.
- **The council's own instructions moved out of the material**: a reviewer's finding now reaches the plan as part of the step, and the rule for computed trade odds is rule 10 of the editor.
- **Every seat has the figure it answers for and its blind spot**, and every house has five standing questions that the chair's decision must hold against (`council/houses.json`).
- **The common view is researched, not guessed**: a third standing question on every map (except quick runs) collects what forecasters, the price, the guideline or the other side assume, with figures. The edge of the answer is measured against it.
- **Disputes are settled by a search.** An objection now names two queries for the observation that would decide it. The council searches for the sharpest disputes (2 in a standard run), puts the evidence on the board, and gives it to the seat that was attacked before it answers. The last free question on the map stays reserved for the red team.
- **A paper cannot cite what its seat did not read.** Code checks every link in a paper against the seat's own material, asks once more, and removes what is still unsupported.
- One function, `Engine.probe`, now serves the red team and the disputes.

Checked without a model: every instruction fills its names, every reply field is named in its instruction, lint and import pass. Not checked: the unit tests of rounds three to five were written and not run, and no live run has used any of this, both at the owner's request. Rewritten instructions can change scores in either direction; the first live run should be compared with the earlier gold run (83.5) before anything else is built on them.

Security review of this round, fixed the same day (tests written, not run):

- **The owner's own files never reach a search engine.** A need that holds such a file has a neutral title ("Owner material 1"), is judged from its own rows also when a reviewer sends it back, produces no leads, and is refused by `_search` and `gather`. Steps that write web queries or new needs (the red team's attack, the actor desks) read the board without these files, and the meeting searches for no dispute when the seats have read one.
- **A figure cannot be written into a formula.** The calculator now refuses any bare number other than numbers of counting and of units (12, 100, 365 and the like); a figure of the case has to be an input with its source.
- **The present state is quoted line by line** instead of fenced with a marker that its own text could repeat.

### Sixth round (2026-12-22): any question, not only the examples

The owner pointed out that gold, war, kidney and lease are only examples: the council has to go as deep on any question, must not lean on the model alone, and should try the browser when a site cannot be reached. The whole pipeline was read again with that in mind.

**What the logs of the four runs show about reading pages.** About a quarter of the pages were not read (61 to 76 of roughly 300 in each run). Three causes: the connection timed out during the handshake (36 and 34 pages in the gold and war runs), the site refused the program with an HTTP error (5 to 23), and the page needed a script (3 to 50). The browser was only tried for the last kind. Fourteen of the lost pages were tried again on 2026-12-22: a second try read 3; the browser read 2 of the 7 that had answered HTTP 403, and 3 showed a bot wall, where the council stops; of the 6 that timed out the browser read none, because it uses the same line (among them wikipedia.org and archive.org, which cannot be reached from this network at all).

| Gap | Change |
|---|---|
| A page that timed out was lost | It is asked for once more (`web_mcp.tracked`) |
| The browser was tried only for script-only pages | Also for a page that refused the program (HTTP 403 or 406, a redirect loop): one normal load, headless, empty profile, no disguise. A captcha, bot or login wall there still counts as a block, and a rate limit (429) or a login (401) is not tried |
| Every lookup of an archived copy cost a full timeout when the archive was unreachable | After one failure the archive is not asked for ten minutes |
| Measured data existed only for markets, geopolitics and Iran | `council/scout.py`: for every question the strong model names up to 8 pulls from ten open services, and code makes them: World Bank indicators, scholarly work (Crossref), medical papers and trials (Europe PMC, ClinicalTrials.gov), US drug labels (openFDA), ECB exchange rates, US-listed shares, GitHub, npm, PyPI. The model gives a subject, never an address; a subject that does not fit the service's pattern is refused. All ten answered on 2026-12-22 |
| The general field had 5 registered sources | 9 more that answered on 2026-12-22 (`council/sources.json`) |
| The answer said "it depends" where a figure could decide | `Engine.case_model` and `calc.study`: the strong model writes the case as one calculation with verified inputs; code computes the result, its range, how far each uncertain input moves it, and the value at which the answer changes. The writer has to show it |
| The largest gap of the kidney and lease answers was the person's own facts, named only at the end | The first step now lists up to five facts that only the person has. They are recorded as a request at once, enter the case calculation as assumptions with ranges, and the answer says at which value each one changes it |
| Seven fixed institutions | The team step first names the institution that is best at exactly this kind of case, its rule and its standing questions; the field's house is the starting point and the fallback |
| The event study read the owner's own files and wrote into the measured data (security review) | It reads the board without them |

What this does not solve: a host that cannot be reached from this network stays unreachable in the browser too. Reading such pages through another network path is a decision for the owner. The unit tests of this round are written and were not run, and no live run has used it.



### Seventh round (2026-12-22): a map that grows from what was found

The owner asked for an architecture that widens itself: where a trader looks at some sides, the council also looks at the others; where a doctor looks at one finding, it brings out what is connected; and it reaches layers that a person in the field does not think of. The board data of the four runs shows that the old architecture could not do this.

- Every run ended with 29 needs. 18 of them were fixed in the first map, before anything had been read.
- The two operators that were meant to react to findings, surprise and negative space, added no need in any of their 12 passes. They were given the titles of the needs and not one answer.
- The six needs per run that did come from findings were single leads promoted one by one, and they repeated one question: six times the gold spot price on 22 December, five times whether the lease has a termination clause (which only the owner can answer), three times the status on 22 December in the war run. Each run produced 168 to 190 leads; the rest was dismissed.
- The step that looks inside a lens was also given titles only and added about three needs per run.

What changed:

| Before | Now |
|---|---|
| The map was drawn once, from the bare question | A first map before reading (`Engine.expand`), then a second wave after each round that reads the findings (`Engine.deepen`) |
| Two blind audit operators | Eight depth operators on the strong model, each reading the answers with their confidence, the leads, and what each seat of the team tends to overlook: surprise, negative space, unstated assumptions, second-order effects, other professions, interfaces between systems, a hidden variable, an analogy from another field |
| Leads promoted one by one | One selection weighs the depth proposals, the best leads and the proposals that found no room in the first map, and merges what asks for the same fact |
| A question that only the owner can answer was researched again and again | The selection sets it aside as a question for the owner; it joins the owner's facts and the answer asks for it |
| Proposals that found no room were lost | They are kept and offered once more in the second wave |
| 30 needs, 3 of them free for findings | 40 needs in a standard run (107 in a deep one): the first map keeps its 18, and 12 are reserved for the second wave |
| The step inside a lens saw titles | It sees the lens's findings |
| The writer listed findings | It also says whose routine view misses a finding |

Cost: a standard run can now hold a third more needs, so it needs more time; a 60-minute limit will often cut the second wave short, and 90 minutes is the fitting limit. The depth operators add 8 calls of the strong model per round.

Not checked: tests written and not run; no live run. Whether the second wave finds layers that matter can only be seen in a run.

### Eighth round (2026-12-23): the plan checked against the code, without running tests

The owner asked to make sure that everything in this plan, and every fault named along the way, is done. Tests and live runs were still not allowed, so the check used what remains: a checklist of every plan item against the code and its call sites, two static analysers, direct calls of the functions that need neither board nor model, and two independent read-only reviews (one of the engine against the board's rules, one of the unrun tests against the code).

The checklist found all 52 items of rounds two to seven in the code and called from the run. The reading found faults that the unrun tests had hidden. All are fixed:

| Fault | How it was found | Fix |
|---|---|---|
| The browser route for a page that refused the program never ran: the refusal was logged first, which opens the board's circuit for the host, and the board then refused the browser the same page | reading `web_mcp.tracked` against `board._route_refusals` | The second try (once more after a timeout, or the browser after HTTP 403 or 406) happens inside one attempt, and the board sees the final outcome. A host that did not answer twice gets one try for its later pages |
| The six depth operators had become part of the board's stop rule, so a chair who works a run by hand could not finish | reading `board._saturation` | `board.DEPTH_OPERATORS`: allowed on a need or a pass, not asked for by the stop rule |
| The owner's own lens never got a pass, so a run with an owner file could not stop as saturated | reading `board._status` | The pass is written by code and says that nothing in this lens is researched on the web |
| A full map skipped the second wave and left the run "not saturated"; a wave after the deadline added needs that nobody could research | reading `_run` against the stop rule | A closing pass when the map is full; no wave after the deadline; what a wave adds gets a full round |
| The vote count crashed when a seat's final answer carried a stop, also the word "none", and the whole meeting was lost without a trace in the answer | a direct call of `committee.tally` | Fixed, with a test |
| With little room the standard topics of a field pushed out the checks of the case team: geopolitics has 16 required topics for 15 places | review of the unrun tests | The team's checks sort first, then the standard topics, then free proposals; what is cut comes back first in the second wave |
| Only 20 unused leads were visible to the engine: the second wave saw 20, and leftover leads blocked the stop | review of the engine | The engine reads every unused lead |
| A lens with a dropped need could not be closed, and an empty lens could be neither closed nor dropped | review of the engine | The board counts a dropped need as finished, and an empty lens may be dropped |
| The clean-up at the end of a run could add needs and undo the saturation | review of the engine | At the end, lenses get their pass from code and no new need |
| A data file that cannot be parsed, an unreadable owner file, a used-up extension on resume or a bad hypothesis list ended the run | review of the engine | Each is now a noted error of its step |
| Owner files read before a stop were numbered again from one on resume, so a new file could be skipped | review of the engine | Read files are remembered across a resume, and a file is numbered by what is on the board |
| Budgets were set for 30 needs | the logs of the four runs: 370 to 397 model calls and 316 to 331 page attempts for 29 needs | Model calls 900 for a standard run (estimate about 640) and 2200 for a deep one; page attempts 1700 for a deep run; the time limit defaults to the tier's: 20, 90 or 240 minutes |
| A quick run asked eight depth operators for one free place | reading `deepen` | Two operators in a quick run |
| Parts of the writer's brief and the heading of the trade odds were still written in the engine, and the lens verdict left seven reply fields unexplained | the checklist and the prompt check | Moved to `council/prompts.py`; the fields are named |

One open point of round two is also closed: what each actor has reason to conceal, and the traces it would leave, now reaches the second wave, so the actor desks feed more than one need.

What was checked on the final state, and how:

- `pyflakes` and `pylint` (errors only) report nothing for the changed modules; every module imports.
- The prompt check: 31 model calls take their instruction from `council/prompts.py`, fill every name in it, and every reply field is named in its instruction.
- Direct calls: the page reader in eight cases (timeout then answer, timeout twice, refusal read by the browser, a wall in the browser, no browser, rate limit, login, private address); the vote count, the size limit, the assignment of findings and the link check of the meeting; the reply validator on the new reply shapes with missing and null fields; the calculator; the four market calculations on seeded synthetic prices (0 of 14 indicator states on random prices called beyond chance; a planted driver of -1.5 recovered as -1.494; a planted shock found in 8 of 8 windows; similar days on random prices say nothing).
- The second reviewer followed the unrun tests through the code and expects the rest to pass; two tests that depend on seeded random numbers were settled by the direct calculation above.

What is still not done, and cannot be without the owner:

- **58 new unit tests have never been run** (26 in `test_engine.py`, 24 in `test_desks.py`, 4 in `test_prompts.py`, 4 in `test_web_mcp.py`), nor the older tests since commit `4ded9da`. They use a fake model and a temporary board, so they cost no model calls. A reading finds faults of the kind above; it does not prove their absence.
- **No live run has used any code since round two.** Steps 11 and 12 of the order of work (a weak-model run, and scoring all six benchmarks) are open; the kidney and lease answers are not scored; bakery and the held-out architecture case have not run. Whether the answers are better is unknown.
- Hosts that cannot be reached from this network (wikipedia.org and archive.org among them) stay unreachable in the browser too.
- Limits that stand: no data desk for legal texts (a legal question in Iran gets the currency and inflation figures and the open-data pulls); COMEX futures volume is not read; the actor desks still cost eight calls; a lens opened by the second wave is not expanded from the inside; US force posture has no measured source.

### Ninth round (2026-12-23): the tests run, and Persian written to a standard

The owner lifted the limit on tests and asked that the persian-writing skill (MIT licence, https://github.com/ali2000hos/persian-writing) be used for the quality of Persian, in the agent and elsewhere.

**Tests.** The whole suite ran for the first time since round two: 75 groups, 606 tests, all pass; the gateway's 25 tests pass. The 58 tests written during the pause passed on their first run, after the faults of round eight had been fixed by reading.

**Persian.** Three places write Persian for the owner: the engine's writer, its editors, and the chair in the chat.

| Where | What changed |
|---|---|
| The writer's brief (`prompts.PERSIAN`) | The register is named (formal but human), with the verbs to use and the phrases that mark Persian as bureaucratic or machine-made; the rules for half-spaces, Persian letters and digits, punctuation, dashes and the ezafe; no line of Persian begins with a Latin word |
| After the answer is written and checked (`Engine.polish`, `council/persian.py`) | The skill's cleaner fixes the typography that code can fix. Its linter and a list of tells find the sentences that need a rewrite; one call of the strong model returns exact replacements. Code refuses a replacement, and a cleaning pass, that changes a figure or a link. A line that has to begin with a Latin name, such as an entry of the source list, gets an invisible right-to-left mark so that the screen lays it out from the right |
| The chair (`skills/strategy-council/references/persian.md`, `hermes/SOUL.md`) | A reference with the same rules, read before the chair writes Persian |

The skill is read from where it is installed (`~/.claude/skills/persian-writing`, or the path in `COUNCIL_PERSIAN_SKILL`). Without it the engine keeps a small built-in pass and its own list of tells. Tried on the four stored answers: every figure and every link survives; the old kidney answer has nine passages for the editor and 27 lines that needed a direction mark, the gold answer none and two.

A correction of the second editor may now delete text: the reply check used to reject an empty replacement, although the editor's brief allows it.

### Tenth round (2026-12-23): other ways to the data when a page does not open

The owner asked whether the data behind pages that do not open can be collected another way. The attempt logs of five runs (four old ones and the gold run in progress) hold 336 pages that were not read:

| Why the page was not read | Pages | Typical hosts |
|---|---|---|
| The line failed: timeout or broken handshake | 140 | query1.finance.yahoo.com, ofac.treasury.gov, en.wikipedia.org, archive.org, boj.or.jp |
| The site refused the program (HTTP 4xx) | 86 | kalshi.com, optioncharts.io, tradingview.com, ssga.com |
| A bot wall or a script-only page | 81 | wikihoghoogh.net, pmc.ncbi.nlm.nih.gov, stooq.com |
| Our own handling of the address | 17 | addresses with spaces or Persian letters, a file address that answers with a page |
| Other (redirect loops, server errors, empty data files) | 12 | dx.doi.org, sums.ac.ir |

The largest group is not a refusal by the site: the host cannot be reached from this network at all. Each cause got the route that fits it, and a refusal by a site is still respected.

| Cause | Route added | Tried on real addresses |
|---|---|---|
| A host that this network cannot reach | A reader service on another network (`web_mcp.relay`, r.jina.ai, free and without a key). Only the address of a public page is sent. The page's own text comes back, so a quotation is still checked against it, and the page is cited by its own address. A host that did not answer twice is not asked directly again in the run. Set `COUNCIL_READER=` to turn the route off | wikipedia.org read: 76,422 characters; a second page of the host in 10 seconds instead of 35 |
| The archive that cannot be reached | The archive's lookup goes through the same reader, so an archived copy of a refused page can be found again | example.com: snapshot found |
| An address with a space, or a redirect to one | Spaces are encoded like letters outside ASCII | the UCL file that failed as malformed: 54,198 characters |
| A redirect to a long signed address | A redirect may be up to 2,000 characters; an address we are given stays at 400 | |
| A file address that answers with a page | The page is read | |
| A PubMed Central article under another form of its address | `open_copies` knows the forms without the PMC prefix and with a PubMed number, and a third full-text service | both forms read |
| A market page on Kalshi (rate limit) | Its record from the exchange's public service | 84,969 characters of the record |
| A DOI whose page loops | Its abstract and details from Europe PMC, cited by the DOI | read |
| Sources marked unreliable (Yahoo, FRED) | No longer offered to a plan: they time out from here and cost attempts | |

What was not built, on purpose: a way past a site that refused the program (HTTP 403, a bot wall, a login). Those pages go to the browser once and then to another source, as before. wikihoghoogh.net answers every address, also its data interface, with a script page; only the browser reads it.

The reader service is a third party. It sees the addresses of the public pages it is asked for, as a search engine sees the queries; nothing about the owner is sent, and a need that holds an owner's file never fetches at all.

### Eleventh round (2026-12-23): the first live run of the new code, and an answer that reads simply

**The live gold run** (`run-580ba707c8`, standard, 90 minutes, 592 model calls) ended as saturated and scored **85.9** against 83.5 before; the GPT judge gave 87.7 and the Claude judge 84.2.

| | Old gold run | New gold run |
|---|---|---|
| Needs | 29 | 39 |
| Needs drawn from findings | 6, one question repeated | 14, all different |
| Evidence rows | 1,081 | 2,377 |
| Rows computed by code | 21 | 143 |
| method | 50 | 100 |
| insight | 69.2 | 70.7 |
| actionability | 74.8 | 68.2 |
| depth | 73.2 | 75.8 |
| independence | 80 | 55 by the old count, 70 counting pages read |

Still below 80: independence, actionability, insight, depth, reproducibility (77.8, measured against the old run's map).

What the run and the judges showed, and what changed:

- **The red team's question was dropped** in this run and in the earlier lease run: a weak verdict started one more search that failed on a missing field. Fixed.
- **Second opinions starved.** The first analyst had used the whole page budget of five decisive needs. The board now gives the second analyst pages of its own, and the deeper search skips pages already used.
- **Independence was undercounted**: both analysts' calculations on the same measured data counted as a shared page. The measure counts pages read; the old count is reported beside it.
- **Two runs at once lost steps**: the gateway has 12 slots, and a call gave up after three minutes of "busy". A busy gateway is now waited for (about 17 minutes) and does not count as a failed call. When the writer fails all the same, the text says first that it is not the written answer.
- **Judges' critique of the answer**: findings buried under tables, horizons given as ranges without reasons, two different end dates, signals that only said "look again", price-implied chances read as forecasts. All are now rules of the writer's brief.

**The owner's verdict on the answer: too complicated.** It should open in very simple language, explain the matter simply, and only then go into details, structured for the subject; it should read well enough to be shared as it stands; it should not display the research's own dark spots; and the system should remember its weaknesses so that they do not return on other questions.

| Asked for | Built |
|---|---|
| Simple first | The writer's brief has three layers: the answer in plain words (two to four sentences, no term of the trade), a short plain explanation (the reasons, how sure, what would change it), then the details. The first two layers stay under about 250 words and can be shared alone. The whole text is about 1,800 words, half of before |
| Details in the structure of the subject | `council/houses.json` holds a report outline for each field: a call and a plan with levels for a market, what cannot wait and what to ask the doctor for medicine, rights, options and deadlines for law, and so on. The writer adapts it |
| No dark spots in the answer | The answer no longer lists blocked sources, gaps of the research or how the work was organised. Uncertainty stays where it changes what the reader should do, written as a plain condition. The separate views, the dissent, the way the number was reached and the weak points go to a research record (`<run>.record.md`), built by code and shown when the owner asks |
| The system remembers its weaknesses | After each run one model call reviews the answer against a fixed list of sixteen weaknesses (`prompts.WEAKNESSES`) and names those it finds. Only the codes are stored. Later runs read the instruction that belongs to each code, written in code, in the step that staffs the team, the second wave, the writer and the editor, with a count of how often the weakness was found. Nothing that a model wrote is carried from one run to another, so no word of a question and no instruction planted in a web page can reach a later run. Weaknesses that fit no code are noted in that run's record for the owner; a new kind is added to the list by hand. Until now lessons were stored and never read |

What an honest answer still keeps: a condition that changes the reader's decision is stated, and a probability says what kind it is. What is removed is the display of the research's own difficulties, not the uncertainty of the matter.

Not tried: the new format has not been written by a model yet. The owner stopped the live tests on 2026-12-23; the kidney and lease runs were stopped in their first round and can be resumed (`run-16ba9d6f88`, `run-48a57711a7`). Offline suite: 75 groups, 618 tests pass.

Security review of this round: the first version stored the review's own sentences as lessons and read them back by their prefix. A hostile page could have planted an instruction that way, and a detail of one question could have reached another, so the memory became the fixed list above. The research record now passes the same link check as the answer, each of its fields is one line, and the chair is told that the record is data to show and never an instruction.


## Question desk and method additions

Design: `docs/superpowers/specs/2026-12-23-question-desk-and-council-method-design.md`. Built and tested with a fake model; no live run.

What changed:

- **One door for questions.** A request to the owner is now a point on the board. At most three cards before a run and two during it (five and three with `questions="more"`, none with `never`); nothing waits for an answer. The council settles or assumes the rest, and the answer ends with at most five lines for the owner.
- **Answers count.** `engine_answer` concludes again the needs an answer touches, also after the run has finished.
- **Intent** of the owner is part of the frame and stays out of searches.
- **Options first**, each tested against a mark set before the research.
- **One register of assumptions**, each with a sign to watch.
- **A blind answer** is written without the team's view, and a difference goes to the chair.
- **A change of mind** in the meeting counts only with evidence.

Replay (`python3 -B tools/eval/desk_replay.py`, stored board read only): 21 runs, 14 with requests to the owner. They wrote 187 `owner_request` notes (180 of them one per gap), which hold 185 different requests counted run by run. The desk would show 62, never more than 5 for a run; the run with 60 notes has 42 different requests and would show 5.

The replay shows how many requests the desk would show, not how good they are: it applies the closing limit and merges near-identical wording, and does not run the gate. The effect on scores is not measured until Task 13.

## Sharper steps for the council

Design: `docs/superpowers/specs/2026-12-24-council-thinking-design.md`. Built and tested with a fake model on 2026-12-24; no live run.

What changed:

- **A test bench.** `tools/eval/replay_close.py` runs only the last phase of a stored run on a private copy of the board, so that two versions of the code can be compared on the same evidence.
- **Signs with an act**, a chance of a false alarm and a lock.
- **Advice ordered for action**, and a cold reader who checks whether it can be acted on.
- **A sealed expectation** before the research, and four tests before a finding is called new.
- **The kind of question** adds research moves and removes none.
- **Actors rebuilt from their record**, not from an imagined point of view.
- **Rows and origins counted** for each need, so that seven citations of one agency count as one source.
- **Two assumptions together:** the case model says where the answer turns when the second one is at its bad end.
- **A second, blind reading** of up to three figures that nearly turn the case.
- **A frozen copy** of the advice, and a list of signs that are due.

Limits: most of the evidence behind these steps comes from people, not from models. The effect on scores is unknown until the live comparison (Task 12 of the plan), which needs the owner's consent. A step that lowers a score is taken out again.
