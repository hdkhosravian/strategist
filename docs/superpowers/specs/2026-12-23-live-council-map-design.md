# Live council map: design

Status: proposed on 2026-12-23. The owner saw a first mockup and asked for a more striking view, easier inspection of the data, and a design that leaves room for talking with agents later. A second mockup ("the chamber", described under The screen) waits for the owner's approval. Nothing is built yet.

## Intent

The owner asks a question in Open WebUI and then waits, sometimes for ninety minutes. Today the chat shows lines of text: "39 needs, 21 answered, attempts 233/700". The owner wants to see the council at work instead: a living graph, attractive and animated, in which the agents can be seen working, and in which any agent or item can be clicked to read what it did.

The reference picture is a force-directed graph on a dark background, with coloured clusters and a legend of clusters with counts and checkboxes.

## What exists today

- `tools/webui/relay.py` sits between Open WebUI and Hermes on 127.0.0.1:8643. It already follows a run and writes progress lines into the chat. It is standard library only.
- The board (`~/.hermes-strategist/board/board.sqlite3`, WAL mode) holds every step of a deep run, and almost every row has a time stamp: needs (`created`, `closed`), attempts (`at`), evidence (`at`, `by`), verdicts (`at`, `owner`), passes (`at`), analyses (`at`). The engine's progress file (`job-*.engine.json`) holds the phase, the round and the number of model calls.
- Measured on the stored gold run (`run-580ba707c8`, 83 minutes): 9 lenses, 39 needs, 151 hosts of which 44 served two or more needs, 699 attempts (34 blocked, 25 transient), 2,377 evidence rows (143 computed), 56 verdicts by three owners, 30 passes, 50 analyses of 14 kinds, 2 contradictions. The busiest minute had 52 rows: less than one event a second.
- Open WebUI here is version 0.14.3. A chat message can carry `embeds`, which are drawn in a sandboxed frame (`allow-scripts allow-downloads allow-popups`, 300 px high at first). Only a tool or a function inside Open WebUI can attach one; a plain model backend, which is what the relay is to Open WebUI, cannot. A frame written into the message text is not drawn (only YouTube is).

Two consequences shape the design:

1. The board is already a log of timed events. A finished run can be played back as the same animation that a live run shows. Live view and replay are one feature, and the whole thing can be built and judged without a single model call.
2. The graph cannot simply be "added to Open WebUI" from outside. It has to be a page of its own that Open WebUI frames.

## Goals

- At a glance: which phase the run is in, what is being worked on now, what is blocked, how much budget is left.
- Click any agent, question, source or analysis and read its real work.
- Attractive enough to enjoy watching, and to record a replay of.
- Costs no model calls, and reads only: the run does not depend on the viewer and is not slowed by it.

## Non-goals in the first version

- Steering or stopping a run from the graph.
- Sending a message to an agent, or answering an agent's question, from the view. The view is shaped for it from the first version (see Talking with agents), but nothing is sent.
- Turns that the chair answers without the engine (chair and delegated workers only). They have far fewer items; they come after the engine view works.
- A phone layout, comparing two runs, editing anything.

## Anti-goals

- Motion that stands for nothing. Every animation is one real row of the board. When nothing happens, the graph only drifts slowly. A graph that looks busy while the run is stuck would hide exactly what the owner needs to see.
- The owner's question, files or findings leaving the machine, or being readable by another web page open in the same browser.
- The page loading anything from the internet (fonts, libraries, trackers).

## The graph

### What the nodes are

The research is the ground, and the agents are the actors who move on it.

| Node | Source in the board | Look |
|---|---|---|
| The question | `runs` | One bright core in the centre. Becomes "the answer" when the run ends. |
| Lens | `needs.kind = 'lens'` | First ring. Each lens has one colour; its needs and sources take that colour. Label always shown. These are the "communities" of the legend. |
| Need (a question researched) | `needs.kind = 'need'` | Second ring. Size by `decisive` and `value`. Fill shows the state: hollow is open, breathing is being worked on, solid is answered, dashed and dim is a gap, crossed is dropped. Brightness shows confidence. |
| Source (a host) | `attempts.host` | Small dots around the needs that used it. A host used by several needs sits between them, so shared sources show as bridges. A blocked host is a hollow red dot. |
| Agent | `evidence.by`, `verdicts.owner`, `analyses.kind` | A hexagon with a name, on an outer orbit: analyst A, analyst B, lens lead, red team, scout, the actor desks, the committee seats, calculator, writer, editor. |
| Analysis | `analyses` | Diamonds near the centre: team, hypotheses, scorecard, case model, red team, positions, objections. |

Evidence rows are not nodes: there are thousands. Each one is a spark.

### What moves, and what it means

| Motion | Row behind it |
|---|---|
| A new need buds from its parent with a short bloom, tagged with its operator | a `needs` row; a `passes` row for the wave |
| A ring spreads from a need | an attempt that is a search |
| A beam from the agent to a host | an attempt that reads a page |
| The beam flashes red and jumps to another host | outcome `blocked`, `transient` or `silent`, then the next rung of the ladder (`level`) |
| A spark travels from the host to the need, and the need grows a little | an `evidence` row; from the calculator when `computed = 1` |
| A tether from an agent to a need | from that agent's first evidence on the need until its verdict |
| A second tether in another colour | a second verdict by another owner (second opinion) |
| The need turns solid, or dim and dashed | a `verdicts` row; `needs.status` |
| A red zigzag between two needs | a `links` row with `contradicts` |
| The seats gather around the centre, arcs between them | analyses `position`, `objection`, `final_position` |
| The red team's beams hit the centre | analysis `red_team`, evidence by `red-team` |
| Everything pulses inward once and the core becomes the answer | the engine's phase `done` |

### The screen

```
┌───────────────────────────────────────────────────────────────┬──────────────┐
│ ● measure ─ ● map ─ ◉ research, round 2 ─ ○ meeting ─ ○ write │ LENSES       │
│ 47:12 of 90 min · calls 310/900 · reads 233/700 · 21/46 done  │ ☑ ● Odds   6 │
│                                                               │ ☑ ● Flows  5 │
│        ·  ·                     ⬡ Analyst A ───┐              │ ☑ ● Macro  4 │
│      ·  ●━━━●  ·                               ▼              │ AGENTS       │
│        ╲  ╱  ·         ◎  breathing: worked on now            │ ⬡ Analyst A 3│
│   · ·   ◉ lens ━━━━━━━━ ✦ QUESTION ━━━━ ◉ lens ━ ● ·          │ ⬡ Analyst B 1│
│        ╱  ╲                   ┃                  ╲            │ ⬡ Red team  0│
│      ●     ○ gap           ◉ lens ━ ● ━ ·· ✕ blocked          │ STATE        │
│                                                               │ ☑ answered 21│
├───────────────────────────────────────────────────────────────┴──────────────┤
│ ◀ ▶  1× 10× 60×  ━━━━━━━━━●───────────── LIVE │ 09:31 Analyst A read cme…    │
└──────────────────────────────────────────────────────────────────────────────┘
```

- Top: the phases as a rail with the current one lit, the clock, and three budgets.
- Right: the legend, as in the reference picture. A checkbox, a colour and a count for each lens, each agent and each state. Unticking hides that group.
- Bottom: play, pause, speed, a time line to drag, and a ticker of the latest events. Clicking a ticker line centres its node.
- Hover: the node's neighbourhood stays lit and the rest dims.
- Click: a drawer opens on the right, over the legend.
  - Need: the question, why it matters, state and confidence, the verdict, the evidence (claim, figure, source link, reliability), the attempts in order with their outcomes.
  - Agent: what it holds now, its latest actions, its counts (pages read, findings written, blocks met, needs closed).
  - Source: pages read and their outcomes, the needs that used it, the evidence taken from it.
  - Analysis: its text.
  - Centre: the question, what is judged, the phase, why the run stopped, links to the answer and the research record.
- A search box finds a need or a host by name.
- Dark background, in the style of the reference. State is shown by shape and fill as well as colour. Reduced-motion settings of the system are respected. Persian text is drawn right to left.

### The second mockup: the chamber

The owner judged the first mockup (a flat map) not striking enough. The second keeps every rule above and changes the look and the tools for inspection.

- The map is a disc seen at an angle that turns slowly. The owner can drag to turn it, scroll to zoom, switch to a view from above, or stop the turning. The question sits in the centre as a small sun, and becomes the answer when the run ends.
- Each lens owns an arc of the rim in its colour. The arc fills as the lens's questions close, so progress by lens is readable without opening anything.
- The agents sit on a fixed bench above the disc, in the order the work passes through them: chair, analysts, lens lead, red team, writer. Under each name is one line saying what the agent does now. A beam of light runs from an agent to every question it holds. The bench does not turn with the disc, so the agents are always readable.
- When an agent says something (a verdict, an objection, a question for the owner), a short bubble appears under it for a few seconds.
- The council channel, bottom left: the messages of the run in order. It starts small, showing the newest message, and opens on request. A button shows how many questions the council has asked the owner.
- The right panel has two tabs: the legend, and a list of all questions that can be filtered by state and ordered by findings or by latest activity. The list is the way to the data for someone who does not want to hunt on the map.
- The drawer of a question has tabs: overview, findings, sources, trail, talk. The findings can be filtered by text, copied, and saved as a CSV file. Cells that start with `=`, `+`, `-` or `@` are written with a leading apostrophe, so a spreadsheet does not run them as formulas.
- The search box also searches the text of the findings, and opens the question with that filter set.

## Approaches considered

**Where the graph lives**

1. *A page served by the relay, framed by Open WebUI.* The relay serves one self-contained page and one event stream. The chat shows a link to it; a later step frames the same page inside the message. Chosen: it works today in a tab beside the chat, it does not depend on Open WebUI's internals, and the same page gives the replay.
2. *Everything inside Open WebUI:* a function that holds the graph and pushes data through Open WebUI's own event socket. Tied to the internal interface of one version, while the image tag (`main-slim`) moves; confined to a 300 px sandboxed frame; no replay outside a chat. Kept only as the thin last step of approach 1.
3. *A patched Open WebUI frontend with a real side panel.* The best fit on screen, and a fork to rebuild at every update. Rejected.

**Where the data comes from**

1. *The relay reads the board* once a second and sends new rows. Chosen: no change to the engine, and it works on every run already stored.
2. *The engine writes its own event file.* Exact, and it could say which agent is inside a model call right now, which the board does not know. It touches the engine, so it is a later step and only for that one signal.

**How it is drawn**

1. *Hand-written canvas with a small force layout.* Chosen: at most a few hundred nodes, a radial structure that is easy to lay out stably, full control of the look, nothing to download.
2. *A graph library kept in the repository (force-graph or sigma).* Tested zoom, drag and layout for free, but one more file to download and keep, and more than this size needs. Fallback if the layout proves unstable.

## How it works

```
engine ──writes──▶ board.sqlite3 ◀──reads, once a second── relay ──event stream──▶ page
                   job-*.engine.json ◀──────────────────────┘                       │
                                             relay ◀──detail of one node, on click──┘
```

- New routes in `tools/webui/relay.py`, all `GET`, all read-only:
  - `/live` serves the page (`tools/webui/live.html`: one file with its script and style, no build step, nothing loaded from elsewhere).
  - `/live/runs` lists recent runs for a picker.
  - `/live/stream?run=…` is a server-sent event stream: first every row so far, then new rows as they appear, then `end` when the run is finished. The stream carries ids, short titles, kinds and times only.
  - `/live/node?run=…&kind=…&id=…` returns the text of one node for the drawer.
- The relay opens the board read-only and remembers the highest row seen in each table. That position travels in the stream's event id, so a reconnecting page continues where it stopped. Needs change in place, so their state is compared at every tick (48 rows in the gold run).
- One event is one small JSON object: `{"t": time, "k": "need" | "attempt" | "evidence" | "verdict" | "pass" | "analysis" | "link" | "phase" | "end", …}`.
- The page keeps the list of events and one pure function, `reduce(state, event)`. Live mode applies events as they arrive. Replay applies the same events on a clock that runs 1 to 60 times faster; dragging the time line rebuilds the state from the start, which is instant at this size. There is one code path for both.
- The chat line that announces a run gains a link to its map. The link sits inside the activity block that `strip_activity` removes, so it is never sent back to the model.

### Privacy and safety

- The relay listens on 127.0.0.1 only, as now.
- Every `/live` route requires a view key: 32 random bytes written once to the profile's private `.env` (mode 0600) and compared in constant time. The key is in the link the chat shows. Without it the routes answer 404.
- The `Host` header must be `127.0.0.1` or `localhost`, against a web page that points its own name at the local address.
- Cross-origin reads are allowed only for a request that carries the key, which the framed page needs because a sandboxed frame has no origin. The page sets `Referrer-Policy: no-referrer`.
- Text from the board is partly taken from web pages. The page writes it as text, never as markup. Source links open only when they are `http` or `https`, in a new tab, with `noopener`.
- Putting the frame into Open WebUI means registering one small function in Open WebUI from the start script. That is a lasting setting in the owner's Open WebUI, so it happens only after the owner agrees to it.

## Talking with agents (later)

The owner wants, in a later version, to talk with an agent, to be asked questions by an agent, and to see agents talk with each other. It is not built now. The first version is shaped so that adding it changes no drawing code and no stored data.

What already exists on the board and is shown as conversation from the first version:

- Agent to agent: an analyst's verdict, the second analyst's opinion on the same question, the note where the two differ (`cross_examination`), the committee's position papers and objections, the red team's report.
- Agent to owner: the questions the council asks the owner (`owner_request` rows). Today the owner answers them in the chat.

Decisions that keep the door open:

- One shape for every message, in the event stream from the first version: time, sender, recipient, the node it is about, a kind, and the text. Sender and recipient are an agent, a committee seat, the council or the owner. The page draws a message the same way whether it was derived from a board row or, later, typed by someone.
- Messages are grouped by the node they are about. The talk tab of a question, an agent or the centre is a filter over the same list, so a reply needs no new view.
- The place to write is already on the screen, disabled, in three spots: the channel, the talk tab of each agent, and the list of questions for the owner.
- Sending will use its own route, separate from the read-only stream, with its own key and a check of the request's origin. The stream stays read-only, so a page that can watch cannot write.
- Later storage: one new table for messages (sender, recipient, node, kind, body, the message it replies to, state). An owner's message to an agent is answered by one model call that sees that agent's rows for the node; it is counted against the run's budget and is never needed for the run to finish. An agent's question to the owner is delivered to the engine between phases, as owner requests are today.
- Text typed by the owner and text written by an agent are both shown as text, never as markup, like everything else on the page.

## Order of work

1. Replay of a stored run in a browser tab: event extraction, stream, page, drawer. Judged by the owner on the gold run. No model calls.
2. Following a run in progress, and the link in the chat.
3. The frame inside the Open WebUI message, after checking with a prepared chat how this version shows an embed.
4. "Thinking now": a hook in the engine's one model-call function, and the chair's turns without the engine.
5. Talking with agents: the message table, the route for sending, and the answers. A separate design, written when the owner asks for it.

## Checks

- Python: event extraction and the routes, on a board made by the offline engine with the fake model (`review/test_live.py`): order, resume from a position, the key, the `Host` check, no markup in the output.
- JavaScript: `reduce` on a short hand-written list of events, with `node --test`, as the shim's tests already run.
- By eye: the replay of the gold run in the browser.

## Left to the builder

- The exact palette and easing, within "dark, calm, state by shape as well as colour".
- The constants of the layout.
- How the 151 sources are thinned when the screen is small (for example, hosts with one page only on hover).

## Known limits

- Replay is slightly coarser than live: the board stores when a need was created and closed, not each change of state between. In replay "being worked on" runs from the first attempt to the verdict.
- Contradiction links have no time stamp; they appear when the later of the two needs closes.
- The glass panels blur what is behind them. On a machine without graphics acceleration this is slow: a test run without it took more than two minutes for what takes a few seconds with it. The real page turns the blur off when frames get slow.
- Until step 4, the graph cannot show that an agent is inside a long model call. A need that is being worked on breathes, which is true, but for a minute nothing else may move.
- The inline frame depends on how Open WebUI 0.14.3 sizes embeds. If 300 px cannot be enlarged, the tab stays the main view and the frame becomes a small preview.
