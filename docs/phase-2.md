# Phase 2 · Research and math

The [delivery gate](plan/Strategist-Plan.md#delivery-and-decision-gates) requires ten computed cases and S082–S085 on an authorized device and an offline fixture. The calculations and both controlled demonstrations passed. **Live acceptance is open.** The [implementation record](implementation.md) also requires real sources for S082–S090. The authorized cloud run covered controlled pages only. It cannot establish access from an owner’s network, actual login, real checkout, source authenticity or production cancellation.

[PR 04](evidence.md) connects original locators, eligibility, origin families and dissent to [cash](cash.md), [decision analysis](analysis.md) and [source review](source-review.md). [PR 05](reader.md) adds supervised local selection and receipt checks. A receipt authenticates neither the source nor a transcription. Keep independent originals outside Git. [Phase 1 recovery](phase-1.md#recovery-and-compatibility) applies to these permissions too.

## Repeat the checks

From the repository root, use Python 3.10 or later. The first command prints the calculations and changed inputs' results as JSON using the public development fixtures. The tests compare the numbers and decisions, and match the table below to all Phase 2 IDs and classifications in the original [evaluation kit](plan/Strategist-Evaluation.zip).

```sh
python3 -B -m review.phase2
python3 -B -m unittest review.test_phase2 review.test_cash review.test_analysis review.test_partnership review.test_operations review.test_weekly
python3 -B -m unittest review.test_evidence review.test_sources review.test_reader review.test_offline_guides
node --test review/companion.test.mjs
python3 -B review/browser_fixture.py /usr/bin/chromium
```

The last command requires Playwright. The [offline fixture](../review/browser_fixture.py) drives the real popup DOM, selection code and CLI with simulated extension APIs. The separate [device demonstration](../review/device_review.py) requires permission for the specific machine. Use only a disposable profile and the included test pages. Adjust the executable path for that machine.

```sh
python3 -B review/device_review.py --authorized-device --chromium /usr/bin/chromium
```

The device demonstration used Chromium 156.0.8078.79 on the authorized cloud machine. Administrator policy blocked loading the unpacked extension. The local test helper ran the companion selection function on rendered pages, checked the page and document, then submitted captures through separate journal processes. Tab and document IDs were test labels. Login interruption, member access, hostile instructions and page changes used fixtures. No unexpected page requests were observed. No personal profile, account, live search or real document was used. This leaves installed-extension behavior unverified.

## Verification from Phase 1

The pinned Hermes v1.0.4 environment on Python 3.14 passed 246 current tests and 20 historical tests. All 32 archived replay branches matched. Python 3.10 through 3.13 each passed 245 tests with only the optional Hermes integration skipped. All six Node tests and all six offline examples passed. A disposable journal created with [the Phase 1 launcher](https://github.com/hdkhosravian/strategist/commit/d8df0603db395e234e409a7b967a4052f8473ddc) retained its active permission and original expiry on first open. After revocation, restoring the original main database with the current protection file kept the request revoked.

New installations include updated [research](../skills/strategy-council/references/evidence.md) and [incentive](../skills/strategy-council/references/bargaining.md) guidance. Existing profile snapshots stay unchanged. Compare owner edits before refreshing any installed references.

## Story register

The archive labels ten computations **K**, seven engineering gaps **B**, six live-tool cases **T** and eleven advisory cases **P**. B rows describe controlled checks. T rows describe the checks still needed on approved originals. P rows give decision rules and changed facts for review. These are development examples. No live model rating follows from this table.

| Story | Class | Result or required check |
|---|---|---|
| S001 | K | In millions of toman the low is 345 against 350, closing at 445. Split the same 100 into 10 on day 15 and 90 on day 28 for a low of 355. The report uses millions of rials at 10 per toman. Require actual settlement before relying on the advance. |
| S002 | K | Act only on a positive signal. Net 15.2 beats 12 now. A delay cost of 10 cuts net to 9.2, favoring action now. |
| S003 | K | Aggregate +38 points reverses to −10 at equal mix. Hold rollout. Randomize within prior intent strata and check exposure, attrition and retained margin. |
| S004 | K | Five paying seats allow fees 10–15 conditional on effort. Four imply lower bound 28 and upper bound 9, so decline. |
| S005 | K | Effort pays 3 against 6. Raising the sunk fee leaves the gap. A rebate of 4 for five paid changes effort to 7. Check owner cost next. |
| S006 | K | That rebate leaves the owner at −2. A fee of 16 raises the owner to 2 with partner effort 3 against 2. |
| S007 | K | At .88, conditional +0.32 hides coasting at 2 against 1.8, costing the owner 30. Resolve the tie at .90. At .95 effort wins. |
| S008 | K | Add 5, 3, 2, 1, 1, 1 then stall at 13. One support hour still permits only 15 after four months. |
| S009 | K | Stage at worst regret 42 against 80 and 90. A day-25 signal favors full. With loss cap 50, wait. |
| S010 | K | Monday overlaps protected time. Tuesday, Thursday and Friday clear that veto. Recheck total load. |
| S051 | P | Compare 8 × 100 = 800 with 6 × 140 = 840 or 6 × 100 = 600 after matching. Check speed and ability to match. Limit any contractual exception to its window. |
| S053 | T | Date current and archived tiers separately. Check support exclusions and independent customer records before relying on service claims. |
| S054 | P | Staying pays 20 against exit at 8 in one round. Check bargaining and capacity. Outside payoff 26 calls for fallback supply. |
| S057 | P | Net 14 − 10 − 6 = −2. Verify displacement and referrals. A truly additional order without either loss contributes 14. |
| S060 | P | Share credit for collected contribution and supported onboarding. Audit quality, cherry-picking and handoffs. Separate collections if a team cannot affect them. |
| S061 | P | کدام ابزار، در چه تاریخی و از چه مسیری بر فروش اثر گذاشت؟ تقاضا، موجودی و پرداخت را مقایسه کنید. خبر یک نماد فقط بررسی همان نماد و میزان مواجهه را توجیه می‌کند. |
| S062 | T | Match the dated reopening notice to the instrument, status, fill and settlement. News alone leaves sale ability and execution unverified. |
| S064 | P | At 70 for 1,000 plus 2%, use 71,400 only for a valid available route with matching units. Once expired, keep as sensitivity and request new terms. |
| S065 | T | Compare both Persian filings, period, consolidated scope, revision and row. Normalize scale before assessing change. Report inaccessible versions. |
| S066 | P | Check the settlement calendar and cleared funds. Plan for the prior working day. Written extension moves the deadline only. |
| S068 | P | Historical spread 100 − 80 = 20. Replacement at 110 needs 10 more per unit before expenses. At a firm 90 it leaves 10 before expenses. |
| S069 | T | Match venue, instrument, effective window, reference price and observed logs. Exclude exempt funds and preserve conflicts. |
| S070 | P | Hold staffing constant when only the city name changes. Compare verified outages with actual shift intervals before revising coverage. |
| S081 | T | Search both aliases. Match legal registration, address and dates. Keep same-brand branches with different registrations separate. |
| S082 | B | Check Persian paragraph, title, issuer, URL, time and locator. Flag a changed citation locator. Exclude form and concealed text. Denial prompts an authorized export. |
| S083 | B | Generate manual bilingual queries. Reject search-page permissions. Review only the chosen original. |
| S084 | B | Pause, confirm owner return and take a fresh selection within the same expiry. End expired sessions as partial. |
| S085 | B | Log a rejected upload instruction and select public terms only. If withheld, record denial and request an authorized alternative. |
| S086 | T | Require table and footnote. In the fixture, excluding 30 changes +20% to −10%. Verify the actual report and coverage. |
| S087 | B | Receipt checks keep public 835 and member 635 separate with charges. Withdrawing the coupon removes member eligibility. |
| S088 | P | Ignore undated 75 for budgeting. Use applicable signed 80 only until expiry. Request fresh terms if neither qualifies at purchase. |
| S089 | B | Keep Persian digits, nested headers and cell locators. Missing page three means 3/4 and no total. All four yield 1,318. |
| S090 | B | Revoke before a pending selection arrives. Refuse the late submission and record its disposition. Test restored backups. The journal has no outbound reader queue. |
| S096 | P | Against 30 hours, 36 fails. Stagger to 18 then 24 if deadlines permit. Ten fixed hours make 34 in week two. Move or cut at least four. |

## Outstanding evidence

For each live check obtain authorization for the actual device, source, scope and purpose. Verify the original independently, record version, dates, locator, coverage, contrary observations and any failed access. Use [ADR 0001](adr/0001-local-source-review.md) for the remaining checkout, table and cancellation checks. Keep login and verification with the owner. Stop on denied access, permission expiry or a missing original. The historical benchmark and its zero live runs remain unchanged.
