# Verified: pare_tui_panes_base p1+p2+p3+p5 (task 1/1)

Source: `pare/tui/panes/base.py` (284 lines). 56 leads against 1 file.

(Synthesis persisted this report after the subagent's write was denied —
6th denied write of the audit — and after spot-checks: own ranged reads
over :63–94, :107–113, :118–134, :165–197, :244–284 confirm all 56
rulings; 0 subagent CONFIRMEDs to re-adjudicate; no flips. The
subagent's p5 RETURN (13/0/0) matches the mechanically measured verdicts
over the kept jsonl — no miscount this dispatch.)

---

## P1 — Timeouts / Waits (11 leads)

All 11 p1 leads are **ruled out**. The "timeout" leads (lines 67, 68, 113, 155, 162, 176, 197) are not blocking waits at all — they are default parameter values or calls to Textual's `set_interval`, which schedules an event-loop callback. The "event_wait" leads (lines 108, 116, 129, 191) are all `await` calls properly wrapped in `try/except` blocks in their enclosing functions:

- **Line 108** (`on_mount`): `await self.attach()` inside `try/except Exception` at :107–:112. Exception is caught, `_attach_failed` is set, `_fail_attach` renders and backs off, then `return` exits.
- **Line 116** (`attach`): pass-through `return await self.source.attach()` — the caller (`on_mount` at :107 or `_retry_attach` at :190) wraps it in `try/except`.
- **Line 129** (`advance`): `await self.source.read(self.cursor)` inside `try/except Exception` at :128–:132. Exception is caught, `_fail` sets health/error state, `on_error` renders, `_backoff` schedules retry, `return None`.
- **Line 191** (`_retry_attach`): `await self.attach()` inside `try/except Exception` at :190–:195. Same pattern as `on_mount`.

The "timeout" entries at lines 113, 155, 162, 176, 197 are all `self._reschedule(...)` calls — they stop the old timer and start a fresh `set_interval` at a new interval. These are non-blocking event-loop timers; there is nothing that can "time out" or "expire" in a way that loses work.

The default parameters at lines 67–68 (`poll_interval=DEFAULT_POLL_INTERVAL`, `max_backoff=DEFAULT_MAX_BACKOFF`) are configuration values, not waits.

---

## P2 — Exception Handling (4 leads, all part A)

All 4 p2-A leads are **ruled out**. Each `except Exception` is intentional and properly documented:

1. **Line 109** (`on_mount`): Docstring at :103–:105 says "An `attach()` EXCEPTION is a failure (spec I3): it is rendered in place via `on_attach_error` and retried with backoff on this pane's own timer — it never escapes to the app." The code does exactly this: sets `_attach_failed`, calls `_fail_attach` (which sets `healthy=False`, `last_error`, calls `on_attach_error`, then `_backoff`), and `return`s.

2. **Line 130** (`advance`): Docstring at :121–:126 says "Never raises: a source failure is caught here, turned into `healthy = False` / `last_error`, rendered via `on_error`, and answered with bounded backoff on THIS pane's own timer only." The code does this: calls `_fail(exc)` (sets health/error, calls `on_error`, backs off), returns `None`.

3. **Line 192** (`_retry_attach`): Same pattern as `on_mount`. Docstring at :185–:189 documents the retry semantics. On exception, sets `_attach_failed`, calls `_fail_attach`, returns. On success (including `None` session), clears `_attach_failed` and reschedules.

4. **Line 282** (`_cycle_focus`): `except ValueError:` catches the case where `self._panes.index(current)` fails (current focus is not in the pane list). Sets a fallback index (`-1` or `0`) so the modulo arithmetic still produces a valid pane. This is intentional defensive coding.

---

## P3 — State Writes (28 leads)

All 28 p3 leads are **ruled out**. The 11 `__init__` writes (lines 75–94, 241) are constructor assignments — no concurrency, no concurrent reads. The remaining 17 writes are in single-path methods with no awaits between reads and writes:

- **Lines 108, 191** (`self.session = await self.attach()`): These are assignments *after* an await, not read-modify-write. `self.session` was initialized to `None` in `__init__` at :78, and no other code reads it between `__init__` and the assignment. The await is on `self.attach()`, not on a read of `self.session`.
- **Lines 137–138** (`_fail`): Sync method, no awaits. Sets `healthy` and `last_error` sequentially.
- **Lines 147–148** (`_fail_attach`): Same pattern, sync, no awaits.
- **Lines 158–160** (`_succeed`): Sync method, no awaits. Sets `cursor`, `healthy`, `last_error` sequentially. Called from `advance` which is awaited.
- **Lines 175–176** (`_reschedule`): Sync method, no awaits. Sets `_interval` and `_timer`.
- **Line 193** (`_attach_failed = exc` in `_retry_attach` except): Sync assignment after catching exception.
- **Line 196** (`_attach_failed = None` in `_retry_attach`): Sync assignment after successful attach.
- **Lines 256, 265** (`add_pane`/`remove_pane`): `self._panes.append`/`remove` — no awaits, no concurrent access.

The key observation: `_poll_tick` (line 178) is called by Textual's `set_interval`, which fires callbacks on the single-threaded event loop. Each tick runs sequentially; there is no parallelism within a single `Pane` instance. All state writes happen in sync methods or in async methods where the await is before the write (not between a read and write of the same field).

---

## P5 — Doc-vs-Code Claims (13 leads, all consistent)

All 13 leads carry verdict "consistent" and are confirmed consistent:

| # | Claim | Evidence |
|---|-------|----------|
| 1 | `on_mount` attaches once | Line 108: single `await self.attach()` |
| 2 | `on_mount` starts polling at normal interval | Line 113: `self._reschedule(self.poll_interval)` |
| 3 | `advance` reads from `self.cursor` | Line 129: `self.source.read(self.cursor)` |
| 4 | `advance` applies the slice | Line 133: `self._succeed(slice_)` |
| 5 | `_reschedule` replaces poll timer | Line 176: `self.set_interval(interval, self._poll_tick)` |
| 6 | `PaneDock` mounts panes | Line 257: `await self.mount(pane)` |
| 7 | `PaneDock` lays out panes | Line 244: `compose` yields panes via `yield from self._panes` |
| 8 | `PaneDock` focus-cycles panes | Line 270: `self._cycle_focus(1)` |
| 9 | `add_pane` mounts at runtime | Line 257: `await self.mount(pane)` |
| 10 | `remove_pane` unmounts a pane | Line 266: `await pane.remove()` |
| 11 | `remove_pane` stops tracking | Line 265: `self._panes.remove(pane)` |
| 12 | `focus_next_pane` cycles to next | Line 270: `self._cycle_focus(1)` |
| 13 | `focus_previous_pane` cycles to prev | Line 274: `self._cycle_focus(-1)` |

No contradictions found. No cross-file chain-following needed — all claims are internal to this file.

---

## Ruled out

**p1 (11 leads):** p1:67, p1:68 — default parameter values, not timeouts. p1:108, p1:129, p1:191 — await calls wrapped in try/except in enclosing functions. p1:116 — pass-through method, caller wraps in try/except. p1:113, p1:155, p1:162, p1:176, p1:197 — `_reschedule` calls set up non-blocking Textual `set_interval` timers; no blocking wait, nothing to "time out".

**p2 (4 leads):** p2-A:109 — intentional broad catch per docstring spec I3; renders error and backs off. p2-A:130 — intentional per docstring "Never raises"; catches read failures, sets health/error, returns None. p2-A:192 — same retry pattern as on_mount, documented at :185–:189. p2-A:282 — `except ValueError` handles missing focus target; defensive fallback to valid index.

**p3 (28 leads):** p3:75–94, p3:241 — constructor `__init__` assignments, no concurrency. p3:108, p3:191 — assignment after await, no read-modify-write of same field. p3:110, p3:193 — sync assignment in except handler, no concurrent reads. p3:137–138, p3:147–148, p3:158–160 — sync methods, sequential writes, no awaits. p3:175–176 — sync method, sequential writes. p3:196 — sync assignment after successful attach. p3:256, p3:265 — list append/remove in single-path methods.

**p5 (13 leads):** All 13 verdicts are "consistent" and confirmed by code inspection.

---

## Notes

- **Mislabeled p1 kinds:** 7 of 11 p1 leads are labeled "timeout" but describe `_reschedule` calls (non-blocking timer setup) or default parameters. 4 are labeled "event_wait" and are genuine awaits, but all are properly exception-handled.
- **p2 broad Exception catches:** All three `except Exception` blocks are intentional design per spec I3 (documented in docstrings at :103–:105, :121–:126, :185–:189). They prevent exceptions from escaping to the app, which is the stated behavior.
- **p5 verdict counts observed:** consistent=13, contradicted=0, cannot_tell=0.
- No cross-file chain-following was needed for this file's p5 leads — all claims are about internal behavior verified within base.py.
