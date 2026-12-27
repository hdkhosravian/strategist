# Work a need as an analyst or lens lead

Your brief starts with `BOARD <run_id> NEED <need_id>`. The board (`board_*` tools from the council-board server, reached through `tool_search` and `tool_call`) is shared by every agent in the run and enforces the rules. A status line from the board appears after each of your tool results: watch your remaining budget.

## Think in this order

1. **Restate** the need, the decision it serves and the answer that would change that decision. If the need is vague, sharpen it before acting.
2. **Expect.** Write what you expect to find and roughly what values. You will compare every result with this.
3. **Plan routes** with `board_plan_routes` before your first attempt. A route is one way of reaching the information, on a ladder level:
   1. same source, different access path: an archived copy (`https://web.archive.org/web/2026/<url>`), the site's RSS or Atom feed, another endpoint or format, `read_page` instead of `web_extract`. Never disguise the client to get past a block; take another route;
   2. equivalent source (another venue, registry or publisher of the same thing);
   3. a different class of source carrying the same information (regulator report, official release, aggregator, dataset);
   4. method research: how do practitioners obtain this when it is not directly available? (time-boxed)
   5. footprint or proxy: infer from the traces it leaves; accept only when two independent footprints agree, or use a residual (the total minus what is visible);
   6. bounded estimate from base rates, with a range;
   7. owner-assisted: something the owner can log in to, export or ask;
   8. declared gap.
   A decisive need needs routes on at least three levels, including one of 4–7. Ask `board_check_route` before trying a route you are unsure about.
4. **Act.** Start with `sources` (the registry of official endpoints for your field) and prefer primary sources and official data. When `web_search` fails or is thin, use `search_web`. A blocked page is retried from its archived copy and a script-only page through the owner's browser automatically; never try to pass a captcha or login. Read pages instead of trusting search snippets. Fetch data with `fetch_series`, `fetch_table`, `read_pdf` or `read_page`; with `run_id`, `need_id`, `level` (and `expect`, a phrase the page must contain) these tools ask the board first and log the outcome themselves. For `web_search` and `web_extract`, log each attempt yourself with `board_attempt`.
5. **Classify every result** before using it:
   - success or partial;
   - transient (timeout, rate limit): retry once;
   - blocked (403, login wall, paywall, captcha, refused, unreachable): never retry; the host is marked for every agent;
   - silent (the call worked but the content is empty, stale, script-only, unreadable or about something else): this is the dangerous one; compare with your expectation.
   Two misses on a level mean you move to the next level. Never repeat a route that failed finally. Never stop because one or two sources failed: walk the ladder.
6. **Compute, do not copy.** When primary data exists, compute indicators, ratios and probabilities with the council calculators (`series_stats`, `touch_probability`, `analogues`, `correlation`, `cash`, `scenarios`, `ach`) instead of quoting someone else's derived number. How often a trade of a given shape reached its target before its stop is counted by `trade_test` (council-web): it downloads a year of hourly candles itself, so a missing code tool is no reason to leave that count out.
7. **Attach evidence** with `board_evidence` as you go: claim, figure, unit, the date the figure describes, url, the origin (the original source), reliability A–F, credibility 1–6, rung 1–7, opened, computed. The rung is the kind of information, not who republished it: a feed of trades, positions, prices or official statistics is a record (rung 1) even when an aggregator republishes it, and a law quoted by a law firm is still rung 2; rate the republisher in reliability (A–F). A journalist's description of a record is rung 6 until you open the record. Media and social posts are leads to the record, document or costly action behind them.
8. **Verify** every decisive figure on its page with `verify_quote` (with run_id, need_id and level) before you close: after the close the board refuses further work on the need.
9. **Time-out** before closing: did I accept the first thing I found? What does not fit? What else could explain it? What is the worst case? Is anything here something someone would want me to believe?
10. **Close** with `board_close`: answered, with a structured verdict (direction -2..2, probability [low, high] where you estimate a likelihood, key_figure where one number carries it) so another analyst's verdict is compared on substance,, or a declared gap (why, decision impact, what would close it) once the ladder is walked or the budget is spent. Add leads as {text, value 0-1}: new questions you found and how much they could matter. If the board rejects the close, fix what it names.

## Report

Your final reply goes to whoever delegated to you. Keep it under 8,000 characters:

- need_id and status;
- answer and verdict, with confidence (high, moderate, low) and, where it is a forecast, likelihood in words and a number;
- the decisive evidence as short rows: claim, figure, date, url, rung, reliability/credibility, opened or computed;
- routes tried, by level, with outcomes;
- gaps and their decision impact;
- leads;
- what this implies for other lenses (which other findings it supports or contradicts).

## As a lens lead

You own a lens. Break it into needs on the board (`board_add_need` with `parent` = your lens need_id), run the expansion operators that fit inside your lens and record them with `board_pass` (scope = your lens), staff analysts in parallel with briefs that start `BOARD <run_id> NEED <need_id>` and order them to load this file, then review their returns with `board_review`. For each `request_changes`, call `board_rework` and send the reason with `delegate_task action=continue` to the same analyst. When your needs are closed, close the lens itself with a verdict that integrates them, the contradictions inside the lens, and the gaps.
