# Chat frontend

A browser chat for the strategy council, built from existing parts:

```text
browser → Open WebUI (127.0.0.1:3000) → council relay (127.0.0.1:8643) → Hermes API server
(127.0.0.1:8642, strategy-council skill, calculators, web research, workers) → Claude Code shim
(127.0.0.1:8787) → headless Claude Code
```

[Open WebUI](https://github.com/open-webui/open-webui) is the frontend Hermes documents for its OpenAI-compatible API server. It runs as one container and keeps chat history in a Docker volume. LibreChat needs a database and more setup, LobeChat and NextChat have no Hermes guide, and the Hermes web dashboard is deprecated.

## Use

```sh
tools/webui/start.sh     # then open http://127.0.0.1:3000
tools/webui/stop.sh
```

Requirements: Hermes v1.0.4 (`hermes`), Node, Docker, the `claude` CLI signed in, Python 3.10 or newer.

The first start adds these to the profile (`~/.hermes-strategist`) if they are missing: the shim model route (Opus as chair, Sonnet for analysts through `delegation.model`), the council calculators (`mcp_servers.council`), `skills.auto_load: [strategy-council]`, `platform_toolsets.api_server: [skills, delegation, mcp-council]`, and a random `API_SERVER_KEY` in the profile's private `.env`. It then starts the shim, `hermes gateway run` and the `strategist-webui` container.

In the UI choose the model **hermes-agent**. Write in Persian or English. A simple question takes roughly 20–90 seconds. A full council turn with research and analysts takes several minutes and many model calls.

## Seeing the team work

The relay (`tools/webui/relay.py`) turns Hermes's hidden activity into chat content while a turn runs:

- what the chair reads and searches (`📚` references, `🔍` web searches, `🧮` calculators);
- each delegation round with the analysts dispatched in parallel, and each one finishing;
- every analyst's full findings in a collapsible block, taken from that worker's own session;
- then a rule and the chair's answer.

The analyst panels are wrapped in invisible marker characters and removed from the history before the next turn, so the model is not fed its own progress log.

## Standing permissions

`~/.hermes-strategist/webui-standing.md` is sent as a system message with every chat turn. The first start creates it with: public web research with generic queries only, delegation to workers with a sanitized brief, calculators for arithmetic, and advisory work only. With these in place the chair works first and reports findings instead of asking for permission. Edit or delete the file to change that; remove `web` from `platform_toolsets.api_server` in the profile to switch web research off.

## What the chair can do here

Skills, public web research, delegated analysts (up to five in parallel and 24 per run), the council calculators (including the coverage gate and the `scenarios` comparison in real money) and `verify_quote`, which fetches a source page from this machine and checks that a quoted figure is on it. On a consequential decision it follows `references/method.md` in two stages: a first take with three to five decisive questions in a few minutes, then, after your answers or "proceed", the full council, which can take 15–30 minutes and several dozen model calls. Challenger briefs tagged `[council-reviewer]` run on Opus, and the shim sends the chair back if it tries to finish the full council without the coverage gate, the scenarios comparison or the challenge. It asks its questions as ordinary chat text: the interactive `clarify` tool is left out because it waits for an answer the API path cannot deliver and stalls the turn. It has no terminal, file or browser tools. The private journal is not reachable from the chat; use `python3 strategist.py case` and `advise` for that.

## Limits

- Web research without asking is a trade-off. Pages and search results are untrusted text, and a prompt rule cannot fully stop a manipulated agent from requesting a crafted URL. The relay escapes HTML and turns markdown images into plain links in everything it renders, so a page cannot make the browser fetch an address by itself. For sensitive cases remove `web` from `platform_toolsets.api_server` or delete the web line from `webui-standing.md`.
- While the gateway runs, `start.sh` keeps the Mac awake with `caffeinate`; a sleeping Mac freezes a council turn until its run budget expires.
- Everything binds to `127.0.0.1`. Open WebUI runs with login disabled (`WEBUI_AUTH=false`), so do not publish port 3000.
- Prompts go to Anthropic through Claude Code and count against the Claude Code allowance. Hermes also adds its own system prompt, which includes absolute profile paths.
- Open WebUI's title, tag, follow-up and autocomplete generation are switched off because each would trigger a full council turn. Open WebUI stores these settings in its volume after the first launch; change them later in its admin settings, or remove the volume with `docker rm -f strategist-webui && docker volume rm strategist-webui` to start fresh.
- Chat history lives in Open WebUI's volume and in Hermes session storage, separately from the journal.
- Override ports or image with `SHIM_PORT`, `RELAY_PORT`, `UI_PORT`, `WEBUI_IMAGE` and the profile with `STRATEGIST_HOME`.

## Deep investigations and test mode

Deep questions (forecasts, diagnoses, disputes, markets, geopolitics, "examine deeply" or "from every angle") run on the investigation board: `council-board` (`python3 -B -m council.board_mcp`) holds every need, route, attempt, piece of evidence and verdict in `~/.hermes-strategist/board/board.sqlite3` and enforces the escalation ladder, budgets and the stop rule. The chat shows a live board line and, at the end, the board map. Delegation runs at depth 2 so lens leads can staff their own analysts.

Test mode runs every role on one cheaper model:

```sh
SHIM_FORCE_MODEL=sonnet SHIM_EFFORT=medium SHIM_DUMP_DIR=/path/to/dumps tools/webui/start.sh
```

`SHIM_FORCE_MODEL` replaces every requested model (haiku drops tool calls in multi-step work; sonnet at medium effort is the cheapest that follows the protocol), `SHIM_EFFORT` sets the CLI effort, and `SHIM_DUMP_DIR` keeps one owner-only file per model call (prompt, offered tools, reply) for auditing how each agent reasoned. `python3 tools/eval/board_metrics.py RUN_ID --case war --answer answer.md` reports board behaviour and a blind checklist coverage score against `tools/eval/benchmarks.json`.

### Engine, browser and forecast log

For deep questions the chair starts the engine (`engine_start`, then `engine_wait`): the investigation loop runs in code on the board and calls the model only for small checked steps, so it keeps working with weaker models. The engine writes progress to `~/.hermes-strategist/board/runs/<job>.engine.json` and the answer to `<run>.answer.md`. Files you drop in `~/.hermes-strategist/inbox/<run_id>/` are read in the next round. Script-rendered pages are read through your installed browser, headless, with an empty temporary profile; every connection goes through a loopback proxy that refuses private addresses, and a captcha or login is treated as a block. The council's forecasts are logged on the board and scored with `board_score_forecast`; `board_calibration` shows the track record.

### Interruptions and limits

An engine job runs outside the chat, so closing the browser or a dropped request does not stop it. If Claude Code hits a usage limit, the login expires or the shim is restarting, the engine pauses (checking every two minutes, up to six hours by default: `COUNCIL_PAUSE_MAX`, `COUNCIL_PAUSE_STEP`) and then continues the same step; paused time is added to the run's deadline. A job whose process stopped can be continued with `engine_resume(run_id)`; `engine_jobs` lists recent jobs. If the organization's access to a model is suspended ("is suspended for this organization until ..."), the shim sends that model nothing until the stated time and the engine waits for it; logging in again does not help. After three safeguard refusals from one model within ten minutes the run stops and waits for your decision instead of sending more. A stopped or crashed run keeps its finished needs, evidence and scores, and `start.sh` continues the newest unfinished run of the last 24 hours by itself under the same job id (not one stopped by refusals). At most three Opus calls run at once (`SHIM_MAX_OPUS`); more are queued. Each run has a model-call budget (quick 150, standard 500, deep 1100); at 85 % it stops second opinions and wraps up. Page fetches run in parallel, with a 15-second timeout (`COUNCIL_FETCH_TIMEOUT`).

### Checks on the advice

The engine checks its own advice with these steps. They are tested with a fake model only; whether they improve answers is not measured yet.

- Before the research it writes down what a well-read adviser would say anyway. The writer, the seats and the analysts do not see that text. After the research a finding is called new only when that text does not hold it, a fact of the case carries it, it changes something in the decision, and it would not be just as true of somebody else. "Nothing new" is a valid result. A quick run skips this.
- The kind of question (a diagnosis, a dispute, a matter of timing and so on) can add research moves. It never removes a step.
- Each warning sign carries the act that follows, the chance of a false alarm and what makes the act happen. The chair is asked once more when an act is missing.
- Up to three figures that nearly turn the case are read on their page a second time by a reader who is not told the first figure. A difference is shown and never applied. Your own files and measured series are not read again, and a second reader can make the same mistake as the first.
- A reader who sees only the answer says what they would do on that basis. What they cannot find goes back to the editor.
- At the end the advice is stored as it was given (kind `frozen`), with its signs, assumptions and the version of the code. `engine_jobs` lists signs whose date passed in the last 60 days, at most five. Only dates written as YYYY-MM-DD are seen, and nothing records that you were already asked.

### Questions to the owner

The engine does not stop to ask. A run keeps each thing only you can supply as a point, asks the few that would change the advice, goes on under a stated assumption, and ends the answer with at most five of them.

- `questions` (on `engine_start` and `owner_cards`) is your wish about being asked: `vital` (default: at most three cards before a run, two during it), `more` (five and three) or `never` (none; assumptions are stated). Say it to the chair in your own words.
- `owner_cards` checks the chair's cards before you see them: each is one question with two to four answers and the advice each leads to, the first being the chair's assumption. Reply with the letters, or with "proceed".
- `engine_answer(run_id, answers=[{"point_id": 12, "choice": 1}])`, or `"text"` in place of `"choice"`, passes on what you wrote. A working run reads it at the start of its next round and once more before it concludes; when it comes later, `engine_wait` says at the end that the answer still has to be used. A finished run is revised under a new job. While the run works the ids are those of `cards`; once it is done they stand in `open_points`. `answers=[]` restarts a revision that was cut off, uses an answer that came too late for the text, and writes an answer whose writing step failed.
- The live board line adds `questions: N raised, N settled without you, N assumed, N for you` once a run has raised a point.

`python3 -B tools/eval/desk_replay.py` counts, for each stored run, what was asked of you and how much the desk would show. It reads the board read only and prints ids and counts.

To use new code after an update, run `tools/webui/stop.sh` and then `tools/webui/start.sh`: this restarts the Hermes gateway (which runs the `council-board` and `council-web` servers) and the relay, and refreshes the chair's instructions. A new engine job starts from the current code by itself; one already running keeps the old code. `start.sh` also continues an unfinished deep run of the last 24 hours, which makes model calls.
