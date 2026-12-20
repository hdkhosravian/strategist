# How to run a personal strategy practice with Hermes

The [launcher](../strategist.py) creates a separate Hermes home for [the council](../skills/strategy-council/SKILL.md). The settings and skill were loaded using [Hermes v1.0.4](https://github.com/NousResearch/hermes-agent/tree/v1.0.4). The official routing plugin was installed and checked in default mode without connecting an account or running a model.

## Install and start

1. Follow the [Hermes installation instructions](https://github.com/NousResearch/hermes-agent#quick-install). Confirm `hermes --version` works. Use Python 3.10+ for the launcher. Run the following commands from the cloned repository. On Windows, substitute `py -3` for `python3` if needed.
2. Run `python3 strategist.py init`. This creates **~/.hermes-strategist** with a private workspace, [config.yaml](../hermes/config.yaml), [SOUL.md](../hermes/SOUL.md) and a local copy of the complete skill. It refuses to overwrite an existing unrelated directory. No model or plugin runs during initialization.
3. Run `python3 strategist.py skills` and confirm that **strategy-council** is enabled. Run `python3 strategist.py model` to choose and authenticate an eligible provider for the chair. Use the provider's own login flow. Never paste secrets into a chat or a tracked file.
4. Run `python3 strategist.py chat`. This starts the CLI in the separate workspace with the skill preloaded and the skills, clarification and delegation toolsets requested. Start with the [synthetic example](../README.md#run-hermes-locally). Ask for a rival explanation, the evidence that would separate it from the leading explanation and the first reversible move.
5. For public-source investigation, start a new session with `python3 strategist.py chat --web` after reviewing the search provider. This adds search and extraction to the requested toolsets. It does not configure a search service. Ask for dated evidence and unresolved gaps if access fails. Search, delegation and model calls may incur charges.

The launcher sets `HERMES_HOME` for each subprocess and leaves the shell environment unchanged. It inherits environment variables, including any credentials already exported. It does not provide filesystem or network isolation. Provider history and Hermes transcripts can persist. Restrict the account and directory permissions on the host. A remote chair receives the initial prompt before it can apply any instructions.

The starter allows up to five concurrent workers and 24 per one-shot run, one delegation level, 24 iterations per worker and a 900-second child inactivity timeout. It sets a 60-turn chair limit and a 3,600-second agent run budget, sized for the full council method. `max_summary_chars: 100000` lets a full analyst report reach the chair; above that Hermes spills the rest to a file the chair cannot read. These settings do not guarantee a monetary cap or a deadline across all processes. Built-in memory, user profile learning, automated background review and curation start off. No monitoring job is created.

**Updates and separate copies.** Initialization is a snapshot. Running `init` again checks for missing files and preserves local edits. Pulling from Git leaves your installed copy unchanged. To evaluate an update, choose a fresh directory, for example `python3 strategist.py --home ~/.hermes-strategist-next init`. Supply that same `--home` before each command. Compare changes before moving any private settings. Keep all runtime directories and owner records outside the checkout.

## Use a Claude Code subscription locally

Hermes can borrow Claude Code OAuth credentials and call the Messages API directly, but that uses subscription credentials from a third-party agent. For local testing on a Claude Code subscription, run the [Claude Code shim](../tools/claude-shim/README.md) and point a named provider at `http://127.0.0.1:8787/v1`. Journal briefs reach it through `advise` with `"provider": "custom"` and the same loopback `base_url`. Every worker then uses the same model, so delegated answers are one source family.

## Give the chair the council calculators

The chair can run the stateless council calculations (cash, information, compare_rates, partnership, capacity, calendar, timeline, regret, evidence, research_plan, report_growth, quote_review) through a local stdio MCP server. It has no journal, network or file access. Add this to the profile's `config.yaml`, using absolute paths for your Python and checkout:

```yaml
mcp_servers:
  council:
    command: /usr/bin/python3
    args: ["-B", "-m", "council.mcp_server"]
    env:
      PYTHONPATH: /absolute/path/to/strategist
```

Then start `python3 strategist.py chat --calculators`, which adds the `mcp-council` toolset. Hermes rejects that toolset name when the server is not configured. Tools appear as `mcp__council__<name>`, sometimes behind Hermes's `tool_search` and `tool_call` interface. On the first run after a configuration change Hermes may register them after a one-shot turn has started; a second run sees them. A delegated worker given no explicit toolsets receives the chair's tools, including these; when the chair narrows a worker's toolsets, `inherit_mcp_toolsets: false` keeps MCP tools out unless named.

The chat profile also registers a second server, `council-web` (`python3 -B -m council.web_mcp`), kept apart because it uses the network: `verify_quote` checks that a quoted figure appears on its source page and `read_page` returns a page's visible text. Both fetch from the owner's own machine (so Iranian sites that refuse foreign servers can be read), refuse private and loopback addresses before connecting and again on the connected socket, ignore proxies, refuse URLs over 400 characters and cap what they read. Page text is untrusted evidence.

## Use different models for workers

The default delegates to the chair's model. To choose individual model routes, use the [official Advanced Delegation plugin](https://github.com/NousResearch/hermes-official-plugins/tree/a2cd37a61a887b9f82125be046bb7e096e349610/advanced-delegation). The following commands install and enable the catalog plugin at the specified revision in the dedicated home, open its editor and display the selected routing mode.

```sh
python3 strategist.py install-routes
python3 strategist.py routes
python3 strategist.py show-routes
```

Choose **Model routes** (`model_map`). Add only providers you can access with the local Hermes picker. Select the actual model IDs it offers. Use provider credential stores and keep inline keys out of route settings. Configure the chair again with `model` if you changed its selection while authenticating. Profile routes can grant access to another profile's credentials and tool policy. Use them only when that sharing is intentional.

| Suggested route name | Candidate when eligible | First independent assignment |
|---|---|---|
| `diagnosis` | Claude via an authorized Anthropic provider | Test two causes using the last actual customer decision and a contrary case. |
| `constraints` | OpenAI Codex | Reconstruct the cash and time sequence, walk-away point and likely counterparty response. |
| `challenge` | A supported Gemini provider | Challenge the premise with an overlooked alternative and a test that could rule it out. |

These assignments are examples. Rotate them when evaluating the council. In a **new** chat authorize specific routes and a budget. For a separable case, ask the chair to submit the three sanitized briefs together, verify the returned route names and models, then relay one material objection. If a route is missing, falls back or lacks evidence, require the chair to name the gap. A shared source counts once even when three models cite it.

The plugin routes Hermes model requests. It does not launch Claude Code, Codex CLI or Antigravity as three external programs. A subscription alone does not establish provider access. See the [separate CLI plan and eligibility checks](implementation.md#two-routing-paths). To return to a single provider, choose **Default** in `routes`, check `show-routes` and start a fresh chat.

## What belongs where

| Component | Purpose | Important limit |
|---|---|---|
| Owner's private notes | Real names, source documents, past decisions, cash dates, constraints and permission decisions | Keep outside the checkout and unapproved model contexts. A local front end can still transmit its input. |
| Hermes chair | Interview, select methods, route sanitized work, resolve objections and deliver the decision | A prompt cannot enforce privacy. Protect inputs before sending to a remote chair. |
| Portable strategy skill | A short entry point and seven references under one directory | Ship the whole directory. A copied SKILL.md alone omits the detailed methods. |
| Temporary analysts | Independently seek evidence, alternative explanations and counterarguments | Fresh chat history alone cannot prevent access to shared files, context or tools. |
| Owner-approved decision record | Commitments, dissent, evidence scope, triggers and outcomes | The [local decision journal](local-journal.md) stores owner-entered notes separately. Hermes chat does not access it automatically. |

## Alternative for people managing profiles manually

Skip steps 1 to 3 below when using the launcher. The profile fragment is a partial merge example. The launcher installs its own local skill copy and configuration. The privacy and tool guidance applies to both approaches.

1. **Use a dedicated agent.** [Hermes profiles](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/profiles.md) separate state. Normal creation can share logins and copy keys. Cloning can also copy memory. When available, a blank profile created with `hermes profile create strategist --no-credentials` starts without copying a model or credentials. Decide deliberately which provider routes to add later. Do not run independent processes writing to the same Hermes home. A profile still needs separate filesystem and network controls.
2. **Make the skill discoverable.** This repository uses `skills/strategy-council/`. Hermes documents project discovery under `.hermes/skills/` or `.agents/skills/` in trusted checkouts. For manual linking, use the dedicated profile's `skills.external_dirs` pointing to the absolute **parent skills directory**. An absent path can be silently skipped and a same-named project or local skill can shadow it. See [skills, precedence and reference loading](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/skills.md). Use a controlled copy or a read-only mount for the skill bundle.
3. **Start without automatic learning.** The [optional configuration fragment](../examples/hermes-strategist.yaml) disables the two built-in stores, automatic post-turn review and curator for this dedicated profile. It requests approval for managed edits, keeps subagent command auto-approval off and limits goal continuation turns to four as a proposed starting ceiling. It contains no credentials, provider IDs, model selections or active jobs. Merge individual keys under existing sections later. Preserve other settings. These controls do not disable all persistence or all forms of spending.
4. **Separate private intake and public research.** Use the [owner brief](../examples/owner-brief.md) locally first. Prepare a second brief with only the facts needed by each approved recipient. Even a combination of sector, geography, amount and date can identify a deal. Use ranges if they preserve the relevant threshold. Keep protected calculations local. If no approved local route exists, the owner must retain the private fields outside Hermes.
5. **Keep authority small.** Review [toolsets](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/reference/toolsets-reference.md) on each surface. A chair needs reference reading and conversation, plus approved delegation when appropriate. A public researcher needs search and extraction. A calculator needs only the supplied values and a controlled evaluator. An independent reviewer should receive a frozen brief and no conversation search. The default CLI is broad. The skills toolset includes management as well as reading. Do not rely on a role name or a prompt to enforce a read-only restriction.

### Where important information can leak or disappear

- [Project context](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/context-files.md) can carry project instructions into the prompt. Keep real case material out of automatically injected files and general persona text. [Subagent delegation](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/delegation.md) can carry project context and tool access into children. The parent cannot grant an arbitrary per-task toolset through the model-facing delegation call. Narrow parent capabilities or use separately restricted environments. The MCP inheritance setting matters when the integration narrows tools. It is not a universal MCP block.
- [Memory settings](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/memory.md) affect built-in stores. External memory providers have their own behavior. [Session storage](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/developer-guide/session-storage.md) can retain transcripts in the agent's state database even when automatic memory is off. Treat prior-session search, model logs, connected clients, exports and backups separately. Never promise that a memory toggle erases data.
- [Web search and extraction](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/web-search.md) can route through different vendors, including automatic fallback on some configurations. Confirm all allowed destinations and enforce them outside the model before research. Share only public queries. A URL may contain a private token. Extraction can store full text in the web cache and expose only a head and tail window. Inspect missing sections through an approved path or mark the claim partial. Check the original observation date and cache age before reusing a sensitive figure.
- The [curator](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/curator.md) can maintain agent-created skills. Pinning protects against archiving. Locking a skill can protect against agent edits on supported versions. Approval of managed skill edits alone does not cover every file write. Prefer filesystem protection and owner-controlled versioning for this protocol.
- Hermes v1.0.4 writes absolute profile and skill paths, such as `/Users/<name>/.hermes-strategist/skills/…`, into its own system prompt. The provider therefore sees the operating-system account name. Use a `--home` path without the account name if that matters.
- One-shot runs (`--oneshot`) count delegated children against `delegation.oneshot_max_children` (Hermes default 2) and refuse a whole batch that exceeds it. The shipped profile sets it to 3 to match the chair's three-worker batch. Interactive chat is not charged.
- [Native goal management](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/goals.md) can cause additional model calls, including a judge. A turn ceiling cannot enforce total spending across a CLI process tree. If a cost or disclosure ceiling cannot be enforced, do not start an unattended run.

## Use the right Hermes feature for the job

| Need | Preferred approach | Avoid |
|---|---|---|
| “Find what I missed” | Independent `delegate_task` briefs with matching facts and different hypotheses. Return unique evidence before opinions. | Sharing the favorite proposal with all investigators or counting several sessions on one model as independent sources. |
| “Critique the answer already written” | Use a bounded critique with a specific falsifier. Native `/review` can inspect recent work if its context and privileges are acceptable. | Using `/review` as a blind first opinion. It receives recent conversation and ordinary reviewer tools. |
| “Research across several days” | Consider [Kanban](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/kanban.md) for resumable, sanitized tasks with explicit dependencies and an owner. | Sealed first proposals, private evidence or unrelated parties on a shared board. A dispatched worker may have its own prior memory. |
| “Keep going until the evidence is adequate” | Use a goal contract only when independent completion criteria, permitted routes and a stopping budget exist. | “Find the perfect strategy.” A judge can inspect an artifact without establishing that its advice is true. |
| “Keep me informed” | An owner-authorized [scheduled task](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/apps/docs/content/en/user-guide/features/cron.md) could compare an approved local metric against a threshold without invoking an LLM. Require an expiry, delivery scope and failure handling. | Sending the whole strategic record to a research provider on a recurring schedule. |
| “Learn from what happened” | Use [continuity](../skills/strategy-council/references/continuity.md). Ask before a narrow change. Inspect a proposed skill edit and keep its former version. | Converting a lucky result into a permanent rule. Hermes `/refine` can change memory or skills and serves a different purpose from reviewing an answer. |

For a future, explicitly authorized deep investigation, a useful completion contract might read as follows.

| Field | Example |
|---|---|
| Outcome | Identify which of two bottlenecks is most likely to explain missed renewals and whether delaying a hire is safe. |
| Verification | A record per explanation with a prediction, source locator, counterexample and unresolved gap. A calendar showing the first obligation that would fail. |
| Constraints | Protect the owner's time and reserves. Keep the existing contract terms intact. |
| Boundaries | Only the sanitized incident summary and approved public sources. No client contact, external messages or changes to systems. |
| Stop when | Both alternatives imply the same next action, or a decisive source is inaccessible, permission is needed, or the pre-agreed ceiling is reached. Return the gap if unresolved. |

## A practical operating rhythm, only when requested

- **At intake** use one pairwise trade-off and the latest real incident. Keep the private brief separate. A five-minute decision can end here.
- **Before a commitment** ask the independent analyst for the strongest rival diagnosis, the first point of failure and the earliest warning. Ask the planner for which existing obligation loses its place.
- **When evidence changes** send a short change note to the owner in the current conversation. Include the source, prior choice, reason to reconsider and time left. Suppress duplicate stories. A failed data feed is an unknown.
- **At a portfolio review** reconcile competing promises and protect scarce capacity. The [bundled weekly planning skill](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/skills/productivity/weekly-review-planning/SKILL.md) offers a useful agenda. Borrow only that agenda unless the owner has authorized calendar or task access.
- **At outcome review** compare the actual action with the recommended one. Distinguish forecast error, execution, changed circumstances and incentives before proposing a lesson. With permission, durable preferences can later be kept briefly in a protected profile, with detailed case history outside general memory.

## Build less first

Use native reference loading, explicit conversations, sanitized task delegation and owner-maintained notes first. Reserve custom engineering for boundaries the product cannot enforce, a reliable shared financial timeline, evidence lineage, reversibility and usage controls. Assess the optional [dynamic workflow skill](https://github.com/NousResearch/hermes-agent/blob/2028f79137e0e48d01b1f8490028b16bcd83dba1/optional-skills/autonomous-ai-agents/dynamic-workflow/SKILL.md) only for genuinely large decomposable assignments requiring repeated waves. Its plan-in-code approach adds execution authority and is unnecessary for ordinary strategy discussions.

This design does not select paid plans or activate the controller described in the longer roadmap. The user decides which local providers, private information, budget and continuity features to authorize before deployment.

## Phase 3 receipt boundary

The [Phase 3 review](phase-3.md) checks the pinned child builder and CLI parser without invoking a model. A default unlabelled route, fallback or unknown usage cannot prove a requested route or cost ceiling. Separate interactive Hermes chat and the explicit single-provider handoff are outside the local journal's worker reservations. Keep them disabled for offline trials. Use the [native envelope check](provider-simulation.md#test-the-pinned-child-result-format) only on synthetic data. Never copy a live transcript or credential into it.

Run `python3 -B strategist.py --home PATH profile-status` before an upgrade. New installations retain original bundle hashes in the completion marker. Compare owner edits, upstream updates and conflicts without printing contents. Legacy empty markers have no baseline. The marker cannot authenticate itself against a local writer. Stage by running init at a fresh private path and check it before selecting it with --home. Decline or roll back by keeping the original path. Never merge credentials, runtime data or journal files. Abandon incomplete staging directories and retry at a fresh path.
