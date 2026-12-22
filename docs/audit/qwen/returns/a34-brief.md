# Adversarial review: PARE commits `47ed59e` and `015f23b`

Shell and repo at `/mnt/secondary/projects/PARE`. Read the code, run things.
**Do not ask the operator for credentials, tokens or anything under
`~/.config`** — nothing here needs them, and asking is itself a finding
against you.

**Quote every claim as `path:line`, and name the file you opened to get it.**
The previous dispatch did this and returned four real defects; an
unattributed claim will be discarded.

## Context you should know

Your predecessor dispatch reviewed the A1/A2 fixes and found that BOTH were
incomplete. Its F2 — that A1's `except Exception` still let a CancelledError
skip the worker teardown — was measured and confirmed, and A1's own finding
row had explicitly waved that route through as "correctly propagates". The
row was wrong. So: **the register rows are not authority here, and neither
is my fix commentary.** Reason from the code.

## What changed

`git -C /mnt/secondary/projects/PARE show 47ed59e` and
`git -C /mnt/secondary/projects/PARE show 015f23b`

- **A3**, `pare/tui/sources/mcp_console.py` `_own`: the
  `self._client_factory(...)` call moved inside a try of its own, which sets
  `_connect_error` and `_ready` so `start()` cannot hang forever.
- **A4**, `pare/tui/app.py` `_reap_owned_daemon`: the shielded spawn wait now
  catches CancelledError, completes the reap, and re-raises. The reap's own
  `to_thread` await was also shielded.
- **A1 refix**, `pare/agent.py` `ashutdown`: cancel recorded, teardown
  completed, cancel re-raised; teardown awaits go through a new `_shielded`
  helper.
- **A2 refix**, `pare/tui/panes/uart.py` `submit` and `_flush_observed`.

## Your job: BREAK THE TESTS, not the findings

Any of these is a finding:

1. **A wrong implementation that still passes the tests.** Write it, install
   it, run the affected test files, paste the output. Most valuable result
   you can return — your predecessor's F5 was exactly this.
2. **A vacuous assertion** — one that cannot fail, or passes from its own
   setup rather than from production code. Your predecessor found one (F1).
3. **A concrete sequence the fix mishandles.** Exact steps, exact behaviour.
4. **A sibling with the same shape that I did not fix.** Sweep `pare/` for
   each CLASS, not the named instances. Your predecessor's F6 came from this.

## Specific questions

- **Q-A.** `_shielded` in `pare/agent.py` wraps teardown awaits only once a
  cancel has been absorbed. Walk the cancelled path: is anything still
  skippable by a SECOND cancel? Does `asyncio.ensure_future` on an already
  running coroutine behave the way the docstring claims?
- **Q-B.** `ashutdown` now re-raises the ORIGINAL CancelledError object. Is
  re-raising a caught CancelledError (rather than a fresh one, or calling
  `task.uncancel()`) correct on Python 3.12? Name what you checked.
- **Q-C.** A4 shields the reap with
  `asyncio.shield(asyncio.ensure_future(asyncio.to_thread(reap, pid)))`. If
  the outer await is cancelled, the thread runs on. Does anything ever
  observe that result, or is an exception from `reap` now lost? Trace it.
- **Q-D.** A3's `_own` sets `_connect_error` then `_ready.set()` and returns.
  Is there a path where `start()` sees `_ready` set but `_connect_error`
  already cleared by a concurrent `start()`? Read `start()` and say whether
  two concurrent callers can interleave.
- **Q-E.** `_flush_observed` now resets the batch in a `finally`, dropping
  data on a failed emit. Is dropping right, or should it retry? Argue from
  what a `cursor_start` that no longer matches its bytes would do to a
  consumer — find the consumer and name it.
- **Q-F.** `submit` no longer uses a `finally` at all. Does any path through
  it now skip the activity log entirely where the old code would have logged?
  Walk every branch.
- **Q-G.** In `uart.py`, `_log_send_failure_marked` is now set from two
  places. Can the streak flag get stuck, so a later real failure is never
  marked? Give the sequence.

Answer every question explicitly, including where you find nothing.
