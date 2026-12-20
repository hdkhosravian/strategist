"""Stdio MCP server exposing the stateless council calculators to a Hermes chair.

No journal, network, model or file access: every tool is a pure function of its input,
the same code that `strategist.py case` runs for these operations. Run with
`python3 -B -m council.mcp_server` from the checkout (or with PYTHONPATH set to it).
"""
import json
import sys

from . import cli, series
from .policy import bounded, encode_result, unique_pairs

# Tool name -> (callable, one-line purpose and required fields). See docs/analysis.md,
# docs/cash.md, docs/evidence.md and docs/source-review.md for complete field rules.
TOOLS = {
    "cash": (cli.calculate, "Dated cash replay in whole rials. Fields: opening_at, as_of, unit (rial|toman), opening, floor, rials_per_toman, obligations[{id, unit, total, events[{id, at, amount, stage: settlement|projected|quote|contract|invoice|acceptance}]}]. Only settlement moves cash; at must be after opening_at, settlement on or before as_of, projected after it."),
    "information": (cli.information, "Value of one binary test under risk neutrality. Fields: unit, prior, positive_if_strong, positive_if_weak, strong_payoff, weak_payoff, test_cost, delay_cost, optional loss_limit. Decimals as quoted strings."),
    "compare_rates": (cli.compare_rates, "Pooled versus standardized conversion rates (Simpson check). Fields: assignment (selected|randomized|unknown), groups[{name, weight, offer:[successes, trials], baseline:[successes, trials]}]."),
    "partnership": (cli.partnership, "Fixed fee, contingent rebate and the partner's risk-neutral best response after signing. Fields: unit, owner_margin, partner_margin (per paid account), owner_cost, fee, rebate, threshold (paid count earning the rebate), owner_outside, partner_outside, responses[{name, cost (partner effort cost), outcomes[{paid, probability}]}], optional fee_direction (partner_pays|owner_pays)."),
    "capacity": (cli.capacity, "Monthly onboarding under recurring support load. Fields (whole numbers): hours, fixed, onboarding (hours per new account), support (monthly hours per existing account, from next month), active, target, months."),
    "calendar": (cli.calendar, "Overlap of required and protected intervals. Fields: required[{start, end}], protected[{start, end}], optional travel_minutes. Timestamps ISO 8601 with offset."),
    "timeline": (cli.timeline, "One ordered commitment chain at one site. Fields: steps[{id, site, start, end}], sites[]."),
    "regret": (cli.regret, "Minimax regret among options within a loss limit. Fields: unit, loss_limit, options{name: {payoffs{state: value}, optional timing{signal_day, lead_days, deadline, late_payoffs{state: value}}}}."),
    "coverage": (cli.coverage, "Coverage gate for a decision map. Run it before answering a consequential question. Fields: as_of (YYYY-MM-DD), drivers[{id, question, max_age_days, decisive}], claims[{driver, observed (YYYY-MM-DD, the date the figure describes, converted from the original calendar), family (the original source, counted once however many outlets repeat it), confidence: high|medium|low, url (the page), opened (true only when the page was read; false for a search snippet, which is not counted)}]. Returns each driver as covered, stale, single_source or missing, the gaps to research and ready=true only when every decisive driver has current evidence from two independent families."),
    "scenarios": (cli.scenarios, "Options across named futures in nominal and real money, from monthly cash flows. Use it instead of judgmental payoffs. Fields: unit, inflation_annual (decimal fraction, e.g. \"0.45\"), opening_cash, floor, worlds{name: probability, summing to 1}, options{name: {world: [monthly net flow, month 0 first]}}. Returns per option and world the nominal and real totals, lowest cash and the month the floor is breached, expected real value, regret, and the options that never breach the floor, keep a real gain in every world and have least regret."),
    "series_stats": (series.series_stats, "Indicators computed from a price or data series (oldest first): SMA 20/50/100/200 and distance, MACD, RSI(14), Bollinger, z-score, ATR(14) if high and low are given, returns, annualized volatility, percentile rank, drawdowns. Fields: close[], optional high[], low[], periods_per_year (252 days, 52 weeks, 12 months). Compute here instead of quoting a third party's indicator values."),
    "touch_probability": (series.touch_probability, "Chance a price touches a level within N trading days and the one-sigma range, from spot, level, volatility_annual (decimal) and days. Driftless lognormal; real tails are fatter."),
    "analogues": (series.analogues, "Past episodes matching a condition and what followed. Fields: close[] (at least 60, oldest first), optional dates[], horizon (periods), condition with keys rsi_below, rsi_above, below_sma, above_sma, return_below_pct, return_above_pct (over return_window, default 20), drawdown_below_pct. Returns episode count, mean, median, positive share, worst and best forward returns."),
    "correlation": (series.correlation, "Correlation of two aligned series (on log returns by default). Fields: a[], b[], optional returns true|false."),
    "ach": (series.ach, "Analysis of competing hypotheses (Heuer). Fields: hypotheses[2-12 names], evidence[{id, weight (0-5, higher for stronger rung and reliability), scores{hypothesis: CC|C|N|NA|I|II}}]. Ranks hypotheses by weighted inconsistency and separates diagnostic from non-diagnostic evidence."),
    "composite": (series.composite, "Lens scorecard: weighted signal and agreement per horizon. Fields: lenses[{name, weight (0-10, justified by track record or evidence), confidence high|moderate|low, scores{horizon: -2..2}}]. Returns signal, agreement and dissenting lenses per horizon."),
    "evidence": (cli.assess, "Status of one claim from declared sources, counting each origin family once. Fields as in docs/evidence.md (claim, as_of, scope, jurisdiction, unit, stage, period, sources[])."),
    "research_plan": (cli.research_plan, "Bilingual search prompts for a claim. Fields: subject_fa, subject_en, topic (settlement|service|trading|filing|band|identity), period. Runs no search."),
    "report_growth": (cli.report_growth, "Comparable growth after exclusions and coverage checks. Fields as in docs/source-review.md."),
    "quote_review": (cli.quote_review, "Executable price from a signed quote or checkout. Fields as in docs/source-review.md."),
}
# Required top-level fields per tool, advertised in each input schema.
REQUIRED = {
    "cash": ["opening_at", "as_of", "unit", "opening", "floor", "rials_per_toman", "obligations"],
    "information": ["unit", "prior", "positive_if_strong", "positive_if_weak", "strong_payoff",
                    "weak_payoff", "test_cost", "delay_cost"],
    "compare_rates": ["assignment", "groups"],
    "partnership": ["unit", "owner_margin", "partner_margin", "owner_cost", "fee", "rebate", "threshold",
                    "owner_outside", "partner_outside", "responses"],
    "capacity": ["hours", "fixed", "onboarding", "support", "active", "target", "months"],
    "calendar": ["required", "protected"],
    "timeline": ["steps", "sites"],
    "regret": ["unit", "loss_limit", "options"],
    "coverage": ["as_of", "drivers", "claims"],
    "scenarios": ["unit", "inflation_annual", "opening_cash", "floor", "worlds", "options"],
    "series_stats": ["close"],
    "touch_probability": ["spot", "level", "volatility_annual", "days"],
    "analogues": ["close", "horizon", "condition"],
    "correlation": ["a", "b"],
    "ach": ["hypotheses", "evidence"],
    "composite": ["lenses"],
    "evidence": ["claim", "as_of", "scope", "jurisdiction", "unit", "stage", "period", "sources"],
    "research_plan": ["subject_fa", "subject_en", "topic", "period"],
}
EXAMPLES = {
    "cash": ' Example: {"opening_at":"2026-12-19T00:00Z","as_of":"2026-12-19T00:01Z","unit":"rial",'
            '"opening":300,"floor":0,"rials_per_toman":10,"obligations":[{"id":"invoice","unit":"rial",'
            '"total":400,"events":[{"id":"paid","at":"2027-02-08T12:00Z","amount":400,"stage":"projected"}]},'
            '{"id":"costs","unit":"rial","total":-100,"events":[{"id":"jan","at":"2027-01-19T12:00Z",'
            '"amount":-100,"stage":"projected"}]}]}. Outflows are negative totals with negative events; '
            'event amounts must sum to the obligation total or the schedule is reported incomplete.',
}
PROTOCOL = "2024-11-05"


def call(name, arguments, tools=None):
    tools = TOOLS if tools is None else tools
    if name not in tools or not isinstance(arguments, dict):
        raise ValueError("Unknown tool or arguments")
    request = dict(arguments, op=name)
    bounded(request)
    return tools[name][0](request)


def handle(message, tools=None, required=None, server="council"):
    tools = TOOLS if tools is None else tools
    required = REQUIRED if required is None else required
    method, ident = message.get("method"), message.get("id")
    if ident is None:
        return None  # Notifications such as notifications/initialized need no reply.
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                  "serverInfo": {"name": server, "version": "1"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [{"name": name, "description": text + EXAMPLES.get(name, ""),
                             "inputSchema": {"type": "object", "additionalProperties": True,
                                             "required": required.get(name, []),
                                             "properties": {field: {} for field in required.get(name, [])}}}
                            for name, (_, text) in tools.items()]}
    elif method == "tools/call":
        params = message.get("params") or {}
        try:
            output = encode_result(call(params.get("name"), params.get("arguments") or {}, tools))
            result = {"content": [{"type": "text", "text": output}], "isError": False}
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            # Return the field contract so the caller can correct the request and call again.
            hint = (tools[params.get("name")][1] + EXAMPLES.get(params.get("name"), "")
                    if params.get("name") in tools else "Unknown tool.")
            result = {"content": [{"type": "text", "text": f"Rejected input: {exc}. Expected: {hint} "
                                   "Correct the fields and call again."}], "isError": True}
        except Exception as exc:  # one bad request must not end the server loop
            result = {"content": [{"type": "text", "text": f"Tool failed: {type(exc).__name__}: {str(exc)[:300]}"}],
                      "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": "Method not found"}}
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def main(stdin=sys.stdin, stdout=sys.stdout, **server):
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line, object_pairs_hook=unique_pairs)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            reply = handle(message, **server) if isinstance(message, dict) else None
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


if __name__ == "__main__":
    main()
