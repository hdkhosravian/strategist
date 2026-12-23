# Decision analysis and planning under deep uncertainty: what information is worth getting, how to act on assumptions, how to survive being wrong

Researched 2026-12-23. Every finding carries a read level:
- **[P]** I read the primary text (or the authors' own document) myself.
- **[P-f]** Primary page, read through the fetch tool's summariser, not verbatim by me.
- **[A]** Abstract or abstract-level snippet only.
- **[S]** Secondary: a citing work, blog, catalogue entry or search-result summary.

## 1. Decision quality (six elements, chain, dialogue decision process)

### Takeaway
The framework is precise and easy to turn into instructions, and it has a usable stopping rule (stop improving a link when further effort is not worth its cost). I found no independent study showing that applying it improves results; the support is from its own authors and vendor.

### Cited Findings
- [P] Six requirements: (1) appropriate frame = purpose, scope (in and out), perspective (what is taken as given, how to approach, with whom); (2) creative alternatives; (3) relevant and reliable information, including uncertainty stated as outcomes with probabilities; (4) clear values and trade-offs; (5) sound reasoning (decision trees, sensitivity analysis, tornado charts); (6) commitment to action, with implementers involved. — [Spetzler, Winter, Meyer, "Closing the Decision Quality Gap", 2016](https://sdg.com/wp-content/uploads/2024/03/Closing-the-Decision-Quality-Gap_gn3.pdf)
- [P] Chain rule: decision quality "can be no better than the weakest of these requirements". 100 percent on a link means "we've satisfied ourselves that the benefits of further effort are not worth the extra time or expense". A good decision is judged at the time it is made, not by its outcome. — [same](https://sdg.com/wp-content/uploads/2024/03/Closing-the-Decision-Quality-Gap_gn3.pdf)
- [P] Relevant information is "anything we know, would like to know, or should know that is material to selecting from among our alternatives". — [same](https://sdg.com/wp-content/uploads/2024/03/Closing-the-Decision-Quality-Gap_gn3.pdf)
- [P] Tests for alternatives: creative, significantly different, representative of the range, reasonable contenders (no decoys), compelling, feasible, manageable in number (three are generally better than two, four likely better than three; twenty is not better than four). — [same](https://sdg.com/wp-content/uploads/2024/03/Closing-the-Decision-Quality-Gap_gn3.pdf)
- [P] Dialogue Decision Process: a dialogue between a decision board and a project team in staged meetings (frame confirmed, then alternatives, then evaluation, then decision), meant to replace the "advocacy/approval" pattern where a champion sells one proposal. Illustration (unnamed oil-sands company, anecdote): the board required a full set of alternatives; the winner was a more modest one the team had not favoured. — [same](https://sdg.com/wp-content/uploads/2024/03/Closing-the-Decision-Quality-Gap_gn3.pdf)
- [A] The dialogue runs through six steps and is "focused on alternatives and implementation and founded in decision analysis". — [INFORMS Interfaces, A Dialogue Process for Choosing Value-Creating Strategies](https://pubsonline.informs.org/doi/abs/10.1287/inte.29.6.16)
- [P] Unsupported claims in the authors' text: "in some cases one-half to three-quarters of the potential value of a decision is left on the table"; "fifty years of research has documented the failure of organizations to follow" DQ principles. No study is cited in the document for either. — [same manifesto](https://sdg.com/wp-content/uploads/2024/03/Closing-the-Decision-Quality-Gap_gn3.pdf)
- [S] Company practice is documented mainly by the vendor: SDG case pages for Chevron and Syncrude. — [SDG Chevron](https://sdg.com/?p=11637), [SDG Syncrude](https://sdg.com/case-study/syncrude-transforms-strategic-planning-and-its-culture-using-dialogue-decision-process)
- [S] Survey of 78 oil and gas staff: about 90% thought decision analysis/DQ should be used for major project decisions; only about 50% thought it was. — [APPEA Journal, AJ17106](https://www.publish.csiro.au/ep/AJ17106)
- [S] An upstream oil and gas thesis reports an association (correlational, sample not seen) between use of decision analysis in investment appraisal and good organisational performance. — [Macmillan](https://oilit.com/papers/macmillan.doc)
- [S] A survey of 494 oil and gas professionals (Bickel and Bratvold) found that better uncertainty quantification did not necessarily translate into better decisions. — surfaced via [search result](https://www.researchgate.net/publication/254527141_Decision-Making_in_the_Oil_and_Gas_Industry--From_Blissful_Ignorance_to_Uncertainty-Induced_Confusion)

### Inferences
- The six links work as a review checklist scored per link, with the team's effort going to the weakest link rather than to the most interesting one.
- The "replace advocacy with comparison of alternatives" point maps directly onto a multi-analyst system: analysts should not each argue for one option.
- The number of alternatives (three or four distinct ones) is the authors' judgement, not a tested result.

### Gaps
- No controlled or longitudinal study of DQ or the dialogue process with outcomes was found. The book itself (Wiley 2016) was not read.

## 2. Value of information and testing/treatment thresholds

### Takeaway
The one rule with a firm logical basis: information is worth getting only if some possible answer would change the choice, and then only if its expected gain exceeds its cost. Medicine turns this into probability bands (act / test / do not act) that can be written as instructions.

### Cited Findings
- [S] Expected value of perfect information (EVPI) = expected value of deciding with perfect information minus expected value of the current decision. It is never negative (information can be ignored), so it is a ceiling on what any study, survey or question is worth; sample information (EVSI) is below EVPI. Net value subtracts acquisition cost. — [Wikipedia EVPI](https://en.wikipedia.org/wiki/Expected_value_of_perfect_information); [Dartmouth course notes](https://cushman.host.dartmouth.edu/courses/engs41/Value-of-info.pdf)
- [S] Partial EVPI (per uncertain variable) ranks which unknowns drive decision uncertainty and bounds the value of studying each. — [review of EVSI/EVPPI methods, arXiv 1507.02513](https://arxiv.org/html/1507.02513); [healthcare VOI review 2014](https://www.tandfonline.com/doi/full/10.3111/13696998.2014.907170)
- [S] "Value of clairvoyance" (Howard) = value of perfect information; risk-neutral form: value with clairvoyance minus value now. — [Wikipedia VOI](https://www.wikipedia.org/wiki/Value_of_information); [arXiv 1911.06263](https://arxiv.org/pdf/1911.06263)
- [S] Tornado diagram: vary one input at a time over its range, hold others fixed, order bars by swing. It is one-way sensitivity, not value of information. — [SAGE Encyclopedia of Medical Decision Making](https://sk.sagepub.com/ency/edvol/embed/medical/chpt/tornado-diagram)
- [A] Felli and Hazen's "javelin diagram" augments a tornado with, per parameter, the probability the decision changes and the information value. — [Decision Analysis 1(2), 2004](https://pubsonline.informs.org/doi/fpi/10.1287/deca.1030.0006)
- [A] Pauker and Kassirer (NEJM 1980; 302:1109-1117) derive two probability thresholds: below the "testing" threshold withhold treatment; above the "test-treatment" threshold treat without testing; in between, test. They argue the bedside use needs only a clinical probability estimate. — [PubMed record 7366635](https://pubmed.ncbi.nlm.nih.gov/7366635/) (page itself blocked; text from search snippet)
- [P-f] Treatment threshold: p* x B = (1 - p*) x R, so p* = R / (B + R), where B = benefit of treating a true case and R = harm of treating a non-case. Testing is indicated only if a result could move the probability across the treatment threshold; the testing threshold depends on the test's characteristics. Worked example: R = 1%, B = 3%, threshold 25%. — [Merck Manual, Clinical Decision-Making Strategies](https://www.merckmanuals.com/professional/special-subjects/clinical-decision-making/clinical-decision-making-strategies)
- [S] Descriptive evidence: a physician survey found treatment choices move with the benefit/harm ratio in the direction the model predicts; other work reports physicians sometimes use higher thresholds than expected-utility analysis would (tuberculosis example: model about 5%, many physicians want about 50% certainty). Sample sizes not seen. — [BMC Med Inform Decis Mak 2014, 14:47](https://bmcmedinformdecismak.biomedcentral.com/articles/10.1186/1472-6947-14-47) (page not retrieved); [Harvard DASH paper](https://dash.harvard.edu/server/api/core/bitstreams/7312037e-6307-6bd4-e053-0100007fdf3b/content)
- [A] The original threshold model does not explicitly include the decision maker's values and preferences. — [J Eval Clin Pract, jep.12486](https://onlinelibrary.wiley.com/doi/10.1111/jep.12486)

### Inferences (procedure the designer can use; my synthesis, not a tested protocol)
1. Name the current best choice and the runner-up.
2. For each unknown, give a plausible low and high value. Re-run the comparison at both. If the choice is the same at both, do not ask and do not research; record it as an assumption.
3. For unknowns that flip the choice, estimate the switching value, the probability of being on the other side of it, and the loss if wrong. Expected regret = probability x loss. This is an upper bound on the value of knowing.
4. Obtain it only if that bound exceeds the cost (time, delay, the decision maker's attention), discounted because any real source is imperfect.
5. One-at-a-time sweeps miss interactions; test the two or three largest swings jointly before declaring the choice stable.
- "Ask the decision maker" is a test with a cost, so it should pass the same threshold. Values and preferences are the unknowns that research cannot supply, so they are the natural candidates for asking.

### Gaps
- No 2020-2026 study testing tornado/VOI screening as a practical stopping rule in strategy work. No primary text of Howard or Pauker-Kassirer was read.

## 3. Value-focused thinking and structured choice

### Takeaway
There is experimental support that prompting with objectives yields more and better alternatives, and that unaided people miss more than half of the good alternatives. The structured trade-off method (PrOACT, even swaps) is procedural doctrine; I found no outcome evidence for it.

### Cited Findings
- [A] Siebert and Keeney, Operations Research 63(5):1144-1158 (2015): study 1: decision makers identified less than half of their alternatives, and overlooked ones were on average as good as those identified; four further studies: using objectives increased number and quality of alternatives "with high significance". Sample sizes and effect sizes not seen. — [INFORMS](https://pubsonline.informs.org/doi/fpi/10.1287/opre.2015.1411); [RePEc](https://ideas.repec.org/a/inm/oropre/v63y2015i5p1144-1158.html)
- [S] An employee-sample comparison found more alternatives and more contextual variety with value-focused than alternative-focused thinking. — [SELUTR](https://philarchive.org/archive/SELUTR)
- [S] PrOACT: Problem, Objectives, Alternatives, Consequences, Trade-offs, plus Uncertainty, Risk tolerance, Linked decisions. — [summary of Smart Choices](https://admiredleadership.com/wp-content/uploads/2024/10/10-6-2024_BOOKsummary_SmartChoices.pdf)
- [S] Even swaps (HBR 76(2):137-150, 1998): build the consequences table; drop dominated options; where objectives differ, adjust one objective's value in one option and compensate with an equal-value change in another until that objective is identical across options and can be removed; repeat. The authors say it does not remove judgement. — [HBR Guide reprint](https://www.oreilly.com/library/view/hbr-guide-to/9781633698161/Text/21_11_Even_Swaps__A_Rational_Method.html); [Duke record](https://scholars.duke.edu/publication/780184)

### Inferences
- An instruction that follows from this: list objectives first; then generate alternatives objective by objective; then merge. Do this before evaluating anything.
- When the decision maker's trade-off weights are unknown, a team can still remove dominated options and then report which weighting would make each survivor win; only the weighting that flips the choice needs to be asked.

### Gaps
- Primary texts of Keeney (1992) and Hammond, Keeney, Raiffa (1999) not read. No 2020-2026 replication of Siebert and Keeney found.

## 4. Assumption-based planning (Dewar, RAND)

### Takeaway
The most directly usable method for working without the information: write the assumptions, keep those that are both load-bearing and vulnerable, and attach a signpost, a shaping action and a hedging action to each. Its evidence is the developer's case experience only.

### Cited Findings
- [P] Five steps: (1) identify the assumptions in an existing plan; (2) identify which are load-bearing and vulnerable to plausible events; (3) set signposts; (4) define shaping actions; (5) define hedging actions from scenarios in which the assumption is broken. It is a "post-planning" tool. — [Dewar 2002, ch. 1 excerpt](https://assets.cambridge.org/97805218/06534/excerpt/9780521806534_excerpt.pdf)
- [P] Definitions: load-bearing = success of the plan rests heavily on it; vulnerable = could be overturned by future events. Signposts = "events or thresholds that, if detected, signify that a vulnerable assumption is broken or dangerously weak and that management or planning action is called for". Shaping actions help the assumption come true; hedging actions prepare for its failure, found by imagining the scenario in which it collapses and asking what can be done now. — [same](https://assets.cambridge.org/97805218/06534/excerpt/9780521806534_excerpt.pdf)
- [P] Finding hidden assumptions: hand the list to a fresh reader saying "these are all the load-bearing assumptions we could think of"; also check assumptions introduced by the plan itself (not only by the environment analysis), and old ones that have gone implicit. — [same](https://assets.cambridge.org/97805218/06534/excerpt/9780521806534_excerpt.pdf)
- [P] Evidence: the author states prevented surprises are hard to measure directly; a typical application finds "at least one or two" implicit load-bearing, vulnerable assumptions; applications include all US military services and firms up to Fortune 100, often proprietary. He says it adds little in stable environments and cannot identify all ways a plan fails. — [same](https://assets.cambridge.org/97805218/06534/excerpt/9780521806534_excerpt.pdf)
- [S] Doctrine analogue: a planning assumption is valid only if logical, realistic and necessary for planning to continue; staffs keep trying to confirm or deny it; gaps needed for a key decision can be promoted to a commander's critical information requirement, and that list is kept short. — [JP 5-0](https://jfsc.ndu.edu/Portals/72/Documents/JC2IOS/DOPC/JP%205_0%20Joint%20Planning.pdf); [NATO AJP-5](https://www.coemed.org/files/stanags/01_AJP/AJP-5_EDA_V2_E_2526.pdf); [NWP 5-01](https://usnwc.edu/college-of-naval-command-and-staff/_documents/NWP5_01_Navy_Planning_Erratum-1_Apr25.pdf)

### Inferences
- The doctrine's three-part validity test plus the critical-information-requirement promotion is a ready template: assume by default, label, keep working, and escalate only items that are both decision-critical and unresolvable by the team.
- "Vulnerable within the plan's time horizon" needs a stated horizon, so every assumption record should carry one.

### Gaps
- Chapters on how to elicit and winnow assumptions (ch. 3 onward) not read. No controlled test of ABP found, 2020-2026 or earlier.

## 5. Deep uncertainty: robust decision making, scenario discovery, adaptive pathways, tipping points; robust versus optimal

### Takeaway
Both methods invert the question from "what will happen?" to "under what conditions does this option fail, and how likely or how soon is that?" Robustness is preferred when models, probabilities or values are unknown or contested; with well-characterised uncertainty, ordinary expected-value analysis is appropriate. I found no empirical head-to-head showing robust choices yield better realised outcomes.

### Cited Findings
- [P-f] RDM applies when parties do not know or cannot agree on the model linking actions to consequences, the input probability distributions, or the value of outcomes. Steps (iterative): decision framing with XLRM (X uncertainties, L levers, R relationships, M measures); run strategies across many futures without weighting them; vulnerability analysis (e.g. PRIM) to find the conditions under which each fails; trade-off analysis; new futures and strategies. — [RAND RDM tool page](https://www.rand.org/pubs/tools/TL320/tool/robust-decision-making.html)
- [S] When uncertainty is well characterised, expected-utility "predict-then-act" is often most appropriate; with few options there is little room to build robustness. — [Wikipedia, Robust decision-making](https://en.wikipedia.org/wiki/Robust_decision-making)
- [S] Robustness measures: regret = best achievable outcome in a future minus this strategy's outcome; robust satisficing trades some optimal performance for less sensitivity to assumptions, and differs from minimax regret by not fixating on the worst case. — [Tough enough? Robust satisficing](https://philarchive.org/archive/MOGTER-2)
- [S] Critique: info-gap's reliance on arbitrary increments to build its uncertainty model weakens it. — [comparison paper](https://researcharchive.lincoln.ac.nz/server/api/core/bitstreams/b5224e96-b28d-45d8-86fa-a3534b8a0e38/content)
- [P] DAPP, seven steps: (1) frame, objectives, outcome indicators and targets (a definition of success), uncertainties; (2) find adaptation tipping points (ATPs) of current policy: the conditions under which it stops meeting targets, and when scenarios say that happens; (3) identify actions and their ATPs, screen out ineffective ones; (4) build a pathways map (metro-map) and a scorecard, showing lock-ins and no-regret actions; (5) choose initial actions, long-term options, preparatory actions that keep options open, and a monitoring plan with signposts and trigger values; (6) implement; (7) monitor, then act, correct or reassess. Steps 1-5 are often first done qualitatively with expert judgement. — [Haasnoot, Warren, Kwakkel 2019, ch. 4](https://research-portal.uu.nl/ws/files/237168501/978-3-030-05252-2_4.pdf)
- [P] Signals must be timely (enough lead time to prepare and activate before the ATP) and reliable (no missed signals or false alarms). The policy target itself is often a poor trigger because it reflects rare extremes; an earlier, less noisy indicator may be better. — [same](https://research-portal.uu.nl/ws/files/237168501/978-3-030-05252-2_4.pdf)
- [P] Useful when: action lead time is short relative to the rate of change, staged decisions and flexibility exist, the decision's life is shorter than the planning horizon, path dependency matters, and trends can be signalled. — [same](https://research-portal.uu.nl/ws/files/237168501/978-3-030-05252-2_4.pdf)
- [P] Stated limits: value still has to be demonstrated to practitioners; most work is large, well-resourced national studies; signal design is "very much at a nascent stage"; economic evaluation is very sensitive to discount rate and ATP timing; stakeholders' conflicting views of robustness get little attention. — [same](https://research-portal.uu.nl/ws/files/237168501/978-3-030-05252-2_4.pdf)

### Inferences
- For a small analyst team without simulation models, the transferable core is: state the success threshold, ask for each option "what would have to be true for this to miss it?", then judge how plausible and how early that is, and name the observable that would reveal it.
- Robust is worth its premium when (a) the choice flips within the plausible range, (b) probabilities cannot be defended, and (c) the downside is large or irreversible. If none hold, take the expected-value best.

### Gaps
- Lempert's chapter and Lempert/Popper/Bankes (2003) not read (Springer redirected to a login cookie step, not followed). No 2020-2026 evaluation of DAPP or RDM effectiveness in use was found.

## 6. Scenario planning: procedure and evidence

### Takeaway
The procedure is well specified. Evidence says scenarios change judgments (often, and in the direction of each scenario's content) and push toward flexibility; they do not reliably reduce overconfidence, and links to firm performance are weak or unproven.

### Cited Findings
- [P-f] Schoemaker (1995) ten steps: scope and horizon; stakeholders; basic trends; key uncertainties; initial scenario themes (extreme worlds, or cross the two biggest uncertainties); consistency and plausibility check; learning scenarios; research needs; quantitative models; decision scenarios. Consistency tests: trends compatible within the horizon; outcome combinations plausible together; major stakeholders not placed in positions they would dislike and could change. Good scenarios are relevant, internally consistent, genuinely different, ideally stable. — [MIT SMR](https://sloanreview.mit.edu/article/scenario-planning-a-tool-for-strategic-thinking/)
- [A] Schoemaker 1993 (SMJ 14:193-213): two experiments on scenarios and subjective confidence ranges, two on coherence of beliefs. [S] Generating reasons for extreme outcomes could shrink ranges through incredulity; the benefit may come from using one bias (conjunction fallacy) against another (overconfidence). Numbers not seen. — [record](https://zendy.io/title/10.1002/smj.4250140304)
- [A/S] Meissner and Wulf 2013 (TFSC 80:801-814): experiment with 252 graduate management students; scenario method reduced framing bias and improved decision quality (self-reported, per Phadnis et al.) versus traditional strategic planning tools. — [RePEc](https://ideas.repec.org/a/eee/tefoso/v80y2013i4p801-814.html)
- [P] Phadnis, Caplice, Sheffi (practitioner account of their SMJ 2015 study): field workshops with US freight infrastructure experts, 10-15 per scenario, stratified random assignment to scenarios, pre-test 2-6 days before, post-tests after one and after multiple scenarios; no no-scenario control is described. More than half of judgments changed after one scenario, following its content. In one workshop, 343 before/after pairs: highest confidence in 158 before and 157 after; confidence changed in 161, with 51 moving down from the highest level and 50 up to it. In another workshop preference shifted significantly toward the most flexible funding approach. Authors: no evidence on continued practice or long-run efficacy; development is costly. — [MIT SMR, Summer 2016](https://sheffi.mit.edu/sites/sheffi.mit.edu/files/2017-05/How%20Scenario%20Planning%20Influences%20Strategic%20Decisions%20(1)_1.pdf)
- [A] The SMJ paper: confidence does not categorically rise or fall with multiple scenarios; after a single scenario the shift is moderated by prior confidence. SMJ 36:1401-1411. — [MIT copy](https://dspace.mit.edu/bitstream/handle/1721.1/96020/Scenario-effects.pdf?sequence=1&isAllowed=y)
- [S] Derbyshire 2023 (Futures and Foresight Science): the 2015 study did not replicate Schoemaker's finding, the conjunction fallacy may not be the mechanism, and a real causal effect should recur more often than not. — [ffo2.146](https://onlinelibrary.wiley.com/doi/10.1002/ffo2.146) (publisher returned 403; text from search summary)
- [A] 2023 review of reviews (Futures): research on effectiveness is scarce, with "conceptual confusion, methodological chaos"; evidence of impact exists at the level of specific techniques. — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0016328723000575)
- [A] A systematic review/critical interpretive synthesis (year not seen) found support for effects on thinking, judgement, decision making, learning and firm performance, with conflicting objective and subjective measures and some adverse or null areas. — [Strathclyde](https://pureportal.strath.ac.uk/en/publications/towards-a-theory-of-effective-scenario-planning-a-systematic-revi/)
- [S] Contradicting the previous point: another source concludes the evidence does not support a positive relation between scenario planning and firm performance. — [CBS accepted manuscript](https://research-api.cbs.dk/ws/files/57287300/bo_bernhard_nielsen_scenario_planning_as_organizational_intervention_acceptedversion.pdf)

### Inferences
- Because a single vivid scenario moves judgment toward its content, an analyst should never be given only one; and scenarios should be built for the specific decision.
- Do not use scenarios as the system's calibration tool. Use them to test options for failure and to value flexibility.

### Gaps
- Effect sizes for all three experimental studies not obtained. Shell's internal practice was not researched from a primary source.

## 7. Staged commitment, real options, kill criteria, escalation of commitment

### Takeaway
Escalation is large and well established. The remedies people recommend are weaker: opportunity-cost information can backfire for the responsible decision maker, and one 2020 experiment found a stopping rule did not help and near the limit coincided with more continuation.

### Cited Findings
- [P] Sleesman, Conlon, McNamara, Miles, AMJ 55:541-562 (2012): psychometric meta-analysis (Hunter-Schmidt), 917 articles screened, 166 independent samples; mostly cross-sectional lab studies. Corrected correlations with escalation (rho; k samples; n): — [full paper](https://www.gwern.net/doc/psychology/cognitive-bias/sunk-cost/2012-sleesman.pdf)
  - Increase: ego threat .473 (8; 391); time invested .432 (7; 1,664); preference for initial decision .393 (3; 447); proximity to completion .393 (14; 3,073); decision uncertainty .345 (5; 542); agency problems .308 (4; 1,079); group cohesiveness .307 (3; 138); positive performance trend .281 (9; 1,778); personal responsibility .258 (54; 8,625); sunk costs .243 (34; 5,524); confidence .219 (9; 2,833); expertise .209 (12; 2,593).
  - Decrease: anticipated regret -.434 (6; 668); opportunity-cost information -.380 (6; 692); information acquisition -.352 (4; 411); positive framing -.349 (8; 2,010); decision risk -.287 (9; 987).
  - Not significant: public evaluation .203 (10; 1,128); resistance from others -.176 (3; 360).
- [P] Moderators: sunk-cost effect .528 (k=5) when confounded with completion information, only .100 (k=28, CI -.036 to .236) otherwise. With opportunity-cost information present, the responsibility effect was larger (.334, k=22) than without (.221, k=30): for committed people, showing alternatives can backfire. Shared decision authority raised the responsibility effect (.490, k=4 vs .257, k=45). Whether the initial choice was chosen or merely assigned made no significant difference (.289 vs .238). — [same](https://www.gwern.net/doc/psychology/cognitive-bias/sunk-cost/2012-sleesman.pdf)
- [S] 2020 lab experiment (INMR): a stopping rule and/or a new decision maker may leave escalation intact; participants near a stopping threshold continued a failing product 72.6% versus 50.8% without one; non-responsible deciders stopped more readily when there was no rule. Sample size not seen. Earlier work it cites (Simonson and Staw 1992; Boulding et al. 1997) found stopping rules effective. — [Redalyc](https://www.redalyc.org/journal/5375/537568617002/html/) (fetch of this page timed out; numbers from search summary, so treat as [S]); [Emerald](https://emerald.com/insight/content/doi/10.1108/INMR-05-2020-0064/full/html)
- [A] Framing continuation as action and de-escalation as inaction produced more escalation: four experiments, mini meta-analysis d = 0.37, 95% CI [0.21, 0.53] (Feldman and Wong, Psychological Science 2018). — [SAGE](https://journals.sagepub.com/doi/10.1177/0956797617739368)

### Inferences
- Kill criteria should be written before commitment, as observable thresholds with a date, and judged by a party that did not recommend the action. A limit that reads as "still allowed until here" may act as a goal; phrase stages as "continue only if X is shown".
- Because commitment and preference drive escalation, a reviewing agent should not be the agent that produced the recommendation, and should ask "what else could these resources do?" early, before anyone is committed.

### Gaps
- No preregistered replication (2020-2026) of the Sleesman determinants and no field test of tripwires found. No empirical real-options source found; real options is not evidenced in these notes. Note DAPP ch. 4 [P] says standard real options analysis does not handle path dependency of decisions ([chapter](https://research-portal.uu.nl/ws/files/237168501/978-3-030-05252-2_4.pdf)).

## 8. Premortem and prospective hindsight

### Takeaway
Cheap and specific, with modest evidence: it lowers confidence and, in one team study, produced better-rated risks. No study found shows that it improves real outcomes. The widely quoted "30%" is a 1989 result about the number of reasons generated, not their correctness and not premortems.

### Cited Findings
- [P] A working protocol (software team, 6 members, about 1.5 h, two back-to-back runs): assume the system was built and failed catastrophically; 2 minutes silent individual reasons; round-robin one reason each with a show of hands, until exhausted; group into categories; 2 minutes individual fixes; round-robin fixes; mark which items are new. Case report, no control; yielded 17 failures/15 solutions and 13/18. Authors: no guarantee of completeness; complement, not substitute. — [Bettin et al., HFES 2022](https://par.nsf.gov/servlets/purl/10435109)
- [S] Mitchell, Russo and Pennington (1989): imagining an event as having certainly occurred increased the NUMBER of reasons generated by about 30%; reason quality was not assessed. Klein (HBR 85(9):18-19, 2007) restates this as improving the ability to correctly identify reasons, which misdescribes the original. — [Collins, premortem notes](https://corporate.jcx.au/premortem)
- [S] What mattered in 1989 was certainty, not temporal direction: future versus past framing had no effect on the number of explanations; treating the event as certain produced more. — [Veinott et al. 2010](https://idl.iscram.org/files/veinott/2010/1049_Veinott_etal2010.pdf) (PDF did not load; search snippet); [original record, JBDM 2:25-38](https://colab.ws/articles/10.1002%2Fbdm.3960020103)
- [S] Veinott, Klein, Wiggins 2010: 178 university students, five conditions, evaluating an H1N1 plan; premortem cut plan confidence more than the others, about twice as much as pros/cons or cons-only; after solutions were generated, confidence recovered most in the premortem group. Outcome measured: confidence, not accuracy or plan quality. Conference paper. — [Collins, premortem notes](https://corporate.jcx.au/premortem)
- [S] Gallop and Bischoff 2016: 101 program managers and engineers randomised to teams of 4-6, premortem versus brainstorming, one scenario, one 45-minute session, expert-scored; premortem teams produced more quality risks, quality plan changes and "black swan" risks. Effect sizes not seen. — [Collins, premortem notes](https://corporate.jcx.au/premortem); [abstract page](https://www.tandfonline.com/doi/abs/10.1080/19488289.2016.1240118) (403)
- [S] No evidence found that premortems improve real project outcomes; the academic literature is described as thin. — [Collins, premortem notes](https://corporate.jcx.au/premortem)

### Inferences
- The active ingredient is "state the failure as certain, then explain it". That is easy to instruct: "It is [date]; the plan failed. Write why." Each analyst writes independently before seeing others.
- Lower confidence is not the same as better calibration; do not let the premortem alone lower a forecast probability without evidence.

### Gaps
- Primary texts of Mitchell 1989, Klein 2007 and Veinott 2010 not read. No 2020-2026 controlled replication found (the 2021 Chen et al. replication concerns hindsight bias, not this: [JESP 96](https://mgto.org/wp-content/uploads/2021/07/Chen-et-al-hindsight-bias-replications-extensions-print.pdf)).

## 9. Reversible versus irreversible decisions

### Takeaway
Practice doctrine says reversible decisions get a light, fast, delegated process and irreversible ones get care. It is sensible and matches value-of-information logic, but I found no empirical test of it.

### Cited Findings
- [P-f] Bezos, 2016 letter: many decisions are reversible "two-way doors" suited to a light-weight process; "most decisions should probably be made with somewhere around 70% of the information you wish you had"; being able to correct course matters; "disagree and commit" instead of waiting for consensus; escalate true misalignment early. The 70% is a rule of thumb, not a measured optimum. — [2016 shareholder letter](https://www.aboutamazon.com/news/company-news/2016-letter-to-shareholders)
- [S] Jassy, 2024 letter: two-way doors can be walked back with few ramifications and decided quickly and locally; one-way doors are decided more methodically. — [2024 letter](https://aboutamazon.com/news/company-news/amazon-ceo-andy-jassy-2024-letter-to-shareholders)
- [S] Army doctrine notes decision effects are often irreversible so commanders anticipate consequences; Navy planning notes changing conditions often require revising decisions. No formal reversible/irreversible classification found. — [FM 5-0 (2010)](https://www.atu.edu/rotc/docs/8_fm5_0.pdf); [NWP 5-01](https://usnwc.edu/college-of-naval-command-and-staff/_documents/NWP5_01_Navy_Planning_Erratum-1_Apr25.pdf)

### Inferences (a combined gate for "analyse, assume, or ask"; my synthesis, untested)
1. Could any plausible answer change the choice? If no: assume, note it, proceed.
2. Is the action cheap to reverse and would an error show up in time? If yes: assume the most likely value, set a signpost, proceed.
3. Can the team find it out itself at acceptable cost? If yes: research.
4. Can the choice be restructured (stage, pilot, hedge, keep the option open) so that the answer is not needed yet? If yes: do that.
5. Only what is left (changes the choice, hard to reverse, only the decision maker knows it, usually a value or private fact) goes to the decision maker; meanwhile deliver a conditional answer ("if A then X, if B then Y") so work does not stop.

### Gaps
- No study measuring decision quality or speed under reversible/irreversible triage was found.

## 10. Planning fallacy and base rates for large projects and deals

### Takeaway
Base rates from similar past projects should anchor estimates, and for IT the tail matters far more than the average: the median project is on budget while a minority overrun by multiples. Reference class forecasting's accuracy evidence is thin and largely from proponents, and class choice is subjective.

### Cited Findings
- [P] Flyvbjerg, Budzier, Lee, Keil, Lunn, Bester, JMIS 39(3):607-639 (2022): 5,392 IT projects completed 2002-2014 (2,739 from 29 participating organisations, 2,653 from 104 US agencies), cost data for 4,677; actual/estimated cost mean 1.8, median 1.0, SD 8.5, max 280.4; overruns and underruns about equally frequent; power-law tail with alpha about 2.3 above 2.0x (variance undefined), fatter beyond 10x; power law fits better than lognormal (p < 0.001). — [paper](https://arxiv.org/pdf/2210.01573)
- [P] Limits: convenience/volunteer sample plus FOIA data; cancelled projects excluded (authors expect this makes reality worse). The text reports "26.5% of observations in the tail (495 observations)", which does not reconcile with 4,677 projects or the bootstrap mean tail of 791; do not quote the tail share without checking. — [same](https://arxiv.org/pdf/2210.01573)
- [S] A 2026 follow-up across 23 project types reports IT is uniquely fat-tailed (tail parameter below 1, implying infinite mean and variance). This differs from the 2022 estimate of about 2.3 (finite mean); unreconciled here. — [SAGE, PMJ 2026](https://journals.sagepub.com/doi/10.1177/87569728251340590)
- [S] Flyvbjerg and Gardner (2023) report mean cost overruns from 1% to 238% across 25 project types; a 2025 review says questions remain about reference class forecasting's validity, applicability and limitations. — [review](https://www.tandfonline.com/doi/full/10.1080/09537287.2025.2578708); [Cranfield copy](https://dspace.lib.cranfield.ac.uk/server/api/core/bitstreams/076d9c29-659d-4bfd-9b1b-e0019ea9ad20/content)
- [S] Servranckx, Vanhoucke, Aouam (2021), 52 projects: accuracy held within and between reference classes; narrowing the class makes results less reliable. — cited in [Cranfield review](https://dspace.lib.cranfield.ac.uk/server/api/core/bitstreams/076d9c29-659d-4bfd-9b1b-e0019ea9ad20/content)
- [S] Critics (Love and Ahiaga-Dagbui 2018) dispute optimism bias/strategic misrepresentation as the main explanation, pointing to scope change and complexity, and argue for median over mean; Flyvbjerg's team rejects this as misrepresentation. Both sides read only through the rebuttal. — [Five things you should know about cost overrun](https://ora.ox.ac.uk/objects/uuid:1995349e-a5c7-4d85-98f4-d0c00cce2d75/files/mc585fe9f557b210e51b0014842bbea6b)

### Inferences
- Instruction: name the reference class, state its size and source, report median and a high percentile (not only the mean), then adjust for case specifics with the reason written down; report two candidate classes when the choice of class is arguable.
- With fat tails, a percentage contingency is inadequate; pair the estimate with a stop rule or modular staging.

### Gaps
- Base rates for acquisitions and other deals were not researched here; only projects. Flyvbjerg and Gardner's book not read.

## 11. Overall evidence ranking for the designer (cross-cutting)

### Takeaway
Strongest evidence: escalation-of-commitment determinants (meta-analysis) and fat-tailed IT overruns (large sample). Moderate, mostly lab: objectives-prompted alternatives, premortem, scenario effects on judgment. Logical/normative but untested as practice: value of information and thresholds. Doctrine or developer experience only: DQ, assumption-based planning, RDM/DAPP outcomes, reversible/irreversible triage.

### Cited Findings
- Sources as cited in sections 1-10, for example [Sleesman 2012](https://www.gwern.net/doc/psychology/cognitive-bias/sunk-cost/2012-sleesman.pdf), [Flyvbjerg 2022](https://arxiv.org/pdf/2210.01573), [Dewar 2002](https://assets.cambridge.org/97805218/06534/excerpt/9780521806534_excerpt.pdf).

### Inferences
- "Keep working without asking" is best supported by combining section 2 (does it change the choice?), section 4 (record load-bearing assumptions with signposts), section 5 (show the failure conditions) and section 9 (reversibility). None of these combinations has been tested as a system, and all the behavioural evidence is from humans, not AI agents. The design should therefore be evaluated on its own cases.

### Gaps
- No study was found on any of these methods applied by teams of AI agents (outside this search's scope).
