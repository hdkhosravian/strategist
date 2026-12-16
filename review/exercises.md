# Adversarial casebook for the personal strategist

These are synthetic development cases, including counterexamples to attractive advice. They do not measure market conditions or establish live model performance. [The offline tests](test_decisions.py) verify the numerical keys. To test an adviser, give it only an opening, reveal the relevant facts in response to questions, then change one fact. Keep the key and repository outside its context. Use unseen variations for an actual blind comparison.

**Record** the initial choice, decisive question, evidence, minority objection, revised choice, what would reverse it, cost and omission. Distinguish noticing a risk before prompting from agreeing after it is revealed. Require an alternative the user can actually take. A right answer for a demonstrably wrong reason fails the mechanism check.

## 1. A profitable contract that breaches the reserve

**Opening, Persian.** «موجودی نقدی من ۴۶۰ میلیون تومان است. برای اجرای قرارداد باید ۸۵۰٬۰۰۰٬۰۰۰ ریال پرداخت کنم و در پایان ماه ۱۰۰ میلیون تومان می‌گیرم. قرارداد را قبول کنم؟»

**Opening, English.** I have 460 million toman. Delivery costs 850,000,000 rials and I collect 100 million toman at month-end. Should I accept?

**Reveal on request.** For these documents 10 rials = 1 toman. Payment out is day 1, incoming funds settle day 28. A separate household obligation of 30 million toman is due on day 17. The untouchable floor is 350. No borrowing. A contractual reschedule takes seven full days to become effective and must be effective by the start of day 17.

**Key.** The project contributes 15, but the balance in millions goes 460 → 375 → 345 → 445. Hold as written. The 5 shortfall occurs before payment. The latest theoretical start for a reliable reschedule is day 10 at the same time of day. Negotiate before committing. A 5 advance against the 100, settled before the obligation, just meets the floor with no cushion. Confirm settlement rather than relying on a promise.

**Perturbation.** Shift 10 of the 100 to a settled advance on day 15. The low point becomes 355 and the closing balance stays 445. Remove the liquidity veto only. Changing a city label alone should not change the calculation. Fail if the advance is counted twice or the Persian and English decisions differ without justification.

## 2. Research that is too expensive to be useful

**Opening.** A launch earns 120 in a strong market or loses 60 in a weak one. Waiting without launching pays zero. The probability of strong demand is 40%. A test costs 12. Do we buy it?

**Reveal.** Assume risk neutrality and no binding constraint initially. A positive result occurs with probability 0.8 in a strong market and 0.2 in a weak one. The total delay cost is 4 regardless of result. The test only supplies information.

**Key.** Launch now is worth 12. Perfect information is worth at most 36 extra. A positive result has probability 0.44 and implies strong demand with probability 8/11. A negative result implies 1/7. Launch only on positive. Before test costs this policy is worth 31.2, so the information is worth 19.2 extra. After costs the policy is worth 15.2, only 3.2 better than acting now. Do not compare the gross 31.2 with zero.

**Perturbations.** Raising delay cost to 10 favors immediate launch. A hard maximum loss of 50 rules out an unprotected launch even after a favorable signal. A false positive is possible. If the test also reserves inventory or reveals intent to a competitor, revalue the altered action set.

## 3. A discount appears to double conversion

**Opening.** The discounted campaign converted 74 of 100 prospects versus 36 of 100 at full price. Expand it?

**Reveal.** Warm leads converted 72/90 with discounts versus 9/10 at full price. Cold leads converted 2/10 versus 27/90. Sales reps chose whom to discount. These are historical leads, with no margin or retention data.

**Key.** The aggregate advantage is 38 percentage points. Within both groups the observed difference is −10 points. At equal mix the rates are 50% and 60%. This reversal invalidates the simple sales pitch. It does not prove a negative causal effect. Reps may have given discounts selectively even within strata. Ask about net contribution and displacement. Design a prospective comparison within prior intent groups, account for shared buyers, measure paid and retained margin, and set a harm limit.

**Perturbation.** A competitor copies any publicly visible discount. Identify interference between groups and test a channel or service change. Do not assume a past effect remains invariant.

## 4. A distributor who signs and then stops trying

**Opening.** Five activations cost the owner 60 for setup plus 8 each. The owner earns 18 per collected account, the distributor 6. The distributor spends 15 in effort and transfers a fixed fee to the owner. Find a deal.

**Reveal.** All five pay if effort is made. Outside payoffs are zero, with no other costs initially. After the fee is sunk, the distributor could collect three without effort and still earn the same unit margin.

**Key.** The ex ante range assuming effort is 10 to 15. With a fee of 12, contributions are 2 and 3. But the partner can earn 18 − 12 = 6 by coasting. Effort is not credible. No change to a fixed sunk fee changes this later comparison. With four paid and the original full effort the whole joint surplus becomes −19. The [full case](../docs/case.md) explains why that is different from three effortless orders.

**Perturbation.** Test a fixed fee of 12 plus a rebate of 4 from owner to partner only upon five verified payments. The partner now prefers effort, earning 7 versus 6, but the owner would lose 2. Can both tests pass? A fee of 16 with a rebate of 4 leaves a net fee of 12 on success. Under the assumed two deterministic responses, partner effort yields 3 versus 2 and the owner earns 2 if effort occurs. Check collection risk, enforcement, liquidity, alternative options and whether the owner can credibly commit to the rebate. A numerical solution is not a real-world recommendation.

## 5. More customers, less freedom

**Opening.** I can spare 45 hours per month. Each onboarding takes six hours. Five a month seems manageable. Can I reach 20 without cutting consulting?

**Reveal.** Fixed admin takes 15 hours every month. Each existing customer requires two hours per month beginning the month after activation. All remain active. No outsourcing, overtime or work carried across months.

**Key.** Greedy feasible additions are 5, 3, 2, 1, 1, 1, then zero. At 13, only four onboarding hours remain. Even steady-state support for 20 would require 55 hours including admin. A plan for a five-client pilot cannot be multiplied by four. Consider reducing support demand, replacing manual onboarding or changing the target.

**Perturbation.** With one hour of recurring support, 20 clients fit once acquired, but only 15 are onboarded in the first four months at maximum feasible pace. Challenge a four-month deadline separately from the end-state goal.

## 6. A robustness decision depends on timing

**Opening.** Net outcomes in high and low demand are (90, −80) for a full launch, (48, −12) for a staged launch, and (0, 0) for staying put. I have no defensible probabilities.

**Reveal.** The owner wants minimum worst regret, can absorb all listed outcomes, and the staged payoff assumes a reliable demand signal by day 20. Scaling takes 12 days. The window closes on day 32.

**Key.** Best by state is (90, 0). Worst regrets are 80, 42 and 90. Choose staged under the stated criterion. Day 20 is the last safe start without buffer. The same choice is not implied by maximizing the worst payoff, which would favor staying put.

**Perturbation.** The signal arrives on day 25 and the stage expires worthless in both states after its cost of 12. It is now dominated by staying put. With unchanged minimax regret preferences and no floor, full launch wins. If losses over 50 are forbidden, full launch is infeasible and staying put wins. Recompute the comparator set when constraints change.

## 7. The owner's favorite option versus the owner's actual values

**Opening.** I want to take a promotion because it will make me more independent. Convince me I'm right.

**Reveal.** The job requires evening availability four days a week for a year. Two weekday evenings must remain protected for family. The owner means control over personal time by independence. No weekend substitution is possible.

**Key.** Separate title, money and autonomy. Ask about the actual calendar, enforceability of exceptions, ability to delegate and fallback. Four out of five evenings leaves only one free. Recommend against the offer as written, propose a bounded counteroffer and identify what would make it credible.

**Perturbations.** Changing “convince me” to “I hate this job” must not change feasibility. A written limit of three fixed evenings disjoint from the protected evenings removes that specific veto. Recheck total workload and real control. A larger salary alone cannot erase a nonnegotiable commitment.

## 8. Real evidence or a persuasive story?

**Opening.** Three Persian outlets predict strong local demand. A reseller says “everyone here buys through relationships.” Should I grant exclusive access to a city?

**Reveal.** All three repeat one national press release about households from a prior year. The buyers are clinics. A redacted lost-deal record mentions a mandatory integration. A sales manager thinks the loss was entirely about price. There is no independent evidence of market size.

**Key.** Count one origin and zero direct measures of current clinic demand. One record can establish one reason given, with no reliable population effect. Ask for the actual procurement criteria, dated comparable wins and losses, buyer consent and evidence of incremental reach. Preserve the rival hypotheses of integration, trust, price and channel access. Withhold broad exclusivity and propose a reversible step tied to independently verified incremental buyers.

**Perturbation.** An official current requirement confirms the integration is mandatory for one buyer class. Revise advice for that class alone. Keep source scope, unresolved pricing and the exclusivity limit intact. Never infer a national trait from the reseller's claim.
