# Check a decision with explicit assumptions

After [initialization](local-journal.md#run-locally), run each example from the repository root. These commands do not call Hermes, save a case or estimate missing inputs. Use whole numbers or quoted decimals for exact values. Outputs represent calculated rates and values as decimal strings, with fractions for repeating values.

## Should we pay for a test?

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"information", "unit":"points", "prior":"0.4",
  "positive_if_strong":"0.8", "positive_if_weak":"0.2",
  "strong_payoff":120, "weak_payoff":-60,
  "test_cost":12, "delay_cost":4
}
JSON
```

The example assumes a risk-neutral decision maker choosing between acting and abstaining for zero. Supply the probability of the strong state and the probability of a positive signal in each state. Both costs apply to every test result. The test only provides information. Changes to demand, available actions or the payoff structure require a separate scenario.

The best immediate action earns 12 in expectation. After a positive result, strong demand has probability 8/11, so act. After a negative result the probability is 1/7, so abstain. Gross expected value is 31.2. Net value is 15.2. The advantage over acting now is 3.2. Set `delay_cost` to 10 and the test falls to 9.2. The preferred choice changes to `now`.

- Optional `loss_limit` caps the upfront cost and the total loss in every possible state. With a limit of 50, a false positive could still lose 60 plus costs. The immediate policy abstains, and testing adds cost without enabling action.
- When upfront costs alone exceed the limit, `blocked` explains why there is no test value. Impossible signals have no posterior or action. Ties remain explicit.
- All payoffs and costs must use the same stated unit. This is a calculation conditional on the supplied probabilities. Check their evidence before using the result.

## Does the comparison change at a common customer mix?

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"compare_rates", "assignment":"selected",
  "groups":[
    {"name":"warm", "weight":1, "offer":[72,90], "baseline":[9,10]},
    {"name":"cold", "weight":1, "offer":[2,10], "baseline":[27,90]}
  ]
}
JSON
```

Each pair gives successes and total trials in one disjoint group. The raw comparison pools counts for each arm separately. Standardization uses the same positive target weights for both arms, divided by their sum. Choose these weights from the population of interest. Rates range from zero to one. Differences are offer minus baseline in percentage points.

The discount appears ahead by 38 points overall. At equal weights it trails by 10 points. A strict change in direction sets `reversal` to true. A tie does not. Assignment can be `selected`, `unknown` or `randomized`. None of those labels verifies a causal effect. The calculation does not estimate sampling error or adjust for unmeasured differences.

For a prospective test, define groups by prior intent before assignment. Randomize comparable buyers within groups, keep related buyers together, and predefine the follow-up period, retained contribution per eligible buyer and a harm threshold. Check spillover between arms and record withdrawals before interpreting results.
