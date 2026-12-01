# Verified: pare_tui_panes_uart p1(3)+p2(12)+p3(21) (task 1/4)

(Persisted by synthesis after re-adjudication + spot-checks — subagent
write denied, expected. F1 re-verified by synthesis own ranged reads;
wording below is synthesis' corrected version.)

## F1 [A][Low] `submit()`'s finally-await (:393) is unguarded — a raise in `_log_activity` would skip the "send failed" marker and lose the captured send error from the pane

`submit` (uart.py:386–395) attempts the write in a `try` (:388–389),
captures any exception into `error` without re-raising (:390–391), and
emits the "sent" activity record in an unguarded `finally` await:
`await self._log_activity("sent", data, self.cursor, self.cursor)`
(:392–393). Only after the `finally` does the error become visible:
`if error is not None: self._mark(f"send failed: {error}")` (:394–395).
The `finally` await is NOT covered by the `except` (:390) — if
`_log_activity` raises, that exception propagates out of `submit` (to
`on_input_submitted` :202 and Textual's handler machinery), the `_mark`
at :395 never runs, and the captured send exception is lost from the
pane. `_log_activity` (uart.py:444–481) is currently no-raise in practice:
the `PaneActivityMessage` construction (:456–465) is a plain
`@dataclass` with no validation or `__post_init__`
(pare/protocol.py:13–33) and its inputs are pre-typed values, and the
only await in it — `self._daemon_session.send(msg)` (:467) — sits inside
its own `try/except Exception` (:466–478) → `logger.exception` +
first-of-streak marker. The `daemon_session=None` path returns at :454–455.
So there is no realistic trigger today — a defensive gap, not live
misbehavior, the mirror of A1 (A1: a MISSING except in `ashutdown`'s
try/finally skips daemon cleanup; here an UNGUARDED finally-await skips
the operator's error display). The file's own comment (:131–138) shows
the author anticipated exactly this class of raise (`_daemon_session.send
can raise`) and guarded it — the one remaining unguarded await in the
path is the finally-await itself.

Leads: p2:B:10 (the finally-await at :393, mislabeled part-B — see
Notes), related p2:A:5 (the `finally:` clause at :392).

## Ruled out

p1:1 (line 46) — Documented constant with measured RTT rationale (spec §6.2 floor rule in :41–45).
p1:2 (line 107) — Constructor parameter default; actual polling is a bounded Textual timer.
p1:3 (line 117) — Constructor argument pass-through to parent; bounded by Textual timer.
p2:A:1 (line 187) — `NoMatches` is expected when input child hasn't mounted; returning is correct.
p2:A:2 (line 238) — Exception handled via `_fail(exc)` which sets healthy=False, records error, and calls `on_error(exc)`.
p2:A:3 (line 334) — `NoMatches` is expected when log child hasn't mounted; returning is correct.
p2:A:4 (line 390) — Exception captured in `error`; `finally` ensures logging; error shown via `_mark` at line 395.
p2:A:5 (line 392) — Finally block correctly ensures activity logging unconditionally after any send outcome.
p2:A:6 (line 468) — Exception logged via `logger.exception` plus visible marker on first failure of streak (meets R4 "not silent").
p2:A:7 (line 479) — Else clause correctly resets `_log_send_failure_marked` on successful send after a previous failure.
p2:B:8 (line 202) — Plain await in async handler `on_input_submitted`; properly awaited.
p2:B:9 (line 248) — Plain await in async method `advance`; properly awaited.
p2:B:11 (line 439) — Plain await in async method `_flush_observed`; properly awaited.
p2:B:12 (line 467) — Await inside a try/except block that catches all exceptions from `_daemon_session.send`.
p3:1 (line 139) — Constructor-only assignment; no awaits between read and write.
p3:2 (line 144) — Constructor-only assignment; no awaits between read and write.
p3:3 (line 149) — Constructor-only assignment; no awaits between read and write.
p3:4 (line 152) — Constructor-only assignment; no awaits between read and write.
p3:5 (line 153) — Constructor-only assignment; no awaits between read and write.
p3:6 (line 154) — Constructor-only assignment; no awaits between read and write.
p3:7 (line 155) — Constructor-only assignment; no awaits between read and write.
p3:8 (line 156) — Constructor-only assignment; no awaits between read and write.
p3:9 (line 288) — Synchronous write on main event loop; read in `_sync_input_state` runs synchronously on the same loop with no awaits.
p3:10 (line 331) — Synchronous list append on main event loop; no awaits between read and write.
p3:11 (line 417) — Synchronous write on main event loop; no awaits between read and write.
p3:12 (line 422) — Synchronous write on main event loop; no awaits between read and write.
p3:13 (line 423) — Synchronous write on main event loop; no awaits between read and write.
p3:14 (line 424) — Synchronous write on main event loop; no awaits between read and write.
p3:15 (line 426) — Synchronous write on main event loop; no awaits between read and write.
p3:16 (line 434) — Synchronous write on main event loop; no awaits between read and write.
p3:17 (line 440) — Synchronous write on main event loop; no awaits between read and write.
p3:18 (line 441) — Synchronous write on main event loop; no awaits between read and write.
p3:19 (line 442) — Synchronous write on main event loop; no awaits between read and write.
p3:20 (line 478) — Synchronous write on main event loop; no awaits between read and write.
p3:21 (line 480) — Synchronous write in else clause on main event loop; no awaits between read and write.

## Notes

- p2:B:10 (line 393) is mislabeled: the lead says "un-try'd await in
  loop/background fn" but the await is actually inside a
  `try/except/finally` construct, and the issue is not that it is
  unguarded in general — it is that the `except` clause does not cover
  the `finally` block, so a `_log_activity` exception would mask the
  original send error. (Instance of the p2-B sub-flavor: the quoted
  line sits in a try/finally, not bare.)
- p1 leads (1–3) are about a constant and constructor parameters, not
  actual waits or timeouts in code. The actual polling is a Textual
  `set_interval` timer, which is inherently bounded.
- p3 leads are all either constructor assignments (sync `__init__`
  :100–157) or synchronous writes on the single event loop with no
  awaits between read and write. No lost-update or concurrent-read
  hazards exist.
- All `except` clauses in this file (lines 187, 238, 334, 390, 468) and
  the `else` at 479 were reviewed: none swallow without consequence —
  they return on an expected `NoMatches`, route to `_fail`/`on_error`,
  capture for marker display, or log with `logger.exception` +
  first-of-streak marker.
- Synthesis spot-checks (own ranged reads, all rulings hold): p1:1
  (:41–46 measured-RTT comment), p2:A:1 (:186–188), p2:A:2
  (:236–241), p2:A:4+A:5 + p2:B:10 (:386–395), p2:A:6+A:7 (:466–480),
  p2:B:12 (:466–467), p3:1–8 (:100–157), p3:9 (:286–289), p3:11–15
  (:399–426). Cross-file: PaneActivityMessage is a plain @dataclass
  (pare/protocol.py:13–33, no validation), so its construction at
  :456–465 cannot raise; Pane.send (pare/tui/panes/base.py:213–218)
  raises RuntimeError for no-session/no-input and delegates to
  source.send.
