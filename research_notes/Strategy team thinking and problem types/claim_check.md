# Claim check: 15 research claims against their primary texts (2026-12-24)

Marks: [P] primary text read; [P~] primary page read through a condensing tool; [A] abstract only; [S] secondary. PMC pages showed a browser check, so PMC papers were read through NCBI's public text-mining service; the links go to the ordinary pages. "For agents" lines are my inference: most of these studies tested people.

## Overview

| # | Claim | Verdict |
|---|---|---|
| 1 | Candidate list before information | Holds with limits |
| 2 | Checklist with/without the truth; DDX-BRO | Holds |
| 3 | Concrete first, then abstract | Could not check beyond abstract |
| 4 | Simulated interaction 60-62% | Holds with limits; no independent replication found |
| 5 | Nutt: one option against several | **Overstated and wrongly attributed**; discovery part holds as a correlation |
| 6 | Hidden profiles, eight times | Holds with limits (abstract only) |
| 7 | Authentic dissent beats devil's advocate | Holds with limits; later work is mixed |
| 8 | Trendslop | Direction plausible; size and method could not be checked |
| 9 | Kenyan AI adviser | Holds with limits; **the gain for better firms is not significant** |
| 10 | Grant panels | Holds with limits (four panels) |
| 11 | Non-standard errors 53.5 / 8.5 | **Superseded**: the published paper reports other numbers |
| 12 | Financial against non-financial growth | Holds with limits (no error rates seen) |
| 13 | Tanzania, theory plus evidence | Direction holds; effect size could not be checked |
| 14 | Planning and uncertainty | **Falls**: the main table shows the opposite |
| 15 | Asking what is missing | **The open question fails for language models**; itemised checks help |

## 1. Kostopoulou et al. 2015: holds with limits
- **Read:** [published paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC4276007/) [P]; [Greek replication, 2015](https://doi.org/10.1093/fampra/cmv012) [A]; [simulation with actors, 2017](https://doi.org/10.3399/bjgp16X688417) [A].
- **Design:** randomised, 297 GPs, nine computer cases, three arms.
- **Numbers:** accuracy 0.63 control, 0.69 early list, 0.65 late list. Early against control OR 1.31 [1.03, 1.66]; late against control 1.10 [0.88, 1.37]. Number needed to treat 17 [9, 146].
- **Limits:**
  - The list (9 to 22 diagnoses, mean 17) **always contained the correct diagnosis**.
  - It came from a medical program and two GPs vetted it; the participants did not invent it.
  - The paper reports no direct test of early against late. The intervals overlap, so "early works, late does not" is not shown.
- **Replication:** Greece, 150 physicians, OR 1.67 [1.21, 2.31]; pooled 1.40 [1.13, 1.67]. With actors, 34 GPs, 1.41 [1.13, 1.77]. All from the same lead author.
- **For agents:** supports a candidate list from an *outside source* before research. It does not support a list the same model makes up.

## 2. Kämmer et al. 2021 and DDX-BRO 2025: holds
- **Read:** [Kämmer](https://pmc.ncbi.nlm.nih.gov/articles/PMC9290564/) [P]; [DDX-BRO](https://arbor.bfh.ch/bitstreams/f1cd7d61-d624-475b-bbbf-42d4f2504bf8/download) [P].
- **Kämmer:** randomised, 90 fourth-year students, six cases.
  - Accuracy: truth on the list 0.75 [0.66, 0.84]; truth missing 0.43 [0.32, 0.53]; no list 0.49 [0.42, 0.56]; only a prompt to think of alternatives 0.53 [0.46, 0.60].
  - Only the first differs reliably from no list (+0.23 [0.11, 0.34]). **The harm from an incomplete list is not significant** (-0.03 [-0.15, 0.09]).
  - Lists raised confidence even when the truth was absent (68 against 59 points).
- **DDX-BRO:** cluster-randomised crossover, four Swiss emergency departments, 1,204 patients. Quality risk 18% against 18%, OR 0.96 [0.71, 1.30].
  - Diagnosis discrepancy 7% against 9%, OR 0.73 [0.47, 1.13]: not significant, but a benefit is not excluded.
  - The outcome is a proxy; the study was not designed to detect diagnostic error itself.
- **For agents:** a list is worth its coverage. The bare instruction "consider alternatives" did nothing measurable here. Keep an "other / not listed" entry, and never raise confidence because a list was used.

## 3. Park, Baer & Nickerson 2025: could not check beyond the abstract
- **Read:** [abstract](https://doi.org/10.1287/orsc.2024.19134) [A]. The publisher refused access; no open copy found.
- **Design:** two experiments and one correlational study with working people, managers and executives. A search extract describes Study 1 as a 2 x 2 design (concrete or abstract, at framing and at formulation) [S]. I have **no sample sizes, effect sizes or preregistration**.
- **Tension:** two of the same authors earlier found that *abstract* thinking strengthens the effect of the motive to understand on fuller formulation ([Baer and Park paper](https://doi.org/10.1287/stsc.2022.0155) [A]). There "comprehensive" meant the *number* of relevant causes named, not whether they were right.
- **For agents:** "list the concrete symptoms before naming causes" is cheap and sensible. It is a design choice, not a proven method.

## 4. Green 2005; Green & Armstrong 2011: holds with limits
- **Read:** [Green, 2004 working paper](https://webdoc.sub.gwdg.de/ebook/serien/e/monash_univ/wp18-04.pdf) [P]; [Green & Armstrong, author copy](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/12/Role-Thinking_7.pdf) [P].
- **Green:** eight real conflicts. Simulated interaction 62% (105 forecasts), game theorists 31%, students' unaided judgement 32%, chance 28%.
- **Green & Armstrong:** nine conflicts. Role thinking: experts 31% (101 forecasts from 27 people), novices 33% (107 from 103). Simulated interaction 60%.
- **Limits:**
  - The real sample is eight or nine conflicts, not 105 forecasts; accuracy ranged from 29% to 90%.
  - The 60% came from earlier studies, not a new randomised arm, and compares *groups* with *individuals*.
  - "Experts" were game theorists in one paper, naval postgraduates in the other.
  - Outcomes were multiple choice, and the author judged which option matched. His raters agreed only modestly (kappa 0.25).
- **Independent replication:** none found. All positive results come from Green, Armstrong or both.
- **For agents:** the gain came from separate parties who knew *only their own role* and interacted for 30 to 60 minutes. One agent "taking the other side's view" is the version that failed.

## 5. Nutt: overstated and wrongly attributed
- **Read:** abstracts of [1993](https://doi.org/10.1287/mnsc.39.9.1071), [1998](https://doi.org/10.1287/orsc.9.2.195) and [2008](https://doi.org/10.1111/j.1467-6486.2007.00756.x) [A]; [university release on his 2002 book](https://news.osu.edu/half-of-business-decisions-fail-because-of-managements-blunders-new-study-finds/) [S]. The [1999 article](https://www.cebma.org/assets/Uploads/Nutt-1999-gecomprimeerd.pdf) did not load; I have only search extracts of it [S].
- **Where the claim comes from:** "52% against 32% failed" is the Heath brothers' account of Nutt's **1993** study of 168 decisions [S]. It is in none of the abstracts read.
- **What the 1999 article says, by extract [S]:** success rose from **56% to 70%** when several options were developed; fewer than 20% of decisions did so. So 44% against 30% failed, not "over half".
- **Limits:** observational. Success largely means the decision was still *in use* after about two years, not that it was right. Top officials chose the cases.
- **Discovery against idea imposition:** the 2008 abstract (202 decisions) supports it across urgency, importance, resources and decision type. Still a correlation; I have no effect size.
- **For agents:** two or more real options is good practice. Do not print a failure rate next to it.

## 6. Lu, Yuan & McLeod 2012: holds with limits
- **Read:** [abstract](https://doi.org/10.1177/1088868311417243) [A]. Full text closed.
- **Design:** meta-analysis, 65 studies, 101 effects, 3,189 groups.
- **Numbers:** groups with hidden profiles were "eight times less likely" to find the solution **than groups in which everyone had all the information**. Covering more of the unshared information was related to better decisions.
- **Limits:** whether "eight times" is a ratio of odds or of probabilities I could not check; if odds, it overstates the gap in plain percentages. The comparison is not with individuals. The tasks are built so that shared facts mislead.
- **For agents:** this concerns facts *split* between members. If all seats see one shared file, it does not apply. If seats research separately, pool unique facts before anyone states a preference.

## 7. Nemeth et al. 2001: holds with limits
- **Read:** [abstract](https://doi.org/10.1002/ejsp.58) [A]. Authentic minority beat all three forms of devil's advocate on quantity and quality of solutions. No n or effect size obtained.
- **Later work, no exact replication found:**
  - [Schulz-Hardt et al. 2002](https://www.psych.uni-goettingen.de/de/ecosop/publikationen/publications-folder/stefan-schulz-hardt-et-al-2002b) [A]: 201 employees and managers. Real disagreement reduced one-sided information search more than a devil's advocate did.
  - [Greitemeyer et al. 2009](https://doi.org/10.1002/ejsp.578) [A]: escalation in a losing course fell in mixed groups that **also** used a devil's advocate. This does not fit "authentic only".
  - [A 2026 review](https://doi.org/10.1111/spc3.70188), by search extract [S]: Nemeth's group found no difference in *decision quality* between the two, and the relative benefit remains unresolved.
- **For agents:** the best human evidence is for real prior disagreement, not a role. An agent has no conviction, so "authentic" can only mean separate, independently formed views. On models, [one evaluation of five debate methods](https://arxiv.org/abs/2502.08788) [A] found that debate often fails to beat simple single-agent baselines, and that mixing different models helped.

## 8. "Trendslop" (Romasanta, Thomas & Levina, HBR, March 2026): could not check size or method
- **Read:** [NYU Stern page](https://www.stern.nyu.edu/experience-stern/faculty-research/research-highlights/researchers-asked-llms-strategic-advice-they-got-trendslop-return) (authors' summary) [P]: "thousands of simulations", nearly uniform trendy choices. The [HBR article](https://hbr.org/2026/03/researchers-asked-llms-for-strategic-advice-they-got-trendslop-in-return) is behind a paywall. No preprint, data or peer-reviewed version found.
- **What was tested, from secondary accounts [S]:** seven models; seven two-way choices (differentiation or commoditisation, augmentation or automation, long or short term, and four more); company context and wording were varied.
- **Numbers [S], not to be quoted:** differentiation 96%, augmentation 93%; added context moved the share by about 11%, sometimes in the other direction; reversing the order of options about 19%. The number of runs is given as "thousands", 15,000 or 30,000.
- **Limits:** a forced choice between two labels is not a full advisory process. No correct answer per case is described, so it may show a *preference*, not an error rate.
- **Independent support:** [Ross & Lo 2026](https://arxiv.org/abs/2604.23837) [P~], a preprint: 1,000 synthetic clients, four models of one family. Investment advice followed mostly stated risk tolerance, less so in newer models.
- **For agents:** test it directly. Swap the order of options, and change one decisive fact to see whether the answer moves.

## 9. Otis et al., Kenya: holds with limits
- **Read:** [Management Science version, 2026](https://escholarship.org/uc/item/0fb001r8) [P].
- **Design:** randomised, 640 small businesses, GPT-4 assistant, mid-2023, self-reported revenue and profit.
- **Numbers (standard deviations):** average 0.05 [-0.05, 0.14]. Below-median firms **-0.08 [-0.13, -0.03]**. Above-median firms **0.16 [-0.01, 0.34], p = 0.07**. Difference 0.23 [0.06, 0.41].
- **So:** the harm to weaker firms and the gap between groups are supported. "Better firms gain" is only suggestive, and the authors say it could be sampling variability. The average is not shown to differ from zero; that is not "no effect".
- **Mechanism:** both groups asked similar things and got similar advice. Weaker firms more often took up generic steps such as discounts and advertising.
- **For agents:** the risk is in what the user picks. Say which advice does *not* fit this user, and why.

## 10. Pier et al. 2017 / 2018: holds with limits
- **Read:** [2017 paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC5407376) [P]; [2018 paper](https://doi.org/10.1073/pnas.1714379115) [A].
- **Design:** four constructed panels of experienced reviewers, the same 25 applications.
- **Numbers (Krippendorff's alpha):** inside panels 0.090 before, 0.553 after discussion. Between panels 0.231 before, 0.095 after, -0.052 for the final panel scores. Spread between panels rose from 0.71 to 1.31 points on **12 applications, p = 0.051**.
- **Limits:** four panels; the authors call it exploratory. No true quality score exists, so this is lost *reliability*, not lost accuracy.
- **Correction:** the 2018 paper is about individual ratings (43 reviewers, no agreement). It does not test discussion, so cite 2017 only.
- **For agents:** agreement after a meeting is not evidence of being right. Record votes before discussion; test with a second, separate panel.

## 11. Menkveld et al. 2024: the numbers are superseded
- **Read:** [Journal of Finance version](https://pure.uva.nl/ws/files/257514529/The_Journal_of_Finance_-_2024_-_MENKVELD_-_Nonstandard_Errors.pdf) [P]; [2021 working paper](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2021/non-standard-errors.pdf) [P].
- **Old version:** standard deviation fell 53.5% in the *winsorised* sample (extremes pulled in, not removed) and 8.5% in the raw one.
- **Published version:** the main result is a fall in **interquartile range of 47.2%** and in interdecile range of 68.2%. The old figures appear only in an appendix. The change from first to last stage is significant; the split by stage mostly is not.
- **Limits:** 164 teams, but no group without feedback. Teams also saw the five best papers, so they may simply have moved towards them. Convergence is not accuracy.
- **For agents:** showing seats the "best" answers will make them agree. That does not prove review improved them.

## 12. Brazel, Jones & Zimbelman 2009: holds with limits
- **Read:** [abstract](https://doi.org/10.1111/j.1475-679X.2009.00349.x) [A]; [university release](https://news.ncsu.edu/2009/11/wmsbrazelnfm) [S].
- **Design:** 110 fraud firms (1994-2002) and 110 non-fraud firms for employees; 50 and 50 for other measures.
- **Numbers:** revenue growth exceeded employee growth by about 20 points in fraud firms and about 4 in the others.
- **Limits:** half the sample was fraud, while fraud is rare in real life. I saw no false-alarm rate or out-of-sample test. A [2012 article](https://publications.aaahq.org/cia/article/6/1/C28/7140/Using-Nonfinancial-Measures-to-Improve-Fraud-Risk) is a summary by the same group, not a replication [S]. Outsourcing or price rises can open the same gap honestly (my point).
- **For agents:** a trigger for a question, never a verdict.

## 13. Agarwal et al. 2025, Tanzania: direction holds, size unchecked
- **Read:** [abstract](https://doi.org/10.1287/orsc.2023.17590) [A]; [trial registry](https://www.socialscienceregistry.org/trials/7560) [P].
- **Design:** 151 agribusiness entrepreneurs (76 evidence only, 75 theory plus evidence) [S]. Revenue is a registered primary outcome.
- **Result:** "higher economic performance"; **no effect size or interval obtained**. The authors present the mechanism (more coordinated changes) as a *conjecture*.
- **Limits:** one modest trial, run by authors who developed the method. A [second paper on 151 Tanzanian entrepreneurs](https://doi.org/10.1002/smj.70117) [A] finds that the theory arm also gained more *self-belief*, a rival explanation.
- **For agents:** "state the causal theory and its weakest assumption before collecting evidence" is reasonable. Quote no size.

## 14. Hamann et al. 2023: the claim falls
- **Read:** [published version, open repository](https://nbn-resolving.org/urn:nbn:de:bsz:14-qucosa2-895336) [P].
- **Design:** meta-analysis, 183 samples, 30,246 organisations; correlations.
- **Numbers:** overall r = 0.198 [0.171, 0.225]. **High uncertainty r = 0.112 [0.023, 0.200]; low uncertainty r = 0.207 [0.130, 0.284].** The text says this is "contrary to theoretical reasoning", and the conclusion speaks of a *negative* effect of uncertainty.
- **Where the claim comes from:** the abstract states the reverse. That rests on one of two regressions (47 samples): the term is -0.060 (p = 0.47) alone and +0.571 (p = 0.016) only once interactions with the measurement method are added.
- **The authors' reading:** under high uncertainty, *having* a plan helps; *more sophisticated* planning adds nothing.
- **For agents:** if anything, a reason for a short plan with review points when uncertainty is high, not for heavier planning.

## 15. Omission checks: the open question fails, itemised checks help
I could not identify a "Wiens/PSI" trial.

**People**
- [Chauvin et al. 2019](https://doi.org/10.1186/s12916-019-1436-0) [A]: 119 trial reports. Junior reviewers with a trained, itemised tool found 86% [82, 89] of incompletely reported items; usual peer review found 20% [16, 24]. The cost was more false alarms: specificity 61% against 77%. Not randomised; the tool's items matched the scoring.
- [Two randomised trials, 2023](https://doi.org/10.1001/jamanetworkopen.2023.17651) [A]: a mere *reminder* of ten items did not improve published papers (+2.7 points [-2.6, 8.0]; +0.5 [-5.2, 6.3]). Reviewers did [ask for more](https://doi.org/10.1016/j.jclinepi.2025.111818) [A] (21.1% against 13.1% of items), but the effect was diluted before publication.

**Language models**
- [Fox et al. 2026](https://arxiv.org/abs/2608.31016) [P~], a preprint: 500 note pairs with one planted error. Eight judge designs separated added or changed content well (0.79 to 0.94), but **omissions barely above chance (0.50 to 0.63)**. Rewording, voting and automatic prompt tuning did not make it usable.
  - What helped: list the facts from the *source*, without seeing the note, then check each one as present or absent. Detection was still low: 24.6% of notes at 2.7% false alarms, or 36.9% at 6.2% in a single call.
- [Farrag 2026](https://arxiv.org/abs/2611.32668) [A], a preprint: a fresh reviewer found 94.8% of omitted decisions when given the original conversation, and 62.4% with the document alone.
- [Chen et al. 2026](https://arxiv.org/abs/2608.01000) [A], a preprint: models found planted extras 6 to 7 times more often than planted omissions.

**For agents:** do not add a step that asks "what is missing?". Build the list of what should be there from the user's question and the evidence, *before* seeing the answer, then check item by item. A blind reviewer needs the question and the agreed decisions.

## Do NOT use these as reasons
1. "Planning matters more under uncertainty" (14): the main table shows the opposite.
2. "One-option decisions fail over half the time, two or more under a third" (5), attributed to Nutt 1998, 1999 or 2008.
3. "Peer feedback cuts disagreement by 53.5%" (11): old version, no control group, and agreement is not accuracy.
4. "AI advice makes good firms better" (9): not significant.
5. "A list without the truth makes people worse" (2): not significant; it does not help, and raises confidence.
6. "Naming candidates *yourself* first raises accuracy" (1): the lists were supplied and always held the truth.
7. "Taking the other side's perspective" as support for a one-agent role view (4): that is the condition that failed.
8. Any percentage from the trendslop study (8), or any effect size for Tanzania (13) or Park (3).
9. "Ask what is missing" as a stand-alone check (15).
10. Pier 2018 as evidence about discussion (10).

## Not checked
- Full texts of Park, Nutt, Lu, Nemeth, Schulz-Hardt, Greitemeyer, Brazel, Agarwal and the trendslop article: paywalls, refusals, bot checks or dead connections. One page, a library database entry on the trendslop article, was blocked by the session's permission check and not retried.
- "None found" means one or two searches per claim, not proof of absence.
- Corrections and retractions: Crossref listed none for the Park, Nutt, Nemeth, Greitemeyer, Menkveld, Agarwal and Brazel papers. The others were not checked for this.
- The 2026 preprints on language models are not known to be peer reviewed, and I read only parts of Fox and of Ross & Lo.
