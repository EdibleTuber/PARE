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

(none yet)

## Ruled-out rulings (append as dispatches complete)

(none yet)
