# Verified: pare_capture_store p2 p3 p4 p5 (task 1/1)

## Ruled out
p2-A:70 — exception is cleaned up (store.close) and re-raised, not swallowed.
p2-A:88 — flock OSError is lock contention, converted to clear RuntimeError with helpful message.
p2-A:134 — close_all's except-pass on fh.close() runs only at daemon shutdown (agent.py:383–386); flock releases at process exit, no consequence.
p3:30–35 — six constructor assignments in sync __init__, no awaits, no concurrency risk.
p3:60 — single assignment in synchronous resolve(), no awaits, no other path reads before resolve returns.
p3:73 — single dict insertion in synchronous resolve(); no await between cache read :61 and write, no lost update.
p3:94 — single dict insertion in synchronous _take_lock(), no awaits.
p3:130/136 — clear() in synchronous close_all(), no awaits, no concurrent access.
p4:46 — os.getcwd() on the daemon's own cwd (process never chdirs); failure raises loudly, no silent loss.
p4:64 — CaptureStore.open sits OUTSIDE the :66 try (which covers only gitignore/lock); a failure raises loudly to the caller with nothing opened, so nothing leaks.
p4:68/69 — _write_gitignore/_take_lock calls are inside the :66 try → store.close then raise.
p4:79/80/81 — _write_gitignore lines are reached from resolve() inside the :66 try.
p4:85/87 — _take_lock lines are reached from resolve() inside the :66 try; the OSError path also closes fh before raising RuntimeError.
p4:124 — store.write() only enqueues and returns ref (agent_core capture/store.py:192); commit failure surfaces at :125.
p4:125 — store.get(ref) awaits the pending-writes future (store.py:211); failure propagates to _pane_activity_worker's except Exception → counter + logger.exception (agent.py:472–483).
p5:1 — consistent: _write_gitignore :68 + _take_lock :69 confirm both behaviors.
p5:2 — consistent: fcntl.flock at :87 confirms advisory lock.
p5:3 — consistent: write_async delegates to store.write() at :124, matching the docstring.
p5:4 — cannot_tell in-file; resolved TRUE cross-file: per-store writer thread + own sqlite connection (store.py:70–80, :111).
p5:5 — consistent: manager has no writer thread of its own (no threading import in this file).
p5:6 — consistent: awaits store.write() :124 (and store.get(ref) :125).
p5:7 — consistent: resolve_capture_db at :47 is the only I/O in resolve_db_path.
p5:8 — consistent: no store opened in resolve_db_path, only resolve_capture_db at :47.
p5:9 — cannot_tell in-file; resolved TRUE cross-file: open() creates 0o700 dir / 0o600 db (store.py:88–94).
p5:10 — consistent: store.close() at :71 in the except block closes the handle on failure.
p5:11 — consistent: lock fh stored in self._locks at :94, closed in close_all at :131–135.
p5:12 — consistent: store owns its writer thread, manager delegates at :124.
p5:13 — consistent: await store.get(ref) at :125 waits for the commit.
p5:14 — consistent: Task 3's per-manager writer thread is gone — no Thread/threading/Queue in this file.
p5:15 — consistent: one writer per store (store.py:78–80).
p5:16 — consistent: N stores → N writer threads, not one thread with N connections.
p5:17 — consistent: store.write() only enqueues and returns ref (store.py:192).
p5:18 — consistent: store.write() does NOT wait for the commit.

## Notes
- p4 kinds are mostly accurate in this file; the only stretch is p4:87 (flock labeled file_write — it is a lock acquisition). Judged on the quote, not the kind.
- p5 verdicts seen: consistent=16, contradicted=0, cannot_tell=2 (both resolved TRUE cross-file via agent_core/capture/store.py).
- The docstring's agent_core-1.11.0-era cites (capture/store.py:191–208, :210–214) drift ~1 line in installed 1.13.0 (write :192, get :211) — substance intact, not a finding.
- No confirmed findings in this file.
- Persisted by synthesis after spot-checks (subagent write denied); p5 Ruled-out labels normalized to row indices and 6 duplicate lines merged; the p4:64 reason and the p4-Notes line corrected by synthesis.
