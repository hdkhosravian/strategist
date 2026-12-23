# When agents should ask a person, and how to resolve open points without asking (2023–2026)

Read-level tags on each finding:
- **[P]** I read the paper or doc text itself (PDF pages or raw page).
- **[F]** The primary page, read through a fetch tool that extracts and condenses it. Numbers come from the primary URL but should be spot-checked before being quoted as verbatim.
- **[A]** Abstract or listing page only.
- **[S]** Secondary: a search-engine summary. Treat as a lead, not as evidence.

## Decision rules: ask or act, with guarantees or calibrated thresholds

### Takeaway
There are four usable rule families: prediction-set size (conformal), entropy over simulated intents under a clarification budget, value of information minus question cost, and a calibrated lower bound on correctness against a declared wrong-action budget. Only the conformal and lower-bound families carry guarantees, and both are conditional on labelled calibration data from the same distribution.

### Cited Findings
**KnowNo (Ren et al., CoRL 2023)** [F] — [arXiv 2307.01928](https://arxiv.org/html/2307.01928)
- Rule: the LLM scores options A–E (E = "not listed"). Nonconformity = 1 − confidence of the true option; q̂ = calibration quantile for coverage 1−ε; prediction set = all options with confidence ≥ 1−q̂. One option: act. More than one: ask the person to choose.
- Calibration: about 400 i.i.d. labelled scenarios. Guarantee: with probability 1−δ over calibration, task completion ≥ 1−ε. It assumes perfect grounding and execution, a faithful human, and i.i.d. tasks.
- Hardware multi-step (ε=0.25): task success 0.74, step-wise help 0.58, trial-wise help 0.92. No-help baseline success 0.38. Mobile manipulation (ε=0.15): plan success 0.87, task success 0.76, help rate 0.67.
- Help was reduced 10–24% versus baselines, not eliminated. Help rates stayed high.

**Zhang and Choi, "Clarify When Necessary" (2023)** [F] — [arXiv 2311.09469](https://arxiv.org/html/2311.09469)
- INTENT-SIM: generate one clarifying question; sample 10 simulated user answers (T=0.5); cluster by bidirectional NLI entailment; uncertainty = entropy of cluster sizes. Given budget b%, clarify only the top b% of inputs. No fixed threshold.
- Best in 4 of 6 LLM/task settings. At a 10% budget the share of total clarification gain captured ranged from 6% to 24% (random ≈ 10%), so "doubles random" holds only in some settings. Several AUROC values were near chance (0.501 on QA, LLaMA-2 7B).
- Cost per input: 1 + 10 generations and 90 NLI calls. Evaluated with oracle clarifications, single turn.

**SAGE-Agent (ACL Findings 2026)** [F] — [arXiv 2511.08798](https://arxiv.org/html/2511.08798)
- Uncertainty over tool-call arguments. EVPI(q) = expected max candidate probability after the answer − current max. Redundancy cost = λ × (times the targeted aspects were already asked). Ask argmax(EVPI − cost); execute when top candidate reaches τ_exec, or when the best net score < α·max probability. λ=0.5, α=0.1. τ values not reported in the part read.
- On ambiguous ClarifyBench tasks (716 samples, 5 domains, 92 tools): GPT-4o coverage 59.73 with 1.39 questions versus best baseline 55.70 with 2.56; Qwen2.5-14B 54.56 with 1.41 versus 52.45 with 1.89. The absolute coverage gain is small (2–4 points); the main gain is fewer questions. The paper's prose and table disagree on some baseline numbers. The "7–39% higher coverage, 1.5–2.7x fewer questions" headline [S].

**REVOIR (2026)** [F] — [arXiv 2609.37588](https://arxiv.org/html/2609.37588)
- Ask only if V_ask > V_act. V_ask: sample an intent from a belief, simulate the answer, update, score the best action, average, subtract question and answer costs. Five candidate questions; keep the best.
- Models cheap correction: probability the user will correct ≈ 1 − top belief weight, which lowers the value of asking up front. Cost is word-count based (zero under a budget, rising to 1 at twice the budget).
- ADAPT household planning: preference satisfaction 51.5% seen / 49.5% unseen zero-shot, 58.8% / 56.0% with examples, versus 44% for a fine-tuned clarification policy, with about 5x fewer questions.
- Raising reasoning effort did not reliably improve asking; above low effort, models asked very few questions.
- Limits: one-step (myopic) estimate, simulated users only.

**Uncertainty of Thoughts (NeurIPS 2024)** [S] — [arXiv 2402.03271](https://arxiv.org/abs/2402.03271): simulate futures, information-gain rewards, propagate to choose the question; reported 38.1% average gain over direct prompting on diagnosis, troubleshooting, 20 Questions, with fewer questions.

**BED-LLM (ICLR 2026)** [S] — [arXiv 2508.21184](https://arxiv.org/html/2508.21184v3): pick the question with highest expected information gain over sampled hypotheses; reported +37.4 points success over direct prompting on average.

**Dong et al. value-of-information rule** (already held) [S] — [arXiv 2601.06407](https://arxiv.org/abs/2601.06407): consistent with what you hold (up to 1.36 utility points in high-cost settings). The 2610.41129 bibliography lists it as ACL 2026 long paper [P].

**Budgeted act-or-defer for multi-agent debate (2026)** [P, pages 1–9] — [arXiv 2606.29654](https://arxiv.org/pdf/2606.29654)
- State = (top pooled probability, margin to second). Lower bound L_t = max over k in {128,256,512} of [k-nearest-neighbour accuracy − local bias envelope − sqrt(log(T|K|/δ)/2k)]. Act at the first round where L_t ≥ 1−α, else defer to a human. Declared wrong-action budget β = δ + α + ε_act (δ=0.03, ε_act=0.02).
- Three agents, 4 rounds, six multiple-choice benchmarks (n=546–8,678). On four large ones: automated 28–84% of cases at 89–97% accuracy on acted cases, using 9–12% of the budget. On small or hard sets (GPQA, MuSR, n=546/756) the induced β was 0.76–0.77 (useless as a safety level) and it mostly deferred.
- Negative result the authors state: at matched automation, a tuned simple confidence threshold gets the same accuracy (within 1.6 points). The method's value is setting the operating point before deployment, not better accuracy.

**Conformal caveats** [S]: marginal coverage can under-cover hard inputs and over-cover easy ones; calibration from one domain miscalibrates another — [SConU](https://arxiv.org/html/2504.14154v1), [CFC preprint](https://arxiv.org/html/2603.27403v1).

**CLAMBER (2024)** [S]: benchmark for identifying and clarifying ambiguity; LLMs struggle, and conflicts between model knowledge and query blur which ambiguity to ask about. Listing: [arXiv 2405.12063](https://arxiv.org/pdf/2405.12063v1).

### Inferences
- For open-ended analyst work there is no labelled "correct option", so conformal guarantees will not transfer honestly. Do not promise a guarantee. Use the structure (act if the set of live interpretations has size 1) and calibrate later from logged answers.
- The cheapest implementable core: (1) sample k plausible answers to the open point, (2) cluster, (3) if clusters lead to the same recommendation, do not ask (counterfactual test), (4) otherwise score = probability-weighted loss of guessing wrong, minus question cost, (5) rank all pending questions and ask only the top ones within a budget.
- Step (3) is the most useful filter and follows directly from the value-of-information definition: an answer that cannot change the action has zero value.
- A budget/ranking rule (top b%) is safer than a fixed uncertainty threshold, because it caps asking regardless of miscalibration.

### Gaps
- No published field calibration of any of these rules on strategy or advisory work.
- "Counterfactual information gain" as a named method was not found. KnowNo successors' ask rates (e.g. IntroPlan) were not retrieved.
- UoT, BED-LLM and CLAMBER result tables were not read.

## Resolving without the person

### Takeaway
The best-supported tools are search-before-ask, a separate "should we ask" agent, and value filtering. Stored memory and state-assumptions-then-review are intuitive but weakly evidenced, and one 2026 benchmark found retrieval memory no better than none for learning how a user wants to be asked.

### Cited Findings
**Search, work and ask as three separate moves** [P] — [arXiv 2610.41129](https://arxiv.org/pdf/2610.41129) (Wang, Liu, Wang; 30 Oct 2026)
- Many agents share one person. Each can search records, do work that does not depend on the gap, or submit a question; a pending question can be withdrawn if search succeeds.
- Single blocked agent: search until k_ask failures, then ask; after asking keep searching while q(k)·(η + w/a) > c (q = chance next search succeeds, η = human answer cost, w = delay cost, a = person's availability, c = search cost). q(k) = pα(1−α)^k / (1 − p + p(1−α)^k).
- No per-question priority score computed from that task alone is optimal (proved). Their Pairwise Coordination Policy prices how two tasks delay each other.
- 864 synthetic portfolios of 3–4 tasks: mean gap to optimal 0.07%; saves 18.2% versus Always Ask, 28.7% versus Search Once Then Ask. At 48 tasks it saves 12.1% over the no-congestion version. LLM case study (4 tasks, 10 portfolios per setting): agents made no errors, and coordination mattered only when the person was scarce.
- Counter-intuitive: optimal agents with other work to do, or with withdrawable questions, ask more and earlier at lower total cost. "Few questions" is a poor measure of good attention use.
- Limits: never models acting on a guess and redoing; answers and searches are assumed correct; one answer per period; parameters assumed known.

**A separate agent that decides whether to ask** [F] — [Edwards and Schuster, arXiv 2603.26233](https://arxiv.org/html/2603.26233), 500 underspecified SWE-bench Verified tasks, simulated user
- Resolve rate, Claude Sonnet 4.5: two-agent (coder + intent checker) 69.4, single uncertainty-aware agent 61.2, never asks 54.8, fully specified 70.8. Two-agent vs single p<0.001.
- Asked in 344 of 500 tasks, 3.06 queries each; cost $3.50 vs $2.03 per task.
- With Kimi K2.6 the same scaffold over-queried: 8.71 queries per asked task, asking on 83–100% of tasks. The scaffold's behaviour depends heavily on the model.

**Questions between agents**: AgentAsk (held) checks handoffs between agents for reliability; it was not designed to cut questions to the user [S] — [arXiv 2510.07593](https://arxiv.org/html/2510.07593v2). MAC routes high-level ambiguity to a manager agent and domain detail to experts; no reduction figure retrieved [S] — [arXiv 2512.13154](https://arxiv.org/html/2512.13154v1). In Magentic-UI only the orchestrator may ask the user, generally after other agents have failed [F] — [arXiv 2507.22358](https://arxiv.org/html/2507.22358).

**Answering every interpretation versus asking** [P, pages 6–9] — [CAmbigNQ, arXiv 2305.13808](https://arxiv.org/pdf/2305.13808) (2023)
- For ambiguous factual questions, the majority preferred ask-then-answer on 59% of questions, answer-all on 33%, split 8%. Unanimous for asking 23 times, for answer-all 5 times. Unanimity for answer-all occurred only with three or fewer interpretations. Annotator count is in an appendix I did not read.
- Critique: annotators often prefer a complete but presumptuous answer over an incomplete clarifying question [S] — [arXiv 2410.13788](https://arxiv.org/html/2410.13788v2).

**Stored preferences and memory**
- MemPABench (Oct 2026): 4 simulated users, 14 preferences, 99 sessions over four months, 4 memory systems × 4 models. Retrieval memory (Mem0, MemOS, simple RAG) did not beat no memory; file-based memory was more accurate but applied preferences where they did not belong; agents often failed to override defaults even with the right preference available [F, abstract page] — [arXiv 2610.30485](https://arxiv.org/abs/2610.30485).
- Mobile agents: more history meant fewer questions already answered in history, but no better detection of what stayed unresolved [S] — [iPrefBench, arXiv 2610.34735](https://arxiv.org/pdf/2610.34735).

**Eliciting preferences with few queries (Li et al., GATE, ICLR 2025)** [F] — [arXiv 2310.11589](https://arxiv.org/html/2310.11589)
- n=388 (183 content recommendation, 121 moral reasoning, 84 email validation); 5-minute sessions; preregistered per the search summary [S].
- Model-led elicitation beat user-written prompts in 6 of 10 settings (7 of 10 on AUC). Yes/no questions beat prompting in every setting studied (moral reasoning underpowered). Open-ended questions did best in content recommendation.
- Users rated it no more mentally demanding than writing prompts. Users overrated how well their own prompt covered their preferences (5.3 to 3.9 after seeing test cases).
- In email validation, significance held for only one method, and user prompts slightly hurt.

**Assumption tracking**: a Feb 2026 proposal marks each belief "assumed" or "established" with evidence, dependencies and revision history, with probe/challenge/defer/commit policies; results not checked [S] — [arXiv 2602.02378](https://arxiv.org/pdf/2602.02378).

### Inferences
- A resolution ladder before any question reaches the person: (1) does the answer change the output, (2) search records and prior answers, (3) ask another agent that owns that topic, (4) assume the most likely reading, record it, make it reversible, (5) queue for the person. Steps 1–4 are supported individually; the ladder as a whole has no published evaluation.
- One gate owner (the desk) should be the only route to the person. This follows Magentic-UI's design and the proof that local priorities are not optimal.
- Questions should be non-blocking and withdrawable: the desk keeps trying to answer a pending question.
- Store the person's answers as explicit, scoped, dated records (with where they apply), not as free retrieval, given MemPABench. Never let memory silently override; show it as an assumption.
- Present assumptions in the final report so the person can correct them: cheap correction lowers the value of asking (REVOIR).

### Gaps
- No controlled study of "state assumptions and let the user correct them later" versus asking up front.
- No measured evidence that agent-to-agent questions reduce questions to users.
- "Answer under each interpretation and merge" has no evaluation for long analytic tasks.

## Benchmarks that punish both too much and too little asking

### Takeaway
Current models are far from good at this: with an ask tool, pass rates stay far below the full-information ceiling. Whether a model over- or under-asks is model- and setting-specific, so the policy must be measured per model and not assumed.

### Cited Findings
- **HiL-Bench** [F] — [arXiv 2604.09408v2](https://arxiv.org/html/2604.09408v2). 3–5 hidden blockers per task on SWE-Bench Pro and BIRD. Precision = relevant questions / questions; recall = blockers resolved / blockers; Ask-F1 = harmonic mean.
  - Pass@3 full info vs with ask tool, SQL: GPT-5.3-Codex 87%→5% (Ask-F1 18.8%, 1.0 q/task), GPT-5.4-Pro 86→17 (28.7%, 1.7), Gemini 3.1 Pro 89→34 (52.7%, 6.6), Claude Opus 4.6 91→38 (62.0%, 4.5).
  - SWE: 72→3 (35.7%, 1.5), 64→2 (37.9%, 1.8), 88→7 (41.6%, 2.7), 69→12 (28.2%, 4.7).
  - Failure types: confident action on wrong beliefs; detecting uncertainty but failing to resolve it; broad imprecise escalation. RL on an Ask-F1 reward improved a 32B model [S].
- **MuddleBench (Dec 2026)** [F, first 40% of page] — [arXiv 2612.05041](https://arxiv.org/html/2612.05041). Matched items crossing ambiguous wording × missing argument; 14 open-weight models. Effect of ambiguous wording on ask rate −0.01 to 0.03 (ideal 0); effect of missing information 0.13 to 0.61 (ideal 1). Under-asking dominates; agents commit to invented values. Best prompt moved the average from 0.22 to 0.29. Fine-tuning reached 0.91, but single-step training collapsed task success to near zero until mixed with trajectory data (BFCL 0.39, τ2 0.61; two models, one seed). Models ask more under a policy that encourages confirmation.
- **Ambig-SWE (ICLR 2026)** [F] — [arXiv 2502.13069](https://arxiv.org/html/2502.13069v3). Interaction raised resolve rates up to 74% over non-interaction; Claude Sonnet 4 recovered 89% of full-spec performance with 4.03 questions; Qwen 3 Coder asked 6.02 with no extra gain and never asked unless forced. Detection accuracy 0.50–0.89.
- **ClarifyMT-Bench** [S]: ten LLMs tend to answer too early, worse in deeper turns — [arXiv 2512.21120](https://arxiv.org/html/2512.21120v1).
- **ClarEval** [S]: most of 11 code agents lack systematic clarification skill — [arXiv 2603.00187](https://arxiv.org/html/2603.00187).
- **Detection without action**: models identify ambiguity when asked to judge it but answer directly by default, more so with retrieved context [S] — [arXiv 2605.25284](https://arxiv.org/abs/2605.25284).

### Inferences
- "Do you need to ask?" should be a separate explicit step. Relying on the working agent to ask on its own gives mostly silent guessing (MuddleBench, KnowNo's no-help baseline, the two-agent result).
- The desk's offline test set should contain matched pairs (gap matters / gap does not matter) and report precision and recall separately, never ask count alone.
- A prompt-only instruction to "ask only when vital" cannot be trusted to hit the right rate; enforce the budget in code.

### Gaps
- No benchmark found for multi-analyst strategy or research reports. Coding, SQL and tool calling dominate.
- Benchmarks use LLM-simulated users and judges.

## LHAW (arXiv 2602.10525)

### Takeaway
No single missing-information type is worst everywhere (goal, constraint and input each top one benchmark). Frontier models split between over- and under-asking, and the most frequent question failure was poor question quality (compound questions).

### Cited Findings
All [F] (first 100,000 of about 140,000 characters) — [arXiv 2602.10525](https://arxiv.org/html/2602.10525)
- Four dimensions: Goal (deliverable, success criteria), Constraint (thresholds, rules, method), Input (data source, location), Context (jargon, business logic, conventions). 285 variants, 3 trials each.
- Unweighted per-dimension Pass@3 without the user tool, averaged by the fetch tool from Table 6 (not a number the paper states): MCP-Atlas Goal 42.7, Constraint 33.5, Input 39.6, Context 83.3; TheAgentCompany 31.0 / 42.7 / 30.0 / none; SWE-Bench Pro 60.7 / 75.0 / 83.7 / 81.3 (lower = more damaging). Context samples are very few, so treat its mildness as unreliable.
- MCP-Atlas, Opus 4.5: 100% baseline, 60.5% with one segment removed, 38.7% with two. Vague rewording hurt more than deletion (TAC, Gemini 3 Flash: 19.2% vs 29.6%).
- Over / under-clarification share among trials with questions: GPT-5.2 0.38/0.21, Claude Sonnet 4.5 0.22/0.25, Opus 4.5 0.15/0.25, Gemini 3 Pro 0.12/0.27, Gemini 3 Flash 0.08/0.31. Under-clarification is 48% among failed trials with questions versus 26% overall.
- Ask rates range from 0% (Gemini 3 Flash, SWE-Bench Pro) to 97% (GPT-5.2, MCP-Atlas); average questions 1.0–1.9.
- Gain/Q = percentage-gain improvement divided by questions asked. MCP-Atlas Pass@3: 0.07 (GPT-5.2) to 0.17 (Sonnet 4.5); TAC best 0.24 (Gemini 3 Pro, asked in 18% of trials). Lowest for GPT-5.2 on MCP-Atlas and TAC despite largest absolute gains.
- Critique: Gain/Q ignores interruption time; its question-count denominator does not clearly reconcile with the reported ask rates; TAC has only 13 base tasks.

### Inferences
- Good desk triage classes: goal and hard constraints (only the person knows them) go to the person; input and context gaps go to search first.
- Require one decision per question; compound questions are a known failure.
- Gain per question is a usable tuning metric if "gain" is measured by rubric score with and without the answer.

### Gaps
- The last part of the paper (possibly more appendix results) was not read.

## People answering clarification questions

### Takeaway
People will answer several questions when each visibly helps their own task, but bad or irrelevant questions cost trust and increase quitting. The evidence comes from search and lab studies, not from executives receiving questions from agent teams.

### Cited Findings
- **Zou et al., CIKM 2020** [F] — [arXiv 2008.00279](https://ar5iv.labs.arxiv.org/html/2008.00279). Crowdsourced product search, yes/no/not-sure questions. Correct-answer condition (53 people, 1,025 conversations): mean 11.4, median 7 questions; about half said they would answer 6–10. Noisy-answer condition (48 people, 1,833 conversations): mean 21, median 14. Stopping for fatigue 14% / 34%, irrelevant questions 7% / 22%. Paid crowd workers with an assigned target; not a tolerance estimate for a busy decision maker.
- **Zou et al. 2022/2023 lab study (89 people)** [S] — [PDF](https://irlab.science.uva.nl/wp-content/papercite-data/pdf/zou2022asking.pdf): high-quality clarifying questions help performance and satisfaction; low and mid quality harm, and can be worse than none; after seeing bad ones, users engage less with later good ones.
- **Rahmani et al. (EACL Findings 2024)** [F] — [arXiv 2402.01934](https://arxiv.org/html/2402.01934v2). Specific questions beat generic "what do you want to know". Two options gave the lowest satisfaction; 3–5 did better with no single best (normalised "good" score 2/3/4/5 options: MIMICS 0.05/0.16/0.12/0.14, MIMICS-Duo 0.65/0.75/0.84/0.85). Bing data; MIMICS-Duo has only 22 unique questions.
- **Zamani et al. 2020 (Bing logs)** [S] — [arXiv 2006.00166](https://arxiv.org/pdf/2006.00166): engagement varied up to about 5x across question templates; specific questions engage more; option count was a weak predictor.
- **Magentic-UI (12 people, qualitative; plus GAIA simulation)** [F] — [arXiv 2507.22358](https://arxiv.org/html/2507.22358). Participants liked clarifying questions and often wanted more for underspecified tasks; two preferred them bundled into one interruption; several found re-approval after their own plan edit excessive; they endorsed approval for payments, emails, subscriptions, not for cart additions. With a simulated informed user, GAIA completion rose from about 30.3% to 51.9% while asking for help in about 10% of 162 tasks (average 1.1 times when relied on).
- **Cocoa (CHI 2026; lab n=16, field n=7)** [F, partial page] — [arXiv 2412.10999](https://arxiv.org/html/2412.10999v4). Interactive co-planning raised rated steerability (median 4 vs 3, p=0.005) with no ease-of-use difference. Field users kept high-level strategic decisions for themselves. It does not measure question tolerance.
- **GATE**: yes/no questions were rated among the least demanding [F] — [arXiv 2310.11589](https://arxiv.org/html/2310.11589).

### Inferences
- "Ask a few multiple-choice questions at the start, bundled" is reasonably supported: 2–4 specific options plus free text plus "you decide". It is not sufficient alone, because some gaps only surface during work (HiL-Bench progressive blockers), and 2605.07937 shows goal answers lose value fast.
- Two waves fit the evidence: one bundled intake, then a rare exception channel.
- A wrong or trivial question is costly beyond itself, so precision matters more than recall for this user.

### Gaps
- No study found that directly compares multiple-choice with open-form clarifying questions from an LLM agent, or measures tolerance for a decision maker across many concurrent agents. No field data on question fatigue with agents.

## Multi-agent failure modes around questions and loops

### Takeaway
In the MAST data, looping and not knowing when to stop are more frequent than failure to ask. Measured mitigations are few and modest, so loop control should be hard limits in code.

### Cited Findings
- **MAST, Cemri et al. 2025** [F, first 100k characters] — [arXiv 2503.13657](https://arxiv.org/html/2503.13657). 1,642 annotated traces. Step repetition 15.7%, reasoning–action mismatch 13.2%, unaware of termination conditions 12.4%, disobey task spec 11.8%, incorrect verification 9.1%, missing verification 8.2%, derailment 7.4%, failure to ask for clarification 6.8%, premature termination 6.2%, loss of history 2.8%, conversation reset 2.2%, ignored other agent's input 1.9%, role violation 1.5%, information withholding 0.85%.
- Interventions on ChatDev: role/authority change +9.4% success, added high-level verification +15.6%; authors say gains were inconsistent and completion stayed low. Other mitigations are proposals without measured effect.
- Over-querying loop seen in practice: the two-agent scaffold on Kimi averaged 8.71 queries per asked task [F] — [arXiv 2603.26233](https://arxiv.org/html/2603.26233).
- Timing (held, 2605.07937), **checked** [F] — [arXiv 2605.07937](https://arxiv.org/html/2605.07937): 84 task variants, 6,048 forced-injection plus 300 natural sessions. Corrections to the headline: (a) "goal clarification loses nearly all value after 10%" is overstated: the MCP-Atlas goal pass@3 is 0.78 at 10%, still 0.50 at 30% and 0.44 at 50% versus 0.40 with none; it reaches baseline near 70%. (b) "Late is worse than never" holds only on MCP-Atlas. (c) The "52%" over-asking figure is GPT-5.2 asking at least once in 52 of 100 sessions on one benchmark; necessity was not measured. Claude Sonnet 4.5 asked in 23%, Gemini 3 Flash in 0%.

### Inferences
- Hard rules for the desk: agents never ask the person directly; each open point has a fingerprint and is deduplicated; an answered or assumed point cannot be re-raised without new evidence; a per-run cap; no question generated by the handling of an answer unless it passes a higher bar; a question never blocks more than the branch that depends on it.
- Block scope: only the work that depends on the answer waits (tag each task with the open points it depends on); everything else continues. 2610.41129 supports continuing independent work; I found no paper that evaluates branch-level blocking in an agent tree.

### Gaps
- No study isolating question-induced loops or measuring deduplication of questions across agents.

## Learning to defer: a budget for human attention

### Takeaway
Three implementable forms exist: a fixed share of cases (top-b%), a declared wrong-action budget converted to a threshold, and a priced cost per question that includes congestion on other pending work. Evidence that any keeps a real person satisfied is absent.

### Cited Findings
- Top-b% clarification budget [F] — [arXiv 2311.09469](https://arxiv.org/html/2311.09469).
- Declared wrong-action budget β with act-or-defer, difficulty-relative: β = λ × task's baseline error [P] — [arXiv 2606.29654](https://arxiv.org/pdf/2606.29654).
- Costs: per-submission interruption fee κ, per-answer time cost η, delay weight w; raising κ delays asking (in their worked example ask immediately if κ≤1.5, after six failed searches if κ=60); estimation errors can cost up to 10.3% on individual portfolios [P] — [arXiv 2610.41129](https://arxiv.org/pdf/2610.41129).
- Conformal Arbitrage picks between a primary model and a more cautious guardian (model or human) with conformal risk control [S] — [arXiv 2506.00911](https://arxiv.org/html/2506.00911). CORA applies conformal risk control to GUI agent actions [S] — [arXiv 2604.09155](https://arxiv.org/pdf/2604.09155).

### Inferences
- Start with a hard cap plus ranking by expected loss; add calibration only after logging enough answered questions (KnowNo used about 400 labelled cases).
- Separate two budgets: clarification (missing information) and approval (irreversible actions). Irreversibility should bypass the clarification cap, as in Magentic-UI's action guards.

### Gaps
- No classic learning-to-defer paper with a human-cost term for LLM agents was retrieved and read.

## Engineering practice for waiting on a person

### Takeaway
Frameworks give pause, persist and resume, but mostly no expiry or default on silence. The desk must define its own deadline and default per question.

### Cited Findings
- **Claude Code / Agent SDK**: AskUserQuestion carries 1–4 questions with 2–4 options each, header ≤12 characters, optional multi-select, free text via "Other"; not available in subagents spawned by the Agent tool; for long waits a PreToolUse hook can return "defer" so the process exits and resumes later [F] — [user input docs](https://code.claude.com/docs/en/agent-sdk/user-input).
- Questions stay open by default; optional `askUserQuestionTimeout` of 60s, 5m or 10m; background, screen-reader and Remote Control sessions wait [P] — [tools reference](https://code.claude.com/docs/en/tools-reference).
- Versions 2.1.198–199 auto-continued after 60 s by default and this was reverted in 2.1.200 after complaints [S] — [release notes](https://github.com/anthropics/claude-code/releases/tag/v2.1.200).
- **OpenAI Agents SDK**: run pauses with `interruptions`; state serialises and resumes; approvals from nested agents surface on the outer run; partial resolution allowed; no timeout or default documented; approval does not guarantee exactly-once execution (use idempotency keys); snapshots are unauthenticated [F] — [docs](https://openai.github.io/openai-agents-python/human_in_the_loop/).
- **AutoGen AgentChat**: `UserProxyAgent` blocks the whole team and that state cannot be saved or resumed; recommended only for short immediate approvals; otherwise stop the run (handoff termination) and resume with the answer [F] — [docs](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/human-in-the-loop.html).
- **AG2**: `context.input(..., timeout=60)` raising `HumanInputError` in newer API; legacy `human_input_mode` ALWAYS/NEVER/TERMINATE [S] — [docs](https://docs.ag2.ai/docs/user-guide/context/human_in_the_loop/).
- **CrewAI**: custom provider raises `HumanFeedbackPending`, state is saved, resume with `from_pending` then `resume`; `default_outcome` applies when feedback is empty (console Enter); no built-in expiry documented. Their example defaults to "rejected", the safe side [F] — [docs](https://docs.crewai.com/v1.15.54/en/learn/human-feedback-in-flows.md).
- LangGraph interrupts: already held; not re-checked.

### Inferences
- Each queued question should carry: default assumption, deadline or "waits", what it blocks, and what happens on silence. Reversible points proceed on the default and are flagged; irreversible ones wait or default to not acting.
- Never block the whole tree on one question; persist state and release the workers.

### Gaps
- No published data comparing time-out policies or their effect on users.
