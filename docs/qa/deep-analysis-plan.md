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

## Revision 3 (2026-12-20): professional practice, blocked access and bounded depth

The owner raised three further points. An agent that cannot reach a source tries twice and gives up, and an important part of the data is lost; it should move to an equivalent source, then to another kind of source, then research another way, without looping forever. The examples (trading, medicine, law, a question such as "will there be a war between Iran and the United States") stand for any hard question, where the agents must think about where to look, find the hidden side and use real information rather than media and social noise. And the design should rest on how professional teams in trading, politics, law, finance, planning and systems architecture actually work. Five research passes were run. This revision adds to revision 2; it does not replace it.

### What the research found

Sources marked (read) were opened by the researcher; others were seen as search summaries only and their wording is unconfirmed.

| Field | Practice | What it gives the council |
|---|---|---|
| Intelligence | Requirements are broken down: priority requirement → indicators → specific information requirement → order to a named collector. The need stays independent of the source until the last step (FM 34-2 ch. 3, read; superseded by ATP 2-01, not opened) | A board of needs, not of fetch tasks |
| Intelligence | Collectors are chosen by availability, capability, vulnerability and performance history. When one cannot collect: ask another echelon, redirect to the most important unmet requirement, switch system, plan around the gap (FM 34-2, read) | Route selection and a source history |
| Intelligence | Indicator lists are written in advance from how an actor would have to prepare; costly, disruptive preparations (logistics, medical, reservists) are hard indications, statements are not (Grabo, *Anticipating Surprise*, read). "Ticking off items on an indicator list has never produced warning" | Backcasting to observable preconditions; weight by cost to fake; integration still needs judgement |
| Intelligence | Key assumptions check, competing hypotheses, red-team first-person view, "what if" backcasting, high-impact low-probability, outside-in, Team A/Team B, devil's advocacy (CIA Tradecraft Primer, read) | Angle-generating and challenge techniques |
| Intelligence | Source reliability A–F and information credibility 1–6, rated separately (Admiralty/NATO code, secondary source). Likelihood words and confidence levels kept apart (ICD 203, from summary) | Two-axis grading; likelihood separate from confidence |
| Audit | "In the case of each non-response, the auditor shall perform alternative audit procedures" (ISA 505.12, read). If alternatives cannot give the evidence, the limitation goes into the opinion (ISA 505.13, ISA 705, read). A non-response may itself signal a risk (ISA 505 A19) | Substitute first; disclose a scoped limitation when substitutes fall short; never stay silent; absence is information |
| Audit | External beats internal, direct beats indirect, originals beat copies; more of the same poor evidence cannot compensate; conflicts must be resolved (AS 1105, read). Supervision scaled to risk; an outside quality reviewer for significant judgements (AS 1201, AS 1220, summaries) | Evidence hierarchy; review proportional to risk |
| Trading | World Gold Council attribution model: growth, risk and uncertainty, opportunity cost, momentum, with unexplained moves flagged (read). Hidden buyers estimated as a residual; disaggregated positioning, options open interest, ETF flows, curve and lease rates, regional premiums (summaries) | Footprint and residual methods for what cannot be seen |
| Law | Written research plan before searching: facts known and unknown, issue, jurisdiction, sources in order, search terms, the opponent's case (Osborne 2016, read). Fallback order: persuasive primary authority, authoritative secondary, secondary as a finding aid, ask the supervisor (Georgetown, read). Stop when the same sources keep returning, then validate (Boston College, Queen's, read) | Plan routes before acting; ordered fallbacks; saturation |
| Medicine | Differential with explicit pretest probabilities; "don't miss" lists; diagnostic time-out: did I accept the first idea, what does not fit (Ely & Graber 2016, Merck Manual, read). "A test should be done only if its results will affect management"; empiric treatment, test of time, second opinion as fallbacks | Can't-miss angles; time-out; value-of-information stop |
| Planning | PMESII-PT, METT-TC, DIME, ASCOPE, STEEP (ADP 5-0 2012, read; others summaries). Assumptions become information requirements; requirements must be tied to a decision; branches and sequels if an assumption fails; wargaming by action, reaction, counteraction (CALL 15-06, read) | Dimension scaffolds; needs tied to decisions; options tested against a thinking opponent |
| Planning | PACE: an ordered list where each level uses a different technology; shift on a measurable trigger, "miss twice = auto-shift and report", log every shift (West Point card, read; illustrative, not doctrine). One-third of the time for planning, two-thirds for execution | Fallback by rule, not by mood |
| Engineering | Classify the fault before reacting: permanent → cancel, glitch → retry once, busy → retry after delay, long-lasting → circuit breaker and an alternative (Azure retry pattern, read). Retry budgets; retries at three layers multiply to 64 attempts (Google SRE, read) | Failure classes; shared circuit breakers; no multiplied retries |
| Engineering | ATAM utility tree; spikes as time-boxed research; incident command with a live document and periodic "consider alternatives" (SEI, SRE, read) | Time-boxed unknowns; one live shared record |
| Reviews | No objective stopping point; stop when added terms return no new relevant records; peer review of the search strategy before running it; search log kept exactly as run (Cochrane handbook ch. 4, read) | Saturation; review the plan, not only the result |
| AI systems | Effort scaled to query type; sub-agents write artifacts and return references; briefs need objective, output format, source guidance and boundaries; never repeat the same query; never delegate the final report (Anthropic, read) | State outside any one context; brief quality |
| AI systems | Agents struggle to form backup plans when a route is blocked although the task stays solvable (Hell or High Water); failures that look like success cut recovery by about 37 % and replanning is not fixed by model scale or prompting (ToolMaze); most common multi-agent failures: step repetition, reasoning-action mismatch, unaware of termination conditions, disobeying the specification, shallow verification (MAST). All abstract-level reads | The owner's give-up problem is documented and must be solved in the system's design, not by prompts |
| AI systems | Budget shown to the agent after every tool call; a verifier returns success, continue or pivot (BATS). Perspectives discovered by surveying how similar topics are covered; a moderator asks from retrieved-but-unused information (STORM, Co-STORM). Reflection, ranking tournament, evolution and meta-review that feeds recurring critique back into prompts (AI co-scientist) | Budget awareness; perspective discovery; recovery of dropped findings; learning within a run |
| AI systems | Debate with identical roles gives no gain; three to four diverse roles speaking in turn is best; more turns do not help; same-model debate does not reliably beat a single careful pass (ChatEval and later papers) | Deliberation must use differentiated roles and evidence, few rounds, and must not be oversold |

No published system was found with a ladder for substituting a blocked source. That part is designed here.

### Additions to the design

**J · Needs, not tasks.** A board node is an information need tied to the decision it serves, with the answer that would change the decision. Sources are attached later as routes.

**K · Route plan and escalation ladder.** Before its first call an agent writes the routes for its need, each a different kind of path:

1. Same source, different access path (other endpoint or format, archive or cache, another tool).
2. Equivalent source (another venue, registry or publisher of the same thing).
3. Different class of source carrying the same information (regulator report, official release, aggregator, dataset).
4. Method research, time-boxed: how do practitioners obtain this when it is not directly available.
5. Footprint and proxy: infer from traces; accept only when two independent footprints agree, or use a residual.
6. Bounded estimate from base rates, with a range.
7. Owner-assisted collection: something the owner can log in to, export or ask.
8. Declared gap: what is unknown, why, how sensitive the decision is to it, and what would close it. An absence that is itself informative is recorded as a finding.

**L · Failure classes and rules held in code.** Each attempt is logged on the board with a route signature and classified: success, partial, transient failure, permanent block, or silent failure (the call succeeds but the content is empty, stale or not what was asked; detected by comparing with what the agent expected). Rules: one retry for a transient failure; none for a permanent block; two misses on a route force a shift to the next level; a repeated signature is refused; a source that blocks is marked for every agent in the run (circuit breaker) and remembered across runs with its history; a return that says "no access" without the ladder walked is rejected by the supervisor.

**M · Budgets and the anytime answer.** Budget is set per run (depth tier), per lens and per need, in proportion to value of information: how much the answer could move the decision, how uncertain it is, how likely the route is to work. Remaining budget is shown to the agent after every tool call. At each checkpoint the director marks every branch success, continue or pivot. After the breadth pass there is always a current best answer; later work improves it, and the owner can stop at any time and receive it with the open items.

**N · Stop rules.** A need stops when its evidence is sufficient for its risk, when the ladder is exhausted, or when its budget is spent (then a declared gap). A lens stops when its needs are closed. The run stops at saturation (the last expansion and audit pass added no decision-relevant need), at the deadline, or when the budget tier is spent. Kill criteria (a state and a date) are written before a branch starts. The director spends at most one third of the time planning.

**O · How every agent thinks.** One protocol, enforced by the supervisor: restate the need and the decision it serves; state what you expect to find; write the route plan; act; after each result classify it, compare with the expectation and check the budget; shift by the ladder; before reporting take a time-out (did I accept the first thing, what does not fit, what else could it be, what is the worst case); report the answer, graded evidence, routes tried, gaps with impact, new leads and what this implies for other lenses.

**P · Finding angles and the hidden side.** Before staffing: sharpen the question into something that can be resolved (what exactly counts, by when). A field scout chooses the dimension scaffolds that fit (for example PMESII-PT and DIME for a conflict, a utility tree for an architecture, a differential with a can't-miss list for a diagnosis), researches the practitioners' method, and surveys how comparable questions have been covered. Then the operators of revision 2 run, plus: actor desks, one first-person strategist per actor (interests, limits, domestic pressures, options, what it believes about the others, what it would hide and the trace that would leave); backcasting from the event to its necessary preconditions and their observable indicators; and a moderator that asks questions from material retrieved but not yet used.

**Q · Real information and noise.** Every piece of evidence is graded on two separate axes (source reliability, information credibility) and placed on a ladder: physical and transactional records; binding acts and documents; costly actions; on-record statements by decision makers; analysis by people with a track record; media reports; social chatter. Lower rungs are leads for finding higher ones, not evidence. Weight goes to what is expensive to fake. Reports that trace to one origin count once. A deception check asks what we would see if someone wanted us to believe this.

**R · Supervision.** Review effort follows risk. A rubric judge scores each return (answered the need, evidence grade, computed rather than copied, completeness, protocol followed). Verification checks the objective, not only the form. The route plan of a decisive need is reviewed before it runs. An outside reviewer examines the significant judgements. Recurring criticism is fed back into the briefs of agents still to run.

**S · Deliberation that earns its cost.** Independent verdicts first. Then assigned rival cases (Team A and Team B, devil's advocate, actor desks) bound to evidence on the board, at most two rounds, speaking in turn, judged by a reviewer; a competing-hypotheses matrix scores each hypothesis against each piece of evidence by calculator. Because all agents share one model family, deliberation is a way to force rival cases and expose gaps, not a vote on truth.

### Revised order of work

| Step | Work | Acceptance |
|---|---|---|
| 0 | Hermes spike (as revision 2) | Each capability shown or ruled out |
| 1 | Benchmarks: gold, kidney disease, shop lease, bakery, war-risk question, one unseen field; plus two behavioural tests: a deliberately blocked source, and a need that cannot be answered | Baseline recorded |
| 2 | Board of needs, routes and attempts with the ladder, failure classes, signature refusal, circuit breaker, source history and budgets held in code | Blocked-source test ends on another route; unanswerable test ends in a declared gap inside its budget; no repeated attempt |
| 3 | Agent thinking protocol, brief format, output schema, budget line after each tool call | Supervisor rejects a return that skipped the ladder |
| 4 | Question sharpening, field scout, dimension scaffolds, operators, actor desks, backcast indicators, moderator | With no hints: gold map as in revision 2; war-risk map contains every actor's desk, hard indicators and hidden-side traces |
| 5 | Evidence grading on two axes and the rung ladder; coverage gate uses it | Decisive claims rest on the top rungs or are labelled |
| 6 | Supervision: rubric judge, objective check, plan review, outside reviewer, critique fed forward | At least one rework and one plan correction in a run |
| 7 | Deliberation: independent verdicts, rival teams, hypotheses matrix, two rounds, judge | Contradiction list with outcomes |
| 8 | Director cycle, value-of-information budgets, checkpoints, anytime answer, stop rules | Run ends by saturation or budget with a usable answer at every checkpoint |
| 9 | Tools the lenses ask for (series, tables, PDF, rendered pages, statistics, analogue search) | Decisive figures primary or computed |
| 10 | Recursive staffing with lens leads | A lead staffs and reviews its own workers |
| 11 | Answer format, field safety lines, live board in the interface | Owner watches the map and may stop early |
| 12 | Learning: after-action note, route history, calibration | A later run starts with known routes and blocked sources |
| 13 | Re-verification on every benchmark | Targets of step 12 in the first plan, plus both behavioural tests |

## Implementation status (2026-12-20)

| Step | Delivered | Evidence |
|---|---|---|
| 0 Hermes spike | Depth-2 orchestrators work through the shim (a lead spawned two leaves); `list` works; `continue` resumes a finished child with its memory; `steer` is unusable on the chat path because API delegations run synchronously; MCP tools are reached through `tool_search`/`tool_call`. Haiku invented a tool error instead of calling the tool, so tests use Sonnet at medium effort | Spike transcripts in the session scratchpad |
| 1 Benchmarks | `tools/eval/benchmarks.json` (gold, kidney, lease, bakery, war, architecture, each with an expert checklist; blocked-source and unanswerable behaviour tests); `tools/eval/board_metrics.py` | `review/test_board.py` MetricsTests |
| 2 Board, ladder, budgets | `council/board.py`, `council/board_mcp.py` (17 tools): needs tied to decisions, route plans on the 8-level ladder, `check_route`, attempts with failure classes, refusal of repeats, two misses force a shift, run and persistent circuit breakers, value-of-information budgets, first timeout free | 19 board tests; live behaviour test: blocked source walked down the ladder with zero rule violations |
| 3 Agent protocol | `references/analyst.md` (restate, expect, plan routes, act, classify, compute, evidence, verify, time-out, close, report); shim injects the live board budget and failure hints after every tool result | shim tests; live analysts logged every attempt |
| 4 Angles and hidden side | `references/investigation.md`: sharpened resolution, field scout and scaffolds, twelve operators recorded as passes, actor desks, backcasting, moderator via unused leads | live deep run (below) |
| 5 Evidence grading | two axes (A–F, 1–6) plus seven rungs; decisive needs close only on reliable rung 1–4 or two independent origins; rung means kind of information, not republisher | board tests |
| 6 Supervision | `board_review` rubric, `board_rework` (max two) and `delegate_task action=continue`; second opinions on decisive needs in deep runs; critique fed forward | live behaviour test: review rejected a gap without method research, rework, the same analyst returned with method research and footprints |
| 7 Deliberation | contradictions from differing verdicts, `board_resolve`, `ach` and `composite` calculators, cross-examination, integrator, red team | board and series tests |
| 8 Director cycle and stop rule | saturation needs all operators at the root, a non-thin expansion, expansion and audit adding nothing decisive, no open decisive need, contradictions handled, leads used, a snapshot; deadline or budget stops a run once a snapshot exists; shim holds a deep run's final answer until `can_stop` | board and shim tests |
| 9 Tools | `fetch_series`, `fetch_table`, `read_pdf`, board-aware `read_page` and `verify_quote` (ask the board first, classify and log); `series_stats`, `touch_probability`, `analogues`, `correlation`, `ach`, `composite` | live: FRED real yield read, Fed PDF read |
| 10 Recursive staffing | `max_spawn_depth: 2`, `orchestrator_enabled: true`; lens-lead role in analyst.md | spike |
| 11 Answer and interface | scorecard, contradictions and gaps in the answer; field safety lines; no reframing of the owner's goal; live board line and board map in the chat | relay tests |
| 12 Learning | host block history, routes that worked, lessons returned by `board_start` for similar questions | board tests |
| 13 Re-verification | War-risk benchmark, Sonnet medium test mode. Run 1 (before the migration fix): board passes failed, run cut short, checklist coverage 41 %. Run 2: board finished by saturation (all 12 root operators, 2 audits, 15 needs, 135 attempts on ladder levels 1-6, 9 second opinions, 9 contradictions resolved, 3 snapshots), forecast 27 % (17-38 %) for a new large acknowledged strike by 2027-03-31, checklist coverage 55 %. Missing items (China, Russia) were needs left open as non-decisive, so every need must now end answered, as a gap or dropped with a reason, and deep runs must group needs under at least three lenses. Behaviour tests passed (blocked source, unanswerable need with supervisor rework) | `scratchpad/live/war*_final.md`, `war2_metrics.json` |
