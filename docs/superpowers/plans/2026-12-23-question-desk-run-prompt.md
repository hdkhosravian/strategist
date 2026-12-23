Implement the whole question desk plan (path under FILES) in the repository /Users/sam/Project/strategist, on the branch qa/story-audit, from the first unticked task to the end of Task 12. Work alone: do not ask me anything, do not wait for my approval between tasks, and do not stop to offer me choices. This message is my approval of the plan and of the design document.

FILES
- Plan: docs/superpowers/plans/2026-12-23-question-desk-and-council-method.md
- Design: docs/superpowers/specs/2026-12-23-question-desk-and-council-method-design.md
- Evidence, only when a choice needs it: "reports/Question desk and strategy team methods.md"
Read the plan and the design in full before you change anything. The plan says what to build; the design says why.

GOAL
The council asks its owner only what is vital, settles or assumes the rest in writing, and reasons better. This must improve the present system and never weaken it: every change is additive, and no existing step, table, prompt rule or test assertion is removed unless the plan names it.

HOW TO WORK
1. Check the start: right branch, clean tree, `git pull --ff-only`. If the tree holds changes that are not yours, leave them alone and keep them out of your commits. Run the plan's gate once and note the number of tests (619 passed on 2026-12-23). If something already fails, find out why and record it before Task 1.
2. Use superpowers:subagent-driven-development when it is available: a fresh implementer for each task, then a fresh reviewer who reads the diff against the plan and the design. If subagents are not available, do the tasks yourself and review each diff the same way. Run the tasks in order, one at a time, because they share the same files.
3. In each task: write the failing test, run it and see it fail for the expected reason, write the smallest code that passes, run the task's tests, then run the gate.
4. Before every commit run the gate exactly as the plan's Global Constraints give it: python3.12, a resolved TMPDIR, the test modules six at a time. No module fails, the number of tests never falls, and pyflakes prints nothing beyond the five lines it prints today.
5. After each task, tick its boxes in the plan file, commit code and plan together with the task's commit message and your session's usual attribution lines, and push to origin qa/story-audit. If this work is interrupted and started again, continue from the first unticked task.

WHEN SOMETHING DOES NOT FIT
- The plan's tests were written from reading the code and have never been run. Line numbers may have moved, so find code by name. If a test is wrong about the existing code, correct the test and keep what it is meant to prove. Never delete, skip or loosen a test to get a pass.
- If the plan and the design disagree, follow the design. If both are silent, take the simplest choice that keeps present behaviour. In both cases write one line about it under a heading "Decisions during implementation" at the end of the plan.
- If a test fails, find the cause before you change code. If a task is still blocked after three different real attempts, push nothing broken: undo only your own uncommitted work on it, record what you tried, and go on with every later task that does not depend on it.

LIMITS THAT HOLD EVEN THOUGH YOU WORK ALONE
- No live model call, live council run or scoring run. All tests use the fake model. Do not start Task 13: I have stopped live runs, and this message does not lift that.
- Open the stored board read-only in the replay of Task 12. Do not change or delete stored runs, and make no test write to the real board.
- What the owner said or supplied never reaches a web query, as the plan's Global Constraints say.
- No new dependency, no paid service, no key or token in any file.
- Stay on this branch: no pull request, no merge, no force push. Do not run `hermes update`, do not restart running services, and do not touch the `lenz-*` containers.

AT THE END
Run the gate again, run the Task 12 replay, and have one fresh reviewer read the whole branch diff since the commit you started from. Fix what it finds that is real, with a test. Then report to me in simple Persian, the result first:
- which tasks are done, with commit ids, and which are not, and why;
- the number of tests before and after, and the real last lines of the suite and of the replay;
- the decisions you took alone;
- what is not verified: the effect on answer quality stays unknown until Task 13;
- which services I need to restart for the change to take effect.
Send short progress notes while you work, but do not end your turn before Task 12 and the final review are finished.
