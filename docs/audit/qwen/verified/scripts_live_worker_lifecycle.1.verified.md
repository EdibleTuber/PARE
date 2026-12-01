# Verified: scripts_live_worker_lifecycle p1,p2,p3,p4,p5 (task 1/1)

(Synthesis-persisted after spot-checks: the subagent's write tool was DENIED
— 4th denied write of the audit — and returned the full report in RETURN; this
file was persisted verbatim in substance by synthesis, with the p5 Ruled-out
lines added and the cross-file p5 resolutions recorded below. No subagent
CONFIRMED findings to re-adjudicate; synthesis's own ranged reads confirm all
71 rulings. Quote check: 71/71 exact-line hits, 0 mismatches.)

## Ruled out

**p1 (1):**
- p1:115 — bounded poll-wait (50 × 0.1 s = 5 s max, `break` on death) for subprocess reaping; intentional.

**p2 (3, all part-A):**
- p2-A:46 — `alive()` returns False on OSError; handler is the liveness-probe result, a real consequence.
- p2-A:80 — main() catches the EXPECTED TypeError from the duck-type guard, records `check(..., True, True)` + prints the message; the no-raise branch records the failure. Not a swallow.
- p2-A:169 — tail `finally` runs `shutil.rmtree(AUDIT, ignore_errors=True)`; guaranteed tempdir cleanup, no error propagation.

**p3 (39):**
- p3:18 — module-level `executor_mod.BUILTIN_TOOLS = []`; intentional, documented harness setup ("scratch harness: no agent to satisfy `requires`"), standalone process, no concurrent reader.
- p3:34 — module-level `AUDIT = tempfile.mkdtemp(...)`; one-time run-scoped assignment, unique per invocation.
- p3:62 — `reg.add(WorkerSpec(name="ghost", ...))`; mutates the script's own WorkerRegistry instance, linear single-task setup.
- p3:74,79,81,86,87,89,91,92,98,99,103,104,105,109,110,111,116,117,120,125,129,130,135,136,137,139,143,144,148,150,152,153,155,156 — all `ok &= check(...)` accumulations on a local boolean in a linear, single-task `async main()` with no other reader.
- p3:166 — module-level `rc = 1`; initial value, no concurrency.
- p3:168 — `rc = asyncio.run(main())`; single assignment of the exit code, no other reader.

**p4 (14):**
- p4:27 — `WORKERS_YAML = "…/workers.yaml"` string constant; not an external effect; mislabeled `fs_query`.
- p4:34 — `tempfile.mkdtemp` at startup; required setup, failure raises loudly (script can't proceed without it).
- p4:57 — `WorkerRegistry.load(WORKERS_YAML)` at startup; required trust-anchor read, failure raises loudly.
- p4:63 — `WorkerSpec(...)` construction; pure object build, the real spawn is later in `mgr.load()`; mislabeled `subprocess`.
- p4:85 — `mgr.load("static")`; real subprocess + MCP handshake, result checked via `res.ok` :86; by-design live effect, loud on failure.
- p4:108 — `mgr.unload("static")`; result checked via `res.ok` :109.
- p4:123 — `mgr.load("static")` (reload section); subsequent pid/tool checks fail loudly on error.
- p4:127 — `mgr.reload("static")`; result checked via `r.ok` :129.
- p4:134 — `mgr.load("ghost")`; intentional failure-testing (step 8), result checked via `res.ok`/`res.error_kind` :135–136.
- p4:142 — `mgr.close_all()`; cleanup that kills the worker subprocess; followed by `alive`/`is_connected` checks :143–144 that fail loudly.
- p4:147 — `import glob, json`; import statement, not a file read; mislabeled `file_read`.
- p4:149 — `glob.glob(os.path.join(AUDIT, "*.jsonl"))`; fs query of the script's own AUDIT dir, returns `[]` on error.
- p4:150 — `open(f)` read of audit rows the script itself just wrote, in the verification step; failure raises loudly.
- p4:170 — `shutil.rmtree(AUDIT, ignore_errors=True)`; properly guarded.

**p5 (14):** (verdicts over the kept jsonl: consistent=10, cannot_tell=4, contradicted=0)
- p5:1 — claim (drives the real WorkerManager) is true of the code (main() builds `WorkerManager(reg, pool, ex)` :73); no drift.
- p5:3 — "the suite exercises the lifecycle against a toy stub" is a cross-file claim about the pytest suite; cannot_tell_from_this_file, no drift evidence.
- p5:4 — claim (same binary workers.yaml points at) verified TRUE cross-file: `workers.yaml:79` `command: …/.venv/bin/pare-static-mcp`; no drift.
- p5:5 — claim (asserts real pids / MCP handshake / audit rows) is true of the code (:88–93, :146–160); no drift.
- p5:7 — "the worker lifecycle never touches the model" is a design claim; the static worker is a local stdio binary with no model endpoint (`workers.yaml:78–83`); cannot_tell_from_this_file, no drift evidence.
- p5:12 — claim (exits non-zero if any check fails) is true of the code (`return 0 if ok else 1` :163, `sys.exit(rc)` :171); no drift.
- p5:28 — "AuditLog names its file by calendar date" verified TRUE cross-file: `agent_core/workers/audit.py:28` `path = self._directory / f"audit-{_today_utc()}.jsonl"`, `_today_utc` :15–16 = UTC `%Y-%m-%d`; no drift (resolves the input cannot_tell).
- p5:30 — claim (worker_loaded rows expect a count of 3) is true of the code: exactly 3 successful loads (:85, :123, :127); the ghost load :134 fails and emits no `worker_loaded`; no drift.
- p5:32 — claim (fresh tempdir per invocation makes it idempotent) is true of the code (`AUDIT = tempfile.mkdtemp(...)` :34); no drift.
- p5:33 — claim (main() removes it on the way out, pass or fail) is true of the code (tail `finally` :169–170); no drift.
- p5:58 — "hardware is declared by plan 2's Task 2, which has not run" is an external plan reference; cannot_tell_from_this_file. Cross-file note (synthesis): `hardware` IS now declared at `workers.yaml:115`, but as a NETWORKED streamable_http worker (100.97.133.126:9102) that cannot run in this local "no inference server needed" script — the synthetic `ghost` stdio worker is the correct stand-in; the comment's rationale is stale but the behavior is sound; no finding.
- p5:59 — claim (stands in a synthetic declared-but-unbuildable worker) is true of the code (:62–64); no drift.
- p5:60 — claim (catalog/failure paths exercised against the real manager) is true of the code (steps 4–8); no drift.
- p5:76 — claim (the constructor's duck-type guard rejects the raw inner pool) verified TRUE cross-file: `agent_core/workers/manager.py:152` `if not callable(getattr(tool_pool, "emit_lifecycle", None))` → `raise TypeError` :161; no drift.

## Notes

- 71 leads total (p1:1, p2:3, p3:39, p4:14, p5:14); 0 confirmed findings.
- Module character: a linear, single-task live-EXECUTION harness (`asyncio.run(main())`,
  "Not a test — an execution"). No `create_task` anywhere, no other reader of any
  state, so every p3 write is a local/linear accumulation (the `ok &= check(...)`
  pattern) or a one-time setup; no concurrency or atomicity issue is possible here.
  This is the same "execution, not test" class as scripts/smoke_worker_commands.py
  (dispatch 15, Q1 its only finding).
- p4 kind-mislabel instances (3, continuing the standing class — instances #5/#6/#7
  of the audit): p4:27 (`fs_query` → string-constant assignment), p4:63 (`subprocess`
  → `WorkerSpec` object construction), p4:147 (`file_read` → `import` statement).
  Judged on the quote, not the kind.
- p5 verdicts seen over the kept jsonl (measured, canonical): consistent=10,
  contradicted=0, cannot_tell=4 (src lines 3, 7, 28, 58). The subagent's RETURN
  matched the measured counts (no miscount — standing count rule).
- Cross-file p5 resolutions (synthesis, own ranged reads): p5:28 → TRUE
  (audit.py:28); p5:4 → TRUE (workers.yaml:79); p5:76 → TRUE (manager.py:152–165);
  p5:30 → TRUE (three loads :85/:123/:127). Remaining cannot_tell: p5:3 (test-suite
  claim), p5:7 (design claim), p5:58 (external plan reference; hardware is now
  declared but networked, so unusable here — behavior sound, rationale stale, no
  finding).
- Rejects artifact (recorded per the template, not a verification gap): the
  `p5_claims__scripts_live_worker_lifecycle.rejects.jsonl` holds 180 `not_json`
  fragments (known line-split artifact class, cf. smoke_worker_commands 207→23,
  daemon_lifecycle 693). Run via `recover_fragments.py` before dispatch: 180
  fragments → 20 objects, of which 14 are EXACT duplicates of the 14 kept objects
  (0 appended, the kept set is fully accounted for) and 6 FAILED the
  `run_inventory.check_object` gate. The 6 failures are all `verdict=consistent`
  and all the same artifact: the multi-line emission dropped the literal leading
  `\n` inside each `print("\n<n>. …")` string, so the reconstructed quote no longer
  matches the source line exactly (e.g. reconstructed `print("5. unload — …")` vs
  source `print("\n5. unload — …")` :107). The gate correctly rejected them; they
  are not lost leads and not new leads. 14 kept + 6 artifact-rejected = 20
  reconstructed objects.
