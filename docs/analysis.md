# Check a decision with explicit assumptions

After [initialization](local-journal.md#run-locally), run each example from the repository root. These commands do not call Hermes, save a case or estimate missing inputs. Use whole numbers or quoted decimals for exact values. Outputs represent calculated rates and values as decimal strings, with fractions for repeating values.

Group, response, option and state names must be distinct within their lists. The calculator trims surrounding whitespace and normalizes equivalent Unicode spellings to NFC. It preserves case and Persian half-spaces.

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

## Will a partner still make the effort after signing?

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"partnership", "unit":"points", "owner_cost":100,
  "owner_margin":18, "partner_margin":6, "fee":16, "rebate":4,
  "threshold":5, "owner_outside":0, "partner_outside":0,
  "responses":[
    {"name":"effort", "cost":15, "outcomes":[
      {"paid":5, "probability":"0.88"}, {"paid":4, "probability":"0.12"}
    ]},
    {"name":"coast", "cost":0, "outcomes":[{"paid":3, "probability":1}]}
  ]
}
JSON
```

The owner incurs a fixed cost after signing. The partner pays the owner a fixed nonnegative fee and chooses a response, incurring its cost. Each paid account earns both parties their respective margins. The owner returns the rebate once when the paid count meets or exceeds the threshold. Give each response a complete distribution of possible collections.

The calculation first shows the nonnegative fee interval compatible with both outside options **conditional on each response**. An interval is empty whenever its minimum exceeds its maximum. The partner chooses the highest expected payoff after signing. A fixed transfer shifts all responses equally. The owner must consider the actual incentive.

In this example effort would leave the owner +0.32. The partner earns 1.8 for effort and 2 for coasting. Coasting leaves the owner −30, so the result is `decline`. Set success to 0.90 and failure to 0.10 to see a tie. At 0.95 and 0.05 the effort response wins.

`owner_if_signed` lists conditional expected owner payoffs in the same order as `best_responses`. A tie needs resolution unless participation already fails. Equality with an outside option permits participation, without guaranteeing agreement. `eligible` only checks risk-neutral payoffs and the supplied responses. Check omitted strategies, cash timing, collection evidence and rebate enforceability separately.

## Can new accounts be supported every month?

```sh
python3 -B strategist.py case <<'JSON'
{"op":"capacity","hours":45,"fixed":15,"onboarding":6,"support":2,"active":0,"target":20,"months":8}
JSON
```

All inputs use whole numbers. Each existing account consumes support hours every month. New accounts start consuming support next month. Assume no departures and a fixed monthly schedule. The calculation adds as many accounts as possible while reserving sustainable support capacity. It stops at the target, at the end of the horizon or at the first zero-addition month.

The example adds 5, 3, 2, 1, 1, 1 then stalls at 13. The support-only ceiling is 15. Four hours remain, too few for another onboarding. With one support hour per account the first four months reach 15.

## Does the proposed work overlap protected time?

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"calendar",
  "protected":[{"start":"2026-04-06T09:00+03:30","end":"2026-04-06T17:00+03:30"}],
  "required":[{"start":"2026-04-06T05:30Z","end":"2026-04-06T06:00Z"}]
}
JSON
```

Supply each occurrence separately with explicit UTC offsets. The first proposed slot overlaps the protected window. The output identifies each conflicting pair by zero-based index. Adjacent slots can share an endpoint. This check compares the two lists only. Check travel, total capacity and conflicts within the proposed schedule separately.

## Which feasible action has the smallest worst regret?

```sh
python3 -B strategist.py case <<'JSON'
{
  "op":"regret", "unit":"points", "loss_limit":80, "options":{
    "full":{"payoffs":{"high":90,"low":-80}},
    "stage":{"payoffs":{"high":48,"low":-12},"timing":{
      "signal_day":20,"lead_days":12,"deadline":32,
      "late_payoffs":{"high":-12,"low":-12}
    }},
    "wait":{"payoffs":{"high":0,"low":0}}
  }
}
JSON
```

All options must cover the same named states. Use whole days on the same timeline. An option with timing uses its late payoffs if the signal day plus the remaining work exceeds the deadline. The exact deadline still works. Any loss above the limit in any state excludes an option before comparing the others.

Within each state the best feasible payoff is the reference. Each option's worst regret is its largest gap from that reference. The smallest such gap wins. All tied choices remain visible. An empty list means no feasible option was supplied.

Here staging wins with worst regret 42. Moving the signal to day 25 removes the upside. Full commitment then wins with worst regret 80. Keeping the late signal and lowering the limit to 50 excludes full commitment, so waiting wins. This comparison assumes the stated payoffs and does not assign probabilities.

## Keep dependent commitments on one timeline

Use `op="timeline"` with an ordered `steps` array of objects containing `id`, `site`, `start` and `end` plus a `sites` array of candidate site aliases. Timestamps must include their offset. The [S042 example](../review/test_routing.py) checks one lease, installation, certification and invoice sequence. Mixed sites and overlapping steps fail. The longest declared steps are candidates for a bottleneck check. The owner still verifies lead times and missing dependencies. Investigate alternative locations in parallel before the first commitment. No task is dispatched by this calculation.

For the reverse transfer pass `"fee_direction":"owner_pays"`. The fee remains a nonnegative magnitude in the common input unit. Its lower bound covers the partner's shortfall and its upper bound preserves the owner's outside option. The default remains `partner_pays`. Convert all amounts to one unit before use.

Calendar clear and protected_clear still compare required intervals only against protected ones. For the single-resource feasibility check use plan_clear and plan_conflicts. Index pairs refer to required then protected intervals in input order. Travel_minutes (JSON field `travel_minutes`) reserves an optional whole-minute gap. Exact adjacency works with a zero gap. Partnership eligibility is weak participation. Where selection_required is true, resolve indifference or competing responses before assuming agreement.
