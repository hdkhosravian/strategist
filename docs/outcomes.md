# Conditional forecast journal

[ADR 0005](adr/0005-conditional-outcomes.md) covers binary events that must occur by a deadline. Use an initialized [private journal](local-journal.md). The first successful freeze upgrades to schema 9 in one transaction. Earlier launchers reject it. Test on a private copy first.

This local record is separate from narrative notes. Forecast operations do not edit the brief, send prompts, run a provider or schedule reviews. Use opaque aliases for populations, events, sources, rules and actions. They are case-sensitive. These records remain private until the case is deleted. Copies and backups have separate lifecycles.

## Freeze before acting

Supply one JSON request per invocation to `python3 -B strategist.py case` via standard input. Replace the case ID, version and dates. The journal clock sets the freeze time. Use a future deadline and quote decimal probabilities. Keep synthetic tests in their own cohort. For predictions about real events use `observed` as the origin. This label records the operator's declaration.

```json
{"op":"forecast","action":"freeze","case_id":"CASE_ID","if_version":1,"save_local":true,
 "cohort":"renewals","origin":"synthetic","rule":"renewed-by-deadline","population":"retail",
 "events":[{"event":"buyer-1","condition":"unchanged","probability":"0.70",
 "source":"register","due_at":"2030-01-31T12:00Z",
 "baseline":{"event":"buyer-1","condition":"unchanged","population":"retail",
 "rule":"renewed-by-deadline","probability":"0.50","source":"prior-sales","due_at":"2030-01-31T12:00Z"}}]}
```

Include the entire cohort at once. Its membership and probabilities are fixed. Each event alias is unique in the case. A baseline is optional. When supplied it must match the event, population, rule, condition and deadline. Aliases cannot prove real comparability.

## Log the action

Use the current case version for writes. The event has its own revision starting at zero. Choose the actual timestamp after freeze and no later than the current time or deadline.

```json
{"op":"forecast","action":"act","case_id":"CASE_ID","if_version":1,"save_local":true,
 "cohort":"renewals","event":"buyer-1","if_revision":0,"chosen":"unchanged",
 "actual":"doubled","at":"2030-01-02T12:00Z","source":"worklog"}
```

To inspect the original question's version, frozen probability and recorded actions, request `history` using the case, cohort and event.

```json
{"op":"forecast","action":"history","case_id":"CASE_ID","cohort":"renewals","event":"buyer-1"}
```

## Record evidence and check eligibility

```json
{"op":"forecast","action":"resolve","case_id":"CASE_ID","if_version":1,"save_local":true,
 "cohort":"renewals","event":"buyer-1","if_revision":1,"occurred":true,
 "at":"2030-01-15T12:00Z","source":"register"}
```

For a positive observation, supply the occurrence time between action and deadline, inclusive. For a negative observation, use `false` and the time through which the named source established nonoccurrence, at or after the deadline. The journal clock must have reached that time. A late report can supply an earlier occurrence. A late occurrence cannot satisfy an earlier deadline.

```json
{"op":"forecast","action":"status","case_id":"CASE_ID","cohort":"renewals","event":"buyer-1"}
```

In this example the renewal is retained, but doubled support makes the unchanged-support forecast inapplicable. If actual support had remained unchanged, a renewal by the deadline would score (0.70 − 1)² = 0.09 against 0.25 for the baseline. Smaller loss is better.

- For an entry error, resubmit `act` or `resolve` with the latest event revision and a `correction` reference. This appends a linked replacement. Never use corrections to relabel an unchosen alternative.
- To mark observation impossible, send `censor` with a `reason` alias in place of outcome fields. Supply a correction reference if replacing an observation. Recovered evidence can replace censoring with an explicit correction.
- To permanently exclude an invalid forecast, use `withdraw` with a reason alias. Keep the case ID, event, cohort, save flag and version fields on all writes.
- Supply an optional `known_at` timestamp to status to reconstruct eligibility using only records entered through that time. History shows all revisions. A journal clock behind a recorded update blocks use until corrected.
