# Attention and escalation: when to interrupt a person, how to keep it rare, what to do without an answer

Evidence tags, used on every finding:
- **[P]** read by me in the primary source (paper pages or vendor page text).
- **[P*]** primary page, but read through the fetch tool's condensed rendering; check wording before quoting.
- **[A]** abstract only.
- **[S]** secondary summary or search-result summary; verify before relying.

Retrieved 2026-12-23. ACM Digital Library returned 403; PMC showed a bot check once; several pages timed out. No bypass was attempted; other open copies were used or the gap is recorded.

## 1. Interruption science: cost, resumption, boundaries, batching

### Takeaway
Interruptions reliably raise stress, frustration and annoyance; effects on task time and error rate are weak or absent in the lab studies read here. Delivering at task boundaries and batching a few times a day help, but the evidence is small-sample or a single two-week field trial.

### Cited Findings
- [P] Mark, Gudith and Klocke 2008. Lab, 3x2 design (no / same-context / different-context interruption, within subjects; phone vs IM, between), N=48 (81% German students), simulated HR e-mail task, interruptions every 2 minutes. Time on task (interruption time subtracted): baseline 22.77 min, same context 20.31, different 20.60; F(2,77.98)=3.36, p<.05. Errors unchanged (p<.19). E-mails shorter when interrupted (31.49 vs 29.17 and 30.16 words, p<.04). Stress (1-20 scale) 6.92 vs 9.46 / 9.13, F(2,92)=12.15, p<.001; frustration 4.73 vs 6.63 / 6.48; effort 9.50 vs 11.04 / 11.52. Whether the interruption was on-topic made no difference to time. Authors note the extra reorientation cost may exist and be hidden by faster work; not measured. — [Source](https://www.ics.uci.edu/~gmark/chi08-mark.pdf)
- [P] Adamczyk and Bailey 2004. Within-subjects 3 (task) x 4 (predicted best, predicted worst, random, none), N=16 students (13 male). Interruption = a news-title multiple-choice question. Timing main effects: annoyance F(3,12)=10.53, p=.001; frustration F=9.80, p=.002; time pressure p=.013; mental effort p=.026; respect p=.018. Annoyance 56% higher at worst than best and 43% higher at random than best (as the paper words it: "rose"); frustration +49% / +20%. **No significant effect on time on task or resumption lag** (lag measured only to the second). "Best" = breakpoint between well-agreed subtasks, derived from task models built by 25 other people. — [Source](https://hci.rwth-aachen.de/materials/conferences/CHI2004/1p271.pdf)
- [A] Iqbal and Bailey 2008 (CHI): scheduling notifications at breakpoints reduced frustration and reaction time compared with immediate delivery; the relevance of the content decides which kind of breakpoint is appropriate; models detect breakpoints reasonably but differentiate their type poorly. — [Source](https://experts.illinois.edu/en/publications/effects-of-intelligent-notification-management-on-users-and-their/)
- [S] A 2006 Iqbal and Bailey study predicted interruption cost (measured as resumption lag) from task structure with 56-77% accuracy; a survey gives 69-87% accuracy for predicting breakpoint type. — [survey](https://arxiv.org/pdf/1711.10171)
- [P] Fitz et al. 2019, randomized field experiment, N=237 completers, two weeks, four arms: as usual (~80/day in their illustration), hourly batch, 3x/day (9am, 3pm, 9pm), none. Sample: MTurk workers in India, 85% employed; a further 108 (31%) did not finish. Self-report outcomes (plus phone unlocks). 3x/day vs control, Cohen's d: inattention -0.65, stress -0.56, perceived productivity 0.57/0.58, control over phone 0.58, mood 0.49, unlocks -0.60; fear of missing notifications **+0.68** (a cost). Hourly: no difference from control except feeling less interrupted. None: less interrupted (d=-0.74) but anxiety up (d=0.56), phone FoMO up (d=0.59), no attention gain. Participants could always open the app to check. Significance tests not corrected for multiple comparisons; the outcome set was exploratory. (The running text says "greater stress (d=0.56)" for the 3x arm; Table 2 shows stress lower, d=-0.56: a typo.) — [Source](https://static1.squarespace.com/static/57a40c19414fb54f51f8095f/t/614a55faa7b89e25f4e48ad1/1632261627146/2019+Fitz+Batching.pdf)
- [S] Kushlev and Dunn 2015: 124 adults, within-subjects crossover, one week limited to 3 e-mail checks a day vs unlimited. Limiting lowered daily stress; no direct effect on other well-being outcomes (only through stress). Compliance was partial (about 5 checks in the limited week vs about 13 reported unlimited). No effect size retrieved. — [news summary](https://www.cbsnews.com/news/stressed-close-your-email), [UBC](https://psych.ubc.ca/?p=6052)
- [S] Batching e-mail: a later study asks for whom and when batching works (53% kept batching after the intervention). Not read. — [Source](https://pmc.ncbi.nlm.nih.gov/articles/PMC8897209/)

### Inferences
- The desk's main saving is the person's stress and goodwill, not measured minutes. Do not promise "X minutes saved per avoided question"; the two lab studies read do not support it.
- One question rarely costs much; an unpredictable stream does. Hold non-urgent questions and release them (a) at a natural boundary of the person's own activity (they opened the app, just answered, a run finished) or (b) in one to three digests a day.
- Do not go silent: Fitz's "none" arm was worse than 3x/day. A desk that never surfaces anything should still show what it decided on its own.

### Gaps
- No 2020-2026 replication or meta-analysis of notification batching was found; no meta-analysis of interruption effects or replication of resumption-lag findings was found.
- Bailey and Konstan 2006, Iqbal and Bailey 2006-2007 full text and effect sizes not read.
- All interruption studies concern office or phone tasks, none concerns a decision maker answering questions from automated workers.

## 2. Alert fatigue: override rates, what cuts volume safely, security and on-call

### Takeaway
Override rates of drug alerts are very high (46-96% across reviews, about 90% pooled in one). Acceptance falls with each extra and each repeated alert; tiering by severity and removing low-value or repeated alerts are the supported fixes, mostly from uncontrolled before/after or two-site studies.

### Cited Findings
- [S] Review of 23 studies: average override rates 46.2% to 96.2%; "inaccurate" a frequent override reason. — [Source](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7400042/)
- [S] Felisberto et al. 2024 meta-analysis: drug-drug alert override prevalence about 90% (I-squared reported as 100%); override stayed high even after changes that cut alert counts. — [Source](https://journals.sagepub.com/doi/10.1177/14604582241263242)
- [S] 2026 review of 22 studies on measuring alert fatigue: only 1 gave an operational definition; only 3 (13.6%) reported inappropriate override rate; recommends defining fatigue as a sustained fall in *appropriate* responses from baseline. — [Source](https://pmc.ncbi.nlm.nih.gov/articles/PMC13385993/)
- [P*] Ancker et al. 2017, retrospective cohort, 112 primary-care clinicians, 2010-2013, ~1.27M reminders, 326,203 drug alerts, 430,803 encounters. Each extra reminder per encounter: acceptance IRR 0.70; each +5 points of repeated reminders: IRR 0.90. 26.2% of reminders and 31.8% of drug alerts (medians) were repeats for the same patient within a year; after one override, later repeats were overridden 87.9% (reminders) and 99.9% (drug). Workload not associated; **desensitisation over time not supported**. Observational, no appropriateness review. — [Source](https://pmc.ncbi.nlm.nih.gov/articles/PMC5387195/)
- [A] Paterno et al. 2009, two academic hospitals, 71,350 alerts, one tiered by severity and one not. Most severe accepted: 100% tiered vs 34% non-tiered; moderate 29% vs 10% (p<0.001). The top tier at the tiered site was a **hard stop**, so 100% is forced, not persuasion; retrospective, two sites. — [Source](https://academic.oup.com/jamia/article/16/1/40/865495)
- [S] Quality-improvement project: 25 alerts made 90% of interruptive volume; weekly alerts 7,250 to 4,400; outcome effects not evaluated. — [Source](https://pubmed.ncbi.nlm.nih.gov/31940671/)
- [S] Drug-interaction alert refinement: interruptive alerts -40% overall, up to -82% for attending physicians; **two patient-safety events related to the refinements** were reported. — [Source](https://pubmed.ncbi.nlm.nih.gov/30760508/)
- [S] Safety-net hospital de-implemented 15 low-value interruptive alerts: staff time in interruptive alerts -48.6%, no rise in adverse safety events reported (design not powered to show safety, as far as the summary shows; year not confirmed). — [Source](https://pubmed.ncbi.nlm.nih.gov/42977671/)
- [A/S] Security operations: AlAhmadi et al., USENIX Security 2022, qualitative (20 surveyed, 21 interviewed, 7 SOCs); distinguishes false alarms from "benign triggers" (true detection, legitimate activity). It reports perceptions, not a measured false-positive rate despite the "99%" title. — [Source](https://www.usenix.org/conference/usenixsecurity22/presentation/alahmadi)
- [S] USENIX Security 2024 measurement of 115,617,526 SOC alerts: excess alerts matter but false negatives are also a concern. — [Source](https://www.usenix.org/node/299602)
- [S] Study of 12 SOC analysts: 83% of alerts classified correctly, but only 39% of explanations had correct justification (venue/date unconfirmed). — [search result, arXiv](https://arxiv.org/pdf/2604.22001)
- [P*] Google SRE on-call: at most 2 incidents per 12-hour shift (about 6 hours of work each); goals such as fewer than 2 pages per shift and under 5 tickets a day; tune noisy alerts toward 1 alert per 1 incident; response targets about 5 min (user-facing/critical) or 30 min; also guards against *under*load (each engineer on call at least once or twice a quarter). These are practice norms, not study results. — [Source](https://sre.google/sre-book/being-on-call/)

### Inferences
- Implement: (1) de-duplicate on a question fingerprint; once asked or answered, never re-ask unless inputs changed materially; (2) exactly two or three tiers with different delivery, only the top one interrupts; (3) a hard per-period budget for interrupting questions, with overflow demoted, not queued as interrupts; (4) measure "appropriate response" (did the answer change what the system did?) and retire question types that never do.
- Keep a sample audit of suppressed questions. The DDI refinement shows that suppression can cause harm, and override-rate alone cannot show it.

### Gaps
- No randomized trial of tiering or suppression with patient outcomes was found.
- No trustworthy peer-reviewed SOC false-positive percentage retrieved.

## 3. Mixed initiative, attention-sensitive alerting, levels of automation

### Takeaway
Horvitz gives an implementable rule: choose among act, ask, or do nothing by expected utility, and alert only when the value of hearing now rather than at the next natural look exceeds the cost of interrupting. Parasuraman et al. say the automation level should be set per function and judged by consequences for the human, then by reliability and cost of error.

### Cited Findings
- [P] Horvitz 1999, 12 principles (headings): (1) significant value-added automation; (2) consider uncertainty about goals; (3) consider the status of the user's attention in timing, including costs and benefits of deferring; (4) infer ideal action from costs, benefits, uncertainties; (5) "employing dialog to resolve key uncertainties... considering the costs of potentially bothering a user needlessly"; (6) efficient direct invocation and termination; (7) minimise the cost of poor guesses, "including appropriate timing out and natural gestures for rejecting"; (8) scope precision to uncertainty ("doing less" but correctly, to avoid costly undo); (9) let the user refine results; (10) socially appropriate behaviour; (11) memory of recent interactions; (12) keep learning by observing. — [Source](https://www.interruptions.net/literature/Horvitz-CHI99-p159-horvitz.pdf)
- [P] Same paper, decision rule. G = user has the goal, E = evidence. eu(A|E) = p(G|E)u(A,G) + [1-p(G|E)]u(A,¬G); eu(¬A|E) = p(G|E)u(¬A,G) + [1-p(G|E)]u(¬A,¬G). The lines cross at p*. Adding "dialog" D with utilities u(D,G), u(D,¬G) yields two thresholds: below p*(¬A,D) do nothing, between them ask, above p*(D,A) act. Utilities shift with context (deeper focus lowers u(A,¬G) and raises the bar); designers or users may set the thresholds directly. LookOut times out an unanswered question politely; the wait grows with the inferred probability that the user wants the service. Evidence is a prototype plus small timing studies, not a controlled evaluation. — [Source](https://www.interruptions.net/literature/Horvitz-CHI99-p159-horvitz.pdf)
- [P] Horvitz, Jacobs, Hovel 1999. Expected cost of alerting ECA = sum_j C(A_i,F_j) p(F_j|E), F = attention state. Expected cost of delayed action ECDA = max_A sum_j u(A,H_j,t0)p(H_j|E) - max_A sum_j u(A,H_j,t)p(H_j|E). With linear loss rates per criticality class: ECDR = sum_i (t - t0) C^d(H_i) p(H_i|E). Value of alerting now (EVTA) = loss if the user finds it at their next unprompted inspection (using a distribution over the inspection interval) minus loss if told now. Alert when **NEVA = EVTA - ECA > 0**. Batching: NEVA = sum_i EVTA(M_i,t) - ECA(n), where the cost of one alert grows with its complexity; they warn independence may overstate value. Criticality classifier evaluation: trained on ~1,500 e-mails; one author's scores for 200 messages correlated 0.9 with the system's (self-rating by an author: weak evidence). — [Source](https://arxiv.org/pdf/1301.6707)
- [S] Parasuraman, Sheridan, Wickens 2000: automation of four functions (information acquisition, analysis, decision selection, action implementation), each on a scale from manual to full. Primary criteria: human performance consequences; secondary: automation reliability and cost of decision/action consequences. — [record](https://dblp.uni-trier.de/rec/journals/tsmc/ParasuramanSW00.html), [MITRE reprint of the table](https://www.mitre.org/sites/default/files/pdf/pr-16-3426-lessons-lost-automation-in-aviation-definition-of-automation.pdf)
- [S] On the ten-level decision scale, level 6 gives the human a restricted time to veto before automatic execution, level 7 acts then informs, level 10 decides and acts ignoring the human. Exact wording differs between reprints. — [Source](https://skybrary.aero/sites/default/files/bookshelf/2919.pdf)

### Inferences
- Algebra from the two equations (mine): p* = [u(¬A,¬G) - u(A,¬G)] / [u(¬A,¬G) - u(A,¬G) + u(A,G) - u(¬A,G)].
- Desk form: ask only if expected loss from proceeding on the best guess (probability wrong x cost of wrong, after whatever can still be undone later) exceeds the cost of interrupting **and** the answer could change the action. If loss of waiting is low relative to the person's usual next visit, put it in the digest (the inspection-interval idea).
- Level 6 (announce default, veto window) and level 7 (act, then report) map directly to "default with deadline" and "decision log". The level should be a property of the decision type, not of the system.

### Gaps
- Utilities and probabilities must be estimated; none of these sources shows that a language model's self-reported confidence is calibrated enough to serve as p(G|E). Not researched here.
- MITRE table and the 2000 paper itself not read (timeouts/paywall).

## 4. Management doctrine: what goes up

### Takeaway
The classic doctrines give crisp triggers: a forecast breach of a preset tolerance (PRINCE2), irreversibility plus consequence (one-way door), and never send a bare question, send a finished recommendation (completed staff work).

### Cited Findings
- [P*/S] PRINCE2 manage by exception: each level sets tolerances for the level below; inside them the lower level decides; when a tolerance is exceeded **or forecast to be exceeded** it raises an exception to the level above, with options and a recommendation. The wiki's example: cost overrun up to 5% stays with the project manager; a delay up to one month stays, more goes up (illustrative, not standard values). — [prince2.wiki](https://prince2.wiki/principles/manage-by-exception/), [Knowledge Train](https://knowledgetrain.co.uk/project-management/exception-management)
- [S] Tolerance dimensions: time, cost, quality, scope, risk, benefits (six, 6th edition); PRINCE2 7 adds sustainability (seven). The wiki page is internally inconsistent ("six", lists seven). — [prince2.wiki](https://prince2.wiki/principles/manage-by-exception/)
- [S] An "issue report" records a problem that may or may not breach tolerance; an "exception report" is specifically a forecast breach needing a decision above. — [Source](https://trustedinstitute.com/concept/prince2-foundation-v7/progress-practice/exception-report/)
- [P*] Amazon 2016 shareholder letter: "Many decisions are reversible, two-way doors. Those decisions can use a light-weight process"; "most decisions should probably be made with somewhere around 70% of the information you wish you had", with skill at spotting and correcting bad calls; use "disagree and commit" when there is conviction without consensus; "recognize true misalignment issues early and escalate them immediately". The 70% is a heuristic with no study behind it. — [Source](https://www.aboutamazon.com/news/company-news/2016-letter-to-shareholders)
- [S] The earlier (2015) letter distinguishes Type 1 (consequential, nearly irreversible: slow, careful) from Type 2 (reversible: fast, by small groups or individuals) and warns against applying Type 1 process to everything. — [Source](https://resources.rework.com/libraries/business-books/bezos-shareholder-letters)
- [P*] Completed staff work (attributed to Col. Archer J. Lerch, US Army, 1942): study the problem and present one finished solution the chief only approves or rejects; do not ask the chief what to do, recommend what the chief should do; consult other staff yourself; a rough draft is allowed only if substantively complete; test: would you sign it and stake your reputation on it? — [Source](https://govleaders.org/completed-staff-work.htm); another attribution (to President Truman, via James Webb) is reported at [Wikipedia](https://www.wikipedia.com/wiki/Completed_staff_work).

### Inferences
- A rule set the desk can run: escalate if ANY of (a) a preset tolerance on time, cost, quality, scope, risk or benefit is forecast to break; (b) the choice is irreversible or expensive to undo and consequential; (c) it depends on a preference or fact only the person holds and it changes the recommendation; (d) a real conflict between analysts about goals (not about facts) persists. Everything else: decide, log, continue.
- Every escalation carries: the recommendation, one or two alternatives, what happens by default and when, and what it would cost to reverse.

### Gaps
- Official AXELOS/PeopleCert PRINCE2 text not read (paywalled manual).
- Delegation-of-authority matrices: no source retrieved; "disagree and commit" and these doctrines have no controlled evidence found.

## 5. Operations and software: pages, severity, review comments, approval gates

### Takeaway
Mature practice: page only for urgent, actionable, novel problems that need judgment; everything else is a ticket or dashboard; every comment declares whether it blocks; and every approval gate states a time-out and a terminal outcome, which is normally "fail or escalate", not "proceed".

### Cited Findings
- [P*] Google SRE: "Every page should be actionable"; "If a page merely merits a robotic response, it shouldn't be a page"; pages should be about novel problems; test for urgent, actionable, user-visible; ask "Is that action urgent, or could it wait until morning?"; e-mail alerts easily become noise; prefer symptoms over causes. — [Source](https://sre.google/sre-book/monitoring-distributed-systems/)
- [P*] PagerDuty severity: SEV-1/2 are major incidents (page incident commander); SEV-3 high-urgency page to the team; SEV-4 low-urgency; SEV-5 ticket. When unsure, take the higher severity and argue about it in the postmortem. — [Source](https://docs.pagerduty.com/ops-guides/incident-response-guide/severity-levels)
- [P*] PagerDuty escalation: per-level timeout, default 30 min (minimum 1 min single target, 3 min multiple); no acknowledgement moves to the next level; optional repeat up to 9 times; afterwards the incident stays assigned to the last user. Acknowledge is separate from resolve. — [Source](https://docs.pagerduty.com/incident-management/schedules/escalation-policies)
- [P*] Google code review: respond within one business day at most; do not break focused work to review, wait for a natural break; "LGTM with comments" approves while leaving optional or minor comments, and the reviewer says which. — [Source](https://google.github.io/eng-practices/review/reviewer/speed.html)
- [S] Conventional Comments: label plus decoration, "(blocking)" must be resolved before acceptance, "(non-blocking)" must not prevent it; nitpicks are non-blocking by nature. — [Source](https://conventionalcomments.org/)
- [P*] GitHub environments: up to 6 required reviewers, one approval suffices; optional prevent-self-review; wait timer 1 to 43,200 minutes. — [Source](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
- [S] GitHub Enterprise Server docs: a job not approved within 30 days fails automatically (3.1 wording: cancelled); rejection fails the workflow. Not confirmed on the current cloud page. — [Source](https://docs.github.com/en/enterprise-server@3.5/actions/managing-workflow-runs/reviewing-deployments)

### Inferences
- Every question should be born with: class (interrupt / digest / log-only), blocking flag, deadline, default, terminal state. "Unsure which class" rounds up only for irreversible matters; rounding up everywhere would recreate alert fatigue (incident practice rounds up because missing an outage is very costly).

### Gaps
- No controlled study comparing blocking vs non-blocking review comments was searched or found.

## 6. Workflow engines: human task with deadline and default

### Takeaway
The common model is a durable wait for either a correlated signal or a timer, with an explicit branch for time-out; reminders are a separate non-interrupting timer. None of the engines supplies a sensible default for you, and some wait practically forever unless told otherwise.

### Cited Findings
- [P] AWS Step Functions: `.waitForTaskToken` pauses until SendTaskSuccess or SendTaskFailure returns the token; without a limit a task waits until the one-year execution quota; set `HeartbeatSeconds` to avoid stuck executions (task fails with `States.Timeout`; SendTaskHeartbeat resets it); `TimeoutSeconds` caps a task's total duration; a new token is generated after a time-out. — [Source](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html)
- [P*] Temporal human-in-the-loop recipe: workflow blocks on `wait_condition` for a signal OR a durable timer; the signal handler accepts the decision only if the request ID matches the pending one; on time-out the request is cancelled, not executed (example default 5 minutes, chosen by the recipe). No compute while waiting. — [Source](https://docs.temporal.io/ai-cookbook/human-in-the-loop-python)
- [S] BPMN/Camunda: interrupting boundary timer ends the user task and takes its flow; non-interrupting one leaves the task open and starts a side flow. Common pattern: a repeating non-interrupting timer for reminders (e.g. `R3/PT10M`) plus one interrupting timer as the hard deadline. A forum report says an escalation boundary event on a user task failed to deploy (version-dependent, anecdotal). — [Camunda timer events](https://docs.camunda.org/manual/reference/bpmn20/events/timer-events), [forum](https://forum.camunda.io/t/email-reminders-using-two-boundary-event-timers/8430)
- [S] Airflow 3.1+ HITL operator: `response_timeout` bounds the human wait (none if unset); `defaults` names the option taken on time-out; using `execution_timeout` for this is deprecated. — [tutorial](https://airflow.apache.org/docs/apache-airflow/3.2.0/tutorial/hitl.html), [operator source](https://airflow.apache.org/docs/apache-airflow-providers-standard/1.20.0/_modules/airflow/providers/standard/operators/hitl.html)

### Inferences
- State machine: queued -> shown -> answered | expired-default-applied | expired-parked | withdrawn (no longer matters) | superseded. Accept answers by question ID and version only; handle a late answer explicitly (apply if the step is reversible, else report that it arrived after the default ran).
- Recommended default policy (mine, not from vendor docs): reversible = proceed on the recommended option and mark the output "assumed"; irreversible = never auto-proceed, park that branch only and let independent branches continue; safety-relevant = the Temporal pattern (cancel, do not execute).

### Gaps
- No vendor document found that gives a general recommendation on *which* outcome should be the default. Camunda 8 documentation page returned 403.

## 7a. Form of the question: defaults, options, open vs closed, number

### Takeaway
Defaults are powerful on average but vary widely, so a recommended default will often simply be accepted; choice overload has a near-zero average effect and depends on conditions. Clarifying questions can make people check answers less carefully.

### Cited Findings
- [S] Johnson and Goldstein 2003 online experiment (organ donation): consent about 42% under opt-in framing vs 82% (opt-out) and 79% (forced neutral choice). — [AMA Journal of Ethics summary](https://journalofethics.ama-assn.org/2005/09/jdsc1-0509.html)
- [S] Jachimowicz et al. 2019 meta-analysis: 58 default studies, N=73,675, d=0.68 (95% CI 0.53-0.83), large heterogeneity; authors' bias tests did not suggest inflation. — [record](https://collaborate.princeton.edu/en/publications/when-and-why-defaults-influence-decisions-a-meta-analysis-of-defa/)
- [S] Context for critique: Maier et al. 2022 argue no evidence for nudging in general remains after publication-bias correction (Mertens data); Szaszi et al. 2022 find adjusted averages of roughly 0.08 (or 0.03) to 0.31 and name defaults as a domain where larger effects may hold. These concern choice-architecture at large, not the default meta-analysis itself. — [Maier](https://www.pubmed.gov/35858389/), [Szaszi](https://pmc.ncbi.nlm.nih.gov/articles/PMC9351519/)
- [S] Scheibehenne, Greifeneder, Todd 2010: 50 experiments, 63 conditions, N=5,036; mean choice-overload effect virtually zero, large between-study variance. — [Source](https://abcwest.cogs.indiana.edu/pmwiki/pdf/scheibehenne.options.2010.pdf)
- [S] Chernev, Böckenholt, Goodman 2015: 99 observations, N=7,202; overload is significant once moderated by choice-set complexity, task difficulty, preference uncertainty and decision goal. — [Source](https://www.kellogg.northwestern.edu/faculty/research/detail/2015/when-product-assortment-leads-to-choice-overload-a-conceptual)
- [S] Survey method: satisficing rises with task difficulty and falls with ability and motivation; offering "no opinion" did not improve data quality and could suppress real opinions (POQ 2002, 66:371-403). — [Krosnick's review](https://web.stanford.edu/dept/communication/faculty/krosnick/docs/1999/1999%20AnnRevSurvey.pdf), [paper PDF mirror](https://typeset.io/pdf/the-impact-of-no-opinion-response-options-on-data-quality-34kob2kkua.pdf)
- [S] Length: Galesic and Bosnjak 2009 web experiment, announced length 10 vs 20 min: 75% vs 65% started; another study saw no participation effect when length was not announced. Marcus et al. 2007: response 31% (91 items) vs 19% (359 items). — [search hit](https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_61762881), [review](https://www.sowi.uni-mannheim.de/media/Einrichtungen/gip/Bilder/Dokumente/revilla_hoehne__2020__-_online_survey_length.pdf)
- [A] Arxiv 2611.01087 (2026 preprint, not peer reviewed as far as shown): experiment, N=180, six everyday decisions. Clarifying questions raised perceived understanding and satisfaction, but people reviewed less and accepted more outputs unchanged **including erroneous ones**, especially errors adjacent to what was asked. — [Source](https://arxiv.org/abs/2611.01087)

### Inferences
- Offer 2-4 concrete options, recommended one first and marked, with one-line consequences, plus "other (write)" and an explicit "you decide". This is a design judgement: no source fixes the number. An explicit "you decide" differs from a hidden "don't know": it is a real delegation and should be recorded as such.
- Because defaults stick, silence must not be recorded as the person's preference. Store "assumed by system, not confirmed", and never learn preferences from expiries.
- Batch at most a handful; show the count and rough effort up front (announced length affects starting).
- After answering, the person may trust the rest too much: keep assumptions next to the result, especially ones near the question asked.

### Gaps
- Iyengar and Lepper 2000 original numbers not retrieved (and later meta-analysis puts them in doubt on average).
- No study found on completion as a function of 1-10 questions; survey evidence concerns much longer instruments.
- No controlled comparison of closed vs open questions for expert decision makers retrieved.

## 7b. Requirements practice: limiting questions to a busy stakeholder

### Takeaway
Practice uses assumption logs (owner, due date before the dependent decision, impact if false, response if false) and recommendations in place of open questions. This is practitioner convention; no outcome study was found.

### Cited Findings
- [S] Typical assumption-log fields: ID, testable statement, rationale, owner, validation method, due date set before the affected planning decision, status, impact if false, response if false, last reviewed; prioritised by uncertainty and impact. — [ones.com template](https://ones.com/blog/project-assumption-validation-log-template-evidence-and-disposition/), [UK government analysts' guide](https://best-practice-and-impact.github.io/analysis_project_documentation/assumptions_and_issues_log.html)
- [S] Status sets vary (e.g. Assumed / Validating / Confirmed / Rejected). The log supplements a risk register; many assumptions are or become risks. — [Source](https://ones.com/blog/how-to-create-an-assumption-log-for-a-project/)
- [P*] "Show a draft, do not ask" is the completed-staff-work rule (section 4). — [Source](https://govleaders.org/completed-staff-work.htm)
- [S] LLM-agent work on the same trade-off scores a system by task performance against number of questions, splitting "when to ask / what to ask / how to use the answer". — [Zhang and Choi, arXiv 2311.09469](https://arxiv.org/pdf/2311.09469v1.pdf); ICLR 2025 work reports models often fail to ask when they should, and trains them to ask only when needed. — [arXiv 2410.13788](https://arxiv.org/html/2410.13788v2)

### Inferences
- Make the assumption register the default channel and the question the exception: an assumption gets promoted to a question only when impact-if-false is high AND confidence is low AND only the person can resolve it. The person can correct any logged assumption at any time, which triggers recomputation of dependent parts only.
- Suggested desk pipeline (synthesis of sections 1-7, to be tested, not evidence): collect -> merge duplicates -> try to answer from context, files and other analysts -> drop if the answer would not change the output -> classify (reversibility, impact, confidence, urgency) -> route to log / digest / interrupt under a budget -> wait with deadline and default, pausing only dependent branches -> record answer for reuse -> review which question types ever changed an outcome.
- One front-loaded short batch (before expensive work) fits the boundary-timing evidence and the workflow model, provided later questions remain possible for true exceptions.

### Gaps
- RAID-log and "prioritised question list" guidance from an authoritative body (IIBA BABOK, PMI) not retrieved.
- No empirical study found on assume-and-validate versus asking.
