"""Stdio MCP server for the investigation board (council.board). Run: python3 -B -m council.board_mcp

Every agent in a deep run shares one board through these tools. The rules (escalation ladder, no repeated
routes, circuit breakers, budgets, evidence strength, stop rule) are enforced by the board, not by prompts.
"""
from . import board, mcp_server

RUN = "run_id (from board_start)"
NEED = "need_id"


def _tool(action):
    def call(request):
        return board.handle(action, {k: v for k, v in request.items() if k != "op"})
    return call


SPECS = {
    "board_start": ("start", ["question", "resolution", "tier"],
                    "Open a board for one investigation. Fields: question; resolution (exactly what counts as the "
                    "answer and by when, e.g. 'US or Israeli strike on Iranian territory acknowledged by either "
                    "government before 2027-03-31'); tier quick|standard|deep (deep for forecasts, diagnoses, "
                    "disputes, 'deep' or 'all angles' requests and anything with many interacting factors); optional "
                    "deadline_minutes. Returns run_id, the 8-level escalation ladder, the 7 evidence rungs, the 12 "
                    "expansion operators, hosts known to block and lessons from similar past runs."),
    "board_add_need": ("add_need", ["run_id", "title", "question", "serves", "changes_if", "decisive", "value", "uncertainty"],
                       "Add an information need (not a fetch task). Fields: run_id; title; question; serves (the "
                       "decision it informs); changes_if (which answer would change that decision); decisive "
                       "true|false; value 0-1 (how much the answer could move the decision); uncertainty 0-1; "
                       "optional parent (need_id of the lens it belongs to), kind lens|need|check, operator (which "
                       "expansion operator produced it), owner. Returns need_id, its attempt budget (scaled to value "
                       "of information) and routes that worked for similar needs before."),
    "board_plan_routes": ("plan_routes", ["run_id", "need_id", "expectation", "routes"],
                          "Before the first attempt on a need: write what you expect to find and your routes. "
                          "routes[{level 1-8, signature (host such as cftc.gov, or method:<name>), description}]. "
                          "Levels: 1 same source other access path, 2 equivalent source, 3 different class of source, "
                          "4 method research, 5 footprint or proxy, 6 bounded estimate, 7 owner-assisted, 8 declared "
                          "gap. A decisive need needs at least three levels including one of 4-7. Warns about hosts "
                          "known to block."),
    "board_check_route": ("check_route", ["run_id", "need_id", "level"],
                          "Ask before trying a route (url or signature, level). Refuses a route already tried with a "
                          "final outcome, a route that failed transiently twice, a host known to block, a level that "
                          "already missed twice, or a spent budget, and names the next ladder level."),
    "board_attempt": ("attempt", ["run_id", "need_id", "level", "outcome"],
                      "Log every route you tried (url or signature, level, outcome, optional expected_match and note). "
                      "outcome: success | partial | transient (timeout, rate limit: one retry allowed) | blocked "
                      "(403, login, paywall, refused, unreachable: never retry) | silent (the call worked but the "
                      "content was empty, stale, unreadable or about something else). Two misses on a level mean "
                      "shift to the next level. Returns the remaining need and run budget and the next level."),
    "board_evidence": ("evidence", ["run_id", "need_id", "claim", "origin", "reliability", "credibility", "rung", "opened"],
                       "Attach one piece of evidence. "+'Rung is the kind of information, not who republished it: a data feed of trades, positions, prices or official statistics is a record (rung 1) even when an aggregator republishes it, a law is rung 2 even when a law firm quotes it; rate the republisher in reliability. '+"Fields: claim; optional figure, unit, observed (date the figure "
                       "describes), url; origin (the original source, so repeats of one origin count once); "
                       "reliability A-F and credibility 1-6 (rated separately; F and 6 = cannot be judged); rung 1 "
                       "record or measurement, 2 binding document, 3 costly action, 4 on-record statement by a decision "
                       "maker, 5 analysis by a source with a track record, 6 media report, 7 social or anonymous; "
                       "opened true only if you read the page; computed true if you calculated it from primary data."),
    "board_close": ("close", ["run_id", "need_id", "status", "owner", "answer", "confidence", "timeout"],
                    "Close a need. status answered|gap|unreachable; owner (your analyst name); answer; optional short "
                    "verdict (for comparing independent analysts) and likelihood; confidence high|moderate|low; "
                    "timeout{first_idea_accepted, what_does_not_fit, alternatives, worst_case} (the diagnostic "
                    "time-out); for a gap also gap{why, decision_impact, would_close}; optional leads[] (new questions "
                    "you found, as text or {text, value 0-1}); for answered needs a structured verdict: direction -2..2 "
                    "(against..for the resolution or decision), probability [low, high] and key_figure where it "
                    "applies, so independent verdicts are compared on substance, not wording. Rejected if: no route plan; answered without opened or computed evidence; a decisive "
                    "need without a rung 1-4 reliable source or two independent origins; a gap declared before the "
                    "ladder was walked (including method research, footprint or estimate) unless the budget is spent. "
                    "In deep runs a decisive need needs two independent analysts; differing verdicts open a "
                    "contradiction."),
    "board_rework": ("rework", ["run_id", "need_id", "reason"],
                     "Supervisor: reopen a need with the reason (at most twice), adding budget. Then send the reason "
                     "to the same analyst with delegate_task action=continue."),
    "board_drop": ("drop", ["run_id", "need_id", "reason"],
                   "Retire a non-decisive need on purpose with the reason (merged, out of scope, superseded). Every "
                   "need must end answered, as a gap or dropped before the run can stop."),
    "board_link": ("link", ["run_id", "source", "target", "relation", "note"],
                   "Record that one need's finding supports, contradicts or depends on another's."),
    "board_resolve": ("resolve", ["run_id", "link_id", "outcome", "resolution"],
                      "Close a contradiction after cross-examination: outcome resolved|open (open = stated dissent)."),
    "board_pass": ("pass", ["run_id", "kind"],
                   "Record an expansion pass (kind expansion, operator one of practitioner_method, actors, mechanism, "
                   "adjacency, footprints, time, information_environment, strategy, rules_constraints, disagreement, "
                   "surprise, negative_space; scope root or a lens need_id) or an audit pass (kind audit), with "
                   "added_need_ids. A pass that adds nothing must list in considered[] at least three specific angles "
                   "examined and why each is covered or irrelevant. The board will not stop while the root expansion "
                   "is thin. Saturation = every operator ran at the root and the latest expansion and audit "
                   "added no decisive need."),
    "board_use_lead": ("use_lead", ["run_id", "lead_id", "outcome"],
                       "Mark a lead (a question an analyst found) as turned into a need or dismissed, with the reason."),
    "board_snapshot": ("snapshot", ["run_id", "answer"],
                       "Save the current best answer (the anytime answer). Do this after the breadth pass and after "
                       "each later round."),
    "board_review": ("review", ["run_id"],
                     "Supervisor rubric over closed needs (optional need_id): reports missing route plans, snippet "
                     "evidence, media-only support, copied derived figures, single origins, gaps without method "
                     "research, perfunctory time-outs and broken route rules, with accept or request_changes."),
    "board_status": ("status", ["run_id"],
                     "Board state: needs by status, open decisive needs, contradictions, unused leads, unexpanded "
                     "lenses, blocked hosts, budget and deadline, saturation, and can_stop with the blockers. The "
                     "chair may not write the final answer until can_stop is true."),
    "board_finish": ("finish", ["run_id", "lessons"],
                     "Finish the run when can_stop is true. lessons[]: what worked, what failed, which sources and "
                     "routes to prefer or avoid next time (kept for future runs)."),
    "board_export": ("export", ["run_id"], "The board as a readable map (markdown)."),
    "board_analysis": ("analysis", ["run_id", "kind", "title", "body"],
                       "Record a cross-need analysis: kind scout, actor_desk, backcast, integrator, deception, red_team, "
                       "cross_examination, scorecard, hypotheses, forecast_inputs, owner_request or answer_check; body as "
                       "text or JSON."),
    "board_forecast": ("forecast", ["run_id", "event", "probability", "due", "criteria"],
                       "Log a dated forecast (probability 0-1, due YYYY-MM-DD, criteria that make it true) for automatic "
                       "scoring later. The owner consented to automatic logging of the council's forecasts."),
    "board_score_forecast": ("score_forecast", ["forecast_id", "outcome"],
                             "Score a forecast that can now be judged: outcome true or false. Returns its Brier score."),
    "board_calibration": ("calibration", [],
                          "Track record: scored forecasts, mean Brier, calibration buckets and forecasts now due for "
                          "scoring."),
    "board_lens_library": ("lens_library", ["field"],
                           "Lenses used for a field in earlier runs (optionally save[] new ones) so reruns start from "
                           "the same map."),
}
TOOLS = {name: (_tool(action), text) for name, (action, _, text) in SPECS.items()}
REQUIRED = {name: fields for name, (_, fields, _) in SPECS.items()}

if __name__ == "__main__":
    mcp_server.main(tools=TOOLS, required=REQUIRED, server="council-board")
