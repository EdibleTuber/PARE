# Verified: pare_commands_frida_views p5(8) + p4-hand(3) (task 1/1)

Synthesis re-adjudicated every subagent claim against the repo. Its RETURN
proposed 7 findings; 3 survive (all at reduced severity), 1 is REFUTED, and 3
were not findings at all. See `## Notes` for the subagent's errors.

## F1 [W][Low] `_frida.call` does not enforce the dict contract its docstring promises

`pare/commands/_frida.py:36-39` documents the return as "the parsed dict, or an
error-shaped dict". The actual return at :52 is
`return json.loads(result_text(result))`, guarded only by
`except (json.JSONDecodeError, ValueError)` (:53). Valid JSON that is not an
object parses successfully, so the function can return `list`, `str`, `int` or
`None`. MEASURED: `json.loads("[1,2]")` -> list, `json.loads("null")` -> None,
both with `.get` absent. Every caller then does `data.get("error")` —
frida_views.py:21, :34, :57 — which raises `AttributeError`.
SEVERITY IS LOW, NOT MEDIUM (the subagent's rating), on two measured grounds:
(1) the failure is LOUD AND CONTAINED — `agent_core/daemon.py:167-173` catches
`Exception` from any handler, logs it, and writes an `ErrorMessage` to the
client, so the daemon keeps serving and the operator sees the error text; it
does not kill the turn-loop or the connection. (2) The SHIPPED worker cannot
trigger it: `pare-frida-mcp/src/pare_frida_mcp/tools.py:26-36` builds every
reply with `_ok`/`_err`, both of which `json.dumps` a dict. Reaching it needs a
non-conforming or compromised worker — which is not far-fetched, since the
`frida` worker is `transport: streamable_http` to a remote endpoint over plain
HTTP (workers.yaml:63-64), but it is not the shipped path.
Leads: brief Q-A.

## F2 [Q][Low] `render_table` has no runtime guard for non-dict rows

`pare/commands/_snapshot_render.py:17` does `cols = list(rows[0].keys())` and
:18 does `r.get(c, "")`; both assume `dict`. The `rows: list[dict]` hint (:14)
is not enforced at runtime. MEASURED: `render_table(["alpha","beta"])` raises
`AttributeError: 'str' object has no attribute 'keys'`. frida_views.py:24, :41
and :65 pass worker-supplied values straight in. Low for the same two reasons
as F1 — loud and contained at daemon.py:167-173, and unreachable through the
shipped worker. NOTE: this defect lives in `_snapshot_render.py`, which is
dispatch 44's target, not in this dispatch's file; it is recorded here because
brief Q-B asked for it and synthesis proved it.
Leads: brief Q-B(a).

## F3 [Q][Low] `render_table` silently drops keys absent from the first row

`_snapshot_render.py:17` takes the column set from `rows[0].keys()` ONLY and
never revisits it. MEASURED: `render_table([{"pid":1,"name":"a"},
{"pid":2,"name":"b","identifier":"com.evil.app"}])` renders no `identifier`
column and the string `com.evil.app` appears nowhere in the output. Unlike F1
and F2 this failure is SILENT — no error, no marker, and the operator cannot
tell a column is missing. Also in `_snapshot_render.py` (dispatch 44's target).
Leads: brief Q-B(b).

## Ruled out

p5:17, :45, :46, :47, :48, :71, :79 — description/docstring matches the call
  the line actually makes; verified individually.
p5:30 — "with liveness" is ACCURATE, see Notes (the subagent filed this lead
  both ways).
p4-hand:20, :33, :56 — correctly identified as real external effects (http, to
  the frida worker at http://100.68.47.23:9101/mcp via `_frida.call` ->
  `ctx.agent.tool_pool.call_tool`, _frida.py:48). Confirming that a line
  performs the effect p4 should have inventoried is a CORRECT ADJUDICATION, not
  a defect: there is no finding here beyond F1's failure-handling gap, which the
  brief's dedup rule assigns to one finding, not three.

## Notes

p5 verdicts seen: consistent=6 contradicted=0 cannot_tell=2 — this MATCHES the
raw pass file exactly (verified: 6 consistent, 2 cannot_tell_from_this_file
over 8 leads). No counting discrepancy in the tally this dispatch.

Lead accounting: 11 = 8 p5 + 3 p4-hand. The subagent's totals reconcile.

Q-A: answered. See F1.
Q-B: answered. See F2 (a) and F3 (b).
Q-C: ANSWERED BUT WRONG. The subagent filed F4 "[W][Low] Sessions description
  'with liveness' is inaccurate" (frida_views.py:30) while SIMULTANEOUSLY
  ruling the same lead out with "p5:30 — description matches code; liveness is
  worker property". Its ruled-out line is the correct one. REFUTED by reading
  the worker: `pare-frida-mcp/src/pare_frida_mcp/core/sessions.py:99-105` —
  "Snapshot of live sessions with a real per-session liveness probe. Liveness
  reads frida.Session.is_detached" — and its own test
  `tests/unit/test_tools_sessions.py:41` asserts `by_id[sid_live]["live"] is
  True`. Because `render_table` renders EVERY key of `rows[0]`, the `live`
  column reaches the operator without frida_views.py naming it. The description
  is accurate. The subagent's error was to require that THIS file name the
  field — the p5 within-file boundary artifact the brief warned about, applied
  to a `description=` string rather than a docstring.

SUBAGENT ERRORS (3), none self-corrected:
1. SELF-CONTRADICTION: p5:30 appears in BOTH the confirmed list (F4) and the
   ruled-out list, with opposite conclusions. 25th counting/consistency issue
   and a NEW SUB-CLASS — previous issues were miscounts, not a lead adjudicated
   two ways in one report.
2. FINDING INFLATION: F5/F6/F7 are three [S][Medium] findings for the same
   adjudicated fact (the three `_frida.call` sites perform an external effect),
   against the brief's explicit "dedup: same line in multiple passes = one
   finding", and they are not defects in any case. It also mis-used class S,
   which findings.md reserves for startup/deploy/host.
3. SEVERITY INFLATION: F1 and F2 at Medium without checking where the exception
   lands or whether the shipped worker can produce the input. Both are Low.

CARRY: p4's {"none": true} was confirmed a real UNDER-DETECTION here — the
second instance of the dispatch-41 class, with a module-level helper
(`_frida.call`) rather than a `getattr` receiver as the hiding mechanism.
