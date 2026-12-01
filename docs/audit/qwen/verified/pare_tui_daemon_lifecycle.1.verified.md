# Verified: pare_tui_daemon_lifecycle p1+p2+p3+p4 (task 1/2)

Persisted by synthesis after spot-checks (subagent write denied, expected).
Synthesis fixes to subagent text: the p2:29 lead (L427) was double-cited across
two groups with a phantom "line 430" attached — L430 (temp_log.unlink on
spawn failure, its own except at :431–432) carries NO lead; it is context for
p2:29's cleanup path. A hallucinated "FIREWALL list" note line was removed.

## Ruled out

**p1 (timeouts/waits — all 13 leads):** Every wait loop is deadline-bounded via `time.monotonic() + startup_timeout` (lines 157, 340, 451, 499), sleeps a sane interval (`_POLL_INTERVAL=0.1` at lines 172, 346, 470, 505), and returns a `_failed(...)` result on expiry — no silent loss. The two `child.wait(timeout=…)` calls (lines 487, 493) catch `subprocess.TimeoutExpired` and escalate to SIGKILL. The two `with _owned_lock:` contexts (lines 522, 538) use `with` which guarantees release on all paths including exceptions. Leads: p1:1–13.

**p2 A — resource cleanup (lines 112, 220, 235, 330, 332, 434):** `finally` blocks close sockets, pipes, lock fds, or release the flock — all standard cleanup, not swallowing. Leads: p2:1,6,8,19,20,30.

**p2 A — meaningful returns (lines 122, 178):** `return False` from `_not_a_socket` (FileNotFoundError — path absent) and `_probe_ok` (OSError — connect failed) respectively — designed return values, not silent continuation. Leads: p2:2,4.

**p2 A — fail-closed / normal EOF (lines 142, 214):** `_bound_in_kernel` returns `None` on OSError (fail-closed: no unlink, documented at line 136); `_read_pipe_head` breaks on `BlockingIOError` (non-blocking pipe empty — the documented non-blocking read contract, :202–203). Leads: p2:3,5.

**p2 A — daemon thread drain (lines 232, 237):** `_drain_forever` catches `(OSError, ValueError)` in a daemon thread whose sole purpose is to prevent pipe-fill; the pipe is always closed in the `finally` block (line 236). Swallowed exceptions leave no consequence (a subprocess pipe read realistically raises only those two or returns EOF). Leads: p2:7,9.

**p2 A — expected flow control / pass (lines 277, 366):** `except FileNotFoundError: pass` means "socket absent, proceed to spawn" — designed flow control. Leads: p2:10,21.

**p2 A — proper categorization (lines 279, 368):** `ConnectionRefusedError` handlers check `_not_a_socket`, `_bound_in_kernel`, and either wait (`_wait_for_starting_daemon`) or unlink — designed categorization, the spec §3 starting-vs-stale distinction. Leads: p2:11,22.

**p2 A — return _failed (lines 287, 289, 311, 321, 385, 389, 391):** All return `DaemonSpawnResult(mode="failed", …)` — operator-visible error. Leads: p2:12,13,16,18,24,25,26.

**p2 A — fall through to fallback (lines 296, 307, 399):** `mkdir` OSError → `pass` (falls to PIPE fallback, documented :292–293 and :306); `open(log, "w")` OSError → `log_fh = None` (PIPE fallback, :399–401). Documented design. Leads: p2:14,15,27.

**p2 A — meaningful path (line 317):** `BlockingIOError` → `_wait_for_concurrent_spawn` — designed concurrent-spawn-wait path (bounded, :340–346). Leads: p2:17.

**p2 A — expected race / non-critical (lines 383, 407):** `unlink` FileNotFoundError → pass (race: the stale socket vanished between check and unlink); log write OSError → pass (non-critical informational log line). Leads: p2:23,28.

**p2 A — cleanup + error (line 427):** `OSError` on spawn → unlink temp_log (its own `except OSError: pass` at :431–432 guards the cleanup unlink of `temp_log` at :430 — no lead on it) and return `_failed` — proper cleanup with operator-visible error. Lead: p2:29.

**p2 A — fallback (line 447):** `os.rename` OSError → `log_path = temp_log` — fallback to the (still-existing) temp path; the daemon log is preserved under its temp name. Lead: p2:31.

**p2 A — designed escalation (lines 489, 494):** `subprocess.TimeoutExpired` → `pass` → escalate to SIGKILL (line 491), or end the escalation after a failed kill-wait. Either way `_terminate_child` returns and its caller (:473–475) pops the child from `_owned` and returns `_failed` — the escalation never raises, never loops, and the spawn attempt ends in an operator-visible failure. Designed timeout escalation. Leads: p2:32,33.

**p2 A — cleanup in finally (line 536):** `reap`'s finally pops pid from `_owned` if `child.returncode is not None` — cleanup; a still-alive "abandoned" child deliberately stays in `_owned` (:535 comment). Lead: p2:34.

**p3 (state writes — all 5 leads):** Every `_owned` access is inside a `with _owned_lock:` block (lines 438–439, 461–462, 474–475, 522–523, 538–539). No read-then-act race across a lock drop: `reap` takes the Popen reference under the lock (:522–523) and then signals/waits on the OBJECT outside the lock — correct (the lock must not be held across a multi-second wait; the reference keeps the zombie so the PID stays valid, :77–80/:517–520). Leads: p3:1–5.

**p4 (external effects — all 14 leads):**
- Lines 140, 295, 306: `/proc/net/unix` read (OSError → None, fail-closed :142–143); `log_dir.mkdir` / `lock_parent.mkdir` (OSError → pass, documented PIPE-fallback fall-through :292–293, :300–301). Leads: p4:1–3.
- Lines 310, 426: `os.open` of the spawn lock (OSError → `_failed` with the path and reason :311–312); `spawn(cmd, popen_kwargs)` (OSError → temp-log cleanup + `_failed` :427–433). Operator-visible errors. Leads: p4:4,8.
- Lines 381, 430: stale-socket `os.unlink` under the held lock (:368–384 — the four preconditions of docstring :27–29 are all in place: lock held by the caller :324/:359, fresh connect just refused (the `ConnectionRefusedError` branch), `_not_a_socket` check :373, `_bound_in_kernel is False` re-check :375–376); the :430 temp_log.unlink is spawn-failure cleanup guarded at :431–432. Leads: p4:5,9.
- Line 413: `os.environ.copy()` is local object construction, no I/O. Lead: p4:7.
- Line 445: `os.rename` falls through to temp path on OSError (:447–448). Lead: p4:10.
- Lines 485, 491, 529, 532: `_signal_group` checks `getpgid(pid) == pid and pgid != os.getpgrp()` before `killpg`, falls back to `kill(pid)` otherwise — never signals the TUI's own process group (docstring :46–50, `_signal_group` :187–198); `ProcessLookupError`/`PermissionError` → False, and the callers' subsequent `wait`/`poll` treat a gone child as exited_clean. Leads: p4:11–14.

## Notes

- No p2 part-B or part-C leads present: the jsonl contains 34 part-A leads only. The file is synchronous (zero `await` statements) and creates no asyncio tasks. The single OS thread (`_drain_forever`, :240) is a daemon thread that drains the pipe to EOF and closes it in `finally`; no lead flagged it.
- p4 over-labels `kind` (instance #4 of the class): the four signal lines labeled `system_info` (they are process-group kills via `_signal_group`); the two `mkdir` probes labeled `fs_query` (they are directory-creation side effects, not queries). Judged on the quote, not the kind.
- p1 lead lines 522/538 are labeled `lock` — they are `with threading.Lock:` contexts, not waits; the `with` guarantees release, so ruled out on that basis (mislabel of a non-wait).
- p4 rejects-file artifact: the rejects file's 126 `not_json` fragments reconstruct to exactly the same 14 objects as the kept jsonl (multi-line JSON output; line-based gate; recovery re-gated). Not used for verification, no gap.
- Quote check (synthesis, mechanical over all 66 input lines): 0 mismatches.
- Synthesis re-adjudication: 0 subagent CONFIRMEDs to re-adjudicate; spot-checks (own ranged reads, all rulings hold): the four deadline loops (:157–172, :340–346, :451–470, :499–505), `_terminate_child` escalation (:487–495), the five `_owned` sites + the "abandoned" stay-in-`_owned` path (:535/:538–539), the unlink precondition (:368–384), `_signal_group` safety (:187–198).
