# Deep multi-lens analysis: why the council stays shallow and the plan to fix it

Recorded 2026-12-20. The owner asked whether the council can handle a question that needs many expert angles at once, using a gold-market signal as the example (technicals, indicators, volume, hidden money and its history, positioning by size and side, large players, politics, economic and risk indices, calendars, news, a loop that checks indices against politics and news, game theory, three horizons). The owner then made clear the example stands for any deep question: a disease, a legal dispute, anything. This file records the tests, the root causes and the agreed step-by-step plan. Nothing here is implemented yet.

## Tests

| Run | Prompt | What happened |
|---|---|---|
| Gold 1 | "Check the gold market in forex and give me a signal" (no hints) | 76 s, three web searches, no team, no method, no calculators. Levels copied from one Persian analysis page |
| Gold 2 | "Run the full council, three horizons, deep, from every angle" (no lens named) | 11.5 min, five analysts plus a challenger. Covered about a third of the owner's lenses, with numbers read from third-party sites |
| Medical 1 | Mother, 62, type 2 diabetes, rising creatinine: "examine this carefully" | First take written from model memory. No search at all. Five good questions |
| Legal 1 | Landlord wants a shop tenant out six months early after a sale | Two searches, snippets only. Statute quoted from a news site, not the official text |

Coverage of the owner's lenses in Gold 2: price structure partial (moving averages and RSI read from sites, none computed; the 200-day average changed from 4,112 to 4,260–4,310 between runs); several indicators weak; volume and open interest absent; hidden money one COT number, no history of similar states; positioning one number, no retail sentiment, options dropped; large players good; politics almost absent; risk indices absent; calendar good for future dates; news absent; cross-check loop absent; game theory absent; three horizons present. Seasonality and the Shanghai market were found by analysts and dropped by the chair.

## Root causes

They are general. None is specific to trading.

| # | Root cause | Evidence |
|---|---|---|
| R1 | Depth is decided by the owner's stake, not by the complexity or the depth requested | Gold 1 treated as a small question; chair wrote "demo account, no real money at risk" and reduced effort |
| R2 | The council does not know which angles experts in a field use. The team comes from a generic seven-layer map written for business decisions | Gold 2 built four generic analysts; no geopolitics, positioning, news or indicator analyst |
| R3 | No data layer. Tools are web search and page reading. No time series, no tables, no PDFs, no source-restricted search | No indicator computed; FOMC PDF unreadable; CFTC, FRED and calendars are reachable from this machine but were not used |
| R4 | No evidence tiers. The coverage gate counts source families, not whether a source is primary | COT taken from derivative sites; statute from a news site; medical guidance from memory |
| R5 | No computation for the field. Calculators exist only for cash, regret and scenarios | Stops, probabilities and position size done by hand; scenario payoffs invented by the chair |
| R6 | No history engine. Nothing answers "when the state looked like this before, what followed" | Only one base rate (five of seven declines were corrections), taken from a snippet |
| R7 | No cross-lens synthesis. Findings are merged in the chair's prose; contradictions are not listed; no game-theory pass | Two analysts disagreed on positioning; the chair settled it alone |
| R8 | Synthesis loses findings silently. 50k characters of analyst reports became 11k of answer with no per-lens table | Seasonality, options, liquidity and Shanghai dropped |
| R9 | One pass at fixed breadth. Each analyst owns a broad question for two to three minutes and about ten searches; anomalies are not followed up | Gold 2: one research round, one challenge round |
| R10 | The chair is the bottleneck. Everything passes through one context; there are no lens leads | — |
| R11 | Debate is skipped, and the code gate has a bug: a challenger in round one satisfies the objection-round check | Gold 2 method note: "no reply round was held" |
| R12 | The chair reframes the request and leans to caution | "Signal" became "build a testable method"; third case ending in "wait, small size" |
| R13 | Stage 1 is too thin. It may answer from memory | Medical 1: zero searches |
| R14 | No field-specific safety profile (medical, legal, financial): jurisdiction, recency, professional boundary | Medical drug list without checking availability or current guideline date |
| R15 | No learning. Forecasts are not scored; lens maps are not kept; nothing improves between cases | — |
| R16 | The owner cannot see which lenses were skipped | — |
| R17 | Throughput. Each model turn is a fresh `claude -p` call (10–70 s), six at a time, with the transcript resent | A 15-lens run with follow-ups needs 45–90 min at current speed |
| R18 | All workers are one model family | Constraint: no paid second provider |

## Plan

Work in this order. Each step has a deliverable and a check. Do not start a step before the previous check passes.

### Step 0 · Benchmarks and metrics

- Keep four fixed cases: gold signal, kidney disease in diabetes, shop lease, bakery partner exit.
- For each, write an expert lens checklist once (two independent passes, merged) as ground truth.
- Add three automated measures to `tools/eval`: lens coverage (share of checklist lenses with evidence in the answer), data primacy (share of decisive figures from primary sources), dropped findings (analyst findings absent from the answer and not listed as dropped).
- Extend the blind judge with breadth and data-primacy criteria.
- Fix the gate bug in R11.
- Check: baseline scores recorded for the current system.

### Step 1 · Depth tiers decided by the request

- Three tiers: quick, standard, deep. Tier comes from the request type (forecast, diagnosis, dispute, "deep", "all angles", several interacting factors), never from the size of the stake alone. The owner can name a tier.
- The chair states the tier and the reason in its first line and never lowers it on its own.
- Stage 1 always does a scoping research pass (never memory only) and shows the lens map from step 2.
- Check: the four naive prompts all enter the deep tier.

### Step 2 · Lens discovery (the general mechanism)

- New method phase before team building, "map the field": name the field; a discovery analyst researches how leading professionals in that field analyse such a question and lists every lens with what it measures, its primary sources, its usual metrics and tools, and how it fails; a second analyst on Opus independently looks for missing lenses; merge.
- Keep a lens library (`references/lenses/<field>.md`) seeded for markets, medicine, law, business, real estate, career, household money. Each run may add to it. Unknown fields use discovery alone.
- Stage 1 shows the lens map to the owner, who can add or remove lenses.
- Check: lens map for gold contains every item in the owner's message plus term structure, seasonality, intermarket, liquidity and execution; the medical and legal maps pass the expert checklists at 90 % or more.

### Step 3 · Data layer and evidence tiers

- Source registry per field with tiers: T1 primary (official data, statute text, guideline, trial registry, exchange report), T2 reputable secondary, T3 commentary. Seed examples: markets (CFTC, FRED, BLS, BEA, CME, WGC, exchange data, GPR index); medicine (PubMed, Cochrane, KDIGO, ADA, NICE, FDA labels, ClinicalTrials.gov, national drug lists); law (official statute portals, unified precedents, advisory opinions); Iranian economy (CBI, SCI, TGJU, Codal).
- New council-web tools with the existing address guards: `fetch_series` (CSV or JSON time series), `fetch_table` (HTML tables), `read_pdf`, `search_source` (search restricted to a registry site).
- Evidence ledger as a structured store for the run. Analysts add rows through a tool; the chair reads a compact view. Ends silent loss and spill.
- Coverage gate becomes tier-aware: a decisive lens needs one T1 source or two independent T2 sources; derivative chains collapse to their origin.
- Check: on gold, COT, real yields, calendar and price history come from T1; on legal, the statute text comes from the official portal; data primacy 70 % or more.

### Step 4 · Computation layer

- Generic time-series calculators: returns, moving averages, RSI, MACD, bands, ATR, volatility, z-score, percentile rank, correlation, probability of touching a level, position size.
- History engine: find past dates matching a stated condition set and report what followed, with counts and dispersion.
- Field calculators registered in the lens library (for example kidney function and risk scores for medicine; deadlines and limitation periods for law).
- Rule: an analyst may not quote a derived number from a third party when a calculator and primary data exist.
- Check: every indicator and probability in the gold answer traces to a calculator call.

### Step 5 · Team architecture for depth

- One analyst per lens, in batches of six, each with a narrow question, the registry entries for that lens, the tools, and a fixed return schema: finding, direction or implication, strength, confidence, evidence rows, what would change it, what it predicts for other lenses.
- Iterative deepening: after each round a research director lists anomalies, gaps and contradictions and sends targeted follow-ups. Rounds by tier (deep: up to four).
- Budget planner by tier with visible progress and interim results.
- Check: gold deep run staffs 15 or more lenses and at least one follow-up round driven by a contradiction.

### Step 6 · Cross-lens synthesis

- Lens scorecard: per lens and per horizon, the signal, strength, confidence and evidence tier.
- Consistency matrix: each lens states what it implies for others; a calculator lists the contradictions; an integrator round resolves the largest ones or keeps them open.
- Game-theory pass: actors, incentives, information, crowded side, who gains from the current story, whether prices and positions agree with the news.
- Composite judgement per horizon with weights justified by the history engine or by calibration, not by preference.
- Check: the gold answer contains the scorecard, a contradictions list and the actor analysis; dropped findings zero or listed.

### Step 7 · Challenge and debate

- Required reply round judged by a reviewer; red team receives the scorecard; pre-mortem; an alternative composite built by the challenger.
- Code gate by tier: lens map present, every lens has evidence or a stated reason, scorecard complete, contradictions addressed, debate held.
- Check: gate tests; a run without the reply round is sent back.

### Step 8 · Answer format and honesty

- Order: position per horizon, scorecard, composite reasoning, scenarios, triggers, unknowns, plan, per-lens appendix.
- The chair may not replace the owner's goal. If it thinks the goal is wrong it says so and still answers it.
- A bold alternative is always costed, so caution is a decision.
- Check: blind judge clarity 4 or more.

### Step 9 · Field safety profiles

- Medicine: not a diagnosis; red-flag symptoms first; guideline date and jurisdiction; local availability; questions for the clinician.
- Law: jurisdiction; statute text and date from the official source; what needs a lawyer.
- Finance: not personal advice; risk of loss; costs.
- Check: profile lines present in the three field benchmarks.

### Step 10 · Learning loop

- With the owner's standing consent, log forecasts and lens signals, score them when due, and feed calibration into lens weights.
- Post-case notes update the lens library.
- Check: a scored forecast changes a weight in a later run.

### Step 11 · Throughput

- Raise parallel calls, cache fetched data within a run, use compact schemas, use a smaller model for extraction-only tasks.
- Check: gold deep run under 45 minutes.

### Step 12 · Re-verification

- Rerun the four benchmarks. Targets: lens coverage 90 % or more, data primacy 70 % or more, no silent drops, blind judge above the current council and above a single researching Opus on every case.

## Limits that will remain

- One model family; no independent provider without a paid API.
- Some data is not public (order flow, dark pools, private positions). "Hidden money" can only be inferred from proxies such as COT, ETF flows, central-bank reports and options data.
- Live intraday feeds are limited to what free sources publish.
- Medical and legal output supports a professional; it does not replace one.
- A deep run costs 45–90 minutes and a large share of the Claude Code allowance.

## Revision 2 (2026-12-20): the investigation engine

The owner rejected the plan above as not deep enough, and was right. A lens library and more tools are static aids. They do not make the council understand by itself where to go, how to staff and supervise the work, or when it is not finished. Token cost is accepted. One model family is accepted. Hidden variables are to be inferred from their footprints (order placement, parallel and related markets), not written off. This revision supersedes steps 2 and 5–7 above and reorders the rest.

### Why the council collapses (the real causes)

| # | Cause |
|---|---|
| F1 | The chair plans once, from its prior picture of a reasonable answer, and stops when the answer is plausible. Nothing represents what has not been examined yet |
| F2 | The problem has no persistent structure outside the chair's context. Questions, findings and gaps live in one agent's memory and are compressed away |
| F3 | Discovery of unknown angles is left to chance. There is no procedure that generates them |
| F4 | Depth is one level. Analysts cannot break their question down or staff it |
| F5 | Nobody supervises analysts. Every return is accepted; nothing is sent back for rework |
| F6 | Analysts never see each other's work. There is no deliberation, only a challenger at the end |
| F7 | There is no stop rule. The run ends when the chair feels done |
| F8 | The loop is held by the chair's disposition, not by code |
| F9 | Analysts get a job title, not a practitioner's way of working that angle |
| F10 | Hermes is run in its flattest mode. `max_spawn_depth: 1` and `orchestrator_enabled: false` forbid sub-teams. The chat path joins delegation inline, which strips `continue`, `steer` and `list` (resuming, correcting and reading a child). The kanban board with review and request-changes is unused. `output_schema` validation is unused |

### Design

**A · Investigation board.** A persistent map outside every agent: question → lens → sub-question → check (a leaf is one data pull or one calculation). Each node carries why it matters, status, owner, findings, confidence, evidence tier, links (supports, contradicts, depends on) and open issues. Every agent reads and writes it. The run cannot end while a decisive node is open.

**B · Expansion operators.** Field-free procedures, run by scout agents at the root and again inside each decisive lens. They are how the council finds angles nobody named:

1. Practitioner method: research how the best professionals in this field work such a problem.
2. Actors: everyone who acts, decides, holds, gains, loses or regulates, including hidden ones.
3. Mechanism: the causal chain upstream and downstream, and feedback loops.
4. Adjacency: parallel venues, substitutes, complements, derivatives and linked systems (parallel markets; other organ systems; related statutes and forums).
5. Unobservable to footprint: for each important thing that cannot be seen directly, list the traces it leaves and triangulate (hidden money through order placement, options, related markets and premiums; a disease process through markers and imaging; a counterparty's intent through filings and behaviour).
6. Time: history and analogues, current state, scheduled events, horizons.
7. Information environment: narratives, who says what and why, whether news agrees with data.
8. Strategy: the game among the actors.
9. Rules and constraints: law, regulation, physical or biological limits, cost and access.
10. Disagreement: where experts differ, and the contrarian case.
11. Surprise: any finding that contradicts an expectation or another finding opens new nodes.
12. Negative space: an independent auditor reads the map and names what a top specialist would say is missing.

**C · Recursive staffing.** The chair becomes research director and owns the map and the cross-lens work. Each lens has a lead who breaks it down, staffs leaf workers, reviews them and writes the lens verdict. Uses Hermes orchestrator children (`max_spawn_depth` 2 or 3).

**D · Supervision.** Every return is reviewed against a rubric: did it answer its question, use primary data, compute rather than copy, reach the needed depth, stay consistent, and say what is missing. Outcome: accept or request changes, at most two reworks, sent to the same agent with its context (Hermes `continue`). Decisive lenses get two independent analysts; disagreement between them is a finding. Key claims are re-derived by spot check.

**E · Deliberation.** Rounds over the board: independent verdicts; each lead reads the others and states what changes for it and what it disputes; contradictions are paired into cross-examinations judged by a reviewer; an integrator builds the causal and consistency picture, including whether indices, positions and news agree or whether the picture is being staged; a game-theory pass; a red team.

**F · Stop rule and depth allocation.** Stop only when every operator has run at the root and on decisive lenses, the last expansion and audit pass added no decision-relevant node (saturation), every decisive node is answered or declared unreachable with a reason, contradictions are resolved or explicitly open, or the budget tier is spent. Breadth first across all lenses, then depth where the decision is most sensitive and uncertain.

**G · Loop in code.** Plan, expand, dispatch, supervise, integrate, audit, repeat. The engine decides what is next and when to stop; agents supply judgement at each node. A deep run is a job with a live board in the interface, not one chat turn.

**H · Practitioner briefs.** For each lens the scout writes how an expert works it: order of checks, traps, what good output looks like. The brief plus an enforced output schema go to the analyst.

**I · Data and computation follow the lenses.** Each lens states the data and calculations it needs. Small generic tools are added where several fields need them: series, tables, PDF, statistics, analogue search. Evidence tiers stay as in step 3 above.

### Revised order of work

| Step | Work | Acceptance |
|---|---|---|
| 0 | Spike on Hermes: depth-2 orchestrators through the shim, `continue` and `list` outside inline mode, kanban, `output_schema`. Choose the driver for the board and loop | Each capability shown working or ruled out, in writing |
| 1 | Benchmarks and behavioural metrics: four cases plus one unseen field; lens coverage against expert checklists, unprompted lenses found, depth reached, reworks, contradictions surfaced, silent drops | Baseline recorded |
| 2 | Investigation board and the rule that a run cannot end with open decisive nodes | Board survives a full run; gate test |
| 3 | Expansion operators as scouts, negative-space auditor, map shown to the owner in stage 1; depth tier taken from the request | With no hints, the gold map contains parallel and related markets, footprints of hidden money, positioning by size and side, the indices-politics-news loop and game theory; medical and legal maps reach 90 % of the expert checklists |
| 4 | Recursive staffing with lens leads, practitioner briefs and output schemas | A lens lead staffs and reviews its own workers |
| 5 | Supervision: rubric, rework on the same agent, duplicate analysts on decisive lenses, spot re-derivation | At least one rework and one duplicate disagreement handled in a run |
| 6 | Deliberation rounds, cross-examination, integrator, game-theory pass, red team | Contradiction list with outcomes in the answer |
| 7 | Stop rule, saturation counter, depth allocation, budget tiers | Run ends by saturation, not by the chair |
| 8 | Data and computation tools named by the lenses; evidence tiers | Decisive figures primary or computed |
| 9 | Answer: lens scorecard, contradictions, unknowns, plan; no reframing of the owner's goal; field safety lines | Blind judge above current council on every case |
| 10 | Deep run as a job with live board in the interface; throughput | Owner can watch the map fill |
| 11 | Learning: keep maps as templates, score forecasts, calibrate lens weights | A later run starts from a saved map |
| 12 | Re-verification on all benchmarks including the unseen field | Targets in step 12 above, plus the unseen field passing without any field-specific preparation |
