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
