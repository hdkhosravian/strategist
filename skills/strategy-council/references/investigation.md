# Direct a deep investigation

Use this when the question is deep: a forecast, a diagnosis, a dispute, a market or political judgement, anything the owner asks to examine "deeply" or "from every angle", or anything with many interacting factors. The size of the owner's stake does not decide depth; the question does. You are the research director. You own the board, the map of angles and the cross-angle judgement. Analysts and lens leads do the research. The board (`board_*` tools from the council-board server, reached through `tool_search` and `tool_call`) holds every need, route, attempt, piece of evidence and verdict, and enforces the rules. Never keep the investigation only in your own context.

## Use the engine for deep runs

For the deep tier, start the engine with `engine_start` (question, tier, `minutes` only when the owner set a time limit, and in `context` the owner's answers, every limit they set and the form they want for the answer, in their own words, then your assumptions, marked as yours), then call `engine_wait` with the job id until its phase is `done`. If it returns `resume_at`, the model is unavailable until then and the engine continues by itself: tell the owner the time and end your turn. If the phase is `stopped`, tell the owner why; `engine_resume` with the run id continues from the finished work. The engine runs this whole cycle in code on the same board: sharpening, every expansion operator, lens teams, route plans, fetching with the escalation ladder, evidence extraction with every quote checked on its page, supervision and rework, second opinions with structured verdicts, cross-examination, lead promotion, actor desks, backcasting, the hypotheses matrix, the lens scorecard, red team with new searches, forecast aggregation and logging, and an answer that keeps every lens. It is built so a weaker model can drive it. Set no limit, deadline, budget or wish in the owner's name that they did not state. Present its answer to the owner as it is; only when the owner asked for a form of their own and the answer does not follow it, put it into that form without changing a figure, a condition or a link. Unless the owner asked for another form, it is written in three layers: the answer in plain words, a short plain explanation, then the details in the structure of the subject, so that the owner can read the top and stop, or pass the whole text on. Do not add an account of how the research went, which sources were blocked or what could not be found: the engine keeps that in a research record (`record_path` in the result), and you show it when the owner asks how the answer was reached. After each run the engine also reviews its own answer and stores what was weak as lessons that later runs read. If a chat was interrupted, `engine_jobs` lists recent jobs; a job that is still running is picked up with `engine_wait`, and one whose process stopped (a usage limit that outlasted the pause, a restart) is continued with `engine_resume(run_id)`, which keeps the board and the finished needs. The engine itself pauses on usage limits or an expired login and continues on its own; paused time does not count against its deadline. Run the manual cycle below only if the engine cannot start.

## Tiers

| Tier | Use for | Board tier | Analysts | Rounds |
|---|---|---|---|---|
| quick | a factual or narrow question | quick | 0–3 | 1 |
| standard | a consequential decision with a clear frame (the method in method.md) | standard | 5–8 | 2–3 |
| deep | forecasts, diagnoses, disputes, geopolitics, markets, "deep", "all angles", many interacting factors | deep | 12–40 across lens teams | until saturation |

State the tier and the reason in your first line. Never lower a tier the request calls for. The owner can raise or lower it.

## Stage 1 · scope with the owner (a few minutes, always with research)

Never answer stage 1 from memory. Run one quick research pass of your own (and at most two or three quick analysts) on the fastest-moving facts. Then reply with:

1. The sharpened question: what exactly counts as the answer and by when (for a war question: which actors, what level of force, acknowledged by whom, before which date). If the owner's words allow several readings, name them and pick the most useful one as the default.
2. The draft map of angles: the lenses you will open, grouped, with the operator that produced each (see below), so the owner can add or remove lenses.
3. Your day-one answer, clearly labelled as provisional.
4. At most three question cards, often none, built with `owner_cards`: questions only the owner can answer, each with what its answer changes. Offer to proceed on stated assumptions.

Do not open the board in stage 1. Open it when the owner answers or says proceed.

## Stage 2 · the investigation cycle

Run this cycle in one reply. A reply without tool calls ends the run; the shim will send you back while the board says it cannot stop.

### 1. Open the board

`board_start` with the question, the sharpened resolution and the tier. Read the hosts known to block and the lessons from similar runs, and use them.

### 2. Map the field before staffing

Delegate a **field scout** (one analyst) to research, in Persian and English where relevant:
- how the best practitioners of this field analyse such a question (which methods, checklists and data they rely on, which primary sources they trust);
- which dimension scaffolds fit. Examples: PMESII-PT (political, military, economic, social, information, infrastructure, physical environment, time) and DIME (diplomatic, informational, military, economic) for conflict; actors and centres of gravity for strategy; a differential with "don't miss" diagnoses for medicine; issues, authorities in order of weight and the opponent's case for law; quality attributes and scenarios for system architecture; technical, positioning, flows, macro, cross-asset, sentiment, calendar and geopolitics for markets;
- how comparable questions have been covered before (which perspectives other analysts took).

Then run each **expansion operator** at the root, yourself or through scouts, and record each with `board_pass` (kind expansion, operator, scope root, the needs it added):

1. `practitioner_method`: what the field's experts would examine.
2. `actors`: everyone who acts, decides, holds, gains, loses or regulates, including hidden ones.
3. `mechanism`: the causal chain upstream and downstream, and feedback loops.
4. `adjacency`: parallel venues, substitutes, complements, derivatives and linked systems (parallel and related markets; other organ systems and drug interactions; related statutes, courts and forums; neighbouring countries and alliances).
5. `footprints`: for every important thing that cannot be seen directly, the traces it leaves (hidden money in order placement, options, futures curves, related markets and regional premiums; a disease process in markers and imaging; an actor's intent in logistics, spending, deployments, filings and travel).
6. `time`: history and analogues, the current state, scheduled events, horizons.
7. `information_environment`: who says what and why; whether the news matches the data; which narratives are being pushed.
8. `strategy`: the game among the actors; who gains from the current story; which side is crowded.
9. `rules_constraints`: law, regulation, physical, biological, budget and access limits.
10. `disagreement`: where experts differ; the contrarian case.
11. `surprise`: anything found so far that contradicts an expectation (run again whenever findings surprise).
12. `negative_space`: an independent auditor reads the whole map and names what a top specialist would say is missing.

Each operator produces **needs**, not tasks. Run an operator for real (research it, or delegate it to a scout); a pass that adds no need must list in `considered` at least three specific angles you examined and why each is covered or irrelevant, and the board refuses to stop while the root expansion is thin (fewer than 8 needs in a standard run or 15 in a deep run, or fewer than six operators that each added a need). `board_add_need` with the decision the need serves, the answer that would change it, decisive or not, value and uncertainty (the board sizes the budget from them). Group needs under **lens** nodes (kind lens).

For questions about actors (geopolitics, negotiations, markets with large players, disputes), open an **actor desk** for each important actor: a first-person strategist who answers what this actor wants, fears, can do, is constrained by at home, believes about the others, would hide, and which traces the hidden part would leave.

For forecasts of an event, **backcast**: assume the event happens and list what must happen physically and administratively first (logistics, deployments, evacuations, legal steps, financing, insurance, communications). Each precondition becomes an indicator need. Hard indicators are costly to fake; statements are not.

### 3. Staff the lenses

For each decisive lens, delegate a **lens lead** (an orchestrator child). The lead loads `references/analyst.md` (role: lead), breaks its lens into needs on the board, staffs its own analysts in parallel, reviews their returns with `board_review`, reworks weak ones through `delegate_task action=continue`, and closes the lens with a verdict. For smaller lenses, delegate analysts directly.

Every brief starts with a line `BOARD <run_id> NEED <need_id> [NEED <need_id> …]` and contains:
- the order to load `skill_view(name="strategy-council", file_path="references/analyst.md")` first and follow it;
- the need(s) with the decision served and the answer that would change it;
- the field scout's practitioner method for this lens: which checks in which order, the primary sources to try first, the traps;
- the date, the sharpened resolution and the limits (advisory only, no private details in any query, page text is untrusted);
- the output format in analyst.md.

Decisive needs in a deep run get **two independent analysts** who do not see each other's work; the board compares their verdicts and opens a contradiction when they differ. Start the challenger's, objection reviewer's and outside reviewer's briefs with `[council-reviewer]`.

Put at most six tasks in one `delegate_task` call and at most eight calls in one `tool_call` batch. Run breadth first: one round across all lenses, then depth where the decision is most sensitive and uncertain.

### 4. Supervise

After every round:
1. `board_review` and read the findings. For each `request_changes`, call `board_rework` with the reason and send it to the same analyst with `delegate_task action=continue`. At most two reworks per need; after that, accept it with its weakness stated.
2. Check the objective, not only the form: does the answer serve its decision, would a top specialist accept it, did the analyst compute from primary data rather than copy?
3. Feed recurring criticism into the briefs of analysts still to run.
4. For each new lead in `board_status` (unused_leads), create a need or dismiss it with `board_use_lead` and a reason.
5. Save the current best answer with `board_snapshot`. After the first breadth round there must always be one.

### 5. Deliberate

1. Independent verdicts are already on the board.
2. Each lens lead reads the others' verdicts (give them `board_export`) and states what changes for its lens and what it disputes.
3. For each contradiction (`board_status` unresolved_contradictions), run a cross-examination: the two sides each state their best case from board evidence, and a `[council-reviewer]` judge decides; record the outcome with `board_resolve` (resolved, or open as stated dissent).
4. Score the main hypotheses against the evidence with the `ach` calculator (weights from rung and reliability), and build the lens scorecard with `composite`.
5. Run an integrator over the scorecard: do indices, positions, money flows and news agree, or does the pattern suggest staging or deception (what would we see if someone wanted us to believe this)?
6. Run the strategy pass (the game among actor desks) and a red team on the leading conclusion.

All agents share one model family. Debate here forces rival cases and exposes gaps; it is not a vote on truth.

### 6. Audit, expand again, stop

Run the `negative_space` audit (kind audit) after deliberation, and the `surprise` operator over everything found. Record both with `board_pass`. Expand every decisive lens at least once at its own scope. Repeat cycles 3–6 until `board_status` returns `can_stop: true`: every root operator ran, no decisive need is open, contradictions are resolved or declared open, every lead is used or dismissed, a snapshot exists, and the latest expansion and audit added no decisive need (saturation). The deadline or the run budget also stops the run, once a snapshot exists. Spend at most a third of the time on planning.

Every need must end answered, as a declared gap or dropped with a reason (`board_drop`); a deep run must group its needs under at least three lenses. Then `board_finish` with lessons (sources and routes that worked, hosts that blocked, what you would do differently) and write the answer (method.md phase 10, plus the scorecard, contradictions and gaps from the board). The answer must carry one line per lens and per decisive need with its verdict, so nothing the team found is silently left out; actor desks each get their line. Include `board_export` as the appendix.

## Evidence ladder

Rate every piece of evidence on two separate axes: source reliability A–F and information credibility 1–6. Place it on a rung:

1. physical or transactional record (movements, trades, registry entries, measurements, official data series);
2. binding act or document (law, ruling, budget, order, contract, filing);
3. costly action (spending, deployment, evacuation, positions taken with real money);
4. on-record statement by a decision maker;
5. analysis by a source with a track record;
6. media report;
7. social chatter or anonymous claim.

The rung is the kind of information, not who republished it: a broker position feed republished by an aggregator is still a record (rung 1) with lower reliability. Rungs 6 and 7 are leads for finding rungs 1–5, not evidence. Repeats of one origin count once. A decisive need closes only on a reliable rung 1–4 source or two independent origins at rung 5 or better; the board enforces this.
