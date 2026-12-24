# Mechanisms inside strategy, investment, policy, intelligence, engineering and medical software

Researched 2026-12-24. Second round; adds to `strategy_software.md` and does not repeat it.

**Marks.** [P] primary text opened, relevant sections read (not always cover to cover). [P~] primary page read through a tool that condenses; check wording before quoting. [A] abstract or search summary of an abstract. [S] secondary. **[SELLER]** the maker or its paid partner is speaking. "Inference" = mine, not the source's.
**Count:** 10 [P], 14 [P~].

## 1. Ten lines: what matters most

1. The best-supported mechanism is dull: a stored link between a claim and what it rests on. With links, 71 people did maintenance tasks 24% faster and 50% more correctly. Software work, but a real experiment.
2. Requirements tools add the part we want: each link stores a **fingerprint of the parent when last checked**. If the parent changes, the child is flagged until someone looks again. It is a hash and a comparison.
3. The best model for life after delivery is the Bank of England's 2026 system. It stores forecast, date made, horizon and source, then asks of each miss: **outside assumption wrong, or our reasoning wrong?**
4. It also compares with a dumb benchmark that met the same shocks. Without that, bad luck and bad thinking look the same.
5. Robust-decision tools ask "**in which conditions does this option fail?**", not "which is best on average?". In one experiment that display moved people to robust options.
6. Reference-class tools force a percentile from finished cases, applied to an estimate with its safety margin removed. Support is moderate, and the main promoter sells the service.
7. Safety-case tools keep objections as records with a status. Unresolved means unfinished. Practitioners value it; no trial shows it works, and nobody knows when to stop.
8. Bayesian-network software gave large gains on puzzles with known answers (Glass' delta 1.4 to 2.2). Those puzzles suit the tool, and a group was compared with single people.
9. Professionals buy well and sell worse than chance (50 to 110 basis points a year lost). Not on days when news forced them to look. So **exits need their own scheduled review**.
10. Most "living" things die: 76.6% of 64 living reviews were never updated. Fields people may skip, they skip. Monitoring needs a trigger, an owner and an end date.

## 2. Findings

### 2.1 Robust decision making and exploratory modelling

**Rhodium** — [Hadjimichael et al. 2020](https://par.nsf.gov/servlets/purl/10314245) [P], authors' own tool.
- Stored: Model; Parameter; Response, typed MINIMIZE, MAXIMIZE or INFO (INFO is the default and takes no part in the search); Constraint (a hard limit); Lever (what we control); Uncertainty (what we do not, with range or distribution).
- Order: define; find candidates; **re-run every candidate in many sampled futures**; the user sets a pass threshold per measure; futures that miss it are "vulnerable"; a rule finder describes them in a few plain ranges.
- Compulsory for the last step: explicit thresholds "defined so as to reflect stakeholder preferences".
- Each found region is reported with coverage (share of failures caught) and density (share of the region that really fails).

**EMA Workbench** — [tutorial](https://emaworkbench.readthedocs.io/en/latest/indepth_tutorial/general-introduction.html) [P~]. Same split: a policy is one setting of the levers, a scenario one setting of the uncertainties; runs = scenarios x policies. Experiments and outcomes share an index, so each result traces to its inputs.

**Does it change decisions?**
- [Gong, Lempert, Parker et al. 2017](https://deepuncertainty.org/2017/03/17/testing-the-scenario-hypothesis-2017) [A]. Experiment, fisheries choice, same tool with scenarios or with best-estimate forecasts. Both groups explored options at similar rates; the scenario group chose robust strategies significantly more often, mainly by attending to worst cases. Sample and effect size not in the abstract; "robust" is not shown to turn out better; authors come from the RAND line.
- [EEA 2009](https://www.eea.europa.eu/en/analysis/publications/looking-back-on-looking-forward-a-review-of-evaluative-scenario-literature/looking-back-on-looking-forward-a-review-of-evaluative-scenario-literature/@@download/file) [P], 52 sources on scenario work: "little compelling evidence" for the large claims, and **no** study checked later performance of organisations that used scenarios. Scenarios had less impact when they named threats with no workable response. Old; I found nothing later that overturns it.

### 2.2 Bayesian networks: BARD

**What the software does** — [Nicholson et al. 2020](https://arxiv.org/pdf/2003.01207) [P]. Six steps: explore the problem (hypotheses, evidence, reasons); variables; arrows; probabilities; test scenarios; report.
- Compulsory: each variable needs named states; every combination of parent states needs a number or a verbal band. Empty cells are filled evenly. Descriptions and reasons are **asked for, not required**.
- Publish your own step before you see others' work on it.
- A **base scenario with no evidence** always exists. Each scenario shows how the answer moves from there. Explanatory text is regenerated on every change.
- Automatic explanations had not been tested for benefit; sensitivity analysis and decision nodes were missing.

**Evidence**
- [Korb et al. 2020](https://www.frontiersin.org/articles/10.3389/fpsyg.2020.01054/full) [P~]. Randomised, preregistered; 198 people in 25 teams against 58 individuals; five weeks. Blind-marked rubric:

| Problem | Control | BARD |
|---|---|---|
| A | 3.55 (95% CI 2.85–4.24) | 7.37 (6.23–8.52) |
| B, after new evidence | 2.85 (2.13–3.56) | 9.85 (8.78–10.91) |
| C, final | 3.02 (2.44–3.61) | 5.37 (4.43–6.31) |

  Limits: teams against individuals, so tool and group size cannot be separated; about half of individuals dropped out; the distinctive template weakened blinding; built by the authors; no part tested alone.
- Solo version, 29 against 30 people, three trap problems: "substantially above controls" (reported in Nicholson 2020). This removes the group-size objection.
- Inference: the pattern worth noticing is problem B. When new evidence came, people without a model got **worse** (4.07 to 2.85), those with one better (8.40 to 9.85). A stored calculation helps most at the update.

### 2.3 Causal diagrams: DAGitty

- [Manual](https://www.dagitty.net/manual-3.x.pdf) [P]. The user must name one exposure and one outcome, and can mark variables as adjusted or unobserved; the statuses exclude each other. It computes which factors must be held fixed, says when no such set exists, and lists **testable implications**: pairs that should be unrelated if the picture is true.
- [Tennant et al. 2021](https://eprints.whiterose.ac.uk/id/eprint/180527/1/dyaa213.pdf) [P], 234 health papers that used such diagrams: only 21% stated the exact effect they wanted; 62% showed a diagram; 48% gave the resulting adjustment set; 37% of diagrams had any unobserved variable. **No article reported testing its diagram against its data.** The authors say it is contested whether diagrams give more accurate estimates; the gain in openness is harder to dispute.
- Their key point: **a missing arrow is the stronger claim**. It says "no effect at all".

### 2.4 System dynamics and group models

- Unit checking (Vensim) compares units on both sides of each equation. Errors do not stop the run but often reveal a wrong formula [A: [Vensim help](https://vensim.com/documentation/ref_units_check.html); the site did not answer, seen in search only] [SELLER].
- Reported gains in consensus, insight and commitment come largely from case studies [A]. Public servants in four New Zealand agencies valued [trust and agreement over policy quality](https://proceedings.systemdynamics.org/2014/proceed/papers/P1017.pdf) [A], so a popular workshop says little about correctness.

### 2.5 Wargames

- [Reddie and Goldblum 2023](https://escholarship.org/content/qt2bf9x01p/qt2bf9x01p.pdf?t=sbpsdp) [P], developers of the platform. The same question by two methods: 425 online games (209 control, 216 treatment) and a survey experiment (208 people). The survey said new weapons made nuclear use about three times as likely (p<0.01). The game showed a small, non-significant effect.
- Lesson: an opinion about a move is not the same as making it against an opponent who answers. A single game is one path, not a forecast.

### 2.6 Intelligence link analysis

- i2 Connect stores entities, links and properties. A source reference has type, name, description, location and image, but **only the name is compulsory, and the reference itself is optional** — [i2 docs](https://i2group.github.io/analyze-connect/content/miscellaneous/source-references.html) [P~] [SELLER].
- [Kang, Görg and Stasko 2011](https://faculty.cc.gatech.edu/~john.stasko/papers/tvcg11-eval.pdf) [P]: 16 students, find a hidden plot in reports. Mean score by setting (my averages from their table): paper 49.8, text search 50.2, entity tool 44.4, linked views 79.6. Four people per cell, no significance test, tool built by the authors. Suggestive only.
- I found no independent trial of i2 or Palantir on judgement quality.

### 2.7 Engineering: traceability and safety cases

**Fingerprinted links** — [Doorstop](https://doorstop.readthedocs.io/en/latest/reference/item.html) [P~], open-source Python.
- Each item: text, links, active, normative, derived, `reviewed`. The fingerprint covers identifier, text, reference and links. If current and stored fingerprints differ, the item is "changed since review"; empty means never reviewed.
- Each link holds the **parent's fingerprint at last review**. A mismatch flags the child.
- Items marked `derived` need no parent, so "rests on nothing" becomes a declared state instead of an oversight.

**Evidence** — [Mäder and Egyed 2015](https://dl.gi.de/items/690677a5-bbad-45af-8843-2380ea5ee92f/full) [A]: controlled experiment, 71 subjects, half the tasks with links: 24% faster, 50% more correct. Limits: software tasks; upkeep cost not in the abstract.

**Safety cases (Assurance 2.0)** — [Bloomfield and Rushby 2022](https://ar5iv.labs.arxiv.org/html/2205.04522) [P~], method's authors.
- Claims, argument steps and evidence are separate. Claim-to-claim links are refused: a reasoned step must sit between. Circular links are refused; unfinished branches are shown.
- Splitting a claim into parts requires a **side-claim** that the parts are complete.
- A doubt becomes a **defeater** with a status: open; fixed by changing the case; shown false (kept on file); accepted as small residual risk, in writing; moved into a named assumption. Any open one means incomplete.
- [Interviews, 19 safety practitioners, 2024](https://arxiv.org/html/2411.03657) [P~]: 12 used defeaters; one team found about 25 problems earlier reviews had missed. Weak points: no rule for when to stop; rewording a defeater as a claim can inflate confidence. **13 of 19 distrusted single confidence numbers**, partly because reviewers had failed to reproduce published examples. Convenience sample, self-report.

### 2.8 Investment and portfolio systems

- [Akepanidtaworn et al., 2018 draft](https://static1.squarespace.com/static/57967bc7cd0f68048126361d/t/5bf9c5f4352f534626cf326f/1543095798186/Selling+Fast+and+Buying+Slow.pdf) [P]; final version Journal of Finance 2023, not read. 783 institutional portfolios, 2.0m sells, 2.4m buys, 2000–2016. Buys beat a random buy. **Sells lost 50 to 110 basis points over a year against selling a random other holding.** Sells on earnings-announcement days did well. Positions with extreme returns, best and worst, were sold over 50% more often than others. Attention is the authors' explanation, inferred from patterns. One author's firm (Inalytics) supplies such data.
- Reusable: compare a choice with **what else could have been done at that moment**, not a general index.
- **[SELLER]** [Essentia via Institutional Investor](https://www.institutionalinvestor.com/article/2bswmbtb4dcglk9paig3k/portfolio/keeping-active-managers-from-underperforming-may-be-this-simple) [S]: managers who answered nudges beat benchmarks by 1.6 points a year; 75 portfolios, about 15,000 nudges. Engaged against unengaged managers, so self-selection could explain it. Useful for its form: a trigger (purchase, two-year anniversary) plus one question ("How will you know you're wrong?").
- I found **no** independent study of thesis-tracking software or decision journals.
- Bank model rules — [Federal Reserve guidance](https://www.federalreserve.gov/frrs/guidance/supervisory-guidance-on-model-risk-management.htm) [P~]; search results say a 2026 revision replaced SR 11-7, and this appears to be it. Requires challenge by people able to force change, monitoring with set thresholds, and outcome analysis, **including where a model rests on expert judgement**. A rule, not evidence.

### 2.9 Central banks: how a judgement log becomes learning

- [Bernanke review 2024](https://www.bankofengland.co.uk/independent-evaluation-office/forecasting-for-monetary-policy-making-and-communication-at-the-bank-of-england-a-review/forecasting-for-monetary-policy-making-and-communication-at-the-bank-of-england-a-review) [P~]: makeshift software made it hard to run alternatives or learn from errors. Small updates plus ad hoc judgement can "paper over problems with the models". It asks for errors split by source, and a review of variables always driven by judgement.
- [Macro Technical Paper 6, 2026](https://www.bankofengland.co.uk/-/media/boe/files/macro-technical-paper/2026/learning-from-forecast-errors-the-banks-enhanced-approach-to-forecast-evaluation.pdf) [P]. The method:
  1. Is the miss unusual compared with past misses?
  2. Is there a run in one direction? Repeated checking raises false alarms, so the bar is raised.
  3. Were the data themselves later revised?
  4. **Rebuild the old forecast with the true values of the outside assumptions.** What remains is ours.
  - Worked case: 5.7 of the 8.2 points of the peak inflation miss (forecast of August 2021) came from outside paths. The split depends on the model used.
  - They admit judgements were not yet systematically logged and scored, and intend to start.
- [Code](https://github.com/bank-of-england/forecast_evaluation) [P~], MIT licence. Compulsory columns: `date`, `vintage_date`, `variable`, `source`, `frequency`, `forecast_horizon`, `value`. Outturns also carry a vintage, because "the truth" is revised. It warns when supplied growth figures disagree with those derived from levels.
- [Forecast Evaluation Report, January 2026](https://www.bankofengland.co.uk/paper/2026/forecast-evaluation-report-january-2026) [P~]: one-year inflation error (RMSE) 0.6 points before Covid, 3.7 after; wage growth under-forecast by 2.7 to 3.1 points at one to two years, 2022–25; a simple autoregression beat the Bank on near-term unemployment. Action taken: energy handling and policy-transmission speed changed. So evaluation did lead to a change; whether forecasts improve is not yet known.

### 2.10 Reference-class databases

- [Oxford Global Projects for the UK Department for Transport, 2020](https://assets.publishing.service.gov.uk/media/6093d448e90e0726f52fc54c/updating-the-evidence-behind-the-optimism-bias-uplifts-for-transport-appraisals.pdf) [P] **[SELLER of the method]**.
- Stored per project: type, decision stage at which the estimate was made, estimate, outturn, price year, currency, country, plus schedule and benefits.
- Forced rules: like with like (same price level); **contingency removed first**; the uplift goes on the base estimate only, never on one that already has a margin; stage must match.
- Cost overrun at final business case: rail n=355, median 19%, 80th percentile 60%; roads n=977, 16% and 47%; IT n=5,303, **median 0%**, mean 42%, 80th percentile 50%. A median alone hides the IT tail.
- Choice of level: 50th percentile = low, 65th = middle, 80th = cautious. They say 20–30 similar cases suffice (an opinion, not a test).
- Splitting a class is tested, not assumed: an apparent effect of duration vanished once project type was included (p=0.282).
- Accuracy evidence they cite: 420 Turkish buildings and a few small studies favour it, with one mixed result for a hybrid. No before-and-after study of UK projects since the 2004 rule. 

### 2.11 Medicine, evidence synthesis, horizon scanning, goals

- **Clinical decision support.** Kwan et al. 2020, 122 trials, 1.2 million patients: +5.8 points in desired care (95% CI 4.0–7.6) — [lead author's summary](https://blogs.bmj.com/bmj/2020/09/18/janice-kwan-what-i-have-learned-about-clinical-decision-support-systems-over-the-past-decade/) [P~]; clinical targets +0.3 points (median) [A: [BMJ](https://www.bmj.com/content/370/bmj.m3216), site refused]. Making users **acknowledge or give a reason** was linked to +4.8 points (0.1–9.6, p=0.05), borderline. Four times more trials in a decade did not show when it works.
- **Registries force the pass mark first.** [Kaplan and Irvin 2015](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0132382) [P~]: 55 large heart trials; benefit in 57% (17/30) before 2000, 8% (2/25) after, when all had registered. Twelve of those 25 were positive on some **other** measure. Not causal; much changed around 2000.
- **A written plan alone is not kept.** Of 27 preregistered psychology studies, two had no deviation from plan; nine disclosed none of theirs — [Claesen et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8548785) [A]. A machine must compare plan and result.
- **Living reviews.** [64 COVID-19 reviews, 2022](https://dovepress.com/characteristics-of-living-systematic-review-for-covid-19-peer-reviewed-fulltext-article-CLEP) [P~]: 76.6% never updated; 65.6% gave no end rule; only 19.5% considered false alarms from repeated looks.
- **Horizon scanning.** UK health early-warning system scored against expert opinion 3–5 years later: sensitivity 71% (36–92), specificity 73% (64–80), **positive predictive value 14%** (6–30), negative 98% — [Simpson et al. 2004](https://research.birmingham.ac.uk/en/publications/assessing-the-accuracy-of-forecasting-applying-standard-diagnosti/) [A]. Old, but the only scored one I found. About six of seven alarms were false. A flag should buy a cheap look, not a new conclusion.
- **OKR tools.** [Butler et al., Microsoft-linked, 2023](https://ar5iv.labs.arxiv.org/html/2311.00236) [P~]: 47 interviews, 512 survey answers (13% response), one firm. Twelve tracking tools in use; 76% did not know how to find other teams' goals; 45% felt effective at measuring goals; some measures invited gaming.
- **Expert elicitation.** Weighting experts by scored test questions beat equal weights in-sample in 32 of 33 studies and on a combined out-of-sample index in 26 of 33, though statistical accuracy fell out of sample — [Colson and Cooke 2017](https://ideas.repec.org/a/eee/reensy/v163y2017icp109-120.html) [A], method's promoters. It needs test questions with known answers in the same field.

### 2.12 What works, what is only form

| Mechanism | Support | Weakest point |
|---|---|---|
| Links from claim to basis | One experiment, 71 people | Different domain |
| Stored probability model, updated on new evidence | Two trials by its builders | Puzzles with known answers |
| Showing where an option fails | One experiment | Shifts choice; benefit unproven |
| Pass mark fixed first, checked by outsiders | Strong association | Not causal |
| Percentile from past cases | Several small studies | Seller's voice |
| Forced acknowledgement with a reason | Meta-regression, borderline | Fatigue |
| Error split with a benchmark | Sound logic, real use | No outcome evidence |
| Objections with a status | Practitioner reports | No stopping rule |
| Thesis trackers, decision journals, OKR tools | Sellers and surveys only | Unproven |

## 3. Procedures, step by step

All need only a table, a rule and arithmetic. None needs a licence, paid service or new library.

### A. Fingerprinted links ("suspect" flags)
- **Input:** facts, assumptions, model inputs, options, conclusion lines, each with an id.
- **Moves:** (1) For each item compute a hash of its meaning-bearing fields: text, value, unit, date, source. Leave out layout. (2) For each "rests on" link store the parent's hash now. (3) Refuse a conclusion line with no parent unless marked "judgement". (4) When a fact, user answer or price changes, recompute. (5) List every link whose stored hash differs, and follow it downwards. (6) For each flagged item ask: "Does this still hold with the new parent? Same, changed, or withdrawn?" (7) Only then store the new hash.
- **Output:** list of what must be looked at again, and what need not be.
- **Stop:** no unmatched link upstream of the answer.
- **Failure:** flags cleared in bulk. A tiny rounding change flags everything; compare numbers after rounding to the precision that matters.

### B. Where does this option fail? (failure map)
- **Input:** the case model; options; pass mark per measure; low–high range per outside unknown.
- **Moves:** (1) Separate levers (ours) from uncertainties (not ours). (2) Draw 500–2,000 futures evenly over the ranges. Same futures for all options. (3) Mark pass or fail. (4) For each option and each unknown, try cut points; find the one- or two-condition rule that best describes failures. (5) Report coverage and density. (6) Ask: "Is this region plausible? What would show we are entering it?" (7) Make each boundary a sign in the register.
- **Output:** "Option A passes unless rent rise exceeds X and income falls below Y; that covers 82% of failures" (illustrative numbers).
- **Stop:** rule with at least 70% coverage and 70% density (my starting values), or say "failures follow no simple pattern".
- **Failure:** share of futures passed is read as a probability. It is not; the ranges were drawn evenly. Print that beside the number.

### C. Outside view as a percentile
- **Input:** our estimate of cost, time or gain.
- **Moves:** (1) Strip any safety margin already in it. (2) Name the class **before** seeing its numbers, and the stage of planning. (3) List finished cases: estimate, outcome, same units and prices, source. (4) Compute the ratio outcome/estimate; take the 50th, 65th and 80th percentiles. (5) Apply to the bare estimate. (6) Ask: "What concrete evidence says this case is better than its class?" No evidence, no discount.
- **Output:** base figure, middle and cautious figures, n, and how alike the cases are.
- **Stop:** 20–30 cases; with fewer show the raw list, no percentiles.
- **Failure:** adding uplift on top of margin; class picked to please; abandoned cases missing from the list.

### D. Objections with a status
- **Input:** each objection from the meeting, blind answer and red team.
- **Moves:** (1) Attach it to one numbered claim or step. (2) Status: open / fixed (what changed) / shown false (by which evidence) / accepted (why small) / turned into an assumption (which sign). (3) Refuse "shown false" without an evidence id that was not already used for the claim. (4) Whenever a claim is split into parts, ask: "What case is not covered by these parts?" (5) For each piece of evidence ask separately: "What did it measure?" and "Why does that tell us about this case?"
- **Output:** short ledger; open and accepted items feed the "what could change this" part.
- **Stop:** none open that could flip the choice, and one further pass finds nothing new that could.
- **Failure:** rewording an objection into a claim; dozens of trivial ones. Report counts of status changes, never a confidence score made from them.

### E. Miss review
- **Freeze at delivery:** `question_id, date_made, target_date, measure, unit, value or probability, source (model / judgement / pooled), outside_assumptions, benchmark, resolution source`.
- **Moves when the date comes:** (1) Record the outcome, its source and its date. (2) Error for us **and** for the benchmark ("no change", or class median). (3) Recompute our model with the true outside values. First difference = outside news; remainder = our structure, data or judgement. (4) If a judgement had moved the model's number, score with and without it. (5) Classify: outside news / wrong data / wrong structure / wrong judgement / ordinary spread. (6) Ask: "Was this knowable on the date we wrote it?" (7) Change a rule only when the same class repeats, or the error lies far outside our past spread.
- **Output:** one line per miss, with at most one change.
- **Failure:** single cases taught as lessons; the split treated as fact although it depends on the model.

### F. Watch, trigger, end
- **Input:** delivered answer, signs, break-even values.
- **Moves:** (1) Per sign: threshold, where to look, how often, what we would do. (2) Two triggers: threshold crossed, **or** a set date (next known event, anniversary). (3) On a trigger, first re-check the sign with a second source; most alarms are false. (4) Run A to find affected lines. (5) Put "stay" and "leave" through the same work. Ask: "If we did not already hold this position, would we take it today? What is the best alternative now?" (6) Record "no change" as an event too. (7) State the end: date or condition after which the answer is marked expired.
- **Output:** current / under review / superseded / expired, with date.
- **Failure:** reason rewritten after the fact. Show the original reason beside the new one.

### G. Causal picture check
- **Moves:** (1) Name one cause and one outcome. (2) Draw arrows, including unknowns as "unseen". (3) Refuse loops within one time step; a real feedback loop is written across time. (4) For each important **missing** arrow ask: "Do we claim no effect at all?" (5) Read off one or two pairs that should be unrelated if the picture is right, and look for data. (6) If an unseen common cause remains, the wording drops from "causes" to "goes with".
- **Stop:** about 12 nodes, the average in published health diagrams.

## 4. For the council

Costs are my design estimates, not measurements.

| | Helps | Smallest version | Extra steps | How it could make answers worse | Test |
|---|---|---|---|---|---|
| **A. Fingerprints** | reproducibility, late answers | two columns on the claim and assumption tables, plus one check | none for detection; one model step per flagged line | flags cleared blindly; old text kept because its hash matches although the world moved | replay stored runs, change one fact by hand; count lines wrongly left unchanged and wrongly flagged, against a full re-run |
| **B. Failure map** | insight, depth, actionability | standard-library sampling over the existing case model; search one and two conditions | seconds of computing; one step to word it | false precision; a dramatic but implausible region dominates; excess caution, as attention goes to worst cases | blind pairs of answers with and without; score insight and action; check the regions against cases with known outcome |
| **C. Outside view** | independence, depth | table of at least 5 cases, percentiles from 20 | one research step | wrong class gives a confident wrong number | on resolved questions compare error of inside, outside and mean |
| **D. Objection status** | depth, independence | one status field with evidence id compulsory for "shown false" | none beyond current objections | long lists, defensive tone; ledger leaking into the reader's answer | seed known errors into drafts; count found and correctly closed |
| **E. Miss review** | reproducibility, long-term quality | freeze the row now; compute later | one row; one step per resolved item | learning from noise; easy questions chosen to look good | needs perhaps 50+ resolved items (my guess); until then use only the benchmark comparison |
| **F. Watch, trigger, end** | actionability | threshold, date, end date on each sign | one step per trigger | 14% true-alarm rate: churn and needless worry | replay old answers against later news; count useful changes per alarm |
| **G. Causal check** | insight | two questions in the current causal step | none or one | tidy arrows mistaken for knowledge | rate whether the named missing arrow or test exposed a real flaw |

**Order I would build:** A, E (freeze only), F, B, D, C, G. A and E are cheap and make every later test possible. B has the best chance of new insight, because it turns "it depends" into "it fails when X and Y".

**Shared rules** (inference from section 2):
- Compulsory fields only where code uses them afterwards. Optional reasons are skipped.
- Keep "changed since checked", "never checked" and "rests on judgement" as three separate states.
- Store the first version; never overwrite it.
- Refuse structure errors (no source, loop, wrong unit, double margin); only warn about judgement.
- Always show a dumb benchmark.

**Do not copy:** drag-and-drop network diagrams; full probability tables for every question (cells multiply with each parent); one overall confidence number; weights for seats without scored test questions in that field; dashboards nobody owns.

## 5. Gaps and dead ends

- **Main gap:** no independent study shows that a thesis tracker, decision journal, decision record or OKR tool improves later decisions. For investment tools only sellers speak.
- Nothing tests these mechanisms on questions of one private person, nor on software analysts. All transfer is assumption.
- BARD, Jigsaw and SIGNAL were evaluated by their builders, as whole tools.
- No evidence that a robust choice does better afterwards, nor that UK projects became more accurate after the uplift rule.
- Capital-project post-audits and risk registers: search showed only surveys, case studies and opinions [A]; no link to results. The Reading paper on registers sat behind a bot block.
- Not covered: commercial portfolio risk systems (such as Aladdin), diagnosis-support products, evidence-synthesis software beyond living reviews, elicitation software as such (only its method).
- Not opened, no workaround tried: NBER and BMJ (403), PMC and PubMed (browser check), i2 main documentation (login), Springer (cookie login). Timed out: Vensim, OCC 2026 bulletin, Harvard copy of Cooke 2019.
- The UK 2025 [horizon-scanning tool review](https://assets.publishing.service.gov.uk/media/6aa92236f1f8d2a39605f7ef/A_practical_review_of_horizon_scanning_approaches__tools_and_techniques.pdf) was only word-searched, not read or counted. I saw no accuracy results in it.
- To check before quoting: all [P~] figures. In the Bank's 2026 report, one table's footnote and text disagree on how to read a ratio; I use only the direction given in the text.
