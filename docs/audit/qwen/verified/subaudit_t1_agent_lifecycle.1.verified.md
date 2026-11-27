# Verified: agent.py recovery sub-audit, T1 (lifecycle)

- Repo: PARE, `main`, HEAD `f5769db`. Installed agent_core 1.13.0.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 352-line
  RETURN, exit 0, **450 seconds**.
- Read-receipt: `INDEX.md wc -l = 139` — **correct**.
- Leads: **16 total** — 5 cross-file, settled by synthesis before dispatch; 11
  self-contained, dispatched.
- Reviewer outcome: 11 of 11 adjudicated, 10 CONSISTENT, 1 CANNOT_TELL, one
  finding filed (F1).
- Synthesis outcome: **F1 REFUTED by measurement, and the cause was my own
  brief.** One finding filed from synthesis's own half: **W22 [Low]**. All 16
  leads now settled; **zero of the 16 claims is false.**

## The five cross-file leads, measured before dispatch

The reviewer has no shell, but it does have file reads — a distinction this
dispatch proved I had not internalised (below). These five were settled against
the installed `agent_core`:

- `:169` "`tool_approval_registry` ... populated on self at this point by
  agent_core's runtime" — **ACCURATE.** `runtime.py:97` assigns it; `:117`
  calls `agent.setup()`. Order confirmed by line position in one file.
- `:183-184` "Same pattern the framework uses for command_registry
  (`agent_core/runtime.py:55-58`)" — **ACCURATE INCLUDING THE LINE NUMBERS.**
  `:55-57` is the sentinel comment, `:58` is `agent.command_registry = None`.
  Worth recording as the counter-example to W8/W9/W11: a cross-repo line
  citation in this codebase that is still exactly right.
- `:342-343` `close_all()` "lets a CancelledError through ... suppresses plain
  Exception internally" — **ACCURATE.** `WorkerManager.close_all` is two
  `contextlib.suppress(Exception)` blocks, and `CancelledError` derives from
  `BaseException`, not `Exception`, so it passes through. The comment is right
  about both halves.
- `:345` "`WorkerManager()` rejected a misconfigured pool" — **ACCURATE.**
  `WorkerManager.__init__` raises `TypeError` when `tool_pool` lacks
  `emit_lifecycle`, with its own comment explaining that a mis-wire "produced a
  fully working worker fleet with NO risk gate, NO approval and NO audit".

## W22 — found by verifying the leads, not by doubting them

L8 and L10 claim `astartup()` runs in the serving loop and before the daemon
accepts a connection. **Both are true**: `agent_core/daemon.py:62-67` passes
`start_serving=False`, `:69` awaits `astartup()`, `:78` reaches
`serve_forever()`. Confirming that is what put `:68-75` in front of me — the
`try/except Exception` that logs and, in its own words, "serve[s] degraded
instead".

That refutes the reasoning in `pare/commands/worker.py:107-112`, which calls
the `mgr is None` state "Not reachable today (the daemon binds with
`start_serving=False` and awaits `astartup()` before accepting)". Awaiting
`astartup()` before accepting does not mean it SUCCEEDED before accepting. Full
reasoning, the reason the conclusion nevertheless holds today, and the
`health.py:36-38` sibling with no `else`, are in the register row. Not a live
defect.

## F1 refuted, and the brief is what produced it

F1 said `:347`'s "Closing mcp_pool directly ensures its worker subprocesses
don't outlive the daemon" is a consequence claim that "cannot be verified from
the repo tree", because `MCPClientPool` lives in the installed package.

**MEASURED, in three reads:** `MCPClientPool.close_all()`
(`agent_core/workers/client_pool.py`) opens "Shutdown reaper. EVERY wait here
is bounded", disconnects every worker under `DEFAULT_OWNER_JOIN_TIMEOUT`
logging failures, and then runs a final pass — `for task, (worker, pid) in
list(self._orphans.items()): if not task.done(): self._kill_pid(worker, pid)`.
`_kill_pid` is `os.kill(pid, signal.SIGKILL)`, docstring "Spec section 7: on
timeout, HARD-KILL the recorded child pid", with a guard refusing non-int,
bool and `pid <= 1` because "`os.kill(0, SIGKILL)` signals the daemon's ENTIRE
process group". The claim at `:347` is **TRUE**, and the design exists
specifically to deliver it.

**The reviewer behaved correctly and my brief was wrong.** I had written that
`agent_core` is "an installed dependency you cannot usefully reach from the
repo tree" — false, it is readable at
`.venv/lib/python3.12/site-packages/agent_core/`. I wrote it to stop the
dispatch re-deriving five settled leads; it instead bled onto L16, which I had
NOT settled. The reviewer wrote out the exact grep that would have answered it
and declined to run it, by the brief it was given. **No finding, and the defect
was in the instrument.** Rule 37.

The honourable part of the RETURN: it marked L16 `CANNOT_TELL` rather than
guessing, and named the command. That is the behaviour rule 33 asked for,
working correctly against a false premise.

## The other ten

L1-L4 are one comment block (`:143-146`) plus the two counters (`:147-148`);
the reviewer judged the block as the brief invited and was right — two
counters exist, named as described. L7's claim is about code that no longer
exists ("Discovery used to force a `close_all()` afterwards"); CONSISTENT as a
description of why the present shape exists, and no attempt was made to verify
history, correctly. L9 likewise. L13, L15 and L16's mechanism are confirmed
against the `else` branch at `:379-382`.

## Protocol hazard found and fixed

The reviewer wrote its report to
`docs/audit/qwen/verified/context/report-task1-lifecycle.md`. `context/` is
wholly generated and `mkctx.py` begins with `shutil.rmtree(OUT)`, so the next
regeneration would have deleted it silently, and until then it was a foreign
untracked file inside the reviewer's own input directory. Moved to
`docs/audit/qwen/returns/t1-reviewer-report.md`; `context/` re-verified to hold
only `INDEX.md`, `seeds.md`, the per-finding files and `rules/`. Future briefs
name a write target or say the RETURN is the whole deliverable. Rule 37.

## Not claimed

Nothing about whether a wedged worker's SIGKILL actually reaps the child on
this host — `close_all`'s correctness as WRITTEN is what was measured, not its
behaviour under a live wedged worker. L7's historical claim was not checked
against git history by either side.
