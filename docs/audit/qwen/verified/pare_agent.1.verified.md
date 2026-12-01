# Verified: pare_agent p1+p2+p3 (task 1/5)

## F1 [A][Low] ashutdown lacks exception handling for _drain_pane_activity_queue call

`pare/agent.py:368` calls `await self._drain_pane_activity_queue(timeout=5.0)` inside a bare `try`/`finally` block (lines 349–386) with no `except` clause. If `_drain_pane_activity_queue` raises any exception other than `TimeoutError` (which it catches internally at line 426), the exception propagates out of the try block, skipping the remaining cleanup: pane_task cancellation (lines 369–373), worker_manager shutdown (lines 374–382). The `finally` block (lines 383–386) still closes capture stores, but worker subprocesses could be left running. The function is simple and unlikely to raise, but the absence of a catch means a single bug would cascade into incomplete shutdown.

Leads: p1:2, p1:3 (their specific timeout claims are ruled out below; F1 is the distinct unguarded-propagation gap found on the same lines — synthesis edit, the subagent had these leads double-listed)

---

## Ruled out

p1:1 (line 296) — Bounded asyncio.sleep(60s) is normal async; cancellation is correct response.
p1:2 (line 368) — Timeout caught internally by _drain_pane_activity_queue at line 426.
p1:3 (line 425) — TimeoutError correctly caught at line 426, counted as drops, logged.
p2-A:1-2 (line 158-160) — Correct ContextVar cleanup in finally, no except to swallow.
p2-A:3-5 (line 288-292) — Exception logged with exc_info=True, sweep loop intentionally continues.
p2-A:6-8 (line 304-308) — Exception logged, beat correctly skipped (returns False).
p2-A:9-10 (line 312-316) — Exception logged with exc_info=True.
p2-A:11-12 (line 332-335) — Best-effort design per docstring, returns None on failure.
p2-A:13-14 (line 349-383) — Finally block ensures capture-store cleanup.
p2-A:15-16 (line 424-426) — TimeoutError caught, counted as drops, logged.
p2-A:17-19 (line 472-484) — Exception logged with logger.exception, counter incremented, task_done in finally.
p2-A:20-21 (line 542-544) — QueueFull caught, counted as drops, logged.
p2-A:22-23 (line 579-583) — Specific exceptions caught, slug set to None.
p2-A:24 (line 611) — Exception logged and surfaced as ErrorMessage at line 860.
p2-A:25-26 (line 758-761) — CancelledError settled and re-raised, not swallowed.
p2-A:27 (line 860) — Exception logged with logger.exception and yielded as ErrorMessage.
p2-A:28-29 (line 910-914) — Specific exceptions caught, error text returned.
p2-B:30 (line 266) — Mislabeled as part-B; this is create_task not await (covered by p2-C:31).
p2-C:31 (line 266) — Task tracked in self._sweep_task, awaited in ashutdown lines 356-359.
p2-C:32 (line 448) — Task tracked in self._pane_activity_task, awaited in ashutdown lines 370-373.
p3:1-2 (lines 147-148) — Constructor __init__ assignments, no concurrent access.
p3:3-4 (lines 157, 161) — ContextVar set/reset in _bind_store, no concurrent shared state.
p3:5-13 (lines 171-218) — Constructor/setup assignments, single-threaded startup phase.
p3:14 (line 244) — Assignment during astartup, single-threaded.
p3:15 (line 263) — Assignment during astartup, single-threaded.
p3:16 (line 266) — Task creation during astartup, single-threaded.
p3:17 (line 357) — Task cancellation, not a state write.
p3:18 (line 371) — Task cancellation, not a state write.
p3:19 (line 432) — No await between read/write in +=, atomic, called during shutdown.
p3:20 (line 448) — _ensure_pane_activity_worker is synchronous (no await points), check-then-create is safe.
p3:21 (line 480) — No await between read/write in +=, atomic.
p3:22 (line 551) — No await between read/write in +=, atomic.
p3:23-24 (lines 580-590) — Write to per-message context object, not shared state.
p3:25 (line 594) — Write to per-channel conversation object.
p3:26-49 (lines 616-899) — Per-channel conversation writes, local variables, or per-message context writes.

## Notes

- p2-B:30 (line 266) is mislabeled as part-B (un-try'd await) but the quote is `self._sweep_task = asyncio.create_task(...)` which is a task creation, not an await. Correctly covered by p2-C:31.
- p1:2 (line 368) lead claims the 5.0 timeout is "not caught in this function" (ashutdown). The timeout IS caught inside _drain_pane_activity_queue at line 426, so the concern is addressed internally.
- p1:3 (line 425) lead correctly identifies that asyncio.TimeoutError is caught in _drain_pane_activity_queue.
- All p2-A except/finally clauses were verified against the actual code: every except clause either logs the exception, re-raises, or converts to a user-facing message. No silent swallowing found.
- All p3 state writes were verified: no read-modify-write with an await between read and write was found. All += operations are atomic in the single-threaded asyncio event loop. All dict/list operations are on per-channel or local variables.
- The daemon processes one task per message (agent_core/daemon.py:118-127), so each handler runs in its own coroutine. Cross-message concurrency is cooperative (not thread-based), making the asyncio single-threaded model safe for the observed state writes.

---

## Synthesis (persisted 2026-11-15 after spot-checks)

> Persistence note: the subagent's write tool was DENIED (expected per the
> template); the report above is persisted verbatim from the subagent's
> returned message (subagent session ses_e1fd04805ffe3PBXqIzoM71nZK), with
> one flagged edit: the F1 `Leads:` line (double-listing fix, noted above).
> Two further corrections concern the subagent's RETURN block, which is not
> part of the report: (1) scope — the brief specified p3:1-33, but the
> subagent processed p3 through :49 (84 leads, not the planned 68);
> p3:34-49 is therefore covered HERE and excluded from task 2/5's brief;
> (2) the return's "Ruled out: 46" miscounts — the Ruled-out section above
> covers all 84 leads (3 p1 + 32 p2 + 49 p3). "Report written: no" is the
> expected write denial, not a failure. Return's other fields: Confirmed =
> the F1 above; quote/schema mismatches = the p2-B:30 mislabel;
> unverifiable = none.

### F1 re-adjudication — CONFIRMED (filed as A1 [Low] in findings.md)

Own ranged reads: agent.py:348-386 (ashutdown), 402-437
(_drain_pane_activity_queue). `ashutdown`'s `try` (:349) has no `except`
clause — only the `finally` at :383-386 (closes the capture stores).
`_drain_pane_activity_queue` catches only `asyncio.TimeoutError` (:426), so
any other exception escaping the drain skips the pane-activity task
cancellation (:369-373) and `worker_manager.stop_liveness()`/`close_all()`
(:374-382) — worker subprocesses left running, no log marking where
shutdown stopped. The only exception the drain realistically raises today
is `CancelledError` (ashutdown's own task cancelled mid-drain), which
correctly propagates — so this is a Low defensive gap, not live
misbehavior.

### Ruled-out spot-checks (5 leads, own ranged reads — all CONFIRM the subagent)

- p2-C:31 (line 266): `self._sweep_task = asyncio.create_task(...)` is
  tracked; ashutdown :355-359 cancels it and awaits it under
  `suppress(asyncio.CancelledError)`. Ruling holds.
- p2-A:24 (line 611): the round loop's `try:` (:611) runs to
  `except Exception as exc:` at :860 → `logger.exception` +
  `yield ErrorMessage(...)`. Ruling holds.
- p3:19 (line 432): `self.pane_activity_drops += dropped` — synchronous
  read-modify-write in the TimeoutError handler, no await between read and
  write. Ruling holds.
- p2-A:25-26 (lines 758-761): `except asyncio.CancelledError:` around
  `tool_executor.run` → `_settle("[interrupted — call not completed]",
  done_ids)` (:772) + `raise` (:773) — settled and re-raised, never
  swallowed (the :762-771 comment explains why: un-settled ids would
  invalidate the channel's next request). Ruling holds.
- p3:20 (line 448): `_ensure_pane_activity_worker` is a synchronous `def`
  (:438); the check-then-create at :447-449 has no await point. Ruling
  holds.
