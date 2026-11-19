# Verified: scripts/smoke_worker_commands p1(8)+p2(23) (task 1/2)

## F1 [Q][Low] SIGKILL wait can leak log file if process refuses to die

Line 240: `proc.wait(timeout=5)` follows `proc.kill()` in the escalation
chain, and it sits in main's `finally` (:232) inside the
`except subprocess.TimeoutExpired` handler (:238) with NO nested try. If
this call raises `subprocess.TimeoutExpired`, the exception propagates out
of main, skipping `logf.close()` (:241), the log-printing block
(:242–246), and `os.remove(log_path)` (:248). The temp log file leaks
(unlinked) and the operator loses the printed daemon-output tail — in the
exact run where the daemon misbehaved. (logf's contents are not destroyed:
the interpreter's shutdown flush backstops the skipped close, so the output
still exists inside the leaked file.)

Trigger: the child must fail to exit within 5 s of SIGKILL — SIGKILL is
uncatchable, so this requires the child in uninterruptible kernel state
(e.g. stuck I/O) or a host-level wedge: rare, not a live misbehavior.
In-repo asymmetry: the codebase's other daemon-kill path,
`_terminate_child` (pare/tui/daemon_lifecycle.py:484–495, adjudicated in
dispatch 14), swallows the final post-SIGKILL TimeoutExpired
(:493–495 `except subprocess.TimeoutExpired: pass`); this finally does not.
Defensive gap in the same class as A1/A2 (unguarded defensive path in
cleanup; no realistic trigger today; consequence is QoL/stability only — a
leaked temp file and a lost log tail, never lost data or a false pass).
SYNTHESIS RE-ADJUDICATED 2026-11-19: CONFIRMED [Q][Low] with the evidence
refined here (subagent's "OS in an unrecoverable state" overclaimed — D
state is per-process and the kernel kills the child once the I/O completes).

Leads: p1:240

## Ruled out

p1:39 — Constant definition, not a wait or timeout occurrence.
p1:60 — Deadline computation for a bounded loop; standard pattern with a 15 s cap.
p1:73 — 0.1 s sleep in a 20-attempt inner retry loop (max 2 s total); bounded.
p1:75 — 0.1 s sleep in outer file-exists loop; bounded by deadline at line 60.
p1:76 — TimeoutError raised on expiry; caught by `except Exception` at main():229.
p1:226 — asyncio.run() call uses the bounded SOCKET_WAIT_TIMEOUT (15 s); TimeoutError caught at main():229.
p1:237 — SIGTERM→wait 10 s escalation; TimeoutExpired is caught and escalates to SIGKILL (line 238).
p2-A:72 — Swallowing ConnectionRefusedError/FileNotFoundError in the probe loop (wait_for_socket:72) is intentional retry logic for a daemon still starting; the outer deadline loop bounds total time.
p2-A:208 — finally block in run_checks():208 closes the DaemonConnection; standard cleanup, not a swallow.
p2-A:229 — except Exception in main() catches and prints the error before cleanup; not a silent swallow.
p2-A:232 — finally block in main() terminates the daemon and cleans up; standard cleanup.
p2-A:238 — catches subprocess.TimeoutExpired to escalate SIGTERM→SIGKILL; intentional escalation.
p2-A:249 — catches OSError on os.remove() to tolerate a missing log file; standard cleanup.
p2-B:69 — Mislabelled: `await conn.connect()` in wait_for_socket is a direct await in an async function, not fire-and-forget.
p2-B:70 — Mislabelled: `await conn.close()` in wait_for_socket is a direct await.
p2-B:82 — Mislabelled: `await conn.connect()` in run_checks is a direct await.
p2-B:85 — Mislabelled: `await conn.command("worker", "list")` in run_checks is a direct await.
p2-B:108 — Mislabelled: `await conn.command("health", "")` is a direct await.
p2-B:118 — Mislabelled: `await conn.command("worker", "unload static")` is a direct await.
p2-B:127 — Mislabelled: `await conn.command("worker", "list")` is a direct await.
p2-B:134 — Mislabelled: `await conn.command("devices", "")` is a direct await.
p2-B:157 — Mislabelled: `await conn.command("worker", "load static")` is a direct await.
p2-B:162 — Mislabelled: `await conn.command("worker", "list")` is a direct await.
p2-B:172 — Mislabelled: `await conn.command("worker", "reload static")` is a direct await.
p2-B:181 — Mislabelled: `await conn.command("worker", "list")` is a direct await.
p2-B:190 — Mislabelled: `await conn.command("worker", "load hardware")` is a direct await.
p2-B:194 — Mislabelled: `await conn.command("worker", "list")` is a direct await.
p2-B:226 — Mislabelled: `asyncio.run()` creates a new event loop and runs to completion synchronously; not fire-and-forget.
p2-B:228 — Mislabelled: same pattern; asyncio.run() blocks until run_checks() returns.
p2-C:218 — subprocess.Popen result is assigned to `proc` and checked via `proc.poll()` at line 234; not fire-and-forget.

## Notes

All 16 Part B leads are mislabelled by the scanner (p2-B sub-flavor: plain
`await` / `asyncio.run` labeled "un-try'd await in loop/background fn";
judge the quote, not the label). Every quoted line is a direct `await`
inside an async function (wait_for_socket or run_checks) or a blocking
`asyncio.run()` call in main() that runs the loop to completion. None are
`asyncio.create_task()` calls whose result is discarded.

No prior established-context rulings reference this file. The
established_context.md confirms this file's spawn/kill path (main():218-250)
is independent from pare/tui/daemon_lifecycle.py.

Synthesis observations (own ranged reads; not leads, no findings filed):
- wait_for_socket's probe early-return (:74): if the socket file exists but
  all 20 connect probes are refused (~2 s), it returns success anyway.
  This can only cause a FALSE NEGATIVE — the real gate is run_checks' own
  `conn.connect()` (:82), whose failure fails the run loudly via
  `except Exception` (:229); no check can spuriously PASS. A slow host
  (daemon ready just past the 2 s probe beat) gets a spurious failure, not
  a spurious pass. No lead points at :74.
- Coverage check: the Ruled-out section above covers all 31 input leads
  (7 p1 + 6 p2-A + 16 p2-B + 1 p2-C ruled out, plus p1:240 as F1 = 31).
  The subagent's RETURN summary ("30 leads (8 p1 + 22 p2-A + 18 p2-B +
  1 p2-C)", "All 18 Part B leads") miscounted the p2 split (input has
  6 A / 16 B / 1 C) — 7th recorded miscount instance (standing count rule:
  the per-lead report lines match the input exactly).
- Synthesis spot-checks (6 groups, own ranged reads, all rulings hold):
  p2-A:72 + the probe loop (:59–76), p2-A:249 (:247–250), p2-C:218
  (:218–221 + :234–240), p1:73/75 (:59–76), p2-B:226/228 (:225–228),
  p1:237 + p2-A:238 (:234–240).
