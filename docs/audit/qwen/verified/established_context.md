# Established context — PARE audit synthesis (accumulating)

Seeded 2026-11-15 (synthesis, fresh session after fix round 2; every seed
verified against the tree at HEAD 050751e BEFORE first dispatch, per
docs/audit/brief_template.md). This file is the durable record: every
dispatch brief carries its contents, and confirmed findings + ruled-out
rulings are appended here as dispatches complete.

## Seeds (verified 2026-11-15 against installed agent_core 1.13.0 + repo)

- agent_core (the shared library) lives at
  /mnt/secondary/projects/PARE/.venv/lib/python3.12/site-packages/agent_core/
  — follow helper chains into it when judging cross-file behavior (grep +
  ranged reads only). PARE is a thin subclass: RiskAwareToolPool
  (agent_core/workers/risk_pool.py:153), the capture layer
  (agent_core/capture/), worker discovery (agent_core/workers/), and the
  daemon itself (agent_core/daemon.py) are agent_core's.
- Daemon: ONE task per message — agent_core/daemon.py:118-127 wraps each
  ChatMessage/CommandMessage in its own
  `asyncio.create_task(self._run_handler(...))` (tasks tracked in
  owned_tasks, cancelled on connection close, daemon.py:145-152).
  `_run_handler` (daemon.py:159-174) catches exceptions from the handler's
  async-for iteration only and writes an ErrorMessage; tasks SPAWNED inside
  the handler are NOT covered by that catch (their exceptions surface as
  "Task exception was never retrieved"). Same pattern as PAL A1/A4.
- RiskAwareToolPool (agent_core/workers/risk_pool.py:153): call_tool is the
  single chokepoint (risk_pool.py:4); only high/critical are gated
  (risk_pool.py:513); session approval is consulted only when
  `effective != "critical"` (risk_pool.py:514), and a session-scoped
  approval decision is recorded only for non-critical (risk_pool.py:595) —
  critical is NEVER session-approved. low/medium pass through ungated.
- Capture store: `resolve_capture_db` (agent_core/capture/project.py:6-16)
  walks up from cwd for the marker, stopping BEFORE $HOME ("a marker exactly
  at $HOME is ignored"; `if d == home or d == d.parent: break`, :15-16).
  CaptureStoreManager (pare/capture_store.py:28) holds an fcntl advisory
  lock on .pare/daemon.lock (pare/capture_store.py:83-85) so a second daemon
  on the same project fails loudly instead of racing FTS writes
  (pare/capture_store.py:7-8). Heuristic from the ledger: the capture store
  is an audit/side-channel, NOT a substitute for the tool's output
  ("Store != Substitute") — judge its writes on guard/consequence.
- workers.yaml is the trust anchor: WorkerSpec (agent_core/workers/types.py:64)
  has `model_config = ConfigDict(extra="forbid")` (types.py:67), so an
  unknown key aborts the whole file; tests/test_workers_yaml_format_comment.py
  pins the header comment block.
- apk_re_agents is dead code (operator-confirmed): the commented-out
  workers.yaml block and tests/test_apk_re_agents_client.py are traces, not
  findings.

## Confirmed findings (append as dispatches complete)

- A1 [A][Low] (pare/agent.py:349–386, + :402–437): `ashutdown`'s `try` has
  NO `except` — only the `finally` (:383–386, closes capture stores).
  `_drain_pane_activity_queue` catches only `asyncio.TimeoutError`
  (:426), so any other exception escaping the drain at :368 skips the
  pane-activity task cancellation (:369–373) and
  `worker_manager.stop_liveness()`/`close_all()` (:374–382) — worker
  subprocesses left running. The only realistic raise today is
  `CancelledError` (ashutdown's own task cancelled mid-drain), which
  correctly propagates — defensive gap, not live misbehavior. Filed from
  dispatch 1 (pare_agent.1.verified.md); synthesis re-adjudicated CONFIRMED
  2026-11-15 by ranged reads.

## Ruled-out rulings (append as dispatches complete)

pare/agent.py (dispatch 1, task 1/5 — 84 leads: p1:1-3, p2:1-32, p3:1-49;
scope over-run into p3:34–49 noted; report
docs/audit/qwen/verified/pare_agent.1.verified.md, persisted by synthesis
after spot-checks):

- Both background tasks are tracked AND awaited in ashutdown — `_sweep_task`
  (create_task :266, cancelled+awaited under `suppress(CancelledError)`
  :355–359) and `_pane_activity_task` (create_task :448, cancelled+awaited
  :369–373). NO PAL-A4 fire-and-forget anywhere in this file: a p2-B or
  p2-C lead on a create_task here is safe unless it cites an untracked task.
- The round loop in handle_chat has ONE `try:` (:611) running to
  `except Exception as exc:` at :860 → `logger.exception` +
  `yield ErrorMessage(...)`. Every other p2-A except in the file logs,
  re-raises, or converts to a user-facing message — no silent swallowing
  (all 29 p2-A leads ruled out on that basis).
- `except asyncio.CancelledError:` around `tool_executor.run` (:758–773)
  settles in-flight tool ids via `_settle(..., done_ids)` (:772) and
  re-raises (:773) — never swallowed; the :762–771 comment explains that
  un-settled ids would invalidate the channel's next request.
- All p3 state writes in the file are event-loop-safe: no read-modify-write
  with an await between read and write (every `+=` site is synchronous);
  dict/list writes go to per-channel conversation objects, per-message
  context objects, or locals; `_ensure_pane_activity_worker`
  check-then-create (:447–449) is inside a synchronous `def` (:438) with no
  await point.
- p2-B:30 (line 266) is a `create_task` mislabeled part-B — PARE's first
  instance of PAL's p2-B mislabel class (the pass labels task creation as
  un-try'd await); judge the `quote`, not the label.
- p1:2/p1:3 timeout claims: the 5.0 s `_drain_pane_activity_queue` timeout
  IS caught inside that function (:426) — the "timeout not caught in
  ashutdown" concern is wrong; the distinct unguarded-propagation gap on
  the same lines is filed as A1 (do not re-file the timeout framing).
- Synthesis spot-checks (5 leads, own ranged reads, all confirm): p2-C:31,
  p2-A:24, p3:19, p2-A:25–26, p3:20.

pare/agent.py (dispatch 2, task 2/5 — 52 leads: p4:1-6, p5:1-46; report
docs/audit/qwen/verified/pare_agent.2.verified.md, persisted by synthesis
after spot-checks): 0 findings, all 52 ruled out.

- Every p4 external effect in this file is guarded: the prompts/system.md
  read (:391–392) uses `exists()` + string fallback; the pane-activity
  capture write (:510) is wrapped by `except Exception` →
  `logger.exception` + `pane_activity_write_failures += 1` in the
  `_pane_activity_worker` loop (:472–483); the arcticbase publish
  (:911–913, inside `try:` :910) is caught by
  `except (ArcticBaseError, OSError)` (:914) and returned as a reported
  error string — "Reported, never raised".
- p5 leads 1–46: consistent=40, cannot_tell=6 (external spec/operator
  design claims at :110, :123, :127, :138, :168, :5), contradicted=0.
- Dynamic tool registration claim (p5:12/13) is TRUE cross-file:
  agent_core/runtime.py:47–49 does `all_tools = declared + [t for t in
  dynamic if t not in declared]`; framework managers (command_registry,
  prompt_builder) are populated at runtime.py:58–65.
- p4:1 (line 391) mislabels a `Path` construction as `fs_query` — instance
  #2 of the p4 kind-mislabel class (judge the quote, not the kind).
- Synthesis spot-checks (6 reads / 7 leads, own ranged reads, all confirm):
  p4:1, p4:2, p4:4, p4:5, p4:6, p4:3, p5:15, p5:40, p5:12/13, p5:44.
