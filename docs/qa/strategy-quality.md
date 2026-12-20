# Strategy-quality critique and remediation plan

Recorded 2026-12-20 after the Mashhad bakery test run (chair session `api-e157c3a12033cf8b`, 64 model calls, 21 minutes). The owner asked for a hostile review of the answer, the analysts' behaviour and the whole system, judged against how the best strategy teams work. Two lists came out of it: thinking defects (part A) and technical defects (part B). Part C is the agreed order of work. Update the status column as items land; do not delete rows.

Verdict in one line: the council behaves like a news-research desk, not a strategy team. It gathers facts but does not frame the problem, diagnose the business, take a clear position or produce insight.

## Reference practice

| Principle | Source | Meaning for the council |
|---|---|---|
| Frame before analysing | McKinsey problem statement; Decision Quality (Stanford SDG) | Decision maker, objective, success criteria, constraints, horizon and decision rights are written down first |
| Diagnosis, guiding policy, coherent action | Rumelt, *Good Strategy Bad Strategy* | Name the crux; a list of factors is not a diagnosis |
| Hypothesis-driven | McKinsey / BCG day-one answer | Write the answer on day one; each analysis exists to prove or kill a hypothesis |
| Where to play, how to win | Roger Martin; Porter | State the advantage and the choice; ask "what would have to be true" for each option |
| Outside view and probability | Tetlock, *Superforecasting*; Kahneman | Base rates from comparable cases and numeric probabilities, not narrative |
| Scenarios from critical uncertainties | Shell scenario practice | Two biggest uncertainties, four worlds, robustness test of every option |
| Structured challenge | Heuer (ACH, key assumptions check); Klein (pre-mortem) | Competing hypotheses, assumption audit, pre-mortem, a real red team |
| Primary research | Bain / due-diligence practice | Customer, competitor and expert contact, not only reading news |
| Answer first, pyramid | Minto | One governing sentence, three supporting reasons, then detail |
| Iterate with the client | Consulting engagement model | Several short loops, not one long monologue |

## Part A: thinking and quality defects

| # | Defect | Evidence from the bakery run | Fix | Status |
|---|---|---|---|---|
| A1 | Problem never framed | Four sub-questions answered tactically; no objective (keep, grow, exit), horizon, or must-not-lose | Mandatory problem sheet before any research | done: problem sheet in method v2; seen in stage-1 run |
| A2 | Key counterparty question not asked | Why the partner leaves and what role they play was only guessed | Competing hypotheses for every counterparty behaviour plus the discriminating question | done: competing motives listed in stage-1 run |
| A3 | Personal and family layer dropped | Loan collateral, household reserve, risk tolerance absent although the portfolio reference requires them | Owner-position check is part of the problem sheet | done: collateral and household reserve asked in stage-1 run |
| A4 | "At most one closing question" over-corrected | 21-minute monologue with no knowledge of the client | Two-stage flow: fast first take plus 3–5 decisive questions with reasons, deep work after the reply | done: stage-1 run gave first take and five questions in 7 min |
| A5 | Environment diagnosed, business not | No margin per product, customer concentration, receivable days, break-even, spare capacity | Business-diagnosis phase with an industry metric list asked of the owner | done: verified in live stage-2 runs |
| A6 | No crux | Fifteen equal drivers; "survival and liquidity" came by chance from a 44-second challenger call | Chair must name one crux and justify it after the driver map | done: verified in live stage-2 runs |
| A7 | No strategic insight | Good analytical points, no statement of advantage or why this workshop should win | Mandatory "advantage and where to play" section | done: verified in live stage-2 runs |
| A8 | Obvious opportunities missed | Afghanistan/Turkmenistan border, Iraqi pilgrims coming to Mashhad, distressed competitors at <50 % capacity, shelf life and freight to Iraq | Geography-and-rivals analyst; standing question "who gains share in this crisis?" | done: verified in live stage-2 runs |
| A9 | Topic-driven, not hypothesis-driven research | Everything researched at equal depth; Tehran stock P/E reported for a bakery decision | Briefs phrased as "prove or kill hypothesis H; if killed the decision becomes X"; drop analysis that cannot change the decision | done: verified in live stage-2 runs |
| A10 | Size of the prize never computed | No option valued in toman per year; no unit economics per Iraq container | Value every option and compute unit economics before comparing | done: verified in live stage-2 runs |
| A11 | Anchored on the counterparty's number | 8 bn for 40 % taken as given, firm value set at 20 bn | Independent valuation (normalised earnings, asset value) before using the ask | done: verified in live stage-2 runs |
| A12 | No outside view or probabilities | No base rates; scenarios unweighted; nothing scoreable later | Numeric probability and deadline for every key event, logged for scoring | done: verified in live stage-2 runs |
| A13 | Arbitrary scenarios | Base/adverse/shock invented by the chair, not tied to critical uncertainties | Two highest-impact uncertainties, four worlds, test every option in all four | done: `scenarios` run in v3 and v4 |
| A14 | Narrow option set inside the owner's frame | Missing: sell own stake or whole firm, merge, alternative investor, convert partner's stake to instalment debt, buy only 15 % to reach 75 %, private label, product/channel change, export management company, cash sales at the border | Option-generation step with a checklist of option families | done: verified in live stage-2 runs |
| A15 | Half-built negotiation | No BATNA for either side, no view of the partner's levers (e.g. court dissolution), urgency or real need | Full bargaining model from the bargaining reference | done: verified in live stage-2 runs |
| A16 | Parallel collection, not a team | Analysts delivered findings, owned no answer; integration was a 51-second call | Each analyst owns one question and answers "so what"; a real problem-solving round on disagreements | done: verified in live stage-2 runs |
| A17 | Ceremonial challenge | No pre-mortem, key-assumptions check or ACH; same model as the team, 35 seconds | Structured challenge protocol | done: verified in live stage-2 runs |
| A18 | No primary research | All evidence from news; no field work designed for the owner | Fixed output "five calls and visits this week" with exact questions; next round uses the results | done: verified in live stage-2 runs |
| A19 | No industry expertise | Nobody knows food-plant operations (waste, energy per kg, shelf life, seasonality) | Industry notebooks with metrics and common mistakes; interview guide for a practitioner | done: verified in live stage-2 runs |
| A20 | Caution bias | Fardis and bakery both ended in "don't commit, stage it, conditional" | Build a full case for the strongest bold option and accept or reject it explicitly | done: verified in live stage-2 runs |
| A21 | No coherent action plan | Advice scattered; no 30/60/90-day plan with owner, cost and decision points; no "stop doing" | Action plan section in the answer template | done: verified in live stage-2 runs |
| A22 | Not pyramid-structured | Wall of text, no governing sentence | Answer template: governing sentence, three reasons, detail | done: verified in live stage-2 runs |
| A23 | No learning loop | No post-outcome review or accuracy tracking | Log case, forecasts and triggers in the journal; surface them in later conversations | done: dated forecasts with a journal freeze request validated against `council/outcomes.py`; scoring is the owner's step by design |

## Part B: technical and evidence defects

| # | Defect | Evidence | Fix | Status |
|---|---|---|---|---|
| B1 | Sources not opened | Final-basis round: 5 analysts, 5–9 searches each, `web_extract=0`; 26 "snippet" and 69 "undated" mentions | Opening the page is mandatory for decisive claims; unopened claims do not count in coverage | done: briefs require opened pages, coverage ignores snippets, `read_page` reads blocked sites, decisive figures checked with `verify_quote` (5–7 per run in v3/v4) |
| B2 | No quote verification | Nothing checks that a figure exists in its source | Quote-check tool that fetches the page and confirms figure and date; ledger marks verified/unverified | done: `verify_quote` on the owner's network; phase gate requires it in stage 2 |
| B3 | No access to primary Iranian sources | Free foreign search returns news and ads; SCI, CBI, Codal not opened; one site resolved to filtering IP `10.10.34.36` | Direct connectors for reference sources, run on the owner's network | done as far as reachable: `read_page`/`verify_quote` read Iranian sites from the owner's network (cbi.ir, tgju.org verified); amar.org.ir serves an incomplete certificate chain and stays unreadable with verification on |
| B4 | Best research thrown away | Round 1 output (139,557 chars) spilled to a file the chair could not read; recovery worker also failed. Cause: `max_summary_chars: 100000` | Analysts return compact structured ledger rows (~8 k chars); full text only for display | fixed: summary cap 12k, returns under 8k, max six per call |
| B5 | Coverage gate fed by self-report | Chair types dates and families (two families dated `2026-06-01`); third gate run covered 2 of 15 drivers | Feed the gate from the ledger, derive family from URL domain, always check the whole map | done: snippets ignored, one family per site, phase gate requires the final coverage run to include every driver of the first |
| B6 | Regret table is theatre | Inputs are round judgment numbers; the winner was created and scored by the chair | Real business model (sales, inputs, FX, instalment) generating scenarios from ledger figures, with sensitivity | done: `scenarios` calculator; method requires assumption-based flows when owner numbers are missing; gate requires the run |
| B7 | Inconsistent deflation | Text says 91 % inflation, instalment discounted at 4.7 %/month (~74 %/yr); dollar real return +27 % here, +14–18 % in Fardis | Single real-return calculator with explicit inflation; no hand arithmetic | fixed: one inflation rate inside `scenarios` |
| B8 | No sanity checks | 6–10 t per container at 2–3 USD/kg implies 7–17 bn toman exports a month for a firm valued at 20 bn; capacity calculator unused | Mandatory capacity and unit-consistency check | done: sanity check in phase 7, verified in v4 |
| B9 | One model for everyone | "Independent" challenger is the same Sonnet; challenge round 35 s, no search | Challenger on a different model or provider and required to bring dated evidence | constraint: `[council-reviewer]` briefs run on Opus; a non-Claude provider needs a paid API, which the owner ruled out |
| B10 | Author answers the critique | Owner of the numbers replied to objections | Separate reviewer for objection replies | done: objection reply round in method; phase gate requires a delegation after the reviewer round |
| B11 | Not reproducible | Same Fardis question got 0, 3, 5 and 10 analysts across runs; method is prompt-only | Orchestrator in code (state machine) that enforces phases | done within Hermes: code phase gate in the shim checks coverage (whole map), scenarios, verify_quote, reviewer challenge and objection round before a stage-2 answer; a separate orchestrator would replace the Hermes chair and is not planned |
| B12 | No sources in the answer | 38 URLs in panels, 0 in the final answer | Answer template with evidence table and links | done: verified in live stage-2 runs |
| B13 | Unverified legal assumption | LLC assumed; Article 102 leverage depends on it | Ask or branch on company type | done: stage-1 run branched on LLC vs civil partnership |
| B14 | Topics dropped | 1406 wages, export insurance and LC, payment-route sanctions, backup power, new investor, sale of whole firm | Coverage of researched topics in the answer is checked | done: verified in live stage-2 runs |
| B15 | Single-source claims stated as fact | Qazvin story, "40 % drop" for Mashhad confectioners | Confidence labels carried into the answer | done: verified in live stage-2 runs |
| B16 | No memory | Nothing written to the decision journal | Auto-log case, forecasts and indicators; recall next time | done by design: forecasts and case handed to the owner's private journal; the chat never writes personal records without consent |
| B17 | Cost and waste | 201 k chars of panels, about a third of compute wasted, no interim result before minute 21 | Compact returns, interim first take | done: compact returns, no lost rounds, first take within minutes; full council stays ~20 min by design |
| B18 | Fragile shim patches | Regex "see above" detection; report cache keyed by first message; estimated tokens; relay matches workers by 60-char goal prefix and time | Key caches by session id; match workers by delegation id | fixed: report cache expires after one hour; relay matches on the 480-character goal prefix |
| B19 | Security and privacy gaps | Web search without approval; analysts reading untrusted web text can call `skill_manage`; local path in prompts; UI without login; real financial data leaves the machine | Remove `skill_manage` from analysts, scrub paths, optional UI auth, privacy notice | done: skill writes staged for approval, report spill (which leaked a local path) eliminated by the summary cap, UI bound to 127.0.0.1 only |
| B20 | No evidence the council beats one model | No blind comparison with a single Opus plus search; grading done by the same model family | Blind A/B evaluation with a rubric from part A | done for one case: council preferred in 8 of 8 blind judgments against single Opus; more cases still worthwhile |

## Part C: order of work

Agreed with the owner on 2026-12-20: implement everything in this order.

1. Problem sheet and two-stage flow (A1–A4)
2. Business diagnosis and crux (A5–A7)
3. Hypothesis-driven briefs and size of the prize (A9–A11)
4. Broad option generation and advantage (A8, A14, A15)
5. Probabilities, four-world scenarios and forecast logging (A12, A13, A23)
6. Structured challenge (A17, A16, A20)
7. Field work and industry notebooks (A18, A19)
8. Pyramid answer template and action plan (A21, A22)
9. Technical part B in the order: B4/B1/B2/B5 evidence ledger, B11 orchestrator, B6–B8 business model, B12, B9/B10, B16, B20, B3, then the rest

## Live verification (2026-12-20)

- **Stage 1** (bakery question, 7 min): problem sheet, crux, competing partner motives, legal-form branches (LLC vs civil partnership) and five decisive questions, each with what its answer changes. A1–A4 and B13 confirmed.
- **Stage 2** (same case with synthetic owner answers, 19.5 min, 11 workers in three rounds plus a tagged challenger; two coverage runs, three cash replays): answer-first structure, three reasons, crux ("is the workshop still profitable at today's prices"), seven options including a bold one (dissolution or contract manufacturing), four named futures with probabilities, 30/60/90 plan with a 60-day decision point, five field tasks, reversal indicators, six dated forecasts, evidence labelled by confidence and single source, open dissent kept. Confirms A5–A8, A12–A14, A16, A17, A20–A22 and B12, B15 at prompt level.
- **Defects still seen in stage 2**, fixed in the method afterwards: the forecast freeze request did not match the journal format; objections were not sent back for a reply round; the `scenarios` calculator was skipped because fixed costs were unknown, and the cash replay assumed zero operating income; no independent valuation was computed (an analyst's 2.5–5 bn range only). The shim phase gate (added after this run started) would now force coverage, scenarios and the challenge.
- **Tooling note**: the `rtk` shell hook rewrote `curl` and truncated the captured stream, so the answer was recovered from `state.db`. Capture with `rtk proxy curl` in future tests.

## Blind A/B evaluation (2026-12-20)

`tools/eval/ab_judge.py` (Opus judge, answers shown as X/Y in random order, 11 criteria from part A, 0–5 each, maximum 55) compared the stage-2 council answer with a single Opus run on the same question and owner answers in a clean Hermes home with only web tools.

| Baseline | Judge runs (both orders) | Council | Single Opus | Preferred |
|---|---|---|---|---|
| Opus, web tools offered, did not search (one model call) | 3 | 45, 46, 51 | 27, 28, 26 | council every time |
| Opus told to research first (10 web calls) | 2 | 50, 47 | 31, 34 | council every time |

The council's lead comes from futures (4–5 vs 0–1), challenge (4–5 vs 1), options and action. Its weak points in every run: clarity (3, process jargon) and numbers (3). The researching baseline found one insight the council missed, the real loss on 75-day receivables under ~90 % inflation. Both were added to the method afterwards. Limits: one case, the judge is the same model family as both answers, and the council used about 20 times more model calls and time (19.5 min vs a few minutes). B20 is answered for this case only.

## Re-verification after closing every gap (2026-12-20)

Two more full stage-2 runs on the same case with all fixes live (phase gate, `verify_quote`, `read_page`, objection round, scenarios with assumption-based flows, plain-language rules):

- **v3** (24 min): every phase ran (three delegation rounds incl. challenge and a reviewer-judged objection round, coverage twice, 11 cash replays, `scenarios` twice, `verify_quote` five times, five briefs routed to Opus). The forecast freeze request validated against `council/outcomes.py`. Blind judge: beat the researching single Opus 48 and 52 to 32, but lost to the earlier v2 answer 43 to 48 — fewer options, world probabilities inconsistent with a stated component, journal clutter in the body. The method was corrected for all three.
- **v4** (22 min): nine options including structural ones, consistent valuation and cash modelling. Blind judge: beat v2 in both orders (50–47, 45–43) and the researching single Opus 49–31.

| Answer | vs researching single Opus | vs previous council |
|---|---|---|
| v2 (before gate) | 50, 47 vs 31, 34 | — |
| v3 (gate, first pass) | 48, 52 vs 32 | lost to v2 43–48 |
| v4 (final method) | 49 vs 31 | beat v2 50–47 and 45–43 |

Remaining weakest criterion: clarity (3–4); answers are long because they carry evidence, scenarios and the plan. Limits unchanged: one case, same-family judge, about 20× the time and calls of a single run.
