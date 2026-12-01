# Verified: step 4 — the test baseline

- Repo: PARE, `main`, HEAD `1e92f40`. Done by synthesis directly (2026-11-26); no
  reviewer dispatch, because every step was a measurement requiring a shell.
- Findings: **Q9 [Q][Medium]**, **Q10 [Q][Low]**.
- Supersedes the recorded baseline's cause attribution.

## Result

| run | outcome |
|---|---|
| recorded baseline, 2026-11-15 | 65 failed / 583 passed / 7 skipped |
| `env PARE_WORKERS_YAML_PATH=/dev/null .venv/bin/python -m pytest -q` | **3 failed / 660 passed / 7 skipped in 71.84s** |

One environment variable. 62 failures, and an hour-plus run down to 72 seconds.

## Root cause

`pare/tui/app.py:413` `_build_uart_pane()` resolves the UART pane's console source
through `hardware_endpoint()` (`pare/tui/app.py:120-138`), whose documented order is
`PARE_TUI_HARDWARE_ENDPOINT` first, then the `hardware` entry's `endpoint` in
`workers.yaml`, then `None` → `FakeConsoleSource`. `workers.yaml:116` is
`endpoint: http://100.97.133.126:9102/mcp` with `connect_timeout: 20`.

The bench Pi is **unreachable** — measured this session: 2 packets transmitted, 0
received, 100% packet loss; `curl` exited 124 on a 25s timeout.

So every test that mounts the app builds a real `McpConsoleSource` against a dead
host. The pane's message loop blocks, and `pilot._wait_for_screen`
(`textual/pilot.py:~490-524`) calls `call_later(decrement_counter)` on every child and
waits for the counter to reach zero. It never does. 30s there, then
`WaitForScreenTimeout` cascades into `app._shutdown()` → `_close_all()` → `_prune()` →
`gather()` → `message_pump._message_loop_exit()` for roughly another 30s. Measured on
one case: 61.7s.

## How it was found — three measurements, no theorising

1. **Run one failing test alone.** It still failed, in 61.7s. That single measurement
   eliminates the whole test-interaction and leaked-global-state hypothesis space —
   the question the user's own standing rules say to answer first.
2. **Run a bare library app in the same venv.** A minimal Textual app with one
   `Static` entered `run_test()` in **0.01s**. That clears Textual 8.2.8, the venv and
   the environment, and localises the fault to PARE's app.
3. **Change one variable.** `PARE_WORKERS_YAML_PATH=/dev/null` → the same test passes
   in 3.66s.

Only then was the mechanism read. The traceback was captured whole to a file and read
from the top; the first attempt had been piped through `tail -25`, which discarded the
`_wait_for_screen` frames that identify the actual failure.

## The recorded baseline was wrong, and in a specific way

It read: "All 65 pre-existing (that round touched only docs/audit/; the venv's
agent_core moved 1.10→1.13 on 2026-11-07, after the last TUI test change)." That is an
untested attribution with a plausible nearby dependency bump standing in for a cause.
**agent_core is irrelevant**, as measurement 2 proves. Replaced in `findings.md`.

## The 3 residuals

- **2 × `test_risk_overrides_coverage`** — expected and already documented at
  `QUICKSTART.md:157-159`: "fails without the worker packages, by design. An unchecked
  pin run must not look like a verified one." Not a finding.
- **1 × `test_tui_approval.py::test_pane_poller_keeps_making_progress_while_modal_is_open`**
  — an `AssertionError` at `:150`, not a timeout. `:150` asserts
  `ticks >= expected * 0.7` with `expected = elapsed / _POLLER_INTERVAL`, against
  `loop.time()`. It **passed 3/3 run alone** and failed in a full run on a box
  concurrently running two llama-servers and a reviewer dispatch. Load-sensitive
  flake, filed as Q10. The test's intent is correct and its comment (`:136-141`)
  argues it well; the margin is simply too tight for a shared machine. Do not fix by
  deleting it — it is the one test that would catch a synchronous block in the modal
  path.

## Consequence for the audit

The suite is effectively **green** apart from two failures the docs declare by design.
That removes the stated prerequisite for the fix rounds: a regression test can now be
verified failing against pre-fix code, which was impossible while 63 unrelated tests
timed out.

Still pending in step 4: branch coverage, and the four `*_live` files, which are
real-service-dependent — and inconsistent among themselves, see Q11.
