# How strategy, intelligence, forecasting, decision and evidence software encodes method

Researched 2026-12-23. How each claim was read is tagged:
- **[PDF]** the paper itself, read page by page.
- **[PAGE]** primary page fetched through a tool that returns a model-written summary of it; check wording and numbers before quoting.
- **[SNIP]** search-result summary or snippet only (abstract or secondary). Weakest; verify before relying.
- **[VENDOR]** the maker's own claim.

Not opened because the site refused (HTTP 403), not worked around: metaculus.com help, FAQ and question-writing pages; the Sage page of the SWARM paper; the arXiv/JDM accountability page on sas.upenn.edu. PubMed returned a cookie wall.

## 1. Forecasting platforms: question specification, aggregation, scoring

### Takeaway
The forced structure is a question that a stranger can resolve: criteria, resolution source, time window, fine print, fallback, and an "annul" outcome. The accuracy gains with real experimental support come from the people and process around that structure (short probability training, teaming, grouping the best, algorithmic aggregation), measured with proper scores.

### Cited Findings
- Metaculus guidance: resolution criteria should leave little room for discretion; prefer numbers regularly published by a reliable public source; move heavy detail into "fine print" [SNIP] — [Metaculus question writing](https://www.metaculus.com/question-writing/)
- Without fallback criteria, a question whose cited source disappears may resolve ambiguous; mid-course clarifications that change criteria usually signal a flawed question [SNIP, community posts] — [EA Forum: specification problems](https://forum.effectivealtruism.org/posts/2WyhfryGmETCjgyHc/types-of-specification-problems-in-forecasting), [LessWrong: resolving forecasts](https://www.lesswrong.com/posts/KrvXNGLxhkifQCch9/systematizing-epistemics-principles-for-resolving-forecasts)
- An automated question pipeline (2026 preprint) requires: unambiguously resolvable, discriminates skill, timely, non-extreme base rate; objective criteria a verifier can apply; a resolution window; a source that will exist by the date. Four verifiers gate each question (quality, ambiguity, resolvability, triviality), then deduplication [PAGE] — [arXiv 2601.22444](https://arxiv.org/html/2601.22444)
- Same paper: of 149 expert-rated questions 75.2% accepted, 16.8% rejected as trivial, 8.1% as ambiguous/flawed; on 100 human-checked automated resolutions, error rate 4.9% (95% CI 1.6–9.8), annulment rate 3.9% (CI 1.1–8.4); it cites Metaculus's historical annulment rate as about 8%. Failure modes: stated-intention questions within about 3 months almost always resolve no; "no evidence means no event" fails for obscure matters; automated resolvers struggle with dynamic pages, databases, long PDFs [PAGE] — [arXiv 2601.22444](https://arxiv.org/html/2601.22444)
- Conditional pairs link a binary parent to a child; forecasters give P(child | parent yes) and P(child | parent no); only the branch that occurs is scored [SNIP] — [Metaculus announcement (repost)](https://forum.effectivealtruism.org/posts/qELZknyx8eBg7HskH/metaculus-introduces-new-conditional-pair-forecast-questions)
- RAND Forecasting Initiative (formerly INFER) decomposes a strategic issue into drivers, sub-drivers, then forecast questions, combining scenario planning with probability forecasts, and reports directional movement of the parent issue [SNIP, operator's own description] — [RFI: issue decomposition](https://randforecastinginitiative.org/rfi-blog/question-issue-decomposition)
- Metaculus scoring: Baseline score = log score against a uniform "chance" baseline; Peer score = own log score minus the average of others' (sums to zero per question); both time-averaged over the question's life [SNIP, official page] — [Scores FAQ](https://www.metaculus.com/help/scores-faq/)
- Community prediction is a recency-weighted median of user forecasts [SNIP] — [Metaculus FAQ](https://www.metaculus.com/faq)
- Good Judgment Project: probability training, teaming and "tracking" (top performers grouped) each improved calibration and resolution over 199 geopolitical questions; algorithmic aggregation added accuracy [SNIP of abstract; no effect sizes seen] — [Mellers et al. 2014, Psychological Science](https://www.psychologicalscience.org/journals/psychological-science/0956797614524255/)
- Training, 4 yearly randomised tournaments (trained vs control n: Y1 119 probability + 113 scenario vs 152; Y2 205 vs 194; Y3 97 vs 116; Y4 131 vs 102): a brief debiasing module improved Brier scores 6–11% (Y1 ~10–11%, Y2 ~12%, Y3 ~6% p=.021, Y4 ~7% p=.028). Comparison classes/base rates was the principle most tied to accuracy; the political-reasoning principles were not; explanations tagged "post-mortem" went with worse scores (authors: post-mortems follow bad forecasts, so not causal) [PAGE, first ~half of article] — [Chang et al. 2016, JDM](https://www.cambridge.org/core/product/123EB18425391D05FA6581FDBB3F309F/core-reader)
- Accountability: a 10-month tournament with over 1,000 randomly assigned forecasters; accountable beat non-accountable, outcome accountability more than process accountability, gap widening over time [SNIP] — [Chang et al. 2017, JDM](https://www.sas.upenn.edu/~baron/journal/17/17630/jdm17630.html)
- Markets vs prediction polls (randomised tournament): market prices beat the simple mean of polls; team polls beat markets once aggregated with temporal decay, performance weighting and recalibration [SNIP of abstract] — [Atanasov et al. 2017](https://www.cambridge.org/core/product/B78F61BC84B1C48F809E6D408903E66D), [Penn summary](https://penntoday.upenn.edu/news/penn-scientists-show-prediction-polls-can-outdo-prediction-markets)
- Polymarket: each market carries preset rules, a resolution source and end date; anyone may propose an outcome and dispute it; disputes are voted by UMA token holders; 2025 change limited proposers to a whitelist [SNIP] — [Polymarket docs](https://docs.polymarket.com/concepts/resolution), [The Block](https://www.theblock.co/post/366507/polymarket-uma-oracle-update). Conflict-of-interest criticism of the voting is reported by [Finance Magnates](https://financemagnates.com/fintech/polymarkets-arbitration-model-faces-conflict-of-interest-questions) [SNIP, not verified]

### Inferences
- Borrow: resolution rule + source + date + fallback + annul state; a base rate / comparison class field; a conditional form for "if we do X" vs "if not"; scoring against resolved outcomes. These are the best-supported structures in this whole file.
- Training effects (6–11%) come from human forecasters; transfer to automated analysts is untested here.
- Aggregating several independent estimates is cheap and well supported (see also section 2); it only helps as far as errors are not shared, which is a real limit for copies of one model.

### Gaps
- Good Judgment Open's own question and clarification rules: not found.
- No controlled evaluation of RFI/INFER decomposition (does decomposing improve accuracy or usefulness?).
- How Metaculus treats conditional pairs when the parent is annulled, and the exact recency-weighting formula: not found.
- Mellers 2014 effect sizes not read.

## 2. Intelligence analysis tools (ACH, link analysis, lineage, CREATE)

### Takeaway
The ACH matrix, the most software-encoded technique, has not improved accuracy in the controlled tests found, and can lower consistency. Recalibrating and averaging judgments did far more; team platforms (SWARM) improved rated reasoning quality, not verified accuracy.

### Cited Findings
- ACH steps a tool encodes: exhaustive mutually exclusive hypotheses; evidence list; matrix rating each item consistent/inconsistent/NA per hypothesis with assumptions; diagnosticity, credibility, relevance; drop non-diagnostic items; rank by least inconsistency; sensitivity to key evidence; report; indicators for future observation [PDF] — [Dhami, Belton & Mandel 2019](https://strathprints.strath.ac.uk/69049/1/Dhami_etal_ACP_2019_The_analysis_of_competing_hypotheses_in_intelligence.pdf)
- RCT, 50 UK intelligence analysts (25/25), one hypothesis task with known probabilities, half-day training [PDF] — same source:
  - Correct most-likely hypothesis: ACH 9/25 (36%) vs control 8/24 (33%), p=.845. Fully correct ranking: 1/25 vs 2/16.
  - Tied ranks: 80% ACH vs 19% control, p<.001.
  - Consistent use of own evidence-scoring rule: 4% ACH vs 44% of control rule-users, p=.003. Final conclusion matched own prior judgments: 64% vs 100%, p=.007.
  - Base rates used: 12% ACH vs 52% control, p=.002 (ACH gives no place for them).
  - Helped: more listed all 12 evidence items (92% vs 68%, p=.034); attended to diagnosticity (80% vs 32%, p=.001); did sensitivity analysis (60% vs 4%, p<.001).
  - Indicators offered were as often confirming as disconfirming (22 vs 19, 27 neutral). Most did not follow ACH's integration step (only 20% relied solely on inconsistent evidence).
  - Authors' limit: tidy artificial task.
- Same 50 analysts, probability judgments: ACH failed to improve accuracy (mean absolute error .26 vs .21, d=0.43, p=.14, favouring control). Forcing probabilities to sum to 1 ("coherentising") cut error .23 to .15 (d=0.96); averaging all 50 gave .09 (61% lower than raw); a group of three already gave much of it; weighting by coherence did not beat equal weights; random data showed similar error reduction, so much of the gain is variance reduction [PAGE] — [Mandel, Karvetski & Dhami 2018](https://www.cambridge.org/core/journals/judgment-and-decision-making/article/boosting-intelligence-analysts-judgment-accuracy-what-works-what-fails/1530E9DAE8F42B2E8FC2B5FE374DB50F)
- Follow-up with correlated evidence: ACH and a related technique did not improve accuracy, ACH reduced coherence, statistical aggregation gave large gains [SNIP] — [Karvetski & Mandel](https://www.semanticscholar.org/paper/Improving-Probability-Judgment-in-Intelligence-From-Karvetski-Mandel/7fc9a809c7466fe287373e6c0dcb4a866104edb2)
- Contrary/partial positives: ACH reduced confirmation bias only in participants without analysis experience (Lehner et al. 2008, n=24, as described in the Dhami PDF) [PDF, secondary]; a 20-student study found ACH plus argumentation prompts gave more explicit assumptions and repeatable reasoning than plain ACH (accuracy effect unclear) [PDF, secondary] — [Dhami et al.](https://strathprints.strath.ac.uk/69049/1/Dhami_etal_ACP_2019_The_analysis_of_competing_hypotheses_in_intelligence.pdf)
- Content coding of 138 reports from simulated intelligence experiments: some techniques predicted conformity with analytic standards; neither any technique nor the number used reliably predicted accuracy (authors suspect low power) [SNIP] — [SWARM-linked write-up, OSF](https://osf.io/64apg/) (URL of the exact write-up uncertain; verify)
- IARPA CREATE (ended Feb 2020) built crowdsourced structured-reasoning platforms [SNIP] — [IARPA CREATE](https://www.iarpa.gov/index.php/research-programs/create). SWARM (Univ. Melbourne) is a document-like workspace where a team drafts competing analyses and rates them, Delphi-inspired [SNIP] — [Imperial SWARM page](https://www.imperial.ac.uk/security-institute/our-work/research/data-processing-and-algorithms/swarm/)
- SWARM result: analysts in teams on the platform vs their normal methods, rated reasoning quality d=1.37 (repeated measures, 95% CI 0.56–2.23, very wide); public teams vs analyst teams d=0.25 (CI −0.20 to 0.71, p=.27). Developer-authored [SNIP of abstract; N not seen] — [van Gelder et al. 2020](https://journals.sagepub.com/doi/10.1177/1555343420926287)
- Admiralty code (source reliability letter x information credibility number): 2 experiments, 74 analysts and 175 non-experts; the two ratings appear not to be assigned independently; consistency of users' ratings varied with how congruent the two were (abstract and a secondary summary disagree on the direction) [SNIP] — [Kelly, Budescu, Dhami & Mandel 2025, JDM, doi 10.1017/jdm.2025.10007](https://ideas.repec.org/a/cup/judgdm/v20y2025ip-_36.html)
- Palantir describes lineage as tracing data back to origin and through column-level transformations [VENDOR, SNIP] — [Palantir Trust in Data](https://www.palantir.com/assets/xrfr7uokpv1b/621jZEFhAkzeFjj6fndeW/f8e96ca8a08ee8afb50ad61ea3ff10a0/Trust_in_Data_Whitepaper__US_.pdf)

### Inferences
- Do not borrow ACH's scoring rule (count inconsistencies, ignore base rates). Worth keeping from it: the alternatives list, per-item diagnosticity, sensitivity to the few decisive items, indicators (force them to be disconfirming).
- A mechanical coherence check (probabilities over exclusive options sum to 1) plus averaging is the cheapest intelligence-analysis result to implement.
- One combined "source grade" is likely to blur source and content; if two grades are kept, assign them in separate passes. This is an inference; no study of separate passes was found.

### Gaps
- TRACE and other CREATE platforms' results, and the independent evaluator's report: not found.
- No evaluation of link-analysis software (i2 and similar) or of claim-to-source lineage on judgment accuracy.
- No accuracy-outcome trial of SATs other than ACH was retrieved.

## 3. Argument mapping software

### Takeaway
Argument mapping taught intensively over a semester improves critical-thinking test scores, mostly in uncontrolled pre/post studies by people close to the tools. Nothing found shows that a map improves a specific real decision.

### Cited Findings
- van Gelder's 2015 chapter (developer of Rationale): 26 pre/post one-semester studies, many unpublished; weighted effect ~0.7 SD; 15 high-intensity studies 0.85; compares with ~0.11 SD per semester from just attending college (Alvarez 2007) and 0.34 for critical-thinking instruction generally (Abrami 2008); estimated added value ~0.6. Calls the analysis "work in progress"; states no large randomised trial comparing AM with non-AM instruction had ever been done [PDF] — [van Gelder 2015](https://www.reasoninglab.com/wp-content/uploads/2013/10/TvG-Using-argument-mapping-to-improve-critical-thinking-skills-2015.pdf)
- Alvarez-Ortiz 2007 (master's thesis meta-analysis): courses with some argument mapping 0.68 SD (CI .51–.86); heavy practice 0.78 (CI .67–.89) [SNIP, secondary; thesis not read] — [Using computer-aided argument mapping (Davies)](https://philarchive.org/archive/DAVUCA-2v5)
- Dwyer, Hogan & Stewart 2012: 74 undergraduates, e-learning; AM group gained more than controls on overall critical thinking and argument analysis; no effect on motivation or need for cognition; random allocation not confirmed [SNIP] — [Galway repository](https://research.universityofgalway.ie/en/publications/an-evaluation-of-argument-mapping-as-a-method-of-enhancing-critic-6/)
- Same group: no significant post-test difference between argument mapping and hierarchical outlining, though AM beat control on evaluation and inductive reasoning [SNIP] — [Dwyer et al. chapter](https://research.universityofgalway.ie/en/publications/the-promotion-of-critical-thinking-skills-through-argument-mappin-6/)
- A 2025 scoping review of argument visualisation in higher education says many studies imply gains but the evidence needs consolidating [SNIP] — [Frontiers in Education](https://www.frontiersin.org/articles/10.3389/feduc.2025.1672105)

### Inferences
- The evidence is about training people, not about producing a map as an output. For automated analysts, "claim, reasons, objections, unstated premises" may help auditing, but that is untested.
- The outlining comparison suggests explicit hierarchy may carry much of the benefit; boxes and arrows may add little.

### Gaps
- No controlled study of Kialo or Argdown outcomes found; no post-2020 meta-analysis found. Dwyer 2015 reflective-judgment RCT (n=81) outcome not seen.

## 4. Decision analysis, MCDA, scenario, premortem, decision-intelligence tools

### Takeaway
These tools force the user to name decisions, uncertainties with ranges, values and weights; tornado and value-of-information show what could change the choice. No independent evidence was found that using such software improves decision outcomes.

### Cited Findings
- Influence diagrams record uncertainties and their links to value and decisions; tornado diagrams vary one uncertainty over its range and rank the swing in expected value, used to pick where to get more information [SNIP, patent text and third-party guide] — [patent 7401059](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7401059), [tornado guide](https://metricgate.com/docs/decision-tree-sensitivity/)
- Expected value of perfect information = value with the uncertainty resolved before deciding minus value without; an upper bound on what information is worth paying for [SNIP] — [SAS DTREE documentation](https://support.sas.com/documentation/cdl/en/orpmug/63353/HTML/default/orpmug_dtree_sect005.htm)
- MCDA, negative result (non-randomised case study, Dutch infrastructure tenders): did not reliably produce consistent criteria judgments and could give an illusion of rigour [SNIP] — [Construction Management and Economics](https://www.tandfonline.com/doi/full/10.1080/01446193.2019.1577559). A registered study of MCDA's effect on decision quality exists with no results seen — [NCT03498365](https://clinicaltrials.gov/study/NCT03498365)
- Premortem (Veinott, Klein et al. 2010): reduced confidence in a plan more than baseline and pros/cons; secondary write-ups' figures conflict; measures confidence and reasons generated, not decision quality or plan success [SNIP] — [ISCRAM paper](https://idl.iscram.org/files/veinott/2010/1049_Veinott_etal2010.pdf)
- A separate study found no difference in plan confidence between group and individual premortems [SNIP] — [SJDM poster](https://sjdm.org/presentations/2020-Poster-Elizabeth-premortem-confidence-brainstorming.pdf)
- Cloverpop: records what was decided, rationale, data sources, who decided, expected and actual results [VENDOR, SNIP] — [features](https://cloverpop.com/cloverpop-decision-making-product-features), [system of record](https://www.cloverpop.com/resources/product-update-system-of-record-for-decisions)

### Inferences
- A tornado/value-of-information step is a principled stopping rule and a rule for when to ask the decision maker a question: ask only if the answer could flip the recommendation. This rests on decision theory, not on field trials.
- A premortem lowers confidence; that helps only if the team was overconfident. Pair it with scoring so its effect can be checked.

### Gaps
- No evidence retrieved on scenario-planning tools' effect on judgment.
- No official TreeAge/PrecisionTree manual pages read.
- No study that decision journals or decision-record products improve calibration or results (only vendor and how-to claims).
- Reference-class forecasting and structured "mediating assessments" evidence not retrieved (only the base-rate finding in section 1).

## 5. Engineering and management decision records

### Takeaway
Recurring fields are context/problem, options considered, decision, rationale/drivers, consequences, status. Evidence covers how templates are read and filled in, not whether they improve decisions.

### Cited Findings
- Controlled experiment (EASE 2026) with undergraduates after expert screening of 5 ADR templates: the minimal Nygard template beat the fuller MADR on overall score; MADR suits structural detail. Participant count not shown on the abstract page [PAGE, abstract] — [arXiv 2604.27333](https://arxiv.org/abs/2604.27333)
- Mining ~550 projects / ~4,300 ADRs: "Considered Options" was the most problematic section although required; decision drivers often misplaced or thin; consequences frequent but weak [SNIP] — [arXiv 2609.07375](https://arxiv.org/html/2609.07375v1)
- GitHub mining study: about half of repositories with ADRs had more than one contributor writing them; one project dropped MADR as too verbose [SNIP] — [IEEE 10155430](https://ieeexplore.ieee.org/document/10155430/)
- Amazon narrative memo / PR-FAQ: working-backwards press release plus customer and internal FAQs, prose memo read silently at the start of a meeting; support is insider testimony, no independent study found; sources disagree on length [SNIP] — [About Amazon](https://aboutamazon.com/news/workplace/an-insider-look-at-amazons-culture-and-processes), [Commoncog](https://commoncog.com/working-backwards/)

### Inferences
- "Alternatives considered" is the field people skimp; if a system wants it, it must be checked, not merely offered.
- Shorter templates may be understood better than complete ones.

### Gaps
- Nothing empirical on RFC processes, RAID logs or assumption registers; their field lists were not sourced. No outcome evidence for any record type.

## 6. Investment/strategy research tooling and consulting assistants

### Takeaway
These tools mainly do retrieval over a curated corpus with snippet-level citations, drafting, and expert finding. Stated quality figures are vendor claims.

### Cited Findings
- AlphaSense claims 98% of citations are correct against source and advises users to check sources before consequential use [VENDOR, SNIP] — [security page](https://www.alpha-sense.com/security/generative-ai-security/). A third-party tear sheet notes no public model card or evaluation method [SNIP] — [Yardstick](https://yardstickresearch.app/tear-sheet/alphasense/)
- Answers are grounded in the platform's own content, cite the exact snippet, and say when nothing relevant is found [SNIP, secondary] — [review](https://financeaicareers.com/alphasense)
- McKinsey's Lilli searches 100,000+ documents and interview transcripts, recommends internal experts, used for proposals and slides and as a sounding board; the firm says no off-the-shelf model gave the needed specialisation and early intent routing misread users [VENDOR, SNIP] — [McKinsey blog](https://www.mckinsey.com/about-us/new-at-mckinsey-blog/meet-lilli-our-generative-ai-tool), [engineering account](https://ceros.mckinsey.com/building-lilli-at-the-speed-of-change-desktop)

### Inferences
- Citation correctness is not claim correctness or decision quality; measure them separately. "Nothing found" must be an allowed answer.

### Gaps
- No independent accuracy evaluation of these products; nothing retrieved on thesis-tracking or pre-registered investment theses (evidence or field lists), expert-network workflows, or other firms' assistants.

## 7. Evidence synthesis standards (GRADE, PRISMA, risk of bias, living reviews)

### Takeaway
GRADE is the most explicit reusable structure: a start level by study design, named reasons to move down or up, four certainty levels. It helps raters agree more than gut feel in one study, but reliability is moderate and risk-of-bias tools can be poor without calibration.

### Cited Findings
- GRADE levels: high, moderate, low, very low. Randomised evidence starts high, non-randomised low (all start high with ROBINS-I). Down (1 or 2 levels each): risk of bias, inconsistency, indirectness, imprecision, publication bias. Up: large effect (RR >2 or <0.5; very large >5 or <0.2), dose-response, plausible confounding against the effect [PAGE] — [Cochrane Handbook ch. 14](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14)
- Mustafa et al. 2013: single-rater reliability with GRADE .66 (methods students) and .72 (GRADE working group) vs about .31 and .27 for a global rating without it; consensus pairs did not improve it [SNIP of conference/published abstract] — [abstract](https://abstracts.cochrane.org/2012-auckland/grading-recommendations-assessment-development-and-evaluation-reliability-study), [RTI record](https://www.rti.org/publication/the-grade-approach-is-reproducible-in-assessing-the-quality-of-evidence-of-quantitative-evidence-syntheses)
- Contrary: an earlier version had "fair" agreement (kappa .40); others conclude two experienced raters in duplicate are needed [SNIP, secondary] — [Systematic Reviews 3:82](https://systematicreviewsjournal.biomedcentral.com/track/pdf/10.1186/2046-4053-3-82)
- RoB 2: Minozzi et al. 2020 (4 raters, 70 outcomes from 70 RCTs) found low inter-rater reliability; demanding even for experts; calibration needed. Kappa value not verified [SNIP] — [J Clin Epidemiol record](https://www.researchgate.net/publication/342273603_The_revised_Cochrane_risk-of-bias_tool_for_randomised_trials_RoB_2_showed_low_inter-rater_reliability_and_challenges_in_its_application). Another analysis reports moderate agreement (Gwet AC2 .59, CI .51–.68) and argues kappa understates it [SNIP] — [JCE](https://www.jclinepi.com/article/S0895-4356(21)00283-3/fulltext)
- 2026: less experienced raters agreed more with each other than experienced ones on several RoB 2 domains; agreement is not correctness [SNIP] — [BMC/Springer](https://link.springer.com/article/10.1186/s12874-026-03007-8)
- PRISMA 2020 gives flow diagrams (records identified, screened, excluded with reasons, included), including for updates; its authors say it is a reporting checklist, not a quality rating; use is associated with more complete reporting (observational) [SNIP] — [PRISMA 2020](https://pubmed.ncbi.nlm.nih.gov/33789819/)

### Inferences
- Borrow GRADE's shape (start level, named downgrade/upgrade reasons, four levels) as an auditable confidence rating. Its thresholds are clinical; "large effect" and "study design" need redefining for strategy questions.
- Keep certainty of evidence separate from the probability of the answer.
- Two model raters agreeing is weak evidence of correctness if they share training.

### Gaps
- Living-review methods (update triggers, review cadence) not retrieved. No evidence that PRISMA or GRADE use improves downstream decisions.

## 8. Cross-cutting: recurring structures, and where structure made no difference

### Takeaway
Recurring: precise question, alternatives, evidence with grades, confidence, assumptions, indicators/review, record of outcome. Best support goes to resolvable questions with scored outcomes, base rates, aggregation and coherence checks; filled-in matrices and templates often show no accuracy gain.

### Cited Findings
| Structure | Where it appears | Evidence found |
|---|---|---|
| Resolution rule, source, window, annul | forecasting platforms | Enables scoring; 2026 preprint measures ambiguity/annulment — [arXiv](https://arxiv.org/html/2601.22444) |
| Outcome record and scoring | forecasting; decision-record vendors | Outcome accountability helped in a tournament — [Chang 2017](https://www.sas.upenn.edu/~baron/journal/17/17630/jdm17630.html) |
| Base rate / comparison class | forecaster training | Strongest principle tied to accuracy — [Chang 2016](https://www.cambridge.org/core/product/123EB18425391D05FA6581FDBB3F309F/core-reader) |
| Aggregation, coherence check | platforms; analytic research | Large gains — [Mandel 2018](https://www.cambridge.org/core/journals/judgment-and-decision-making/article/boosting-intelligence-analysts-judgment-accuracy-what-works-what-fails/1530E9DAE8F42B2E8FC2B5FE374DB50F) |
| Alternatives x evidence matrix | ACH tools | No accuracy gain; less consistency — [Dhami 2019](https://strathprints.strath.ac.uk/69049/1/Dhami_etal_ACP_2019_The_analysis_of_competing_hypotheses_in_intelligence.pdf) |
| Number of techniques applied | SAT reports | Did not predict accuracy — [OSF](https://osf.io/64apg/) (SNIP) |
| Weighted criteria | MCDA | Inconsistent judgments, illusion of rigour in one case study — [CME](https://www.tandfonline.com/doi/full/10.1080/01446193.2019.1577559) |
| Coherence-weighted averaging | research method | No better than equal weights — [Mandel 2018](https://www.cambridge.org/core/journals/judgment-and-decision-making/article/boosting-intelligence-analysts-judgment-accuracy-what-works-what-fails/1530E9DAE8F42B2E8FC2B5FE374DB50F) |
| Consensus pairs on grades | GRADE | No reliability gain in one study — [abstract](https://abstracts.cochrane.org/2012-auckland/grading-recommendations-assessment-development-and-evaluation-reliability-study) |
| Argument map vs outline | education | No significant difference in one study — [Dwyer](https://research.universityofgalway.ie/en/publications/the-promotion-of-critical-thinking-skills-through-argument-mappin-6/) |
| Richer record template | ADRs | Simpler template scored higher — [arXiv](https://arxiv.org/abs/2604.27333) |
| Source-reliability x credibility grades | Admiralty code | Not used independently — [Kelly 2025](https://ideas.repec.org/a/cup/judgdm/v20y2025ip-_36.html) |

### Inferences
- Candidate minimum record: question + resolution rule + date; base rate; alternatives; the few evidence items that would change the answer, each with a grade and source link; probability (checked for coherence) and, separately, evidence certainty; disconfirming indicators; review date; resolved outcome and score.
- Add a structure only if code or a scorer checks it. A completed form is not evidence of better judgment (ACH participants often did not follow the steps).
- Because no tool here has outcome evidence in a one-decision-maker, any-field setting, the system should score its own resolved answers, which is the only way to learn which structures help.

### Gaps
- No study compares record structures head to head on decision outcomes.
- Essentially all evidence is about human users; none retrieved tests these structures on automated analysts.
- Coverage limits: many items are [SNIP]; the Metaculus documentation, CREATE/TRACE evaluations, investment thesis tools, RAID/assumption registers, living reviews and scenario tools remain thin or unread.
