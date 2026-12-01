# Verified: pare_tui_app p1(7)+p2(26)+p3:1-35 (task 1/4)

Input: docs/audit/qwen/out/p1_timeouts_waits__pare_tui_app.jsonl (all 7
rows), p2_exceptions_tasks__pare_tui_app.jsonl (all 26 rows),
p3_state_writes__pare_tui_app.jsonl ROWS 1–35 OF 55 (rows 36–55 belong to
task 2/4). 68 leads total, all citing pare/tui/app.py.

## F1 [A][Low] Broad exception swallow in on_unmount task-cancel await
(FLIPPED by synthesis 2026-11-18 — RULED OUT, not filed; see Synthesis
section below)

`app.py:684` — `except (asyncio.CancelledError, Exception): pass` swallows
any exception raised while awaiting the cancelled `_daemon_connect_task`.
The task was explicitly cancelled at line 681, so `CancelledError` is
expected; the `Exception` arm catches any other error during the task's
cleanup, but those are silently lost. This is **intentional**: the unmount
handler must proceed to reap the daemon (line 691) even if the task's
cleanup fails, and the comment in `_spawn_then_connect` (line 585)
confirms the design — exceptions from the spawn/connect task are surfaced
via the transcript, not re-raised. Still, the broad catch masks bugs in
the task's own exception handling.

Leads: p1:5, p2-A:10

## Ruled out

**P1 (all 7):**
- p1:1 (line 180, timeout=5) — Timeout caught by `except (OSError, subprocess.SubprocessError)` at line 185; `TimeoutExpired` is a subclass of `OSError`.
- p1:2 (line 494, set_interval 1.0) — Textual interval timer; exceptions in `_refresh_status_bar` are handled by Textual's own callback machinery, not a gap.
- p1:3 (line 641, run_in_executor None) — Default executor for CPU-bound work; result is `await`'d at line 655.
- p1:4 (line 655, await asyncio.shield(fut)) — Caught by `except Exception as exc:` at line 656 (logs + writes transcript + returns False).
- p1:5 (line 683, await task) — see F1 (flipped to ruled out by synthesis).
- p1:6 (line 711, await asyncio.shield(fut)) — Caught by `except Exception: pass` at line 712 with inline comment "nothing is owned"; intentional in a reap path.
- p1:7 (line 721, asyncio.to_thread(reap, pid)) — Caught by `except Exception:` at line 722 (logs + returns).

**P2-A (21 leads):**
- p2-A:1 (line 150, hardware_endpoint) — Returns `None` for bad config; intentional lenient resolution (docstring at line 136).
- p2-A:2 (line 183, _systemd_unit_enabled) — Returns `False` for missing systemctl; intentional "no unit" result (docstring line 171).
- p2-A:3 (line 185, _systemd_unit_enabled) — Logs + returns `None`; intentional "unknown" result (docstring line 172).
- p2-A:4 (line 482, _set_pane_daemon_session) — Returns silently on `query_one` failure; intentional — pane dock may not exist yet during compose.
- p2-A:5 (line 541, _install_sighup_handler) — Logs + returns; intentional (signal handler install can fail on non-main threads).
- p2-A:6 (line 556, _remove_sighup_handler) — Logs; intentional cleanup.
- p2-A:7 (line 564, _connect) — Logs + sets field + writes transcript; intentional connection failure handling.
- p2-A:8 (line 601, _spawn_then_connect) — Logs + sets field + writes transcript; intentional spawn/connect failure handling.
- p2-A:9 (line 656, _detect_or_spawn_daemon) — Logs + sets field + writes transcript + returns False; intentional.
- p2-A:10 (line 684, on_unmount) — see F1 (flipped to ruled out by synthesis).
- p2-A:11 (line 689, finally) — `finally:` ensures `_reap_owned_daemon` runs; intentional cleanup invariant.
- p2-A:12 (line 692, finally) — `finally:` ensures `_remove_sighup_handler` runs last; intentional (comment at line 693).
- p2-A:14 (line 722, _reap_owned_daemon) — Logs + returns; intentional (docstring line 702: "Any failure is logged and never crashes the exit").
- p2-A:15 (line 739, _write_entry) — Returns silently on `query_one` failure; intentional — transcript widget may not exist.
- p2-A:16 (line 764, _sync_live_reply) — Returns silently on `query_one` failure; intentional — live-scroll widget may not exist.
- p2-A:17 (line 788, _render_live_reply) — Logs; intentional reply render failure.
- p2-A:18 (line 813, _submit_line) — Logs + writes transcript; intentional (docstring line 814-818).
- p2-A:19 (line 855, action_cycle_layout) — Returns silently on `query_one` failure; intentional layout toggle.
- p2-A:20 (line 890, _refresh_status_bar) — Returns silently on `query_one` failure; intentional status refresh.
- p2-A:21 (line 929, _send_approval_response) — Logs + writes transcript; intentional (docstring line 922-925).

**P2-B (2 leads — mislabelled):**
- p2-B:22 (line 655) — Mislabel: this is an `await` inside a `try:` block (line 654), not a bare/un-try'd await. The `try/except Exception` at line 656 catches failures.
- p2-B:23 (line 711) — Mislabel: same pattern; `await asyncio.shield(fut)` inside `try:` (line 707), caught by `except Exception: pass` at line 712.

**P2-C (4 leads — all safe):**
- p2-C:24 (line 516) — Result kept in `self._daemon_connect_task`, awaited at line 683 in `on_unmount`. Safe.
- p2-C:25 (line 641) — Result kept in `fut`, shielded and awaited at line 655. Safe.
- p2-C:26 (line 770) — Result kept in `self._live_render_task`, guarded by the `done()` check at line 769; task body is fully except-guarded (see Notes). Safe.

**P3 (the subagent processed ALL 55 rows, not the 35 in scope — scope
overrun, see Notes; all safe):**
- p3:1–21 (lines 356–396, `__init__`) — Constructor assignments, no awaits, no concurrency. Ruled out.
- p3:22–40 (rows 22–40: in-scope 22–35 = lines 486–653, over-scope 36–40 = lines 658–717) — Synchronous state writes or tracked task creation; no await between read and write of any shared state.
- p3:41 (line 753) — `self._live_generation += 1` is synchronous; no await point.
- p3:42–44 (lines 768–777) — `_live_dirty`/`_live_generation` coalescing mechanism; generation check at line 784 prevents stale renders. No lost-update risk.
- p3:45–55 (lines 834–898) — Synchronous assignments in event-loop callbacks or widget attribute updates; no concurrent reader between reads and writes.

## Notes

- **p2-B mislabel (2 leads):** Both p2-B:22 (line 655) and p2-B:23 (line 711) are `await` statements inside `try:` blocks, not bare/un-try'd awaits. Same mislabel class observed in the pare/agent.py audit.
- **p2-C:26 (line 770):** Lead claims result "awaited or checked" at line 769; line 769 is `if self._live_render_task is None or self._live_render_task.done():` — a `done()` guard, not an await. Accurate description: tracked task + `done()` coalescing guard + fully except-guarded body (`_render_live_reply` :773–789, `except Exception: logger.exception`). The subagent's "awaited inside itself at line 783" phrasing in its return is garbled — :783 is the task's own `await live.update(text)`.
- **p3 scope overrun:** the brief bounded p3 to rows 1–35, but the
  subagent processed all 55 rows — its P3 groups (1–21 / 22–40 / 41 /
  42–44 / 45–55) are the true row numbers and its row→line mappings match
  the file (p3:41 = line 753, p3:42–44 = lines 768–777, p3:55 = line
  898). 88 leads were verified, not the planned 68. Rows 36–55 are
  therefore covered HERE and excluded from task 2/4's brief. Synthesis
  spot-checked the over-covered leads (see Synthesis section). Same
  overrun class as pare/agent.py task 1/5 (p3:34–49).
- **p2-A:10 (line 684):** The only lead the subagent filed (F1); synthesis
  FLIPPED it to ruled out (first synthesis-side flip of this audit) — see
  below.

---

## Synthesis (persisted 2026-11-18 after spot-checks)

> Persistence note: the subagent's write tool was DENIED (expected per the
> template); the report above is persisted from the subagent's returned
> message (subagent session ses_e13cded27ffeZ6Uf8jHUWfSfTZ), with the
> F1 FLIPPED marker and the p3 scope-overrun corrections noted in Notes
> and the Ruled-out section. Two corrections concern the subagent's
> RETURN block, which is not part of the report: (1) scope — the brief
> specified p3 rows 1–35, but the subagent processed all 55 rows (88
> leads verified, not the planned 68); p3:36–55 is covered HERE and
> excluded from task 2/4's brief; (2) "Ruled out: 67" miscounts — the
> Ruled-out section covers all 88 leads (7 p1 + 26 p2 + 55 p3), of which
> 2 (p1:5, p2-A:10) were filed as F1 and synthesis then ruled F1 out, so
> all 88 end ruled out. "Report written: no" is the expected write
> denial, not a failure. Return's other fields: quote/schema mismatches =
> the p2-C:26 phrasing; unverifiable = none.

### F1 re-adjudication — RULED OUT (first synthesis-side flip of this audit)

Own ranged reads: app.py:516–518 (task creation in `on_mount`),
:584–605 (`_spawn_then_connect`), :677–694 (`on_unmount`), :730–744
(`_write_transcript`/`_write_entry`), :886–899 (`_refresh_status_bar`).

- The awaited task is `self._daemon_connect_task` =
  `create_task(self._spawn_then_connect(start))` (:516–518). The ENTIRE
  body of `_spawn_then_connect` is wrapped in `try/except Exception`
  (:589–604) → `logger.exception("daemon spawn/connect task failed")` +
  `self._write_transcript(f"[daemon spawn failed: ...]")`; the :585–588
  comment states the design: nothing awaits this task on the happy path,
  so an escaping exception would never be retrieved — "Surface it
  instead. (CancelledError is not an Exception and still propagates.)"
- The single call OUTSIDE that try, `self._refresh_status_bar()` (:605),
  is itself internally guarded (:887–891, `query_one` failure →
  return); `_write_transcript` → `_write_entry` is guarded the same way
  (:737–740). So the only exception that can realistically escape the
  task is the `CancelledError` injected by `task.cancel()` (:681).
- Swallowing that `CancelledError` at :684 is REQUIRED, not a gap: it is
  the CHILD task's cancellation, not `on_unmount`'s own; propagating it
  would skip `await stop()` (:688). The `Exception` arm is a defensive
  catch-all whose only plausible content has already been logged
  (:602) and surfaced in the transcript before it escapes.
- The catch skips nothing: `session.stop()` and the `finally`-guaranteed
  reap (:690–694) run unconditionally after it — the inverse of A1, where
  the MISSING except is what skipped daemon cleanup.
- The subagent's own F1 text concedes "This is **intentional**" and
  locates the only consequence as "masks bugs in the task's own
  exception handling" — a hypothetical future risk, no live work loss,
  no state corruption, no skipped cleanup. Fails the p2-A bar (not
  unlogged — the content is logged at :602; not a misleading
  success). Ruled out.

### Ruled-out spot-checks (5 in-scope lead groups, own ranged reads — all rulings hold)

- p1:1 (line 180) + p2-A:2/3 (lines 183–188): `_systemd_unit_enabled` —
  `timeout=5` is bounded; `except FileNotFoundError: return False`
  (missing binary = definite "no unit", docstring :171–172);
  `except (OSError, subprocess.SubprocessError)` → `logger.exception` +
  `return None` ("unknown", docstring :172–173); `TimeoutExpired` is a
  `SubprocessError` subclass → caught, logged, tri-state by design.
  Ruling holds.
- p2-C:24 (line 516): task tracked in `self._daemon_connect_task`,
  cancelled + awaited in `on_unmount` :679–685. Ruling holds.
- p2-C:26 (line 770): `_sync_live_reply`'s `done()` guard (:769)
  prevents duplicate render tasks; `_render_live_reply`'s body is fully
  wrapped (:773–789, `except Exception: logger.exception`) — no
  un-retrieved-exception risk. Ruling (safe) holds.
- p1:6 (line 711) + p2-A:14 (line 722): `_reap_owned_daemon` — the
  `except Exception: pass  # nothing is owned` at :712–713 is accurate:
  `_record_spawn` (:621–622) returns early when `fut.exception()` is
  set, so a failed spawn future never records a PID; the
  `to_thread(reap, pid)` failure path :722–724 logs + returns
  (docstring :701–703: "Any failure is logged and never crashes the
  exit"). Ruling holds.
- p2-A:15 (line 739) + p2-A:20 (line 890): the `query_one` guards in
  `_write_entry` (:737–740) and `_refresh_status_bar` (:887–891) —
  silent return while the widget is not in the DOM (compose/unmount
  window); consequence is a skipped UI update, no state loss. Ruling
  holds.

### Overrun (p3:36–55, 20 leads) spot-checks (9 lead groups, own ranged reads — all rulings hold)

- p3:36–37 (lines 658, 668): `self._daemon_spawn_failed = True` in the
  detect_or_spawn except/failed paths — synchronous flag writes. Holds.
- p3:38–39 (lines 681, 694, on_unmount): `task.cancel()` and the
  finally-guaranteed `_remove_sighup_handler()` call — not shared-state
  writes. Holds.
- p3:40 (line 717): `pid, self._daemon_owned_pid =
  self._daemon_owned_pid, None` — synchronous consume-once swap in
  `_reap_owned_daemon`, single-threaded loop. Holds.
- p3:41 (line 753): `self._live_generation += 1` in `_commit`
  (:746–754) — synchronous `def`, no await between read and write; the
  sole reader is the render task comparing generations (:778/:784).
  No lost update. Holds.
- p3:42–44 (lines 768, 770, 777): the `_live_dirty`/`_live_render_task`
  coalescing writes — synchronous; the :784 generation check prevents
  stale renders. Holds.
- p3:45–47 (lines 834–840, `_on_daemon_message`): `self._daemon_connected = False`
  / `self._daemon_spawn_failed = False` — synchronous event-handler
  writes at the single dispatch point. Holds.
- p3:48 (line 857, `action_cycle_layout`): `self._layout_index =
  (self._layout_index + 1) % len(LAYOUT_CLASSES)` — synchronous RMW, no
  await between. Holds.
- p3:49–51 (lines 875–884): `_saved_theme`/`self.theme` writes in
  `_load_theme`/`watch_theme` — synchronous, config-gated. Holds.
- p3:52–55 (lines 893–898, `_refresh_status_bar`): synchronous widget
  attribute writes. Holds.
