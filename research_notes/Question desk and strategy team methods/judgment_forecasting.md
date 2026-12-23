# Human judgment and forecasting accuracy: procedures and measured effects

Access labels on each finding (notes compiled 2026-12-23):
- **[P]** read in the primary source (PDF pages or page text viewed directly).
- **[P-x]** primary page, but read through the fetch tool's automated extraction; re-check exact numbers before quoting. Long pages were often read only in part.
- **[A]** abstract only.
- **[S]** secondary: search-result summary, review, blog or third-party description. Treat numbers as unverified.

Brier score: lower is better. Scales differ between studies (0 to 2 in the Good Judgment Project, 0 to 1 elsewhere), so compare only within a study.

## Q1. What did training, teaming and tracking add, and what do the best forecasters do differently?

### Takeaway
In randomized GJP conditions, a short (about 45 to 60 minute) probability-training module improved Brier scores by roughly 6 to 12% a year, teaming helped about as much or more, and selecting top performers into elite teams helped far more (selection, not randomized). A 2025 reanalysis says the training and teaming effects on latent accuracy largely vanish after adjusting for which questions people chose and when they answered, so treat those two effects as contested.

### Cited Findings
**Design (Mellers et al. 2014)**
- Year 1: 3 training (none, scenario, probability) x 4 group (independent, crowd-belief, team, prediction market) random assignment; Year 2: 2 x 3 plus an elite-team arm of the top 60 (top 2%). 2,246 starters in Year 1, 1,648 in Year 2; 199 questions; training about 45 minutes. **[P]** — [Mellers et al. 2014](https://escholarship.org/content/qt4rg4n9vr/qt4rg4n9vr_noSplash_4ff67e56b3dac616e0163b75090705e6.pdf)
- Probability training taught: consider reference classes; average estimates from models, polls and expert panels; extrapolate over time for continuous variables; avoid overconfidence, confirmation bias and base-rate neglect. Scenario training taught: generate new futures, consider more possibilities, use decision trees, avoid overpredicting change and incoherent probabilities. **[P]** — same
- Team members (up to 25 in Year 1, 15 in Year 2) shared information, rationales and critiques, and were trained to keep high standards of evidence, explain forecasts, critique constructively. **[P]** — same
- Results: training F(2,1586)=14.29 (Y1), F(1,882)=19.12 (Y2); probability training beat scenario training (t=2.23, p=.026), scenario beat none (t=3.25). Group condition F=60.68 (Y1), 62.76 (Y2): teams beat crowd-belief (seeing the distribution of others' numbers), which beat independent individuals. Comments made correlated with accuracy, r=-.19 and -.22. **[P]** — same
- Table 1 (Brier, first week / middle / last week), Year 1 individuals: no training .44/.40/.31; probability .40/.36/.29. Year 1 teams: no training .42/.33/.22; probability .35/.30/.19. Year 2 individuals: none .46/.39/.26; probability .42/.36/.24. Year 2 teams: none .38/.32/.16; probability .40/.28/.16. Superforecasters .25/.19/.07. **[P]** — same
- Calibration was worst at 100% forecasts: those made in the first 20% of a question's life were right about 70% of the time, those in the last 20% about 90%. **[P]** — same
- One surprise question (a fatal maritime confrontation) scored worse for trained teams (1.44) than untrained individuals (1.31). **[P]** — same

**CHAMPS KNOW (Chang et al. 2016)**
- Brier improvement vs control by year: Y1 10% probability, 11% scenario (trained 119+113 vs 152); Y2 12% (205 vs 194); Y3 6% (97 vs 116); Y4 7% (131 vs 102). The abstract states 6 to 11%, which does not match the 12% for Y2. Training took under an hour. **[P-x]** — [Chang, Chen, Mellers, Tetlock 2016](https://www.cambridge.org/core/product/123EB18425391D05FA6581FDBB3F309F/core-reader)
- In about 13,300 forecast explanations, tagging "C" (comparison classes, base rates) was the principle most associated with accuracy; the probabilistic principles (C, H, A, M, S) were associated with better accuracy, the political ones (K, N, W) were not. "P" (post-mortems) and "O" were associated with worse accuracy, probably because post-mortems follow misses. Correlational. The letter-by-letter table was an image and was not read. **[P-x]** — same
- "S" changed from "select the right questions" (Y3) to "select the right level of effort for each question" (Y4). KNOW covers key political actors, norms and institutions, other perspectives, wildcard scenarios. **[P-x]** — same

**Tracking and superforecasters (Mellers et al. 2015)**
- Years 2 to 3 averages, superforecasters / next-best individuals on regular teams / all others: standardized Brier -0.34 / -0.14 / 0.04; resolution .40/.35/.32; calibration error .01/.03/.04; AUC 96/84/75%. No regression to the mean across two years. Superforecasters were also better on forecasts made within a few minutes on day one. **[P]** — [Mellers et al. 2015](https://faculty.wharton.upenn.edu/wp-content/uploads/2015/07/2015---superforecasters.pdf)
- Behaviour, same three groups: distinct probability values used 57/29/30; forecasts per question Y1 2.77/1.51/1.43, Y2 5.64/2.15/1.79, Y3 6.70/5.14/2.92; news clicks Y2 187/46/25, Y3 345/63/90; far more comments, shared articles and questions to teammates. **[P]** — same
- Granularity carries information: rounding superforecasters' forecasts to the nearest 0.10 made Brier scores significantly worse; for the other groups accuracy fell only when rounded to the nearest 0.33. **[P]** — same
- They were more sensitive to scope (mean gap between more- and less-likely versions .22 vs .12 in controls) and less swayed by an arbitrary anchor. **[P]** — same
- Correlations with accuracy (negative = more accurate), N about 1,776: extended CRT -.23, abstraction test -.22, articles shared -.20, Raven's -.18, articles checked -.18, political knowledge -.12 to -.18, numeracy -.16, active open-mindedness -.12, need for cognition -.07. **[P]** — same
- The authors note that winning does not show which component caused the win, and that elite teams are not a pure test (selection plus environment). **[P]** — same

**Belief updating (Atanasov et al. 2020)**
- Over 400,000 forecasts, about 500 questions, 4 years. Frequent small updaters scored about 0.5 SD better than average, infrequent large updaters about 0.5 SD worse. Raw Brier: large-infrequent .432, large-frequent .374, small-infrequent .394, small-frequent .292. Re-entering an unchanged forecast ("confirming") predicted worse accuracy. **[P]** — [Atanasov et al. 2020](https://faculty.wharton.upenn.edu/wp-content/uploads/2022/03/1-s2.0-S0749597819300949-main.pdf)
- Do not instruct "make small updates": in simulation, shrinking all update sizes worsened Brier by up to 4%; enlarging them by 20 to 30% improved it only 0.3%. Small updates signal skill; they are not the lever. **[P]** — same
- Trained forecasters updated 15% more often (1.9 to 2.2, p=.075) in 12% smaller steps (.22 to .19, p=.012). Smaller magnitude mediated 29% of the training effect (95% CI .09 to .55), frequency 17% (CI includes zero). **[P]** — same
- Frequent updaters gathered more information and were more open-minded; small-step updaters had higher fluid intelligence and better first forecasts. **[P]** — same

**Contradicting evidence**
- Hauenstein, Thomas, Illingworth and Dougherty (Psychological Science, listed 2025) reanalysed GJP data with item response theory: after adjusting for item selection and response timing, effects of teaming and training on latent accuracy shrink, vanish or reverse ("minimal or no evidence", possibly detrimental); they instead change a "response strategy" trait. **[S]** (search summary of the abstract) — [Hauenstein et al.](https://doi.org/10.1177/09567976241266481)
- Original authors' own counter-check: training and teaming stayed significant after controlling for forecast timing and update count (not for question selection by latent-trait modelling). **[P]** — [Mellers et al. 2014](https://escholarship.org/content/qt4rg4n9vr/qt4rg4n9vr_noSplash_4ff67e56b3dac616e0163b75090705e6.pdf)

### Inferences
- Instructions with support: start from a named comparison class and its base rate; state a numeric probability at 1-point resolution; revisit when new evidence arrives and record the change and its cause; never "confirm" without new search; treat 0% and 100% as needing justification, especially early.
- "Tracking" transfers to software only as track-record-based weighting or role assignment, which needs resolved questions.
- The training effect is small and disputed; the content (base rates first) is better supported than the idea that reading a rulebook makes any forecaster much better.

### Gaps
- Tetlock and Gardner's book (including the "ten commandments" and triage advice) was not retrieved.
- No published reply to Hauenstein et al. was found; the reanalysis itself was not read.

## Q2. BIN model: how much came from less noise, less bias, more information?

### Takeaway
Noise reduction was the largest source of improvement for training, teaming and tracking. Training worked almost entirely by cutting noise, not by cutting bias as designed.

### Cited Findings
- Data: GJP 2011 to 2015, binary questions open at most 180 days, "yes" recoded to mean change from the status quo; results shown for forecasts 30 days before resolution. A Bayesian probit-scale model, so the split is model-based. **[P]** — [Satopää et al. 2021, Management Science 67(12)](https://faculty.wharton.upenn.edu/wp-content/uploads/2022/03/mnsc.2020.3882.pdf)
- Improvement as % of the comparison group's Brier score (bias / information / noise), with Brier before and after **[P]**, same source:

| Comparison | Brier | Bias | Information | Noise | Questions; median group sizes |
|---|---|---|---|---|---|
| Training, individuals | .21 to .19 | 0.8 | 0.0 | 6.2 | 191; 75 vs 54 |
| Training, teams | .18 to .16 | 0.9 | 1.3 | 10.0 | 87; 68 vs 77 |
| Teaming, untrained | .22 to .18 | 3.7 | 2.0 | 8.3 | 87; 116 vs 68 |
| Teaming, trained | .19 to .14 | 6.0 | 3.8 | 8.1 | 191; 54 vs 68 |
| Superteams vs trained teams | .14 to .08 | 10.0 | 6.4 | 16.9 | 140; 70 vs 52 |
| Superteams vs untrained individuals | .19 to .08 | 15.0 | 8.1 | 23.5 | 140; 67 vs 52 |

- Maximum achievable: eliminating noise would cut the control group's Brier by roughly 50%, eliminating bias or full information roughly 25% each. **[P]** — same
- Only teaming clearly reduced bias (posterior probability .99 to 1.00); all interventions reduced noise (about 1.0); probability training of individuals did not add information (.52). Forecasters overpredicted change from the status quo (base rate of change about .19). **[P]** — same
- Authors' reading: superforecasters owe success more to suppressing random error than to unusually sharp reading of news; "discipline may matter more than creativity". Caveat: the noise term could absorb model misfit. **[P]** — same
- A follow-up applying BIN to aggregators: simple averaging works mainly by reducing noise; prediction markets and Bayesian aggregators also extract more signal and reduce bias. **[S]** — [search record](https://digital.insead.edu/files/2023/05/BiasInformationNoise-1.pdf) (link not opened; may not be the exact paper summarised)

### Inferences
- From the table (my arithmetic): noise is about 89% of the individual-training gain, about half for trained teaming, and about half for superteams.
- For a design: the cheapest gains come from making judgments consistent (same inputs, fixed procedure, several independent samples averaged). Also give a standing anti-"something will change" check.

### Gaps
- The figures apply to one geopolitical tournament; no replication of the BIN split in business or strategy judgments was found.

## Q3. Reference class forecasting and the outside view

### Takeaway
The logic is well supported and base-rate use is among the best correlates of accuracy, but controlled tests of the full procedure are few, and choosing the class is the unsolved step.

### Cited Findings
**Procedures**
- Three-step version: (1) identify a class of past projects broad enough to be statistically meaningful, narrow enough to be comparable; (2) build the outcome distribution from credible data; (3) place the specific project against that distribution. **[P]** — [Flyvbjerg, arXiv 1303.7400, pp. 13-19](https://arxiv.org/pdf/1303.7400)
- Five-step version (Kahneman and Tversky 1979; Lovallo and Kahneman 2003), as paraphrased in a later study: (1) identify the reference class; (2) assess or estimate its outcome distribution; (3) make an inside (case-specific) prediction; (4) assess predictability, e.g. the correlation between past predictions and outcomes; (5) pull the inside prediction toward the class mean accordingly. **[S]** — [Theising et al.](https://arxiv.org/html/2107.11133)
- The classic illustration: a curriculum team's inside estimates were 18 to 30 months; the recalled class showed about 40% never finished and the rest took 7 to 10 years; actual time 8 years. An anecdote, not a test. **[P]** — [Flyvbjerg](https://arxiv.org/pdf/1303.7400)

**Evidence**
- Lovallo, Clarke and Camerer (2012, SMJ): in a private-equity test a systematically built class of analogies beat a few familiar analogies; on film revenue, similarity-weighted forecasting beat regression. A later interview mentions rating similarity against 40 reference films. **[A]/[S]** — [abstract record](https://resolver.caltech.edu/CaltechAUTHORS:20120423-094902839)
- Sales growth, 21,808 US firms 1950 to 2019 (303,628 observations): the choice of similarity variable mattered (past operating-margin changes over 30-year windows best); class size (1 to 5% of the pool) mattered little; industry classification was worst at 1 to 5 years but better at 10. **[P-x]** — [Theising et al.](https://arxiv.org/html/2107.11133)
- A 2025 review: accuracy depends on picking the right class; narrowing the class shrinks the sample and reliability; the only comparative study it found (2010) had a rival method beating RCF. **[S]** — [review, 2025](https://www.tandfonline.com/doi/full/10.1080/09537287.2025.2578708)
- Flyvbjerg's claims of superiority come from the method's developer and observational project data. He also argues that where promoters have incentives to understate cost and overstate benefit, better methods alone will not fix forecasts. **[P]** — [Flyvbjerg](https://arxiv.org/pdf/1303.7400)
- In GJP, comparison classes were the training principle most linked to accuracy (correlational). **[P-x]** — [Chang et al.](https://www.cambridge.org/core/product/123EB18425391D05FA6581FDBB3F309F/core-reader)

### Inferences
- Procedure for agents: before reading case detail, have 2 to 4 agents each independently name a different defensible class with its data source, count N, base rate or distribution; aggregate (median or weighted by similarity and N, discounting overlapping classes); only then adjust for case facts, writing each adjustment as a signed step with its evidence; report the class-to-class spread as part of the uncertainty. Averaging across classes is supported by the general combination literature, not by a direct test I found.
- "No class exists" should be an explicit output, not a silent skip.

### Gaps
- Original Kahneman-Tversky 1979 and HBR 2003 texts were not read.
- No study 2020 to 2026 was found that tests averaging several reference classes, and no randomized test of RCF on real strategic decisions.
- Flyvbjerg's uplift tables were not extracted.

## Q4. Noise, decision hygiene and the Mediating Assessments Protocol

### Takeaway
MAP is precise enough to implement directly, and independent-then-aggregate is strongly supported; MAP as a whole has little direct outcome evidence for strategic decisions.

### Cited Findings
**MAP step by step (Kahneman, Lovallo, Sibony, MIT SMR 2019)** **[P-x]** — [A Structured Approach to Strategic Decisions](https://sloanreview.mit.edu/article/a-structured-approach-to-strategic-decisions/)
1. Define in advance a handful of mediating assessments critical to this decision. Evaluate make-or-break ones first; do not treat all as equal, but avoid explicit numerical weights.
2. Assess each one on facts only, independently of the other dimensions and of colleagues, on a predefined scale.
3. Express each rating as a percentile against a reference class (for recurring decisions, a slate of past cases).
4. Delay the overall judgment until every assessment is complete; a deal-breaker fact may end the process early.
5. One-off decision: each report chapter ends with a rating of how strongly its evidence supports or opposes the decision, setting aside its importance; the board takes topics in order, each member considers alone then together whether to accept or amend the rating; general comments wait until all ratings are displayed; then discuss the whole and vote. Recurring: review each assessment separately, no summary narrative until the full profile is shown, then postmortems refine scales.

**Evidence and audits**
- The authors say quantifiable evidence of MAP's effect on strategic decisions is very hard to get. **[S]** — [search summary of coverage](https://sbi.sydney.edu.au/making-better-decisions-every-time/)
- Nearest evidence: structured interviews remain the top-ranked selection predictor after Sackett et al.'s 2022 correction (mean validity about .42, SD about .24, down from .51 in 1998). **[S]** — [SIOP commentary](https://www.siop.org/tip-article/is-cognitive-ability-the-best-predictor-of-job-performance), [focal article](https://resolve.cambridge.org/core/services/aop-cambridge-core/content/view/7CB1F7C86CB0D15328B3F07AD5F964E2/S1754942623000421a.pdf/structured-interviews-moving-beyond-mean-validity.pdf)
- Noise audit: a group of experts (at least 12 suggested) individually judges 2 to 3 realistic cases; compare the spread with what leaders expected. **[S]** — [summary of the book](https://en.wikipedia.org/wiki/Noise:_A_Flaw_in_Human_Judgment)
- A 2024 noise audit of human-labelled AI benchmarks found material level, pattern and system noise. **[S]** — [Scientific Reports](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11016068/)

**Independence versus discussion**
- Lorenz et al. 2011 (N=144): seeing others' estimates reduced diversity without reducing collective error. **[S]** — [PNAS](https://pmc.ncbi.nlm.nih.gov/articles/PMC3107299)
- Becker et al. 2017: in decentralized networks social influence reliably improved group accuracy; centralized influence is a risk. **[S]** — [manuscript](https://discovery-pp.ucl.ac.uk/10107802/1/Becker%20Brackbill%20Centola%20-%20Manuscript.pdf)
- In GJP, discussing teams beat independent individuals, and seeing the distribution of others' numbers also beat independence. **[P]** — [Mellers et al. 2014](https://escholarship.org/content/qt4rg4n9vr/qt4rg4n9vr_noSplash_4ff67e56b3dac616e0163b75090705e6.pdf)
- IDEA protocol (Investigate, Discuss, Estimate, Aggregate): research; private estimate with reasons; feedback on others; discussion; second private estimate; mathematical aggregation. Second-round Brier scores were mostly better; no single effect size retrieved. **[S]** — [BfR slides](https://www.bfr.bund.de/cm/349/the-idea-protocol-and-performance-weighting-for-expert-elicitation.pdf), [Hemming et al. 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6014637)

### Inferences
- The order "independent first, then structured discussion, then private re-estimate, then aggregate" reconciles the conflicting social-influence results and is what MAP and IDEA both do.
- For a system with one decision maker: give each analyst one assessment with only the evidence for it; hide other ratings until all are in; show the decision maker the profile before any recommendation. LLM agents sharing a model are not independent the way humans are, so vary evidence, framing or model.

### Gaps
- The book Noise was not read; no field experiment (2020 to 2026) testing MAP or delayed holistic judgment in strategy was found.
- Meta-analytic evidence on mechanical versus holistic combination (e.g. Kuncel et al. 2013) was not retrieved.

## Q5. Aggregation: what gains?

### Takeaway
Averaging several independent judgments is the most reliable gain; median, trimmed mean and mean differ little; extremizing and weighting by record help when their conditions hold. Self-generated second opinions help about half as much as another person's.

### Cited Findings
- Dialectical bootstrapping (Herzog and Hertwig 2009; N=101 students, 40 historical dates). Instruction: assume the first estimate is off; think why, which assumptions could be wrong; was it too high or too low; give a second estimate from this view; average the two. Accuracy gain 4.1 points (d=0.53) vs 0.3 (d=0.12) for simply estimating again; another person's estimate gave 7.1 (d=0.86). 72% of participants benefited, 24% got worse. **[P]** — [Herzog & Hertwig 2009](http://library.mpib-berlin.mpg.de/ft/sh/SH_Wisdom_2009.pdf)
- Critique: White and Antonakis (2013) argued the advantage depends on the accuracy measure; the authors replied it survives a robust item-level measure; Krueger and Chen (2014) support a within-person benefit. No preregistered replication or meta-analysis found. **[S]** — [reply](https://pure.mpg.de/pubman/item/item_2097272_5/component/file_2365977/id10004583.pdf), [Krueger & Chen](http://files.clps.brown.edu/jkrueger/journal_articles/Krueger-Chen-2014.pdf)
- People wrongly believe averaging can do no better than the average judge. **[S]** — [Larrick & Soll 2006](https://ideas.repec.org/a/inm/ormnsc/v52y2006i1p111-127.html)
- "Select crowd": rank judges on recent accuracy and average the top 5; accurate across simulations and 90 archival data sets. **[S]** — [Mannes, Soll & Larrick 2014](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/09/The-Wisdom-of-Small-Crowds.pdf)
- Extremizing: t(p) = p^a / (p^a + (1-p)^a). Two reasons it is needed: (1) the bounded scale compresses random error toward 0.5 (affects the mean, not the median or mean log odds); (2) each forecaster moderates for information they lack, although the group jointly holds more (affects all three). Where individual judgments are already too extreme, the best a is below 1. **[P]** — [Baron et al. 2014](https://faculty.wharton.upenn.edu/wp-content/uploads/2015/07/2015---two-reasons-to-make-aggregated-probability-forecasts_1.pdf)
- GJP's best algorithm weighted forecasters differentially, discounted old forecasts and extremized. **[P]** — [Mellers et al. 2014](https://escholarship.org/content/qt4rg4n9vr/qt4rg4n9vr_noSplash_4ff67e56b3dac616e0163b75090705e6.pdf)
- Optimal extremizing factors on geopolitical questions were reported in a wide range (about 1.16 to 3.92); factors fitted after the fact risk overfitting. **[S]** — [Satopää et al. working paper](https://arxiv.org/pdf/1406.2148v2)
- Weighting by past performance improved accuracy of prediction polls enough to beat prediction markets (Atanasov et al. 2017). **[S]** (as reported in the 2020 paper's introduction) — [Atanasov et al. 2020](https://faculty.wharton.upenn.edu/wp-content/uploads/2022/03/1-s2.0-S0749597819300949-main.pdf)
- A three-dataset comparison found most aggregation methods very similar in accuracy. **[S]** — [aggregation comparison](https://www.doi.org/10.1371/journal.pone.0256919) (which paper the search summary drew this from is not certain)
- LLM ensembles (ForecastBench subset): single forecast .1182, mean .1140, trimmed mean .1142, median .1138 (10 runs); gains flatten after about 5 to 15 runs. **[P]** — [AIA Forecaster, 2025](https://arxiv.org/pdf/2511.07678)

### Inferences
- Default rule: median or trimmed mean of 5 to 10 genuinely independent estimates; extremize only with a fixed, pre-set factor and only where estimators hold different information or are demonstrably hedged; introduce record-based weights after enough resolved questions.
- Single-agent fallback: run the exact consider-the-opposite prompt above, then average; do not just resample.

### Gaps
- No clean 2020 to 2026 study comparing performance weighting across median, trimmed mean and extremized pools was found.

## Q6. Does decomposition improve accuracy?

### Takeaway
It helps mainly when the quantity is large and very uncertain and the parts are easier to estimate than the whole; it can hurt otherwise. Direct evidence that decomposing event probabilities helps is weak.

### Cited Findings
- MacGregor and Armstrong (1994): decomposition beat direct estimation in 5 of 6 extreme, highly uncertain quantity problems, reduced accuracy on non-extreme ones; across two earlier studies little overall effect. **[S]** — [paper PDF, seen only via search summary](https://marketing.wharton.upenn.edu/wp-content/uploads/2022/02/140-JSA-Judgmental-Decomposition-When-Does-It-Work.pdf)
- MacGregor's 2001 pooling (3 studies, 15 tests): 42% error reduction under high uncertainty. **[S]** — [Principles of Forecasting](https://gwern.net/doc/statistics/prediction/2001-armstrong-principlesforecasting.pdf)
- Unpacking an event into parts usually raises its judged total probability (subadditivity, support theory), so the sum of parts can exceed the whole; some studies find the opposite when a small piece is unpacked. **[S]** — [Subadditivity](https://en.wikipedia.org/wiki/Subadditivity_effect), [applied study](https://dlab.sauder.ubc.ca/sjdm/journal/11/111014/jdm111014.html)
- Conditional trees (experts build small Bayesian networks of informative sub-questions): tree-generated questions resolving in 2030 were about 9 times more informative than the most popular platform questions. This measures question value, not forecast accuracy. **[S]** — [Kuusela et al. 2024](https://static1.squarespace.com/static/635693acf15a3e2a14a56a4a/t/66ba37a144f1d6095de467df/1723479995772/AIConditionalTrees.pdf)
- A top 2026 LLM system generates sub-questions and searches on them; no ablation isolates that step. **[P-x]** — [FRI, July 2026](https://forecastingresearch.substack.com/p/ai-models-have-likely-reached-parity)

### Inferences
- Use decomposition for magnitude estimates and for choosing what to search; for event probabilities, make a direct outside-view estimate too and reconcile the two. Enforce coherence checks (parts exclusive, exhaustive, sum to the whole). Multiplying many conditional steps is a risk to check, though I found no study on the "multiple-stage fallacy".

### Gaps
- Tetlock's 2017 "Bayesian question clusters" proposal (Science) was not read; no accuracy test of it was found.

## Q7. Calibration, numbers versus words, feedback, experts and long range

### Takeaway
Use numbers, score them, feed results back. Calibration training gives small to moderate gains that depend on the task; expert judgment is often overconfident, and long-range skill exists only in some topics.

### Cited Findings
- Friedman et al. (888,328 geopolitical forecasts): coarsening numbers into verbal categories, including intelligence-community phrases, consistently lost accuracy. **[S]** — [value of precision](https://scholar.harvard.edu/sites/scholar.harvard.edu/files/rzeckhauser/files/value_of_precision.pdf)
- Verbal probability phrases are read very differently by different people. **[S]** — [review](https://pmc.ncbi.nlm.nih.gov/articles/PMC6469752)
- A meta-analysis of educational debiasing (41 studies) found a small pooled effect, g=0.26. Seen only as quoted in another paper; the source page showed a captcha and was not opened. **[S]** — [citing article](https://pmc.ncbi.nlm.nih.gov/articles/PMC13824362)
- Automated individual feedback worked about as well as in-person; overconfidence .16 to .09 in one comparison. **[S]** — [Stone 2023](https://onlinelibrary.wiley.com/doi/full/10.1002/bdm.2334)
- Intelligence analysts: commercial training improved interval estimates but made underconfidence on binary questions worse, suggesting a shift in confidence, not better metacognition. **[S]** — [Kelly et al. 2024](https://onlinelibrary.wiley.com/doi/10.1002/acp.4236)
- Field transfer: one-shot confirmation-bias training (290 graduate students) cut choice of the inferior hypothesis-confirming option by 29%. Single field experiment. **[S]** — [Sellier et al. 2019](https://journals.sagepub.com/doi/10.1177/0956797619861429)
- Tetlock 2005: experts substantially overconfident; "foxes" better calibrated than "hedgehogs" (events hedgehogs called near-impossible happened about 20% vs 10% of the time); statistical formulas beat experts. **[S]** — [Wharton interview](https://knowledge.wharton.upenn.edu/article/expert-political-judgement), [Foreign Policy review](https://foreignpolicy.com/2005/11/30/foxes-hedgehogs-and-the-study-of-international-relations/)
- 5, 10 and 25 year forecasts made in 1988 and 1997, resolved by 2022: specialists beat generalists on nuclear proliferation but not on border change; accuracy decayed faster where experts had no short-range edge. **[P]** (abstract and introduction) — [Tetlock, Karvetski, Satopää, Chen](https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/Long-range-subjective-probability.pdf)

### Inferences
- Require: a number, a resolution date and criterion, later scoring with Brier plus calibration by bin, and feedback into the next run's prompts or weights. Words may accompany a number, never replace it.
- Label long-range outputs as low-resolution unless the topic has demonstrated predictability.

### Gaps
- Sample sizes and effect sizes by horizon for the long-range study, and the original 2005 figures (284 experts and so on), were not verified.

## Q8. 2022 to 2026: human and machine forecasting

### Takeaway
For LLM forecasters the measured levers are good search, multiple runs aggregated (preferably with a supervisor that investigates disagreements), and recalibration or extremizing; prompt tweaks do little. FRI reports statistical parity with 2024-era superforecaster forecasts as of mid-2026, with caveats.

### Cited Findings
**Halawi et al. 2024** (914 post-cutoff questions; human crowd .149; chance .25) **[P-x]** — [arXiv 2402.18563](https://arxiv.org/html/2402.18563v1)
- Full system .179; no fine-tuning .186; no fine-tuning and no retrieval .206. Retrieval was the large gain.
- System plus crowd (crowd weighted 4x) .146 vs crowd .149.
- Scratchpad: restate question and add background; argue for and against; weigh; initial number; check over/under-confidence and base rates. Its gain was minor (.208 to .209 in one zero-shot comparison). Trimmed mean was the best of five aggregators on validation.

**ForecastBench (Karger et al.)** **[P-x]** — [arXiv 2409.19839v4](https://arxiv.org/html/2409.19839v4)
- 200 questions: superforecaster median .092, public median .114, best LLM .114 (with crowd values shown and scratchpad), .126 with no extra information.
- Showing the current crowd or market value helped most; scratchpad helped inconsistently (.122 to .114 for one model); **adding retrieved news made scores worse** for same-model pairs (e.g. .116 to .135 on 1,000 questions).

**AIA Forecaster 2025** **[P]** — [arXiv 2511.07678](https://arxiv.org/pdf/2511.07678)
- Search: none .1230; fixed three-query search .1174 to .1217; agentic adaptive search .1140 to .1182. Weak search equals no search.
- Synthesis of 10 runs: none .1199; "pick the best one" .1191; LLM reads all and reasons .1168; supervisor that finds disagreements, runs new searches to resolve them, and overrides the mean only when highly confident .1125; simple mean .1140.
- Correction: none .1140; fixed log-odds extremization .1085; Platt scaling with fixed factor sqrt(3) .1076. LLMs hedge toward 0.5.
- Claims parity with superforecasters on ForecastBench; lags liquid market prices, but a blend beats the market. Vendor technical report.

**FRI, leaderboard 16 July 2026** **[P-x]** — [parity post](https://forecastingresearch.substack.com/p/ai-models-have-likely-reached-parity)
- Several systems statistically indistinguishable from superforecasters (one-sided p .14 to .41); best pipelines use sub-questions, retrieval with relevance filtering, model ensembles and a final LLM reconciliation. Caveats: superforecaster forecasts date from 2024 and are extrapolated; wide overlapping intervals.

**Prompts and human assistance**
- 38 prompts, four models plus a second study with reasoning models: small prompt changes rarely help; referencing base rates helped slightly; urging Bayesian reasoning noticeably hurt. **[A]** — [Schoenegger et al. 2025](https://arxiv.org/abs/2506.01578)
- Humans with an LLM assistant (RCT, N=991, 6 questions): 24 to 28% better accuracy than a weak-assistant control (preprint: 23%), even with a deliberately overconfident, base-rate-neglecting assistant; sensitive to one outlier item. **[S]** — [LSE record](https://researchonline.lse.ac.uk/id/eprint/127059), [arXiv 2402.07862](https://arxiv.org/abs/2402.07862)
- 12-LLM ensemble vs 925 humans, 31 questions: not statistically different from the human crowd; models skewed toward "yes"; showing the human median improved two models by 17 to 28%, but plain averaging of human and machine was better. **[S]** — [Science Advances 2024](https://arxiv.org/abs/2402.19379)

### Inferences
- The news-retrieval conflict (ForecastBench harm, Halawi and AIA gain) is best read as retrieval quality: add search with filtering and an ablation test, do not assume more context helps.
- Priority for a multi-agent design: (1) adaptive search, (2) 5 to 10 independent runs, (3) disagreement-resolving supervisor, (4) fixed recalibration, validated on own resolved questions, (5) use any market or crowd number as an input. Instructing "think like a Bayesian" is not a substitute.

### Gaps
- ForecastBench results after July 2026 (an October rematch was announced) were not found. Leakage in retrospective benchmarks remains a general concern.

## Q9. Persistent disagreement between experts and generalist forecasters

### Takeaway
Extended, incentivized exchange does not necessarily produce convergence, and short-run accuracy did not identify who to believe about long-run risk. Report such disagreements; do not average them away silently.

### Cited Findings
- Existential Risk Persuasion Tournament (2022; 169 superforecasters and experts): median extinction-by-2100 risk about 1% (superforecasters) vs 6% (experts), with minimal convergence; largest gap on AI. **[S]** — [XPT report](https://forecastingresearch.org/pdf/existential-risk-persuasion-tournament.pdf)
- Adversarial collaboration (22 people): AI catastrophe by 2100, 20% concerned experts vs 0.12% skeptics; little mutual persuasion. **[S]** — [Roots of Disagreement](https://forecastingresearch.org/research/roots-of-disagreement-on-ai-risk)
- On 38 resolved short-run questions: experts and superforecasters performed about the same (gap across groups 0.18 SD, not significant); both far above the public (1.82 SD below); the median forecast beat individuals by about 1 SD; individuals did not beat simple extrapolation algorithms; correlation between short-run accuracy and long-run risk views was near zero. **[P-x]** — [FRI follow-up](https://forecastingresearch.substack.com/p/what-did-forecasters-get-right-and)
- Both groups underestimated AI benchmark progress, superforecasters more so. **[S]** — [FRI post](https://x.com/Research_FRI/status/1962834279689265402)

### Inferences
- When analysts disagree persistently: record each side's number and crux, find the near-term observable questions on which they differ (conditional trees), and give the decision maker the split, not only the pooled figure.
- Always include a trend-extrapolation baseline and require the judgment to justify departing from it.

### Gaps
- The full XPT and near-term accuracy reports were not read; no result yet shows which side of the long-run disagreement is right.
