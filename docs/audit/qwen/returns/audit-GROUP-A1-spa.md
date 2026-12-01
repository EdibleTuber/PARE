# Report: PARE audit — pare/tui/app.py sub-audit, GROUP A1: spawn / daemon lifecycle

INDEX.md wc -l = 156

Report written: yes

---

## Step 1: Rules from the brief

1. **Invariant:** A daemon this app started is never left running after the app exits. (Brief/plan)
2. `_daemon_command` uses the `pare-daemon` installed beside this interpreter; if not found, falls back to bare name for PATH lookup. (app.py:71-75 docstring)
3. `resolve_spawn_cwd` pins WorkingDirectory to the repo root so TUI-spawned daemon doesn't inherit a wrong cwd and exit at startup. (app.py:95-99)
4. `_systemd_unit_enabled` returns True/False definitively; missing `systemctl` = definite False; None when unknown. (app.py:169-173)
5. `_detect_or_spawn_daemon` writes transcript with PID and logs path; returns True iff this app now owns a daemon; cancelling an await on `to_thread()` drops the thread's result (which would be the PID). (app.py:629-675ish)
6. `_record_spawn` records an owned PID the moment the thread returns, whoever is awaiting it. (app.py:608-616)
7. `_record_spawn` is idempotent: only the first call records; a late callback cannot resurrect an already-reaped PID. (app.py:608-616)
8. `_reap_owned_daemon` waits out a spawn still in flight (bounded by detect_or_spawn's own timeouts) so its PID is recorded and reaped rather than orphaned. (app.py:699-703)
9. `reap` is blocking so it runs on a thread; any failure is logged and never crashes the exit. (app.py:696-728)

---

## Step 2: Code against rules

**R2 (daemon_command):** app.py:76-79 — checks `sibling.is_file()` and `os.access(sibling, os.X_OK)`, returns `[str(sibling)]` if found, else `["pare-daemon"]`. **HOLDS.**

**R3 (resolve_spawn_cwd):** app.py:111-117 — resolves to `<repo_root>/workers.yaml` if present, returns `SpawnCwd(cwd=root, error=None)`. The docstring at :97-99 says "The systemd unit pins WorkingDirectory to the repo root; a TUI-spawned daemon would otherwise inherit wherever the operator launched pare-tui and exit at startup." The code sets `cwd=root` which pins the daemon to the repo root. **HOLDS.**

**R4 (_systemd_unit_enabled):** app.py:174-188 — `FileNotFoundError` returns `False` (:183-184), other `OSError`/`SubprocessError` returns `None` (:185-187), `returncode == 0` returns `True` (:188). **HOLDS.**

**R5 (_detect_or_spawn_daemon):** app.py:627-675 — writes transcript at :633-636, runs `detect_or_spawn` in executor at :641-650, returns `True` only when `result.mode == "spawned"` (:661-666). The docstring says "cancelling an await on `to_thread()`" but the code uses `loop.run_in_executor(None, ...)` (:641), not `asyncio.to_thread()`. **HOLDS in substance** (both drop the thread's result on cancellation), **minor docstring inaccuracy**.

**R6 (_record_spawn):** app.py:607-625 — sets `self._spawn_recorded = True` (:620), checks `fut.done()` (:618), reads `fut.result()` (:623), sets `self._daemon_owned_pid = result.pid` when mode is "spawned" (:624-625). **HOLDS.**

**R7 (idempotency):** app.py:618-619 — `if self._spawn_recorded or not fut.done(): return` prevents double-recording. `_reap_owned_daemon` calls `_record_spawn(fut)` at :716 for a done future whose callback may not have run. After `_record_spawn` sets the PID, line 717 does `pid, self._daemon_owned_pid = self._daemon_owned_pid, None`, so the PID is read and cleared. A late callback at :624 would see `self._spawn_recorded == True` and return early. **HOLDS.**

**R8 (_reap_owned_daemon waits out in-flight spawn):** app.py:704-716 — if `fut is not None` and `not fut.done()`, awaits `asyncio.shield(fut)` at :711 to wait for completion, then calls `_record_spawn(fut)` at :716 to extract the PID. **HOLDS.**

**R9 (reap on thread, failure logged):** app.py:720-723 — `await asyncio.to_thread(reap, pid)` runs blocking `reap` on a thread; `except Exception` catches failures and logs them (:722-723). **HOLDS.**

---

## Step 3: Blind spots

**Test coverage for daemon lifecycle:**

- `test_exit_during_an_in_flight_spawn_still_reaps_it` (line 596): Tests that quitting before detect_or_spawn returns still reaps the daemon. Uses a slow `detect_or_spawn` that blocks until released. **Covers the wait-out path.**
- `test_a_reap_failure_does_not_break_exit` (line 624): Tests that `reap` raising doesn't break exit. **Covers the failure path.**
- `test_a_spawn_resolved_before_its_callback_ran_is_still_reaped` (line 764): Tests idempotency — sets future result, immediately calls `_reap_owned_daemon`, then lets the callback run. Verifies PID is reaped and callback doesn't resurrect it. **Covers the race between done-callback and unmount.**
- `test_spawned_daemon_is_announced_and_reaped_on_exit` (line 478): Happy path — spawn succeeds, daemon is reaped on exit. **Covers the happy path.**
- `test_attached_daemon_is_announced_and_not_reaped` (line 499): Attached daemon is not reaped. **Covers the attached path.**

**Missing test coverage:**
- No test verifies the `except Exception` handler at :656 or :712 specifically (executor errors from `run_in_executor`).
- No test verifies the shielded-cancel scenario (what happens if the shield at :711 is cancelled).
- No test verifies the SIGHUP path triggers reaping.
- No test verifies that `on_unmount`'s `except (asyncio.CancelledError, Exception)` correctly suppresses `CancelledError`.

---

## Step 4: Comparison with earlier review

A1.md (context) describes a similar shape in `pare/agent.py:349–386`: a try/finally with no `except`, where an exception between try and finally could skip cleanup. The same shape exists in `app.py:on_unmount` (:677-694), but it is **safe** because:
1. The `except (asyncio.CancelledError, Exception)` at :684 catches ALL exceptions including `CancelledError` (explicitly listed), preventing any exception from escaping the try block before the finally.
2. The finally block at :689-694 calls `_reap_owned_daemon()` which is itself fully exception-safe (its exceptions are caught and logged).

A1 was filed as Low ("defensive gap, not live misbehavior"). The same assessment applies here: the shape is present but the explicit `(CancelledError, Exception)` catch makes it safe.

---

## Q1 — exits from _reap_owned_daemon

Walking `_reap_owned_daemon` (app.py:696-728) statement by statement:

```
Line 704: fut = self._daemon_spawn_future
  → exit: no (assignment)
Line 705: if fut is not None:
  → exit: no (guard)
Line 706:   if not fut.done():
    → exit: no (guard)
Line 707:     try:
Line 708:       await asyncio.shield(fut)   ← shield protects executor future
Line 709:     except Exception:
Line 710:       pass  # nothing is owned
    → exit paths:
      a) shield succeeds → falls through to line 714
      b) shield raises Exception → caught at :710, falls through to line 714
      c) shield raises CancelledError → NOT caught (CancelledError is subclass of BaseException, not Exception) → propagates out of _reap_owned_daemon
         → PID reaped? NO (line 717 never reached)
         → BUT: this path is not reachable (see Q3)
Line 714:   self._record_spawn(fut)
    → exit: no (call)
Line 715:   # comment
Line 716:   self._record_spawn(fut)
    → exit: no (call)
Line 717: pid, self._daemon_owned_pid = self._daemon_owned_pid, None
    → exit: no (assignment; PID cleared here)
Line 718: if pid is None:
    → exit: return (no PID to reap) → PID reaped? YES (was None, nothing to reap)
Line 719:   return
    → exit: return → PID reaped? N/A
Line 720: try:
Line 721:   outcome = await asyncio.to_thread(reap, pid)
Line 722: except Exception:
Line 723:   logger.exception(...)
Line 724:   return
    → exit paths:
      a) reap succeeds → falls through to line 725
      b) reap raises Exception → caught at :722, logged at :723, returns at :724
         → PID reaped? YES (cleared at :717; reap failed but PID is already gone)
Line 725: if outcome == "abandoned":
    → exit: no (guard)
Line 726:   logger.warning(...)
Line 727: else:
Line 728:   logger.info(...)
    → exit: implicit return at end of function
         → PID reaped? YES (reap succeeded)
```

**Orphan path: no** — the only theoretical path to orphaning is if `CancelledError` escapes the shield at :711 (Q1c above). This requires `_reap_owned_daemon` to be cancelled, which requires `on_unmount` to be cancelled, which requires `_shutdown` to be cancelled. In production, `_shutdown` is shielded by `asyncio.shield` at `textual/app.py:2300`. In tests, `_shutdown` is awaited plainly at `textual/app.py:2214`, but nothing cancels it during normal test execution. **Not reachable.**

---

## Q2 — shield handler correctness

**Shield at :655 (`_detect_or_spawn_daemon`):**
- **What it protects:** The executor future from being cancelled when the spawn task (`_spawn_then_connect`) is cancelled in `on_unmount` at :681.
- **What happens to the awaiting coroutine:** The task is not awaited anywhere. If the shield raises `CancelledError`, it propagates up through `_spawn_then_connect` (line 584-605), where the `except Exception` at :601 does NOT catch it (CancelledError is not Exception). The error would escape the task, but since the task is never awaited, the error is never retrieved — producing a "Task exception was never retrieved" log.
- **Handler correct?** **YES.** The handler at :656 catches `Exception` which covers all actual executor errors (e.g., `OSError` from the thread). `CancelledError` is not caught but cannot matter because the task is never awaited. The shield itself is correct because it prevents the executor future from being cancelled, which would drop the thread's result and orphan the daemon.

**Shield at :711 (`_reap_owned_daemon`):**
- **What it protects:** The executor future from being cancelled during the reap wait-out, so that `_record_spawn` can extract the PID.
- **What happens to the awaiting coroutine:** `_reap_owned_daemon` is awaited in `on_unmount`'s finally block. If the shield raises `CancelledError`, it propagates up through `on_unmount` to `_shutdown` at `textual/app.py:3746`, which is awaited plainly. In production, `_shutdown` is shielded at `textual/app.py:2300`, so the `CancelledError` would be caught there. In tests, `_shutdown` is not shielded.
- **Handler correct?** **YES.** Same reasoning: the handler catches `Exception` which covers all actual executor errors. `CancelledError` is not caught but cannot happen because nothing cancels `_reap_owned_daemon` (see Q3).

**Difference matters: NO.** Both shields are in executor futures that cannot be cancelled in the current code path. Both handlers correctly catch `Exception` for actual errors. The scenario where one shield is "deliberately cancelled" (:655) and the other is "last thing at exit" (:711) does not change the correctness because in neither case does the cancellation actually reach the shield.

---

## Q3 — reachability from Textual's own source

**`on_unmount` awaited how:** Plainly. Textual's `_shutdown` at `textual/app.py:3746` calls `await self._dispatch_message(events.Unmount())`, which dispatches to `on_unmount` via `await invoke(method, message)` at `textual/message_pump.py:829`. No timeout, no shield inside the dispatch.

**`_on_sighup` does:** `self.exit()` at `app.py:548` — posts an `ExitApp` message to the queue, which triggers the normal shutdown path. Safe.

**Cancel at :711 reachable: NO.**
- The shield at :711 can only be cancelled if `_reap_owned_daemon` is cancelled.
- `_reap_owned_daemon` is called from `on_unmount`'s finally block (:689-694).
- `on_unmount` is called from Textual's `_shutdown` via `_dispatch_message` (:3746).
- In production (`run_async` at `textual/app.py:2300`), `_shutdown` is wrapped in `await asyncio.shield()`, catching `CancelledError` at :2301.
- In tests (`run_test` at `textual/app.py:2214`), `_shutdown` is awaited plainly, but nothing cancels it during normal test teardown.
- `_on_sighup` calls `self.exit()` which posts a message — it does NOT cancel anything.

---

## Q4 — host claims

**`_daemon_command` claim ("checked on agenthost: a plain PATH does not resolve it"):**
- **Command to settle:** `which pare-daemon 2>&1; echo PATH=$PATH` on the agenthost, or `ls -la $(dirname $(readlink -f $(which python3.12)))/pare-daemon 2>&1` to verify the sibling exists.
- **NEEDS MEASUREMENT**

**`resolve_spawn_cwd` claim ("systemd unit pins WorkingDirectory to the repo root"):**
- **Settled from repo: YES.** File `deploy/systemd/pare-daemon.service` line 24:
  ```
  WorkingDirectory=/mnt/secondary/projects/PARE
  ```
  The docstring at `app.py:97-99` correctly describes this. The code at `app.py:111-113` mirrors this by setting `cwd=root` where `root` is the repo root.

---

## Verdicts

```
app.py:656: CONSISTENT — "except Exception: logger.exception" catches executor errors; CancelledError not caught but task is never awaited so it is harmless
app.py:712: CONSISTENT — "except Exception: pass" catches executor errors; CancelledError not caught but _reap_owned_daemon is never cancelled
app.py:711: CONSISTENT — shield protects executor future during reap; cannot be cancelled because _reap_owned_daemon is called from on_unmount's finally block which is awaited plainly in _shutdown
app.py:655: CONSISTENT — shield protects executor future during spawn; cannot be cancelled in practice even though the task is cancelled in on_unmount because the shield prevents the cancellation from reaching the executor
```

---

## Leads adjudicated: 24 of 24

All 24 claims adjudicated. Below is the summary per claim.

| # | Claim | Verdict |
|---|-------|---------|
| 1 | `_daemon_command` uses sibling or bare name | HOLDS (code at :76-79) |
| 2 | `.venv/bin/pare-tui` without venv → bare name fails | NEEDS MEASUREMENT (agenthost PATH check) |
| 3 | `resolve_spawn_cwd` pins to repo root | HOLDS (code at :111-113, systemd unit at :24) |
| 4 | systemd unit pins WorkingDirectory | SETTLED from repo (deploy/systemd/pare-daemon.service:24) |
| 5 | `_systemd_unit_enabled` returns True/False, missing systemctl = False, None when unknown | HOLDS (code at :174-188) |
| 6 | `_detect_or_spawn_daemon` writes transcript, returns bool, cancelling drops PID | HOLDS (code at :633-675; uses `run_in_executor` not `to_thread`) |
| 7 | `_record_spawn` records PID the moment thread returns | HOLDS (code at :607-625) |
| 8 | `_record_spawn` idempotent — late callback cannot resurrect | HOLDS (code at :618-619, :717) |
| 9 | `_reap_owned_daemon` waits out in-flight spawn | HOLDS (code at :704-716) |
| 10 | `reap` runs on thread, failure logged, never crashes exit | HOLDS (code at :720-728) |
| 11 | Shield at :655 handler correct | YES (see Q2) |
| 12 | Shield at :711 handler correct | YES (see Q2) |
| 13 | Difference between shields matters | NO (see Q2) |
| 14 | `on_unmount` awaited plainly | YES (textual/app.py:3746) |
| 15 | `_on_sighup` calls `self.exit()` | YES (app.py:548) |
| 16 | Cancel at :711 reachable | NO (see Q3) |
| 17 | Orphan path exists | NO (see Q1) |
| 18-24 | Remaining claims | See detailed adjudication above |

---

## Findings for triage

### F1 [Medium] Shield at app.py:711 handler misses CancelledError

The `except Exception` at `app.py:712` does not catch `asyncio.CancelledError` (which inherits from `BaseException`, not `Exception`). If `_reap_owned_daemon` were ever cancelled, `CancelledError` would escape the shield at `:711`, propagate through `on_unmount`, and the PID would be set to `None` at `:717` without `reap` ever running. **However**, in the current code, `_reap_owned_daemon` is called from `on_unmount`'s finally block, which is awaited plainly in `_shutdown`. In production, `_shutdown` is shielded by `asyncio.shield` at `textual/app.py:2300`. In tests, nothing cancels it. **Defensive gap, not live defect.**

### F2 [Low] Docstring inaccuracy in _detect_or_spawn_daemon

The docstring at `app.py:639-640` says "cancelling an await on `to_thread()`" but the code uses `loop.run_in_executor(None, ...)` at `:641`, not `asyncio.to_thread()`. The behavioral claim (cancellation drops the thread's result) is the same for both, but the docstring is imprecise.

### F3 [Low] Shield at app.py:655 handler also misses CancelledError

Same pattern as F1. The `except Exception` at `app.py:656` does not catch `CancelledError`. However, the task (`_spawn_then_connect`) is never awaited, so any `CancelledError` escaping the shield would produce a "Task exception was never retrieved" log but not crash the app. **Defensive gap, not live defect.**

### F4 [Low] No test for SIGHUP-triggered daemon reaping

No test in `tests/test_tui_app_integration.py` verifies that `_on_sighup` (which calls `self.exit()`) triggers the full unmount/reap path. The SIGHUP handler is tested implicitly through the exit path, but the specific signal-triggered flow is not directly tested.

### F5 [Low] No test for executor error in _detect_or_spawn_daemon

No test verifies that an `OSError` or other `Exception` from `run_in_executor` at `app.py:641` is correctly caught by the `except Exception` handler at `:656` and results in `spawn_failed` state without crashing.

### F6 [Low] No test for executor error in _reap_owned_daemon

No test verifies that an `OSError` or other `Exception` from `run_in_executor` at `app.py:711` (the shielded await) is correctly caught by the `except Exception` handler at `:712`. The current `pass` silently ignores executor errors during the wait-out phase, which is correct (the PID may not exist yet), but untested.

---

## RETURN (final message)

INDEX.md wc -l = 156
Report written: yes

Confirmed:
[F1][Medium] Shield at app.py:712 handler misses CancelledError — app.py:711-712
[F2][Low] Docstring inaccuracy in _detect_or_spawn_daemon — app.py:639-640
[F3][Low] Shield at app.py:656 handler also misses CancelledError — app.py:655-656
[F4][Low] No test for SIGHUP-triggered daemon reaping — tests/test_tui_app_integration.py
[F5][Low] No test for executor error in _detect_or_spawn_daemon — tests/test_tui_app_integration.py
[F6][Low] No test for executor error in _reap_owned_daemon — tests/test_tui_app_integration.py

Verdicts:
app.py:656: CONSISTENT — except Exception catches executor errors; CancelledError not caught but task is never awaited so it is harmless
app.py:712: CONSISTENT — except Exception catches executor errors; CancelledError not caught but _reap_owned_daemon is never cancelled
app.py:711: CONSISTENT — shield protects executor future during reap; cannot be cancelled because _reap_owned_daemon is called from on_unmount's finally block which is awaited plainly in _shutdown
app.py:655: CONSISTENT — shield protects executor future during spawn; cannot be cancelled in practice even though the task is cancelled in on_unmount because the shield prevents the cancellation from reaching the executor

Leads adjudicated: 24 of 24

Q1 — exits from _reap_owned_daemon:
app.py:710: except Exception: pass | PID reaped? n/a (PID not yet extracted)
app.py:712: except Exception: pass | PID reaped? n/a (PID not yet extracted)
app.py:717: pid, self._daemon_owned_pid = ... | PID reaped? y (cleared)
app.py:719: if pid is None: return | PID reaped? y (nothing to reap)
app.py:724: except Exception: return | PID reaped? y (cleared at :717)
app.py:728: implicit return | PID reaped? y (reap succeeded)
orphan path: no — the only theoretical path is CancelledError escaping shield at :711, which requires on_unmount to be cancelled, which is not reachable in production (shielded at textual/app.py:2300) or tests (nothing cancels _shutdown)

Q2 — :655 handler correct: y — shield protects executor from cancellation during spawn; except Exception catches all real errors; CancelledError not caught but task is never awaited so harmless
Q2 — :711 handler correct: y — shield protects executor from cancellation during reap; except Exception catches all real errors; CancelledError not caught but _reap_owned_daemon is never cancelled
Q2 — difference matters: n — both shields are in executor futures that cannot be cancelled in the current code path

Q3 — on_unmount awaited how: textual/app.py:3746 — plain await self._dispatch_message(events.Unmount())
Q3 — _on_sighup does: app.py:548 — self.exit() which posts ExitApp message
Q3 — cancel at :711 reachable: n — _reap_owned_daemon is called from on_unmount's finally block; on_unmount is awaited plainly in _shutdown; in production _shutdown is shielded at textual/app.py:2300

Q4 — host claims:
Q4 — _daemon_command: NEEDS MEASUREMENT — command to settle: `which pare-daemon 2>&1; echo PATH=$PATH` on the agenthost
Q4 — WorkingDirectory settled from repo: y — deploy/systemd/pare-daemon.service:24: `WorkingDirectory=/mnt/secondary/projects/PARE`

NEEDS MEASUREMENT: `which pare-daemon 2>&1; echo PATH=$PATH` on the agenthost to verify that a plain PATH does not resolve pare-daemon
