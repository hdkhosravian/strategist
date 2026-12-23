# Intelligence analysis and military staff methods

Compiled 2026-12-23. Provenance tags on every finding:
- **[P]** read in the primary text (page or PDF).
- **[P-sum]** primary page, but seen through a fetch tool's summary, not verbatim.
- **[A]** abstract.
- **[S]** secondary source or search-engine summary; verify before quoting.

## 1. Structured analytic techniques: exact procedures

### Takeaway
The 2009 CIA Tradecraft Primer gives short, directly usable procedures. It groups them as diagnostic (expose assumptions and gaps), contrarian (attack the current view) and imaginative; it says they are no guarantee of accuracy but improve "sophistication and credibility".

### Cited Findings
All [P], [CIA Tradecraft Primer, 2009](https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf), printed page numbers in brackets.

**Key Assumptions Check** (pp.7-9). A key assumption is "any hypothesis that analysts have accepted to be true and which forms the basis of the assessment". Use at project start (1-2 hours) and again before finalising.
1. Write down the current analytic line.
2. Articulate all premises, stated and unstated, that must be accepted for the line to be valid.
3. Challenge each: why must it be true, and does it hold under all conditions?
4. Keep only those that "must be true"; state under what conditions or information they would not hold.
- Questions per assumption: How much confidence, and why? What would undermine it? Is it really a key uncertainty? True in the past but less now? If wrong, how does the line change? Did this reveal new factors?

**Quality of Information Check** (pp.10-11). Ongoing and periodic; "Having multiple sources on an issue is not a substitute for having good information".
1. Keep a database of information by source type and date, with notes on strengths and weaknesses.
2. Review all sources for accuracy.
3. Identify the most critical or compelling sources.
4. Check that critical reporting has strong corroboration.
5. Re-examine previously dismissed information in light of new facts.
6. Flag recalled (withdrawn) reporting; check whether judgments depended on it.
7. Check that ambiguous information was interpreted and caveated properly.
8. State a confidence level for sources likely to be reused.

**Indicators or Signposts of Change** (pp.12-13).
1. Identify competing hypotheses or scenarios.
2. For each, list observable activities, statements or events expected.
3. Review and update the lists regularly to see which are changing.
4. Identify the most likely hypothesis from the number of changed indicators observed.
- Optional: two lists per hypothesis (signs it is emerging, signs it is not).

**Analysis of Competing Hypotheses** (pp.14-15).
1. Brainstorm, with diverse analysts, all reasonable hypotheses.
2. List all significant evidence and arguments relevant to them.
3. Matrix: hypotheses across, evidence down; mark each cell consistent, inconsistent or not applicable.
4. Refine the matrix; add hypotheses and re-examine information if needed.
5. Focus on disproving; tally inconsistent and consistent items per hypothesis.
6. Sensitivity: if the few critical items were wrong, misleading or deceptive, what changes?
7. Ask what expected evidence is missing; consider denial and deception.
8. State relative likelihood; report all conclusions, including weaker hypotheses still to be monitored.
9. Identify indicators to monitor.
- Evidence consistent with all hypotheses has no diagnostic value (footnote 5).

**Devil's Advocacy** (pp.17-18). Use against a single strong consensus on a question one cannot afford to get wrong.
1. Outline the mainline judgment, key assumptions and supporting evidence.
2. Select the assumption(s) most open to challenge.
3. Review the information for questionable validity, possible deception, major gaps.
4. Highlight evidence supporting an alternative or contradicting the current view.
5. Present findings to the group.
6. If major flaws appear, draft a separate contrarian paper.
7. Label it clearly as devil's advocacy and restate the conventional view.

**Team A / Team B** (pp.19-21). Use when two or more strong views really exist (not to manufacture one); costly.
- Analysis phase: identify the competing views; assign a team to each to build its best case; review supporting information; identify missing information; present key assumptions, key evidence and logic explicitly.
- Debate phase: oral presentations; an independent "jury of peers" questions assumptions, evidence, logic; teams rebut each other; jury weighs strength and recommends next research.

**High-Impact / Low-Probability** (pp.22-23).
1. Define the high-impact outcome clearly.
2. Devise one or more precise pathways to it.
3. Insert triggers or momentum changes.
4. Brainstorm triggers with analysts of broad experience.
5. For each pathway list indicators.
6. Identify factors that would deflect a bad outcome or encourage a good one.

**"What If?"** (pp.24-25). Differs from HILP: accepts the event as significant and goes straight to how it could happen.
1. State the conventional line. 2. Assume the event has happened. 3. Choose triggering events. 4. Build a chain of argument (logic as much as evidence). 5. Think backwards: what must occur at each stage. 6. Identify one or more pathways. 7. Indicators per scenario. 8. Consequences, positive and negative. 9. Monitor indicators periodically.

**Also in the primer** (pp.27-32): structured brainstorming (10-12 people; focal question; silent notes; end after two or three pauses; silent clustering; vote on one or two areas each); Outside-In Thinking (list external forces one cannot influence, then factors actors can influence, assess effect, check evidence); Red Team Analysis (experts adopt the target's setting, ask first-person questions, draft decision papers as the target).

### Inferences
- Pairing matches the primer's own logic: Key Assumptions Check and information check at start; indicators after hypotheses; contrarian methods only against a formed consensus; Team A/B only for real disagreement.
- The CIA ACH text says to tally both inconsistent and consistent items, whereas the critique in Mandel et al. (section 2) describes ACH as summing only inconsistencies (Heuer's version). Versions differ; specify which you implement.

### Gaps
- Heuer and Pherson's book was not read (not openly available in this search); their step variants are not given here.
- Pitfalls of the historical 1976 Team B exercise were not researched.

## 2. Evidence on effectiveness

### Takeaway
There is little evidence that structured techniques raise accuracy, and controlled experiments on ACH with analysts show no gain or slight harm. What did improve accuracy in the same experiments was statistical post-processing: recalibrating judgments to be coherent and averaging several independent judges.

### Cited Findings
**Mandel, Karvetski and Dhami (2018)**, [Judgment and Decision Making 13(6)](https://www.cambridge.org/core/journals/judgment-and-decision-making/article/boosting-intelligence-analysts-judgment-accuracy-what-works-what-fails/1530E9DAE8F42B2E8FC2B5FE374DB50F) [P-sum]
- Design: 50 UK intelligence analysts randomised to ACH (8-step, trained) or no method; four hypotheses, 12 probabilistic cues, naive Bayes benchmark.
- Mean absolute error: control 0.21, ACH 0.26 (d = 0.43, p = .14, not significant). Unitarity (ideal 1.0): 1.54 vs 1.77 (d = 0.45, p = .13). Additivity violation 0.56 vs 0.82 (d = 0.52, p = .08). Rank-order correlation: no difference (p = .78). The one significant ACH benefit: usefulness ratings tracked information value better (r = .68 vs .17, d = 1.59).
- Coherentisation (adjusting judgments to sum correctly): MAE 0.23 to 0.15 (35% lower, d = 0.96).
- Equal-weight averaging across all 50: MAE 0.09 (61% lower than raw); most gain with about three judges; coherence weighting did not beat equal weighting. Random responses showed similar gains from averaging, so much of it is variance reduction.
- Authors' reasons ACH failed: ignores supporting evidence in scoring, coarse undefined "consistency" scale, ignores base rates, separates evidence rating from hypothesis judgment. Limits: small sample, tidy task.

**Dhami, Belton and Mandel (2019)**, [Applied Cognitive Psychology](https://strathprints.strath.ac.uk/69049/) [A, summarised]
- 50 analysts randomised to ACH or not. ACH-trained analysts did not follow all steps; evidence on confirmation bias was mixed; ACH may increase inconsistency and error. A [search summary](https://repository.mdx.ac.uk/item/8834v) [S] adds that ACH users used base rates less. N and design match the 2018 study, so probably the same experiment, not an independent replication (my inference).

**Other studies**
- Karvetski et al. (2020, Judgment and Decision Making 15(6)): ACH made mock analysts' probability judgments worse in some conditions. [S] [link](https://dlab.sauder.ubc.ca/sjdm/journal/20/200430/jdm200430.html)
- Task-structure study (appears 2024): N = 161; arranging hypotheses as rows and evidence as columns reduced confirmation bias, the ACH-style layout did not. [S] [PMC11169332](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11169332/)
- Whitesmith (2019): ACH did not reduce confirmation bias or serial-position effects. [S, citing papers] [link](https://www.researchgate.net/publication/328501769_The_efficacy_of_ACH_in_mitigating_serial_position_effects_and_confirmation_bias_in_an_intelligence_analysis_scenario)
- MITRE 2004: ACH reduced confirmation bias only in participants without intelligence background. Joint Military Intelligence College 2000: structured hypothesis testing markedly improved accuracy in one of two experiments, little effect in the other. [P, as reported by RAND](https://www.rand.org/content/dam/rand/pubs/research_reports/RR1400/RR1408/RAND_RR1408.pdf)

**Reviews and critiques**
- RAND (Artner, Girven, Bruce), [RR1408](https://www.rand.org/content/dam/rand/pubs/research_reports/RR1400/RR1408/RAND_RR1408.pdf) [P, pp.1-5]: the IC does not systematically evaluate these techniques; a small pilot found products using them addressed a broader range of outcomes and implications (too small for firm conclusions; logic not always transparent). It also reports academic findings that devil's advocacy does not necessarily promote real re-examination and can heighten confidence in the preferred hypothesis, and that two Tetlock experiments found scenario development reduced predictive accuracy.
- Chang, Berdini, Mandel and Tetlock (2018): techniques may treat bias as one-directional and may amplify noise; no metrics to detect overcorrection. [S] [Frontiers perspective citing it](https://frontiersin.org/articles/10.3389/fpsyg.2018.02640/full), [UT note](https://intelligencestudies.utexas.edu/?p=604). The same perspective [P-sum] says most techniques are weakly defined multistep processes, and recommends rigorous testing, post-analytic recalibration and aggregation, and accuracy monitoring.
- Coulthart (2017), review of 12 core techniques: reported to find credible support for ACH and devil's advocacy as process improvements, with a field experiment on ACH and indicators. [S] [link](https://www.researchgate.net/publication/313486005_An_Evidence-Based_Evaluation_of_12_Core_Structured_Analytic_Techniques). This conflicts with the controlled results above.

### Inferences
- For a multi-analyst system: have several analysts estimate independently, check probabilities cohere, average them. This is the best-supported lever found here.
- Use structured techniques as transparency and coverage tools (assumptions, alternatives, indicators), not as accuracy guarantees.
- A devil's advocate that is only ritual may raise false confidence; require it to change something or state why not.

### Gaps
- No controlled accuracy test found for Key Assumptions Check, indicators, Team A/B, HILP or What-If. Absence in this search, not proof none exists.
- No verified 2021-2026 peer-reviewed replication beyond the items above.
- Chang et al. 2018, Coulthart 2017 and Whitesmith 2019 originals not read.

## 3. Analytic standards, probability language, confidence

### Takeaway
ICD 203 gives five standards, nine tradecraft standards, a seven-band probability scale, and a ban on putting confidence and likelihood in one sentence. The UK yardstick uses bands with deliberate gaps. Experiments favour numbers over words for conveying probability.

### Cited Findings
[ICD 203](https://archive.dni.gov/files/documents/ICD/ICD-203.pdf), 2015, amended 2022 and 2023 [P, pp.1-6]
- Five standards: objective (awareness of own assumptions, reasoning techniques that reveal bias, not unduly constrained by previous judgments); independent of political consideration; timely; based on all available sources (identify and address critical gaps); implements the tradecraft standards.
- Nine tradecraft standards: (1) describe quality and credibility of sources, data, methods; (2) express and explain uncertainty (likelihood and confidence, causes of uncertainty, dependence on assumptions, indicators that would change it); (3) distinguish information from assumptions and judgments; state linchpin or gap-bridging assumptions, what follows if they are wrong, and indicators that would alter judgments; (4) analysis of alternatives, especially under high uncertainty or high-impact low-probability; (5) customer relevance and implications; (6) clear logical argumentation, main message up front, acknowledge contrary information; (7) explain change from or consistency with previous judgments; (8) make accurate judgments, do not avoid hard ones to reduce risk of being wrong; state likelihood, timing and nature; (9) effective visuals.
- Scale (two synonymous term rows; do not mix):

| Term | Synonym | Range |
|---|---|---|
| almost no chance | remote | 01-05% |
| very unlikely | highly improbable | 05-20% |
| unlikely | improbable | 20-45% |
| roughly even chance | roughly even odds | 45-55% |
| likely | probable | 55-80% |
| very likely | highly probable | 80-95% |
| almost certain | nearly certain | 95-99% |

- Products using a confidence level "must not combine a confidence level and a degree of likelihood ... in the same sentence". Confidence rests on logic and evidence base: quantity and quality of sources, understanding of the topic.
- Sourcing is governed by ICD 206 (source descriptors, source summary statements). ICD 206 itself was not read.

[UK PHIA Probability Yardstick](https://www.gov.uk/government/publications/explaining-uncertainty-in-uk-intelligence-assessment/explaining-uncertainty-in-uk-intelligence-assessment) [P-sum]
- Remote chance >0 to about 5%; highly unlikely about 10-20%; unlikely about 25-35%; realistic possibility about 40 to <50%; likely/probable about 55-75%; highly likely about 80-90%; almost certain about 95 to <100%. Gaps between bands have no term.
- Analytical Confidence Rating High/Moderate/Low, assessed on information base, analytical rigour, complexity and volatility, with a statement explaining the remaining uncertainty and how confidence could be raised.

**Verbal versus numeric**
- Mandel and Irwin (2021): intended uncertainty is understood more accurately from numeric than verbal scales; combining adds little. [S] [link](https://www.researchgate.net/publication/340375795_Words_or_Numbers_Communicating_Probability_in_Intelligence_Analysis)
- Correspondence with the ICD 203 scale improved substantially only when numeric ranges were bracketed in the text. [S] [PMC6469752](https://pmc.ncbi.nlm.nih.gov/articles/PMC6469752)
- Friedman et al. (2018): forecasters using fine-grained numeric probability did better than those using coarse verbal categories. [S] [link](https://cpb-us-e1.wpmucdn.com/sites.dartmouth.edu/dist/0/433/files/2014/09/Friedman-and-Zeckhauser-Evaluating-Intelligence.pdf) (effect size not obtained)
- Friedman, Lerner, Zeckhauser (2017), 407 US national security officials: numbers gave better arithmetic accuracy; verbal terms conveyed an implied recommendation more clearly. [S] [paper](https://sites.dartmouth.edu/friedman/files/2014/06/Friedman-Lerner-Zeckhauser-IO-2017.pdf)
- Irwin and Mandel (2023), as cited in a later paper: advising that probability and confidence be assessed separately is questionable because analysts and lay people treat them as related. [S] [Cambridge](https://www.cambridge.org/core/product/E67548E8010A47345C3439D45D9EC6B3/core-reader)

### Inferences
- Show a number with any word; keep confidence in its own sentence with its reason and what would raise it.

### Gaps
- NATO's probability scale (AJP-2.1) was not read.

## 4. Source evaluation: Admiralty / NATO system

### Takeaway
Two independent ratings, source reliability (A-F) and information credibility (1-6). Experiments and reviews say users do not keep them independent and interpret the labels inconsistently.

### Cited Findings
Tables as reproduced from US FM 2-22.3 in [Small Wars Journal, 2026-10-02](https://smallwarsjournal.com/2026/10/02/beyond-the-admiralty-code-rethinking-information-evaluation-civil-affairs/) [S, page read through fetch summary]
- A Reliable: no doubt of authenticity, trustworthiness, competency; history of complete reliability. B Usually reliable: minor doubt; valid most of the time. C Fairly reliable: doubt, but has provided valid information. D Not usually reliable: significant doubt, but has provided valid information. E Unreliable: lacking; history of invalid information. F Cannot be judged: no basis.
- 1 Confirmed: by other independent sources; logical; consistent. 2 Probably true: not confirmed; logical; consistent. 3 Possibly true: not confirmed; reasonably logical; agrees with some information. 4 Doubtfully true: not confirmed; possible but not logical; no other information. 5 Improbable: not confirmed; not logical; contradicted. 6 Cannot be judged.
- Procedure: rate source and item separately, report as a pair (e.g. B2). NATO wording differs slightly (A "completely reliable") [S].

**Critiques**
- Kelly, Budescu, Dhami, Mandel (2025, Judgment and Decision Making 20): 74 analysts, 175 non-experts. Judges most reliable when the two ratings were moderately consistent; trustworthiness leaned on source reliability; only accuracy ratings consistently predicted use. The paper reports earlier findings: codes cluster on the diagonal (A1, B2, C3; Baker et al. 1968); inconsistent interpretation (Samet 1975: about a third of cases ambiguous or inconsistent). [P-sum, first two thirds] [Cambridge](https://www.cambridge.org/core/product/E67548E8010A47345C3439D45D9EC6B3/core-reader)
- Irwin and Mandel (2019): wording and structure leave room for subjectivity; propose an alternative. [S] [link](https://sciety.org/articles/activity/10.31234/osf.io/m8yxb_v3)
- "Confirmed by independent sources" is often unattainable where only one authoritative source exists, and the scheme ignores information age. [S] [SWJ](https://smallwarsjournal.com/2026/10/02/beyond-the-admiralty-code-rethinking-information-evaluation-civil-affairs/)

### Inferences
- For a system: record source track record, corroboration (count of independent origins), and date as separate fields; do not derive one from another.

### Gaps
- FM 2-22.3 appendix itself could not be read.

## 5. Military planning: MDMP, running estimates, wargaming, decision points

### Takeaway
Seven-step planning, with staff keeping continuously updated running estimates that always carry recommendations, and pre-identified decision points tied to information requirements and actions.

### Cited Findings
[ADP 5-0, The Operations Process, 31 July 2019](https://armypubs.army.mil/epubs/DR_pubs/DR_a/ARN18126-ADP_5-0-000-WEB-3.pdf) [P, text extracted; a newer edition was not checked]
- MDMP (para 2-93): receipt of mission; mission analysis; course-of-action (COA) development; COA analysis; COA comparison; COA approval; orders production, dissemination and transition. Steps may be revisited.
- Running estimate (1-54 to 1-58): "continuous assessment of the current situation"; each staff section keeps one covering facts, assumptions, friendly status, enemy status, civil considerations, conclusions and recommendations; it "always include[s] recommendations for anticipated decisions". Valid COAs are feasible, acceptable, suitable, distinguishable, complete.
- Decision point (2-37): "a point in space and time when the commander or staff anticipates making a key decision", tied to a CCIR.
- Decision support matrix (4-32): lists decision points, their locations, criteria to evaluate, actions, and units responsible. Also links to information collection assets and response options (2-38).
- Execution (4-26 to 4-30, table 4-1): detect variances (opportunity or threat). Minor variances: continue. **Execution decisions** implement a planned action in anticipated circumstances; the commander may have staff supervise them. **Adjustment decisions** respond to unanticipated situations: commander determines time available and picks a method; reallocate resources, change concept, or (last resort) change mission.
- Assessment recommendations include updating or removing critical assumptions and adjusting decision points (5-29).
- When time is short, the rapid decision-making and synchronization process seeks a timely and effective rather than optimal solution (2-98).
- Wargaming: action, reaction, counteraction for each COA; steps include gather tools, list forces, list assumptions, list known critical events and decision points; outputs are refined COAs, decision points, critical events, synchronization matrix. [S] [army.mil](https://www.army.mil/article-amp/280950/defining_conditions_for_success), [PPB](https://home.army.mil/wood/contact/publications/ppb/War-Gaming)

### Inferences
- The execution/adjustment split is a ready rule: pre-agreed branches with stated triggers run without asking; anything outside them goes up.

### Gaps
- FM 5-0 (2022/2024) detailed wargaming method and screening could not be opened.
- No controlled evidence on MDMP effectiveness was searched; one [article](https://absel-ojs-ttu.tdl.org/absel/article/view/3321/3255) [S] notes doctrine under-describes how to wargame.

## 6. Commander's critical information requirements

### Takeaway
A CCIR is information the commander designates as critical to timely decisions. Staff only recommend; the commander designates; the list is deliberately small; each ties to a likely decision; staff recommend changes as the operation evolves.

### Cited Findings
[ADP 5-0 paras 1-40 to 1-44](https://armypubs.army.mil/epubs/DR_pubs/DR_a/ARN18126-ADP_5-0-000-WEB-3.pdf) [P]
- Definition: "an information requirement identified by the commander as being critical to facilitating timely decision making" (from JP 3-0).
- Designated "based on likely decisions"; may support one or more decision points.
- "During planning, staffs recommend information requirements for commanders to designate as CCIRs. During preparation and execution, they recommend changes."
- "Always promulgated by a plan or order, commanders limit the number of CCIRs ... The fewer the CCIRs, the easier it is for staffs to remember, recognize, and act on each one." Rapid reporting of CCIRs to the commander is essential. No numeric cap is given.
- Two categories only: PIR (needed to understand the threat and environment; intelligence officer manages) and FFIR (status of own forces and support; operations officer manages).
- Essential elements of friendly information (what to protect) are not CCIRs but have the same priority.

Other
- Any staff section may suggest candidates. [S] [MDMP handout](https://api.army.mil/e2/c/downloads/2023/11/17/f7177a3c/23-07-594-military-decision-making-process-nov-23-public.pdf)
- CCIRs are specific to an operation and to the commander who specifies them, linked to a current or future mission, and time-sensitive (FM 5-0 quoted). The same article reports a case where failing to revisit the FFIRs until after a mid-rotation review "created a blind spot". [P-sum] [army.mil](https://www.army.mil/article/286869)
- LTIOV (latest time information is of value): the time by which information must arrive to inform the decision; earlier than the decision point if someone must process it first. [S, older FM 34-130] [glossary](https://www.globalsecurity.org/intell/library/policy/army/fm/34-130/gloss.htm)
- CCIRs help commanders by reducing information requirements to a manageable set. [S] [NDU Press](https://ndupress.ndu.edu/Media/News/News-Article-View/Article/3843920/commanders-critical-information-requirements-crucial-for-decisionmaking-and-joi)

### Inferences
- Question-desk rule set taken from this: an item reaches the decision maker only if it (a) names the decision it changes, (b) is on an approved short list or is proposed for it, (c) has a latest useful time; it expires when that time passes or the decision is taken; anyone may nominate, only the owner approves.

### Gaps
- No doctrinal explicit expiry rule was found; expiry above is inferred from "changes" and LTIOV.
- Joint Staff CCIR focus paper and NDU article refused automated fetch (403); not read.
- The frequently quoted "no more than N" limit was not found in anything read.

## 7. Commander's intent, mission command, completed staff work

### Takeaway
Subordinates are expected to act without further orders, inside the commander's stated purpose and end state, when the plan no longer fits or an opportunity or threat appears. Completed staff work says: bring one finished recommendation, not questions.

### Cited Findings
- Commander's intent: "a clear and concise expression of the purpose of the operation and the desired military end state" that helps subordinates act "without further orders, even when the operation does not unfold as planned". Easy to remember and understood two echelons down. [P] [ADP 5-0 para 1-38](https://armypubs.army.mil/epubs/DR_pubs/DR_a/ARN18126-ADP_5-0-000-WEB-3.pdf)
- Mission command principles: competence, shared understanding, mutual trust, mission orders, commander's intent, disciplined initiative, risk acceptance. Mission orders state purpose and leave the "how"; commanders allocate resources when delegating. [P, same, 1-13/1-14]
- Risk: accept deliberate risk; "gambling" is risking the force without reasonable information about the outcome; identified risks are communicated to higher headquarters. [P, same, 2-83/2-84]
- Disciplined initiative: action without orders when existing orders no longer fit the situation or unforeseen opportunities or threats arise; deviation justified when orders are unlawful, needlessly risk lives, or no longer fit; report to the commander as soon as possible. [S, study aids only] [example](https://armyadp.com/publications/adp-6-0/mission-command-principles), [2012 ADP 6-0](https://webarchive.library.unt.edu/web/20130213211329/http:/armypubs.army.mil/doctrine/DR_pubs/dr_a/pdf/adp6_0_new.pdf) (listed, text not read)
- Completed staff work (attributed to Col. Archer J. Lerch, 1942): study the problem and present one complete proposed action so the chief need only approve or disapprove; work out details without piecemeal questions to the chief (consult other staff freely); advise what to do rather than ask; final test: would you sign it and stake your reputation on it. [P-sum of a reproduction] [govleaders](https://govleaders.org/completed-staff-work.htm). Authorship is disputed. [S] [Wikipedia](https://en.wikipedia.org/wiki/Completed_staff_work)

### Inferences
- Act without asking when: within intent, reversible or within accepted risk, and covered by resources already granted. Refer up when: the purpose or end state itself would change, a CCIR is triggered, or the risk exceeds what was accepted. The "reversible" criterion is my addition, not doctrine read here.

### Gaps
- The current ADP 6-0 (2019) could not be read (connection failures); its exact wording on initiative and reporting is unverified.

## 8. Red teaming, after-action review, debrief evidence

### Takeaway
UK doctrine has moved from separate red teams to everyday red-team habits. Debriefs have the strongest quantitative support of anything in these notes.

### Cited Findings
[UK MOD Red Teaming Handbook, 3rd ed., June 2021](https://www.professionalwargaming.co.uk/20210625-Red_Teaming_Handbook.pdf) (unofficial host; [official listing](https://www.gov.uk/government/publications/a-guide-to-red-teaming)) [P]
- Focuses on a "red team mindset" rather than formal red teams.
- "Everyone speaks once before someone speaks twice, seniors speak last."
- Issue redefinition: rephrase; ask why/how; broaden; narrow; reverse the question.
- Structured self-critique headings: sources of uncertainty (puzzle or mystery); evidence (diagnostic, robust, anomalous); information gaps; critical assumptions; alternative hypotheses. "Only as good as the honesty with which it is conducted."
- Devil's advocacy: after the plan exists, argue it will fail and why; better someone not involved; rotate; do not make it lip service, which can instil false confidence.
- Pre-mortem: (1) assume spectacular failure; (2) define failure; (3) name 2-6 immediate causes; (4) trace each causal chain backwards; (5) stop at an action or decision point in the plan (root cause); (6) repeat; (7) decide mitigations.
- Its "what if": map possible losses and gains from the problem, branch into risks.
- Anti-groupthink: leaders stay out of some sessions; rotating devil's advocate or external one; outside experts.
- Red cell to adopt the adversary's perspective and counter mirroring.

**Debriefs / AAR**
- Tannenbaum and Cerasoli (2013): 46 samples, N = 2,136; debriefs improved effectiveness about 25% over control (d = .67); similar for teams and individuals, simulated and real; facilitation, structure, alignment appeared to help. [A, via search] [PubMed](https://pubmed.ncbi.nlm.nih.gov/23516804/)
- Keiser and Arthur (2020/2021), AAR meta-analysis: 61 studies, 107 effects (915 teams, 3,499 individuals), d = 0.79; alignment and objective review media helped consistently. [S] [related 2023 article](https://link.springer.com/article/10.1007/s10869-023-09912-9) (not directly comparable with the 2013 figure)

### Inferences
- A short structured debrief against objective outcomes (resolved forecasts) is worth building in; these studies are of human learning, so transfer to software agents is untested.

### Gaps
- US Army red team handbook (TRADOC/UFMCS) not read. US AAR procedure (the four-question format) not read from an official source.

## 9. Post-mortems of intelligence failures: process lessons

### Takeaway
Iraq WMD inquiries blame assumptions hardening into facts, judgments layered on judgments with uncertainty dropped, weak challenge and alternatives, poor source validation, and summaries that looked better supported than they were.

### Cited Findings
- WMD Commission (2005): premises "stopped being working hypotheses and became more or less unrebuttable conclusions"; inferences presented as if resting on intelligence that was weak; doubts about a key source not passed to policymakers; daily briefs more alarmist than the estimate, with repetition creating an impression of many reports where sources were very few. [P-sum, overview portion only] [report](https://govinfo.library.unt.edu/wmd/report/report.html)
- Also reported: analysts did not make clear how much rested on assumptions, did not use red-teaming enough, failed to consider the alternative that there were no programs. [S] [report mirror](https://georgewbush-whitehouse.archives.gov/wmd/report.html)
- Senate Intelligence Committee (2004): "layering" is building an assessment mainly on previous judgments without substantial new reporting, without carrying forward their uncertainties; legitimate only if cumulative uncertainty is conveyed. Most key judgments were overstated or unsupported; "collective presumption". [S] [conclusions](https://www.globalsecurity.org/intell/library/congress/2004_rpt/iraq-wmd_intell_09jul2004_conclusions.htm)
- Over-reliance on a single ambiguous source (commission quote). [P] [CIA Primer p.11](https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf)
- Mirror imaging: assuming the other actor thinks like us. [P] [Primer p.31](https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf), [UK handbook 11.5](https://www.professionalwargaming.co.uk/20210625-Red_Teaming_Handbook.pdf)

### Inferences
- Checks to automate: every derived judgment carries its parents' probabilities and assumptions; repeated reports are traced to unique origins; summaries cannot be more certain than the body; old judgments are re-opened when new information or a time limit arrives.

### Gaps
- Butler Review and the 9/11 Commission analytic chapters not read; no primary post-mortem specifically on mirror imaging (e.g. the 1998 India test review) found.
- Hindsight bias in post-mortems themselves was not researched.
