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
