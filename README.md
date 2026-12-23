# Personal strategy council for Hermes

A Persian and English strategy adviser for personal and business decisions. The chair questions the premise, checks how competing commitments fit together, investigates who might respond and identifies the evidence that would reverse a recommendation.

The [repair report](review/repairs/README.md) and [issue ledger](review/repairs/ledger.csv) cover the cross-phase audit. Read [current recovery rules](docs/adr/0012-repair.md) before opening an existing journal. Use only a trusted current writer with the latest protection history. All empirical gates remain open. The synthetic participation and warning workers require Linux and libseccomp.so.2.

## Try the offline decision journal

Read the [Phase 1 recovery instructions](docs/phase-1.md#recovery-and-compatibility) before opening an existing journal. They explain the separate revocation file and schema 12. The [case and recall checklist](docs/phase-1.md) covers scoped disclosure, calendar conflicts, budget corrections and local export receipts.

Run `python3 -B examples/local_case.py` for a disposable Persian and English demonstration. It records an outcome, recalls a provisional lesson for a related case and withdraws it when the evidence changes. No provider or account is required. See the [local journal guide](docs/local-journal.md) for storage, permissions, commands and limitations. The journal stays local by default. The separate [reviewed handoff](docs/local-journal.md#send-a-reviewed-brief-to-hermes) can send a selected brief to a named Hermes provider.

Run `python3 -B -m review.phase2` to reproduce ten decision calculations and their changed assumptions. The [Phase 2 register](docs/phase-2.md) covers all 34 stories, controlled browser checks and outstanding live evidence.

Inspect original excerpts, source families and contradictory claims with the [offline evidence check](docs/evidence.md). Test payment timing and protected balances with the [dated cash calculation](docs/cash.md). Compare acting now with buying information in the [decision analysis guide](docs/analysis.md).

The [supervised local reader](docs/reader.md) lets you review one selected browser passage without sending it to Hermes. Read the journal upgrade notes before use. The [source review guide](docs/source-review.md) covers report exclusions, time-limited quotes and multipage Persian tables.

Run `python3 -B -m review.phase3` to migrate a disposable Phase 2 journal and check a payment challenge while another task holds a slot. The [Phase 3 register](docs/phase-3.md) covers the 18 stories, evidence and open live gate. Local [panels](docs/review-board.md) run deterministic subprocesses. No independent analyst or live provider is implied. Read [ADR 0008](docs/adr/0008-phase-three.md) before using schema 13–15 or restoring a journal.

Run `python3 -B -m review.phase4` to rehearse an interrupted upgrade from the Phase 3 checkpoint and replay six months of synthetic Persian and English decisions in fresh processes. The [Experience register](docs/phase-4.md) distinguishes local results from open prospective evidence. See [forecast calibration](docs/outcomes.md), [settlement notices](docs/cash.md#dated-settlement-review--s028) and [experience review](docs/lessons.md#local-experience-review). Before opening an existing journal, read [ADR 0009](docs/adr/0009-experience.md) and retain the current protection file. Schema 16 is opt-in. The local review commands do not call a model or promote a skill.

Run `python3 -B examples/scenario.py` to compare launching a feature first with securing a distribution channel first. The [local simulator](docs/simulation.md) checks shared stock, delayed responses, shipment restrictions and payroll under a common shock. Read [ADR 0010](docs/adr/0010-simulation.md) before opting into schema 17. Use `python3 -B -m review.phase5` for the bilingual upgrade and crash rehearsal. The [Phase 5 register](docs/phase-5.md) explains why the [chronological comparison](docs/simulation-trial.md) retains the simple rule. No real prediction quality has been established.

Run `python3 -B examples/worker_recovery.py` to interrupt and resume 27 synthetic tender checks. The [job guide](docs/jobs.md) explains the shared worker limit, receipts and optional journal upgrade.

Run `python3 -B examples/provider_recovery.py` to [rehearse a provider outage](docs/provider-simulation.md) across two cases. It uses fictional credits, makes no model calls and demonstrates why a missing reply must keep its reservation.

Run `python3 -B examples/board_review.py` to see a [sealed local review](docs/review-board.md) compare a signed amendment with two summaries, then replay the case for a different buyer scope. The same example checks a [one-week exception](docs/weekly.md) against the original workload limit.

The [paired revision experiment](docs/revision-trial.md) compares a private second look with neutral and confident peer feedback on identical drafts.

Run `python3 -B examples/forecast_review.py` to see why [conditional forecasts](docs/outcomes.md) can have different scoring eligibility even when both customers renew.

Run `python3 -B examples/lineage_review.py` to trace [source dependencies](docs/lineage.md), quarantine five repetitions of a simulation and withdraw a provisional lesson. The same disposable run checks a [warranty objection](docs/lessons.md) against a later loss and a separate insured bid.

Use `python3 -B review/benchmark.py` to verify the 100-case archive, or add `--brief S071` to see one opening without its solution.

## Rehearse a change offline

Run `python3 -B examples/improvement.py` for a disposable negotiation comparison. Read the [operating guide](docs/improvement.md) and [Phase 6 evidence](docs/phase-6.md) before enabling schema 18. Trials and owner-invoked reviews never start a monitor or update an installed skill.

## Chat in the browser

Run `tools/webui/start.sh` and open http://127.0.0.1:3000 for a local Open WebUI chat with the council on a Claude Code subscription. See the [frontend guide](tools/webui/README.md), the [Claude Code shim](tools/claude-shim/README.md) and the [QA record](docs/qa/findings.md).

## Run Hermes locally

Install [Hermes Agent](https://github.com/NousResearch/hermes-agent#quick-install) with the `hermes` executable on your PATH. The launcher uses Python 3.10+ and the standard library. The configuration was checked against [Hermes v1.0.4](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.4).

```sh
git clone https://github.com/hdkhosravian/strategist.git
cd strategist
python3 strategist.py init
python3 strategist.py skills
python3 strategist.py model
python3 strategist.py chat
```

`init` copies the [settings](hermes/config.yaml), [chair instructions](hermes/SOUL.md) and complete skill to a new `~/.hermes-strategist` directory. Rerunning it preserves local changes. Look for `strategy-council` in the skill list. Use the model picker to connect an eligible provider locally. Chat can incur charges. Keep private details out of cloud prompts.

The chair can delegate up to five tasks concurrently, and up to 24 across one run, using the selected model. On a consequential decision it follows the [council method](skills/strategy-council/references/method.md): a decision map, a team built from it, dated evidence, a coverage gate, integration, scenarios and a challenge. For different models, follow the [multi-provider setup](docs/hermes.md#use-different-models-for-workers). Public web research is opt-in via `python3 strategist.py chat --web` and needs a working search provider. No credentials, scheduled jobs or live model results are included.

Try a synthetic case in either language.

> A founder wants to hire two salespeople. Four of the last six deals stalled after the customer said yes. Ask me one question that separates a sales problem from an approval problem. Then show the strongest rival diagnosis, the cheapest discriminating test and what would make you reverse course.

> از شش معاملهٔ اخیر، چهار مورد بعد از موافقت مشتری متوقف شده‌اند. می‌خواهم دو فروشنده استخدام کنم. اول یک سؤال بپرس که معلوم کند مشکل از فروش است یا فرایند تأیید. بعد قوی‌ترین توضیح رقیب، کم‌هزینه‌ترین راه بررسی و شواهدی را بگو که نظرت را عوض می‌کند.

## Engineering plan and evaluation

The [Phase 0 checklist](docs/phase-0.md) records the verified offline baseline, bilingual discovery example and permissions. Run `python3 -B review/benchmark.py --groups` to see which development cases belong together.

Use the [continuation prompt](docs/continue.md) to resume from a verified checkpoint.

Read the [editable plan](docs/plan/Strategist-Plan.md) or [50-page PDF](docs/plan/Strategist-Plan.pdf). The [evaluation kit](docs/plan/Strategist-Evaluation.zip) contains the 100 development cases, answer keys and offline checks. The plan describes the baseline at `7b9ed84` and proposed work. Its coverage counts are engineering assessments, not live model scores.

## Explore the design

- [See what changes when the team questions the premise](docs/opportunities.md) — a founder weighing two hires may have an approval bottleneck instead.
- [Open the chair's guide](skills/strategy-council/SKILL.md) — one portable Hermes skill with twelve reference files, including [questions drawn from all 18 books](skills/strategy-council/references/lenses.md).
- [Use the optional English and Persian brief](examples/owner-brief.md) to start with a real incident rather than a long questionnaire.
- [Read the new research synthesis](docs/design-research.md) and [Hermes operating guide](docs/hermes.md). The [manual profile fragment](examples/hermes-strategist.yaml) is an alternative for existing installations.

## Earlier work and later evaluation

The [earlier research review](docs/review.md) includes a reanalysis of 260 published agent configurations. The [original reading map](docs/research.md) identifies source limitations. The [distribution case](docs/case.md) explores incentives after signing. The [implementation roadmap](docs/implementation.md) describes the future software and comparison with single advisers.

Run `python3 -B -m unittest discover -s review -v` from the repository root for offline [installation checks](review/test_setup.py) and numerical examples. The configuration, official routing plugin and skill loading were checked in an isolated cloud installation. No live model comparison has been run. The [development exercises](review/exercises.md), [numerical keys](review/test_decisions.py) and [comparison script](review/compare_architectures.py) concern worked examples and published data. They cannot establish live advisory performance.

## What I understand you want

You already know how to ask a model to think strategically. The problem persists when the model confidently repeats a familiar playbook, misses a constraint you didn't mention, or recommends something that falls apart when another person responds. The team must be able to tell you your question is wrong, find a better question, and give reasons that survive challenge.

- One long-term view across personal goals, income, business, learning, relationships, time, optionality and risk. A profitable opportunity can still be wrong for you.
- You can work privately with a chair, participate throughout a debate, leave an investigation running within limits, or reconvene when evidence changes. Switch mid-case without losing decisions.
- The intended deployment runs Hermes Agent on your machine. Use one available provider or run Claude Code, Codex and a Google route concurrently. You report subscriptions to all three. Local authentication, regional availability and automation entitlements need verification.
- Research in Persian and English, respond in the language you use, preserve meaningful terms in the original. Look for Iran-specific evidence even when the question sounds universal. Explain when local context is immaterial.
- Challenge your preferred idea, the team's leading alternative and the premise shared by both. Return a decision, dissent, evidence and a way to find out if everyone was wrong.

## What the first meeting should establish

Do this over real decisions. Never require a long biography before giving useful help.

**Start with the last disappointment.** “What were you deciding, what did the assistant tell you that you already knew, and what happened when you tried it?” Collect the exact disappointing answer when available. Ask what would make a new answer worth acting on. Keep that as a benchmark, hidden from the first-pass analysts.

**Find the conflict.** “If your business doubled but demanded your presence every day for three more years, would you count that as winning?” Replace the example with two plausible futures drawn from the actual case. Ask what must survive either outcome, whose interests matter, and where a loss becomes unacceptable. Separate values from beliefs about what will work.

**Build a private strategy record.** For each desired future, capture horizon, evidence of progress, unacceptable trade, available assets, liabilities, decision rights, and last confirmation. Track household and business cash separately, their common exposures, and a single calendar. Link every proposed commitment to what it displaces. Ask before saving sensitive context. Expire preferences and distinguish your statements from the system's inferences.

**Agree on boundaries.** What may leave the machine, which tools can see which facts, how much time and usage can be spent, when to interrupt, and which actions always require you. Default to advisory work, synthetic tests and no external action. A cloud model still receives what the local client sends.

The first real case, personal priorities, operating system, budget and sharing permissions are open. The example uses invented constraints to avoid guessing yours.
