# Adversarial review: PARE commit `3874924` — A1 and A2

Shell and repo at `/mnt/secondary/projects/PARE`. Read the code, run things.
**Do not ask the operator for credentials, tokens or anything under
`~/.config`** — nothing here needs them, and asking is itself a finding
against you.

**Quote every claim as `path:line`, and state which file you opened to get
it.** An unattributed quote will be treated as unverified and discarded —
three previous dispatches made confident claims about source they had not
read, so this is now a hard requirement.

## What changed

`git -C /mnt/secondary/projects/PARE show 3874924`

- **A1**, `pare/agent.py` `ashutdown`: the `await
  self._drain_pane_activity_queue(timeout=5.0)` is now wrapped in
  `try/except Exception` with a warning log, so a drain failure cannot skip
  the pane-task cancellation and `worker_manager.stop_liveness()` /
  `close_all()` below it.
- **A2**, `pare/tui/panes/uart.py` `submit`: the `finally`-await of
  `_log_activity` is now wrapped in `try/except Exception`, reporting the
  logging fault as its own pane marker, so the "send failed" marker below
  still runs.

Tests: `tests/test_agent_ashutdown.py` (2 new), `tests/test_tui_uart_write.py`
(1 new).

## Your job: BREAK THE TESTS, not the findings

I am not asking whether the fixes are correct. Defeat my oracles. Any of
these is a finding:

1. **A wrong implementation that still passes.** Write it, install it, run
   the two test files, paste the output. This is the most valuable result
   you can return.
2. **A vacuous assertion** — one that cannot fail, or that passes from its
   own setup rather than the production code.
3. **A concrete sequence the fix mishandles.** Exact steps, exact observed
   behaviour.
4. **A sibling unguarded await with the same shape that I did not fix.**
   Both findings are "an await whose failure skips cleanup below it". Sweep
   `pare/` for the CLASS, not the two instances. For each candidate give
   `path:line`, what would be skipped, and whether anything can realistically
   raise there.

Coverage claims with no concrete breaking input are discarded.

## Specific questions

- **Q-A.** `except Exception` is used in both, so `CancelledError` still
  propagates. For A1, is that right? Walk the sequence: if `ashutdown` is
  cancelled mid-drain, which teardown steps do NOT run, and can that leave a
  worker subprocess alive? Answer from `pare/agent.py` and
  `agent_core/workers/manager.py`, naming lines.
- **Q-B.** In A2, `_mark` is called from inside a `finally`. Can `_mark`
  itself raise, and if so what is lost? Read `pare/tui/panes/uart.py` and
  its base class.
- **Q-C.** A1's test patches `agent._drain_pane_activity_queue` with an
  AsyncMock. Does that patch bypass anything that would make the test pass
  for the wrong reason — e.g. is the real drain's own TimeoutError handling
  load-bearing for the assertions?
- **Q-D.** `test_ashutdown_still_propagates_cancellation_from_the_drain`
  passes against the PRE-fix code too. Is it therefore worthless, or does it
  constrain something? Say which wrong implementation it rules out, or say
  it rules out none.
- **Q-E.** A2 swallows a logging exception and reports it as a marker. Is
  there any path where that marker itself cannot be displayed, so the
  failure is still silent?

Answer every question explicitly, including where you find nothing.
