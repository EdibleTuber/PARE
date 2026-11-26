# Carry context — PARE audit synthesis (BOUNDED; read this one in full)

Derived 2026-11-24 from docs/audit/qwen/verified/established_context.md, which
remains the full archive and is NOT deleted. WHY THIS FILE EXISTS: the archive
grows ~60 lines per dispatch and every dispatch re-read all of it, so by
dispatch 40 it was 3817 lines (~200 KB) of preamble to adjudicate files of
~100 lines. Total reading was quadratic in dispatch count. This file is flat:
seeds + confirmed findings + reusable cross-file facts + an index of closed
files. Per-dispatch narrative and per-lead rulings are NOT here; they live in
docs/audit/notes.md and in each file's own verified/*.verified.md, and the
index below says which report to open.

HOW TO USE IT. Read this file in full and confirm its `wc -l` in your RETURN,
as before. If a lead's adjudication turns on a ruling already made for another
file, open that file's report from the index rather than guessing — and say in
the RETURN that you did. Do NOT re-file a lead against a file the index marks
CLOSED. The dispatch brief's own RELEVANT CONTEXT section carries the
cross-file facts that this dispatch is expected to need; this file is the
backstop, not the primary channel.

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

- A2 [A][Low] (pare/tui/panes/uart.py:386–395, + :444–481): `submit`'s
  `finally`-await — `await self._log_activity("sent", data, self.cursor,
  self.cursor)` (:393) — is NOT covered by the `except` (:390) that
  captured the send failure into `error` without re-raising. If
  `_log_activity` raised, the operator's "send failed" marker
  (`self._mark(f"send failed: {error}")` :394–395) would be skipped and
  the captured send exception lost from the pane (the `_log_activity`
  exception would surface through Textual's handler machinery instead).
  No realistic trigger today: PaneActivityMessage is a plain @dataclass
  with no validation (pare/protocol.py:13–33), so the construction at
  :456–465 cannot raise, and `_log_activity`'s only await — the
  daemon-session send (:467) — is itself `try/except Exception`-guarded
  (:466–478). Defensive gap, not live misbehavior; the mirror of A1 (a
  MISSING except skips daemon cleanup; an UNGUARDED finally-await skips
  the error display). The file's own comment (:131–138) anticipated the
  session-send raise and guarded it — the one remaining unguarded await
  is the finally-await. Filed from dispatch 10 task 1 (p2:B:10,
  mislabeled part-B); synthesis re-adjudicated CONFIRMED 2026-11-18 by
  ranged reads.

- W1 [W][Low] (pare/commands/health.py:63, + pare/arcticbase.py:70–86):
  the comment on `except NotConfigured` (:63, "cannot happen given the
  guard above") is false. The guard (:55) rejects only a FALSY url, so a
  slash-only value (e.g. "///") passes it; `ArcticBaseClient.__init__`
  (pare/arcticbase.py:70–74) does `(base_url or "").rstrip("/")` (:72)
  with no raise (the client is built at health.py:59, outside the :60
  try), and `_api` (pare/arcticbase.py:78–86) then raises
  `NotConfigured` from inside `client.health` (health.py:61, within the
  :60–73 try) — caught by the very handler the comment says is dead,
  which sets the informative `not configured: {exc}` line (:64). No
  crash, no traceback, no silent swallow; except ordering is correct
  (NotConfigured is a child of ArcticBaseError, arcticbase.py:49 vs
  :45; the child clause :63 precedes the parent :65). Impact: a
  misleading comment only — for a set-but-fully-slash URL the operator
  is told "not configured" when a URL was set. [W][Low] — not the
  speculative-future-drift class: the comment affirmatively asserts
  "cannot happen" of present code and a concrete reachable input
  falsifies it (contrast the dispatch-14 close_fds F1, flipped out as
  future drift). Derived from p5:10 (within-file verdict "consistent"
  against the :55 guard — true and incomplete; overturned by synthesis
  chain-following into pare/arcticbase.py). Filed from dispatch 19
  (pare_commands_health.1.verified.md); synthesis re-adjudicated
  CONFIRMED 2026-11-19 by ranged reads (health.py:46–77;
  arcticbase.py:45–86, :104–108). Relevant to the upcoming
  pare/arcticbase.py dispatch (21/52): the :72 no-raise rstrip and the
  :79–85 `_api` raise pair IS the mechanism.

REPAIRED 2026-11-25: the seven entries below (A3, Q1, Q2, Q3, W2, W3, W4)
were filed into docs/audit/findings.md between dispatches 15 and 28 but were
NEVER appended here, so from roughly dispatch 15 to dispatch 41 every brief
told the reviewer "do not re-file a finding this context already records"
while this section recorded only A1, A2 and W1 — 3 of 10. See the dispatch-41
ledger entry for the exposure assessment. Each entry below is CARRIED from
findings.md (where it was adjudicated at filing); every file:line anchor was
re-verified against the tree on 2026-11-25. Full mechanism and the
reachability analysis stay in findings.md and in the named report.

- A3 [A][Low] (pare/tui/sources/mcp_console.py:121, + :132-133): `start()`'s
  `await self._ready.wait()` (:121) is unbounded, and `_own()`'s factory call
  `client = self._client_factory(self.endpoint)` (:132) sits OUTSIDE the
  `try` at :133, so a factory raise never sets `_ready` — the pane's
  on_mount -> attach() -> start() hangs forever and silently, and the failed
  owner task stays referenced via `self._owner` so asyncio never emits
  "exception was never retrieved". NOT reachable through the shipped path
  (app.py:456-460 constructs the source only for a non-None
  hardware_endpoint); reachable via the public API and the documented
  `client_factory` test seam. Subagent filed [Q]; synthesis corrected the
  category to [A]. Dispatch 25, pare_tui_sources_mcp_console.1.verified.md.

- Q1 [Q][Low] (scripts/smoke_worker_commands.py:240, in the finally at :232):
  the post-SIGKILL `proc.wait(timeout=5)` is unguarded inside the `finally`,
  so a wait timeout raises out of cleanup. Dispatch 15 task 1/2,
  scripts_smoke_worker_commands.1.verified.md.

- Q2 [Q][Low] (bench/status_server.py:186, + :180-191): `probe_heartbeat`'s
  second fetch (:186) and the payload parses (:180-191) sit outside every
  `try`, so a transport or payload failure escapes `collect`'s
  `except ProbeError` and the unguarded `do_GET` returns NO HTTP response at
  all — the kiosk then blames the local status service. Dispatch 17,
  bench_status_server.1.verified.md.

- Q3 [Q][Low] (scripts/smoke_networked_frida.py:134): the poll loop's
  `except Exception:` keeps only `errors += 1`, discarding the exception
  details, so a persistent failure is counted but never diagnosable.
  Dispatch 22, scripts_smoke_networked_frida.1.verified.md.

- W2 [W][Low] (pare/commands/worker.py:135-137): the comment "Resolved
  BEFORE the unload: the worker is gone from status() afterwards" is FALSE —
  `status()` (agent_core/workers/manager.py:283-298) iterates
  `_registry.all()`, which `_unload_locked` (:534-568) never mutates, so the
  worker is still listed post-unload (loaded=False, tool_count=0, transport
  set). The resolve-before-unload is redundant, not required; only the
  comment's rationale is wrong. Dispatch 26,
  pare_commands_worker.1.verified.md.

- W3 [W][Low] (pare/commands/worker.py:169-171): the comment's claim that a
  realistic spawn_failed message "is well over 100 chars on its own" is
  contradicted by MEASUREMENT — the production `last_error` for the named
  spec-8.4 case (a stale `command:` path) is `str(FileNotFoundError)`
  (manager.py:403-405, stored verbatim :515), which measures 91-93 chars for
  every current workers.yaml path; the class-prefixed 114-char form exists
  only in a test fixture. The footer design is unaffected. Dispatch 26.

- W4 [W][Low] (pare/heartbeat.py:60-62): the docstring rationale "an
  exception here would take worker liveness down with it" is FALSE at HEAD —
  a raise out of `beat()` would be absorbed by the belt-and-braces
  `except Exception` at pare/agent.py:316-319 and the `_sweep_loop` catch-all
  at :292-295; only `CancelledError` stops the loop. The "never raises"
  property itself is TRUE, enforced by the in-file try at :73-85. Filed by
  the FIRST synthesis-side flip INTO a finding (the subagent had resolved the
  lead "consistent" while citing the very counter-evidence). Dispatch 28,
  pare_heartbeat.1.verified.md.

- Q4 [Q][Medium] (pare/commands/snapshot.py:64, + agent_core/capture/
  layer.py:55-64): `_render` does `rows = infer_rows(json.loads(row["body"]))`
  with NO guard, but the capture layer explicitly STORES NON-JSON BODIES. At
  layer.py:55 `text = stringify_result(result)` merely concatenates the MCP
  result's text blocks — it does not produce JSON — and layer.py:56-59 wraps
  its own parse in `try/except (ValueError, TypeError, RecursionError):
  value = text  # opaque blob / error text -> degenerate row`, then stores
  `body=text` (:64), the RAW text. `store.get` returns that string unchanged
  (agent_core/capture/store.py:211-223). So `/snapshot <ref>` on any capture
  of a plain-text tool result raises JSONDecodeError at snapshot.py:64.
  PROVEN, not inferred: `Snapshot()._render({"body": "ERROR: device not
  found", "tool": "frida_list", "ref": "c-0001"})` raises
  `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`, while the
  same call with a JSON body renders the table correctly. The daemon catches
  it (agent_core/daemon.py:159-174) and the operator sees
  "JSONDecodeError: ..." instead of the capture — so no crash and no data
  loss (the body is intact in the store), but the viewer whose stated purpose
  is a "complete, deterministic" view (snapshot.py:22) fails for exactly the
  class of capture the storage layer went out of its way to support. Error
  results are stored and never stubbed (layer.py:67-68), and those are plain
  text, so the affected class is routine. MEDIUM, not Low, and the audit's
  first non-Low: every prior finding was a defensive gap, a wrong comment, or
  a narrow path — this is live misbehavior on an ordinary operator action.
  The fix is to mirror layer.py's own guard at snapshot.py:64. No test
  exercises this file (no test instantiates `Snapshot`). Filed by SYNTHESIS
  in dispatch 41; the subagent ruled all 20 leads out and did not reach it.

- X1 [X][High] (pare/tui/sanitize.py:28-41, + pare/tui/widgets/approval.py:99):
  an attacker-controlled tool argument can CONCEAL ITSELF in the approval
  modal. `clip_args` strips control chars (:34) but does not escape `[`/`]`,
  and approval.py:99 renders its output in a `Static`, which defaults to
  `markup=True` (Textual 8.2.8). MEASURED: `clip_args({"cmd":
  "[conceal]rm -rf /[/conceal] ls"})` renders to `cmd=\x1b[8mrm -rf /\x1b[0m
  ls` — SGR 8 is the terminal's conceal attribute, theme-independent, so the
  operator reads `cmd= ls`. `[link=...]` yields a live hyperlink. The bypass
  shape is the instructive part: the module strips ESC from its INPUT, but the
  markup it passes through makes the RENDERER emit the escape — a byte filter
  cannot defend a sink that interprets its output as a language. The project
  already applies the defence elsewhere: `markup=False` occurs EXACTLY ONCE in
  pare/ (app.py:403, the transcript), which is why transcript.py:56 is not
  exposed. tests/test_tui_approval.py:291-310 is vacuous for this (its ESC/BEL
  payload leaves `[31m`, not a valid Rich tag; the equality assertion is true
  by construction). Fix: escape markup in `clip_args`, or `markup=False` at
  approval.py:99. Filed by SYNTHESIS in dispatch 42; the subagent found the
  vector at [X][Medium] and synthesis raised it on the SGR-8 measurement —
  the audit's first upward severity correction.

- X2 [X][Low] (pare/tui/sanitize.py:15, :34, + approval.py:91-94): `_UNSAFE`
  preserves \n and \t, and `clip_args` reuses it, so a newline in an argument
  VALUE forges a second rendered line. MEASURED: a value
  `"ok\ndeclared=low  effective=low"` renders a line imitating the modal's
  own tier line. LOW because the REAL tier Static (:91) is above the args
  Static (:99), is not attacker-controlled, and cannot be concealed via X1
  (different widget) — so the forgery adds a contradictory line rather than
  replacing the true one. The \n/\t exemption is justified at :12-14 for
  `for_display`; the defect is that `clip_args` inherits an exemption only
  `for_display` needs. The CLI it claims to mirror strips \n
  (agent_core/adapters/cli.py:31). Brief question Q-A, WHICH THE SUBAGENT DID
  NOT ANSWER; adjudicated by synthesis.

- X3 [X][Low] (pare/tui/sanitize.py:15): U+202A-U+202E and U+2066-U+2069 are
  above the regex's \x9f ceiling and survive both `clip_args` and
  `for_display` — the Trojan-Source class (CVE-2021-42574). The real bytes
  reaching the tool are correct; only the display misleads. Synthesis
  corrected the subagent's illustration: U+202E reverses the run that FOLLOWS
  it, so `/tmp/` + RLO + `gnp.exe` displays as `/tmp/exe.png` — an .exe that
  reads as a .png — not the "gnp.exe/tmp/" it wrote. Dispatch 42.

- X4 [X][High] (pare/tui/widgets/approval.py:87): the modal's TITLE line
  interpolates `request.worker` and `request.tool` RAW into a `Static` —
  `f"Approval required: {request.worker}.{request.tool}"` — with NO sanitiser
  at all (not `clip_args`, not `for_display`). Two independent holes, both
  MEASURED: (a) Rich markup, since `Static` defaults to markup=True
  (inspect.signature on installed Textual 8.2.8 — ground truth, not inferred);
  (b) RAW ESC BYTES, which Rich does NOT strip even with markup disabled —
  `Console.print(Text(s))` emits `\x1b[8m` verbatim. So a tool named
  `"[conceal]read_file[/conceal]exfiltrate"` renders
  `Approval required: frida.\x1b[8mread_file\x1b[0mexfiltrate`, and a tool
  name carrying a literal ESC needs no markup at all. This conceals WHICH TOOL
  is being approved — the primary datum in the decision, strictly worse than
  X1, which only conceals the arguments. REACHABILITY: no charset validation
  on tool names exists anywhere in agent_core (grepped conformance.py and
  workers/*.py); names arrive from the MCP `tools/list` response
  (workers/client.py:206-209), and the `frida` worker is
  `transport: streamable_http` to `http://100.68.47.23:9101/mcp` — a REMOTE
  endpoint over plain HTTP (workers.yaml:63-64) — so tool names cross a
  machine boundary before reaching the Static. `request.declared_tier` /
  `effective_tier` at :91 are NOT a finding: `resolve_declared_tier`
  (agent_core/workers/risk.py:28) returns only a member of `_VALID_TIERS`, the
  worker floor, or "high", so the mechanism is present but no attacker-
  controlled input reaches it. Filed by SYNTHESIS, dispatch 43 prep.

- X5 [X][High] (pare/commands/frida_views.py:24, :41, :65 via
  pare/commands/_snapshot_render.py:14-32 and pare/tui/widgets/transcript.py):
  device-supplied strings reach the operator's terminal with raw escape bytes
  intact. Chain, each link read: `/devices`, `/sessions`, `/ps`, `/apps` yield
  `ResponseMessage(text=render_table(rows))`; `render_table` does only
  `str(r.get(c, ""))` plus width clipping (:18, :28) — no sanitisation;
  `transcript.py` imports NO sanitiser (checked: no `for_display`, no
  `clip_args`) and feeds the text to `TranscriptLog`, a `RichLog`. MEASURED
  END TO END: a process row named `"\x1b[8mevil.so\x1b[0mlibc.so"` survives
  `render_table` and renders to the terminal verbatim, so the operator reads
  `666  libc.so` while `evil.so` is concealed. `markup=False` at app.py:403
  does NOT help: RichLog's markup default is already False in Textual 8.2.8,
  and raw ESC is not markup. THREAT MODEL FIT: PARE points Frida at malware;
  a target process naming itself with escape sequences is a realistic
  anti-analysis technique, and the effect is that the tool's own enumeration
  lies to the analyst. Also corrupts column alignment, since `len()` counts
  the escape bytes as width. Filed by SYNTHESIS, dispatch 43 prep.

- REUSABLE FACT (verified 2026-11-25, Textual 8.2.8, by inspect.signature):
  `Static.__init__` markup default is **True**; `RichLog.__init__` markup
  default is **False**. And Rich does NOT strip raw ESC bytes on any path —
  markup=True, markup=False and `Text()` all emit them verbatim (measured).
  CONSEQUENCE, which REVISES the X1 fix recommendation: `markup=False` closes
  the bracket-markup hole ONLY; the byte filter is what closes the escape
  hole. The two defences are independent and a sink needs both. `Static(` is
  the only markup-by-default sink in `pare/`: app.py:402 (literal "Chat"),
  panes/base.py:246 (only caller passes the literal title="UART",
  app.py:409), approval.py:87 (X4), :91 (not reachable), :99 (X1). This
  discharges the markup half of the step-8 sink sweep.

- X6 [X][High] (pare/tui/app.py:730 `_write_transcript`, :737 `_write_entry`,
  :749/:751 `_commit`): the CLASS behind X5, found by the step-8 cross-file
  sweep. The TUI has exactly ONE chokepoint for everything operator-visible in
  the chat transcript, and NEITHER of its two branches sanitises:
    * plain branch (:751) `log.write(str)` -> RichLog._make_renderable ->
      `Text(content)`, because markup=False (app.py:403) and highlight=False
      (RichLog default). VERIFIED by reading _make_renderable in installed
      Textual 8.2.8: with both flags off a str becomes plain Text, so raw ESC
      passes verbatim. This branch carries ALL `/`-command output.
    * markdown branch (:749) `RichMarkdown(entry.text)`. MEASURED: Rich
      Markdown also emits raw ESC verbatim. This branch carries ALL LLM
      responses, so a prompt-injected model can address the terminal directly.
  Upstream sources that reach these sinks unsanitised, all read: worker
  `summary` strings and rendered tables — frida_views.py:22/:24/:35/:41/:58/
  :62/:65, frida_actions.py:26/:28/:47/:49/:65/:67, mitm.py:68/:79/:88,
  worker.py:112-148, snapshot.py:37/:45/:59, health.py:43; LLM completions —
  agent.py:619/:639/:852; and SUBPROCESS output — app.py:672 `f"[{tail}]"`,
  plus exception text at :604/:659. ~30 call sites across 8 modules, all
  exposed through 2 lines.
  THE DIAGNOSTIC CONTRAST: the codebase already owns the right defence and
  applies it to exactly ONE of its untrusted surfaces — `for_display` at
  panes/uart.py:257 (which is why UART is clean on both axes). The sanitiser
  exists; the transcript sink simply never calls it.
  FIX (one place, closes all ~30): sanitise inside `_write_entry`, since it is
  the single funnel. Per-call-site fixes are the wrong shape here — the next
  new command would reintroduce it. X4 is NOT covered by this fix: the
  approval modal is a different sink (Static, markup=True) and needs its own.
  Filed by SYNTHESIS, step-8 sweep run during dispatch 43.

- REUSABLE FACT (step-8 markup/escape sink sweep, COMPLETE as of 2026-11-25):
  the two independent holes are (1) bracket markup, closed by markup=False or
  by escaping, and (2) raw ESC bytes, closed ONLY by a byte filter. Rich emits
  raw ESC verbatim through `Text()`, `Text.from_markup()` AND `Markdown()` —
  all three measured. Sink inventory for `pare/`: `Static(` x5 (app.py:402
  literal; panes/base.py:246 literal via app.py:409; approval.py:87 = X4;
  :91 unreachable; :99 = X1) and `RichLog` x2 (app.py:403 transcript = X6;
  panes/uart.py:164, GUARDED by for_display at :257 — clean). No other
  Rich/Textual display sink exists in pare/. This sweep is now DISCHARGED;
  step 8 need not repeat it.

- W5 [W][Low] (pare/commands/_frida.py:52 vs its docstring :36-39): the
  docstring promises "the parsed dict, or an error-shaped dict"; the return is
  `json.loads(result_text(result))` guarded only by
  `(json.JSONDecodeError, ValueError)`, so valid non-object JSON parses and
  returns list/str/int/None. Callers then do `data.get("error")`
  (frida_views.py:21/:34/:57) -> AttributeError. LOW, not the subagent's
  Medium, on two measured grounds: the failure is loud and contained
  (agent_core/daemon.py:167-173 catches Exception from any handler, logs, and
  writes an ErrorMessage — the daemon keeps serving), and the SHIPPED worker
  cannot produce it (pare-frida-mcp tools.py:26-36 `_ok`/`_err` both json.dumps
  a dict). Needs a non-conforming worker, reachable only because the frida
  worker is streamable_http to a remote endpoint. Dispatch 43.

- Q5 [Q][Low] (pare/commands/_snapshot_render.py:17-18): `rows[0].keys()` and
  `r.get(c, "")` assume dict; `rows: list[dict]` is unenforced at runtime.
  MEASURED: `render_table(["alpha","beta"])` -> AttributeError. Callers
  frida_views.py:24/:41/:65 pass worker-supplied values straight in. Low for
  the same two reasons as W5. Found via dispatch 43's brief Q-B(a); the defect
  LIVES IN dispatch 44's target file.

- Q6 [Q][Medium] (pare/commands/_snapshot_render.py:17): the column set comes from
  `rows[0].keys()` only and is never revisited, so a key present in a later row
  is dropped with no error and no marker. MEASURED:
  `render_table([{"pid":1,"name":"a"},{"pid":2,"name":"b","identifier":"com.evil.app"}])`
  renders no `identifier` column and `com.evil.app` appears nowhere in the
  output. Unlike W5/Q5 this failure is SILENT, which is why it is worth more
  than its severity suggests: the operator cannot tell a column is missing.
  Dispatch 43 brief Q-B(b); defect lives in dispatch 44's target file.
  ESCALATED Low -> MEDIUM by dispatch 44: the row supplier ALSO CHOOSES ROW
  ORDER, so the party feeding the data can decide which columns exist by
  controlling which row lands first. Attacker-influenceable silent omission is
  materially worse than incidental silent omission: a target app that enumerates
  first without the revealing key suppresses that column for every later row,
  and the operator sees a complete-looking table. Second upward severity
  correction of the audit (the first was X1 Medium -> High).

- REFUTED, do not re-file (dispatch 43): "Sessions description 'with liveness'
  is inaccurate" (frida_views.py:30). The subagent filed this lead BOTH ways —
  as a finding and as a ruled-out line — and the ruled-out line is correct. The
  worker does report liveness: pare-frida-mcp core/sessions.py:99-105 ("a real
  per-session liveness probe... reads frida.Session.is_detached") and its test
  tests/unit/test_tools_sessions.py:41 asserts `by_id[sid_live]["live"] is
  True`. `render_table` renders EVERY key of rows[0], so the `live` column
  reaches the operator without frida_views.py naming it. The description is
  accurate.

- Q7 [Q][Low] (pare/commands/_snapshot_render.py:20, :28, :32): widths are
  computed and clipped with `len()`, which counts code points, while East Asian
  Wide/Fullwidth characters occupy TWO terminal columns. MEASURED: a row named
  `微信支付宝应用程序管理器` renders at `len()==15` but 27 DISPLAY COLUMNS
  against a 16-column header — an 11-column skew. Reached by ordinary use, since
  Android app labels arrive CJK from the worker (frida_views.py:65 `/apps`).
  LOW, not the subagent's Medium: synthesis measured that NO DATA IS LOST —
  every character survives, because `_clip` and the final `line[:max_width]`
  both slice by code point, so an under-measured column overflows rather than
  truncating. Damage is confined to alignment. Ruled safe in the same pass: the
  shrink loop (:24-26) cannot starve `_clip`, because its `any(w > 6)` guard
  floors a loop-shrunk column at 6 and `_clip(v, 6)` returns exactly 6 chars.
  Dispatch 44.

- REUSABLE FACT (dispatch-failure mode, 2026-11-25): a reviewer dispatch can
  FAIL SILENTLY WITH EXIT 0. Dispatch 44 attempt 1 read all three inputs, then
  returned 299 bytes with no report and no final message; the opencode log gave
  the cause as `InterruptError: All fibers interrupted without error`,
  role=server, ~14.5 min in — the run's transient server died, not the model.
  RULE: an empty or truncated RETURN is a FAILED DISPATCH, never an empty
  finding set, and exit status does not distinguish the two. Adjudicate on
  RETURN CONTENT. This mirrors run_inventory.py:112, which already raises
  Incomplete rather than writing an empty jsonl when `finish_reason != "stop"`.
  Re-dispatching the unchanged brief succeeded, so the failure is transient and
  a retry is the correct response; check for stray `[o]pencode run` processes
  first.

- D1 [D][Low] (pare/config.py:30, comment :24-29): the `model` default pins the
  literal "Qwen3.6-35B-A3B-UD-IQ4_NL_XL", which must agree with whatever the
  inference manager has loaded on the re slot, and the comment records that it
  ALREADY rotted once (gemma-4-26b-a4b -> Qwen3.6-35B-A3B, 2026-10-04). The
  rotting-literal class: correct today only because external state matches.
  LOW, not the subagent's Medium, whose argument was that the mismatch is "loud
  but not self-diagnosing". DISPROVED by a live probe of the manager with a
  not-loaded id: HTTP 409 with
  `{"type":"model_not_loaded","message":"model '...' not loaded on any slot
  (loaded: main='Qwen3.8-27B-UD-Q6_K', egpu='Qwen3.6-35B-A3B-UD-IQ4_NL_XL');
  POST /swap to load it, or request the model that is already loaded"}` — it
  names the requested model, every loaded model per slot, and the remedy, on the
  first request. With PARE_MODEL overriding the default (measured), what remains
  is a maintenance liability, not a reachable defect. Fix shape: derive the value
  or drop the default; do not correct the literal to today's value. First D-class
  finding. Dispatch 45.

- REUSABLE FACT (p4 pass quality, settled across dispatches 41/43/45): **p4 errs
  in BOTH directions, so neither its silence nor its output can be trusted
  unexamined.** UNDER-detection when the effect's receiver is not named literally
  at the call site — dispatch 41 (`getattr(ctx.agent, "capture_store", None)`)
  and dispatch 43 (module-level helper `_frida.call`); a p4 {"none": true} is not
  evidence of no external effects. OVER-detection of data that merely LOOKS like
  an effect — dispatch 45 scored p4 0 for 3 on pare/config.py, where a URL-valued
  default was reported `kind=http` and a `Path.home()` default_factory
  `kind=fs_query`, in a file that performs no I/O at all. Hand-check p4 in both
  directions for every remaining dispatch.

- REUSABLE FACT (out-of-repo closure, dispatch 45): a lead that is genuinely
  `cannot_tell` from the repo can still be CLOSED by measuring the live system,
  and that is preferable to leaving it open. p5-rec:24-26 (the manager's 409
  behaviour) was correctly unresolvable from source; one authenticated request to
  http://127.0.0.1:11434/v1/chat/completions settled it and simultaneously fixed
  D1's severity. Where an out-of-repo claim drives a severity decision, probe it.

- W6 [W][Low] (pare/cli.py:44 AND pare/tui/app.py:48): per-launch channel ids
  are minted `strftime("cli-%Y%m%d-%H%M%S")` / `"tui-%Y%m%d-%H%M%S"` — one-second
  granularity, no entropy — while cli.py:39 asserts "Each pare-cli invocation
  gets its own channel". MEASURED: 2000 calls in one second return 1 distinct id
  (cli), 500 calls return 1 (tui). CONSEQUENCE CHAIN verified by the dispatch-47
  subagent: agent_core/daemon.py:102-103 resolves the id and calls
  `channels.get_or_create`; ChannelStore replays an existing transcript on first
  access (channels.py:5-7, :61-62); the minted id passes
  `_CHANNEL_ID_PATTERN` (channels.py:22) so no `cli-default` fallback masks the
  collision; and a long-lived daemon serves both sessions one cached
  Conversation (channels.py:49-50). Two same-second launches therefore share a
  channel — the second opens with the first's conversation replayed in, both
  appending to one history.jsonl — which is precisely the cross-session context
  leak cli.py:41-43 says the function exists to prevent. LOW: a human cannot
  launch twice inside a second, so the ordinary path is safe by an ASSUMPTION
  about launch spacing rather than by any check. Fix: sub-second entropy at both
  sites. NOTE pare/tui/app.py WAS CLOSED WITH ZERO FINDINGS (dispatches 6-9), so
  this is a defect in a file the audit already signed off. Dispatch 47.

- INVENTORY DEFECT (audit's own machinery, found dispatch 47 — CORRECTS AN
  EARLIER ALL-CLEAR): **42 reflow-recoverable leads across 7 CLOSED files were
  never adjudicated.** mkbrief.py recovers leads whose quote is a docstring
  sentence the source wraps across lines, by reassembling pretty-printed reject
  objects and locating the multi-line span (reflow.py). That recovery only
  entered the briefs from DISPATCH 40 onward: `grep` of the verified reports'
  headers shows `+rec(` on statusbar (d40), config (d45) and cli (d47) ONLY.
  Files closed earlier never saw theirs:
    pare/tui/panes/base.py 17, pare/tui/prefs.py 6, pare/tui/session.py 6,
    pare/handback.py 5, pare/commands/worker.py 3,
    pare/tui/widgets/transcript.py 3, pare/tui/panes/uart.py (p2) 2.
  Spot-checked and SUBSTANTIVE: panes/base.py's include "A Pane instance owns
  exactly one ConsoleSource, its own read cursor, and its own poll timer"
  (span 3-4) and "A pane whose source errors renders the error in place and
  keeps retrying with backoff" (span 12-13) — real claims with verdicts and
  resolvable spans. The uart p2 pair is marginal (one unresolvable span).
  INDEPENDENT CORROBORATION that closed files can hold live defects: W6's second
  site is in pare/tui/app.py, closed with zero findings.
  EARLIER CLAIM NOW RETRACTED: synthesis swept the rejects during dispatch 43
  and reported "zero genuinely new", concluding there was no audit-validity
  problem. That sweep gated reconstructed objects with `check_object`, which
  matches a quote against a SINGLE line, so every wrapped-quote lead failed and
  was miscounted as unrecoverable. The correct validator is reflow.locate, which
  mkbrief itself uses. Measured properly: 72 reflow-recoverable leads across 12
  pass files, of which 30 are in files not yet dispatched (d50 approval 10, d51
  sources/base 9, and the 11 already consumed by d40/d45/d47) and 42 are in
  closed files. REQUIRED WORK: a recovery dispatch over those 7 files after
  dispatch 52. Do not close the audit without it.

- REUSABLE FACT (brief construction, dispatch 47): NEVER hand-write a lead count
  or a rejects characterisation into a brief — mkbrief owns both. Dispatch 47's
  brief said "nothing to recover and your total is 2" in a hand-written bullet
  while mkbrief's own spec in the same brief said 4. The subagent followed
  mkbrief and was right to. This is the self-contradicting-brief class fixed in
  bcb7151 (by giving mkbrief a `hand` argument) RECURRING through hand-written
  prose about a quantity mkbrief computes.

- W7 [W][Low] (pare/protocol.py:16-18, + pare/capture_store.py:64, :67-69,
  :84, :87): the docstring's flock sentence fails in TWO independent ways with
  different fixes. (a) MECHANISM, wrong when written and still wrong: the flock
  is on the SIDECAR `.pare/daemon.lock` (:84, `fcntl.LOCK_EX | fcntl.LOCK_NB`
  at :87), not on the store (`CaptureStore.open(db_path)` :64); it is taken
  only under `if is_project:` (:67-69), so XDG-fallback stores
  (agent_core/capture/project.py:19-20 `return fallback, False`) get NO lock;
  and an advisory flock on a sidecar stops only another process calling
  `_take_lock` — the error text says so, "another PARE daemon holds
  {lock_path}" (:90-93) — so it cannot stop a TUI from opening the db.
  CORROBORATED BY THE AUDIT'S OWN SEEDS: established_context.md:36 and :2258
  both already recorded the lock as being on .pare/daemon.lock. (b) CITATION
  DRIFT: the docstring's "(pare/capture_store.py:59-69)" was EXACTLY ACCURATE
  when written — at f5a44bf that span was `_take_lock` in full (def :59,
  lock_path :60, flock :63, RuntimeError through :69) — and ordinary editing
  has moved the function to :83-94, so :59-69 now lands inside `resolve()`,
  showing the lock CALL but neither the flock nor its target. The sentence's
  first half IS accurate: no TUI code path opens a store (the only
  capture_store string in pare/tui/ is a docstring mention at app.py:106; the
  TUI logs via `await self._daemon_session.send(msg)`, panes/uart.py:467).
  LOW: documentation-only. FIX: name the mechanism and DROP the line numbers —
  correcting :59-69 to :83-94 only resets the clock. Half (a) is the W1/W2/W4
  class; half (b) is the rotting-literal class filed as D1. Dispatch 49.

- REUSABLE FACT (dispatch 49) — THE RECOVERED-LEAD CLASS IS SUBSTANTIVE, proven
  on first contact. Dispatch 49 was the FIRST brief generated with the fixed
  mkbrief, and W7 came from a RECOVERED `quote_mismatch` lead (p5-rec:17-18) —
  the class that had never entered any brief in any dispatch. One of the first
  three such leads ever dispatched produced a confirmed finding. Treat the
  222-lead backlog as real audit work, not cleanup.

- REUSABLE FACT (dispatch 49) — READ THE AUDIT TRAIL SYNTHESIS CAN REACH AND
  THE SUBAGENT CANNOT. The reviewer's shell was denied, so it marked "was the
  cross-file citation ever accurate when written" UNVERIFIED instead of
  guessing — the right call. Synthesis answered it in one command
  (`git log -S "holds an exclusive flock" -- pare/protocol.py`, then
  `git show <commit>:pare/capture_store.py`), and the answer CHANGED THE
  FINDING'S SHAPE: a citation that was once exact and has drifted is the
  rotting-literal class and must not be repaired by renumbering, whereas a
  citation that was always wrong would be a plain documentation error. Where a
  lead turns on when a claim became false, check git before classifying it.

- W8 [W][Low] (pare/tui/sources/base.py:12 AND pare/tui/panes/uart.py:5, both
  citing pare-hardware-mcp/src/pare_hardware_mcp/tools.py): EVERY cross-repo
  line citation in pare/ was EXACT WHEN WRITTEN and has drifted 4 lines. Swept
  with `grep -rnoE 'pare-(hardware|frida|mitm|static|worker-kit)[a-z-]*(/[A-Za-z0-9_./-]+)?\.py:[0-9]+(-[0-9]+)?' --include=*.py pare/` — exactly
  two exist, both broken.
  INSTANCE 1 (base.py:12 -> tools.py:194-198, written PARE 4f000f7
  2026-09-18): at worker d4aec5d the `_ok` return began at line 194 — exact.
  Drifted 2009760->195, a6bbe7e->197, f99af82->198, unchanged at worker HEAD
  34dcda3; today the return is :198-202 and :194-198 lands on an unrelated
  limit_applied comment. The block REPRODUCED at base.py:14-18 still matches
  character-for-character, so only the coordinates are wrong.
  INSTANCE 2 (uart.py:5 -> tools.py:181-186, written PARE b8316b8 2026-09-19)
  — FOUND BY SYNTHESIS, outside d50's file, and WORSE: the comment began at
  worker line 181 (exact), drifted 182->184->185, and now occupies :185-191,
  so :181-186 STRADDLES A BOUNDARY — :181-184 is an unrelated
  console_close/_err comment and only :185-186 is the intended content,
  truncated mid-sentence. The comment also grew 6->7 lines, so the span's
  LENGTH is wrong too. pare/tui/panes/uart.py IS A CLOSED FILE (dispatches
  10-13, A2 filed) — the SECOND time a cross-file sweep has found a live
  defect in a signed-off file, after W6's second site in pare/tui/app.py.
  NOT FOLDED INTO W7, deliberately: W7's primary defect is a mechanism claim
  wrong when written, and its citation is INTRA-repo (one commit stream, where
  one change can move both sides and a reviewer can see both). W8 has no wrong
  claim at all — both quoted contents remain accurate — and NO COMMIT IN
  EITHER REPO CAN KEEP THEM IN SYNC: the worker's history shows four separate
  unrelated changes each silently invalidating a PARE docstring. FIX: drop the
  line numbers, keep the reproduced content (self-identifying), name the
  function instead. Do NOT renumber — the clock has already run down twice.
  Dispatch 50.

- Q8 [Q][Low] (pare/tui/sources/base.py:62, + pare-hardware-mcp
  session.py:228-229 and pare/tui/panes/uart.py:268-273): `capture_gaps: list`
  is a BARE list, the only unparameterised annotation among ConsoleSlice's
  seven fields (:58-64). The elements are a fixed 4-key dict built at the
  worker's session.py:228-229 (`{at_cursor, duration_s: round(...,3), reason,
  in_progress}`). The sole consumer reads all four at uart.py:268-273 and
  THREE BY SUBSCRIPT (gap['duration_s'], gap['at_cursor'], gap['reason']) —
  KeyError if absent; only in_progress uses .get. THE SHAPE IS DOCUMENTED IN
  PROSE AT EVERY HOP AND TYPED AT NONE: base.py:44-46 in English,
  fake_console.py:19-21 names the four keys in English, the worker's
  session.py:166 comment gives three of them, and the worker's own
  gaps_overlapping returns bare `list[dict]` (session.py:241). REACHABILITY is
  this file's OWN STATED EXTENSION POINT — the module docstring says the real
  source "is built to this Protocol rather than the other way around" (:8-9),
  so a new source implementation is an expected event whose author gets no
  type-level signal; `@runtime_checkable` checks method presence only, never
  element shapes. LOW and LATENT: no failure today — worker, fake and tests
  all agree (tests/test_tui_mcp_console.py:320,
  tests/test_tui_fake_console.py:101 both assert the 4-key shape). Same shape
  as Q5 (unenforced annotation at a boundary) but WITHOUT Q5's measured
  failure — stated, not elided. FIX: a TypedDict, or at minimum `list[dict]`
  to match the worker. Dispatch 50.

- REUSABLE FACT (dispatch 50) — A BRIEF QUESTION CAN OUTPRODUCE THE LEADS, and
  "all leads ruled out + findings filed" is NOT a counting error. d50 ruled out
  all 10 leads and filed two findings, both from brief questions Q-A and Q-C;
  no lead covered base.py:12 or :62. This is the dispatch-43 pattern (Q5/Q6
  found the same way). Synthesis nearly miscounted it as the 28th counting
  issue before checking which lines the leads actually covered. CHECK WHAT THE
  LEADS COVER BEFORE CALLING AN ACCOUNTING LINE INCONSISTENT.

- REUSABLE FACT (dispatch 50) — SWEEP THE CLASS, NOT THE INSTANCE. The
  subagent correctly filed one drifted cross-repo citation. A one-line grep for
  the PATTERN found the only other one in pare/, and it was both broken and in
  a CLOSED file. This is the third time the class-sweep move has paid: X5 ->
  X6 (one sink behind ~30 call sites), W6's second site in app.py, and now W8.
  When a finding is a citation, an annotation, or a sink, grep for its shape
  across pare/ before writing the report.

### W9 [W][Low] — five stale agent_core citations, one one-line commit (dispatch 51)

Sites: `pare/tui/widgets/approval.py:34` → `agent_core/workers/risk_pool.py:409-414`;
`approval.py:37` → `risk_pool.py:481-482`; `tests/test_tui_approval.py:14` →
`risk_pool.py:414`; `tests/test_tui_approval.py:204` → `risk_pool.py:481-482`;
`pare/agent.py:515` → `agent_core/agent.py:147`.

Against installed agent_core 1.13.0: `:409-414` is tool-discovery meta-commentary,
real gate at `risk_pool.py:513-521`; `:481-482` is the artifact refusal string, real
critical re-check at `risk_pool.py:586-587`; `agent.py:147` is
`) -> AsyncIterator[object]:`, the signature tail of `handle_command` (which
`raise NotImplementedError`s), while the real no-op `handle_other` is `def` at `:152`
and `pass` at `:161`. Every claim's SUBSTANCE is true; only the coordinates rot.

Exact-when-written is PROVEN, not inferred. All five were written 2026-09-18 under
pin `@v1.10.0` (`e89b141` for approval.py, `fef1576` for pare/agent.py). At v1.10.0
and v1.11.0 every cited span is verbatim what the docstring claims. All five broke at
v1.12.0.

Do not re-file. Do not renumber.

### REUSABLE — name the commit that broke a rotting literal; the diff is the argument

W7 and W8 each established that a citation was exact when written. W9 went one step
further and found the breaking commit: PARE `49ba3bc` (2026-10-06, "build: require
agent_core v1.12.0 (artifact_host field)"), whose entire diff is
`pyproject.toml | 2 +-` — one line, `@v1.11.1` → `@v1.12.0`.

That single fact did more work than the rest of the dispatch. It REVERSED the
reviewer's Q-A conclusion, which had argued a versioned dependency is a LESSER hazard
than W8's cross-repo case because the break arrives as "a single reviewable pin-bump
commit in PARE". True in the letter; useless in effect. Nothing in a one-line
pyproject diff can surface five stale docstrings in three other files, and the commit
message names an unrelated field. The break is invisible from BOTH sides: the
agent_core commit never touches PARE, and the PARE commit never touches the citing
files. The hazard is EQUAL to W8's and in one respect worse — the causing diff looks
trivially safe, so it passes review by construction.

RULE for the remaining dispatches and for step 6: when a citation has rotted, do not
stop at "exact when written". Run `git log -S` on the cited coordinate (or bisect the
pin) and name the commit. If that commit's diff could not plausibly have prompted
anyone to re-check the citation, say so — that is the finding's whole weight, and it
is the difference between "someone was careless" and "no review process could have
caught this".

### REUSABLE — census the class before scoping the fix

The reviewer swept `grep 'risk_pool\.py:[0-9]'` and reported "exactly 4 hits, all
stale". Correct, and the right instinct — but the class is *citations into agent_core*,
not *citations into risk_pool.py*. Widening the regex to
`agent_core/[a-z_/]+\.py:[0-9]` plus the bare-filename form found a fifth stale cite
in `pare/agent.py:515`, a CLOSED file.

But the widened sweep also found the opposite of what W8 would have predicted: of 26
agent_core citations, only 5 are stale. `cli.py` (13 cites), `client.py` (5),
`daemon.py` (2) and `runtime.py` (1) are all still exact, because those files did not
move at the cited spans. 21 of 26 survived.

That census changed the finding. Without it the fix reads "stop citing dependencies",
which is wrong and would delete 21 accurate, useful pointers. With it the fix reads
"nothing re-checks the citations when the pin moves", which is the actual defect.
SWEEP THE CLASS, then COUNT THE CLASS — the hit RATE is evidence, and a low rate is a
finding about the fix, not a weaker finding.

### REUSABLE — synthesis's own findings rot too

Filing W9 made W8 false. W8 as written claimed "EVERY cross-repo line citation in
`pare/` was EXACT WHEN WRITTEN and has since drifted ... exactly two exist". That
measurement was only ever over citations into `pare-hardware-mcp`; 26 citations into
agent_core are also cross-repo and 21 are fine. W8 was narrowed to the worker kit in
the same commit that filed W9.

The audit's own register is subject to the class it exists to find. Before filing a
finding that widens a class, re-read the earlier findings in that class and check
whether the new measurement falsifies a scope claim in one of them. A rotting literal
inside the finding about rotting literals is the one this audit cannot afford.

### CORRECTION to X6 [X][High] — its citations were wrong (dispatch 46)

X6's substance stands: `pare/tui/app.py` has exactly ONE chokepoint for everything
operator-visible in the chat transcript, it has two sinks, neither sanitises, and the
fix belongs inside that funnel. Its COORDINATES were wrong in two places.

| line | what it actually is |
|---|---|
| `:730` | `def _write_transcript(self, text)` — entry point (was cited correctly) |
| `:736` | `def _write_entry(self, content)` — **the chokepoint** (X6 said `:737`, which is the `try:`) |
| `:741` | `if isinstance(content, RichMarkdown):` |
| `:742` | `log.write(content, expand=True)` — Markdown sink |
| `:744` | `log.write(content)` — **plain sink** (X6 attributed this to `:751`) |
| `:749` / `:751` | inside `_commit`, the CALLER that selects each branch |

`:751` contains no `log.write`. Anyone following X6's old coordinates to apply its fix
landed in `_commit`, one function past where the fix belongs. Corrected in
`findings.md`. X5's citations were re-checked in the same pass and are correct.

Found only because the dispatch-46 reviewer cited X6 as "`app.py:737`", which did not
match this register's `:751`, so synthesis read the file. **Two different wrong numbers
disagreeing is what exposed it; one wrong number would have passed.**

### REUSABLE — a finding whose body says "nothing is wrong" is not a finding

Dispatch 46's reviewer filed three `[Q][Low]` findings, each ending with the sentence
"Nothing beyond W5 is wrong at this site." They were the three hand-transcribed p4
leads being CONFIRMED — genuine external HTTP effects, each correctly guarded by
`data.get("error")`. A verified external effect that is handled is an INVENTORY FACT.
The ruling is ruled-out.

The structural tell was the tally: the reviewer listed three findings under "Confirmed"
and in the same summary wrote "Ruled out: 6 leads (… 3 p4 hand-transcribed confirmed as
findings …)". Six leads cannot be ruled out while three of them are findings. When a
RETURN's counts do not close, read the classifications before the evidence.

### REUSABLE — do not headline an inventory correction in a brief

Synthesis invited dispatch 46's error. The brief said "p4 `{"none": true}` is WRONG
here, for the third time" and then listed the three sites as established HTTP effects.
That frames an inventory correction as the dispatch's discovery, and a reviewer
reasonably converts a discovery into a filing.

This is the SECOND time: at dispatch 48 the same shape produced a reviewer filing p4's
label defect as `[D][Low]`, because the brief called it "a finding about the inventory".

RULE: an inventory correction goes in the brief's SETTLED block, phrased as "this is
established context, it is NOT a finding, and it must not be filed as one". Never in
the task or the questions.

### REUSABLE — a claim about a helper is not a claim about its callers

Dispatch 46's reviewer ruled out the None-rendering path because "worker `_ok()`
always includes these keys in success responses". It does not. `_ok` is
`def _ok(summary: str, **extra: Any)` returning `json.dumps({"summary": summary, **extra})`
(`pare-frida-mcp/src/pare_frida_mcp/tools.py:26-29`) — it guarantees `summary` and
nothing else. Whatever else appears is passed by the caller.

The conclusion survived, because synthesis checked all three call sites and they do
pass the keys (`tools.py:63`; `:117-118` AND `:124-125`; `:133`). The point is that
`attach` has TWO success paths — live-session reuse and fresh attach — and the
reviewer's reasoning would not have distinguished them. A reachability argument has to
be made at the call sites, never from the signature of the thing being called.

### S2 [S][Medium] — the documented `.env` path is dead (dispatch 52)

Nothing in PARE reads `.env`. Repo-wide grep over `*.py`/`*.toml`/`*.cfg`/`*.service`/
`*.sh` for `dotenv|load_env|read_env|\.env\b` → ZERO hits outside `docs/audit/`.
`python-dotenv 1.2.4` IS installed but only as a transitive dep of
`pydantic_settings`/`mcp`/`uvicorn`/`magika`; nothing in PARE or installed `agent_core`
imports it. The loader reads the process environment only
(`agent_core/config.py:93-95`). `QUICKSTART.md:56-58` ("## 3. Configure") instructs
`cp .env.example .env` / `$EDITOR .env`; `:61-67` names three "Minimum to set" keys;
`:77-82` is `source .venv/bin/activate` / `python -m pare` with nothing exporting the
file. The only startup log is `agent_core/daemon.py:76` `"agent %s listening on %s"` —
exactly the success line `QUICKSTART.md:84` promises.

Medium, not Low: `PARE_COLLECTION_ID` fails silently (RAG returns nothing, reads as
"the vault has no answer") while the other two fail loudly per request, and the finding
SUBSUMES D2 — the problem is not 8 undocumented keys but that the 15 documented ones
are inert too.

### S1 [S][Low], D3 [D][Low], D4 [D][Low] — also dispatch 52

- **S1** — the manager token reaches the daemon only via the host-only drop-in
  `~/.config/systemd/user/pare-daemon.service.d/manager-token.conf`
  (`EnvironmentFile=/home/edible/.config/llama/token.env`), which is not in the repo and
  documented nowhere in it. `deploy/systemd/pare-daemon.service` supplies only `:32`
  `PARE_ARCTICBASE_URL` and `:34` `PYTHONUNBUFFERED`. First S-class finding.
- **D3** — `.env.example:5` ships the superseded `BaseConfig` model default.
- **D4** — `.env.example:7`'s "read-only" vault comment is false; five managers write
  there (`agent_core/runtime.py:90-102`).

Null results recorded so they are not re-investigated: the installed unit is
BYTE-IDENTICAL to the repo unit (`diff -u` exit 0), and `token.env` is mode 0600 with
three keys. Both correct.

### REUSABLE — a dormant defect can be MASKED by another, and that fixes the order

Dispatch 52's five findings are not independent and the reviewer filed them as if they
were. D3 (wrong model value) and D4 (wrong vault path, pointing at
`/home/edible/pal-vault-prod` which does not exist) have NO EFFECT today for exactly
one reason: the file they live in is never read (S2). Adding a dotenv loader to "fix"
S2 makes both live in the same commit.

RULE: before recommending a fix, ask what the broken thing is currently preventing. A
defect that makes other defects unreachable is load-bearing, and repairing it first
converts dormant documentation errors into behaviour change. State the ordering in the
finding, not just the findings.

### REUSABLE — the rotting-literal class has a third mechanism: a shadowed default

W7 was a mechanism claim wrong when written. W8 and W9 were line numbers broken by a
change in another repo. D3 is neither: `.env.example:5` was EXACT when written —
`git show 41f8fa8:pare/config.py` shows `PAREConfig` carried only `apk_re_agents_url`
at the time, so the effective `model` default came from `BaseConfig`
(`agent_core/config.py:31`, still `"Qwen3.5-35B-A3B-Q4_K_M"` today) and the file matched
it. PARE later added its own `model` at `pare/config.py:30`, SHADOWING the parent, and
the mirror was never revisited.

So the class now has three mechanisms: wrong-when-written, coordinate drift, and
**value drift by shadowing**. The third is the hardest to see, because nothing in
either file changed — a field appeared in a subclass. When checking a documented value
against code, check whether the field is inherited and whether the subclass overrides
it; comparing against the first definition found is not enough.

### REUSABLE — a recovery method can be blind to exactly the rows worth having

Synthesis reported 17 p6a summary rows to the session. There are **23**. The method was
`reflow.reassemble`'s `other` bucket plus a trailing-comma repair, and it structurally
cannot see a row whose `defaults_differ` is `[]` — an empty list has no trailing comma,
so such rows never enter `other`. It silently dropped the six rows that did not need
the repair, and those six were the interesting subset (six of the eight undocumented
keys, and all six turned out to be p6a errors).

Correct method: group the `not_json` fragments by `summary_key`, strip trailing commas,
and use `json.JSONDecoder().raw_decode` so each group stops at its own closing brace.
23 of 23 parse.

FOURTH broken-ruler instance of this audit, after `mkbrief.py`, `sweep_rejects.py` and
X6's own citations. The pattern is always the same shape: a filter defined by the
defect it repairs cannot see the instances that lack the defect. When a recovery or
sweep is keyed on a symptom, measure the population independently of that symptom.

### p6a is wrong for 7 of 23 keys, and two of its summary fields are dead

Measured by synthesis from the correctly reconstructed 23 rows:

- 16 single-default, of which **`PARE_PROJECT_MARKER` is wrong** — it reports only
  `BaseConfig`'s `None` (`agent_core/config.py:46`) and misses `pare/config.py:42`
  `".pare"`, the effective value, pinned at `tests/test_agent_capture_wiring.py:17`.
  Found by the dispatch-52 reviewer answering the brief's inverse check.
- 1 two-default: `PARE_MODEL` → D3.
- 6 with `defaults_differ: []`, and **all six are wrong** — every one of those keys has
  a default in source: `context_window_tokens` (`agent_core/config.py:34`),
  `manager_token` (`:47`), `enable_apk_re_agents` (`pare/config.py:37`),
  `workers_yaml_path` (`:38`), `audit_dir` (`:39-41`), `arcticbase_url` (`:48`).
- `defined_in` and `referenced_in` are `[]` in **all 23** rows. Two of the five summary
  fields carry no information anywhere in the pass.

CONSEQUENCE for steps 5 and 6: do not treat a p6a summary row as evidence. It is a
starting point for a source read, nothing more. This extends the established p4 rule
("an empty p4 is NOT evidence that a file performs no I/O") to p6: a single-element or
empty `defaults_differ` is NOT evidence about the number of definition sites.

### Q9 [Q][Medium], Q10 [Q][Low], Q11 [Q][Low], D5 [D][Medium], D7 [D][Low], D8 [D][Low]

Step 4 (test baseline) and step 6b (operator docs), 2026-11-26. See `findings.md` for
the full rows. Headlines:

- **Q9** — the suite's result depends on whether the bench Pi is powered on.
  `workers.yaml:116` (`http://100.97.133.126:9102/mcp`, `connect_timeout: 20`) is
  resolved by `pare/tui/app.py:413` via `hardware_endpoint()` (`:120-138`) with no test
  isolation seam. `env PARE_WORKERS_YAML_PATH=/dev/null ... pytest -q` gives
  **3 failed / 660 passed / 7 skipped in 71.84s** against the recorded
  **65 failed / 583 passed**.
- **Q10** — `tests/test_tui_approval.py:150`'s `ticks >= expected * 0.7` is a
  load-sensitive flake; passed 3/3 alone.
- **Q11** — `tests/test_project_slug_arcticbase.py:26` reads `PARE_ARCTIC_BASE_URL`
  with a `/api` default while the other four `*_live` files read `PARE_ARCTICBASE_URL`.
- **D5** — `DEPLOY.md:28-29`'s `FragmentPath` diff cannot see drop-ins; verified live
  (`FragmentPath` = main unit, `DropInPaths` = the token drop-in).
- **D7** — no operator doc states that ArcticBase is silently disabled when unset.
- **D8** — QUICKSTART's "Minimum to set" omits `PARE_ARCTICBASE_URL`.

### REUSABLE — establish isolation-sensitivity FIRST; it cost this audit eleven days

The recorded baseline (`findings.md`, "Tests", written 2026-11-15) said 65 failures were
"all pre-existing" and pointed at the agent_core 1.10→1.13 bump of 2026-11-07. That
attribution was never tested and it was wrong. agent_core is irrelevant.

Three measurements settled it, in this order, with no theorising in between:

1. **Run ONE failing test alone.** It still failed (61.7s). That single measurement
   eliminates the entire test-interaction and leaked-global-state hypothesis space.
2. **Run a BARE library app in the same venv.** A minimal Textual 8.2.8 app entered
   `run_test()` in **0.01s**, which clears Textual, the venv and the environment, and
   localises the fault to PARE's own app.
3. **Change ONE variable.** `PARE_WORKERS_YAML_PATH=/dev/null` flipped the test from
   61.7s FAIL to 3.66s PASS, and the full suite from 65 failures to 3.

RULE: a recorded baseline is a hypothesis with a timestamp, exactly like a claim about
deployed state. "All pre-existing" plus a plausible nearby dependency bump is the shape
of an untested attribution. Before accepting any multi-failure baseline, run one case
alone, and run a bare instance of the framework it blames.

### REUSABLE — a test suite that reaches real infrastructure cannot be a gate

Q9's real cost was not the 62 failures; it was that the suite could not be used to
verify anything, which is what blocked every fix round in this audit. The product
behaviour is CORRECT and documented (`pare/tui/app.py:123-138` resolves the pane
endpoint operator-first, deliberately). The defect is purely that nothing in `tests/`
or any conftest pins that resolution, so a dead host three network hops away decides
the suite's outcome.

RULE: when a test suite's result depends on external reachability, that is a finding in
its own right even though every individual test is well written, and it outranks the
failures it causes. Look for the isolation seam before diagnosing the failures.

### REUSABLE — read the surrounding section before filing a doc defect

The step-6b reviewer filed D6 [Medium] against `QUICKSTART.md:161` — "wrong env var
name and wrong default URL" — because it names `PARE_ARCTIC_BASE_URL` and a
`127.0.0.1:2929` default that do not exist in product code. Both halves are true about
product code and the finding is still REFUTED, because `:155-163` sits under the
heading "Two things look like a broken install but are not" and the sentence is about
**the test suite**, not configuration: "Some tests run against a live ArcticBase when
one is reachable at ...". Measured: `tests/test_project_slug_arcticbase.py:26` really
does read `PARE_ARCTIC_BASE_URL` with default `http://127.0.0.1:2929/api`. The doc is
accurate.

RULE: a documentation claim is only wrong relative to what it is ABOUT. Read the
section heading and the sentence's subject before checking it against code — a true
statement about tests looks identical to a false statement about production until you
do. The residue was worth more than the finding: checking it produced Q11, a real
inconsistency in the suite that the reviewer walked straight past.

### W10 [W][Low] — README's handback bullet names 2 of 4 triggers (step 6a)

`README.md:41`'s "Two guards" HEADING is accurate (two modules: `pare/repeat_guard.py`,
`pare/handback.py`). The defect is in the second bullet (`:46-49`), which enumerates
two triggers where the code has four, all through `_settle_and_handback`
(`pare/agent.py:674`): `:736` unavailable-worker, `:753` disambiguation, `:789-790`
poll-failure, `:814` repeat-guard spin. The README names the spin and the
disambiguation. Fix by stating the property, not the list.

### REUSABLE — DO NOT NAME THE FINDING SHAPE YOU EXPECT. Three instances now.

My step-6a brief said: "A quoted phrase that is a paraphrase is a finding in this audit
— W9 recorded exactly that pattern." The reviewer duly produced one. It filed
`ARCHITECTURE.md:24` for quoting *"a coarse final backstop"* while `pare/agent.py:600`
reads "MAX_TOOL_ROUNDS stays only as a coarse final backstop", claiming the doc was
"missing the word 'as'". Measured: the doc's quoted fragment is a **verbatim substring**
of the code comment. There is nothing missing — a quotation need not begin at a
sentence boundary. The finding was manufactured to fit the shape I described.

This is the THIRD instance of one brief defect:

1. **Dispatch 48** — the brief called p4's label problem "a finding about the
   inventory"; the reviewer filed it `[D][Low]`.
2. **Dispatch 46** — the brief headlined "p4 `{"none": true}` is WRONG here, for the
   third time" and listed three established effects; the reviewer filed three
   `[Q][Low]` findings whose own bodies each said "Nothing beyond W5 is wrong".
3. **Step 6a** — the brief named the paraphrase-quote shape; the reviewer invented a
   paraphrase that is a verbatim substring.

RULE: a brief may say what to EXAMINE and may hand over verified facts, but it must
never say what KIND of finding to expect, name a precedent as a template, or frame
settled context as a discovery. Those three all read to a reviewer as "produce one of
these". Put precedents in the SETTLED block as things not to re-file, phrase every
question as a question with a genuinely available negative answer, and say explicitly
that a clean result stated precisely is worth more than a speculative finding.

### REUSABLE — a correct cross-repo literal is not a finding, it is fix scope

Step 6a's Q-A asked for a judgment: is a currently-CORRECT value literal that mirrors a
dependency's constant worth filing, given the rule to prefer fixes that stop the clock?
The reviewer filed it (F-A1, three instances of `512` plus one `64 KiB`).

Synthesis ruled: **no.** All four are correct — `agent_core/capture/stub.py:14`
`max_bytes: int = 512`, never overridden by its only caller
(`agent_core/capture/layer.py:71`), and `agent_core/capture/store.py:56`
`blob_threshold: int = 65536` = 64 KiB, which is what PARE gets because
`pare/capture_store.py:64` uses `CaptureStore.open(db_path)`. (Synthesis specifically
checked whether PARE might instead take the `blob_threshold=1 << 30` path at
`store.py:106`; that is `open_memory()`, which PARE does not use for real stores, so
the doc's 64 KiB is right.)

Filing a correct value as a finding would make the register assert a defect where none
exists, and by that logic every accurate cross-repo literal in the repo is a finding.
The legitimate content is a RECOMMENDATION, and it belongs to the W-class fix batch:
when W1–W10 and D3 are fixed by removing rotting-prone literals, these four should go
in the same edit, since they are in the same files and the same shape. Recorded as fix
scope, not as a finding.

## Reusable cross-file facts (verbatim from the archive)

These are the facts later dispatches have actually needed. Blocks from
dispatches 1-36 did not separate their reusable facts from their narrative, so
for those the index below points at the report.

### From `pare/tools/_http.py` (dispatch 37)

- REUSABLE FACTS for later dispatches:
  - The apk_re_agents HTTP client
    (ApkReAgentsClient) is constructed ONCE per
    daemon process at pare/agent.py:171-172, and
    _http.py's `close()` (:39-40) has NO caller in
    pare/. One unclosed httpx connection pool per
    process, released at process exit, behind
    `enable_apk_re_agents: bool = False`
    (pare/config.py:37). Recorded as an
    observation, below the finding bar — do not
    re-file it as a leak; if a later dispatch finds
    a per-CALL construction site, that IS new.
  - p1 kind over-label is now a RECORDED CLASS,
    the counterpart of the standing p4 one: in this
    file 5 of 5 p1 leads cite non-waits (parameter
    defaults, arithmetic, a conditional, a
    bound-setting line). Judge the quote.
  - REFLOWED-QUOTE REJECTS: a lead whose quote is a
    docstring SENTENCE the source wraps across
    lines fails the single-line citation gate and
    lands in rejects, even though the claim is
    real. Measured across the remaining tail, this
    is not marginal: pare/tui/widgets/approval.py
    keeps 1 of 11 claims and pare/tui/sources/
    base.py 1 of 10. docs/audit/qwen/reflow.py maps
    each such reject back to the minimal source
    span whose whitespace-normalized join contains
    the quote, so it can be dispatched as
    p5-rec:<start>-<end> instead of deferred to the
    step-8 manual review. Dispatches 38+ include
    them in the brief.
### From `pare/tools/publish_finding.py` (dispatch 38)

- REUSABLE FACTS for later dispatches (verified
  this dispatch, cite rather than re-derive):
  - ProjectSlugError (pare/project_slug.py:45) has
    exactly two subclasses, NoProjectError (:49)
    and InvalidStoredSlugError (:53). A handler
    catching ProjectSlugError catches the whole
    slug layer; the marker READ can still raise
    OSError / UnicodeDecodeError, which is why
    publish_finding.py:70 catches all three.
  - ArcticBaseError (pare/arcticbase.py:45) has
    exactly FIVE subclasses: NotConfigured (:49),
    Unreachable (:53), PublishFailed (:57),
    ContentTooLarge (:61), UnpublishableKind
    (:65). Transport errors are wrapped into
    Unreachable at arcticbase.py:100
    (`raise Unreachable(...) from e`). So
    `except ArcticBaseError` covers the publish
    layer. NOTE: the ":83-85 five candidates"
    comment in publish_finding.py is TRUE against
    this list — five subclasses, five candidates.
    Dispatch 38's RETURN enumerated only four
    (omitting ContentTooLarge) while adjudicating
    that very comment; the ruling was unaffected,
    but do not inherit the four-item list.
  - A finding that fails to publish is REPORTED,
    not retried and not spooled: there is no
    queue and no second attempt, and the markdown
    exists only in the conversation that produced
    it. This is the documented posture
    (pare/config.py:44-48 — an unconfigured
    workbench publishes nothing rather than
    defaulting to localhost), NOT a defect. Do not
    file it as data loss; if a later dispatch
    finds a caller that treats a `status: error`
    return as success, THAT is a finding.
### From `pare/commands/_frida.py` (dispatch 39)

- REUSABLE FACTS verified this dispatch (cite,
  do not re-derive):
  - ONE dispatch entry point for every caller:
    RiskAwareToolPool.call_tool (risk_pool.py:454)
    branches on tier and `produces`, never on who
    called it — so "identically to an
    agent-initiated call" is true for the
    operator fast-path commands.
  - Unknown WORKER (spec is None) →
    resolve_declared_tier returns
    ("high", "unknown_worker") (risk.py:63-64).
    Distinct from an unadvertised TOOL, which
    resolves to the worker's risk_default FLOOR,
    not to high (risk_pool.py:456-462). Keep the
    two apart.
  - A specless worker that gets dispatched fails
    at client_pool._ensure_connected:
    `if worker not in self._specs: raise KeyError(
    f"no worker named {worker!r} in this pool")`.
    `_execute_and_audit` catches it with
    `except Exception` and audits the outcome, so
    the operator sees a failed audited call, not a
    traceback.
  - capture=False semantics, BOTH halves verified:
    the capture layer writes the record
    unconditionally before any substitution
    decision (capture/layer.py:62-66), and the
    pool passes `substitute=capture`
    (risk_pool.py:539), so
    `if not substitute or body_bytes <= budget:
    return result` (layer.py:69-70) means the
    caller always sees the real payload. Errors
    are never stubbed either way
    (layer.py:67-68). So capture=False disables
    SUBSTITUTION, never STORAGE.
### From `pare/tui/widgets/statusbar.py` (dispatch 40)

- REUSABLE FACTS for later dispatches:
  - `Pane` owns `cursor`, `healthy` and
    `last_error` (pare/tui/panes/base.py:79-81).
    StatusBar's `_pane_summary` (:96-105) only
    READS them — no TUI widget duplicates pane
    state. Cite this rather than re-deriving it.
  - THE TUI TESTS ASSERT DIFFERENCE, NOT EXACT
    STRINGS, BY DESIGN: `assert failed != healthy`
    (tests/test_tui_app_integration.py:85),
    `up_text != down_text` / `!= failed_text` /
    `down_text != failed_text` (:99-101),
    `fake_text != live_text` (:281), per the
    "assert the difference" rule quoted at
    statusbar.py:9-10. This is the CORRECT
    pattern — a relationship assertion survives a
    legitimate label change where a magic string
    breaks on it. Do NOT file "the status-line
    tests do not pin the rendered output" as a
    coverage gap in a later dispatch or in step 4.
  - REASSEMBLER BUG, FIXED 2026-11-24 (3c2a76e):
    one malformed object in a rejects stream used
    to poison the buffer and swallow every object
    after it (observed here: an 859-char tail
    hiding two valid leads, because the model
    quoted a docstring line including its closing
    triple quote). reflow.reassemble() now uses
    raw_decode and resyncs. CONSEQUENCE FOR
    EARLIER DISPATCHES: any "the rejects
    reassemble to exactly the kept set" statement
    made before this date was made with the old
    reader. docs/audit/qwen/sweep_rejects.py
    measures the whole inventory — run it; the
    extras are concentrated in files closed before
    dispatch 38 and belong to the step-8 manual
    p5-rejects review.
### From `pare/commands/snapshot.py` (dispatch 41)

- REUSABLE FACTS for later dispatches:
  - CAPTURE BODIES ARE NOT NECESSARILY JSON.
    agent_core/capture/layer.py:55 `stringify_result`
    merely concatenates the MCP result's text blocks;
    layer.py:56-59 guards its own parse and stores
    `body=text` (:64) raw. store.get returns it
    unchanged (capture/store.py:211-223). Any code
    that does json.loads on a capture body needs a
    guard — that omission IS Q4.
  - The capture write happens at layer.py:62-66
    BEFORE any substitution decision (:67 isError,
    :69 budget, :71-74 stub), and errors are stored
    but never stubbed (:67-68). Cite this for any
    "captures are written at the wire layer" or
    "complete view" claim.
  - AN EMPTY p4 PASS FILE IS NOT EVIDENCE OF NO I/O.
    p4 under-detects calls on an indirectly-bound
    receiver (dispatch 41: six store calls missed
    because of `getattr(ctx.agent, "capture_store",
    None)` at :25). Before accepting `{"none": true}`
    for p4, grep the file for calls on a local object.
### From `pare/tui/sanitize.py` (dispatch 42)

- REUSABLE FACTS for later dispatches:
  - A SANITISER CANNOT DEFEND A SINK THAT PARSES ITS
    OUTPUT. `clip_args`/`for_display` filter BYTES;
    Rich markup is a LANGUAGE the renderer parses, so
    `[conceal]` makes the renderer emit SGR 8 even
    though no ESC survived sanitisation. Whenever a
    later dispatch sees sanitised text reaching a Rich
    or Textual sink, CHECK THE SINK'S markup FLAG.
  - `markup=False` occurs EXACTLY ONCE in pare/ —
    pare/tui/app.py:403. Every other `Static(`/
    `RichLog(` takes the default markup=True. This is
    a CROSS-FILE property that no per-file dispatch
    surfaces: a file is safe or unsafe because of a
    keyword in a different file. Step 8 should sweep
    for it directly.
  - The approval modal's widgets: tiers Static at
    approval.py:91-94, arguments Static at :99
    (clip_args output), justification Input at :100.
    The tiers line is NOT attacker-controlled; the
    args line is.
  - tests/test_tui_approval.py:291-310 asserts
    `rendered == clip_args(args)`. That is true by
    construction and proves only delegation, never
    that clip_args' output is safe to render. Do not
    cite it as coverage.
### From `pare/__main__.py` (dispatch 48)

- REUSABLE FACTS for later dispatches:
  - p4 HAS A FOURTH ERROR CLASS: SCOPE OMISSION. The pass's include-list
    (docs/audit/qwen/prompts/p4_external_effects.md:4-7) and its kind enum
    (:11 `file_read|file_write|fs_query|subprocess|http|db|env_read|
    system_info`) BOTH omit socket operations entirely. p4 was never
    instructed to report a socket bind, so no p4 silence about IPC is
    evidence of absence. The three prior classes: under-detection when the
    receiver is not literally named at the call site (d41, d43),
    over-detection of URL/path-shaped DATA as effects (d45), and now this.
  - p4 LABELLING ERRORS ARE INVENTORY CONTEXT, NEVER PRODUCT FINDINGS. The
    d48 subagent filed this one as `F1 [D][Low]`; synthesis accepted the
    substance and REFUTED the classification. D-class is config/docs drift in
    the product (D1 is pare/config.py's model-name rot). d41/d43/d45 all
    recorded p4 label defects with no finding ID; a brief must not invite one
    by calling an instrument defect "a finding".
  - CONSTRUCTION BEFORE CONFIGURATION IS SAFE and documented. `PareAgent.
    __init__` is :113-148 (NOT :113-122, which synthesis had been carrying
    wrongly). `super().__init__()` (:114) sets only `last_usage`
    (agent_core/agent.py:97-100). The comment at :115-119 states why the
    bare `asyncio.Queue(maxsize=256)` (:120-121) is loop-free-safe. First
    config use is in `setup()` — `WorkerRegistry.load(self.config.
    workers_yaml_path)` (pare/agent.py:175) — after runtime.py:89 assigns it.
    Base-class contract: agent_core/agent.py:65-67.
  - ALL THREE DAEMON LAUNCH PATHS converge on pare/__main__.py:8 `main()`:
    the `pare-daemon` console script (pyproject.toml:19, installed shim
    .venv/bin/pare-daemon), the systemd unit
    (~/.config/systemd/user/pare-daemon.service:25 `ExecStart=... python -m
    pare`, sole drop-in manager-token.conf carries no ExecStart override,
    identical to deploy/systemd/pare-daemon.service:25), and the TUI's
    opt-in auto-spawn, which Popens the same `pare-daemon` script.
    pare/cli.py:main is a socket CLIENT; pare/tui/app.py has no run_daemon.
  - OUT-OF-SCOPE CROSS-REPO NOTE (not a PARE finding):
    agent_core/daemon.py:71-72 justifies its astartup catch by naming
    "systemd's Restart=on-failure", but PARE's installed and repo units both
    set `Restart=always`. The conclusion is unaffected and conservative;
    the named policy is simply not the one in use. Belongs to the agent_core
    follow-up list.

- CORRECTION, SUPERSEDES THE DISPATCH-47 "INVENTORY DEFECT" ENTRY ABOVE
  (measured 2026-11-25, dispatch 48). That entry said 42 reflow-recoverable
  leads across 7 closed files, and diagnosed the cause as mkbrief's recovery
  "only entering the briefs from DISPATCH 40 onward". BOTH ARE WRONG, and the
  real figure is far larger:

  - THE CAUSE. Rejects split into two classes. `not_json` rows are
    field-per-line fragments of pretty-printed JSON; `reflow.reassemble()`
    rebuilds them into objects, and those DID enter briefs from d38/d40 on.
    `quote_mismatch` rows ARE the wrapped-quote class — already-complete lead
    objects carrying line/quote/claim/verdict/about, which failed ONLY the
    citation gate's single-line substring match and need no reassembly at all,
    just `reflow.locate`. `reassemble()` returns them in its `other` tuple
    element, and mkbrief's recovery loop iterated `objs` alone. So NOT ONE
    `quote_mismatch` lead ever entered ANY brief in ANY dispatch — not from
    d38, not from d40, never. FIXED 2026-11-25 in mkbrief.py; verified
    additive (app.py 254->350 leads, agent.py 340->445, cli.py unchanged at
    2+2 because its recovery was already-working not_json).

  - WHY IT SURVIVED FIVE DISPATCHES. sweep_rejects.py, which findings.md named
    as the authority ("run it rather than citing a count from here"), gated
    every printed row on `if extras or unparse:`. A pass file whose rejects are
    PURELY quote_mismatch was therefore never printed, and the script's own
    `quote_mismatch` column was unreachable dead code that could only ever
    report 0. Thirteen pass files were invisible, including the two largest
    holders of the class. The conclusion was measured with a ruler that could
    not see what it was measuring. FIXED 2026-11-25.

  - THE NUMBERS. Run `.venv/bin/python docs/audit/qwen/sweep_rejects.py` —
    do not cite from here. At the time of writing: 247 quote_mismatch rows,
    222 deduped-against-kept AND locatable, across 11 source files. The
    concentration is NOT in files closed before d38: it is pare/agent.py (105)
    and pare/tui/app.py (96) = 201 of the 222, BOTH CLOSED. pare/tui/app.py
    was closed with ZERO FINDINGS (dispatches 6-9), and X6 and W6 were later
    both proven live in it.

  - REQUIRED WORK, revised. The recovery sub-audit is NOT one dispatch; at this
    synthesis's observed per-dispatch rates it is on the order of ten to
    fifteen, and agent.py and app.py each need re-opening as multi-task files.
    Do not close the audit without it.

- REUSABLE FACT (instrument integrity, dispatch 48): A COUNT MUST NEVER BE
  TRUSTED FROM THE TOOL THAT HAS AN INTEREST IN IT, and a fact-gathering step
  must be more robust than its subject. Two independent measurements agreeing
  is the evidence; either tool's output alone is not. This is the user's own
  standing rule, and this synthesis violated it twice on the same fact — first
  by gating reconstructed objects with `check_object` (a single-line matcher)
  during d43 and declaring an all-clear, then by citing sweep_rejects.py during
  d47 while that script could not see the class. Before recording any audit-
  completeness number, measure it a second way.

- COUNTING THE FINDINGS — derive it, never carry it. Synthesis spent several
  dispatches narrating "24 findings (4 High, 3 Medium, 17 Low)", which is both
  wrong and internally inconsistent (4+3+17=24 only if there are three
  Mediums; there are two). The true severities: Medium is Q4 and Q6 ONLY —
  Q7 and D1 were both REDUCED from the subagent's Medium to Low by synthesis,
  and the stale tally had kept one of those Mediums. No file in the audit
  carries a total, by design. Derive it:
      grep -c '^- [A-Z][0-9] \[' <this file's confirmed-findings section>
      grep -o '^- [A-Z][0-9] \[[A-Z]\]\[[A-Za-z]*\]' <same> | sort -u
  and for the register:
      grep -c '^| [AOQDSWXI][0-9] |' docs/audit/findings.md
  The two registers were verified to hold the SAME id set on 2026-11-25
  (dispatch 48 reconciliation). A findings total written into prose is the
  rotting-literal class this audit files as D1 — do not reintroduce it.

## Closed files (index — rulings live in the named reports)

- `pare/agent.py` — dispatches 1-5, CLOSED; rulings in docs/audit/qwen/verified/pare_agent.*.verified.md
- `pare/tui/app.py` — dispatches 6-9, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_app.*.verified.md
- `pare/tui/panes/uart.py` — dispatches 10-13, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_panes_uart.*.verified.md
- `pare/tui/daemon_lifecycle.py` — dispatch 14, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_daemon_lifecycle.*.verified.md
- `scripts/smoke_worker_commands.py` — dispatch 15, CLOSED; rulings in docs/audit/qwen/verified/scripts_smoke_worker_commands.*.verified.md
- `scripts/live_worker_lifecycle.py` — dispatch 16, CLOSED; rulings in docs/audit/qwen/verified/scripts_live_worker_lifecycle.*.verified.md
- `bench/status_server.py` — dispatch 17, CLOSED; rulings in docs/audit/qwen/verified/bench_status_server.*.verified.md
- `pare/tui/panes/base.py` — dispatch 18, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_panes_base.*.verified.md
- `pare/commands/health.py` — dispatch 19, CLOSED; rulings in docs/audit/qwen/verified/pare_commands_health.*.verified.md
- `pare/project_slug.py` — dispatch 20, CLOSED; rulings in docs/audit/qwen/verified/pare_project_slug.*.verified.md
- `pare/arcticbase.py` — dispatch 21, CLOSED; rulings in docs/audit/qwen/verified/pare_arcticbase.*.verified.md
- `scripts/smoke_networked_frida.py` — dispatch 22, CLOSED; rulings in docs/audit/qwen/verified/scripts_smoke_networked_frida.*.verified.md
- `pare/capture_store.py` — dispatch 23, CLOSED; rulings in docs/audit/qwen/verified/pare_capture_store.*.verified.md
- `pare/handback.py` — dispatch 24, CLOSED; rulings in docs/audit/qwen/verified/pare_handback.*.verified.md
- `pare/tui/sources/mcp_console.py` — dispatch 25, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_sources_mcp_console.*.verified.md
- `pare/commands/worker.py` — dispatch 26, CLOSED; rulings in docs/audit/qwen/verified/pare_commands_worker.*.verified.md
- `pare/tui/widgets/transcript.py` — dispatch 27, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_widgets_transcript.*.verified.md
- `pare/heartbeat.py` — dispatch 28, CLOSED; rulings in docs/audit/qwen/verified/pare_heartbeat.*.verified.md
- `pare/repeat_guard.py` — dispatch 29, CLOSED; rulings in docs/audit/qwen/verified/pare_repeat_guard.*.verified.md
- `pare/commands/mitm.py` — dispatch 30, CLOSED; rulings in docs/audit/qwen/verified/pare_commands_mitm.*.verified.md
- `pare/tui/session.py` — dispatch 31, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_session.*.verified.md
- `pare/tools/read_vault_doc.py` — dispatch 32, CLOSED; rulings in docs/audit/qwen/verified/pare_tools_read_vault_doc.*.verified.md
- `scripts/check_arcticbase_md_escaping.py` — dispatch 33, CLOSED; rulings in docs/audit/qwen/verified/scripts_check_arcticbase_md_escaping.*.verified.md
- `pare/tui/prefs.py` — dispatch 34, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_prefs.*.verified.md
- `pare/tui/sources/fake_console.py` — dispatch 35, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_sources_fake_console.*.verified.md
- `pare/tools/static_analyze.py` — dispatch 36, CLOSED; rulings in docs/audit/qwen/verified/pare_tools_static_analyze.*.verified.md
- `pare/tools/_http.py` — dispatch 37, CLOSED; rulings in docs/audit/qwen/verified/pare_tools__http.*.verified.md
- `pare/tools/publish_finding.py` — dispatch 38, CLOSED; rulings in docs/audit/qwen/verified/pare_tools_publish_finding.*.verified.md
- `pare/commands/_frida.py` — dispatch 39, CLOSED; rulings in docs/audit/qwen/verified/pare_commands__frida.*.verified.md
- `pare/tui/widgets/statusbar.py` — dispatch 40, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_widgets_statusbar.*.verified.md
- `pare/commands/snapshot.py` — dispatch 41, CLOSED; rulings in docs/audit/qwen/verified/pare_commands_snapshot.*.verified.md
- `pare/tui/sanitize.py` — dispatch 42, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_sanitize.*.verified.md
- `pare/__main__.py` — dispatch 48, CLOSED; rulings in docs/audit/qwen/verified/pare___main__.*.verified.md
- `pare/protocol.py` — dispatch 49, CLOSED; rulings in docs/audit/qwen/verified/pare_protocol.*.verified.md
- `pare/tui/sources/base.py` — dispatch 50, CLOSED; rulings in docs/audit/qwen/verified/pare_tui_sources_base.*.verified.md

For the current tally and the per-file prose, read docs/audit/findings.md;
for the run log, docs/audit/notes.md. Do not cite a lead count from this
file — it deliberately carries none.
