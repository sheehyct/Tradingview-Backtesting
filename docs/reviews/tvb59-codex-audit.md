# TVB-59 External Audit -- Codex (verbatim source, read CRITICALLY)

> External review of TVB-52 through TVB-59, e0aa79b..1f670ed, captured 2026-12-23
> (TVB-59 post-session). Written in ASCII.
>
> **Do NOT assume this is correct.** External reviewers can be wrong, conflate control vs variant,
> or over/under-state a risk. The next Claude session owns the critical synthesis in
> `docs/HANDOFF.md`. Read that alongside this.

---

## 1. Metadata

- **Session:** TVB-59 -- drops-only sandbox program, restart plan and supporting research
- **Reviewed:** `e0aa79b..1f670ed` on main, including `bd7446e` and the inherited sandbox, arms and model arm files at the pin
- **Reviewer:** GPT-6 / Codex Remote, local checkout, offline
- **Overall verdict:** BLOCK

## 2. Verbatim audit

**Hold the start of Sandbox 8 and 9. Do not use the proposed read-only check on an account that might have exposure.** I reproduced four buys against three slots, a filled order with no timed sell, and a missed loss-switch trigger. The historical replays still reproduce. These failures concern order handling and account state in conditions the replays do not exercise.

All reproductions below used local data, fake calls or in-memory event sequences. No venue incident is asserted. File references without a directory are under `analysis/momentum/`. Packet means `SPIKE_FADE_REVIEW_PACKET.md`, notes means `deploy/SPIKE_FADE_RESTART_NOTES.md`, and receipt means `SPIKE_FADE_RECEIPT.md`. Severity reflects the effect on the experiment and its sandbox accounts. Findings A1-A8 must be addressed before rollout. The evidence corrections are separate.

### A. Before a start

**A1 [CRITICAL] A confirmed buy can lose its slot and never get a timer.**

`spike_fade_arms.py:330-368`, `spike_fade_drop_arm.py:251-272,384-400,613-615`, `spike_fade_sandbox.py:545-593,763-812`. The entry response is logged even when it says filled. Only a fill event or later adoption creates the held trade. Losing the account connection does not clear readiness. The 45-second receive timeout starts reconnection, with no deadline for a successful snapshot. Traffic without the missing fill can also keep the socket alive.

- With the price feed working, return three filled responses and withhold account frames. After the entry waits expire, touch a fourth coin at +91 seconds. I recorded four entry requests, zero held trades, zero timers and zero close requests after ten minutes. A position-opened frame alone blocked that coin but still gave it no timer or saved ID. The watchdog scans only held trades.
- A snapshot can release the slot sooner. After the wait, supply one working order and no position. The snapshot clears the unresolved entry, and the slot count omits working orders. Three more buys were allowed. The test at `tests/test_spike_fade_drop_arm.py:583-600` assumes expiration proves absence.

Reserve by order identity until a terminal result. Persist before dispatch, handle confirmed fills exactly once from either source, suspend new buys during uncertain account state and reconcile independently of the stream. Existing exits must keep running.

**A2 [CRITICAL] A late response for the old trade can remove the new trade's exit or settle it at the wrong price.**

`spike_fade_drop_arm.py:443-471,480-535`, `spike_fade_model_arm.py:444-480,487-510`, `spike_fade_sandbox.py:614-621`. I reproduced both cases on one coin across a bar boundary.

1. Delay an empty positions response for the old close. Deliver the old closing fill and closed event, then open and fill a fresh buy before returning the response. `ask_position` unconditionally removed the new held trade and position. Its sell then returned "already flat or a different position". The new leg remained eligible for an estimated settlement despite actual exposure.
2. Book an explicit filled close from its response after stream silence. Re-enter next bar. Replay the old reduce-only fill. The response path never marked that fill consumed. The replay debited the new leg at the old price, removed it and left the real second exit uncounted. The existing late-event test at `tests/test_spike_fade_drop_arm.py:422-446` has no intervening entry.

The same ownership check matters on snapshots. A closed position event without its fill leaves a leg blocking that coin until another reconciliation. A snapshot with a different position ID on an already held coin inherits ownership by symbol and replaces the saved ID (`spike_fade_sandbox.py:519-534`, `spike_fade_drop_arm.py:218-224`). That could close someone else's replacement position. Revalidate the same account, entry and position after every wait. Match settlements to the actual order and quantity, including late and partial fills. Quarantine a mismatch.

**A3 [HIGH] Failure and shutdown can stop looking while a buy can still fill.**

`spike_fade_drop_arm.py:537-587,778-795,859-865`, `spike_fade_arms.py:419-426,490-495`, `spike_fade_sandbox.py:918-965`. On arm failure the code cancels timers, waits for local send tasks, then intersects unresolved coins with a positions read. I returned no position before a late open. One GET erased the obligation. The arm reported nothing left, the late position had no close, and the other arm could run on. A position can be absent while an order remains working. A 404 is also treated as success by `shut` without a flat check.

The state-file stop retries known IDs and books a filled reply with a price. Missing IDs bypass it. The fresh final pass can skip a failed working-order read, miss a late fill, skip a missing quote, or print "closed" on a pending 201. It neither verifies flatness nor posts that fill to the ledger. An unanswered cancellation is also printed as cancelled. This affects PC stops and rollback too. Keep ownership until both orders and positions are conclusively resolved. On timeout, persist the outstanding work, report failure and identify the need for manual verification. Never equate process exit with flatness.

**A4 [HIGH] An account failure is saved without the instructions needed to finish it.**

`spike_fade_model_arm.py:512-531`, `spike_fade_drop_arm.py:218-244,311-316,393-400,589-603,634-640`, `spike_fade_sandbox.py:648-671,692-716`. Fail one second after entry and interrupt before the immediate close completes. Reload showed a new attempt but 599 seconds left on the old timer. A five-minute restart can leave about five more minutes of exposure. A dead immediate closer is repaired from that same old deadline. A buy sent before failure and filled after reload got a fresh ten minutes and was charged to the new attempt because its originating attempt was absent. The in-process test at `tests/test_spike_fade_drop_arm.py:712-728` does not reload.

A separate crash window exists during an ordinary entry. I captured three successive state images from a position-opened frame followed by a fill. The middle image had the timer and ID but no leg or seen fill (`spike_fade_sandbox.py:692-706` runs before `spike_fade_model_arm.py:444-459`). A restart seeing that holding skips adoption. Without a replayed fill it can sell with no result to book. Make the entire fill transition durable in one replacement.

The failure loop also cancels and closes *all* holdings. I passed one attempt with another trade open, then failed its successor before that trade was due. Both received immediate closes, contrary to the passed-trade treatment in `spike_fade_model_arm.py:24-26`. Save per-order attempt, disposition and immediate deadline atomically with the reset. Restore the same obligations on recovery. Distinguish passed, failed and current trades.

**A5 [HIGH] The simulated account can finish below its floor without failing.**

`spike_fade_model_arm.py:154-176,211-249,464-480`, `spike_fade_drop_arm.py:290-301,484-502`. The ordinary full-close formula correctly charges 0.01% on each fill. Open marks omit even the paid entry fee. Settlement checks only the target. On a test trade, gross equity was five cents above the floor, already about five cents below after entry fees. Closing at that bid left the flat account about ten cents below the floor with zero failures. Every subsequent stake was too small and no remaining leg could trigger a mark. A fill through the last quote can do this too.

Evaluate fee-inclusive equity on fills, marks, reconciliation and settlement, including the last exit. Use the same rule for direct answers and estimates. Record a failure exactly once and keep the target based on closed results. Missing quotes currently contribute zero unrealized P/L. Flag unobserved equity during gaps.

**A6 [HIGH] The first valid late quote can be overwritten, and buying can precede the pause.**

Packet lines 81-93, `spike_fade_drop_arm.py:282-316,342-391,688-701`, `spike_fade_sandbox.py:465-468`. The clock polls about every 250 ms. The hub holds only the newest quote. In a test the feed was down at ten minutes. It returned ten seconds later with a mid of 94.9 on a 98.9 touch. A second coin alerted, then the first rebounded to 98.9 within 100 ms. The first valid reading was -4.08949%. The program bought the second coin, recorded -0.045% and never paused. A quote inside the five-minute grace period can also be lost if the poll falls outside it.

Capture the due quote and the first eligible reconnect quote as events, and process due readings before admitting more buys. An admitted request can also sit behind the send lock and leave after the pause or halt (`spike_fade_arms.py:315-331`, `spike_fade_sandbox.py:291-300`). Recheck unsent buys at dispatch. Keep already transmitted orders under reconciliation.

**A7 [HIGH] The rollout's read-only check can send orders and change production state.**

Notes lines 139-140, `spike_fade_drop_arm.py:798-839`, `spike_fade_arms.py:558-573`, `spike_fade_sandbox.py:529-556,648-671,692-706`. The check builds ordinary arms, loads the run directory and starts their account loops. With a saved overdue holding and a matching mocked snapshot with an entry price, calling `check` saved both states and issued a close POST. Adoption can also cancel another tracked order. No new bar is required. On pristine flat accounts the close path was dormant.

The printed balance is the stored starting balance. A timeout can finish successfully while readiness is false. Use a separate snapshot observer with writes and non-GET methods disabled, require current balances, zero orders and positions, and complete feed coverage. Fail explicitly on timeout or unexpected state.

**A8 [HIGH] Shared read demand can exceed the key's budget and interrupt cleanup or restart.**

Notes lines 84-94, `deploy/spike-fade-drop-arm.service:7-24`, `deploy/spike-fade-model-arm.service:9-24`, `spike_fade_sandbox.py:280-325,330,921-939`, `spike_fade_arms.py:558-567`, `spike_fade_model_arm.py:696-701,826-833`, `spike_fade_drop_arm.py:792-795,859-865`. Using the limits in the work order, a two-account startup makes four GETs. A flat final pass makes eight more because each new runner rereads accounts and markets before orders and positions. Seven complete failing cycles can demand **84**, above the stated 60/hour, versus the notes' 56. A hard kill can skip cleanup, so 84 is a demand scenario, not an observed count.

A flat rollout with option A already requests 16 for the PC stops, 12 for the model restart, four for check and four for start. That is 36 before retries, fills, quotes or other clients. Space these against both rolling budgets. Two GET rate-limit sleeps alone can use 120 seconds of a 180-second stop timeout. Reserve capacity for recovery and stagger starts. An exhausted read budget can delay position discovery on either service even if order writes still work.

### B. Answers to the five restart questions

**1. What changes on stop or restart?** Notes lines 29-82,129-146 need the A3, A4 and A7 corrections. A successful ordinary model stop cuts trades short. If the account is flat on return but the closing fill is absent, the ledger waits 60 seconds and uses the then-current book or entry price (`spike_fade_model_arm.py:482-510`). The new runner can also take this estimate path after a final-pass close. Neither has an independent venue timer. Rollback needs a separate check of outstanding orders, positions and booked results on both accounts.

**[HIGH] An overdue model trade can exhaust all four tries without sending anything.** In an offline restart with the saved holding, its matching snapshot and no quote for four seconds, the timer consumed each try waiting a second. It finished with the trade held, zero POSTs and no closer. A later book did not restore it (`spike_fade_sandbox.py:712-731,760-761`). The model also skips the equity check until lines exist (`spike_fade_model_arm.py:386-390`). This is distinct from the known failure test.

**[MEDIUM] Flat state files do not guarantee a one-bar interruption.** Pending sends can be absent from disk. The clock waits for both accounts, then the next quarter hour. At each boundary it waits for missing bars before installing any lines. A brief touch then recovery during that wait is lost even with an active price connection (`spike_fade_arms.py:243-253,458-468,506-533`). A model level cached with yesterday missing can remain incomplete after history arrives (`spike_fade_model_arm.py:371-379,626-649`). The general "one bar at most" claim needs healthy streams, timely backfills and no pending work. Record actual coverage and missed intervals. Confirm a flat, idle window with entries inhibited before any restart. The first-start date normally survives via `spike_fade_arms.py:207-215`. Unlike the new state swap, that file and the model state are written in place, so a hard interruption during writing can also prevent reload.

**2. Is the one-line fix enough?** Prefer **A with additional safeguards** if the owner chooses a restart. An in-memory override that popped the old coin entry before a new fill passed the specific known-failure test (`tests/test_spike_fade_model_arm.py:363-395`, `spike_fade_drop_arm.py:589-592`). Popping a task reference does not cancel the task. The old loop checks its entry identity before its next attempt and the ordinary timer removes only itself (`spike_fade_sandbox.py:705-725`). An already transmitted close still targets its original position. There is no automatic duplicate for distinct IDs.

It does not repair an existing holding on snapshot, an exception, a quote outage, or the four-refusal limit. A duplicate notification for the same entry also needs an identity guard. Use per-position ownership, cleanup in a guarded finally block, and a watchdog with a usable price fallback. Test old task still running, same-coin reuse, restart without a quote and repeated refusal. B depends on noticing a failure and restarting both arms precisely during stress. C leaves that risk through expiry. Keep the current services undisturbed pending the owner's decision.

**3. What survives, and should buying wait?** Ordinary save and reload preserve both the pause and waiting readings across an account reset (`spike_fade_drop_arm.py:218-244,342-382`, `tests/test_spike_fade_drop_arm.py:260-350`). A completed pause extends from each bad reading, even when buying is already blocked. A7's check can touch those files. A6 limits which reading survives. Missed outage alerts are the acknowledged gap. I favor evaluating ten continuous minutes of valid lines and feed coverage before resuming the switched arm, measured from restored coverage. It can miss good trades and cannot recreate a 24-hour pause that should already have begun. That would change the approved comparison and needs the owner's decision.

**4. Other shared-key effects?** Yes, A8. Two price connections per service leave one spare under the stated limit. A further two-connection check or watch exceeds it. The nominal history rates of 20 plus 10 per minute leave no slack for repairs every 0.3 seconds or overlapping daily refreshes. History retries are bounded (`spike_fade_model_arm.py:109-112,599-649`, `spike_fade_drop_arm.py:703-724`). Market close code 4029 fails the hub, including via a feeder. Account close code 4029 follows reconnect logic, and a market handshake 429 backs off (`spike_fade_sandbox.py:491-503,798-812`, `spike_fade_model_arm.py:546-547`). The service settings limit starts including the initial start, with a five-minute restart delay on failure. They cannot guarantee recovery.

**5. Does every rule match?** No. In addition to A1-A7, these are the remaining checks against packet lines 49-125.

| Rule | Result at the pin |
|---|---|
| Universe, lines and direction | 34 configured symbols, excluding unavailable markets at startup. Twenty closed true ranges need 21 contiguous bars, with the correct shift, multiplier and minimum. The first eligible mid at or below the line fires once per coin and bar. No rise, forecast, price stop or profit target. See `spike_fade_model.py:59`, `spike_fade_study.py:100-111`, `spike_fade_sandbox.py:90-103,333-344`, `spike_fade_drop_arm.py:282-315`. Coverage depends on lines being ready. |
| Slots and sizing | Synchronous reservation handles ordinary simultaneous touches. The requested size is twice closed room, with a minimum and buying-power guard. The latter sums booked legs only. Under normal two-times-room sizing and three slots it has ample headroom. Unresolved exposure is missing in A1. Quantity is floored at the line, so actual notional varies. A test request at the minimum yielded 24.948 at the line after rounding. Clarify whether the minimum applies before or after rounding (`spike_fade_arms.py:302-327`, `spike_fade_sandbox.py:106-114`). |
| Timed sell | Normal fill plus ten minutes, price fallback, increasing retry delays and timer repair are present. The nine-try refusal test passes. One logical attempt can hide several HTTP sends under the same idempotency key. Transport retries have separate error logs (`spike_fade_drop_arm.py:404-478`, `tests/test_spike_fade_drop_arm.py:373-398`). See A1-A4 for exceptions. |
| Switch | Both arms store eligible drops before the order runs, including skips. Mid ratio less 0.045 percentage points, inclusive -3% threshold with tiny float tolerance, connected old book accepted, stale socket rejected, only the switched arm pauses. See `spike_fade_drop_arm.py:153-163,298-316,342-382,696-701` and A6. |
| Duration and extra controls | 28 days from run initialization, including downtime. The clock starts before accounts open. No new admissions after expiry, then wind-down. Prior lows are logging only. Both accounts must be active for startup (`spike_fade_drop_arm.py:328,650-654,732-743`, `spike_fade_arms.py:255-265`). **[LOW]** The sandbox safety halt uses strict less-than at `spike_fade_drop_arm.py:615-617` and `spike_fade_sandbox.py:622-628`. Exactly the stated loss still admitted a buy. Use inclusive comparison on both paths. |
| Sandbox boundary | CLI key-prefix rejection and fixed sandbox REST/account endpoints are present (`spike_fade_drop_arm.py:842-850`, `spike_fade_sandbox.py:65-68,175-185,321-329`). Direct Python constructors accept arbitrary strings. The prefix is a local guard, not authentication. The tracked-tree scanner and targeted searches found no exposed sandbox key, actual account ID or private deployment address in scope. This cannot certify ignored files or the running host. |

### C. Evidence and limits

**C1 [HIGH] Which three coins fill still decides survival.** Packet lines 463-476,500-509,523, receipt lines 981-983, `spike_fade_amended_switch.py:46-60,80-117`, `results/tvb58_switch.json:295-299,371-388`. Reading every drop removes dependence of the *pause signal* on slot assignment. It does not remove that dependence from account losses. Only 595 of 11,063 drops use measured first-print order, across eleven days. Other ties use random draws. The longer prop test omits the last 61 start dates in each period and uses two draws. The 28-day table uses four.

Replaying the later period at twice room with the amended rule, the same 459 eligible starts per draw and the published ordering function produced the following results.

| Tie seed | Passed | Failed | Still open |
|---|---:|---:|---:|
| 0 (published) | 417 | 0 | 42 |
| 1 (published) | 408 | 0 | 51 |
| 2 | 415 | 0 | 44 |
| 3 | 308 | 101 | 50 |

The earlier period had 259 eligible starts per draw. The published 89.87% passed and 0% failed are correct for seeds 0 and 1 in the later period. **All 101 failures in seed 3 occurred at 05:11 UTC on 2026-08-22.** This also explains the 28-day table's nonzero first failures. All 28 first-account failures across 786 starts x four draws shared this event and seed. For a fresh start that day, DOGE, WLD and XLM occupied the slots out of 22 drops at 05:09. The first bad reading came at 05:19. Trying each possible triplet first that minute produced 276 failures in 1,540 combinations through day-end.

This is a sensitivity test. The actual order on August 22 is unknown. The replay adds each position's worst move in the minute simultaneously and clips favorable marks to zero (`spike_fade_switch.py:119-120`, `spike_fade_deploy_check.py:85-99`). In the example, losses plus costs consumed 106.3% of room at those lows versus at most 68.5% using simultaneous minute closes over the hold. Neither establishes the real intraminute path. Show matched seeds, eligible starts and unique failure events. Do not convert these counts into failure probabilities.

**C2 [MEDIUM] The tape lookup can replace the crossing price with a later trade.** `review/rb_first_touch.py:45-52,65-73` records the first crossing's millisecond. `spike_fade_amended_switch.py:164-169` and `spike_fade_drop_arm_replay.py:244-255` retrieve the *last* row of that millisecond. Of 578 comparisons, 275 selected a later row and 46 had already bounced above the line. XMR on 2024-12-09 at 21:03:07.425 UTC went from a first mid of 171.68 to 170.08 in that millisecond. With the same exit, -3.872% became -2.967%. Keeping the actual crossing row changes 100 bad readings to 101 and 98 joint flags to 99 (`results/tvb58_tape.json:18-24`). The 13 early warnings on October 10 and zero at 5% survive. Preserve the row and price.

The mid is reconstructed from the latest trade on each side. On the original comparison both methods had a bad reading on the same eight of eleven days. A repeated bad reading may just extend a pause. Fewer bad readings do not establish fewer live activations as packet lines 497-498 predict.

**C3 [MEDIUM] The older prop simulation changes the past when it extends a run.** `spike_fade_accounts.py:134-143,227-237`, `results/tvb53_spike_fade_accounts.json:6760-6774`, receipt lines 741-753. The day sequence stays fixed, but ties are redrawn from day one when an open run extends from 120 to 400 to 1,095 days. At four times room, market costs, seed 71, 27 of 300 runs ended inside a segment previously deemed open. Draw 35 (zero-based) extended after day 120 and failed on day 20. Preserving the prefix on the same draws moved passed/failed/open from 167/128/5 to 172/120/8. The historical correction to the optimistic alphabetical reading still matters. TVB-54 and TVB-55 reuse this helper (`spike_fade_model_stress.py:202-213`, `spike_fade_unseen.py:186-204`). TVB-58 uses another engine.

Also, `spike_fade_accounts.py:81-105,121-125` assigns whole-hold adverse movement at entry, excludes costs from that movement and checks marked drawdown and failure only at entries. A final gross-flat trade loses its fees but can show zero marked drawdown. Treat this as a stress approximation. Preserve tie sequences and check fees and equity through settlement.

**C4 [MEDIUM] One historical model feature depends on future rows.** `spike_fade_model.py:222-235` fills missing liquidity ranks with the maximum over the entire table before the rolling fits (`spike_fade_model_stress.py:59-80`, `spike_fade_unseen.py:114-118`, `spike_fade_switch.py:90-91`). The reserve maximum of 144 first appears on 2025-05-25. It fills 280 earlier missing values. A fixed 999 sentinel reproduced all 6,128 scored forecasts to tolerance. Using a running maximum instead changed 157 decisions and the picked-drop mean from +0.371% to +0.353%. This shows a future-dependent input and sensitivity to missing-value treatment. It does not demonstrate profit inflation. Fix the sentinel in advance and test that appending later rows cannot change prior features. The drops program has no model.

**C5 [LOW] Preregistration and reporting corrections.**

- TVB-55's minute test starts in June 2025, but its daily warmup includes April and May (`spike_fade_unseen.py:47-52,66-89`, `SPIKE_FADE_UNSEEN_PREREG.md:12`, `SPIKE_FADE_SWITCH_PREREG.md:3-12`). The cached daily manifest predates the TVB-56 preregistration. Qualify "unopened" accordingly. I found no evidence that reserve trade outcomes informed the rules.
- TVB-56 prescribed ten coins. The crowd rule counts alerts (`SPIKE_FADE_SWITCH_PREREG.md:26`, `spike_fade_switch.py:179-184`). At 20:07 UTC on 2024-12-18 DOGE appeared twice among ten alerts on nine coins. Counting distinct coins changed reserve return/drawdown from 10.874%/3.933% to 10.840%/3.938% across 100 draws. Same conclusion. This variant is absent from the new program.
- "Every day" also overstates earlier prop coverage (`spike_fade_switch.py:398-399,489-492`, receipt lines 893,938). Reserve starts were 259/320 for Elite and 169/320 for Ascent. Receipt lines 923-928 put the middle period below the newest on average return. Correct "newest pays the least" to the specific comparison with the oldest.
- `SPIKE_FADE_REVIEW_ANSWER.md:558-560,571-572` overstates exact feature parity. Of 34,984 joined rows, 67 had differing non-rank flags, all outside the traded universe for this comparison. The project requires complete prior weeks/months. The rebuild aggregates partial periods (`spike_fade_study.py:125-137`, `review/rb_model_history.py:134-160`). The broad agreement survives.
- `spike_fade_drop_arm_report.py:63-71,87` uses `spike_fade_model_arm_report.py:80-91,144-145`. A permitted touch is called traded even when never filled, as `tests/test_spike_fade_drop_arm.py:833-850` demonstrates. The attempt counter also increments before sending. Report admitted, sent, filled and settled separately. Group retries by trade across restart and distinguish total execution P/L from the active attempt's booked P/L.

### What reproduced

- **TVB-52.** The cached alert-clock replay matched `results/tvb52_spike_xyz_clock.md`, including the pace section. Its rolling baselines are shifted (`spike_xyz_clock.py:181-205`). This measures alert frequency on the sampled universe. No Pine changed in the range.
- **TVB-53 to TVB-55.** The model beat 59/60 placebo averages on the design sample, yet buying every drop had nearly the same mean (receipt lines 764-789). Rehearsal matched except excluded funding. The four TVB-55 means were negative after cost. The 4,547 buys averaged -0.274%, with the 90% interval spanning zero. The 184 crash-day alerts averaged -10.37%. Excluding that day and trying stops came later. Keep the original reading (`results/tvb55_unseen.json:8-86`, receipt lines 822-856).
- **TVB-56.** The original four reserve runs reproduced, including +0.244% per taken trade with no switch. All lower bounds were positive. None of the alternatives improved return divided by drawdown there (`results/tvb56_reserve.json:7-66`). This scores trades admitted to slots, unlike TVB-55's all-alert test. The code history supports the primary tests being fixed in `09af3ff` and `a1b1ea9` before their result commits. Git cannot establish what a person had seen.
- **TVB-57/58.** The independent tables agreed on 21,177 shared alert outcomes. Two additional June boundary alerts came from joined history. The original future-price perturbations passed 18/18 detection and 8/8 account cases (`review/rb_lookahead.py:66-144`). They did not exercise C4. The saved live match found all 65 touches but also five replay-only drops (`results/review_claim8_live_match.json:6-14`). Copied model logs contained 65 touches, 18 entries and 18 first-attempt closes per arm. All entry replies preceded their stream fills. No missing exit appeared in that sample.
- **Packet section 13.** All six main return/drawdown pairs reproduced over 40 order draws. In the later period the old switch gave 12.7% drawdown under the measured ordering convention, the amended switch 5.9%, and no switch 12.2%. In the earlier period the amended switch reduced return from 39.3% to 20.7%. Its 28-day comparison lagged in 73.3% of overlapping windows. The amendment followed both samples. These are historical comparisons, with fixed round-trip costs and 10-to-11-minute bar holds. At a pass the bar replay drops remaining holdings immediately (`spike_fade_deploy_check.py:100-112`), whereas the program normally retains their slots through exit.
- **TVB-59.** The four cached-window runs reproduced the reported trade counts, rounded execution P/L and empty held sets (receipt lines 987-1007). Across 291 common alerts, all 93 bad classifications matched. The three outside-only alerts were benign. The switch reduced the crash loss and cost money on the other three days. Agreement is bounded. The outside comparison shares the reading formula, the replay substitutes instant fills, and the compared readings differed by up to 4.7628 points on October 10. Touch times differed by up to 108.815 seconds on December 4 (`spike_fade_drop_arm_replay.py:244-255,275-294`, `results/tvb59_program_on_2025-10-10.json:20-34`, `results/tvb59_program_on_2026-12-04.json:20-34`).

### Verification boundary

- `git log --oneline e0aa79b..1f670ed`, `git diff --stat e0aa79b..1f670ed` and `git diff --name-only 1f670ed --` established the 77-file scope. Checkout `060f308` differed only in the handoff and request. The inherited runners, model service and dependency lock were unchanged from the documented server revision. No host inspection.
- Existing virtual environment, Python 3.13.11 with `-B`, pytest via stdin, cache disabled, in-memory temporary paths and state replacement. Spike tests plus `tests/test_review_rebuild.py` gave **167 passed, 1 fixture skip, 1 expected failure**. Broader offline run including these gave **703 passed, 1 skipped, 1 expected failure, 60 deselected**. Exclusions covered network, unrelated file fixtures and viewer tests. This was not an unmodified full-suite run or a physical durability test.
- Used fake clocks and request recorders from `tests/test_spike_fade_drop_arm.py:53-147` for the additional event sequences. Replayed from local caches in memory, including `drive` and `outside` with disk writes suppressed. No new downloads, full archive checksum run or independent venue-limit verification. `scripts/secret_scan.py` reported 1,041 tracked files clean. No account or server connections, service operations, trading, implementation edits or git changes.

## 3. Actionable items

1. **[CRITICAL]** Persist unresolved entries and bind exits and settlements to their original position. Prove no fourth buy and no lost or duplicate close across silence, stale reads and same-coin reuse. See A1-A2, `spike_fade_drop_arm.py:258-271,522-535`.
2. **[HIGH]** Persist failure intent, verify flatness and fix fee-inclusive floor handling. Test partial fills, stop during entry, failure followed by immediate crash, missing quote and restart at the floor. See A3-A5, `spike_fade_model_arm.py:172-176,523-531`.
3. **[HIGH]** Process the first valid reading before new orders and test a batch straddling the five-minute deadline. See A6, `spike_fade_drop_arm.py:342-391`.
4. **[HIGH]** Isolate the check, correct the shared budget and stop instructions, and prove a dirty preflight cannot write. Bring the strengthened model repair and outage choice to the owner separately. See A7-A8 and B, `deploy/SPIKE_FADE_RESTART_NOTES.md:53-60,86-94,129-146`.
5. **[HIGH evidence]** Qualify zero failures and publish matched-order sensitivity before relying on it. Retain the original results alongside C2-C5 corrections. See `SPIKE_FADE_REVIEW_PACKET.md:476,500-509`.
6. **[HIGH release check]** After repairs rerun the normal suite, adverse sequences and four fixed windows. Explain every changed result. Preserve the planned Claude review and explicit owner decision before any stop, connection, restart or launch (`deploy/SPIKE_FADE_RESTART_NOTES.md:124-143`).
