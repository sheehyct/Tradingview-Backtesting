# TVB-60 Claude review of the drops-only program, after the Codex audit

> The second of the two reviews the owner asked for before any start (2026-12-23). The first is
> `docs/reviews/tvb59-codex-audit.md` (Codex, verdict BLOCK). This file says what was checked, what
> was changed and what was left as it is. It decides nothing: the start is the owner's.
>
> **Read it knowing who wrote it.** The session that reviewed is the session that made the changes,
> so this is not an independent review of the changes. The independent parts are Codex's audit
> (before the changes), a read-only agent that checked the changed program against MyFundedPerps'
> (MFP) documents, and a second reader given the diff to look for races (sections 7 and 8).

---

## 1. Metadata

- **Session:** TVB-60, 2026-12-23
- **Reviewed:** `analysis/momentum/spike_fade_drop_arm.py` and its report, the two edits to
  `spike_fade_sandbox.py`, `deploy/SPIKE_FADE_RESTART_NOTES.md`, and the evidence corrections, as they
  stand after commits `f94e331`, `6e3938f`, `8e88ffe`, `fcb8b45`, `da562e4` on `main`
- **Against:** `SPIKE_FADE_REVIEW_PACKET.md` section 2 (the approved rules), the Codex audit, MFP's
  documents (the `mfp-api` reference pages and OpenAPI file), and the sandbox logs on the PC
- **Nothing was stopped, started, installed or connected to.** No server, no MFP account, no order.

## 2. In short

1. **Every finding Codex marked "before a start" was real in the code, and each is changed.** The two
   worst (a filled buy with no ten-minute sell and a fourth trade on three slots; a "read-only" check
   that could send sells) are closed, with a test built from Codex's own sequence for each.
2. **"No account failed" was true for the orderings tested, not for the rule.** One morning,
   2026-08-22, can take a fresh $10,000 account through its floor at 2 x room depending on which
   three of 22 coins get the slots. On that morning's real trades about one set of three in ten
   does it; the three the tape shows first do not (low $9,562). The switch cannot help there.
3. **A second reader found seven more defects after all of that, on rare paths, and each was
   real** (section 8). They are fixed. Read it as a measure: a careful pass over this program still
   turns up ways a buy can end with no sell when two things go wrong at once.
4. **The four crash days replay to the cent as before the changes**, and a fifth window (that
   morning) was added. The review knows of nothing still open that must be fixed before a start.
   That is not the same as proven safe: section 9 lists what no test or replay here can show.

## 3. Codex's findings, one by one

"Confirmed" means the fault was reproduced here in the old code by a test, or read in the code where
a test was not practical. Test names are in `tests/test_spike_fade_drop_arm.py` unless marked.

| Codex | Confirmed | What was done | Tests |
|---|---|---|---|
| A1: a filled buy can lose its slot and never get a sell | Yes | MFP's answer "filled" books the trade and starts its ten minutes. A buy of unknown fate keeps its slot until proof. No new buy while the account stream is down. A position with no trade in the book for 10 s is given one from MFP's fills. | `..answers_as_filled_is_a_trade_at_once..`, `..streams_copy_of_an_answered_buy..`, `..stream_shows_before_its_answer..`, `test_time_alone_frees_no_slot..`, `..snapshot_without_the_buy..`, `test_no_buy_while_the_account_stream_is_down`, `..position_with_no_trade_in_the_book..`, `..unknown_fate_is_looked_up_once..` |
| A2: a late answer for the old trade can hit the new one | Yes | A read, a sell or a result is applied only to the trade it was sent for. A close's order id names the buy it closes. | `test_a_slow_read_does_not_erase_a_newer_trade..`, `test_an_old_trades_late_events..`, `..snapshot_does_not_drop_a_trade_that_has_only_just_filled`, `..trade_with_no_position_is_settled..` |
| A3: a failed arm and a stop can stop looking | Yes | A failed arm keeps a buy of unknown fate on its list for 90 s of reads. The stop reads both accounts after closing, says "flat, confirmed by MFP" or what is STILL OPEN, and ends with an error if it could not confirm. | `test_a_failed_arm_keeps_a_buy_of_unknown_fate..`, `test_the_last_look_*` (five) |
| A4: a failed account saved without its instructions | Yes | Every open trade is marked due now before the failure is saved. The trade's record and its timer are saved together. A buy still on its way is saved as the failed account's. | `test_a_failed_account_is_saved_with_its_trades_due_now`, `..fails_and_the_program_dies..` |
| A4, last paragraph: a failed account also closes a passed account's leftover trade | Yes, by reading | **Not changed.** The approved rule says a failed account closes every open trade. | - |
| A5: the account can end below its floor without failing | Yes | Equity counts the entry fees paid on open trades and is looked at when a trade closes (owner's ruling 3). | `test_the_floor_counts_the_fees..`, `test_the_floor_is_looked_at_when_a_trade_closes` |
| A6: buying can precede the pause; a late reading can be overwritten | Yes, both | A due reading is taken before the next alert is judged; a buy that waited is held back if the pause began meanwhile. Each reading is the book held when its ten minutes are up, and after an outage the first book back. | `test_a_bad_reading_is_taken_before..`, `test_a_buy_waiting_to_leave_is_held_back..`, `..book_held_at_ten_minutes..`, `..first_book_back..`, `..last_moment_of_the_five_minutes..` |
| A7: `check` can send orders and write state | Yes | `check` runs on an observer that loads nothing, writes nothing, logs nothing and refuses any request but a read. It fails unless both accounts are active and empty and every coin has a line and a book. | `test_check_reads_and_does_nothing_else` |
| A8: the read budget can be exceeded | Partly: see section 6 | Notes recounted (2.4). The stop is bounded in time. | `test_a_last_look_that_hangs_is_cut_off..` |
| B, extra: an overdue trade on Sandbox 6/7 gives up after four seconds with no price | Yes | Fixed in the shared runner (owner's ruling 1): a second with no price is waited out, not counted as a try. | `test_a_trade_due_with_no_price_yet..` in `tests/test_spike_fade_model_arm.py` |
| B, known gap: no timed close after a failed account on Sandbox 6/7 | Yes (known) | Fixed in the shared runner. The known-failure mark is gone. | `test_the_first_trade_after_a_failed_account_gets_its_timed_close` |
| B: "one bar at most" for a restart | Yes | Notes reworded: it holds only with every feed healthy. No code. | - |
| Low: the broken-program stop was one cent late | Yes | Acts at exactly $3,000 down. | `test_the_broken_program_stop_comes_before_mfps_own_limits` |
| Low: the key check sat only at the command line | Yes | Also refused where the program is built. | `test_a_key_that_is_not_a_sandbox_key_is_refused..` |
| C1: which three coins fill decides survival | Yes, reproduced exactly | Eight orderings run; that morning's trades fetched and replayed. Packet 13.1, 13.3, 13.4 and the receipt corrected. | `results/tvb60_slot_order.json`, `tvb60_triples.json` |
| C2: the tape lookup used a later trade | Yes, reproduced exactly | The crossing trade is kept. 100 / 98 bad readings become 101 / 99. | `results/tvb58_tape.json` |
| C3: the older prop simulation redraws the past | Not rerun | Dated correction in the receipt, labelled as Codex's numbers. | - |
| C4: one model input depends on later rows | Not rerun | Dated correction in the receipt. The drops-only program has no model. | - |
| C5: wording and the report's "traded" | Report: yes | The report says traded only when the buy filled. The wording corrections are in the receipt. | `test_the_report_reads_what_the_arms_write`, `..stream_alone_showed_as_filled` |

The changed test file was run against the unchanged program first: 19 tests failed and 18 could not
run. Each test added after that (the MFP document check's six, the dead-program one, the three on the
reading, the eleven from the second reader, the two in the shared runner's file) was seen to fail on
the code before its change, except one of three variants of the second reader's first case.

## 4. The program against packet section 2, line by line

| Approved rule | Where | Result |
|---|---|---|
| The 34 coins, 24 hours | `MFP_SYMBOLS`; a coin MFP is not trading at the start is left out and logged | Matches |
| Normal range: mean true range % of the last 20 closed 15-minute bars | `scanner_lines` (shared, unchanged): 21 bars in a row are needed, else no line for that coin | Matches; read again here |
| Line: last close less the larger of 0.75% and 3 x the range | same | Matches |
| Entry: first book in the bar with its middle at or below the line, one market buy | `DropArm.on_book`, `fire` | Matches |
| One buy a coin a bar; none while held | `fired`, `blocked` | Matches |
| Exit: market sell 10 minutes after the fill; refused closes retried until flat, each try logged | `enter`, `on_entry_fill`, `close_when_due`, `close_now` | Matches. The ten minutes run from MFP's own fill time when its answer carries one within a minute of ours |
| No stop, target, short or model | nothing in the file; up alerts ignored | Matches |
| 3 open at most; more are logged and skipped | `busy`, `blocked` | Matches after TVB-60: a buy of unknown fate and a working order hold a slot too |
| Size 2 x (closed balance - $9,500) at the alert | `Eval.stake` (shared) | Matches |
| Not sent under $25 or past 2 x the closed balance | same | Matches. The $25 is tested on the dollars asked for; the coin's lot size rounds the order down, so a $25.00 trade can go out as $24.95 (Codex's example). Left as it is |
| $10,000; fails when equity touches $9,500; passes at $11,000 closed; then a new $10,000 | `equity_now`, `check_floor`, `fail_attempt`, `Eval.settle` | Matches after TVB-60 (fees in the floor, floor checked at a close) |
| Fees 0.01% a fill in that account | `FEE_RATE`; the sandbox's own 0.03% is logged only | Matches |
| 28 days | from the first start, downtime included | Matches |
| Switch 1: every drop alert read, whatever happened to it | `on_book` stores the reading before the buy is decided | Matches |
| Switch 2: middle at the touch to middle ten minutes later, less 0.045; -3.00 or lower trips | `reading`, `is_bad` | Matches |
| Switch 3: 24 hours from the reading; every new bad one starts them again | `take_readings` | Matches |
| Switch 4: the book held at ten minutes; after an outage the first book back, up to 5 minutes late | `DropHub.on_book`, `take_readings` | Matches after `fcb8b45`. Before it, a book up to a quarter second later could stand in |
| Switch 5: waiting readings and the pause survive a restart and a new account | state file | Matches |
| Switch 6: both accounts log every reading, only Sandbox 9 acts | `spec.switch` | Matches |

Nothing was found in the program that trades and is not in the table. The extra controls (the
$3,000 broken-program stop, standing down when MFP ends an account, the distance to prior lows in the
log) are listed in the packet under "Settled in the build".

## 5. The five restart questions

Answered in `deploy/SPIKE_FADE_RESTART_NOTES.md` section 5, each checked against the code. In one line
each: (1) section 2 was wrong in three places and is rewritten; (2) the one-line fix covers the gap
found, and the second gap Codex found is fixed with it; (3) the owner ruled no wait after an outage;
(4) the shared key can hurt the running service through the read budget in a crash loop, the five
price connections, and an older program's `check` run beside it; (5) three lines of the packet did
not match and now do.

## 6. Where this review differs from Codex

- **The read budget: 56 an hour in the worst case, not 84.** MFP's documents put the market list
  (`GET /v1/markets`) outside both read limits, and Codex counted it. A start is 2 counted reads, a
  flat stop 6. Seven failed starts-and-stops in an hour (3 of the new service, 4 of the running one)
  are 56 of 60. **The margin is 4 reads, which is thin**, and anything open at a stop adds up to 6
  more. The rollout's own reads are 24 if all is flat, not 36.
- **Partial fills are not handled, and Codex asked for a test of them.** MFP's documents say a market
  order is never left partly filled, and all 103 buys in the PC's logs were answered whole. If MFP
  ever sent one, the position would still be sold whole at its time (a close names no size); the
  simulated $10,000 account's result for that trade would be wrong.
- **The list of unknown buys is not written to disk; Codex asked for that.** After a restart the
  account's snapshot shows any position or working order, and a position with no trade in the book
  is given one from MFP's list of fills. What is saved is which $10,000 account each buy on its way
  belongs to.
- **Codex's 276 failing sets of three on 2026-08-22 are from the bar replay.** On that morning's real
  trades it is 132 to 169 of 1,540. Both are in the receipt. Neither is a failure rate.
- **Codex favoured ten clean minutes before the switch account buys again after an outage.** The owner
  ruled no wait. The program prints and logs how long it was away.

## 7. The check against MFP's documents

A read-only agent read the changed program against the reference pages, the OpenAPI file and the
PC's logs. Every request shape, field name and order id was confirmed. Facts it settled that the
design rests on:

- A market order's answer "filled" is final and carries the fill price. In the logs the answer's id
  is the stream's fill id in 103 of 103, and a position keeps one id from open to close in 163 of 163.
- A snapshot follows every new stream; MFP's own "feed is behind" flag is in the heartbeat.
- A close that MFP answers 404 means "not found or not yours", not "flat": the program confirms with
  a read.
- MFP's stream can deliver an event late and out of step with the answer to a request.

Its six points that would change behaviour, each checked here against the code:

| Point | Outcome |
|---|---|
| The stop's last look gave up after one busy answer on the orders read | Fixed: read once more, and positions are closed even when orders cannot be read |
| A cancel is only a request: the order can fill first | Fixed: the orders are read again after a cancel |
| A late copy of a buy could reopen a trade already sold and booked | Reproduced by a test, fixed |
| "MFP's feed is behind" could overwrite "no snapshot yet" as the reason the stream is down | Fixed |
| A 409 on a buy (order id used before) was treated as a refusal | Fixed: unknown fate, the slot is kept |
| MFP's "reconnect" notice is not seen as a drop until the next hello, about ten seconds | **Not changed.** It would be a third edit to the shared runner. A buy leaving in those seconds is still booked from MFP's answer |

## 8. The second reader

A separate agent was given the change and asked to look for orderings of events that go wrong,
without being told what to expect. It read the final file, wrote ten proofs, and ran about 5,000
random trades through the program against a stand-in for MFP with lost and slow answers, refusals,
stream drops, a late feed and floor hits. In those random runs: never more than three open, flat at
the end, every trade booked once, the latest sell 224 seconds late.

**It found seven defects, all on rare paths, and all were real**: nine of its ten proofs failed on the
program as it stood, and all ten pass now. Each has its own test in the repo.

| # | What went wrong | What it needs | Now |
|---|---|---|---|
| 1 | The late events of a trade already bought and sold from MFP's answers put its position back. The trade was then settled a second time as an estimate ($10,005.76 became $9,965.97 in the proof), or a new trade's sell went to the old position | MFP's stream minutes late | Every late event of a position already closed and booked is left aside; what a read says replaces the id held |
| 2 | A buy with no answer, whose position showed on a snapshot while MFP held back the fills read, lost its slot after 90 seconds. An arm that then failed did not sell it | A lost answer, a held-back read and a failed arm together | The slot is kept while a position is on the coin |
| 3 | A buy's fill arrived as a replayed event before its slow answer. The answer found a record in its way and set no sell | A stream drop in the fraction of a second a buy's answer is out, and MFP replaying | The answer takes that record over |
| 4 | A failed arm did not take up a trade the stream showed after its first read. The sell waited 5 or 15 minutes for the next read | A failed arm with a buy unanswered | Taken up in its next round, half a minute at most |
| 5 | At a stop, a trade in the state file was not sold when MFP would not let the fills be read | A stop within seconds of a buy, and a held-back read | The state file's trades are sold first. The fills are read only for a position the file does not know, for 15 seconds at most |
| 6 | A due sell waited behind the read of the fills for another coin | A held-back read | The read runs beside the sell |
| 7 | A sell whose own fill took the account through the floor was sent a second time (MFP answered "not found") | The fill and the position's closed event arriving apart | Not sent |

Found here while checking number 3, and fixed with it: **a replayed fill of a buy whose answer was
lost altogether opened a record but no trade.** Ninety seconds later its slot was freed, the record
was settled as an estimate, and the real position had no sell. One network blip at the moment of a
buy could cause both halves. A replayed fill of a buy of unknown fate is now a trade.

The second reader found no way to a fourth open trade, no way to sell a position the arm did not
open, and nothing wrong in the reading code, the 409 change or the saved account of a buy on its way.

**How rare.** In the logs on the PC, the six arms run so far opened the account stream 125 times,
71 of them after a drop. Every time MFP gave a new stream with a snapshot, never a kept stream with
replayed events, and none of 328 fills was a replayed one. Numbers 1 and 3 need what has not been
seen yet. Numbers 2, 5 and 6 need MFP to hold back a read at the wrong moment, which the shared read
budget makes possible.

Limits: the random runs were on the afternoon's earlier versions, not repeated on the final file. No
crash-and-restart was in them.

## 9. What is left as it is, and what none of this can show

Left, and why:

- A failed $10,000 account closes every open trade, a passed account's leftover included (approved).
- An account between $9,500 and $9,512.50 with nothing open can neither trade (under $25) nor fail.
  The replay has the same corner. Landing there takes losing all but the last $12.50 of the room
  without the equity touching the floor on the way: a narrow band.
- Someone else trading the same sandbox account on a coin the program holds can have that position
  closed by the program's timer. The program cannot do this to itself.
- No lock stops two copies of the program running on one folder. `check` can no longer write, which
  was the way it could happen by accident.
- The ten seconds after MFP's "reconnect" notice (section 7).
- The report splits an alert into traded, sent with no fill seen, and not traded. Codex's fuller
  split (admitted, sent, filled, settled, by trade across restarts) is not built.
- Alerts that fire while the program is down are never read (the owner's ruling 2).

What no test or replay here can show:

- **How MFP's sandbox behaves in a real crash.** Every replay fills at once at the traded price, with
  flat fees and no slippage. The stand-in for MFP in the tests answers as the documents and one
  quiet week of logs say it does.
- **The first seconds of a wave.** Which three coins a live feed shows first inside one second
  decided 2026-08-22, and a replay cannot settle it. The program also leaves 0.6 seconds between two
  orders, which the replays do not model.
- **Faults in pairs.** Most tests take one fault at a time (a silent stream, a slow read, a crash at
  one moment). Most of the second reader's seven needed two things at once. More pairs exist than
  were tried.
- **A stream MFP keeps and replays.** The program's handling of it rests on MFP's documents alone:
  it has not happened once in the logs.
- **The server.** Nothing was run there. The changed shared runner has been tested on the PC only;
  the service on Sandbox 6 and 7 still runs the old code until it is restarted.

## 10. What was run

- The whole suite: **809 passed, 3 skipped, no known failure** (before the session: 761 passed, 3
  skipped, 1 known failure). The program's own test file went from 33 tests to 79. Ruff clean.
- The second reader's ten proofs, kept outside the repo: 9 failed before its fixes, 10 pass after.
- The changed program on the real trades of five windows: the four crash days of TVB-59 and
  2026-08-22 04:30 to 06:30 UTC. Trades, results, the failed account and the switch times of the four
  days are as stored before the changes. Receipt, section TVB-60.
- `spike_fade_amended_switch orders`, `triples` and `tape`: the eight orderings, the 1,540 sets of
  three, the corrected touch price.

## 11. If it has to be undone

The commit before any code of this session is `5c99e8d`. Each part is its own commit: `f94e331` the
shared runner (the only one that touches the program on Sandbox 6 and 7, and only once that service
is restarted), `6e3938f` the drops-only program, `8e88ffe` the evidence, `fcb8b45` the reading,
`da562e4` the second reader's fixes.
