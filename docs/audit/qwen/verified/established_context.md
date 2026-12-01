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

### REUSABLE — the reviewer's context window is 131072 tokens; budget it

MEASURED, not inferred. The local servers report `n_ctx: 131072` on
`/slots`. Step 7b's prompt reached **79059 tokens** — 60% of the window spent
before the reviewer wrote a word — and it hung: the server showed
`is_processing: false` with `n_prompt_tokens_processed: 0`, the client held no
socket at all, GPU 1 sat at 0% with the model resident, and the dispatch
produced ZERO bytes in an hour before synthesis stopped it. Dispatch 46 hung
the same way for 6h32m. Two hangs, one cause shape.

The driver was the context protocol, not the brief. Every dispatch was told to
read `carry_context.md` IN FULL and confirm its `wc -l`, and that file grows
with every dispatch closed: 1048 -> 1213 -> 1285 -> 1343 -> 1355 lines, 84 KB
/ ~23k tokens. The audit's own accumulated output had become the largest input
to each dispatch, and it grows monotonically — so the protocol was guaranteed
to fail eventually, and did.

**The fix: context is written finding by finding.** `docs/audit/qwen/mkctx.py`
generates `verified/context/<ID>.md`, one self-contained file per finding (39
of them), plus `rules/` for the reusable method facts and `seeds.md` for the
environment facts. `INDEX.md` is one line per finding — 95 lines — and is the
only file read in full. A brief names the handful of findings its surface can
collide with; the reviewer opens those and nothing else.

Measured effect on a 7b-shaped prompt: **~25.2k tokens -> ~8.6k** (INDEX +
seeds + the 7 relevant findings + the brief). Both generators are derived from
`findings.md` and `established_context.md`, so there is no second hand-kept
copy to drift.

RULES, in order of how much they cost to learn:

1. **Never put `carry_context.md` in a dispatch prompt.** Its generated header
   now says so. It stays as synthesis's own flat reference.
2. **Name the findings a brief fences off; do not hand over the whole
   register.** "Do not re-file X1-X6" plus `context/X1.md`...`context/X6.md`
   is a few hundred tokens. "Read carry_context.md" is 23k.
3. **Zero bytes written is the hang signature.** `opencode run` streams, so a
   live dispatch grows its return file continuously. 0 bytes at 10+ minutes
   means dead, and the confirmations are: 0.0% CPU in `ep_poll`, no socket to
   the server, and the server's own `/slots` showing a queued prompt with
   `n_prompt_tokens_processed: 0`. Check `/slots` — it is the half of the
   evidence that lives outside the client.
4. **Scope a dispatch to one surface.** 7b asked for two unrelated surfaces
   (the UART write path AND the mitm risk tiers), seven files across four
   repos, and five questions. The context protocol made the prompt large; the
   brief's own breadth made it larger. Split by surface.

Note honestly what this does NOT establish: 79059 < 131072, so the prompt did
not overflow the window, and the hang's precise mechanism is unproven. Context
pressure is the aggravating factor that both hangs share, not a demonstrated
cause. The fix is right regardless — it buys back 16k tokens per dispatch and
removes an input that grows without bound — but do not record it as a solved
root cause.

### X7 [X][High] — the unquoted retrieval line (step 7a)

`pare/agent.py:907` splices a worker-controlled `path` into a shell command the
documented workflow asks the operator to paste. Full chain in `findings.md`; every link
re-verified against the repo by synthesis, because the step-7a reviewer had no shell
(its access was denied) and everything it reported was source-derived.

The vector is `path` ALONE. `host` is daemon-substituted from `spec.artifact_host`
(docstring, `pare/agent.py:874`), which `tests/test_publish_artifact_descriptor.py:45-46`
records as deliberate. `path` is the worker's claim and passes validation.

### REUSABLE — security prose that stresses the subtler hazard can displace the obvious one

This is the mechanism behind X7 and it is the most transferable thing step 7a produced.

Two documents explain the artifact retrieval hazard carefully and at length:

- `agent_core/workers/artifacts.py:176-187` — "Building an argv list and calling
  shlex.quote are NOT sufficient on their own -- they protect the operator's LOCAL
  shell only", then prescribes an SFTP-mode transfer, because under legacy `scp -O`
  the REMOTE shell re-parses the path.
- `docs/superpowers/specs/2026-09-12-artifact-wiring-design.md:221-226` — the same
  argument, same conclusion.

Both are CORRECT. The implementation then adopted the prescribed remedy — default-mode
`scp`, no `-O`, so the remote half genuinely is handled — and applied no quoting at
all. "Quoting protects the local shell only" states that quoting is INSUFFICIENT.
Neither document ever says it is still NECESSARY. The emphasis on the subtler hazard
displaced the obvious one, and the result is local command injection in the shipped
line.

RULE: when documentation argues that a well-known mitigation is insufficient, check
whether the code dropped it entirely. The more carefully a document explains why the
obvious defence is not enough, the likelier an implementer reads it as "not needed".
Look for the pattern wherever a security comment says "X is not sufficient" without
also saying "do X anyway" — and when writing such a comment, say both.

### REUSABLE — a pin built from a benign fixture cannot see the fix it is pinning

`tests/test_publish_artifact_descriptor.py:68` pins
`EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."` against the
path `/mnt/bench-store/dump.bin` (`:49`). `shlex.quote` is the IDENTITY function on
that string. So the pin passes against the defective code AND against the corrected
code, and no test in `tests/` builds the line from a metacharacter path.

This is the "assertion made vacuous by test setup" shape the project's own rules warn
about, in its most deceptive form: the test is not weak-looking, it pins an exact
string, and it covers the right function. The fixture is what makes it blind.

RULE: for any test pinning the output of a quoting, escaping or sanitising step, check
that the fixture actually EXERCISES the transformation. If the transformation is the
identity on the fixture, the pin tests the concatenation and nothing else. It belongs
with the broken-ruler instances (`mkbrief.py`, `sweep_rejects.py`, X6's citations, the
p6a summary-row recovery) — a check that cannot see the class it exists to protect.

### X6's fix scope is larger than X6 says

Recorded as `X6-SCOPE` in `findings.md`. X6's fix site is the TUI chokepoint
(`pare/tui/app.py:744`), but `pare/commands/snapshot.py` and
`pare/commands/_snapshot_render.py` call NO sanitiser at all (measured: grep for
`sanitize|for_display|_UNSAFE` across both returns nothing). Fixing X6 as filed leaves
the CLI `/snapshot` table raw. X5 names four commands; `/snapshot` is a fifth surface
neither covers.

RULE for step 8: when a finding declares itself "the class", re-measure the class
before scoping its fix. X6 said "exactly ONE chokepoint" and meant it about the TUI;
read as a statement about PARE it is wrong, and the fix would have been scoped to it.

### W11 [W][Low], W12 [W][Low] — step 7b-i, both found while re-adjudicating a CLEAN result

W11: `workers.yaml:128` cites `risk_pool.py:386` for the gate, which is at `:513`;
`:205` cites `:387`, a blank line, alongside `:454` and `:463` which are accurate. The
fifth broken-ruler instance — W9's census was scoped to `pare/` and `tests/`, so a YAML
file could not appear in it.

W12: the hardware design spec's B6 says `console_send` is "pinned as
`hardware_console_send`"; no such pin exists in `workers.yaml`. Behaviourally inert,
because the floor is a ratchet.

### REUSABLE — read one line PAST the gate; the carve-out sits next to the check

Step 7b-i returned a clean result and was right about it. It traced the model's path to
`hardware_console_send` and stopped at `risk_pool.py:513`
(`if effective in ("high", "critical")`), concluding "the model cannot bypass this
gate".

The very next line is `:514`:
`if effective != "critical" and self.is_session_approved(worker, tool)`. A **high** tool
can be session-approved; a critical one cannot. So one approval covers every later call
— and the design spec's own B6 goes further than synthesis first did:
`record_session_approval` keys on `(worker, tool, generation)` and nothing else, so
"every subsequent `console_send` runs unprompted **with any payload**, not the one the
operator saw", and the model may `console_close` (low) / `console_open` (medium) a
DIFFERENT by-id device and send to that target under the first approval.

RULE: a gate's condition and its exemptions are adjacent in the source. When a review
reports "gated at line N", read N+1 through N+10 before accepting it. The exemption is
almost never in another function — and this one was one line down.

### REUSABLE — a documented accepted risk is not a finding, even a severe one

Synthesis found the session-approval consequence above and nearly filed it X-class. It
is NOT a finding. `specs/2026-09-12-pare-hardware-mcp-design.md:124-145` (B6) decides
the tier deliberately — "The tier encodes **persistence**, not direction"; `critical`
"would mean a typed justification per keystroke, and the realistic outcome of that is
the operator abandoning the tool for `picocom`" — and then states the accepted risk in
more detail than synthesis had derived, under the heading "The accepted risk is larger
than an earlier draft stated".

RULE: before filing a design-shaped security finding, grep the specs for the component
and read the section that decides the tier or the boundary. A spec that names the risk,
quantifies it and accepts it converts a finding into a ruled-out ruling. The residue is
usually a DOCUMENTATION defect nearby — here, B6's claim of a pin that does not exist
(W12) — which is what to file instead.

### REUSABLE — my own filters keep hiding the class they are meant to measure

Third instance in one session, after `mkbrief.py`, `sweep_rejects.py`, X6's citations
and the p6a recovery:

1. The strict row regex `^\| ([AOQDSWXI])(\d+) \|` counted 38 findings against 39,
   because `D2`'s ID cell read `| D2 (FINALIZED by dispatch 52) |`.
2. `pgrep -f 'opencode run --agent'` matched the harness's own `bash -c` wrapper,
   whose command line contains the script's text — so `dispatch.sh`'s serial guard
   refused on behalf of the launcher asking it.
3. `grep -rn 'risk_pool\.py:[0-9]' | grep -vE '\.py:'`, meant to isolate non-Python
   citations, returned ZERO — because the citation itself contains `.py:`, so the
   filter stripped every line including the YAML ones it existed to find.

RULE: a filter defined by the thing it excludes must be tested against a case it is
supposed to KEEP, not only against the output looking plausible. All three printed a
clean, believable number. Two were caught only because another measurement disagreed.

## Step 7c-iii — the audit log (2026-11-26)

Reviewer `reviewer-egpu`, 328-line RETURN, exit 0, **390s**, read-receipt
`INDEX.md wc -l = 111` CORRECT. **Four findings returned; four filed — but not the
same four.** One confirmed as written (F4→W16), one confirmed with its census
extended across both repos (F2→W17), one re-filed with measurements that
contradicted its own numbers (F3→S5), and one that was the *symptom* of something
larger, which synthesis followed to **X8 [Medium]** — the biggest single result of
the 7c group.

**THE RULING THAT MATTERS MOST: a stub value is a thread, not a finding.** The
reviewer filed `session_guid="pending"` as a [Medium] audit defect — "audit trails
cannot be grouped by session." True, and that framing stops one level too early.
The field's own docstring (`agent_core/workers/types.py:376-378`) says it carries
"The daemon-session boundary GUID … (§4.10.1)". Reading §4.10.1
(`specs/2026-05-12-pare-v1-design.md:253-268`) shows it is not an audit feature at
all: it is the prompt-injection boundary — every worker tool result wrapped in
`<untrusted-content id="{guid}">`, with four system-prompt rules. So `"pending"` is
not a missing audit value; **it is the one visible trace in shipped code that a
specified security control was never wired in.** Generalised: when a field holds a
placeholder, read what the field was FOR before filing the placeholder. The
placeholder is rarely the defect.

**The X8 census, so it is not re-derived.** `agent_core/boundary.py` exports
`generate_guid` (`:19-21`), `SANITIZATION_SYSTEM_PROMPT` (`:24-32`) and
`wrap_untrusted` (`:35-42`); its docstring `:13-14` calls itself "the canonical
location for the primitive." **PAL uses all three** —
`/mnt/secondary/PAL/pal/summarizer.py:12` imports them, `:65` wraps, `:68` installs
the prompt. **PARE imports none**: `grep -rn boundary --include=*.py pare/ scripts/
bench/` returns only unrelated prose uses of the word. `pare/prompts/system.md` is
183 lines and contains none of `untrusted`, `injection`, `as data`, `never as
instruct`, `boundary`, `guid`. Worker results enter context at
`pare/agent.py:787` and `:818` via `conv.add_tool_result`, unwrapped.
`agent_core/utils/sanitizer.py` (whose `:93` strips the guid so injected text
cannot forge the closing tag) is also unused by PARE. Exactly three `session_guid`
lines exist in installed agent_core — the declaration and two hardcoded
`"pending"` writes (`risk_pool.py:384`, `:720`) — and none in `pare/` or `tests/`.

**RULE 19 WAS APPLIED TO X8 AND DOES NOT COVER IT — the distinction is worth
keeping.** The design spec's §1 does state a calibration: "Malware analysis is
**not** a target use case for v1; the defenses are calibrated for 'the LLM might
misinterpret messy decompiled output' rather than 'an attacker is actively trying
to exfiltrate via prompt injection.'" That is a real, reasoned threat-model
decision and almost certainly why nobody noticed. **But a risk the spec declines
to defend is not the same object as a control the spec specifies.** §4.10.1 is a
deliverable, listed at `:250` as defence 4 of 4, whose primitive was then built and
adopted by the sibling consumer. Specified-and-not-built is a gap; accepted-and-
documented is a ruling. Filed Medium, not High, with the reasoning written into the
row so it can be disputed: the corpus is store-reviewed apps, the consequence is a
steerable model rather than a direct deception primitive, and a steered model
reaching a high/critical tool still lands on an operator prompt
(`risk_pool.py:513`) where the available deception is already filed as X1/X4.

**SECOND DISPATCH RUNNING IN WHICH A SHELL-LESS REVIEWER PREDICTED A FILE MODE,
and this time the brief had explicitly forbidden it.** 7c-i's brief asked for a
measurement and got a prediction; `rules/22` and PROTOCOL.md were updated to stop
that. This brief said, in bold, "Do not predict such a value… say that measuring it
belongs to synthesis," and Q2's format line repeated it. The reviewer complied in
Q2 — correctly naming the umask as the decider and marking it a machine
measurement — **and then predicted anyway in F3's body**, "typically umask 0o022,
yielding 0o755 … and 0o644". Measured: umask is `0o2`, the modes are `0775` and
`0664`. The instruction held in the section that asked for it and leaked in the
findings section. **Ruling: a prohibition placed in the questions does not bind the
findings block — restate it there, or expect the guess to reappear where the model
is arguing rather than reporting.**

And the direction of the error matters more than the value: F3 concluded
"accessible to any user on the system," naming only READ. The measured `0664`/`0775`
is **group-writable** — on the tamper-evidence trail, which is the half that
actually matters and the half a predicted `0644` cannot show. A wrong measurement
does not merely weaken a finding; it can hide the finding's real severity.

**Verified and ruled out, not filed:**
- `AuditLog`'s "append-only JSONL with daily rotation" (`audit.py:20`) — accurate;
  rotation is a new file per UTC day (`_today_utc`, `:14-16`), not truncation.
- The `args` field receiving a verbatim `copy.deepcopy(arguments)`
  (`risk_pool.py:456`, re-taken `:501`) — correct behaviour for an audit log; the
  defect is the docstring claiming redaction (W17), not the copying.
- `QUICKSTART.md:124-125` — the one accurate operator-facing statement of the audit
  path and `PARE_AUDIT_DIR`. Cited in W16 as the correct wording that already
  exists.
- No test pins any of it: `tests/test_register_tools.py:36` only redirects
  `cfg.audit_dir`; `tests/test_frida_wire_tier_e2e.py:55,74` mocks `AuditLog` so
  disk is never touched. Confirmed by reading both.

**Facts for later steps.** `pare/config.py:39-41` defaults `audit_dir` to
`~/.local/share/pare/audit`, overridable by `PARE_AUDIT_DIR`. MEASURED:
`~/.local/share/pare/` contains exactly one entry, `audit/` — no `projects/`
directory exists. Exactly one `AuditLog` per daemon (`pare/agent.py:210` inside the
single `PareAgent` from `pare/__main__.py:9`); the only other constructions are
`scripts/smoke_networked_frida.py:61` and `scripts/live_worker_lifecycle.py:71`,
both one-offs into tmp dirs. `AuditEntry` has 16 fields; `recipe_id` and
`parent_call_id` are declared and never set by any caller.

**X8 is not on this step's surface and that is recorded deliberately.** 7c-iii was
scoped to the audit log, and the brief said so. X8 belongs to the X walk and is
filed there, with "FOUND ADJACENT TO THE SURFACE" in its body — the third time this
audit's best result came from following a thread off the surface it was scoped to
(W11/W12 from 7b-i, the `html: False` verification from 7c-ii, X8 here). Scoping a
brief tightly is what makes the thread visible; it is not a reason to drop it.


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

pare/agent.py (dispatch 3, task 3/5 — 68 leads: p5:47-114, citing source
lines 179–392; report docs/audit/qwen/verified/pare_agent.3.verified.md,
persisted by synthesis after spot-checks): 0 findings, all 68 ruled out.

- p5:47–114 verdicts (measured mechanically over the input lines):
  consistent=47, cannot_tell=21, contradicted=0. The consistent claims
  cover setup() sentinel/attribute comments (:182–193), register_tools
  (:220–321), the own-sweep-loop design comments (:252–296),
  _sweep_and_beat (:298–320), _active_slug (:323–326), ashutdown
  (:339–376), system_prompt fallback (:391–392).
- PARE runs its OWN sweep loop instead of agent_core's liveness: the
  `create_task(self._sweep_loop())` is at :266–267 (in astartup);
  `WorkerManager.start_liveness` is NEVER called in pare/agent.py (its only
  occurrence is the explanatory comment at :252). `_sweep_loop` :274–296
  sweeps FIRST then sleeps; the beat rides a COMPLETED sweep —
  `_sweep_and_beat` (:298–320) skips the beat when the sweep raises
  ("a heartbeat that survives a wedged poller is a false all-clear").
- agent_core's `_liveness_loop` (manager.py:266–277) IS
  `sleep -> probe_all -> log and continue` with no hook — the :256 comment
  claim is true but an agent_core internal (cannot_tell from this file).
  `probe_all` (manager.py:239–247) stores only non-None probe results;
  `_probes` (manager.py:184–192) returns false for stdio workers, so
  "probe_all does nothing for a stdio fleet" is true.
- `Heartbeat.beat` (pare/heartbeat.py:56–88) wraps the whole workbench
  write in `try/except Exception` → records `last_error` and `return False`;
  it never raises (the :317 comment claim is true; different file).
- `_attach_registries` (agent_core/runtime.py:32, called at :119) — the
  :183 requires-check ordering claim is an agent_core internal.
- The subagent's RETURN verdict count (48/0/20) was off by one vs the
  mechanically measured 47/0/21 — measured counts are canonical (standing
  count rule).
- Synthesis spot-checks (6 leads, own ranged reads, all rulings hold):
  p5:50, p5:67, p5:84, p5:91, p5:63, p5:88.

pare/agent.py (dispatch 4, task 4/5 — 68 leads: p5:115-182, citing source
lines 394–718; report docs/audit/qwen/verified/pare_agent.4.verified.md,
persisted by synthesis after spot-checks): 0 findings, all 68 ruled out.

- p5:115–182 verdicts (measured mechanically over the input lines):
  consistent=64, cannot_tell=4, contradicted=0. The consistent claims
  cover system_prompt join (:394–400), _drain_pane_activity_queue
  (:403–436), the pane-activity worker/persist comments (:439–510),
  handle_other's bounded-queue/DROP semantics (:542–555), handle_command
  (:557–564), handle_chat setup comments (:595–608), the operator-handback
  checkpoint triggers 1–3 (:642–658), _settle/_settle_and_handback
  (:664–693), and the unloaded-worker gate (:705–720). The 4
  cannot_tell: p5:135/136 (tests/test_snapshot_command.py + other
  CaptureRecord producers), p5:154/166 (prompts/system.md text).
- The handle_chat round loop's three handback triggers (code-verified):
  Trigger 1 (spin) — `tc.name not in POLL_TOOLS and
  guard.tripped(tc.name, tc.arguments)` at :809 → settle +
  spin_question handback + return; Trigger 2 (commit-time
  disambiguation, COMMIT_TOOLS dig-in); Trigger 3 (unloaded worker) —
  `tc.name not in self.tool_executor` at :719 → `worker_of()` prefix
  match (:720) → unavailable_reason; UNAVAILABLE_HANDBACK_AFTER = 2
  hits. Presence in the executor IS the provenance gate: a registered
  tool is dispatchable, so only an ABSENT name can belong to an
  unloaded worker; without the gate the prefix would false-attribute
  the declarative `static_analyze` to a worker named `static`.
- The pane-activity drop counters are split by design:
  `pane_activity_drops` (record never reached the writer — queue full
  at :551, or still queued after the drain window at :432) vs
  `pane_activity_write_failures` (writer/store raised, :480). Queue is
  bounded at construction (:120–121, maxsize=_PANE_ACTIVITY_QUEUE_MAXSIZE).
- The subagent's RETURN verdict count (64/0/4) matched the mechanically
  measured counts — no miscount this time (standing count rule).
- Synthesis spot-checks (7 leads, own ranged reads, all rulings hold):
  p5:115, p5:117, p5:138, p5:142, p5:156, p5:164, p5:176 (+ group
  177–182).

pare/agent.py (dispatch 5, task 5/5 — 68 leads: p5:183-250, citing source
lines 725–917; report docs/audit/qwen/verified/pare_agent.5.verified.md,
persisted by synthesis after spot-checks): 0 findings, all 68 ruled out.
**FILE NOW FULLY ADJUDICATED — 340 leads across tasks 1–5; A1 is its only
finding.**

- p5:183–250 verdicts (measured mechanically over the input lines):
  consistent=63, cannot_tell=5, contradicted=0. The consistent claims
  cover the unloaded-worker handback return (:729–745), the
  CancelledError settle-then-raise (:761–773), raw-result-before-wrapper
  (:774–782), the consecutive poll-failure reset (:797–800), the
  artifact-descriptor publish call (:820–825), the round-failure
  collection/flush (:827–845), and all of _publish_artifact_descriptor
  (:864–919): the consume-once clear (`ctx.artifact_descriptor = None`
  :899, before any publishing work), the feature gate (:884), the
  no-descriptor and no-slug returns (:894, :904–905), and the
  reported-never-raised tail (`except (ArcticBaseError, OSError)` :914 →
  `return f"{type(exc).__name__}: {exc}"` :918). The 5 cannot_tell:
  p5:183–186 (agent_core's unavailable_reason wording), p5:249 (external
  spec §10).
- Cross-file confirmations (synthesis spot-checks, own ranged reads, all
  rulings hold): RiskAwareToolPool's `_execute_and_audit`
  (agent_core/workers/risk_pool.py:602) sets `ctx.artifact_descriptor =
  desc` (risk_pool.py:688) after a validated artifact tool result — the
  :867–868 docstring landing claim is true; agent_core never clears or
  publishes the field (its only two occurrences repo-venv-wide are the
  declaration at agent_core/agent.py:49 and that assignment) — so the
  :899 consume-once clear is indeed "the gate that makes a descriptor
  exactly one workbench object"; the :884 `arcticbase_url` feature gate
  is the SAME condition as PublishFinding's registration gate — `if
  self.config.arcticbase_url:` → `extra.append(PublishFinding)`
  (agent.py:231/:235) — so p5:236–238's cross-file comparison is TRUE
  (resolves the subagent's cannot-verify-from-this-file flag).
- The round-failure flush ordering is code-verified: publish failures are
  appended to `round_failures` inside the tool-result loop (:832) and
  flushed only after the loop closes (:843–845) — an assistant message
  never splits a round's tool_calls from their results (the same pairing
  contract _settle guards; a split shape would poison the channel's NEXT
  request).
- The subagent's RETURN verdict count (63/0/5) matched the mechanically
  measured counts — no miscount (standing count rule); one off-by-one in
  its own ruling text recorded (p5:235: cited ":893 (no descriptor)", the
  return is actually :894 — the claim verified true).
- Synthesis spot-checks (8 lead groups, own ranged reads, all rulings
  hold): p5:187–193, p5:194–203, p5:204–210, p5:211–213, p5:214–218,
  p5:224–233, p5:234 + p5:242–245, p5:248–250.

pare/tui/app.py (dispatch 6, task 1/4 — 88 leads verified: p1:1-7,
p2:1-26, ALL p3:1-55; the brief bounded p3 to rows 1–35 but the
subagent overran to all 55 rows — instance #2 of the scope-overrun
class, accepted and recorded, p3:36–55 excluded from task 2's brief;
report docs/audit/qwen/verified/pare_tui_app.1.verified.md, persisted
by synthesis after spot-checks): 0 findings, all 88 ruled out. The
subagent's single CONFIRMED, F1, was FLIPPED to ruled out by synthesis
— first synthesis-side flip of this audit.

- F1 (app.py:684, `except (asyncio.CancelledError, Exception): pass`
  awaiting the cancelled `_daemon_connect_task`) — RULED OUT, do NOT
  re-file: the ENTIRE `_spawn_then_connect` body is `try/except
  Exception` (:589–604) → `logger.exception` + transcript write; the
  :585–588 design comment states nothing awaits the task on the happy
  path, so an escaping exception would never be retrieved and is
  surfaced instead ("CancelledError is not an Exception and still
  propagates"). Its single call OUTSIDE that try,
  `self._refresh_status_bar()` (:605), is itself internally guarded
  (:887–891, `query_one` failure → return); `_write_transcript` →
  `_write_entry` is guarded the same way (:737–740). So the only
  exception that can realistically escape the task is the child's own
  `CancelledError` from `task.cancel()` (:681); swallowing it at :684
  is REQUIRED — it is the CHILD's cancellation, and propagating it
  would skip `await stop()` (:688) — and the catch skips no cleanup:
  the `finally`-guaranteed reap (:690–694) runs unconditionally. The
  INVERSE of A1 (there the MISSING except is what skipped daemon
  cleanup).
- All 7 p1 waits bounded/caught: :180 `timeout=5` caught at :185
  (`except (OSError, subprocess.SubprocessError)` — `TimeoutExpired` is
  a `SubprocessError` subclass); :494 Textual interval timer (callback
  exceptions handled by Textual's own machinery); :641 default executor
  (result awaited at :655); :655 and :711 `asyncio.shield(fut)` caught
  (:656 log + transcript + return False; :712 `except Exception: pass
  # nothing is owned` — accurate: `_record_spawn` :621–622 returns
  early when `fut.exception()` is set, so a failed spawn future never
  records a PID); :721 `to_thread(reap, pid)` caught at :722.
- All 26 p2 leads ruled out: every p2-A except logs, re-raises, sets
  state + writes transcript, or is an intentional silent `query_one`
  guard (transcript :739 / live-scroll :764 / status-bar :890 /
  pane-dock :482 widgets may not be in the DOM during compose/unmount —
  consequence is a skipped UI update, no state loss); the 3 p2-C tasks
  are safe (`_daemon_connect_task` :516 tracked, cancelled+awaited in
  on_unmount :683; `fut` :641 shielded+awaited :655;
  `_live_render_task` :770 under the `done()` coalescing guard :769,
  body fully `except Exception`-guarded :773–789). p2-B:22/23 (lines
  655/711) are awaits INSIDE `try:` blocks mislabeled "un-try'd" —
  instance #1 of that p2-B sub-flavor (judge the quote, not the label).
- All 55 p3 state writes event-loop-safe: synchronous; the
  `_daemon_owned_pid` consume-once swap (:717) and `_live_generation
  += 1` (:753, in a sync `def`) have no await between read and write;
  the `_live_dirty`/`_live_render_task` coalescing (:768–777) is
  guarded against stale renders by the generation check (:784);
  event-handler writes (:834–840, :857, :875–884) at the single
  dispatch point; widget attribute writes in :893–898.
- The subagent's RETURN miscounted ("Ruled out: 67" vs 88 verified;
  the report's Ruled-out section covers all 88) — measured counts
  canonical (standing count rule). Its p3 group labels (1–21 / 22–40 /
  41 / 42–44 / 45–55) match the TRUE row→line mapping (p3:41 = line
  753, p3:55 = line 898) — evidence the overrun was real, not a
  relabel.
- Synthesis spot-checks (5 in-scope groups + 9 overrun groups, own
  ranged reads, all rulings hold): p1:1 + p2-A:2/3 (:180–188),
  p2-C:24 (:516), p2-C:26 (:770), p1:6 + p2-A:14 (:711/:722), p2-A:15 +
  p2-A:20 (:739/:890); overrun: p3:36–37, p3:38–39, p3:40, p3:41,
  p3:42–44, p3:45–47, p3:48, p3:49–51, p3:52–55.

pare/tui/app.py (dispatch 7, task 2/4 — 48 leads: p4:1-12, p5:1-36;
report docs/audit/qwen/verified/pare_tui_app.2.verified.md, persisted by
synthesis after spot-checks): 0 findings, all 48 ruled out.

- All 12 p4 external effects guarded or pure delegation: :149
  `yaml.safe_load(path.read_text())` in `try:` :148, `except
  (OSError, yaml.YAMLError)` :150 → None; :176 `run(["systemctl",
  "--user", "is-enabled", "pare-daemon"], ... timeout=5)` in `try:`
  :174, `except FileNotFoundError` :183 → False, `except (OSError,
  subprocess.SubprocessError)` :185 → log + None (TimeoutExpired is a
  SubprocessError subclass); :207/:456/:590/:936 delegate the effect to
  `_systemd_unit_enabled`(:168) / `hardware_endpoint`(:120) /
  `resolve_spawn_cwd`(:90) / `launch_policy`(:191); :77/:109/:112/:142/:146
  are is_file/env probes falling through to a defined default.
- p5:1–36 verdicts (measured mechanically over the input lines):
  consistent=23, cannot_tell=13, contradicted=0 — no chain-following
  needed. The consistent claims cover the module-level docstrings:
  _new_channel_id (:45–48), LAYOUT_KEY/LAYOUT_CLASSES (:51–59),
  _daemon_command (:70–79), SpawnCwd error-gate (:83–88, enforced at
  :590–597), resolve_spawn_cwd's three branches (:109–117),
  hardware_endpoint's operator-first order + lenient tail (:142–157,
  FakeConsoleSource fallback at :462–464), LaunchPolicy (:160–165),
  _systemd_unit_enabled True/False/None tri-state (:168–188),
  launch_policy branches (:207–212), main's construction (:936–943).
  The 13 cannot_tell are cross-file/external: pare/cli.py (:47),
  Textual 8.2.8 built-in Input/App bindings (:52/:53), pare/config.py
  (:95), capture_store/publish_finding (:105), session.py/panes/uart.py
  (:106), statusbar wording (:131/:132), agent_core WorkerRegistry.load
  (:138/:139/:197), operator/systemd design (:140/:198).
- p4:647 mislabels a `functools.partial` kwarg line as `subprocess`:
  `spawn_cmd=_daemon_command()` (:647) is an argument to
  `functools.partial(detect_or_spawn, ...)` (:643–649) fed to the
  `run_in_executor` future (:641); the actual spawn is inside
  `detect_or_spawn`, imported from pare/tui/daemon_lifecycle.py
  (app.py:32: `from pare.tui.daemon_lifecycle import detect_or_spawn,
  reap`), and the future's `await asyncio.shield(fut)` (:655) sits in
  `try:` :654 → `except Exception` :656 (log + transcript + return
  False). p4 kind-mislabel class, again (the subagent's notes
  mis-attributed the helper to agent_core — synthesis corrected the
  import from :32). daemon_lifecycle.py is itself an open dispatch; the
  helper's own leads are adjudicated there.
- The subagent's RETURN/Notes aggregate miscounted p5 verdicts (17/19
  vs the mechanically measured 23/13); its per-lead labels in the
  Ruled-out section match the measured counts — measured counts
  canonical (standing count rule).
- Synthesis spot-checks (own ranged reads, all rulings hold): p4:647 +
  :627–675 (partial kwarg, shielded await guarded :654–660; import :32
  provenance), p4:176 + p5:169/173 (:168–188), p4:149 + p5:136/137
  (:148–157), p5:84 (:589–600), p5:130 (:456–464), p5:46/51/57/58
  (:45–59, :851–860), p5:162 + p4:936 (:934–944), p5:101–103/194–199
  (:90–117, :191–212).

pare/tui/app.py (dispatch 8, task 3/4 — 68 leads: p5:37-104, citing source
lines 200–510; report docs/audit/qwen/verified/pare_tui_app.3.verified.md,
persisted by synthesis after spot-checks): 0 findings, all 68 ruled out.

- p5:37–104 verdicts (measured mechanically over the input lines):
  consistent=48, cannot_tell=20, contradicted=0 — no chain-following
  needed. The consistent claims cover launch_policy's three branches
  (:200–212: systemd enabled → never spawn :208–209; PARE_TUI_NO_AUTO_SPAWN=1
  or unknown systemctl (enabled is None) → fail closed :210–211; otherwise
  spawn :212), the `run` subprocess.run-shaped fake seam (:192),
  is_sendable (:215–219), parse_input's slash routing (:237–248: send_command
  :246 / send_chat :248; bare "/" — `line[1:].split(None, 1)` empty →
  swallow, return :241–243), the compose shell (:398–411: Header,
  TranscriptLog, live-scroll VerticalScroll + Markdown, Input,
  PaneDock[_build_uart_pane], StatusBar, Footer), BINDINGS ctrl+q/f1
  explicit entries with the Textual-8.2.8-own-BINDINGS-only comment
  (:257–265), the CSS claims (:281–291 live-scroll cap/tail, :315–319
  dock-hidden display:none, :321–326 StatusBar, :328–335 .pane-label),
  auto_spawn opt-in (default False :344; only main() turns it on
  :936–941), _record_spawn once-only (:613–626: `if self._spawn_recorded
  or not fut.done(): return` :618; `_daemon_owned_pid = result.pid` only
  when `result.mode == "spawned"` :624–625; also invoked from
  _reap_owned_daemon :716 when the done-callback has not run yet),
  on_unmount reap (:677–721: `await self._reap_owned_daemon()` in
  finally :691; consume-once pid swap :717; attach-lane apps never set a
  pid so reap is a no-op), _load_theme/watch_theme (:865–884:
  `_saved_theme` set :875 before `self.theme = name` :876, so the
  watch_theme guard `theme == getattr(self, "_saved_theme", theme)` :881
  makes applying the loaded theme a no-op write), _live_generation
  bump-on-commit (`self._live_generation += 1` :753 in sync `_commit`)
  and the stale-render gate (:784: reveal/add_class "-streaming" only
  when `generation == self._live_generation`; remove_class :767 when no
  live text), _build_uart_pane source selection (:456–472:
  hardware_endpoint → McpConsoleSource :460 else FakeConsoleSource :463,
  injected via source= :466, daemon_session=None :469, fake= flag :471),
  _set_pane_daemon_session (:474–486: `pane._daemon_session = session`
  :486), on_mount timer (`set_interval(1.0, self._refresh_status_bar)`
  :494) and the hasattr-not-isinstance connect guard (:504–506: real
  DaemonSession always has both subscribe and start, so the skip is
  test-double-only, never the real app). The 20 cannot_tell are
  cross-file/external: agent_core/adapters/cli.py:177-183 REPL split
  (:225/:231/:234), command-registry-on-the-wire (:228), Textual 8.2.8
  Footer/binding/layout internals (:259/:260/:322), UartPane poll timer /
  fake wording / McpConsoleSource signature / one-line-real-board
  (:316/:419/:424/:425/:427), statusbar UART-cursor spec wording
  (:329/:491–493), tests/test_tui_approval.py _FakeSession (:497–499),
  daemon_lifecycle detect_or_spawn timeout shape (:510).
- Cross-file confirmation (synthesis spot-check, own ranged read, ruling
  holds): p5:104 — "detect_or_spawn blocks for up to its startup_timeout
  plus the timeout path's kill waits" (app.py:510–514) is TRUE:
  detect_or_spawn (daemon_lifecycle.py:251) takes
  `startup_timeout: float = 5.0` (:256); its timeout path
  ("Timeout with the child alive: we own it, so kill it" :472) SIGTERMs
  the group (:485) and escalates to SIGKILL (:491); reap
  (daemon_lifecycle.py:507) likewise SIGTERM→SIGKILL with bounded waits
  (:529–534). Resolves the subagent's cannot_tell flag; daemon_lifecycle.py
  is itself an open dispatch — the helper's own leads are adjudicated there.
- The subagent's RETURN verdict count (39/29) was a miscount vs the
  mechanically measured 48/20 — its per-lead labels in the Ruled-out
  section match the measured 20 cannot_tell rows exactly (43, 46, 48,
  51, 54, 55, 62, 65, 67, 84, 86–88, 93–95, 97–99, 104) — measured counts
  canonical (standing count rule; third instance: dispatch 3 48/0/20 vs
  47/0/21, dispatch 7 17/19 vs 23/13).
- Synthesis spot-checks (10 groups, own ranged reads, all rulings hold):
  p5:37–40 (:191–212), p5:41–51 (:215–248), p5:52/53 + p5:68 (:398–411,
  :344, :934–944), p5:56–67 (:255–336), p5:69–72 (:613–626, :677–721),
  p5:76/77 (:865–884), p5:78–80 (:746–789), p5:81–91 (:456–486),
  p5:92–103 (:488–507), p5:104 (cross-file daemon_lifecycle.py:251–256,
  :472–491, :507–534).

pare/tui/app.py (dispatch 9, task 4/4 — 50 leads: p5:105-154, citing source
lines 511–913; report docs/audit/qwen/verified/pare_tui_app.4.verified.md,
persisted by synthesis after spot-checks): 0 findings, all 50 ruled out.
**FILE NOW FULLY ADJUDICATED — 254 leads across tasks 1–4 (88 + 48 + 68 +
50); zero findings. The file's only near-miss was F1 (the :684 broad
except), flipped to ruled out in dispatch 6.**

- p5:105–154 verdicts (measured mechanically over the input lines):
  consistent=36, cannot_tell=14, contradicted=0 — no chain-following
  required. The consistent claims cover on_mount's background-spawn
  comment (:510–515: detect_or_spawn would hold the app unready; the
  spawn lane is a create_task :516, on_mount returns at once),
  _install_sighup_handler's SIGHUP rationale (:524–530: default SIGHUP
  kills the process without running on_unmount, orphaning a spawned
  daemon), _connect's expected-failure comment (:565–568: no running
  daemon is an expected state; log + leave the app usable — caught at
  :564), _spawn_then_connect's never-retrieved design comment
  (:585–588, surfaced by except :601; "CancelledError is not an
  Exception and still propagates" :587), the no-spawn-when-cwd-broken
  lane (:592–597: _connect(spawned=False, failure_line=...) :594),
  _record_spawn's docstring (:608–616: done-callback registered at
  :652, idempotent once-only :618–620, _reap_owned_daemon also calls
  it for a done-but-uncalled future :716), _detect_or_spawn_daemon's
  docstring (:628–632: "checking" transcript line before the thread
  starts — :633 precedes run_in_executor :641; "never cancelled"
  future — shielded at :655 and :711), the attached-line comment
  (:673–674: written in _connect's success branch :579–582, once
  session.start() connects, same as for a non-spawning launch),
  _reap_owned_daemon's mirrored shield (:708–711),
  _write_transcript's commit-first (:731–733:
  _commit(self._turn.flush()) :733 before _write_entry :734),
  _sync_live_reply's coalescing docstring (:757–761: _live_dirty +
  done() guard :769–770, single _live_render_task),
  _render_live_reply's update-not-append rationale (:779–782:
  await live.update(text) :783 is a whole-text update; generation
  gate :784), _submit_line's docstring (:799–802: you>-echo
  _write_transcript :806 before the send :812; the echo stays if the
  send fails — except :813 logs + transcript, never re-raises),
  _on_daemon_message's single-dispatch-point docstring (:823–826:
  the sole subscribed callback :507; isinstance branches
  :827/:830), the disconnect comment (:831–833: keep what streamed +
  clean dedup state via _commit(self._turn.end_turn()) :833), the
  stale-spawn-failure clear (:838–840), action_cycle_layout's cycle
  (:852: (idx+1) % len(LAYOUT_CLASSES) :857), watch_theme's persist
  guard (:879–884: save_theme :883 under the _saved_theme guard
  :881), handle_tool_approval_request's non-blocking push_screen
  (:902–909, push :910), and _send_approval_response's guarded
  single-send-path (:913–931: await self.session.send(response) :928
  in try/except :927–931). The 14 cannot_tell are cross-file/external:
  Textual unready-app + run_test() timing (:512/:513), OS SIGHUP
  semantics (:524), spec "done when" gate (:566), Python
  CancelledError semantics (:587), asyncio done-callback scheduling
  (:613/:715), asyncio shield/future-cancellation internals
  (:709/:710), Textual Markdown.append offset/lock internals
  (:779/:780), agent_core DaemonConnection.send assertion
  (:815/:816), UART-pane I3 spec design (:818).
- Cross-file confirmations (synthesis spot-checks, own ranged reads,
  all rulings hold): p5:142/143 — agent_core/client.py:53 is exactly
  `assert self.writer is not None, "connect() before send()"` — the
  app.py:815–816 comment is true (resolves the cannot_tell flag).
  p5:147/148 — end_turn (pare/tui/widgets/transcript.py:105–111, the
  transcript widget's Turn class, not session.py): "Close the turn
  without a terminator (the connection dropped): commit the
  in-progress text and reset the dedup state" — matches app.py:831–832.
  p5:151 — LAYOUT_CLASSES (app.py:59) is the 4-state tuple ("",
  "-layout-even", "-layout-dock-wide", "-layout-dock-hidden") the
  docstring's cycle steps through.
- The subagent's RETURN/Notes aggregate miscounted p5 verdicts (40/10
  vs the mechanically measured 36/14) — its per-lead labels in the
  Ruled-out section match the measured 14 cannot_tell rows exactly
  (106, 107, 110, 112, 117, 121, 128, 129, 131, 134, 135, 142, 143,
  145) — measured counts canonical (standing count rule; fourth
  instance: dispatch 3 48/0/20 vs 47/0/21, dispatch 7 17/19 vs 23/13,
  dispatch 8 39/29 vs 48/20). Two subagent reason-text blemishes
  (rulings held; persisted report text corrected): p5:106's reason
  called the claim "OS-level SIGHUP" (it is the unready-app claim;
  p5:110 is the SIGHUP one) and p5:137's reason called the done()
  coalescing guard (:769–770) a "generation guard" (the generation
  check is :784).
- Synthesis re-adjudication (own ranged reads of app.py :505–933 plus
  the cross-file reads above; all 50 rulings hold): 0 confirmed
  findings.

pare/tui/panes/uart.py (dispatch 10, task 1/4 — 36 leads: p1:1-3,
p2:1-12, p3:1-21; report docs/audit/qwen/verified/pare_tui_panes_uart.1.verified.md,
persisted by synthesis after spot-checks): 35 ruled out → A2.

- All 3 p1 leads are constants/constructor defaults, not live waits:
  DEFAULT_UART_POLL_INTERVAL=0.05 (:46) carries its measured-RTT
  rationale (spec §6.2 floor rule, :41–45 — do not re-file as "too
  short"); `poll_interval` default (:107) and the parent pass-through
  (:117) — the actual polling is a Textual `set_interval` timer in the
  base pane (pare/tui/panes/base.py — a separate open dispatch).
- Every except + else in this file has a consequence: the NoMatches at
  :187/:334 are expected pre-mount guards (child not yet composed →
  return); :238 routes to `_fail(exc)` (healthy=False + last_error +
  on_error → the :292 marker); :390 captures the send error into `error`
  for the :395 "send failed" marker (the unguarded finally-await on the
  same construct is A2); :468 → `logger.exception` + first-of-streak
  marker (:476–478) with the :479 else resetting
  `_log_send_failure_marked` on success. No silent swallowing in this
  file.
- p2-B awaits: all plain awaited calls in their own coroutine (:202
  submit, :248/:439 _flush_observed/_log_activity, :467 the
  _daemon_session.send inside its own try). p2:B:10 (:393) is a
  mislabeled part-B — the await sits inside a try/finally, and its
  unguardedness (a raise would skip the :395 marker) is filed as A2
  (instance #2 of the p2-B sub-flavor: a quoted line inside a try
  block; instance #1 was the shielded awaits at app.py:655/:711).
- All 21 p3 writes are constructor-only assignments in the sync
  `__init__` (:100–157) or synchronous single-event-loop writes with no
  await between read and write: `_session_dead` (:288, read in sync
  `_sync_input_state`), `_lines` append (:331), the observed-batch
  bookkeeping (:417–426, all in sync `_accumulate_observed`), the flush
  resets (:434/:440–442), the failure-flag set/reset (:478/:480).
- Cross-file (synthesis spot-checks, own ranged reads, all rulings
  hold): PaneActivityMessage is a plain @dataclass (pare/protocol.py:13–33,
  no validation, no `__post_init__`) — its construction at uart.py:456–465
  cannot raise, which is what bounds A2 to a defensive gap; Pane.send
  (pare/tui/panes/base.py:213–218) raises RuntimeError for a
  no-session/no-input pane else delegates to `source.send(self.session,
  data)`.
- The subagent's RETURN counts (1 confirmed + 35 ruled out = 36) matched
  the lead count — no miscount (standing count rule).

pare/tui/panes/uart.py (dispatch 11, task 2/4 — 59 leads: p4:1-3,
p5:1-56, citing source lines 7–206; report
docs/audit/qwen/verified/pare_tui_panes_uart.2.verified.md, persisted by
synthesis after spot-checks): 0 findings, all 59 ruled out.

- p4 — all 3 leads are real external effects but all guarded (do not
  re-file the guards): p4:237 `source.read()` :237 is inside
  `try/except Exception` :236–240 → `_fail(exc)` (healthy=False +
  last_error + on_error → the :292 marker); failure does not lose work.
  p4:389 `super().send(data)` :389 (the UART device write; `Pane.send`
  → `source.send`) is guarded by `except Exception` :390–391 capturing
  into `error` for the :395 "send failed" marker — the unguarded
  finally-await at :393 on the same construct is A2 (:386–395 +
  :444–481, do not re-file). p4:467 `_daemon_session.send(msg)` :467
  (the activity log) is guarded by `try/except Exception` :466–478 →
  `logger.exception` + first-of-streak marker (:476–478), with the
  :479 else resetting `_log_send_failure_marked` on success; failure is
  surfaced, not silent.
- p5 consistent claims (40) — comment claims match the cited code
  (p5 line → source lines): p5:3/4 → :13–16 (dropped/capture_gaps/
  remaining-as-limit-applied-proxy/alive marked at :262–288); p5:5–7 →
  :35–37 (MARKER_STYLE :39 applied only when is_marker, set by `_mark()`
  :307, never from parsing bytes); p5:8 → :73 (device text at :257
  through `for_display` from pare.tui.sanitize); p5:9 → :74 (`_lines`
  :144 stores (text, is_marker) pairs); p5:10 → :79–80 (snapshot_lines
  :490 wraps markers as `-- {text} --`); p5:12 → :92 (can_send=True :94,
  on_input_submitted :192–202 → submit); p5:16/17 → :127–128
  (`_log_activity` :454–455 early-returns when `_daemon_session is
  None`); p5:18 → :131 (the :131–138 comment scenario is handled by the
  try/except :466–478); p5:21/22 → :134–135 (the :467 send can raise,
  guarded); p5:23/24 → :137–138 (flag set :478, reset :480 else on
  success — one marker per streak); p5:25–27 → :141–143 (is_marker
  drives the visual distinction :337–340, never derived from text);
  p5:28 → :145 (`alive=False` → `_session_dead=True` :288 — one-way
  latch, only occurrences :149 init / :288 set / :354 read); p5:30/31 →
  :147–148 (`_sync_input_state` :354, `live = session is not None and
  not self._session_dead`); p5:32/33 → :150–151 (`_accumulate_observed`
  :399 sync, `_flush_observed` :428 async); p5:34–37 → :159–162
  (compose :158–167: RichLog can_focus=False :165 + Input :167, no
  whole-line-list render); p5:39 → :170 (on_focus :189–190); p5:42–44 →
  :173–175 (guards :183 and :189); p5:47 → :179 (mount/input setup is in
  `attach()` :204); p5:50–54 → :193–197 (submit call :202; "Deliberately
  NOT gated" comment :368; :386 always appends `\n`, even empty line;
  compose yields exactly one Input :167; disabled guard :198–199);
  p5:55/56 → :205–206 (attach :217–220 session-None → console_open
  marker).
- The 16 cannot_tell are all cross-file (p5 line numbers 1, 2, 11, 13,
  14, 15, 19, 20, 29, 38, 40, 41, 45, 46, 48, 49): ConsoleSlice honesty-
  field definitions (pare/tui/sources/base.py :7–8), the security-
  boundary claim (:80), other panes' can_send (:93), workers.yaml
  (:97), Task 9 callers (:126), `DaemonSession._read_loop` (:132), the
  app's `_set_pane_daemon_session(None)` (:133), the base connect-retry
  (:146), Tab-stop UX (:163), PaneDock focus-cycling (:171–172),
  Textual MRO dispatch (:177–178), on_mount double-attach (:180–181).
- p4 kind-mislabel instance #3: all 3 leads carry `kind: "db"` (an MCP
  read, a device write, a daemon-session send); judged on the quote,
  not the kind.
- Counts: mechanically measured p5 = 40 consistent / 16 cannot_tell /
  0 contradicted; the subagent's RETURN matched (standing count rule).
- Two subagent reason-text blemishes (rulings held, persisted text
  corrected): the `_log_send_failure_marked` set is at :478 (subagent
  cited :477, the `_mark` line); p5:25 says "in render()" but uart.py
  has no `render()` method (the styling is in `_append` :331–340;
  substance correct).
- Rejects file: 6 quote_mismatch rows in
  p5_claims__pare_tui_panes_uart.rejects.jsonl (multi-line docstring
  quotes rejected by the single-line gate at source lines 15, 75, 76,
  136, 214, 318) — not in the jsonl, not affected by this verification.
- Synthesis re-adjudication (spot-checks: 8 lead groups + pre-persist
  reads, own ranged reads, all 59 rulings hold): p5:1/2 + p5:3/4
  (:1–16, :251–289), p5:10 (:482–491), p5:25–27 (:306–341), p5:28
  (:286–289 + `_session_dead` grep :149/:288/:354), p5:51/52 (:364–395),
  p5:55/56 (:204–223), p4:237 (:224–250), p5:16/17 + p5:23/24 (:444–481);
  also verified before persisting: MARKER_STYLE :35–39, can_send
  :92–94, compose :158–167, on_focus :169–190, on_input_submitted
  :192–202.

pare/tui/panes/uart.py (dispatch 12, task 3/4 — 57 leads: p5:57-113,
citing source lines 207–346; report
docs/audit/qwen/verified/pare_tui_panes_uart.3.verified.md, persisted by
synthesis after spot-checks): 0 findings, all 57 ruled out. No p4 leads
in this task.

- p5 consistent claims (43) — comment claims match the cited code (p5
  line → source lines): p5:57/58 → :207–208 (attach does not retry on a
  timer; session=None at :217 → marker + return, not a retry); p5:60/61
  → :211–212 (`_sync_input_state(session)` at :221 — the input's
  enabled state is synced in attach, not on_mount); p5:62 → :213
  (`session = await super().attach()` at :216 — the base assigns
  self.session only after this returns); p5:63 → :225
  (`self.source.read(self.cursor, self.read_limit)` at :237 threads
  read_limit through); p5:64/65 → :227–228 (the `advance` override
  :224 differs from the base only in threading read_limit to
  source.read); p5:68 → :231 (without the override read_limit would be
  a dead constructor argument); p5:69/70/71 → :232–234 (`_fail(exc)`
  :239 / `_succeed(slice_)` :241 delegate success/failure bookkeeping
  to the base methods); p5:72 → :242 (the base's `_succeed` calls
  `on_slice` synchronously, not awaited there — synthesis confirmed
  cross-file: base.py:157–163, see below); p5:73/74 → :243–244
  (`_accumulate_observed` :399 is sync, pure bytes bookkeeping, no
  I/O); p5:75/76 → :245–246 (`await self._flush_observed()` :248 sits
  in the already-async `advance`, not inside `on_slice`); p5:77 →
  :252 (`text = for_display(slice_.data)` :257); p5:78/79 → :253–254
  (on_slice appends text first :257–260, then honesty markers
  :262–288 — order matches); p5:85 → :295 (`_mark(f"read failed:
  {exc}")` :292); p5:86 → :296 (`_mark(f"connect failed: {exc} --
  retrying ...")` :303 names the retry); p5:88 → :298 (the :303
  f-string keeps the raw exception text verbatim); p5:91/92 →
  :301–302 (the "check the endpoint" operator guidance at :303);
  p5:93 → :310 (`self._lines.append((text, is_marker))` :331);
  p5:94 → :311 (`log.write(...)` :338/:340 while mounted); p5:95-99 →
  :313–317 (`follow = log.is_vertical_scroll_end` :336 decided per
  write at write time — tail-follow matches); p5:100-102 → :319–321
  (`if is_marker:` :337 branches to MARKER_STYLE or plain write;
  is_marker the sole styling input, never the text); p5:103/104 →
  :323–324 (the guard is the log child's existence:
  `self.query_one("#uart-log", RichLog)` :332–333); p5:107 → :327
  (the :338 write happens for any existing child — a mount-time line
  still reaches the display); p5:109 → :329 (`except NoMatches:` :334
  returns, keeping only the `_lines` record); p5:110 → :343
  (`live = session is not None and not self._session_dead` :354);
  p5:111/112 → :344–345 (`inp.disabled = not live` :355 — disabled
  without a session, or a dead one); p5:113 → :346 (the explicit
  `session: str | None` parameter at :342).
- The 14 cannot_tell (p5 jsonl lines 59, 66, 67, 80–84, 87, 89, 90,
  105, 106, 108): 11 (5 claim groups) resolved cross-file TRUE by
  synthesis (own ranged reads, all rulings hold): p5:59 + the :214
  rejects row ("self.session is still the stale value in attach") —
  base.py assigns `self.session` only at :108 (initial attach) and
  :191 (`_retry_attach`), both `self.session = await self.attach()`,
  i.e. only after UartPane.attach returns; p5:66/67 — base.py:129
  `slice_ = await self.source.read(self.cursor)` has no limit argument
  (without the override read_limit would be dead); p5:80–84 — the
  ConsoleSlice docstring (pare/tui/sources/base.py:48–53): remaining
  is "bytes still unread past `next_cursor` at the source, so a caller
  can tell a clamped read from a buffer that happened to end exactly
  at `limit_applied`", limit_applied is "the ceiling actually used for
  this read"; p5:87 — the base keeps retrying attach on its own
  backoff timer: `_poll_tick` (base.py:178–182) → `_retry_attach`
  (:184–197) → (on except) `_fail_attach` → `_backoff` → `_reschedule`
  (a fresh `set_interval` timer, :165–176); p5:89/90 — the installed
  mcp client SDK (mcp/client/streamable_http.py:372–374):
  `if response.status_code == 404: await
  self._send_session_terminated_error(...)`, which sends
  `ErrorData(code=32600, message="Session terminated")` (:534–540) —
  resolves the subagent's Unverifiable flag. (A 6th cross-file
  resolution covered the consistent-verdict lead p5:72: base.py:157–163
  `_succeed` is a sync `def` whose last statement is the plain (not
  awaited) `self.on_slice(slice_)` (:163).) Still cannot_tell after
  chain-following: p5:105/106 (Textual's `is_mounted` during on_mount
  + RichLog write deferral — framework internals) and p5:108 (the
  unmounted tests' panes having no children — a test-file claim); the
  in-file substance (the NoMatches guard :332–335) is consistent.
- Rejects file: 6 quote_mismatch rows in
  p5_claims__pare_tui_panes_uart.rejects.jsonl (multi-line docstring
  quotes rejected by the single-line gate at source lines 15, 75, 76,
  136, 214, 318) — not in the jsonl, not a verification gap; the :214
  row is the same claim family as p5:59/p5:62 (resolved TRUE above)
  and the :318 row as p5:99.
- Counts: mechanically measured p5 = 43 consistent / 14 cannot_tell /
  0 contradicted over the 57 input lines (jsonl lines 57–113); the
  subagent's RETURN aggregate (consistent=40 / cannot_tell=15) was a
  miscount — its per-lead rulings cover all 57 leads; measured counts
  canonical (fifth instance of the standing count rule; prior:
  dispatches 3, 7, 8, 9).
- A2 (:386–395 + :444–481) and the adjudicated p4 guards (:236–240,
  :390–391, :466–478) were NOT re-filed.
- Synthesis re-adjudication: 0 subagent CONFIRMEDs to re-adjudicate;
  the cross-file resolutions above are the synthesis's own ranged
  reads (all 57 rulings hold, no flips); report persisted by synthesis
  (subagent write denied, expected).

pare/tui/panes/uart.py (dispatch 13, task 4/4 — 56 leads: p5:114-169,
citing source lines 347–487; report
docs/audit/qwen/verified/pare_tui_panes_uart.4.verified.md, WRITTEN BY
THE SUBAGENT ITSELF — the write tool was NOT denied this time, first
non-denied write of the audit): 0 findings, all 56 ruled out.
**FILE NOW FULLY ADJUDICATED — 208 leads across tasks 1–4 (36 + 59 + 57
+ 56); A2 is its only finding.**

- p5:114–169 verdicts (measured mechanically over the input lines):
  consistent=47, cannot_tell=9, contradicted=0. The consistent claims
  cover (p5 jsonl line → source lines): p5:114–116 → :347–349
  (_sync_input_state: the session value is always passed explicitly —
  attach's :213–215 explains `self.session` is still stale inside
  attach; NoMatches-tolerant guard :350–353 for unmounted tests);
  p5:117 → :365 (submit sends one line on Enter: `line.encode(...) +
  b"\n"` :386, `await super().send(data)` :389); p5:119/120 →
  :368–369 (Deliberately NOT gated: super().send :389 → Pane.send
  (base.py:213–218) → `source.send(self.session, data)` — no approval
  prompt, no daemon tool-pool call); p5:126–130 → :376–380 (the write
  is attempted first in `try` :388–389; the "sent" log is in the
  `finally` :392–393 unconditionally; an exception FROM `source.send`
  is caught at :390–391 without re-raising, so it can never suppress
  the record — as written; the distinct gap where `_log_activity`
  itself raises is A2, not re-filed); p5:131 → :381 (only on failure
  does anything become visible: marker :394–395 only `if error is not
  None`); p5:132–134 → :382–384 (no other state advances as though the
  write had succeeded; `self.cursor` is read at :393 but never written
  in submit); p5:135–138 → :400–403 (_accumulate_observed is sync with
  no I/O/await :399–426 — `on_slice` is called synchronously from
  `_succeed`, base.py:157–163, established task 3/4; the async flush
  happens back in `advance`, gated :247); p5:139–147 → :405–413
  (exactly two flush triggers — grep shows `_observed_should_flush =
  True` only at :417 and :426; the poll-count latency cap :424–426;
  the empty-poll-with-pending-burst trigger :415–418; an empty poll
  never starts/extends a batch nor flushes an empty one :415–418);
  p5:148–152 → :429–433 (_flush_observed emits one message :439 and
  resets :434/:440–442; no-op when nothing pending :435; nothing today
  sets the flag on an empty buffer — both `= True` sites are
  unreachable with an empty buffer); p5:153–158 → :447–452
  (_log_activity constructs the PaneActivityMessage :456–465 and sends
  :467; `daemon_session=None` → silent no-op :454–455; the pane still
  reads and writes, it just isn't recorded); p5:162 → :472 (`submit`
  from user input — `on_input_submitted` :192–202 → submit :202,
  established task 1/4); p5:163/164 → :473–474 (R4 "not silent" met by
  `logger.exception` :475 + visible marker on the first failure of a
  streak :476–478); p5:165–169 → :483–487 (snapshot_lines plain-text
  seam :482–491; the `-- {text} --` framing :490; the real
  distinctness guarantee is the is_marker flag driving `_append`'s
  styling :337–340, established task 2/4). The 9 cannot_tell: p5:118
  (spec S3.3), p5:121–125 (risk-pool architecture /
  workers.yaml:113–118 / spec S3.2 — cross-file + external), p5:159/160
  (the daemon-crash → DaemonDisconnected window — cross-file
  app/session/daemon timing), p5:161 — resolved TRUE by synthesis
  (below); 8 remain genuine cannot_tell.
- Cross-file resolution (synthesis, own ranged read, ruling holds):
  p5:161 — "`_flush_observed` from a Textual timer" (source :471) is
  TRUE: `advance` (:248, under the :247 gate) is the ONLY caller of
  `_flush_observed` (grep: single occurrence), and the base drives
  `advance` from a Textual timer — `self._timer =
  self.set_interval(interval, self._poll_tick)` (base.py:176) →
  `_poll_tick` → `await self.advance()` (base.py:182). Resolves the
  subagent's cannot_tell flag (it had ruled "indirectly true but
  requires base.py to confirm the timer mechanism" — the mechanism was
  already established context from tasks 1/4 + 3/4).
- The subagent's RETURN verdict count (47/0/9) matched the
  mechanically measured counts — no miscount (standing count rule).
- A2 (BOTH of its regions — submit :386–395 and _log_activity
  :444–481 — sit INSIDE this task's source range) and the adjudicated
  p4 guards (:236–240, :390–391, :466–478) were NOT re-filed.
- Synthesis re-adjudication: 0 subagent CONFIRMEDs to re-adjudicate;
  own ranged reads of the whole task range (uart.py :340–491,
  :204–221) + `_observed_should_flush` grep + base.py:120–199 (the
  timer chain above); all 56 rulings hold, no flips; the report
  landed on disk written by the subagent (spot-checked).
pare/tui/daemon_lifecycle.py (dispatch 14, task 1/2 — 66 leads:
p1:1-13, p2:1-34, p3:1-5, p4:1-14; report
docs/audit/qwen/verified/pare_tui_daemon_lifecycle.1.verified.md,
persisted by synthesis after spot-checks — the subagent's write was
denied): 0 findings, all 66 ruled out.

- Module character (ruling basis for the whole file): pure-stdlib
  BLOCKING code — no asyncio import, zero `await` statements anywhere —
  called from the TUI on a worker thread via `run_in_executor`
  (app.py:641). All 34 p2 leads are therefore part-A; part-B/C is
  impossible in this file. `_owned`/:81 + `_owned_lock`/:82 are a
  threading-domain lock (threading.Lock), NOT an event-loop construct.
- p1 (all 13): the four deadline loops — `_wait_for_starting_daemon`
  :157–172, `_wait_for_concurrent_spawn` :340–346, the `_spawn_locked`
  readiness poll :451–470, `_wait_exited` :499–505 — are all bounded by
  `time.monotonic() + <timeout param>` and return/`break` on expiry
  (`_spawn_locked` breaks at :468–469 then kills via `_terminate_child`
  :473 and returns `_failed` :477–481). `_terminate_child` :484–495 is
  a LINEAR TERM→KILL escalation, not a loop: SIGTERM :485 →
  `child.wait(timeout=_TIMEOUT_TERM_WAIT=2.0)` :487 catches
  `TimeoutExpired` :489–490 → SIGKILL :491 → `child.wait(
  timeout=_TIMEOUT_KILL_WAIT=2.0)` :493, final `TimeoutExpired`
  swallowed :494–495. Poll sleeps: `_POLL_INTERVAL=0.1` (:69) /
  `_REAP_POLL_INTERVAL=0.05` (:70). No unbounded wait path exists.
  p1 leads at :522/:538 are mislabeled `lock` — they are
  `with _owned_lock:` context-manager lines (release-guaranteed), not
  waits.
- p2 (all 34, part-A only): every except in the file is either
  documented flow control (FileNotFoundError → spawn-proceed :277/:366,
  unlink race :383, pipe-EOF BlockingIOError :142/:214), operator-
  visible (`_failed(...)` returns :287/:289/:311/:321/:385/:389/:391,
  permission denied :390, OSError :391), designed fallback (mkdir/log
  open OSError → PIPE fallback :296/:307/:399), or cleanup-in-finally
  (sockets, pipes, lock fds; `reap`'s finally-pop :536–539 — an
  "abandoned" child deliberately STAYS in `_owned`, comment :535).
  `_terminate_child`'s two `TimeoutExpired: pass` (:489, :494) are the
  designed escalation steps, never a lost error — the caller pops the
  child and returns `_failed` (:473–475).
- p3 (all 5): every `_owned` access site — five total: :438–439
  (insert), :461–462 (exit-during-startup pop), :474–475 (timeout pop),
  :522–523 (reap get), :538–539 (reap finally pop) — is inside
  `with _owned_lock:`. `reap` takes the Popen REFERENCE under the lock
  and then signals/waits on the object OUTSIDE the lock (correct: the
  reference keeps the zombie, so the PID stays valid; the lock must not
  be held across a multi-second wait). No read-then-act race across a
  lock drop.
- p4 (all 14): guarded or delegated. Stale-socket `os.unlink` :381 —
  all four preconditions of the module docstring :27–29 in place:
  caller holds the spawn lock (:359 docstring "Caller holds the spawn
  lock"), a fresh connect was just refused (the
  `ConnectionRefusedError` branch :368), `_not_a_socket` False (:373),
  `_bound_in_kernel is False` re-checked immediately before the unlink
  (:375–376); FileNotFoundError race → pass :383, other OSError →
  `_failed` :385–388. `temp_log.unlink` on spawn failure :430 guarded at
  :431–432. `_signal_group` :187–198: `os.killpg` only after
  `pgid == pid and pgid != os.getpgrp()` :192, else `os.kill(pid, sig)`
  :195 — never the TUI's own process group;
  `ProcessLookupError`/`PermissionError` → False :196–197. `os.open`
  lock :310 and spawn :426 → `_failed` with the reason. `/proc/net/
  unix` read :140 OSError → None (fail-closed :142–143). mkdirs
  :295/:306 → documented PIPE-fallback :292–293/:300–301.
  `os.environ.copy()` :413 is local construction, no I/O.
- Cross-file: the app.py p5:104 timeout-shape claim (dispatch 8 task 3)
  re-verifies TRUE against this file: `startup_timeout: float = 5.0`
  :256, SIGTERM :485 → SIGKILL :491, reap :508.
- Inventory artifacts: p4 kind-mislabel instance #4 (p4:485/491/529/
  532 the `_signal_group` killpg calls labeled `system_info`;
  p4:295/306 the two `mkdir` calls labeled `fs_query`). New rejects
  artifact class: this file's p4 rejects (126 `not_json` fragments)
  reconstruct to EXACTLY the 14 kept objects (multi-line JSON emission
  + line-based gate); the p5 rejects (693 fragments) reconstruct to the
  76 kept objects PLUS one malformed object lost to line-split recovery
  (source line 264, the spawn_cmd-default claim — verified TRUE by
  synthesis, recorded in the task 2 report Notes, not re-filed).
- The subagent's RETURN verdict count (0/66) matched the mechanical
  quote check (0/66 mismatches) — no miscount (standing count rule).
- Synthesis re-adjudication: 0 subagent CONFIRMEDs to re-adjudicate;
  spot-checks (own ranged reads, all rulings hold): the four deadline
  loops (:157–172, :340–346, :451–470, :499–505), `_terminate_child`
  (:484–495), the five `_owned` sites + the "abandoned"
  stay-in-`_owned` path (:535/:538–539), the unlink preconditions
  (:368–384), `_signal_group` (:187–198). No flips.
pare/tui/daemon_lifecycle.py (dispatch 14, task 2/2 — 76 leads: p5:1-76,
citing source lines 5–520; report
docs/audit/qwen/verified/pare_tui_daemon_lifecycle.2.verified.md,
persisted by synthesis after spot-checks — the subagent's write was
denied): 0 findings, all 76 ruled out (75 as returned + 1 flip).
**FILE NOW FULLY ADJUDICATED — 142 leads across tasks 1–2 (66 + 76);
zero findings.**

- p5:1–76 verdicts (measured mechanically over the input lines,
  canonical): consistent=70, cannot_tell_from_this_file=6 (p5:35, 39,
  51, 62, 65, 66), contradicted=0. The subagent's RETURN verdict counts
  (72/4/0) MISMATCH the measured input — it re-classified p5:51 and
  p5:65 (both cannot_tell in the input); 6th recorded miscount instance
  (standing count rule: measured over the input jsonl is canonical vs the
  RETURN).
- The 6 cannot_tell are all OS/system-level behaviors and none
  contradicts the file: p5:35 (connect to a regular file/dir raises
  ConnectionRefusedError — :118), p5:39 (abstract sockets appear as
  @name — :131), p5:51 (a full pipe blocks the daemon's writes — :227),
  p5:62 (a lock-less systemd starter may have bound — :372), p5:65
  (Popen close_fds stdlib default — :411, resolved TRUE by synthesis),
  p5:66 (a lock holder wedges later launches — :412, true: the holder
  blocks LOCK_EX|LOCK_NB at :316 → wait, not spawn).
- FLIP (second synthesis-side flip of this audit; first was app.py
  :684, dispatch 7 task 1): the subagent's F1 [W][Low] on p5:65 ("the
  close_fds=True default is not set in code; if Python's default ever
  changed the doc would mislead") is RULED OUT — the claim is TRUE of
  the runtime: the venv Python 3.12.3 `subprocess.Popen.__init__`
  signature carries an explicit `close_fds=True` default (verified
  in-venv via inspect.signature); `popen_kwargs` (:415–421) does not set
  it; `_default_spawn` (:183–186) passes `**popen_kwargs` to
  `subprocess.Popen` (:186). No docs-vs-code drift today; the F1
  rationale is speculative future drift, which the method excludes ("do
  not invent issues the lead does not point at").
- Rejects artifact (recorded per the task brief, not a gap): the 693
  not_json fragments of the p5 rejects file reconstruct to EXACTLY the
  76 kept objects PLUS one malformed object lost to line-split recovery
  (source line 264, the spawn_cmd-default claim — unescaped quotes broke
  the JSON; its verdict was "consistent"). Verified TRUE by synthesis:
  :258 `spawn_cmd: list[str] | None = None`, :270 `cmd = list(spawn_cmd)
  if spawn_cmd is not None else ["pare-daemon"]`. Not a lead, not a
  finding.
- Quote check (synthesis, mechanical over all 76 input lines,
  whitespace-normalized single-line + up-to-7-line span containment):
  0 mismatches.
- Synthesis re-adjudication: the 1 subagent CONFIRMED (F1) flipped to
  ruled out; spot-checks (own ranged reads, all rulings hold): reap
  escalation (:508–539 — p5:24–27, :71–76), flock non-blocking +
  finally release/close on all paths (:309–333 — p5:11/12/23),
  _read_pipe_head non-blocking + 4096 cap (:201–222, :73 — p5:19,
  :48/49), _bound_in_kernel 7-column split + fail-closed None
  (:126–148 — p5:37/38, :40–43), lock path + _LOCK_NAME ("pare-spawn.
  lock") (:299–304, :75 — p5:54), close_fds chain (:183–186, :410–421 —
  p5:64/65). A2 (uart.py) and uart.py's adjudicated p4 guards
  (:236–240, :390–391, :466–478) were NOT re-filed.
scripts/smoke_worker_commands.py (dispatch 15, task 1/2 — 31 leads:
p1:1-8, p2:1-23; report
docs/audit/qwen/verified/scripts_smoke_worker_commands.1.verified.md,
written by the subagent itself — second non-denied write of the audit —
then corrected by synthesis after spot-checks): 30 ruled out → 1 confirmed
(Q1, the first Q-category finding of the audit).

- Module character: an asyncio smoke EXECUTION (module docstring: "Not a
  test — an execution"). main() :213–253 spawns the REAL pare-daemon via
  Popen (:218, stdout/stderr → a temp log file :216–217),
  `asyncio.run(wait_for_socket(...))` :226, `asyncio.run(run_checks(cfg))`
  :228, and a guaranteed SIGTERM→SIGKILL termination in `finally`
  :232–250. run_checks :79–210 drives 8 numbered wire-protocol sections
  over agent_core's DaemonConnection (imported :35, connected :81–82,
  closed in `finally` :208–209). Linear script: zero create_task in the
  file — all 16 p2-B leads are the mislabeled-plain-await sub-flavor
  (judge the quote, not the label).
- p1 (8): every wait bounded. SOCKET_WAIT_TIMEOUT=15.0 (:39) is the
  constant; wait_for_socket is a deadline loop :60–61 with a 20×0.1 s
  inner connect-probe :66–73 (max 2 s); the expiry TimeoutError :76 is
  caught by main's `except Exception` :229; `proc.wait(timeout=10)` :237
  has TimeoutExpired caught :238 escalating to SIGKILL;
  `proc.wait(timeout=5)` :240 is the one unguarded wait — Q1.
- Q1 [Q][Low] (synthesis CONFIRMED on re-adjudication, evidence refined):
  the post-SIGKILL `proc.wait(timeout=5)` :240 sits in main's `finally`
  :232 inside the `except subprocess.TimeoutExpired` handler :238 with NO
  nested try — a TimeoutExpired there propagates out of main, skipping
  `logf.close()` :241, the daemon-log print :242–246, and
  `os.remove(log_path)` :248 → the temp log leaks and the operator loses
  the printed daemon output in exactly the run where the daemon
  misbehaved (contents survive in the leaked file — the interpreter
  shutdown flush backstops the skipped close). Trigger = child not exiting
  within 5 s of SIGKILL (uninterruptible kernel state / host wedge — rare,
  not live misbehavior). In-repo asymmetry: `_terminate_child`
  (daemon_lifecycle.py:492–495, adjudicated dispatch 14) swallows the
  final post-SIGKILL TimeoutExpired (`pass`); this finally does not.
  Same class as A1/A2 (defensive gap, Low, no live misbehavior).
- p2-A (all 6): the probe `except (ConnectionRefusedError,
  FileNotFoundError)` :72 is intentional retry bounded by the deadline;
  `finally` :208 standard cleanup; `except Exception` :229 prints +
  ok=False (operator-visible); `finally` :232 the guaranteed termination;
  TimeoutExpired :238 designed escalation; OSError :249 best-effort
  removal of the script's own temp log.
- p2-C:218 ruled out: Popen result kept in `proc`, checked via
  poll/signal/wait :234–240 — not fire-and-forget.
- Synthesis observation (recorded, NOT a lead, no finding): the probe
  early-return :74 (socket exists but 20 connect probes refused → returns
  success) can only cause a FALSE NEGATIVE — the real gate is
  run_checks' own `conn.connect()` :82, whose failure fails loudly via
  :229; no check can spuriously PASS. A slow host gets a spurious
  failure, not a spurious pass. No lead points at :74.
- The subagent's RETURN miscounted the p2 split ("22 p2-A + 18 p2-B"; the
  input has 6 A / 16 B / 1 C; its total "30 ruled out" was correct and its
  per-lead report lines cover all 31 exactly) — 7th recorded miscount
  instance (standing count rule).
- Synthesis spot-checks (6 groups, own ranged reads, all rulings hold):
  p2-A:72 + the probe loop (:59–76), p2-A:249 (:247–250), p2-C:218
  (:218–221 + :234–240), p1:73/75 (:59–76), p2-B:226/228 (:225–228),
  p1:237 + p2-A:238 (:234–240).
scripts/smoke_worker_commands.py (dispatch 15, task 2/2 — 46 leads:
p4:1-23, p5:1-23; report
docs/audit/qwen/verified/scripts_smoke_worker_commands.2.verified.md,
persisted by synthesis — third denied write; the full report was
returned in RETURN and persisted verbatim in substance): 0 confirmed,
46 ruled out. **FILE NOW FULLY ADJUDICATED — 77 leads across tasks 1–2
(31 + 46); Q1 its only finding (zero W findings anywhere in the file).**

- p5:1–23 verdicts (measured mechanically over the input lines,
  canonical): consistent=17, cannot_tell_from_this_file=6 (src :3, :16,
  :97, :198, :199, :200), contradicted=0. The subagent's RETURN matched
  the measurement — no miscount this dispatch. Of the 6 cannot_tell, 5
  RESOLVED to consistent by synthesis cross-file ranged reads, 1
  remains:
  - p5:1 (src :3): /worker and /health are CommandMessage paths →
    handle_command (pare/agent.py:557–564, delegates to
    command_registry), never handle_chat; already adjudicated in the
    agent.py dispatch (pare_agent.4.verified.md).
  - p5:20 (src :97): the tool column is rendered from live
    `mgr.status()` (pare/commands/worker.py:154, :160
    `str(s.tool_count)`); the script reads that live column at
    :102–103 rather than hardcoding.
  - p5:21/22 (src :198/199): worker.py:165 "last error" column +
    :168–175 comment — eight columns under render_table's 100-char
    budget clip it to the error's class (p5:22 is the same sentence).
  - p5:23 (src :200): worker.py:176–180 appends the full `{name}:
    {err}` footer below the table — the only place the un-clipped error
    (binary path) appears in /worker list; matches the script's
    :204–207 assertion. ("Task 4" is a design-doc label; the
    substantive claim is verified.)
  - p5:14 (src :16) REMAINS cannot_tell: "needs an inference server and
    a human reading the transcript" is Task 8 brief design intent;
    nothing in the codebase proves or contradicts it.
- p4 (23, all ruled out; group lines as in the report): :81 (
  DaemonConnection constructor), :215 (dict copy), :216 (os.path.join) —
  local construction, zero I/O at the quoted line; the 12 wire calls
  (:82, :85, :108, :118, :127, :134, :157, :162, :172, :181, :190,
  :194) plus the real workers.yaml read :203 — failure escapes
  asyncio.run :228 → except :229 → ok=False → loud non-zero exit, by
  design for a smoke execution; :209 conn.close() in run_checks'
  finally :208 — close() is idempotent and swallows wait_closed errors
  internally (agent_core/client.py:71–80); :214/:217 pre-try (try
  starts :225) → direct loud traceback out of main (group-line fix vs
  the subagent's "via :229"); :218 Popen of the real daemon is the
  by-design effect (result checked via poll/signal/wait :234–240; a
  Popen failure is pre-try → loud traceback, no daemon started); :226
  asyncio.run(wait_for_socket) bounded (15 s, :39), TimeoutError caught
  :229; :242 reading the script's own temp log — a failure there still
  escapes main loudly (residue same best-effort class as Q1); :248
  os.remove guarded by except OSError :249. 16 of the 18 `file_read`
  kind labels mislabeled (judge the quote, not the kind); the
  subagent's note that :203 is a mislabel was CORRECTED by synthesis —
  a file-path-string target is correct for a real file read.
- Rejects artifact (recorded per the template, not a gap): the 207
  not_json fragments of p5_claims__scripts_smoke_worker_commands.rejects.
  jsonl (known line-split artifact class, cf. daemon_lifecycle's 693)
  reconstruct via recover_fragments.py to EXACTLY the 23 kept objects —
  0 lost, 0 gate failures (run by synthesis before dispatch).
- Quote check: this file's 46 leads are inside step-1's mechanical
  whole-inventory quote check (2165/2165 exact-line hits, 0 drift) — no
  re-verification needed.
- Synthesis spot-checks (own ranged reads, all rulings hold): p4:81/
  :215/:216 (:81, :215–216), p4:214/217/218 pre-try construction
  (:213–224), p4:209 (:208–210 + agent_core/client.py:71–80), p4:242/
  248 (:241–250), p5:16–19 termination claims (:225–253), p5:20/21/22/
  23 (worker.py:152–180, :165, :168–175, :176–180), p5:1
  (agent.py:557–569), p5:6–12 section presence (:84–207).
- worker.py internals are NOT re-filed (open dispatch; its
  `_render_list` was used only as chain context for this file's
  claims).

scripts/live_worker_lifecycle.py (dispatch 16, task 1/1 — 71 leads:
p1(1)+p2(3)+p3(39)+p4(14)+p5(14); report
docs/audit/qwen/verified/scripts_live_worker_lifecycle.1.verified.md,
persisted by synthesis after the 4th denied write): 0 findings, all 71
ruled out. FILE NOW FULLY ADJUDICATED (71 leads in a single task).

- Module character: a linear, single-task live-EXECUTION harness —
  "Not a test — an execution", `asyncio.run(main())` :168, no
  `create_task` anywhere, no other reader of any state. Every p3 write
  is a local/linear accumulation (the `ok &= check(...)` pattern) or a
  one-time setup; no concurrency or atomicity issue is possible here.
  Same class as smoke_worker_commands.py (whose Q1 is that file's only
  finding).
- p1:115 the bounded 50×0.1 s poll-wait for subprocess reaping
  (:112–116, `break` on death); intentional.
- p2: alive() OSError→False :46 is the liveness-probe result, a real
  consequence; the :77–82 duck-type-guard check catches the EXPECTED
  TypeError (handler records the success, the no-raise branch records
  the failure — not a swallow); tail `finally` :169–170 rmtree is
  guaranteed tempdir cleanup.
- p4: 14/14 by-design loud live effects or guarded cleanup — load/
  unload/reload results checked via res.ok :86/:109/:129; the ghost
  load :134 is the intentional failure-testing step (res.ok False /
  error_kind spawn_failed checked :135–136); close_all :142 followed by
  the :143–144 reap/connect checks; :149–150 read the script's own
  audit rows loud-on-failure; rmtree :170 ignore_errors-guarded. Kind-
  mislabels, instances #5–#7 of the standing p4 class: p4:27 `fs_query`
  → string-constant assignment, p4:63 `subprocess` → `WorkerSpec`
  construction, p4:147 `file_read` → `import` statement (judge the
  quote, not the kind).
- p5 (14): consistent=10, cannot_tell=4, contradicted=0 (measured over
  the kept jsonl, canonical; the subagent RETURN matched — no miscount).
  Cross-file resolutions (synthesis, own ranged reads): p5:28 TRUE —
  agent_core/workers/audit.py:28 `path = self._directory /
  f"audit-{_today_utc()}.jsonl"`, `_today_utc` :14–16 = UTC `%Y-%m-%d`
  (resolves the input cannot_tell); p5:4 TRUE — workers.yaml:79
  `command: …/.venv/bin/pare-static-mcp`, the same binary; p5:76 TRUE —
  manager.py:152 `if not callable(getattr(tool_pool,
  "emit_lifecycle", None))` → `raise TypeError` :161; p5:30 TRUE —
  exactly 3 successful loads (:85, :123, :127); the ghost load :134
  fails and emits no worker_loaded. Remaining cannot_tell (3): p5:3
  (the pytest suite's "toy stub" claim — a cross-file claim about the
  test suite), p5:7 (design claim — "the worker lifecycle never touches
  the model"; the static worker is a local stdio binary with no model
  endpoint, workers.yaml:78–83, but the claim is about the suite),
  p5:58 (external plan reference — "hardware is declared by plan 2's
  Task 2, which has not run"; STALE: `hardware` IS now declared at
  workers.yaml:115 but as a networked streamable_http worker,
  100.97.133.126:9102, unusable in this local "no inference server
  needed" script — the synthetic `ghost` stdio stand-in is the correct
  choice; comment rationale stale, behavior sound, no finding). These
  three do not block anything; they matter for the final dedup pass.
- Rejects artifact (recorded per the template, not a verification
  gap): the 180 not_json fragments of
  p5_claims__scripts_live_worker_lifecycle.rejects.jsonl reconstruct
  via recover_fragments.py (run by synthesis before dispatch) to 20
  objects: 14 EXACT duplicates of the 14 kept objects (0 appended — the
  kept set is fully accounted for) and 6 FAILED the check_object gate,
  all the same NEW sub-flavor of the line-split class: the multi-line
  emission dropped the literal leading `\n` inside each
  `print("\n<n>. …")` string, so the reconstructed quote no longer
  matches the source line exactly (e.g. reconstructed `print("5.
  unload — …")` vs source `print("\n5. unload — …")` :107). Not lost
  leads, not new leads.
- Mechanical quote check over all 71 leads: 71/71 exact hits, 0
  mismatches (whitespace-normalized single-line exact match, or up-to-
  7-line span containment).
- Synthesis re-adjudication (own ranged reads over all 171 lines plus
  the cross-file targets above): all 71 rulings hold, no flips.
- agent_core worker internals (audit.py, manager.py, workers.yaml) are
  used only as chain context for this file's claims; not re-filed.

bench/status_server.py (dispatch 17, task 1/1 — 68 leads:
p1(8)+p2(17)+p4(9)+p5(34); p3 = {"none": true}, zero p3 leads; report
docs/audit/qwen/verified/bench_status_server.1.verified.md, persisted by
synthesis after the 5th denied write): 1 finding (Q2 [Q][Low], the
subagent's F1), 66 ruled out. FILE NOW FULLY ADJUDICATED (68 leads in a
single task).

- Module character: a pure-stdlib synchronous HTTP status server for
  the Pi kiosk (ThreadingHTTPServer, main :644) plus the embedded kiosk
  page (JS :443–528). The probe pipeline (collect :354–394) runs
  probe_network → probe_arcticbase → probe_heartbeat →
  probe_workbench_exists in PROBE_ORDER (:46), each in its own
  try/except ProbeError; the only unguarded region in the whole probe
  set is probe_heartbeat's second fetch + parses (:180–:191) = Q2.
- Q2 [Q][Low] (filed; the subagent's F1): probe_heartbeat's second
  fetch (:186, `fetch(f"{wb}/objects/{oid}/content",
  timeout=PROBE_TIMEOUT)`) sits outside the try at :170 (which covers
  only the first fetch :171 → ProbeError :172–174); the parse sites
  :180 (`json.loads(body)`), :181 (`o["id"]` lookup), :189
  (`json.loads(body)`), :191 (`float(payload.get(...) or 180)`) are
  likewise unguarded. Sibling contrast: probe_arcticbase guards BOTH
  fetches (:129–134, :150–154); probe_workbench_exists guards its fetch
  (:250–254 → None). Escape (corrected by synthesis — the RETURN
  claimed "a generic 500"; there is NO HTTP response): http_fetch
  (:346–351) converts only HTTPError to a tuple and propagates
  transport errors (URLError for refusal/reset/request-phase timeout —
  urllib/request.py:1346–1347 wraps request-phase OSError as URLError;
  bare TimeoutError for a body-read timeout); a malformed payload
  raises JSONDecodeError/KeyError/TypeError/ValueError instead. None
  is a ProbeError, so collect's per-probe `except ProbeError`
  (:363/:371/:379/:386) and the unguarded `collect(...)` in do_GET
  (:585–586) both pass it through. Non-TimeoutError →
  socketserver.process_request_thread (:685–696) → handle_error
  (:372–383): traceback to stderr, connection closed, no response.
  Body-read TimeoutError → http.server.handle_one_request's `except
  TimeoutError` (:426, try :403 covers method() :424): log_error
  (log_message overridden to a no-op at :620–621) + close_connection —
  again no response. Kiosk consequence: fetch('/status.json') :453
  rejects → catch :487–494 paints "LOCAL STATUS SERVICE NOT ANSWERING
  (pare-bench-status)" :491–492 — a remote transient or malformed
  heartbeat payload is misattributed to local-service death, inverting
  the distinction the page exists to preserve (docstring :5–10). Only
  the per-request thread dies (ThreadingHTTPServer :644; the kiosk's
  10 s poll :527 recovers). No data loss; same defensive-gap class as
  A1/A2/Q1. No test pins :186 (tests/test_bench_status.py `_hb_fetch`
  :147–155 never raises on the content URL; the sibling pin
  test_a_refused_connection_is_an_arcticbase_failure :118–122 covers
  probe_arcticbase only).
- p1 (7 of 8 ruled out; p1:186 → Q2): :131/:151 guarded :132–134 /
  :152–154 → ProbeError; :171 guarded :172–174 → ProbeError; :252
  guarded :253–254 → None (unknown is not absent, docstring :247–248);
  :342 guard-at-caller (probe_network :87–105 → ProbeError,
  CalledProcessError carries stderr); :348 by design (http_fetch
  propagates transport errors; converts only HTTPError; every caller
  except the Q2 region guards); :568 guarded by do_POST's `except
  Exception` :604–609 → 500 with stderr detail.
- p2 (17/17, all part A, all by design): :74 → None (unparseable Date =
  no server clock → "age unknown" :194–197); :89 FileNotFoundError →
  ProbeError with remediation; :91 CalledProcessError → ProbeError
  carrying stderr; :103/:108 → ProbeError; :132/:152/:172 → ProbeError
  with diagnostic; :139 version "?" best-effort (the health endpoint
  answered); :253 → None (docstring :247–248); :334 _parse_iso → None
  (bad ts = "age unknown", same clock discipline); :350 HTTPError →
  tuple (the 404-vs-transport design decision); :363/:371/:379
  stop-at-first-failure (PROBE_ORDER :46); :386 record (the optional
  workbench_exists check :389–391 still runs after it); :606 → 500
  with stderr detail (surface, don't swallow).
- p4 (8 of 9 ruled out; p4:186 → Q2): :88 guarded :87–105; :130/:151/
  :171 guarded; :251 → None; :342 guard-at-caller :87–105 (the row's
  `failure_handled_here: "no"` is correct); :348 by design (transport
  errors propagate to callers); :567 guarded by do_POST :604–609 → 500
  with stderr. p4:186's `failure_handled_here: "yes"` is a mislabel
  (absorbed into Q2).
- p5 (34): consistent=29, cannot_tell=5, contradicted=0 (measured over
  the kept jsonl, canonical; the subagent RETURN reported 26/5/0 —
  summing to 31, not 34 — 8th recorded RETURN miscount; its "Ruled
  out: 65" is also internally inconsistent — 66 is correct). The 5
  cannot_tell: p5:554/p5:557 = browser/HTTP-spec Origin behavior (not
  verifiable in-file; the `origin == ALLOWED_ORIGIN` check :560 is
  consistent with it); p5:558 = design intent (status server and kiosk
  both run as `pare` — bench/systemd/pare-bench-kiosk.service:37
  User=pare); p5:577 = cross-project ArcticBase claim, corroborated
  in-repo by the kiosk unit comment :62–64 citing §8.3; p5:578 =
  corroborated by the kiosk unit's --incognito flag
  (pare-bench-kiosk.service:67).
- Rejects artifact (recorded per the template, not a verification
  gap): p5_claims__bench_status_server.rejects.jsonl = 9 rows, all
  quote_mismatch (the known multi-line-docstring-quote artifact class).
  The row at source line 16 (claim "There are five probe candidates.",
  verdict "contradicted" vs the 4-element PROBE_ORDER :46) is a FALSE
  within-file-boundary contradiction, RESOLVED: spec §10
  (docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md:
  487–490 — "When something does not arrive there are five
  candidates: tailnet, ArcticBase, daemon, worker, drive" — five
  diagnostic categories, not five probes). Not a lead. The p1/p2/p3/p4
  rejects files are empty (0 rows).
- The RETURN's F2 ("p1 on_expiry claims misleading") and F3 ("p4
  failure_handled_here misattributes handling") are meta-observations
  about the inventory pass's labels, not code findings — demoted to the
  report's Notes; the underlying leads are ruled out above (judge the
  quote, not the label).
- PROBE_TIMEOUT = 3.0 (:57, rationale comment :56) is a design note;
  not re-filed.
- Pure-stdlib synchronous file running on the Pi (not this host) —
  live-process checks N/A; the escape path verified against the
  installed stdlib at /usr/lib/python3.12 (http/server.py:395–430;
  socketserver.py:372–383 and :685–696; urllib/request.py:1342–1351).
- Known evcheck artifact: one off-by-one evidence_line in the p5 input
  (row for source line 356, first claim: cites 361 where the text sits
  at :362) — noted in notes.md Inventory quality; the lead is sound.
- Mechanical quote check over all 68 leads at dispatch time: 68/68
  hits, 0 mismatches (whitespace-normalized single-line exact match, or
  up-to-7-line span containment).
- Synthesis re-adjudication (own ranged reads over all cited regions):
  Q2 confirmed with the corrected mechanism and widened region; F2/F3
  demoted; all 66 ruled-out rulings hold — no flips.

pare/tui/panes/base.py (dispatch 18, task 1/1 — 56 leads:
p1(11)+p2(4)+p3(28)+p5(13); p4 = {"none": true}, zero p4 leads; report
docs/audit/qwen/verified/pare_tui_panes_base.1.verified.md, persisted by
synthesis after the 6th denied write): 0 findings, all 56 ruled out. FILE
NOW FULLY ADJUDICATED (56 leads in a single task).

- Module character: Textual TUI pane base (Pane :35–:218) + dock
  (PaneDock :221–:284), built only against the ConsoleSource Protocol
  (:32). Pane owns one source, its cursor, and ONE set_interval timer;
  the connect-retry chain is _poll_tick :178 → (_attach_failed set?
  _retry_attach :184 : advance :118) → on failure _fail :136 /
  _fail_attach :142 → _backoff :152 (min(interval*2, max_backoff)) →
  _reschedule :165 (stop old timer, set_interval :176) → next tick; on
  success _succeed :157 (restore normal interval :161–:162).
  set_interval callbacks fire on Textual's single-threaded event loop,
  so ticks run sequentially and there is no within-pane concurrency.
- p1 (11 of 11 ruled out): 7 of the 11 are MISLABELED "timeout" —
  :67/:68 are constructor default parameters (DEFAULT_POLL_INTERVAL /
  DEFAULT_MAX_BACKOFF :60–:61) and :113/:155/:162/:176/:197 are
  _reschedule calls that REPLACE the timer at a new interval
  (non-blocking; nothing can "time out" or "expire" and lose work).
  The 4 "event_wait" leads are genuine awaits, all properly wrapped:
  :108 (on_mount) in try/except Exception :107–:112 → _attach_failed,
  _fail_attach, return; :116 (attach :115) is pass-through
  `return await self.source.attach()` — the callers (on_mount :107,
  _retry_attach :190) wrap it; :129 (advance) in try/except Exception
  :128–:132 → _fail, on_error, _backoff, return None; :191
  (_retry_attach) in try/except Exception :190–:195 → same pattern as
  on_mount.
- p2 (4 of 4 ruled out, all part A): :109, :130, :192 — all three
  `except Exception` are deliberate spec-I3 design, documented in the
  docstrings (:103–:105 "it never escapes to the app", :121–:126
  "Never raises", :185–:189 retry semantics); a source failure is
  rendered in place (on_error / on_attach_error) and retried with
  bounded backoff on THIS pane's own timer only. :282 `except
  ValueError` — defensive focus fallback in _cycle_focus :276–:284:
  current focus not in _panes → index() raises → index = -1 (forward)
  or 0 (back) so the modulo still lands on a valid pane.
- p3 (28 of 28 ruled out): :75–:94, :241 — constructor __init__
  assignments (no concurrency); :108/:191 — assignments AFTER the
  await, not read-modify-write of the same field (session initialized
  None at :78, read only at :216/:218); :110/:193/:196 — sync
  assignments in/after exception handlers; :137–:138, :147–:148,
  :158–:160, :175–:176 — sync methods, sequential writes, no awaits;
  :256/:265 — _panes.append/.remove in single-path methods. All
  event-loop safe (no await between a read and a write of the same
  field anywhere).
- p5 (13): consistent=13, cannot_tell=0, contradicted=0 (measured over
  the kept jsonl, canonical; the subagent RETURN matched exactly —
  no miscount this dispatch). All 13 claims are internal to the file
  (on_mount attaches once then polls at the normal interval; advance
  reads from self.cursor and applies the slice; _reschedule replaces
  the poll timer; PaneDock mounts/lays out/focus-cycles; add_pane /
  remove_pane mount/unmount at runtime) — no cross-file
  chain-following needed.
- p5 rejects artifact (recorded per the template, not a verification
  gap): p5_claims__pare_tui_panes_base.rejects.jsonl = 612 not_json
  fragments. Reconstructed BEFORE dispatch via recover_fragments.py:
  612 fragments → 68 objects → 13 EXACT duplicates of the 13 kept rows
  + 55 gate failures; all 55 verified as the known line-split
  artifact class (quotes genuine, within ≤7-line spans, line numbers
  point elsewhere). Zero new or lost leads — the p5 count of 13 is
  confirmed. The p1/p2/p3/p4 rejects files are empty.
- Mechanical quote check over all 56 kept leads at dispatch time:
  56/56 hits, 0 mismatches (whitespace-normalized single-line exact
  match, or up-to-7-line span containment).
- Synthesis re-adjudication (own full read of all 284 lines; spot-
  checks :63–:94, :107–:113, :118–:134, :165–:197, :244–:284): 0
  subagent CONFIRMEDs to re-adjudicate; all 56 ruled-out rulings hold
  — no flips.
- Context for later dispatches (esp. pare/tui/sources/base.py p5(1) and
  pare/tui/session.py): base.py adjudicates in-file the retry chain
  (_poll_tick → _retry_attach → _fail_attach → _backoff → _reschedule
  :165–:197), the timer replacement :173–:176 → await self.advance()
  :182, and Pane.send :213–:218 (RuntimeError if not can_send or no
  session, else `await self.source.send(self.session, data)`); the
  uart.py/app.py cross-file resolutions earlier in this file remain
  valid.

pare/commands/health.py (dispatch 19, task 1/1 — 50 leads:
p1(3)+p2(5)+p4(2)+p5(40); p3 = {"none": true}, zero p3 leads; report
docs/audit/qwen/verified/pare_commands_health.1.verified.md, persisted
by synthesis after the 7th denied write): W1 filed (the first W of the
audit — see Confirmed findings), 49 ruled out. FILE NOW FULLY
ADJUDICATED (50 leads in a single task).

- Module character: the /health status command (Health.run :26–43) —
  pure reporting, no state writes; four line-builder helpers
  (_arcticbase_lines :46–77, _project_line :80–99, _heartbeat_line
  :102–117, _artifact_root_lines :130–151, _worker_lines :154–188).
  The single external effect is the probe: `ArcticBaseClient.health`
  (arcticbase.py:104–108) via `asyncio.to_thread` (:61), bounded by the
  deliberate 2.0 s `_PROBE_TIMEOUT` (:16, rationale :13–15 — "Short on
  purpose").
- p1 (3 of 3 ruled out): :16 `_PROBE_TIMEOUT = 2.0` — deliberate
  (:13–15) and bounded: the timeout is enforced at arcticbase.py:94
  (`urlopen(req, timeout=self._timeout)`); expiry → `Unreachable`
  (arcticbase.py:99–100) → handled at health.py:65. :59 the
  `ArcticBaseClient(...)` construction does no I/O (the constructor,
  arcticbase.py:70–74, is rstrip-only; nothing can expire at
  construction — the row's `on_expiry: "not caught in this function"`
  is a label artifact: expiry surfaces later through `client.health`
  into the :60–73 try). :61 the `await asyncio.to_thread(client.health)`
  wait is bounded by the arcticbase.py:94 socket timeout; every failure
  mode is caught :63/:65/:67.
- p2 (5 of 5 ruled out, all part A): :63 — the handler IS reachable
  (W1: a slash-only URL reaches it); the corrected ruling is
  "defensive handler for a near-impossible state; informative (:64),
  not silent" — the defect is the comment, filed as W1, not the
  handler. :65 by design — `Unreachable` (arcticbase.py:100) /
  `PublishFailed` (arcticbase.py:107) etc. → the informative
  "UNREACHABLE — {exc}" line :66. :67 deliberately broad, documented
  :68–72 (the malformed-URL ValueError rationale; a status command
  degrades to a bad line, never a traceback). :94 expected fact, not an
  error — `NoProjectError` (project_slug.py:49, subclass of
  `ProjectSlugError` at project_slug.py:45) is raised at
  project_slug.py:145–148 when the walk-up finds no marker; the
  rationale :95–97, the informative line :98. :125 documented
  best-effort — the docstring :121 ("Never guesses: an unparseable
  stamp says nothing") and the `return ""` :126.
- p4 (2 of 2 ruled out): :61 (kind http) guarded — the call sits
  inside the :60–73 try; every failure mode handled :63/:65/:67; the
  row's `failure_handled_here: "yes"` is correct. :93 (kind fs_query)
  `Path.home()` — an environment lookup (os.environ HOME, pwd
  fallback), no I/O, no external effect; its only theoretical raise
  (HOME unset AND no pwd entry → RuntimeError) is unreachable in the
  daemon context (HOME is set for the systemd user service) and would
  in any case not be caught (the :90–98 except is
  ProjectSlugError-specific) — the ruling holds independently on "no
  external effect"; the row's `failure_handled_here: "no"` is a
  mislabel of a non-effect (the p4 kind-mislabel class again).
- p5 (40): consistent=23, cannot_tell=17, contradicted=0 (measured
  over the kept jsonl, canonical; the subagent RETURN matched exactly —
  no miscount this dispatch). One consistent lead overturned by
  synthesis: p5:10 (source :63, the "cannot happen" claim) — the
  within-file evidence (:55) was true and incomplete; chain-following
  into arcticbase.py (the :72 rstrip, the :79–85 raise) falsifies the
  comment → W1. The 17 cannot_tell are operator-habit / history /
  design-intent / cross-file-spec claims (source lines 13–15, 70–72,
  83, 96–97, 110, 136–137, 157–158, 160–162); the :136–137 "worker
  bench_status tool does not exist yet" is corroborated in-repo (no
  worker-side bench_status tool — the only bench_status component is
  the Pi-local status server, bench/status_server.py, dispatch 17 — a
  different component; tests/test_health_arcticbase.py:107 only pins
  health.py's wording).
- p5 rejects artifact (recorded per the template, not a verification
  gap): p5_claims__pare_commands_health.rejects.jsonl = 2 rows, both
  quote_mismatch — the docstring-tail flavor (the quotes end at the
  closing `"""` of a multi-line docstring: `beating."""` at src :51
  and `away from the bench."""` at src :84). Both claim families are
  covered by kept rows (the :51 row = the three-separable-facts claim,
  kept consistent at :49/:50; the :84 row = the :83 claim, kept
  cannot_tell). Not lost leads. The p1/p2/p3/p4 rejects files are
  empty (0 rows).
- Known evcheck artifact: the p5:133 row's evidence_line is 134 while
  the cited text sits at :133 (one line off — EV-134 in notes.md
  Inventory quality); the lead is sound.
- Mechanical quote check over all 50 kept leads at dispatch time:
  50/50 hits, 0 mismatches (whitespace-normalized single-line exact
  match, or up-to-7-line span containment).
- Synthesis re-adjudication (own full re-read of all 188 lines of
  health.py — every p1/p2/p4/p5 in-file cite verified — plus
  arcticbase.py:40–149 and project_slug.py all 148 lines): W1
  confirmed; all 49 ruled-out rulings hold — no flips.
- Context for later dispatches: pare/project_slug.py (20/52) sees the
  :94 ruling above (NoProjectError is the expected no-project fact,
  raised at project_slug.py:145–148); pare/arcticbase.py (21/52) sees
  W1 via the Confirmed-findings section — the :72 no-raise rstrip and
  the :79–85 `_api` raise are the mechanism.

pare/project_slug.py (dispatch 20, task 1/1 — 49 leads:
p2(2)+p4(4)+p5(43); p1 = p3 = {"none": true}, zero leads there; report
docs/audit/qwen/verified/pare_project_slug.1.verified.md, written by
the subagent itself — 3rd non-denied write of the audit): 0 findings,
all 49 ruled out. FILE NOW FULLY ADJUDICATED (49 leads in a single
task; 10th file).

- Module character: the project-slug identity layer (spec §5.2) —
  "derived once, then stored": `derive_slug` (:65–82, pure — sha256 of
  `os.fsencode(str(resolved))` [:8] + sanitized basename, :74–76),
  `read_or_create_slug` (:85–109, O_EXCL create + re-read on
  FileExistsError), `_read_stored` (:112–126, None if absent,
  InvalidStoredSlugError if the stored value fails the regex),
  `resolve_project_slug` (:129–148, walk-up + NoProjectError). The
  regex `ARCTIC_BASE_SLUG_RE = \A[a-z0-9][a-z0-9_-]{0,63}\Z` (:38)
  mirrors ArcticBase's byte-level rule (backend/.../storage/
  filesystem.py:54 — external codebase, not in-repo), the strictest of
  the three consumers.
- p2 (2 of 2 ruled out, both part A): :101 `except FileExistsError` —
  re-reads the existing file via `_read_stored` (:102) and returns it;
  raises InvalidStoredSlugError (:104–105) only when the re-read
  yields None (the "appeared while deriving and is unreadable" case —
  comment :98–99). :116 `except FileNotFoundError` — returns None for
  an absent file; only FileNotFoundError is caught, other OS errors
  propagate.
- p4 (4 of 4 ruled out): :100 the `os.open(..., O_WRONLY|O_CREAT|
  O_EXCL, 0o600)` is guarded by the try/except FileExistsError at :101
  (failure handled here — the race loser returns the winner's file).
  :108 the unguarded `fh.write` is correct — a failure there is a
  system-level error (disk full) that should propagate for a critical
  metadata file; retries are safe: the slug is deterministic (sha256 of
  the resolved path, :74), so re-derivation after an absent file
  converges, and a stored value the regex rejects raises the actionable
  InvalidStoredSlugError (:123–125, "Fix the file or delete it to
  re-derive"). :115 `read_text` is guarded by the except
  FileNotFoundError at :116; other OS errors (PermissionError)
  correctly propagate. :143 `(d / marker).is_dir()` — `Path.is_dir()`
  returns False on a nonexistent path (mechanically verified) and
  swallows most errors to False, so the walk's stop conditions (:141)
  are robust; a real OS failure would be a serious issue that should
  propagate.
- p5 (43): consistent=32, cannot_tell=11, contradicted=0 (measured
  over the kept jsonl, canonical — the subagent RETURN matched, no
  verdict miscount; its "Ruled out: 6" total was the 9th recorded
  RETURN miscount — it counted only the 6 non-p5 leads, the report's
  Ruled-out section covers all 49). Synthesis resolutions: (a) p5:3
  (source :15, "resolve_capture_db falls back to a per-CLI-launch path
  outside a project") and p5:41 (source :133, "the walk mirrors
  agent_core's resolve_capture_db") resolved TRUE — own full read of
  the 20-line agent_core/capture/project.py: the walk
  (project.py:14–16, `for d in [cwd, *cwd.parents]` + `if d == home or
  d == d.parent: break`) is shape-identical to project_slug.py:140–142,
  and the fallback IS a per-launch path under xdg_state keyed by
  channel_id (project.py:9–10 docstring, :19 `xdg_state/captures/
  {channel_id}.db`) — which also cross-file confirms the
  in-file-consistent rows p5:42/43 (source :133/:134 — the $HOME
  ceiling and filesystem-root stop) and the docstring's "always resolve
  to the same project" (:133–136); (b) Python-semantics claims
  mechanically verified TRUE: p5:8 (source :31 — unanchored `re.match`
  accepts "proj/../../etc": True), p5:10 (source :33 — "evil\n" passes
  `$`: True, passes `\Z`: False), p5:11 (source :35 — `re.IGNORECASE`
  `[a-z]` matches U+212A: True and U+0130: True; without the flag:
  False). Remaining cannot_tell (6), all external: p5:4 (source :16 —
  per-launch new-workbench consequence, workbench behavior), p5:12
  (source :36 — "the byte-level rule ArcticBase actually applies" —
  the external backend codebase, backend/.../storage/filesystem.py:54),
  p5:24 (source :69 — shared workbench/artifact-dir consequence),
  p5:26 (source :79 — ArcticBase publish-time reject), p5:38/39 (source
  :120/:121 — repaired-slug / wrong-project-publish consequences).
- W1 cite re-verified intact (the must-not-revert rule): the full read
  confirms ProjectSlugError at :45, NoProjectError at :49 (docstring
  "Never resolved to a default" :50), raised at :145–148 — the
  dispatch-19 corrected cite stands.
- p5 rejects artifact (recorded per the template, not a verification
  gap): p5_claims__pare_project_slug.rejects.jsonl = 2 rows, both
  quote_mismatch — the docstring-tail flavor (fragments of the
  resolve_project_slug docstring at source :134–135). Their claim
  family (slug/capture-store same-project resolution; the
  disagreement consequence) is covered by kept rows 41–43 (source
  :133–134) plus the in-file substance verified in (a) above. Not lost
  leads. The p1/p2/p3/p4 rejects files are empty (0 rows).
- Mechanical quote check over all 49 kept leads at dispatch time:
  49/49 hits, 0 mismatches (whitespace-normalized single-line exact
  match, or up-to-7-line span containment; script
  /tmp/opencode/pare-audit/quote_check_slug20.py).
- Synthesis re-adjudication (own full re-read of all 148 lines of
  project_slug.py + all 20 lines of agent_core/capture/project.py +
  mechanical re-runs of the Python-semantics claims): all 49 rulings
  hold — no flips, no CONFIRMEDs to re-adjudicate.
- Context for later dispatches: (1) pare/arcticbase.py (21/52) sees
  W1 via the Confirmed-findings section — the :72 no-raise rstrip and
  the :79–85 `_api` raise are the mechanism (already recorded in the
  W1 entry); this dispatch adds nothing new about arcticbase.py.
  (2) agent_core/capture/project.py is now FULLY ADJUDICATED (20
  lines): the resolve_capture_db walk ($HOME ceiling :15,
  filesystem-root stop :15, marker check :17) AND the per-launch
  fallback (project.py:19, keyed by channel_id) are both settled —
  future dispatches citing either (e.g. pare/capture_store.py, 23/52)
  may treat the fallback as established: it is per-launch-keyed
  (channel_id), not per-cwd.

pare/arcticbase.py (dispatch 21, task 1/1 — 47 leads:
p1(3)+p2(2)+p4(12)+p5(30); p3 = {"none": true}, zero leads there; report
docs/audit/qwen/verified/pare_arcticbase.1.verified.md, persisted by
synthesis after the 8th denied write): 0 findings, all 47 ruled out.
FILE NOW FULLY ADJUDICATED (47 leads in a single task; 11th file).

- Module character: synchronous, stdlib-only urllib HTTP client for the
  ArcticBase artifact store, called via asyncio.to_thread (health.py:61
  probe; agent.py's publish path). ONE network effect: the urlopen at
  :94, guarded by try :93–100 (HTTPError → (e.code, e.read())
  :96–98 — "An HTTP error is an answer, not a failure to reach" :97;
  URLError/OSError → Unreachable :99–100). Every in-file caller checks
  status and raises PublishFailed on the unexpected one (health
  :106–107, ensure_workbench :126–127, publish :158–160/:166–169,
  upsert :188–190/:198–201); the top-level callers catch
  ArcticBaseError/OSError (health.py:60–73, agent.py:910–914
  "Reported, never raised").
- p1 (3/3 ruled out): :71 the constructor default `timeout: float =
  5.0` — a default parameter, not a live wait (the dispatch-18 base.py
  class; the row's `on_expiry: "not caught in this function"` is a
  label artifact — expiry IS handled by this file's own :99 except);
  :94 the bounded socket timeout (default 5.0 s) → Unreachable on
  expiry; :99 the `except (URLError, OSError)` line mislabeled kind
  "timeout" (p1 except-line mislabeled-timeout class).
- p2 (2/2 ruled out, both part A): :96 the HTTPError handler returns
  (e.code, e.read()) — by design, the caller's status check decides
  (the :97 comment); :99 converts URLError/OSError into Unreachable —
  a typed re-raise, not a swallow.
- p4 (12/12 ruled out): :42 the `_URL_ENV = "PARE_ARCTICBASE_URL"`
  constant assignment mislabeled env_read — the file NEVER reads
  os.environ (the constant appears only in the :84 error-message
  string) — p4 kind-mislabel instance #8; :90 Request construction —
  zero I/O (the effect is the urlopen :94); the 7 `_request` call
  sites (:105/:116/:120/:155/:163/:187/:195) — the single guarded
  network effect; failures surface as Unreachable or PublishFailed,
  never silently.
- p5 (30): measured over the kept jsonl (canonical): 30 consistent /
  0 contradicted / 0 cannot_tell — the subagent RETURN matched exactly
  (no verdict miscount). All intra-file; each verified by the
  synthesis full re-read: the :39 data-model claim (two-call publish
  :155/:163), the :46 hierarchy claim (5 subclasses :49/:53/:57/:61/
  :65 of ArcticBaseError :45), the :50 no-localhost-default claim
  (:79–85 + the :80 comment), the :62 local-precheck claim (publish
  :151 before :155; upsert :186 before :187; raise :142), the :111
  ensure_workbench claim (:117–118/:122–123), the :113 409-as-success
  claim (:124–125), the :130 no-drift claim (:151/:186), the :150
  two-call/oid claim (POST :155–157, PUT :163–165, id :161, return
  :170), the :173 create-or-replace claim (:193–194/:195–197/:202),
  the :176–177 mint-vs-replace claims, the :181 title-match claim
  (:191–192), the :205 always-md claim (:207 kind="md" hardcoded), the
  :211 descriptor claim (:212–213 kind="file" + json.dumps
  indent=2 sort_keys=True).
- The 7 p5 rejects rows (all quote_mismatch) are multi-line docstring
  fragments: module docstring :9 ×1, :15 ×1, :23 ×4; the
  publish_report docstring tail :205 ×1 — NOT lost leads (the
  no-executable family is verified in code — :131 allowlist + the
  hardcoded kinds :207 md / :212–213 file; the size family by kept
  rows p5:8–11 + the pre-write check :138–145; the server-side cap
  lines objects.py:151/:170–184/:313 are in the external ArcticBase
  codebase — cannot_tell from this repo; the :205 row is the same
  family as kept p5:29). The p1/p2/p3/p4 rejects files are empty (0
  rows).
- W1's mechanism was NOT re-filed: the :72 no-raise rstrip + the
  :79–85 `_api` raise were judged as W1's mechanism (see the W1
  Confirmed-findings entry).
- Mechanical quote check over all 47 kept leads (pre-dispatch):
  47/47 hits, 0 mismatches (4 offset warnings on the repeated line
  `status, raw = self._request(` are matcher false-positives — the
  line genuinely repeats at :105/:120/:155/:163/:187/:195).
- Synthesis re-adjudication: 0 subagent CONFIRMEDs to re-adjudicate;
  full re-read of all 213 lines + targeted spot-checks (p5:1, p5:2–6,
  p5:14, p5:28, p5:29–30, the p4:6–12 group, p2:1/p4:4, p4:1) — all
  hold, no flips; three Notes cites in the subagent's returned report
  corrected before persisting (rejects lines :23 ×4/:205, not
  :24/:205–206; repeated groups :150 ×3 and :173 ×4, not ×2).
- Context for later dispatches: scripts/smoke_networked_frida.py
  (22/52) and pare/capture_store.py (23/52) see this file fully
  settled — the one network effect is guarded at :93–100, every
  in-file caller converts an unexpected status to PublishFailed, and
  W1's mechanism lives at :72/:79–85 (do not re-file).

scripts/smoke_networked_frida.py (dispatch 22, task 1/1 — 47
leads: p1(3)+p2(2)+p3(21)+p4(11)+p5(10); report
docs/audit/qwen/verified/scripts_smoke_networked_frida.1.verified.md,
written by the subagent itself — 4th non-denied write; synthesis
fixed the title line — missing "p4" in the pass list): 1 finding
(Q3, below), 45 ruled out. FILE NOW FULLY ADJUDICATED (47 leads
in a single task; 12th file).

- Module character: 203-line async smoke harness — spins up a
  networked frida worker (WorkerSpec/WorkerManager), checks the
  device, polls 20 latency samples, checks liveness/status,
  round-trips MCP tools, unloads the worker. `main()` runs as one
  linear async task.

- p3 (21/21 ruled out): zero `create_task` (and no
  gather/TaskGroup) anywhere in the file — `main()` runs as one
  linear async task, so every p3 "concurrent" write (the
  `failures`/`samples`/`errors` local accumulators across awaits;
  the :22 `sys.path` insert and :26–27 `BUILTIN_TOOLS=[]` module
  writes) is a single-task read-modify-write with no second task
  to interleave. Same class as smoke_worker_commands.py and
  live_worker_lifecycle.py (both settled zero on this basis).

- p1 (3/3 ruled out): p1:53/p1:63 are constructor timeout
  ARGUMENTS (WorkerSpec :52–55, WorkerManager :62–63) — not
  waits, not loops; p1:167 the interactive `input()`
  (run_in_executor, by design — operator confirmation) is handled
  narrowly at :168–171 (EOFError/KeyboardInterrupt → worker
  stop_liveness + exit code).

- p2 (1/2 part A ruled out; p2-A:134 → Q3): p2-A:168 is the
  narrow two-named-type handler that cleans up the worker and
  sets the exit code — correct. p2-A:134 → Q3 below.

- p4 (10/11 ruled out; p4:132 → Q3): p4:71 load failure is
  checked :73–78 → return 1 with diagnostics; p4:58 mkdtemp
  fails loud before any check runs (a setup effect, no check
  depends on its error path); p4:91/102/155/178/188 are awaited
  MCP calls — a raise crashes the harness loudly, a False return
  is counted as a failure (`failures += not ok(...)`); p4:167 the
  input() branch guarded :168–171; p4:52 mislabeled "http" — it
  is the WorkerSpec constructor (zero I/O); p4:61 mislabeled
  "file_write" — constructor argument passing (AuditLog is a
  sanctioned effect anyway); p4:132 → Q3.

- Q3 [Q][Low] (filed; the subagent's F1; leads p2-A:134 +
  p4:132): the 20-sample poll loop's `except Exception:` (:134)
  discards the exception — the handler (:135) does only
  `errors += 1`; no type, message, or traceback kept. The counter
  IS reported (printed :140–141; drives the samples-empty
  failure at :150–151), so the smoke verdict is correct either
  way; what is lost is the reason in the partial-failure branch
  (some samples ok, some raising) — the only signal the harness
  has when the link is degrading (the :125–126 comment says
  compare against the ~5 ms loopback baseline, not against zero).
  Broad except is defensible in a smoke harness (one flaky sample
  must not kill the measurement) — observability (Q), not a bug.
  Synthesis re-adjudicated CONFIRMED by ranged reads (:125–158).

- p5 (10 leads) measured over the kept jsonl (canonical):
  5 consistent / 0 contradicted / 5 cannot_tell — subagent
  RETURN matched exactly (no verdict miscount). p5:191 (remote
  process keeps running after unload and its attachments survive)
  PARTIALLY resolved by synthesis chain-following: the "keeps
  running" half TRUE — agent_core/workers/manager.py:545–557,
  `_unload_locked` = local state removal (`remove_worker` :545,
  `remove_spec` :546, `_loaded.pop` :547, `_reachable.pop` :549)
  + client-side `pool.disconnect` with timeout (:552); the
  timeout error message itself concedes "its process may still be
  running" (:555–557) — nothing in-tree kills the worker process.
  The "attachments survive" half depends on the remote frida
  worker's own disconnect cleanup — outside the audit tree,
  remains cannot_tell. The other 4 cannot_tells are genuinely
  unresolvable from this tree: p5:86 (worker-reported version),
  p5:105/108 (frida pseudo-device enumeration + draft history),
  p5:125 (the measured ~5 ms loopback baseline itself —
  empirical).

- Rejects: p1/p2/p3 rejects empty (0 bytes); p4 rejects = 99
  fragments, all 11 exact dups of kept p4 leads (src lines
  52/58/61/71/91/102/132/155/167/178/188); p5 rejects = 126
  fragments = 10 dups + 4 quote-gate failures (multi-line spans:
  the :6–7 docstring, two :104–106 pseudo-device comment
  variants, the :190–191 print variant) — all in regions covered
  by kept leads (p5:5/6, p5:105, p5:191). Not a verification
  gap; the canonical kept set stays 47.

- Mechanical quote check over all 47 kept leads (pre-dispatch):
  47/47 hits, 0 mismatches (2 offset warnings on the repeated
  line `failures += not ok(` are matcher false-positives — the
  line repeats at 15 sites).

- Synthesis re-adjudication: 1 subagent CONFIRMED (F1) —
  re-confirmed as Q3 [Q][Low] by own ranged reads (:125–158), no
  flip; spot-checks (p1:53/63/167, p2-A:168, p4:52/58/61/71/167,
  p4:155/178/188, p5 consistent sample p5:5/6/123/142/147,
  cannot_tell sample p5:86/105/125/191) — all hold. Mechanical
  coverage check: 47/47 jsonl leads cited in the report (none
  missing or extra) — RETURN "Ruled out: 32" = 10th recorded
  RETURN miscount (actual ruled out: 45; report covers all 47).

- Context for later dispatches: scripts/smoke_networked_frida.py
  (22/52) is fully settled. Established for the audit: (1) a
  single linear async task in main() with zero create_task means
  every in-file state write is single-task — p3 leads on such a
  file are ruled out on that basis (third file settled this
  way); (2) Q3 is filed (Low — the poll loop's
  `except Exception:` :134 swallows exception details, keeps
  only the counter); do not re-file the :134 handler or the
  :168–171 narrow handler; (3) an unload does NOT kill the
  worker process (manager.py :545–557 — client-side disconnect
  only; even the timeout error concedes the process may still be
  running) — future dispatches asserting process lifetime after
  an unload may cite this as established.

pare/capture_store.py (dispatch 23, task 1/1 — 43 leads:
p2(3)+p3(11)+p4(11)+p5(18); report
docs/audit/qwen/verified/pare_capture_store.1.verified.md,
persisted by synthesis after spot-checks — 9th denied write):
0 findings, all 43 ruled out. FILE NOW FULLY ADJUDICATED (43
leads in a single task; 13th file).

- Module character: 136-line manager, synchronous except
  write_async. Resolves each CLI-stamped cwd to a project capture
  db (git-style .pare/ walk-up, $HOME ceiling, XDG fallback —
  resolve_capture_db, agent_core/capture/project.py), opens the
  CaptureStore once per resolved root, caches it, writes
  .pare/.gitignore, and holds a flock advisory lock so a second
  daemon on the same project fails loudly instead of racing FTS
  writes.

- p2 (3/3 part A ruled out): :70 `store.close()` :71 + re-raise on
  gitignore/lock failure; :88 the flock OSError is converted to a
  clear RuntimeError with a helpful message (fh closed :89 first);
  :134 close_all's except-pass on fh.close() runs only at daemon
  shutdown — close_all is called only from ashutdown's finally
  (agent.py:383–386) — and the flock releases at process exit
  anyway.

- p3 (11/11 ruled out): no awaits in __init__/resolve/
  _take_lock/close_all — the six constructor assignments (:30–35),
  last_db_path (:60), the cache insertion (:73 — no await between
  the :61 read and the write), the lock-dict insertion (:94) and
  both clears (:130/:136) are all single synchronous-path writes
  with no interleaving.

- p4 (11/11 ruled out): :46 os.getcwd() is the daemon's own cwd
  (the process never chdirs); :64 `CaptureStore.open` sits OUTSIDE
  the :66 try (which covers only the gitignore/lock) — a failure
  raises loudly to the caller with nothing opened, so nothing
  leaks; :68–69/:79–81/:85–87 are reached from resolve inside the
  :66 try → store.close :71 + re-raise (the _take_lock OSError
  path closes fh :89 before raising); :124 store.write() only
  enqueues and returns ref (agent_core/capture/store.py:192), so
  the commit failure surfaces at :125 — store.get(ref) awaits the
  pending-writes future (store.py:211) — and propagates into
  _pane_activity_worker's except Exception → counter +
  logger.exception (agent.py:472–483; write_async called from
  _persist_pane_activity :510). Only kind stretch: p4:87 (flock
  labeled file_write — it is a lock acquisition); judged on the
  quote, not the kind.

- p5 (18 leads) measured over the kept jsonl (canonical): 16
  consistent / 0 contradicted / 2 cannot_tell — subagent RETURN
  matched (no verdict miscount). Both cannot_tells resolved TRUE
  cross-file into agent_core/capture/store.py: p5:4 the per-store
  writer thread with its own sqlite connection (:70–80 comment
  block, _start_writer_thread :78, _writer_loop's own
  sqlite3.connect :111); p5:9 open() creates the 0o700 dir /
  0o600 db (:88–94: mkdir mode=0o700 :91, root chmod 0o700 :92,
  db chmod 0o600 :94). p5:14 (no per-manager writer thread left)
  confirmed in-file: no Thread/threading/Queue anywhere in
  capture_store.py. The docstring's 1.11.0-era cites (store.py:
  191–208 / :210–214) drift ~1 line in installed 1.13.0 (write
  :192, get :211; call_soon_threadsafe :147/:149) — substance
  intact, not a finding.

- Rejects (characterized pre-dispatch): p1 = {"none": true}; p4
  99 fragments = 11 exact dups of kept p4 leads; p5 288
  fragments = 32 objects = 18 exact dups + 14 gate failures — all
  the known line-split docstring artifact class (spans at source
  :7, :43, :110–119; claim families covered by kept leads).
  recover_fragments.py appended 0 — the canonical set stays 43.
  Mechanical quote check (pre-dispatch): 43/43 hits, 0 mismatches
  (1 offset WARN on the repeated `except Exception:` line is a
  matcher false-positive — it genuinely repeats at :70 and :134).

- Synthesis re-adjudication: no CONFIRMEDs to re-adjudicate;
  spot-checks (p2-A:134, p4:125, p5:4, p5:9, p5:14, plus the
  cross-file store.py/agent.py reads cited above) — all hold, no
  flips. Two blemishes in the subagent's draft corrected at
  persistence: the p4:64 reason wrongly claimed the :66 try
  guards the :64 open (the try starts after it and covers only
  gitignore/lock — the ruling itself holds: failure raises loudly,
  nothing leaks), and the Notes overclaimed a consistent p4 kind
  over-label (kinds are mostly accurate here; only p4:87 is a
  stretch). Subagent RETURN "Ruled out: 39" = 11th recorded
  RETURN miscount (the report covers all 43; its own formula
  3+11+11+14+2+9 does not even sum to 39).

- Context for later dispatches: pare/capture_store.py (23/52) is
  fully settled, zero findings. Established for the audit: (1) the
  manager is now a pure delegate — one writer thread per store,
  owned by agent_core.CaptureStore (store.py:70–80/:78); the
  manager holds no writer thread of its own (p5:14); (2)
  write_async's "wait for the commit" = store.write() (enqueue
  only, store.py:192) + store.get(ref) (awaits the pending-writes
  future, store.py:211) — the future is resolved from the writer
  thread via call_soon_threadsafe (store.py:147/:149), so commit
  failure propagates to the caller (spec R4 "a write that fails
  must not be silent" is satisfied); the terminal handler is
  _pane_activity_worker's except Exception (agent.py:470–485);
  (3) the daemon.lock flock (capture_store.py:83–94) is the
  cross-process guard — contention raises RuntimeError ("another
  PARE daemon holds …"), and close_all's except-pass on
  fh.close() is safe because close_all runs only from ashutdown's
  finally (agent.py:383–386) and the flock releases at process
  exit. Do not re-file any of the 43 leads.

pare/handback.py (dispatch 24, task 1/1 — 43 leads:
p2(2)+p5(41); report
docs/audit/qwen/verified/pare_handback.1.verified.md,
persisted by synthesis after spot-checks — 10th denied write):
0 findings, all 43 ruled out. FILE NOW FULLY ADJUDICATED (43
leads in a single task; 14th file).

- Module character: 201-line pure-helper file for
  operator-handback checkpoints. Imports are only json/os/re
  (:8–10) — no agent_core/worker code; the only await is the
  caller-injected `capture_store.get` (:116). Candidate classes
  are parsed from a grep result (or its capture body) by scanning
  L...; tokens across the WHOLE row (`_LTOKEN.findall(blob)`,
  :135–136), so a variant is found whether it is the enclosing
  class or a referenced type.

- p2 (2/2 part A ruled out): both `except (TypeError,
  ValueError)` in `_rows_from` are the intentional JSON-parser
  boundary — :108 (try :106, `json.loads(result)`) and :122 (try
  :118, the inner `json.loads(rec["body"])` on the capture body).
  An unparseable result/body means no candidate classes —
  disambiguation simply does not arm; no state is mutated and
  nothing user-visible is lost. Not swallowed errors. Future
  dispatches flagging these two excepts may cite this as
  established.

- p5 (41 leads) measured over the kept jsonl (canonical): 34
  consistent / 0 contradicted / 7 cannot_tell — subagent RETURN
  miscounted (27/0/7, summing to 34 not 41). All 7 cannot_tells
  resolved as consistent/TRUE cross-file by synthesis: p5:4 (src
  :5) the whole-row scan — mechanism :135–136 +
  tests/test_handback.py:7–30 (fixture rows carry the class
  column = the MyActivity dispatcher and the variants as
  const-class type tokens in `insn`; the test asserts the variant
  is found from the referenced type, not the class column); p5:6
  (src :23) the POLL_TOOLS spin-guard exemption —
  pare/agent.py:809 `if tc.name not in POLL_TOOLS and
  guard.tripped(tc.name, tc.arguments):`, with the
  consecutive-failure counter reset on any success at :796–800,
  pinned by test_step4_operator_surface.py:119–124; p5:11–13
  (src :36/:37/:40) the _FAILURE_MARKERS family —
  agent_core/workers/tool_factory.py:71–72 `except Exception as
  exc: return f"{prefixed} call failed: {exc}"` and :73–74
  isError → `f"{prefixed} returned an error:
  {_stringify_result(result)}"` (exact format matches to the
  comment at handback.py:34–42; the comment's
  "transport/protocol error" wording is narrower than the code's
  `except Exception`, but the pin test exercises the
  ConnectionError path); the pin test exists exactly as the
  comment claims — test_step4_operator_surface.py:132–157
  `test_the_failure_markers_still_match_what_agent_core_actually_
  emits`: a real DynamicTool via make_tool_class against a
  _FailingPool (call_tool raises ConnectionError, :144–147),
  asserting is_worker_failure catches its output (:155–157);
  p5:27–28 (src :97/:98) the gemma grep forms — a runtime
  observation about the model, but the repo records it:
  tests/test_handback.py:33–48
  `test_candidate_classes_matches_qualified_smali_pattern` is the
  "Live regression (smoke test 1)" whose docstring says "gemma
  greps the FULLY-QUALIFIED pattern `Lsg/.../OMTG_DATAST_001_
  SQLite`, not the bare name" and which iterates exactly the four
  forms the docstring enumerates (:43–46: bare, smali-qualified
  no trailing ;, smali-qualified with ;, dotted-qualified).
  Future dispatches citing the failure-marker strings, the
  spin-guard exemption, or the gemma grep forms may cite this as
  established.

- Rejects (characterized pre-dispatch): p1–p4 empty (0 bytes);
  p5 414 not_json fragments → 46 reconstructed objects = 41
  exact dups + 5 gate failures, all quote_mismatch with verdict
  "consistent" (evidence cites :146/:155/:160), all five citing
  source :141–145 — the NOTE comment inside candidate_classes
  (the known line-split artifact class; families covered by kept
  rows 34 and 35–37 + test_handback.py:65–110).
  recover_fragments.py appended 0 (idempotent) — the canonical
  kept set stays 41. Mechanical quote check (pre-dispatch):
  43/43 hits, 0 mismatches (1 offset WARN on the p2-A line-122
  claim — first match :108 — the except line genuinely repeats
  at :108/:122 at different indents; matcher false-positive,
  same class as dispatch 23).

- Synthesis re-adjudication: no CONFIRMEDs to re-adjudicate;
  spot-checks (p5:2, p5:14–16, p5:23, p5:30, p5:34, p5:38–41,
  plus the cross-file reads cited above) — all hold, no flips.
  Subagent RETURN "Ruled out: 9" = 12th recorded RETURN
  miscount (the report's Ruled-out section listed only 9 of 43 —
  p2-A:108, p2-A:122, and p5 rows 6/11/12/13/27/28 plus a
  mislabeled row 4: its "p5:5" was a source-line cite, and its
  description of that row was inaccurate — row 4's claim is
  about the whole-row scan, not make_tool_class._run); its other
  six p5 labels are row indices and match the cannot_tell rows.
  At persistence the Ruled-out section was extended to all 43
  leads and p5 labels normalized to 1-based jsonl row indices.

- Context for later dispatches: pare/handback.py (24/52) is
  fully settled, zero findings. Established for the audit: (1)
  the handback chain is poll-failure → is_worker_failure (the
  _FAILURE_MARKERS text match pinned to agent_core by
  test_step4_operator_surface.py:132–157) → poll_failure_question;
  spin (identical-call) handback is gated at agent.py:809 with
  POLL_TOOLS exempt; (2) candidate_classes is deliberately a DUMB
  extractor (pure `stem in _simple_name(dotted)` at :146) — the
  :138–145 NOTE documents the brief's self-contradiction and the
  ruling (framework-noise filtering belongs at the downstream
  near_duplicate >=2 gate, test-corroborated by
  test_handback.py:65–110); (3) _pattern_stem exists so gemma's
  qualified grep forms compare against class simple names — the
  four pinned forms at test_handback.py:43–46 are the smoke-
  test-1 regression surface. Do not re-file any of the 43 leads.

pare/tui/sources/mcp_console.py (dispatch 25, task 1/1 — 41
leads: p1(3)+p2(5)+p3(19)+p4(11)+p5(3); report
docs/audit/qwen/verified/pare_tui_sources_mcp_console.1.verified.md,
persisted by synthesis after re-adjudication — 11th denied
write): A3 filed (Low; the subagent filed it [Q] — synthesis
corrected the category to [A]), 40 ruled out. FILE NOW FULLY
ADJUDICATED (41 leads in a single task; 15th file).

- Module character: 262-line `McpConsoleSource`, the real
  `ConsoleSource` over MCP `streamable_http` for the TUI UART
  pane. The central invariant (module docstring :1–25):
  `MCPClient.connect()` enters two nested anyio cancel scopes
  bound to the TASK that entered them, so `close()` MUST run in
  the same task — closing from a different task raises
  RuntimeError and leaves the connection alive. The shape: one
  OWNER TASK per source, spawned by `start()` (:118–120), which
  connects (:134–135), parks on `_stop.wait()` (:148), and closes
  in its own `finally` (:149–152); `stop()` never closes itself —
  it sets `_stop` (:167) and waits for the owner with an explicit
  `wait_for(shield(owner), timeout=stop_timeout)` (:169;
  DEFAULT_STOP_TIMEOUT 5.0, :45), so the timeout cancels only the
  wrapper future and `owner.cancel()` is then explicit (:176) —
  the sanctioned abort path, with the connection deliberately
  abandoned on timeout (warn log :171–175). Future dispatches
  touching this module (or the mirrored `MCPClientPool._own`
  design) may cite this as established.

- A3 (filed, Low): `_own()` runs `client =
  self._client_factory(self.endpoint)` at :132 OUTSIDE the `try`
  that opens at :133. If the factory raises, `_connect_error` is
  never set and `_ready.set()` (only at :143/:146) is never
  reached, so `start()`'s unbounded `await self._ready.wait()`
  (:121) never completes → the pane's `on_mount` → `attach()`
  (:196, self-start per :189–194) hangs forever and silently.
  Silent because `start()` holds the failed Task in `self._owner`
  (:118) — no "Task exception was never retrieved" — and `_own`
  has no logger call on the path. Sibling paths are correctly
  guarded: connect/initialize failures ARE caught by `except
  BaseException` (:136), surfaced via `_connect_error` (:137) →
  same-task `close()` (:141–142) → re-raised by `start()`
  (:122–124). Category corrected [Q]→[A] by synthesis: a
  permanent, silent, non-self-healing hang of a long-lived async
  lifecycle task is A-class availability (the defensive-gap class
  of A1/A2), not a Q-class loud/self-limiting observability gap.

- A3 reachability (established — do not re-derive): NOT reachable
  via the shipped path — `app.py:_build_uart_pane` (:456–463)
  constructs `McpConsoleSource` only when `hardware_endpoint(
  os.environ)` is non-None; `hardware_endpoint` (app.py:120–158)
  is lenient-toward-None (empty `PARE_TUI_HARDWARE_ENDPOINT` =
  unset :143; unparseable registry / missing workers-hardware /
  non-string or empty YAML `endpoint` → None :158) and the caller
  falls back to `FakeConsoleSource` (:463); the default factory
  `lambda endpoint: MCPClient(endpoint=endpoint)` (:93–95)
  cannot raise, since `MCPClient.__init__` (agent_core/workers/
  client.py:60–79) raises ValueError only for a falsy endpoint or
  endpoint+command both set. Reachable via the public API
  (`McpConsoleSource(endpoint="").start()`) and the documented
  `client_factory` test seam (:83, "Test seam only" :88–92;
  tests/test_tui_mcp_console.py wraps the real client to observe
  connect/close task affinity).

- Single-pane/single-task pattern (established): the source is
  constructed synchronously per pane in `app.py:_build_uart_pane`
  (:456–463); `start`/`stop`/`attach` are driven from that
  pane's single Textual task. Cross-task ordering is carried by
  events, not locks: `_connect_error` written :137 BEFORE
  `_ready.set()` :143, so `start()`'s read-clear-raise
  (:122–124) sees it (the tuple form avoids a re-entrant re-read
  between the :122 check and the :124 raise); `_client` written
  :145 before `_ready.set()` :146, so readers (`attach` :195,
  `_call` :241) run only past `start()`'s `_ready.wait()`.
  `self._session` is written only in `attach()` (:199) — the
  pane's first source interaction (docstring :189–194) — and
  `read()` (:207) takes one synchronous reference snapshot. The
  broad `except BaseException` at :136 is intentional: every
  exception is surfaced (never swallowed), and the same-task
  close preserves the affinity invariant even when `connect()`
  raised after partially entering the scopes.

- Error contract (established): `_call` (:233–253) raises
  `McpConsoleSourceError` for every failure mode (not started
  :241–242; isError :246–247; no text :248–249; `{"error": ...}`
  reply :251–252) — an error reply is a FAILED call, never an
  empty/successful-looking read; failures propagate to the
  uart.py pane, which displays them (pane-side handling
  established dispatch 10 / A2 context) — the device write
  (`console_send`, :224–227) is NOT best-effort. `call_tool`
  dispatch is safe from any task (module docstring :14–15;
  `_call` docstring :236–237) — only start/stop carry the
  affinity requirement.

- Rulings (40 ruled out; no re-filing): p1 — :148 the owner
  parking is bounded by the stop protocol (set :167 → bounded
  wait :169 → cancel :176; the cancellation propagates through
  the `finally`, which still closes); :169 IS the bound (explicit
  timeout around shield). p2 — :136 the intentional surfaced
  broad catch (see above); :149 the teardown `finally`; :170 the
  intended bounded abandonment; :177 re-raises stop()'s own
  CancelledError (shield leaves the owner unaffected —
  documented, not swallowed); :182 synchronous idempotent
  cleanup. p3 — all 19 single-task writes (see pattern above;
  :199 set-before-first-read on a single writer). p4 — :35/:37
  imports (zero per-call I/O); :134/:135 the intended network
  I/O under the :136 guard + same-task close; :142 the
  suppress-guarded close so a cleanup failure cannot MASK the
  surfaced connect error; :152 the teardown close with the
  bounded-abandonment valve; :197/:210/:224/:230 via `_call`
  (loud failure, pane displays it); :244 `call_tool` safe from
  any task. p5 3/0/0 — all three docstring claims hold: row 1
  (src :61) the `worker_prefix` default/rationale matches
  `worker_prefix: str = ""` :80 + `_tool_name` :103–104; row 2
  (src :108) "connected (or failed)" holds on every handled
  path — the one unhandled path (factory raise :132) is A3, not
  a false claim; row 3 (src :155) "BOUNDED" matches the explicit
  timeout :169. Row 1's evidence_line (77) is the known NOWHERE
  evidence row (multi-line `def __init__(` :77–84 folded onto
  one line) — hand-checked genuine in step 1; the ruling quotes
  actual source, not the evidence quote.

- Audit record: subagent RETURN "Ruled out: 30" = 13th recorded
  RETURN miscount (the Ruled-out section actually covers 40;
  confirmed 1 + ruled out 40 = 41 = the full lead count; p5
  verdicts 3/0/0 clean — no verdict miscount). Write DENIED —
  11th of the audit (11 denied vs 4 non-denied). Rejects
  characterized pre-dispatch: p1–p4 empty; p5 180 fragments =
  19 objects = 3 exact dups + 16 gate failures, all genuine
  multi-line docstring/comment quotes (src :7/:14/:17/:20/:22/
  :42/:51/:70/:73/:110/:129/:138/:157/:159/:193/:236); no lost
  leads. Quote check 41/41, 0 mismatches (6 offset WARNs, all
  matcher false-positives on repeated lines). Do not re-file any
  of the 41 leads; A3 is this file's only finding.

pare/commands/worker.py (dispatch 26, task 1/1 — 40 leads:
p2(1)+p5(39); p1/p3/p4 are `{"none": true}`; report
docs/audit/qwen/verified/pare_commands_worker.1.verified.md,
persisted by synthesis after re-adjudication — 12th denied
write): W2 and W3 filed (both Low), 38 ruled out. FILE NOW
FULLY ADJUDICATED (40 leads in a single task; 16th file).

- W2 (filed, Low): the :135–137 comment — "Resolved BEFORE the
  unload: the worker is gone from status() afterwards, and the
  copy that depends on it describes what the unload just did" —
  is false on its first clause. `status()` (manager.py:283–298)
  iterates `self._registry.all()` (:285) and builds a row per
  spec (`loaded` from `is_loaded` :280–281 = `name in
  self._loaded`; `tool_count` from `self._loaded`;
  `transport=spec.transport` :290). `_unload_locked`
  (manager.py:534–568) removes the executor entry (:545), the
  pool spec (:546), the loaded-map entry (:547) and the
  reachable flag (:549) — and NEVER touches `_registry` (nor
  does `_fail`'s load-rollback, :506–510). So post-unload the
  worker is STILL listed in status() (loaded=False, tool_count=0,
  transport set), and `_transport_of` (worker.py:190–196) would
  return the identical value if called after the unload. The
  resolve-before-unload is therefore redundant, not required —
  only the comment's rationale is wrong; the code is harmless.
  Contrast (accurate, established): the reload-branch comment
  (:142–145) is TRUE — `reload` (manager.py:570–597) holds one
  lock (:582), calls `_unload_locked` first (:583), and the
  unload-half-failure result (:584–587) omits tool_count → the
  dataclass default 0 (manager.py:111) and discards the unload
  half's `removed` count (:545) — so the pre-call snapshot
  (worker.py:146–147) is genuinely needed there.

- W3 (filed, Low, SYNTHESIS filing — the subagent left the lead
  cannot_tell): the :169–171 comment — "a realistic spawn_failed
  message (a stale `command:` path in workers.yaml, spec 8.4) is
  well over 100 chars on its own" — is contradicted by
  measurement. For exactly that case the production chain is raw
  end-to-end: mcp stdio spawn (mcp/client/stdio/__init__.py:124–130)
  raises FileNotFoundError before the task group that opens at
  :182; its `except OSError:` handler (:131–137) re-raises the
  original unmodified; agent_core/workers/client.py:162–169
  re-raises raw; `MCPClientPool._own` stores it raw
  (client_pool.py:298–299); `connect` wraps ONLY a
  BaseExceptionGroup in ConnectionError and otherwise does
  `raise exc` raw (client_pool.py:426); the risk pool's connect
  is a pure delegate (risk_pool.py:307–311); `_load_body`'s
  `except FileNotFoundError` (manager.py:403–405) calls
  `_fail(name, "spawn_failed", str(exc))`; `_fail` stores it
  VERBATIM (`self._errors[name] = message`, manager.py:515) — and
  that is exactly `status()`'s `last_error` (:295). So the
  production message is `str(FileNotFoundError)` = `[Errno 2] No
  such file or directory: '<path>'` — measured (python len(),
  re-run at persistence): 93 (static, workers.yaml:79) / 91
  (mitm, :97) / 92 (frida, :57 — currently commented out) for the
  current paths; 91/89/90 for spec 8.4's original
  /home/edible/Projects/PARE/.venv/bin/... paths — ALL under 100.
  The class-prefixed form (109–111) exists only in two paths the
  stale-path case never reaches: the BaseException rollback
  (manager.py:370–374 — a plain FNE is an Exception, caught at
  :403 first) and the non-FNE `describe_failure` branch
  (:406–417). The 114-char class-prefixed fixture
  (tests/test_worker_command.py:184–186, docstring :177–183) is
  exactly that unreachable form. The footer's design is
  UNAFFECTED (the cell clips to ~22 chars — dispatch-15
  established — so 91–93 ≫ cell, and the un-clipped footer
  :176–180 remains the only full-path surface): only the
  quantitative rationale is wrong.

- Established cross-file facts for future dispatches (verified
  this session; cite, do not re-derive): (1) `requires`
  validation is a hasattr check at build time — `requires` is a
  `ClassVar[tuple[str, ...]]` (agent_core/commands/base.py:21,
  annotation only) and the check lives in `_attach_registries`
  (agent_core/runtime.py:32–38, whose own comment says "pass the
  hasattr check at build time" :55–58), which runs BEFORE
  astartup (pare/agent.py:183–185) when `worker_manager` is the
  None sentinel set in setup() (agent.py:192; the real
  `WorkerManager` bind is in astartup, agent.py:244–246) — so
  `requires` proves attribute EXISTENCE at boot, nothing more.
  (2) The daemon accepts connections only after astartup returns:
  `start_unix_server(..., start_serving=False)` (agent_core/
  daemon.py:62–66), `await self.agent.astartup()` :69,
  `serve_forever()` :79 — a client in the window gets
  ECONNREFUSED (daemon comment :55–61). (3) Unload semantics:
  the spec STAYS in the registry (status() keeps listing the
  worker post-unload with loaded=False); reload is one lock,
  unload-half-first, with the "unload half failed:" error prefix
  (manager.py:585, consumed by worker.py:248); the
  disconnect-timeout warning text is "worker {name!r} did not
  shut down within {N}s; its process may still be running"
  (manager.py:555–557). (4) A stdio spawn failure surfaces as
  raw `str(FileNotFoundError)` in `last_error` (no class prefix)
  per the chain in W3 — the prefixed form only occurs for
  non-Exception BaseExceptions (:370–374) or non-FNE failures
  (:406–417).

- Rulings (38 ruled out; no re-filing): p2 — :194 the
  `except Exception: pass` in `_transport_of` is the documented
  best-effort (docstring :186–188: "rendering must never fail
  because a status lookup did. None flows through to the remote
  wording, which over-warns rather than under-warns"); the try
  does no I/O; degradation over-warns — the safe direction. p5
  37/39 — mechanical 34 consistent / 5 cannot_tell (rows
  14, 15, 16, 19, 21) / 0 contradicted; synthesis resolved all
  five: row 14 TRUE (agent.py:192 sentinel, :244–246 real bind);
  row 15 TRUE (daemon.py:62–79 per above); row 16 TRUE
  (health.py:36–38 + _frida.py:31–32 `mgr is not None` guards);
  row 19 TRUE (manager.py:584–587 + :111 per the W2 contrast
  above); row 21 → W3 (see above). Row 13 was mechanically
  "consistent" and stays so, now with its cross-file basis
  recorded (base.py:21 + runtime.py:32–38/:55–58 + agent.py:192).
  The reload-transaction, destruction-body, table, unload-
  semantics and wording-precision claim families all match the
  code (per-lead lines in the report; the quoted "Order matters:
  everything before the disconnect is unconditional and cannot
  hang" is verbatim at manager.py:542–543 — worker.py calls it a
  docstring, a trivial citation imprecision).

- Audit record: subagent RETURN "Ruled out: 40" = 14th recorded
  RETURN miscount (actual split: 1 confirmed + 39 ruled out = 40
  = the full lead count; the RETURN also left p5:21
  cannot_tell, so it reported only 1 confirmed vs the final 2 —
  W3 is a synthesis resolution). Coverage gap: the RETURN's
  ruled-out p5 list omitted p5:18 (synthesis ruled it —
  manager.py:582–583, :545–546); the RETURN's cannot_tell list
  swapped the row-13 ↔ row-16 labels (normalized to the jsonl
  row indices). Write DENIED — 12th of the audit (12 denied vs
  4 non-denied). Rejects characterized pre-dispatch: p1–p4
  empty; p5 441 fragments = 49 objects = 39 exact dups of kept
  leads + 10 gate failures (3 unique docstring/comment sentences
  — the module-docstring reprocess claim ×6 at :133/:140/:149/
  :202/:217/:238, the :212 "only the disconnect's own outcome is
  conditional" sentence, the :213 "Claiming 'client disconnected'
  … would contradict the very warning" sentence ×2 — all
  adjacent to kept cite spans); no lost leads; and the rejected
  :213 sentence's claim resolves TRUE cross-file (the warning is
  manager.py:555–557). Quote check 40/40, 0 mismatches, 0 offset
  WARNs (scratch /tmp/opencode/pare-audit/
  quote_check_worker26.py). Do not re-file any of the 40 leads;
  W2 and W3 are this file's only findings.

pare/tui/widgets/transcript.py (dispatch 27, task 1/1 — 36
leads: p2(1)+p3(24)+p5(11); p1/p4 are `{"none": true}`; report
docs/audit/qwen/verified/pare_tui_widgets_transcript.1.
verified.md, persisted by synthesis after re-adjudication —
13th denied write): zero findings, all 36 ruled out. FILE NOW
FULLY ADJUDICATED (36 leads in a single task; 17th file).

- Rulings (36 ruled out; no re-filing): p2 — :236 the
  `finally:` in `_rewrap` (the try opens at :232): the body is
  only `self._rewrapping = False` (:237) — a finally does not
  catch or swallow, the exception propagates, and the flag is
  cleared on every path, which is the intended reset (a stuck
  `_rewrapping=True` would stop history recording via `record`
  at :182). (The p2 row mislabels it `catches: "Exception"` —
  cosmetic; it is a finally, not an except.) p3 24/24 — the
  file contains ZERO `async def` / `await` (verified by count),
  so every state write is a synchronous method on Textual's
  single event loop and no write can be interleaved with
  another; all rows carry locks_held: none +
  awaits_between_read_and_write: none (accurate). The 20
  non-constructor writes (:43/:47/:95/:102/:110/:116/:125/:127/
  :128/:188/:201/:209/:219/:220/:223/:224/:229/:230/:238/:239)
  are single synchronous assignments or deque operations; :125's
  `out` is a local, not widget state. The 4 constructor writes
  (:173–176: _history, _history_width, _rewrapping,
  _rewrap_timer) are init-only. p5 11/11 — mechanical
  consistent=9 (lines 30/51/59/79/81/141/145/147/148) /
  cannot_tell=2 (lines 37, 136) / contradicted=0; all 9
  consistent spot-checked TRUE (evidence cites in the report);
  both cannot_tells resolved TRUE: line 37 "reset() is called
  between turns" — the call sites are IN this file
  (TurnRenderer.end_turn :109, TurnRenderer.feed :127 — the
  is_turn_end branch), with the app-level triggers at app.py:380
  (`self._turn = TurnRenderer()` at session construction),
  app.py:833 (`self._commit(self._turn.end_turn())` on
  DaemonDisconnected), app.py:845 (`self._turn.feed(msg)` per
  daemon message via `_append_transcript`); the subagent's
  "cannot verify the call site from this file alone" is an
  underclaim. Line 136 "RichLog never revisits earlier lines
  after rendered" — verified against installed textual
  (textual/widgets/_rich_log.py): `write()` (:175) renders each
  content ONCE at the width it has then (:252–262 —
  `self.app.console.render(...)` → `Segment.split_lines` →
  `self.lines.extend(strips)`, i.e. stored Strips) and
  `_render_line` (:309–320) only does `crop_extend` on the
  stored strip (:317) plus a cache lookup — it never re-renders
  content.

- Established cross-file facts for future dispatches (verified
  this session; cite, do not re-derive): (1) Textual's RichLog
  renders each write once into stored Strips at write time; the
  per-line render path on resize/scroll is crop/extend of the
  stored strips only (_rich_log.py:252–262, :309–320) — the
  premise of TranscriptLog's re-wrap design and of the p5:136
  ruling. (2) RichLog appends `Strip.blank(render_width)` when a
  render yields no lines (_rich_log.py:255–257), so every
  written entry occupies at least one line — the basis of the
  TranscriptLog docstring's maxlen/line-cap ceiling argument
  (transcript.py:151–153). (3) RichLog's max_lines trim advances
  `_start_line` and keeps `self.lines[-self.max_lines:]`
  (_rich_log.py:263–267) — the basis of the history-pruning
  invariant (transcript.py:192–201). (4) transcript.py is fully
  synchronous — zero async def/await — so its p3 surface is the
  single-event-loop class (all writes atomic within the loop);
  TurnAccumulator.reset() is called between turns from within
  the file (TurnRenderer.end_turn :109, TurnRenderer.feed :127),
  with a fresh TurnRenderer per session at app.py:380.

- Audit record: established_context.md wc -l verified 2255
  before adjudicating (brief requirement; confirmed in the
  RETURN). Quote check 36/36, 0 mismatches, 4 offset WARNs (p3
  rows 4/5/8/9 — claimed :102/:110/:127/:128; the matcher hit
  earlier duplicate lines, `self.live = ""` :88,
  `self._command_turn = False` :89 ×2, `self._acc.reset()` :109;
  the claimed lines verified correct) — scratch
  /tmp/opencode/pare-audit/quote_check_transcript27.py. Rejects
  characterized pre-dispatch (scratch
  /tmp/opencode/pare-audit/char_rejects27.py): p2 9 not_json
  fragments → 1 object = exact dup of the kept p2 lead; p5 126
  not_json fragments → 14 objects = 11 exact dups of kept + 3
  gate failures (all [consistent]: the L80 "Every non-stream
  message first commits the current `live` text." sentence, the
  L82 "The dedup rule is TurnAccumulator's, unchanged: ..."
  sentence, the L151 "every entry renders to at least one line"
  sentence — all in docstrings that carry kept leads, no lost
  leads); bonus: the rejected L151 claim resolves TRUE (the
  _rich_log.py:255–257 blank-line append above). Subagent
  RETURN miscount — 15th recorded: "Ruled out: 26 leads (1
  p2-A + 22 p3 + 2 p5 cannot_tell)" vs actual 36 = 1+24+11 (its
  own parenthetical sums to 25); "p5 verdicts seen:
  consistent=7" vs actual 9 (jsonl measured; its own Notes list
  9 consistent spot-checks); its p3 group-1 Leads: line omits
  :188/:201 though the prose covers them ("18 non-constructor"
  vs actual 20); the 9 p5 consistent leads sit in its Notes
  rather than ruled-out lines. Write DENIED — 13th of the audit
  (13 denied vs 4 non-denied). Slot state: Qwen3.6-35B-
  A3B-UD-IQ4_NL_XL loaded on egpu (used), Qwen3.8-27B-UD-Q6_K on
  main, gemma unloaded — 8th recorded slot deviation; proceeded
  per the dispatch-19 precedent (no impact — reviewer-egpu is
  pinned to the loaded Qwen3.6). Citation base 6ae3c0a→5002ae9
  (tree code-identical; 0 commits touch pare/ bench/ scripts/
  since 050751e). Do not re-file any of the 36 leads; zero
  findings for this file.

pare/heartbeat.py (dispatch 28, task 1/1 — 31 leads:
p2(2)+p3(5)+p4(2)+p5(22); p1 is `{"none": true}`; report
docs/audit/qwen/verified/pare_heartbeat.1.verified.md,
persisted by synthesis after re-adjudication — 14th denied
write): W4 filed (Low — the :60–62 docstring rationale is
stale at HEAD), 30 ruled out. FILE NOW FULLY ADJUDICATED (31
leads in a single task; 18th file).

- Rulings (30 ruled out + 1 finding; no re-filing): p2 2/2 —
  :59 "never raises" is TRUE and enforced in-file: the try at
  :73 wraps every effect (the conditional ensure_workbench :75,
  the upsert :77–79); the except-Exception handler records
  last_error (:81), resets _ensured (:84), returns False (:85);
  the success path resets last_error, stamps last_beat_at,
  returns True (:86–88). But the stated REASON :60–62 — "an
  exception here would take worker liveness down with it" — is
  false at HEAD (→ W4, below); the p2-A:2 row (line 86) is the
  normal post-try success path, and its `catches: "finally"`
  field is a mislabel (the file has no finally clause —
  cosmetic). p3 5/5 — the file contains ZERO `async def` /
  `await` (verified by count), so every write is a synchronous
  single-assignment inside the single-threaded beat(); no
  write is a read-modify-write; beats are serialized one per
  `_sweep_loop` iteration (agent.py:287–296). All rows carry
  locks_held: none + awaits_between_read_and_write: none
  (accurate). Cross-path note (checked, benign): last_error /
  last_beat_at ARE read by another path — the /health status
  line via getattr inside `_heartbeat_line` (health.py:106/
  :114, the function at :102–117), verified the ONLY reader of
  heartbeat state (the other `last_error` hits in
  worker.py/base.py/statusbar.py are unrelated classes) — but
  the writes are atomic single assignments, so no torn-read or
  lost-update hazard. p4 2/2 — one guarded network region:
  p4:1 (line 75) ensure_workbench and p4:2 (line 79) the
  upsert's json.dumps payload — both inside the :73–85 try,
  failure handled per design (last_error recorded, _ensured
  reset, returns False); kind mislabels #9–#10 (p4:1
  `fs_query` — it is HTTP, the client is ArcticBaseClient
  (agent.py:263–265); p4:2 `file_write` — local
  serialization, no file I/O). p5 21/22 — raw
  consistent=14 (rows 1,4,5,7,10,11,12,13,14,15,17,18,19,22) /
  cannot_tell=8 (rows 2,3,6,8,9,16,20,21) / contradicted=0;
  all 14 consistent spot-checked TRUE; of the 8 cannot_tells:
  3 resolved consistent cross-file — p5:2 (line 12) "beat() is
  called by the task that has just completed a worker sweep":
  agent.py:311–315 calls beat only after a successful probe_all;
  p5:3 (line 13) "not called when the sweep fails":
  agent.py:308–310 returns False (skipping the beat) when the
  sweep raises; p5:20 (line 60) "runs inside the worker sweep
  loop": agent.py:289 calls _sweep_and_beat() from _sweep_loop,
  the beat invoked via asyncio.to_thread (:313–315) — 1
  flipped to W4 (p5:21, line 61 — the rationale sentence; see
  F1) — 4 remain genuinely cannot_tell: p5:6 (line 15)
  put_object_content appends rows — ArcticBase SERVER-side
  (spec 2026-09-06-arcticbase-artifacts-design.md :430–432,
  §8.2; ArcticBase is not in the repo or the venv —
  deploy/arcticbase/ is compose + README only); p5:8 (line 16)
  read_audit reads the whole file — same server-side source;
  p5:9 (line 17) "a beat writes approximately 289 KiB per
  day" — the premise is the server-side 206 B/row measurement
  (spec §9 :477, "measured 2026-09-08"); the arithmetic is
  internally consistent (206×1440 = 296,640 B ≈ 289.7 KiB/day
  ≈ 103 MiB/yr, matching spec :437); p5:16 (line 41) "the
  staleness bound is not hard-coded into the reader" — the
  reader is the Pi status page (100.97.133.126), not
  host-checkable.

- F1 [W][Low] = W4: the :60–62 docstring rationale "Never
  raises because this runs inside the worker sweep loop: an
  exception here would take worker liveness down with it, so
  the heartbeat would have broken the daemon it exists to
  report on." is false at HEAD: beat is invoked via
  asyncio.to_thread (agent.py:313–315) inside its own
  belt-and-braces except Exception (agent.py:316–319 — "a bug
  there cannot stop worker probing"), under the _sweep_loop
  catch-all (agent.py:292–295 — "sweep/heartbeat failed;
  continuing"); a raise out of beat() would be caught twice
  and worker probing continues on the next interval; only
  CancelledError stops the loop (agent.py:290–291, :306–307).
  The property is true (in-file try :73–85); the rationale is
  the stale half. Same class as W1/W2/W3. Derived from p5:21
  (raw cannot_tell); the subagent resolved it "consistent"
  citing agent.py:316–319 — the very catches that falsify the
  rationale (its own p5:19 line cites the same belt-and-braces
  correctly); synthesis re-adjudicated CONTRADICTED — first
  synthesis-side flip INTO a finding. Full mechanism in the
  report's F1 block.

- Established cross-file facts for future dispatches
  (verified this session; cite, do not re-derive): (1) The
  heartbeat call chain is agent.py:287–296 (_sweep_loop —
  CancelledError re-raise :290–291, catch-all :292–295,
  sleep-and-retry :296) → _sweep_and_beat :298–320 (probe_all
  :305, CancelledError :306–307, sweep-failure beat-skip
  :308–310, asyncio.to_thread beat :313–315, belt-and-braces
  except :316–319); the client is ArcticBaseClient
  (agent.py:263–265) — a blocking urllib client run via
  to_thread, not async. (2) health.py `_heartbeat_line`
  (:102–117) is the ONLY reader of heartbeat state —
  last_error via getattr at :106, last_beat_at at :114 — so
  /health surfaces the beat's own error strings, and no other
  path reads them. (3) The 4 remaining p5 cannot_tells are
  server-side/Pi-side and will stay so for future dispatches:
  ArcticBase server behavior (spec :430–432, §8.2; ArcticBase
  absent from repo and venv), the 206 B/row measurement (spec
  §9 :477), and the Pi status page (100.97.133.126) — none
  host-checkable. (4) heartbeat.py is fully synchronous (zero
  async/await) and the "never raises" contract is enforced
  in-file by the :73–85 try; the :60–62 rationale is stale
  (W4) — cite the in-file try, not the rationale, for the
  property.

- Audit record: established_context.md wc -l verified 2359
  before adjudicating (brief requirement; also confirmed in
  the RETURN); after this append the file ends at line 2511
  (this block's last line) — the next dispatch's brief must
  verify that new wc -l. Quote check 31/31, 0 mismatches, 1
  offset WARN (p3:3 claimed :84 `self._ensured = False`; the
  matcher hit the identical line at :54 — the __init__
  initialization — first; the claimed line verified correct) —
  scratch /tmp/opencode/pare-audit/
  quote_check_heartbeat28.py. Rejects characterized
  pre-dispatch by synthesis (scratch
  /tmp/opencode/pare-audit/char_rejects28.py — the subagent
  reported the rejects file "not accessible"): 2 rows, both
  quote_mismatch, 0 dups, 0 unparsed; both off-by-one
  caller-side rows — rej1 claimed :24 (the text is at :25,
  "loop (`asyncio.to_thread`) -- a blocking urllib
  call…"), rej2 claimed :25 (text at :26, "stall every
  channel…") — the claimed source text is in this file's OWN
  module docstring; both claims TRUE (the to_thread wrap at
  agent.py:313–315; the blocking urllib client per the
  adjudicated arcticbase.py urlopen :94); the families are
  covered by kept rows p5:12/p5:2/p5:20 — no lost leads.
  Subagent RETURN: write DENIED — 14th of the audit (14
  denied vs 4 non-denied); "Ruled out: 31 leads" counts
  p5:21; "p5 verdicts seen: consistent=18 contradicted=0
  cannot_tell=4" = the subagent's ADJUDICATED tallies, not
  raw (raw measured 14/8/0 — the 4 non-consistencies = 3
  cross-file resolutions + 1 → W4; not a miscount). ONE flip
  by synthesis: p5:21 → W4 — first synthesis-side flip INTO a
  finding (the two prior synthesis-side flips moved leads OUT
  of findings; W3 was filed from a lead the subagent had left
  cannot_tell). Slot state: Qwen3.6-35B-A3B-UD-IQ4_NL_XL
  loaded on egpu (used), Qwen3.8-27B-UD-Q6_K on main, gemma-
  4-26b-a4b-it-q4_k_m unloaded — 9th recorded slot deviation;
  proceeded per the dispatch-19 precedent (no impact —
  reviewer-egpu is pinned to the loaded Qwen3.6). Citation
  base 5002ae9→5eed579 (tree code-identical; 0 commits touch
  pare/ bench/ scripts/ since 050751e). Do not re-file any of
  the 31 leads; W4 is this file's only finding.

pare/repeat_guard.py (dispatch 29, task 1/1 — 31 leads:
 p2(1)+p3(8)+p5(22); p1 and p4 are `{"none": true}`; report
 docs/audit/qwen/verified/pare_repeat_guard.1.verified.md,
 persisted by synthesis after re-adjudication — 15th denied
 write): zero findings, 31 ruled out. FILE NOW FULLY ADJUDICATED
 (31 leads in a single task; 19th file).

- Rulings (31 ruled out; no re-filing): p2 1/1 — :37 the
  `except (TypeError, ValueError)` in _signature (:35–38) is a
  deliberate fallback, not a swallow: json.dumps(...,
  default=str) (:36) serializes the common non-JSON-native
  cases; repr(arguments) (:38) is the last resort and always
  yields a stable str key; no error becomes a misleading
  success. p3 8/8 — the file has ZERO async/await (verified by
  count); the guard is constructed fresh per turn (agent.py:602)
  and every method is a straight-line synchronous
  read-modify-write with no await between read and write, so no
  write can interleave on the single-threaded event loop; the
  __init__ assignments (:67–68) are constructor-local with no
  cross-path consumer. p5 22/22 — raw consistent=20 (rows 1–16,
  18–21) / cannot_tell=2 (rows 17, 22) / contradicted=0; all 20
  consistent verified TRUE by synthesis (full re-read, all 135
  lines); both cannot_tells resolved consistent cross-file —
  p5:107 (line 107, the tripped() docstring "used to escalate a
  confirmed spin to the operator"): agent.py:809
  guard.tripped(...) (POLL_TOOLS exempted) → :811
  guard.entry(...) → :812 spin_question(...) → :814–815
  _settle_and_handback → :816 return — the established trigger-1
  call site (the trigger-1 comment at agent.py:644–646); p5:121
  (line 121, the entry() docstring "callers outside this module
  should use this instead of reaching into _seen/_Entry"): the
  sole entry() consumer is agent.py:811 — the operator-handback
  question builder, exactly the documented purpose — and a
  repo-wide grep finds no _seen/_Entry access outside
  repeat_guard.py (pare/, tests/, bench/, scripts/; the test
  subclass tests/test_publish_artifact_descriptor.py:466 also
  respects the public API); the "should" is prescriptive for
  future callers, and the verifiable kernel (read-only accessor
  :122–123, the sole external consumer uses it, no in-repo
  private access) is TRUE.

- Established cross-file facts for future dispatches
  (verified this session; cite, do not re-derive): (1) The
  spin-handback trigger-1 chain is agent.py:809–816: `if
  tc.name not in POLL_TOOLS and guard.tripped(tc.name,
  tc.arguments):` → pat from arguments :810 → `total,
  last_result = guard.entry(...) or (0, "")` :811 → `q =
  spin_question(...)` :812 → `for message in
  _settle_and_handback(q, done_ids): yield message` :814–815 →
  `return` :816; the guard is constructed fresh per turn at
  agent.py:602 (`guard = RepeatGuard()`), and the non-tripped
  short-circuit path returns guard.blocked(...) (agent.py:817).
  (2) repeat_guard.py is the only in-repo owner of the
  _seen/_Entry state — zero external private access anywhere
  (pare/, tests/, bench/, scripts/); entry() is the only
  external accessor and its only consumer is agent.py:811. (3)
  repeat_guard.py is fully synchronous (zero async/await) —
  19th file fully adjudicated, zero findings.

- Audit record: established_context.md wc -l verified 2511
  before adjudicating (brief requirement; also confirmed in the
  RETURN); after this append the file ends at line 2593
  (this block's last line) — the next dispatch's brief must
  verify that new wc -l. Quote check 31/31, 0 mismatches
  (scratch /tmp/opencode/pare-audit/
  quote_check_repeat_guard29.py, whitespace-normalized exact-line
  or up-to-7-line span containment). Rejects: all 5 rejects
  files for this file are 0 bytes — nothing to characterize.
  Subagent RETURN: write DENIED — 15th of the audit (15 denied
  vs 4 non-denied); "Ruled out: 31 leads" is exact; "p5 verdicts
  seen: consistent=19 contradicted=0 cannot_tell=2" = the 16th
  recorded RETURN miscount (raw measured 20/0/2; the report's
  own consistent-row list carries 20 rows). Slot state:
  Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu (used),
  Qwen3.8-27B-UD-Q6_K on main, gemma-4-26b-a4b-it-q4_k_m
  unloaded — 10th recorded slot deviation; proceeded per the
  dispatch-19 precedent (no impact — reviewer-egpu is pinned to
  the loaded Qwen3.6). Citation base 5eed579→732b397 (tree
  code-identical; 0 commits touch pare/ bench/ scripts/ since
  050751e). Do not re-file any of the 31 leads; zero findings
  for this file.

pare/commands/mitm.py (dispatch 30, task 1/1 — 30 leads:
 p2(9)+p4(4)+p5(17); p1 and p3 are `{"none": true}`; report
 docs/audit/qwen/verified/pare_commands_mitm.1.verified.md,
 persisted by synthesis after re-adjudication — 16th denied
 write): zero findings, 29 ruled out + 1 cannot_tell (p5:24
 — the `up` docstring claim that the daemon prints the
 mitmweb UI URL on its own line: the external pare-mitm-
 daemon binary is not in this repo and the test suite mocks
 `_launch_daemon`, so NOT resolvable in-repo; closed, not a
 finding). FILE NOW FULLY ADJUDICATED (30 leads in a single
 task; 20th file).

- Rulings (30 closed: 29 ruled out + 1 cannot_tell; no re-
  filing): p2 9/9 — p2-A:32 the FileNotFoundError arm
  re-raises as DaemonNotFound(_NOT_FOUND) (:33) — the
  install hint (_NOT_FOUND, :12–14) delivered by the :64
  handler — deliberate error conversion with a helpful
  message, not a swallow; p2-A:64 the (DaemonNotFound,
  FileNotFoundError) handler — the FileNotFoundError arm is
  UNREACHABLE (the only spawn is _launch_daemon :28–33,
  which converts FNE→DaemonNotFound at :32–33; communicate()
  :34 does not spawn) — defensive redundancy only, both arms
  yield the same correct message, no reachable trigger, no
  consequence, no skipped step — the subagent's proposed F2
  [Q] ruled out (not the Q1/Q2 gap class — a gap that would
  skip cleanup or misattribute a failure if a rare trigger
  fired — and not the speculative-future-drift class this
  audit declines to file); p2-A:83 the (JSONDecodeError,
  ValueError) arm yields "mitm capture_health returned
  no/invalid JSON — is the daemon running? (/mitm up)"
  (:84–86) — controlled, honest, nothing swallowed or passed
  (the ValueError alongside its subclass JSONDecodeError is
  a standard idiom); p2-B:29 the create_subprocess_exec sits
  INSIDE the try at :28–31 (awaited; result assigned to proc
  and used at :34–35); p2-B:63 inside the try at :62–66
  (awaited; rc checked at :67, output relayed at :68);
  p2-B:34 genuinely un-try'd (subagent HOLDS) — the only
  realistic raise is CancelledError, which propagates
  correctly; any other raise propagates out of
  _launch_daemon, past the :62–66 try (which catches only
  DaemonNotFound/FileNotFoundError), through
  CommandRegistry.dispatch (agent_core/
  commands/registry.py:49 — no guard) and handle_command
  (pare/agent.py:557–564 — no guard) to the daemon's
  standard handler error path: logged, no false success, and
  NO in-file cleanup step to skip (the daemon's lifetime is
  operator-managed via /mitm down — the :51 description — so
  an orphaned daemon after a cancelled `up`, reachable only
  via cancellation, is the daemon's intended lifetime
  model); not the A1 class (no skipped cancellation /
  stop_liveness / close_all); p2-B:77 genuinely un-try'd
  (subagent HOLDS) — upstream the :73–76 unavailable() guard
  yields the reason and returns before the call when the
  worker cannot serve it (pare/commands/_frida.py:20–32 —
  advisory; enforcement stays in RiskAwareToolPool.call_tool,
  whose refusals — denial / undeliverable / timeout — return
  error-shaped results, risk_pool.py:518–523, rather than
  raising) and any residual raise propagates to the
  framework's standard command error path (registry.py:49 /
  agent.py:557–564 — no guard, logged, no false success, no
  cleanup step to skip); downstream isError handled :78–80
  and the result parsed in the guarded try :81–87; p2-B:82
  NOT an await at all — a synchronous json.loads inside the
  guarded try at :81–87 (p2 part-B synchronous-call
  mislabel, instance #1); p2-C:29 proc kept (assigned) and
  used at :34–35 (communicate + returncode) — properly
  tracked, not fire-and-forget. p4 4/4 — p4:29 spawns the
  external pare-mitm-daemon binary, fully handled (FNE →
  DaemonNotFound → the :64–66 friendly message; rc surfaced
  at :67 as the "(exit {rc}) " prefix; full output relayed
  :68, per the :22–27 docstring's stated design); p4:72 a
  lazy in-repo import inside run — no external effect (kind
  "unknown" under-label, instance #11); p4:73 a local call
  to the in-repo advisory guard (_frida.py:20–32:
  mgr.unavailable_reason(worker)) — no external effect; its
  result is consumed at :74–76 (yield reason, return)
  (instance #12); p4:77 the MCP tool call to the pare-mitm-
  mcp worker (the worker's command path is the W3-covered
  workers.yaml:97 91-char entry) — guarded by the :73–76
  unavailable check, isError :78–80, JSON :81–87; risk
  gating and operator approvals run inside call_tool itself
  (risk_pool.py:502–523) — a high/critical tier still
  prompts the operator (instance #13). p5 17/17 closed — raw
  consistent=16 (rows 1–4, 6–17) / cannot_tell=1 (row 5 —
  line 24) / contradicted=0; all 16 consistent verified TRUE
  by synthesis (full re-read, all 88 lines; every evidence
  quote re-checked); the single cannot_tell — p5:24 (line
  24, "The `up` subcommand prints the mitmweb UI URL on its
  own line") — is NOT resolvable in-repo: whether the
  external pare-mitm-daemon binary prints the UI URL is the
  binary's behavior, and the binary is not in this repo
  (_NOT_FOUND :12–14 points at `pip install -e
  ~/Projects/pare-mitm-mcp`, out-of-repo); the suite does
  not verify it either — tests/test_mitm_commands.py:51–61
  (test_up_invokes_launcher) mocks _launch_daemon to return a
  canned "mitm daemon up (proxy :8080, ui :8081, control
  :8788)" and asserts only that "daemon up" is in the
  relayed text (the mock's "ui :8081" is the test's own
  string, not the daemon's); the docstring (:22–27)
  documents external behavior and no in-repo contradiction
  exists (the W1–W4 class requires a comment affirmatively
  asserting PRESENT in-repo behavior, falsified by a direct
  read) — stays cannot_tell; closed; not a finding.

- Established cross-file facts for future dispatches
  (verified this session; cite, do not re-derive): (1) The
  standard command exception flow is UNGUARDED:
  CommandRegistry.dispatch (agent_core/
  commands/registry.py:49) and pare/agent.py:557–564
  (handle_command) — a raise out of any command propagates
  to the daemon's standard handler error path: logged, no
  false success; commands that need friendly operator-facing
  messages catch in-file (mitm.py's :62–66 and :81–87 are
  that pattern). (2) pare/commands/_frida.py's unavailable()
  (:20–32) is ADVISORY ONLY — it returns
  mgr.unavailable_reason(worker) (getattr-guarded) and never
  raises; enforcement stays in RiskAwareToolPool.call_tool,
  whose refusals (denial / undeliverable / timeout) return
  error-shaped results (risk_pool.py:518–523) rather than
  raising — risk gating and operator approvals run inside
  call_tool (risk_pool.py:502–523). (3) mitm.py:77 is one of
  only TWO direct hard-coded-worker
  tool_pool.call_tool sites in the command layer (the other
  is _frida.py:48). (4) pare/commands/mitm.py is async
  (awaits at :29/:34/:63/:77) — 20th file fully adjudicated,
  zero findings.

- Audit record: established_context.md wc -l verified 2593
  before adjudicating (brief requirement; also confirmed in
  the RETURN); after this append the file ends at line 2782
  (this block's last line) — the next dispatch's brief must
  verify that new wc -l. Quote check 30/30 hits, 0
  mismatches, 0 offset WARNs (scratch
  /tmp/opencode/pare-audit/quote_check_mitm30.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment). Rejects characterized pre-dispatch: the p5
  rejects file is 153 not_json field-per-line fragments → 17
  objects, all EXACT duplicates of kept leads (0 gate
  failures, 0 appended — canonical recover_fragments.py
  run, idempotent); p1–p4 rejects 0 bytes. FIRST recorded
  stale-brief-source-description deviation: the brief's
  "Source under audit" paragraph described the pre-base
  function-based version (module functions up()/
  down()/status()/unavailable()/mitm(args), subprocess.Popen,
  proc.communicate(timeout=2/5), `except OSError: return`,
  `except ImportError: return "pare-mitm daemon not installed
  — pip install pare[mitm]"`) that does not exist at HEAD;
  the actual file is the class-based `Mitm(Command)` with
  _launch_daemon (:21–35) / _result_text (:38–42) and
  asyncio.create_subprocess_exec — the version since
  eb9a860/e9edf9f/1ed65c7, all pre-audit-base 050751e (tree
  code-identical since); the stale text was the narrative
  paragraph only — the 30 leads' own quotes (the canonical
  input) all matched the actual file (30/30) and the
  subagent, per the brief's ground rule, read the file in
  full, flagged the mismatch in its RETURN (its F1 [W][Low]),
  and adjudicated against the file, not the description. The
  subagent's five proposed findings re-adjudicated by
  synthesis: F1 [W][Low] "Dispatch description does not
  match actual source code" = the dispatch artifact (no code
  finding — recorded in notes.md, no findings-table entry);
  F2 [Q][Low] "Dead FileNotFoundError in except clause at
  mitm.py:64" ruled out (unreachable; defensive redundancy;
  no trigger/consequence/skipped step — see p2-A:64); F3 [Q]
  [Low] "Unverifiable claim about external daemon behavior at
  mitm.py:24" = the p5:24 cannot_tell (not a finding); F4
  [Q][Low] + F5 [Q][Low] (the p4 "unknown" kind and p2-B:82
  mislabels) = inventory label artifacts (p4 kind "unknown"
  instances #11–#13; p2 part-B synchronous-call mislabel
  instance #1 — recorded in findings.md Inventory quality).
  Subagent RETURN: write DENIED — 16th of the audit (16
  denied vs 4 non-denied); "Confirmed: 0 findings"; "Ruled
  out: 18 leads" (actual 30 closed) = the 17th recorded
  RETURN miscount (plain count slip — the report's own per-
  lead rulings cover all 30 — 13 p2/p4 + 17 p5 — no lead
  changed class); "p5 verdicts seen: consistent=16
  contradicted=0 cannot_tell=1" — EXACT against raw (no p5
  miscount); "Unverifiable: p5:24 claim 4 (external daemon
  behavior)" — exact. Slot state: Qwen3.6-35B-A3B-UD-
  IQ4_NL_XL loaded on egpu (used), Qwen3.8-27B-UD-Q6_K on
  main, gemma-4-26b-a4b-it-q4_k_m unloaded — 11th recorded
  slot deviation; proceeded per the dispatch-19 precedent
  (no impact — reviewer-egpu is pinned to the loaded
  Qwen3.6). Citation base 732b397→36065d1 (tree code-
  identical; 0 commits touch pare/ bench/ scripts/ since
  050751e). Do not re-file any of the 30 leads; the p5:24
  cannot_tell stays closed-unresolvable-in-repo; zero
  findings for this file.

pare/tui/session.py (dispatch 31, task 1/1 — 30 leads:
 p2(5)+p3(4)+p4(5)+p5(16); p1 is `{"none": true}`; report
 docs/audit/qwen/verified/pare_tui_session.1.verified.md,
 persisted by synthesis after re-adjudication — 17th denied
 write): zero findings, 26 ruled out + 4 p5 cannot_tells
 resolved consistent cross-file via agent_core/client.py.
 FILE NOW FULLY ADJUDICATED (30 leads in a single task;
 21st file).

- Rulings (30 closed: 26 ruled out + 4 cannot_tells resolved
  consistent; no re-filing): p2 5/5 — p2-A:129 the
  CancelledError re-raise keeps the deliberate-stop path
  (stop()'s :86 cancel) off :133/:135 — the :120–121
  "deliberate shutdown, not a connection loss" contract;
  p2-A:131 the read-error arm — logged :132,
  DaemonDisconnected("error") :133, return :134 — the
  :33–36 documented design; p2-A:144 the required
  subscriber isolation (the :138–140 "must not wedge the
  reader loop" contract) — logs and continues; p2-B:76 NOT
  an await — an asyncio.create_task site (p2 part-B
  create_task mislabel, instance #2 — instance #1
  pare/agent.py:266); p2-C:76 the task kept (assigned to
  _reader_task) and cancelled+awaited in stop() :84–88.
  p3 4/4 — :59 zero-I/O ctor plain store (DaemonConnection
  ctor zero-I/O too, client.py:31–35); :76 unconditional
  store — the :69 guard read feeds the :70 raise, not the
  write, and the assignment is one synchronous statement —
  no lost-update window despite the :75 await; :84 atomic
  tuple swap (one synchronous expression) — the
  idempotency pattern; :115 synchronous GIL-atomic append
  and the reader iterates a list() copy (_dispatch :141).
  p4 5/5 — :58 no external effect (ctor zero-I/O — the
  socket opens in connect(), client.py:39–41); :75
  propagates, no in-file cleanup step; :89 guarded
  downstream (close() idempotent, client.py:71–80); :110
  propagates, send side stateless (client.py:51–55
  write-only); :127 guarded HERE :126–134
  (failure_handled_here: yes — CancelledError re-raised
  :129–130, Exception → log+dispatch :131–134, EOF → :135).
  All five p4 rows carry the inventory's kind "db"/target
  "computed" over-label (instances #14–#18). p5 16/16
  closed — raw 12 consistent (rows 4–13, 15, 16 — lines
  11/12/13/34/36/39/47/65/81/82/107/123) / 4 cannot_tell
  (rows 1/2/3/14 — lines 4/6/8/105) / 0 contradicted; the
  4 cannot_tells are the module docstring's
  DaemonConnection claims, resolved consistent against the
  installed agent_core/client.py (receive's "Does NOT hold
  _read_lock" docstring :60–62 + lock-free loop :65–69; the
  chat/command/command_stream helpers' `async with
  self._read_lock` :93/:116/:139 with readlines :99/:124/
  :147; send write-only :51–55); the 12 consistent verified
  TRUE by synthesis (full re-read, all 147 lines; every
  evidence quote re-checked; the "only thing in pare.tui"
  claim by repo-wide grep — session.py the sole code owner,
  app.py:438/:815 comments only).

- Established cross-file facts for future dispatches
  (verified this session; cite, do not re-derive): (1)
  agent_core is an INSTALLED package (1.13.0 in
  .venv/lib/python3.12/site-packages/), NOT in the repo;
  (2) receive() client.py:57–69 does NOT hold _read_lock
  (docstring :60–62); (3) the chat/command/command_stream
  helpers take the lock :93/:116/:139 with readlines
  :99/:124/:147; (4) send() :51–55 is write-only —
  concurrent writer fine, second reader not; (5) ctor
  :31–35 is zero-I/O, the socket opens in connect()
  :39–41 with a FRESH lock :44; (6) close() :71–80 is
  idempotent; (7) pare/tui/session.py is async (awaits
  :75/:87/:89/:94/:98/:110/:127) — 21st file fully
  adjudicated, zero findings.

- Audit record: established_context.md wc -l verified 2782
  before adjudicating (brief requirement; also confirmed in
  the RETURN); after this append the file ends at line 2896
  — the next dispatch's brief must verify that new wc -l.
  Quote check 30/30 hits, 0 mismatches, 3 benign span
  NOTEs (p5:8/36/123 — exact after normalization; scratch
  /tmp/opencode/pare-audit/quote_check_session31.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment). Rejects 198 not_json fragments → 22
  objects = 16 EXACT + 6 gate failures (line-split
  docstring artifact class, dispatches 14/16 — fails at
  lines 4/49/50/113/121/139; both families' verdicts: (a)
  raising-subscriber — inner try/except :142–147
  catches-logs-continues so a raising subscriber never
  reaches _read_loop's :131–134; (b) sync fan-out — no
  await between :127 decode and :128 dispatch +
  single-threaded event loop + list() copy :141 →
  synchronous in-order fan-out; line 4 = p5:4 family, line
  121 = p5:36 family — no lost leads, no new leads);
  p1–p4 rejects 0 bytes. Subagent RETURN: write DENIED —
  17th of the audit (17 denied vs 4 non-denied);
  "Confirmed: 1 finding — [W][Low] p5:4/6/8/105
  'cannot_tell' claims resolved as consistent after
  following agent_core chain — session.py:4,6,8,105" —
  re-adjudicated as the cannot_tell-resolution block
  mislabeled (docstring ACCURATE — no in-repo comment
  falsified by a direct read — not the W1–W4 class; no
  findings-table entry); "Ruled out: 29 leads (report has
  reasons)" (actual 30) = 18th recorded RETURN miscount;
  "p5 verdicts seen: consistent=16 contradicted=0
  cannot_tell=0" = ADJUDICATED tally (raw 12/4/0 —
  disclosed in its own Notes — not a miscount, dispatch-28
  precedent); "Quote/schema mismatches: none";
  "Unverifiable: none". Slot state: Qwen3.6-35B-A3B-UD-
  IQ4_NL_XL on egpu (used), Qwen3.8-27B-UD-Q6_K main,
  gemma-4-26b-a4b-it-q4_k_m unloaded — 12th recorded slot
  deviation; proceeded per dispatch-19 precedent. Citation
  base 36065d1→3c300b2 (tree code-identical; 0 commits
  touch pare/ bench/ scripts/ since 050751e). Do not
  re-file any of the 30 leads; the 4 resolved cannot_tells
  (p5 lines 4/6/8/105) stay closed-consistent; zero
  findings for this file.

pare/tools/read_vault_doc.py (dispatch 32, task 1/1 — 26
leads: p2(2)+p4(1)+p5(23); p1 and p3 are `{"none": true}`;
report docs/audit/qwen/verified/pare_tools_read_vault_doc.
1.verified.md, persisted by synthesis after re-adjudication
— 18th denied write): zero findings, all 26 ruled out.
FILE NOW FULLY ADJUDICATED (26 leads in a single task;
22nd file).

- Rulings (26 closed, all ruled out; no re-filing): p2 2/2
  — p2-A:47 the FileNotFoundError arm :47–49 returns a
  JSON error string (no log/re-raise); p2-A:50 the broad
  Exception arm :50–52 returns type+message :51–52 — both
  correct per the Tool base-class contract (agent_core/
  tools/base.py:28-30: "errors that should reach the LLM
  are returned as descriptive strings, not raised"); the
  executor's catch-all (agent_core/tools/executor.py:130-
  131) is a safety net, not the primary mechanism. p4 1/1
  — :46 `await ctx.agent.retrieval.get_document(doc_id)` is
  the file's only external effect: kind "http" GENUINE
  (RetrievalClient.get_document is an httpx GET,
  agent_core/retrieval.py:66-68; timeout 30.0 at :30;
  ValueError :64–65 on path-traversal doc_id; 404→
  FileNotFoundError :69–70), guarded HERE :45–52
  (failure_handled_here: yes); `target: "computed"` over-
  labeled — the "computed" value is the doc_id at :41, the
  effect is the retrieval-service call — instance #19 of
  the p4 over-label family. p5 23/23 closed — raw 23
  consistent / 0 contradicted / 0 cannot_tell, every one
  verified TRUE by synthesis (full re-read, all 61 lines;
  every evidence quote re-checked — including the p5:30
  quote, a true substring of line 30 missing only the
  line's leading `"`).

- Established cross-file facts for future dispatches
  (verified this session; cite, do not re-derive): (1)
  agent_core/tools/base.py:28-30 — the Tool contract:
  run() "must return a string; errors that should reach
  the LLM are returned as descriptive strings, not raised.
  Unhandled exceptions are caught by the executor and
  converted"; (2) the executor's catch-all is agent_core/
  tools/executor.py:130-131 (`except Exception as exc:
  return f"Error in {name}: {exc}"`, CancelledError re-
  raised :128–129) — a safety net, not the primary error
  path; (3) RetrievalClient.get_document (agent_core/
  retrieval.py:57–72) is an httpx GET (:66–68, timeout
  30.0 at :30), ValueError on a path-traversal doc_id
  (:64–65), 404→FileNotFoundError (:69–70), and returns a
  dict with keys id, name, collection, summary, content,
  metadata (:60); (4) `agent.retrieval = RetrievalClient(
  ...)` is wired in agent_core/runtime.py:107–109, so a
  tool's `requires = ("retrieval",)` (read_vault_doc.py:
  35) is satisfied by the framework; (5) pare/tools/
  read_vault_doc.py is async (single await :46) — 22nd
  file fully adjudicated, zero findings.

- Audit record: established_context.md wc -l verified
  2896 before adjudicating (brief requirement; also
  confirmed in the RETURN); after this append the file
  ends at line 2992 — the next dispatch's brief must
  verify that new wc -l. Quote check 26/26 hits, 0
  mismatches, 1 benign span NOTE (p5:30 — quote fully
  contained on line 30, missing the line's leading `"`;
  exact after normalization; scratch
  /tmp/opencode/pare-audit/quote_check_read_vault_doc32.
  py). Rejects: the p5 rejects file is 1881 bytes / 6
  well-formed quote_mismatch objects — a NEW sub-flavor vs
  the not_json fragment class: wrap spans (line 6 spans
  the :5→:6 module-docstring wrap; five line-23 rows span
  the :22→:23 `description` string wrap) — every quote a
  true substring once the adjacent string literals are
  dequoted/joined (verified mechanically); all verdict
  "consistent"; not a verification gap, no lost leads, no
  new leads; p1–p4 rejects 0 bytes. Subagent RETURN:
  write DENIED — 18th of the audit (18 denied vs 4 non-
  denied); the full report was returned in the RETURN;
  "Ruled out: 26 leads" EXACT (no RETURN miscount this
  dispatch — contrast dispatch 31's 18th recorded
  miscount); "p5 verdict tallies (RAW mechanical tallies
  over the kept jsonl): consistent=23, contradicted=0,
  cannot_tell=0" EXACT against raw; "Quote/schema
  mismatches: none"; "Unverifiable: none". Slot state:
  Qwen3.6-35B-A3B-UD-IQ4_NL_XL on egpu (used), Qwen3.8-
  27B-UD-Q6_K main, gemma-4-26b-a4b-it-q4_k_m unloaded —
  13th recorded slot deviation; the re-check ran via
  direct llama-server queries (egpu :8084, main :8081)
  instead of the manager /v1/models (:11434) — the
  manager token file /etc/llama/manager-token.env is 640
  root:_llama-mgr, unreadable as `edible` (its not-world-
  readable state itself satisfies the S drift check);
  proceeded per dispatch-19 precedent (no impact —
  reviewer-egpu is pinned to the loaded Qwen3.6).
  Citation base 3c300b2→65db492 (tree code-identical; 0
  commits touch pare/ bench/ scripts/ since 050751e). Do
  not re-file any of the 26 leads; zero findings for this
  file.

scripts/check_arcticbase_md_escaping.py (dispatch 33, task
1/1 — 24 leads: p2(2)+p3(5)+p5(17); p1 and p4 are `{"none":
true}`; +1 recovered p3 rejects fragment adjudicated as a
25th lead; report docs/audit/qwen/verified/
scripts_check_arcticbase_md_escaping.1.verified.md,
persisted by synthesis after re-adjudication — 19th denied
write): zero findings, all 25 ruled out. FILE NOW FULLY
ADJUDICATED (24 kept leads + the recovered line-79
fragment; 23rd file).

- Rulings (25 closed, all ruled out; no re-filing): p2 2/2
  — p2-A:38 and p2-A:53 both catch ImportError specifically
  (not bare/broad Exception) and call sys.exit with a
  descriptive message — correct fail-loud behavior for a
  check script, the opposite of error swallowing. p3 6/6 —
  the file is purely sync single-threaded (no asyncio, no
  threading, no multiprocessing, no file I/O, no network,
  no awaits): the :72 constructor __init__ assignment, the
  :76/:79/:83 handle_starttag appends, and the :118/:125
  main-local `leaks` list writes have no concurrent
  readers or cross-path reads (p3:79 = the recovered
  line-79 rejects fragment, cap-truncated, all fields
  recoverable, quote verified against source line 79,
  cited "p3:79 (recovered)"). p5 17/17 closed — raw
  tallies over the kept jsonl consistent=9 /
  contradicted=0 / cannot_tell=8 (EXACT); all 9
  consistent verified TRUE by synthesis (full re-read,
  all 147 lines, every in-file cite); all 8 cannot_tells
  resolved consistent cross-file by the subagent against
  the sibling ArcticBase checkout (HEAD bbf9a7e — FIRST
  dispatch granted it; READ-ONLY, ranged reads only),
  verified by synthesis's own ranged reads: p5:5/:6/:11
  via render.py:21-33 `_make_md` (the tasklists fallback
  `except Exception: pass` at :30-32 — ImportError ⊂
  Exception, so the script docstring's "swallows the
  ImportError" is accurate), p5:9/:10 via backend/
  pyproject.toml:13 `mdit-py-plugins>=0.4` + render.py:
  27-29 (render.py loads tasklists_plugin), p5:15/:16 via
  MdViewer.svelte:32 (the iframe has no `sandbox`
  attribute), p5:7 the forward-looking drift statement
  true by construction.

- Established cross-file facts for future dispatches
  (verified this session against the sibling ArcticBase
  checkout at /mnt/secondary/projects/ArcticBase, HEAD
  bbf9a7e; cite, do not re-derive): (1) ArcticBase
  backend/src/arctic_base/api/render.py:21-33 `_make_md`
  — builds the shared md renderer with tasklists_plugin;
  the :30-32 fallback is `except Exception: pass` (any
  import failure — ImportError included — silently falls
  back to default rendering without the plugin); its
  structure is an exact mirror of PARE's
  build_renderer (scripts/check_arcticbase_md_escaping.
  py:42-60), which is the drift the script checks for.
  (2) ArcticBase backend/pyproject.toml:13 —
  `mdit-py-plugins>=0.4` is a DECLARED backend dependency
  (so the plugin is expected present in a correct
  install). (3) ArcticBase frontend/src/lib/themed/
  MdViewer.svelte:32 — the preview iframe carries NO
  `sandbox` attribute; rendered markdown executes scripts
  in the page context (render.py:97-137 serves it). (4)
  ArcticBase is a CONSUMED dependency of PARE (URL-based
  client), not modified by PARE; the p5 claims about it
  are true statements about ArcticBase, not PARE
  findings. (5) scripts/check_arcticbase_md_escaping.py
  is sync single-threaded (no awaits/threads/IO beyond
  print) — 23rd file fully adjudicated, zero findings.

- Audit record: established_context.md wc -l verified
  2992 before adjudicating (brief requirement; also
  confirmed in the RETURN); after this append the file
  ends at line 3107 — the next dispatch's brief must
  verify that new wc -l. Quote check 24/24 hits, 0
  mismatches, 2 benign span NOTEs (p5:12/p5:13 — quote on
  line 68 omits one `"` of the `"""` triple-quote
  delimiter; fully contained on line 68; scratch
  /tmp/opencode/pare-audit/quote_check_arcticbase33.py).
  Known off_by_one: p5 lead 2 evidence_line 146 —
  evidence_quote "raise SystemExit(main())" sits on line
  147 (line 146 is `if __name__`). Rejects: the p5
  rejects file (153 not_json field-per-line fragments)
  reassembles 1:1 full-tuple-identical with the 17 kept
  leads — a degenerate-format run recovered 2026-11-15
  (this pass is one of the 29 zero-byte p5 passes); no
  gap, no lost leads, no new leads. The p3 rejects file
  (1 fragment, cap-truncated, all fields recoverable) =
  the audit's only true lost lead — the line-79
  handle_starttag append — recovered into the brief as
  the 25th lead and adjudicated; p1/p2/p4 rejects 0
  bytes. Subagent RETURN: write DENIED — 19th of the
  audit (19 denied vs 4 non-denied); the full report was
  returned in the RETURN; "Ruled out: 25 leads" EXACT (no
  RETURN miscount this dispatch); "p5 verdicts seen (raw
  tallies over kept jsonl): consistent=9, contradicted=0,
  cannot_tell_from_this_file=8" EXACT against the kept
  jsonl; "Quote/schema mismatches: none";
  "Unverifiable: none"; synthesis spot-checks (p2-A:38,
  p2-A:53, p5:5, p5:9, p5:15, p5:16, p3:79 recovered) all
  hold — no subagent ruling was flipped. Slot state:
  Qwen3.6-35B-A3B-UD-IQ4_NL_XL on egpu (used), Qwen3.8-
  27B-UD-Q6_K main, gemma-4-26b-a4b-it-q4_k_m unloaded —
  14th recorded slot deviation; the re-check ran via
  direct llama-server queries (egpu :8084, main :8081)
  instead of the manager /v1/models (:11434) — the
  manager token file /etc/llama/manager-token.env is 640
  root:_llama-mgr, unreadable as `edible` (its not-world-
  readable state itself satisfies the S drift check);
  proceeded per dispatch-19 precedent (no impact —
  reviewer-egpu is pinned to the loaded Qwen3.6).
  Citation base 65db492→2ea5d9c (tree code-identical; 0
  commits touch pare/ bench/ scripts/ since 050751e;
  2ea5d9c is the docs-only dispatch-32 closeout). Do not
  re-file any of the 24 kept leads or the recovered line-
  79 lead; zero findings for this file.

pare/tui/prefs.py (dispatch 34, task 1/1 — 22 leads:
p2(8)+p3(1)+p4(9)+p5(4); p1 is `{"none": true}` (15
bytes, verified pre-dispatch); report
docs/audit/qwen/verified/pare_tui_prefs.1.verified.md,
persisted by synthesis after re-adjudication — 20th
denied write): zero findings, all 22 ruled out. FILE
NOW FULLY ADJUDICATED (24th file).

- Rulings (22 closed, all ruled out; no re-filing):
  p2 8/8 — p2-A:35 FileNotFoundError silently returns
  None (missing file is documented design for a
  preferences config); p2-A:37 OSError/
  UnicodeDecodeError caught with logger.warning then
  None (documented "unreadable" fallback); p2-A:42
  json.JSONDecodeError caught with logger.warning then
  None (documented "corrupt" fallback); p2-A:81
  BaseException in save_theme's inner block cleans up
  the temp file then re-raises (no error hiding);
  p2-A:84 the OSError swallow on os.unlink(tmp) is
  minor cleanup only (the outer BaseException
  re-raises, so the save failure still propagates);
  p2-A:87 OSError caught with logger.warning and
  return False (matches the docstring "Returns False,
  with a warning, on any failure."). p2-B:1 and
  p2-C:1 are mislabeled leads — both quote the line-1
  module docstring; the file contains no async code at
  all (grep for await/async def/create_task/asyncio =
  0, confirmed by full re-read). p3 1/1 — p3:72
  `data["theme"] = theme` operates on a local dict
  (`data = _read(path) or {}`); no concurrent
  readers, no awaits, purely synchronous save. p4 9/9
  — p4:25 `kind: "env_read"` over-label (`env` is a
  Mapping[str, str] parameter, not os.environ; local
  dict lookup — instance #20 of the p4 over-label
  family, #19 was dispatch 32's read_vault_doc
  p4:46); p4:34 read_text guarded by try/except
  :33–:39 (failure returns None with warning); p4:74
  mkdir inside outer try/except OSError :73–:89
  (failure returns False with warning); p4:75 mkstemp
  inside the outer try/except OSError; p4:77 os.fdopen
  inside both the outer OSError and inner BaseException
  handlers; p4:78 json.dump, p4:79 fh.write, p4:80
  os.replace all inside the inner BaseException handler
  (failure triggers cleanup and re-raise); p4:83
  os.unlink is the cleanup handler itself (its own
  OSError swallowed — minor cleanup only). p5 4/4 —
  raw tallies over kept jsonl consistent=4 /
  contradicted=0 / cannot_tell=0 (EXACT), all 4
  consistent verified TRUE by synthesis's full 90-line
  re-read: p5:3 load_theme extracts only "theme" while
  save_theme preserves other keys; p5:32 _read warns
  at :38 and :43 for unreadable/corrupt; p5:68 :71
  reads existing data, :72 sets only "theme", the full
  dict is written; p5:70 consistent in substance —
  every reachable failure path returns False with a
  warning; the inner `except BaseException` re-raises
  non-OSError, but `data` is {} or json.loads output
  so it is always JSON-serializable and json.dump
  cannot raise TypeError (the only escape is
  unreachable — not a W finding: the in-repo comment
  is not falsified by a direct read).

- Audit record: established_context.md wc -l verified
  3107 before adjudicating (brief requirement; also
  confirmed in the RETURN); after this append the file
  ends at line 3224 — the next dispatch's brief must
  verify that new wc -l. Quote check 22/22 hits, 0
  mismatches, 0 NOTEs (+ 4/4 p5 evidence hits; scratch
  /tmp/opencode/pare-audit/quote_check_prefs34.py).
  Rejects: the p4 rejects file (4798 bytes / 81
  not_json field-per-line fragments) reassembles 1:1
  stream-order-identical (except the gate-stamped
  `file` field) with the 9 kept leads — a
  degenerate-format run recovered 2026-11-15; no gap,
  no lost leads, no new leads. The p5 rejects file
  (6549 bytes / 90 not_json fragments) reassembles to
  10 objects: the 4 kept leads (1:1 except `file`)
  plus 6 wrap-span extras — p5:5 (spans :3→:6), p5:6
  (spans :5→:6), p5:23 (spans :23→:24), p5:31 (spans
  :31→:32), p5:55 (spans :55→:56), p5:69 (spans
  :68→:69) — each quote a true substring once the
  adjacent string literals are dequoted/joined
  (verified mechanically), all verdict "consistent";
  not a verification gap, no lost leads, no new leads;
  left untouched for the step-8 manual p5-rejects
  review (dispatch-32 precedent). p1/p2/p3 rejects 0
  bytes. Subagent RETURN: write DENIED — 20th of the
  audit (20 denied vs 4 non-denied); the full report
  was returned in the RETURN; "Ruled out: 21 leads" /
  "All 21 leads are ruled out" = 19th recorded RETURN
  miscount (the body covers all 22 — the 4 p5
  consistent claims were parked in the subagent's
  Notes and moved into Ruled-out per house style);
  "p5 verdicts seen (raw tallies over kept jsonl):
  consistent=4, contradicted=0, cannot_tell=0" EXACT
  against the kept jsonl; "Quote/schema mismatches:
  none"; "Unverifiable: none"; synthesis spot-checks
  (p2-A:35, p2-A:81, p2-A:84, p2-A:87, p2-B:1,
  p2-C:1, p3:72, p4:25, p4:77, p5:32, p5:68, p5:70)
  all hold — no subagent ruling was flipped. Slot
  state: Qwen3.6-35B-A3B-UD-IQ4_NL_XL on egpu (used),
  Qwen3.8-27B-UD-Q6_K main, gemma-4-26b-a4b-it-q4_k_m
  unloaded — 15th recorded slot deviation; the
  re-check ran via direct llama-server queries (egpu
  :8084, main :8081) instead of the manager
  /v1/models (:11434) — the manager token file
  /etc/llama/manager-token.env is 640 root:_llama-mgr,
  unreadable as `edible` (its not-world-readable state
  itself satisfies the S drift check); proceeded per
  dispatch-19 precedent (no impact — reviewer-egpu is
  pinned to the loaded Qwen3.6). Citation base
  2ea5d9c→53a63f8 (tree code-identical; 0 commits
  touch pare/ bench/ scripts/ since 050751e; 53a63f8
  is the docs-only dispatch-33 closeout). Do not
  re-file any of the 22 leads; zero findings for this
  file.

pare/tui/sources/fake_console.py (dispatch 35,
task 1/1 — 22 leads: p3(17)+p5(5); p1/p2/p4 are
`{"none": true}` (15 bytes each), verified pre-
dispatch; report
docs/audit/qwen/verified/
pare_tui_sources_fake_console.1.verified.md,
persisted by synthesis after re-adjudication —
21st denied write): zero findings, all 22 ruled
out. FILE NOW FULLY ADJUDICATED (25th file).

- Rulings (22 closed, all ruled out; no re-filing):
  p3 17/17 — the file is a purely synchronous
  in-memory double (sync-only TUI; the
  transcript.py / repeat_guard.py / prefs.py
  precedent): the 8 `__init__` constructor
  assignments (p3:33 `self._session = session`,
  p3:34 `self._buf = bytearray()`, p3:35
  `self._oldest_retained = 0`, p3:36
  `self._gaps: list[dict] = []`, p3:37
  `self._alive = True`, p3:38 `self._fail_read:
  Exception | None = None`, p3:39 `self._fail_send:
  Exception | None = None`, p3:40 `self.sent:
  list[bytes] = []`) are construction-time only,
  single-threaded, no awaits; p3:44
  `self._buf.extend(data)` in purely synchronous
  `feed` (no lock, no awaits between read and
  write); p3:52 `self._oldest_retained = min(head,
  self._oldest_retained + n)` is a read-modify-
  write on one line in synchronous `drop` (no
  awaits between the read and the write); p3:56
  `self._gaps.append({...})` single append in
  synchronous `gap`; p3:64 `self._alive = False` in
  synchronous `die`; p3:67 `self._fail_read = exc`
  in synchronous `fail_next_read`; p3:70
  `self._fail_send = exc` in synchronous
  `fail_next_send`; p3:81 `exc, self._fail_send =
  self._fail_send, None` — one-shot flag read and
  cleared in a single tuple assignment in `send`
  (no awaits between the read and the clear);
  p3:83 `self.sent.append(bytes(data))` — single
  append in `send`, no awaits; p3:87
  `exc, self._fail_read = self._fail_read, None` —
  one-shot flag read and cleared in a single tuple
  assignment in `read` (no awaits between the read
  and the clear). All four `async def` bodies
  (attach/status/send/read, :73/:76/:79/:85) are
  fully synchronous — grep await|asyncio|Lock|
  thread|Thread = 0 over the file, so no await
  sits between any read and its dependent write.
  p5 5/5 — raw tallies over kept jsonl
  consistent=4 / contradicted=0 / cannot_tell=1
  (EXACT): p5:19 consistent, TRUE — `gap` builds
  exactly the documented dict shape (at_cursor /
  duration_s / reason / in_progress, :56–:61);
  p5:20 consistent, TRUE — :98 filters to gaps
  whose at_cursor falls in the read's byte window
  (`start <= g["at_cursor"] <= next_cursor`); the
  inclusive end next_cursor is the read's terminal
  cursor — the interval it traversed — matching
  the docstring, so not a contradiction, no W
  finding; p5:47 consistent, TRUE — `drop`
  advances oldest_retained by n (:51–:52),
  evicting from the front of the buffer; p5:49
  consistent, TRUE — :52 clamps with min(head,
  ...) so oldest_retained can never run ahead of
  head; p5:50 cannot_tell — rationale comment; the
  cross-file referent
  (pare_hardware_mcp/ringbuffer.py:173-182, cited
  in-tree at :12-13; no lead cites :12-13) is
  absent from the repo, the venv, and the
  ArcticBase checkout (confirmatory find returned
  nothing); the :52 clamp implements the stated
  constraint, so the in-repo comment is not
  falsified by a direct read — no W finding.

- Audit record: established_context.md wc -l
  verified 3224 before adjudicating (brief
  requirement; also confirmed in the RETURN);
  after this append the file ends at line 3365 —
  the next dispatch's brief must verify that new
  wc -l. Quote check 22/22 hits, 0 mismatches, 0
  NOTEs (+ 4/4 p5 evidence hits; scratch
  /tmp/opencode/pare-audit/
  quote_check_fake_console35.py). Rejects: the p5
  rejects file (7913 bytes / 108 `not_json`
  line-fragments) reassembles to 12 objects = the
  5 kept leads (1:1 except `file`) + 7 extras —
  six `dropped`-bullet sub-claims (rejects line
  attribution :16 ×3 and :17 ×3, over source
  docstring :15–:18 — pure function of (cursor,
  oldest_retained); recomputed on every read; does
  not drain to zero after being reported; the
  counted bytes are excluded from data; they fell
  off the front of the ring buffer; they were
  never returned) + one class-docstring claim
  (rejects line :30, the class docstring at
  :29–:30 — read() reports the scripting
  conditions the way console_read would; its raw
  quote line carries an unescaped `"""`, the only
  object that does not strictly re-parse); 11
  consistent + 1 cannot_tell (the :50 rationale
  duplicate); not a verification gap, no lost
  leads, no new leads; left untouched for the
  step-8 manual p5-rejects review (dispatch-32
  precedent). p1/p2/p3/p4 rejects 0 bytes.
  Subagent RETURN: write DENIED — 21st of the
  audit (21 denied vs 4 non-denied); the full
  report was returned in the RETURN; "Ruled out:
  17 leads" = 20th recorded RETURN miscount (the
  body covers all 22 — the 5 p5 entries were
  parked in the subagent's Notes and moved into
  Ruled-out per house style); "p5 verdicts seen
  (raw tallies over kept jsonl): consistent=4,
  contradicted=0, cannot_tell=1" EXACT against
  the kept jsonl; "Quote/schema mismatches: none";
  "Unverifiable: none"; synthesis spot-checks
  (p3:44, p3:52, p3:81, p3:87, p5:19, p5:20,
  p5:47, p5:49, p5:50) all hold — no subagent
  ruling was flipped; synthesis full re-read of
  all 108 lines (every p3 write line
  :33–:40/:44/:52/:56/:64/:67/:70/:81/:83/:87 and
  all 5 p5 leads). Slot state:
  Qwen3.6-35B-A3B-UD-IQ4_NL_XL on egpu (used),
  Qwen3.8-27B-UD-Q6_K main,
  gemma-4-26b-a4b-it-q4_k_m unloaded — 16th
  recorded slot deviation; the re-check ran via
  direct llama-server queries (egpu :8084, main
  :8081) instead of the manager /v1/models
  (:11434) — the manager token file
  /etc/llama/manager-token.env is 640
  root:_llama-mgr, unreadable as `edible` (its
  not-world-readable state itself satisfies the S
  drift check); proceeded per dispatch-19
  precedent (no impact — reviewer-egpu is pinned
  to the loaded Qwen3.6). Citation base
  53a63f8→d417ea4 (tree code-identical; 0 commits
  touch pare/ bench/ scripts/ since 050751e;
  d417ea4 is the docs-only dispatch-34 closeout).
  Do not re-file any of the 22 leads; zero
  findings for this file.

pare/tools/static_analyze.py (dispatch 36,
task 1/1 — 21 leads: p2(1)+p4(2)+p5(18); p1/p3
are `{"none": true}` (15 bytes each), verified
pre-dispatch; report
docs/audit/qwen/verified/
pare_tools_static_analyze.1.verified.md,
persisted by synthesis after re-adjudication —
22nd denied write): zero findings, all 21 ruled
out. FILE NOW FULLY ADJUDICATED (26th file).

- Rulings (21 closed, all ruled out; no
  re-filing):
  p2:48 `except RuntimeError as exc:` — the
  guard covers the two docstring-declared
  RuntimeError paths (job state="failed" →
  RuntimeError _http.py:81-83; poll deadline →
  RuntimeError _http.py:85-88; the Raises block
  is _http.py:66-67). The other exceptions —
  httpx.HTTPStatusError from `raise_for_status`
  (_http.py:48/:54), httpx transport errors
  (ConnectError/TimeoutException from
  submit_job :42-49 / get_status :51-55),
  JSONDecodeError from `resp.json()` — escape
  the guard, but that escape is the documented
  "caught by the executor" path, not a defect:
  the Tool base-class contract
  (agent_core/tools/base.py:28-30) requires
  run() to return a string, errors to be
  "returned as descriptive strings, not raised",
  and states "Unhandled exceptions are caught by
  the executor and converted"; the executor's
  catch-all (agent_core/tools/executor.py:130-
  131, `except Exception as exc: return f"Error
  in {name}: {exc}"`) converts any escape to an
  in-band string surfaced to the LLM and the
  operator — no crash, no silent loss, no data
  loss. agent.py:774-780's comment names exactly
  this pattern (a ConnectError surfacing as the
  raw tool result — "the single line they need
  to distinguish a dead host from a quiet
  host"). The read_vault_doc.py precedent
  (dispatch 32) ruled out the same mechanism
  ("the executor's catch-all (executor.py:130-
  131) is a safety net, not the primary
  mechanism"). Q2 (bench/status_server.py)
  considered and distinguished: Q2's escape
  terminated at an unguarded do_GET with NO HTTP
  response — silent to the kiosk; this escape is
  caught and surfaced. Reachability is opt-in
  only: the tool's `requires`
  ("apk_re_agents_client", :41) is None by
  default (enable_apk_re_agents: bool = False,
  config.py:37; the live daemon env carries only
  PARE_ARCTICBASE_URL + PARE_MANAGER_TOKEN);
  Q/Low considered and not filed — no operator-
  visible failure.
  p4:45 `client = ctx.agent.apk_re_agents-
  client` — plain attribute read; `requires` is
  validated at registration (ToolExecutor.build,
  executor.py:65-73) so the attribute always
  exists; when it is None (the default) the
  failure lands on :47 (AttributeError), which
  is likewise caught and converted by the
  executor's catch-all → surfaced.
  p4:47 `result = await client.run_to_
  completion(apk_path=apk_path)` — the external
  effect is the HTTP POST /jobs + poll loop
  (run_to_completion _http.py:57-89 via
  submit_job :42-49 / get_status :51-55); the
  RuntimeError path is handled in-line at
  :48-49, the httpx path is caught + converted
  at the executor → both failure paths
  surfaced.
  p5 18/18 — raw tallies over kept jsonl
  consistent=12 / contradicted=0 / cannot_tell=6
  (EXACT): the 12 consistent all verified TRUE
  by synthesis's full re-read (all 58 lines):
  p5:1 (the /jobs wrapper — the tool's sole
  effect is :47), p5:3 (submits the APK —
  submit_job POSTs `{base}/jobs`,
  _http.py:44-47), p5:4 (polls until
  completion — run_to_completion's while-loop
  _http.py:71-89), p5:6 (a reference, not raw
  content — :57 appends the path string),
  p5:7 (reading findings is a separate
  operation — :55-58 return only paths),
  p5:18 (returns findings refs on completion —
  :55-58), p5:23(a) (waits for the job to
  complete — blocks to a terminal state),
  p5:23(b) (a summary of findings paths per
  analyser — :55-57), p5:49 (RuntimeError →
  "static_analyze failed: {exc}" — :49),
  p5:52 (empty results → no-findings completion
  string — :50-54), p5:55 (non-empty results →
  findings summary — :55), p5:56 (findings
  listed sorted by analyser name —
  `sorted(result.results.items())` :56). The 6
  cannot_tells: 5 resolved TRUE cross-file via
  the read-only grant to /mnt/secondary/
  apk-re-agents (HEAD 794844b — first use of
  this checkout in the audit) against the real
  pipeline file src/apk_re/coordinator/
  pipeline.py: p5:5 (findings remain on the
  shared volume — :60/:61 job_dir under
  shared_volume/findings + :96-:97/:103/:119
  per-analyser findings_file written under it),
  p5:24 (manifest_analyzer — in AGENT_NAMES
  :26-30 and a stage at :50), p5:25
  (string_extractor/network_mapper/code_
  analyzer/api_extractor — all in AGENT_NAMES
  :26-30 and stages :50-:55), p5:27 (path must
  be reachable by the shared volume — :135
  shared-volume→/work translate), p5:36
  (apk_path is on the shared volume — same :135
  + :96). One stands: p5:26 ("Use this as the
  first step on a new APK") — a usage
  recommendation in the description, not a
  code-verifiable factual claim; no
  contradiction, no W finding.

- Audit record: established_context.md wc -l
  verified 3365 before adjudicating (brief
  requirement; also confirmed in the RETURN);
  after this append the file ends at line
  3565 — the next dispatch's brief
  must verify that new wc -l. Quote check
  21/21 hits, 0 mismatches, 0 NOTEs (+ 12/12
  p5 evidence hits; scratch
  /tmp/opencode/pare-audit/
  quote_check_static_analyze36.py). Rejects:
  the p5 rejects file (12065 bytes / 171
  `not_json` line-fragments) reassembles to 19
  objects = the 18 kept leads (1:1 stream-
  order-identical, no `file` field) + 1 extra
  (rejects line 22, the description claim "
  submits an APK file to the pipeline", verdict
  consistent, evidence :47 hits, but its quote
  carries a spurious `"""` prefix → gate-fail;
  subsumed by the kept p5:23 lead); not a
  verification gap, no lost leads, no new
  leads; left untouched for the step-8 manual
  p5-rejects review (dispatch-32 precedent);
  p1/p2/p3/p4 rejects 0 bytes (scratch
  /tmp/opencode/pare-audit/
  rejects_check_static_analyze36.py). Subagent
  RETURN: write DENIED — 22nd of the audit (22
  denied vs 4 non-denied); 0 confirmed; the
  full report was returned in the RETURN; "
  Ruled out: 9 leads" = 21st recorded RETURN
  miscount (the body covers all 21 — the 12
  consistent p5 entries were parked in the
  subagent's Notes and moved into Ruled-out per
  house style); "p5 verdicts seen (raw tallies
  over kept jsonl): consistent=12,
  contradicted=0, cannot_tell=6" EXACT against
  the kept jsonl; the 6 cannot_tells were the
  subagent's ordinal p5:5/p5:10/p5:11/p5:12/
  p5:13/p5:14 = kept-jsonl source lines
  5/24/25/26/27/36; wc -l 3365 confirmed in the
  RETURN. Synthesis re-adjudicated all 21 leads
  with its own full reads (58-line source;
  _http.py in full; executor/base/daemon
  dispatch chain; the granted checkout) — no
  subagent ruling was flipped. Cross-file
  citation verification: the subagent cited the
  grant file as `pipeline.py` at the
  /mnt/secondary/apk-re-agents root; the real
  path is src/apk_re/coordinator/pipeline.py
  (located by ls + grep AGENT_NAMES — no
  pipeline.py at the top level). The
  subagent's :60 (job_dir findings) and :135
  (/work replace) line cites are accurate; its
  AGENT_NAMES cite ":36" is imprecise (the real
  list is :26-:30; line 36 is `else:` in
  __init__) — the content claim is correct,
  only the line number is off; no lead changed
  class. Grant: read-only /mnt/secondary/
  apk-re-agents (HEAD 794844b), ranged reads
  only, used solely to resolve the 6
  cannot_tell p5 claims; no writes, no out-of-
  scope reads. Slot state: Qwen3.6-35B-
  A3B-UD-IQ4_NL_XL on egpu (used),
  Qwen3.8-27B-UD-Q6_K on main, gemma-4-26b-
  a4b-it-q4_k_m unloaded — 17th recorded slot
  deviation; the re-check ran via direct
  llama-server queries (egpu :8084, main :8081)
  instead of the manager /v1/models (:11434) —
  the manager token file
  /etc/llama/manager-token.env is 640
  root:_llama-mgr, unreadable as `edible` (its
  not-world-readable state itself satisfies the
  S drift check); proceeded per the dispatch-19
  precedent (no impact — reviewer-egpu is
  pinned to the loaded Qwen3.6). Citation base
  d417ea4→cdb9721 (tree code-identical; 0
  commits touch pare/ bench/ scripts/ since
  050751e; cdb9721 is the docs-only
  dispatch-35 closeout). Do not re-file any of
  the 21 leads; zero findings for this file.

pare/tools/_http.py (dispatch 37, task 1/1 — 21
leads: 20 kept p1(5)+p4(3)+p5(12) + 1 recovered
pre-dispatch from the p1 rejects file; p2/p3 are
`{"none": true}` (15 bytes each), verified
pre-dispatch; report
docs/audit/qwen/verified/pare_tools__http.1.verified.md,
persisted by synthesis after re-adjudication —
23rd denied write): zero findings, all 21 ruled
out. FILE NOW FULLY ADJUDICATED (27th file).

- Rulings (21 closed, all ruled out; no
  re-filing):
  p1:37 `httpx.AsyncClient(timeout=timeout_s)`
  SETS a 30.0 s per-request bound (:35 default);
  p1:61/:62 are parameter defaults
  (poll_interval_s 5.0, timeout_s 1800.0);
  p1:70 is arithmetic (deadline = now + timeout);
  p1:84 is the deadline test itself. None is a
  wait. p1-rec:89 `await asyncio.sleep(
  poll_interval_s)` is bounded and its enclosing
  `while True` (:71) is bounded by the deadline
  raise at :85.
  p4:37 is zero-I/O construction (no connection
  until a request). p4:44 (POST {base}/jobs) and
  p4:53 (GET /jobs/{job_id}) are real effects and
  are LOUD, not guarded: raise_for_status()
  (:48/:54) RAISES, transport errors propagate,
  and both escape to the executor catch-all
  (agent_core executor.py:130-131) and surface to
  the operator — the dispatch-36 mechanism, reused
  here, not re-derived.
  p5 11 consistent all TRUE (:3/:4/:5/:6/:8/:33/
  :43/:52/:64/:67 ×2); p5:26 (JobResult docstring)
  stands cannot_tell_from_this_file — the claim is
  about the type's meaning to callers.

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

pare/tools/publish_finding.py (dispatch 38, task
1/1 — 19 leads: 17 kept p2(2)+p4(6)+p5(9) + 2
recovered pre-dispatch from the p5 rejects via
docs/audit/qwen/reflow.py; p1/p3 are
`{"none": true}` (15 bytes each); report
docs/audit/qwen/verified/pare_tools_publish_finding.1.verified.md,
persisted by synthesis after re-adjudication —
24th denied write): zero findings, all 19 ruled
out. FILE NOW FULLY ADJUDICATED (28th file).

- Rulings (19 closed, all ruled out; no
  re-filing):
  p2:70 and p2:82 both CONVERT rather than
  swallow: each returns the `_err` shape
  (`{"status": "error", "reason": ...}`, :97),
  and :82 names the failure class via
  `type(exc).__name__` (:86). p4:65/:68/:69 are
  local computation and the marker-file read
  (every failure mode caught at :70); p4:78 is
  zero-network construction; p4:80/:81 are the
  only real external effects and both sit inside
  the :82 handler. p5 9/9 consistent and TRUE
  (:59/:61/:70/:82/:89/:90/:91/:92/:93), 0
  cannot_tell. p5-rec:38-39 and p5-rec:83-85 both
  consistent and TRUE.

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

pare/commands/_frida.py (dispatch 39, task 1/1 —
17 leads: 16 kept p2(1)+p5(15) + 1 recovered
pre-dispatch from the p5 rejects via reflow.py;
p1/p3/p4 are `{"none": true}` (15 bytes each);
report
docs/audit/qwen/verified/pare_commands__frida.1.verified.md,
persisted by synthesis after re-adjudication —
25th denied write): zero findings, all 17 ruled
out AFTER THE THIRD SYNTHESIS-SIDE FLIP. FILE NOW
FULLY ADJUDICATED (29th file).

- The flip, because the mechanism generalises:
  the subagent filed [W][Low] against the
  `unavailable` docstring (:23). The lead's
  `claim` field NARROWS its own quote — quote
  "Advisory only — enforcement stays in
  RiskAwareToolPool.call_tool", claim
  "enforcement OF THE UNAVAILABILITY STATUS stays
  in ..." — and the subagent adjudicated the
  paraphrase. Adjudicate the QUOTE. The sentence
  is also inherited VERBATIM from the helper
  `unavailable()` wraps (agent_core
  WorkerManager.unavailable_reason: "Advisory only
  — enforcement stays at
  RiskAwareToolPool.call_tool"), and it is true:
  `unavailable()` enforces nothing; the pool
  gates, prompts and hard-fails. Do not re-file.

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

pare/tui/widgets/statusbar.py (dispatch 40, task
1/1 — 20 leads: 16 kept p3(4)+p5(12) + 3 recovered
via reflow.py + 1 hand-transcribed; p1/p2/p4 are
`{"none": true}` (15 bytes each); report
docs/audit/qwen/verified/pare_tui_widgets_statusbar.1.verified.md,
persisted by synthesis after re-adjudication —
26th denied write): zero findings, all 20 ruled
out. FILE NOW FULLY ADJUDICATED (30th file).

- Rulings (20 closed, all ruled out; no
  re-filing): p3:53/:54 are `__init__`
  assignments; p3:67 writes `_daemon_state` only
  AFTER validating against `_DAEMON_LABELS` and
  raising ValueError otherwise (:61-67), so a
  rejected value leaves the prior state intact;
  p3:76 delegates to that setter. The file has
  ZERO awaits, ZERO async defs and ZERO try
  blocks, so no p3 lead here can be a
  lost-update. p5 12/12 consistent and TRUE;
  p5-rec:10/:36/:100 and p5-hand:92 all
  consistent and TRUE.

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

pare/commands/snapshot.py (dispatch 41, task 1/1 —
20 leads: 14 kept p5 + 6 HAND-TRANSCRIBED p4;
report docs/audit/qwen/verified/
pare_commands_snapshot.1.verified.md, persisted by
synthesis — 27th denied write): **Q4 [Q][Medium]
FILED BY SYNTHESIS** (see Confirmed findings above),
19 ruled out. FILE NOW FULLY ADJUDICATED (31st file).

- Rulings: p5 10/10 consistent TRUE; all 4
  cannot_tell RESOLVED TRUE. The 6 hand-transcribed
  p4 leads are read-only store calls, guarded at
  :42/:49/:51/:62. Q4 is at :64 and no lead pointed
  at it.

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

pare/tui/sanitize.py (dispatch 42, task 1/1 — 10 kept
p5 leads; report docs/audit/qwen/verified/
pare_tui_sanitize.1.verified.md, persisted by
synthesis — 28th denied write): **X1 [X][High], X2
[X][Low], X3 [X][Low] FILED** (see Confirmed findings
above), all 10 p5 leads ruled out. FILE NOW FULLY
ADJUDICATED (32nd file).

- Rulings: p5 10/10 TRUE. p5:3 ("output must not
  contain terminal escape sequences") deliberately NOT
  flipped — the returned STRING carries no escape; X1
  is that the renderer manufactures one from markup
  the string still carries. Letter holds, intent does
  not. p5:4's range prose was checked character by
  character against :15 and is exact. p5:10 resolved
  consistent: the CLIP STRUCTURE mirrors
  agent_core/adapters/cli.py:35-45 exactly; the
  character class differs in BOTH directions (PARE
  keeps \n/\t, adds C1; the CLI strips all C0, omits
  C1 — so PARE is stricter on C1, which contains CSI
  at \x9b, and looser on \n, which is X2).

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

pare/__main__.py (dispatch 48, task 1/1 — 1 lead: p4:9; report
docs/audit/qwen/verified/pare___main__.1.verified.md). CLOSED WITH ZERO
FINDINGS. 13 lines of wiring; `main()` (:8) calls
`run_daemon(PareAgent(), config_cls=PAREConfig)` (:9):

- p4:9 RULED OUT on substance. The effect is real, so p4 was right to fire,
  but `kind: "subprocess"` is wrong for what :9 does and
  `target: "unknown"` is underspecified. `run_daemon`
  (agent_core/runtime.py:74-123) spawns nothing: load_config (:86-88),
  `agent.config = config` (:89), eleven managers (:90-115), `agent.setup()`
  (:117), `_attach_registries` (:119), `asyncio.run(daemon.serve())`
  (:122-123). The real principal effect is in `Daemon.serve`
  (agent_core/daemon.py:49-82): mkdir (:52), `asyncio.start_unix_server(...,
  start_serving=False)` (:62-67), `astartup()` (:69), `serve_forever()`
  (:78-79) — binding and serving a long-lived UNIX socket.
- `failure_handled_here: "no"` is ACCURATE, not a gap. Boot is deliberately
  fail-fast (runtime.py:37), astartup exceptions are caught and the daemon
  serves degraded (daemon.py:70-75), and the installed unit respawns a boot
  crash (`Restart=always` :35, `RestartSec=5` :36).
- The `subprocess` label is the right shape TWO HOPS too late: astartup
  reaches `worker_manager.load_autoload()` (pare/agent.py:246) and
  workers.yaml autoloads two stdio workers — `static` (:78-83) and `mitm`
  (:96-101), both `transport: stdio`, `autoload: true`.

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

pare/protocol.py (dispatch 49, task 1/1 — 4 leads: 1 kept p5:17 + 3 recovered
quote_mismatch; report docs/audit/qwen/verified/pare_protocol.1.verified.md).
W7 filed; 3 ruled out:

- p5:17 RULED OUT — the docstring's first half ("the TUI cannot open the
  capture store itself") is ACCURATE. No TUI code path opens a store; the only
  `capture_store` string in pare/tui/ is a docstring mention at app.py:106,
  and the TUI logs via `await self._daemon_session.send(msg)`
  (panes/uart.py:467). The flock half of the same sentence is W7.
- p5-rec:22-23 (2 leads) RULED OUT — the "cursor_start == cursor_end for
  'sent'" convention holds by construction and nothing needs to enforce it.
  The sole producer passes the same value twice —
  `await self._log_activity("sent", data, self.cursor, self.cursor)`
  (panes/uart.py:393); "observed" passes possibly-differing values (:439).
  The ONLY consumer formats them into a summary string,
  `f"[{msg.cursor_start}:{msg.cursor_end}]"` (pare/agent.py:505), and a
  repo-wide grep confirms that is the only read — no code computes a range,
  slice or count from them, so a violating producer would cause no functional
  break, only a misleading non-zero range on a "sent" record. Benign
  documented convention.
- TEST-SUITE COUNTER-EXAMPLE worth remembering: tests/test_tui_protocol.py:9-12
  constructs a `kind="sent"` message with `cursor_start=10, cursor_end=12` —
  VIOLATING the documented invariant — and asserts only round-trip equality.
  The producer side IS pinned, at tests/test_tui_uart_write.py:66
  (`sent[0].cursor_start == sent[0].cursor_end`). A documented invariant that
  the repo's own tests violate in one place and pin in another is evidence the
  invariant lives in the producer, not in the message.

- OPEN QUESTION for step 7, NOT a finding, reachability UNVERIFIED: the
  XDG-fallback store path takes no lock (capture_store.py:67-69 gates
  `_take_lock` on `is_project`), so two daemons resolving the same
  `captures/{channel_id}.db` (agent_core/capture/project.py:19) would share an
  unlocked store. Both would need the same channel id, a non-project cwd, and
  separate socket paths via PARE_SOCKET_PATH. Whether sqlite's own locking
  makes this benign was NOT measured. pare/capture_store.py is CLOSED
  (dispatch 23), so this is recorded for the step-7 walk, and it is beyond
  what the lead pointed at.

pare/tui/sources/base.py (dispatch 50, task 1/1 — 10 leads: 1 kept p5:55 + 9
recovered quote_mismatch; report
docs/audit/qwen/verified/pare_tui_sources_base.1.verified.md). W8 and Q8
filed, BOTH from brief questions; ALL 10 LEADS RULED OUT:

- The file is 94 lines and almost entirely docstring — a @dataclass
  (ConsoleSlice :36-64) and a @runtime_checkable Protocol (ConsoleSource
  :67-94), with no executable logic. Every lead is a doc-vs-code claim and
  most point OUT of the file.
- p5:55 (kept) — `alive` description accurate; worker sends
  `alive=sess.alive`.
- p5-rec:20-23 — the `session`-not-carried justification HOLDS: the pane owns
  it (`self.session: str | None = None` panes/base.py:78, set from
  `self.session = await self.attach()` :108, supplied to
  `await self.source.send(self.session, data)` :218).
- p5-rec:23-25 — `data_b64` -> `data: bytes` decode happens in the source as
  documented (mcp_console.py:214 `base64.b64decode(payload["data_b64"])`).
- p5-rec:40-42, 44-46, 48-50, 52-53 — the `dropped` / `capture_gaps` /
  `remaining` / `limit_applied` descriptions are each accurate against the
  worker. `remaining` is genuinely relied on at uart.py:280.
- p5-rec:69-71 — the no-MCP-assumption claim holds: pare/tui/panes/base.py
  names no MCP and no concrete source, and tests/test_tui_pane_dock.py
  exercises the boundary against stub sources that construct ConsoleSlice
  directly (:63, :95, :136).
- p5-rec:74-76, 80-83 — `attach()` returning None for "no live session" and
  `read()` raising on source failure (pane owns the error render and backoff)
  are both accurate. Both were cannot_tell and resolved TRUE cross-file.
- FIELD-FOR-FIELD IS TRUE AS STATED. Worker `_ok` passes 8 kwargs (session,
  data_b64, next_cursor, dropped, remaining, limit_applied, alive,
  capture_gaps); ConsoleSlice declares 7. The two departures are the two the
  docstring documents and justifies. The remaining six keep exact names.


## Dispatch 51 — pare/tui/widgets/approval.py (11 leads, all ruled out)

- p5:3 — `self.dismiss(...)` at `approval.py:140`; the callback is scheduled via
  `call_next` (`textual/screen.py:143`); nothing awaits the decision. Non-blocking
  claim holds.
- rec:5-7 — poller progress while the modal is open; runtime test at
  `tests/test_tui_approval.py:104-158`; no synchronous wait in the mount path.
- rec:7-13 — `push_screen` is a sync `def` returning `AwaitMount`
  (`textual/app.py:2895`, `:2967`); the mount is scheduled, not awaited
  (`textual/app.py:2815`). Mechanism claim accurate against installed Textual 8.2.8.
- rec:15-16 — `pare/tui/app.py:827-828` routes to the `:901-910` mount; `:912-931`
  sends the response.
- rec:33-35 — decision-set claim holds against the gate at `risk_pool.py:513-521`;
  only its `:409-414` cite is wrong → W9.
- rec:35-38 — both success buttons sit behind `if not self.is_critical:`
  (`approval.py:105-109`); only its `:481-482` cite is wrong → W9.
- rec:38-42 — the silent server-side conversion is real (`risk_pool.py:586-587`) and
  unreachable from this modal because the buttons are withheld.
- rec:42-45 — justification enforced client-side (`approval.py:125-126`) AND
  server-side (`risk_pool.py:586-587`); CLI mirror at `cli.py:73`.
- rec:95-98 — `clip_args(request.arguments)` at `:99`; no raw `str()` in the widget.
  The markup-sink question about that same `Static` is settled X1, not re-filed.
- rec:134-136 — Escape binding at `:73` → `action_deny_unanswered` →
  `_resolve(approved=False, ...)` at `:133-137`.
- rec:135-136 — no path leaves the daemon waiting. Five routes walked, including a
  compose exception (`textual/message_pump.py:606-607` → `textual/app.py:3283`
  `_fatal_error()` → socket close → `daemon.py:144-147` cancels `owned_tasks` →
  `risk_pool.py:583-584` `finally: self._registry.discard(...)`). Unsent decisions
  auto-deny at `DEFAULT_APPROVAL_TIMEOUT_SECONDS = 120.0` (`tool_approval.py:17`,
  `:60`); late responses are a swallowed KeyError (`tool_approval.py:70`,
  `daemon.py:193-196`). Bounded at 120 s. NOT A-class.

### Not findings, recorded so they are not re-raised

- `approval.py:41` cites `cli.py:64` for the `[n/j]` options. `cli.py:64` is the
  comment "# Critical: never accept bare y/a — must justify."; the `[n/j]` literal is
  at `cli.py:56`. Topically correct and still live — an imprecision, not drift.
- `approval.py:97` and `tests/test_tui_approval.py:294` cite `cli.py:31-46`, which
  spans `_sanitize_args` (`:35-45`) with two module constants at the head and a blank
  at the tail. A block cite with margin, not an error.
- No test clicks `#approve-justified`, so the
  `approved = bool(justification) if self.is_critical else True` conversion at
  `approval.py:126` is code-checked only. A test-coverage observation for step 4, not
  a defect — the code is correct today and no lead points at it.


## Dispatch 46 — pare/commands/frida_actions.py (6 leads, all ruled out, zero findings)

- p5:17 — `Select`'s description vs worker `select_device`
  (`pare-frida-mcp/src/pare_frida_mcp/tools.py:60-65`), which returns `id`/`name`/`type`.
  Consistent.
- p5:35 — `Attach`'s description vs worker `attach` (`tools.py:95-121`), which handles
  both pid and name targets. Consistent.
- p5:56 — "Detach a session and tear down its state" is TRUE across the library
  boundary: `tools.py:130-138` calls `MANAGER.detach(sid)` at `:133`;
  `core/sessions.py:115-129` pops the session at `:122`, swallows a dead-session
  `fs.detach()` at `:124-128`, and flushes at `:129`. The worker's own docstring
  (`sessions.py:118-120`) says "we swallow it and tear down our own state regardless".
  The p5 verdict `cannot_tell_from_this_file` is a scope artifact of the extractor's
  within-file boundary, not genuine uncertainty. **The reviewer followed the chain into
  the worker repo rather than answering from the PARE side — it did NOT repeat the
  dispatch-43 worker-delegation error.**
- p4-hand:24 / :45 / :63 — all three are genuine external HTTP effects through
  `_frida.call` (`pare/commands/_frida.py:48` →
  `ctx.agent.tool_pool.call_tool(WORKER, ...)` → `http://100.68.47.23:9101/mcp`,
  `workers.yaml:63`), and all three are guarded by `data.get("error")` at `:25`, `:46`
  and `:64`. The residual risk is W5 (`_frida.py:36-39` docstring vs the `json.loads`
  at `:52` guarded only by `except (json.JSONDecodeError, ValueError)` at `:53`), which
  is already filed. **Inventory facts, not defects — the reviewer's three `[Q][Low]`
  filings on these sites are REFUTED.**

### Not findings, recorded so they are not re-raised

- `Attach` (`:38`) uses `raw_args.split()` where `Select` (`:20`) and `Detach` (`:59`)
  use `raw_args.strip()` plus an empty check. `split()` cannot yield an empty first
  element, so `Attach` has no hole the other two close. No validation gap.
- The None-rendering path (`data.get()` → literal "None" in the f-strings at `:29`,
  `:50`, `:67`) is unreachable on every worker success path. See the reusable fact on
  helpers vs callers for why the reviewer's reasoning for this was wrong even though
  the conclusion holds.

### Dispatch mechanics — the audit's first hang

The first launch ran 6h32m and produced nothing. Signature, measured 2026-11-26 01:15
against a launch at 2026-11-25 18:44:13: pid alive in state `Sl`, parked in `ep_poll`,
**0.0% CPU**, return file **0 bytes with mtime equal to launch time**, one open socket
fd, and both of its connections to the egpu server on `:8084` in **TIME_WAIT** with
nothing ESTABLISHED. Both llama-servers answered `{"status":"ok"}` and the concurrent
dispatch 52 held a live socket to `:8081` and was producing output, so the servers were
not at fault.

THE DISCRIMINATING MEASUREMENT IS ZERO BYTES WRITTEN. `opencode run` streams to stdout
— dispatch 51 had 34 KB on disk before it exited — so an empty return file after hours
is a hang, not buffering. Do not wait longer; stop and relaunch.

RULE for a relaunch: the d44 rule says relaunch the UNCHANGED brief, and "unchanged"
needs two checks first. (1) Re-patch the brief's measured numbers — d46's still carried
`HEAD 38699c8` and "confirm its length is 696 lines" from before the compaction
boundary, and relaunching verbatim would have handed the reviewer two false facts to
confirm. (2) Check whether the lead set needs regenerating if the tooling changed since
launch. Here it did not: `p5_claims__pare_commands_frida_actions.rejects.jsonl` holds 27
lines, all `not_json`, which `reflow.reassemble` turns into exactly the 3 accepted leads
— a verbatim duplicate, 0 new, 0 `other`, and no `quote_mismatch` rows at all.

### REUSABLE — a `not_json` rejects file is sometimes a verbatim duplicate

Two measured this session. `p5_claims__pare_commands_frida_actions.rejects.jsonl`: 27
lines → exactly the 3 accepted leads. `p6a_code.rejects.jsonl`: 1650 lines → exactly
185 objects that are an EXACT SET-MATCH for the 185 accepted rows (compared on
key/file/line/role/value; 0 only-in-rejects, 0 only-in-accepted).

So a large `not_json` rejects file is not by itself evidence of lost content — in these
cases the model emitted pretty-printed JSON, the harness rejected it line by line, and
then it re-emitted the same rows compactly. The recovery backlog is therefore narrower
in some files than a raw reject count suggests, and the only way to know which is to
reassemble and set-compare per file.

`quote_mismatch` is NOT like this. Those rows are complete lead objects that failed only
the single-line citation gate; they are never duplicates of accepted rows, and the
222-lead measurement over p1–p5 stands.


## Dispatch 52 — the p6 analytical pass (config surface)

### p6c's 7 `quote_mismatch` rows — correctly rejected, the class's first null result

All 7 cite `pare/config.py:52` with the text of `:53`. `:52` is the docstring
(`"""Load PARE config from PARE_* environment variables."""`); `:53` is
`return _load_base_config(PAREConfig, agent_name="pare")`. Off by one, so the citation
gate was right and there is nothing to recover. Verified row by row.

This is the FIRST time the `quote_mismatch` class has yielded nothing. Carry it into
the 222-lead recovery sub-audit: W7 came from a recovered lead and 9 of dispatch 50's
10 leads were recovered, but these 7 are genuine extractor errors. Expected yield is
below 100%, and a dispatch that recovers nothing is a valid outcome rather than a sign
the recovery was done wrong.

### Also settled, not findings

- `p6a_code.rejects.jsonl`'s 1650 `not_json` lines reassemble to an exact SET-MATCH for
  the 185 accepted rows (0 only-in-rejects, 0 only-in-accepted). Duplicate. **But the
  23 summary rows live in that same file and are NOT duplicates**, so "this rejects
  file is noise" was too strong as first stated — it is a duplicate of the lead rows
  plus 23 summary rows found nowhere else.
- `.env.example` has 15 keys, `PAREConfig` has 23 fields, and nothing in
  `.env.example` is absent from the dataclass — the drift is one-directional. The 8
  undocumented: `PARE_ARCTICBASE_URL`, `PARE_AUDIT_DIR`,
  `PARE_CONTEXT_WINDOW_TOKENS`, `PARE_ENABLE_APK_RE_AGENTS`, `PARE_MANAGER_TOKEN`,
  `PARE_PROJECT_MARKER`, `PARE_SOCKET_PATH`, `PARE_WORKERS_YAML_PATH`.
- `/home/edible/pal-vault-prod` (shipped in `.env.example:8`) DOES NOT EXIST, and
  PARE's live vault is the `BaseConfig` default `/home/edible/vault` because the
  installed unit sets no `PARE_VAULT_PATH`. Whether agent_core's managers would create
  a missing vault path or raise is NOT VERIFIED — their constructors were not read.


## Step 4 and step 6b — ruled out and refuted (2026-11-26)

- **D6 — REFUTED, and the number is RETIRED.** `QUICKSTART.md:161` names
  `PARE_ARCTICBASE_URL` or `PARE_ARCTIC_BASE_URL` with default `127.0.0.1:2929`. The
  step-6b reviewer filed this [Medium] as a wrong production variable name and a wrong
  default. It is neither: the sentence is under "Two things look like a broken install
  but are not" (`QUICKSTART.md:155`) and describes the TEST SUITE. Verified: four
  `*_live` files read `PARE_ARCTICBASE_URL` with default `http://127.0.0.1:2929`, and
  `tests/test_project_slug_arcticbase.py:26` reads `PARE_ARCTIC_BASE_URL` with default
  `http://127.0.0.1:2929/api`. The doc correctly names both. **Do not reuse the number
  D6** — the next D-class finding is D9. The real defect behind it is filed as Q11.
- **The 2 `test_risk_overrides_coverage` failures are not a finding.**
  `QUICKSTART.md:157-159` documents them: "fails without the worker packages, by
  design. An unchecked pin run must not look like a verified one." Expected, correct,
  and already explained to the operator.
- **Textual 8.2.8 is not implicated in the TUI failures.** A bare app enters
  `run_test()` in 0.01s in the same venv. Nor is `agent_core` 1.13.0.
- **`agent_core/capture/stub.py:14`'s `max_bytes: int = 512` is never overridden** —
  the only caller, `agent_core/capture/layer.py:71`, omits the argument. So
  `README.md:60` and `ARCHITECTURE.md:151`'s "capped at 512 bytes" are CORRECT. They
  are nonetheless cross-repo VALUE literals of the D3 class; step 6a was asked to rule
  on whether a currently-correct one is worth filing.
- **`ARCHITECTURE.md:153`'s budget formula is EXACT.** `pare/agent.py:200` is
  `inline_budget = int(self.config.context_window_tokens / self.config.history_depth * 3.5)`.
- **`MAX_TOOL_ROUNDS = 50` at `pare/agent.py:608`**, used at `:695`
  `for _round in range(MAX_TOOL_ROUNDS)`, and `:600` carries the comment
  "MAX_TOOL_ROUNDS stays only as a coarse final backstop". `ARCHITECTURE.md:20-24`'s
  claim is consistent with all three; step 6a was asked to check the quotation
  verbatim.


## Step 6a — README, ARCHITECTURE, WORKERS (2026-11-26)

### Refuted

- **F-B1 REFUTED.** `ARCHITECTURE.md:24` quotes *"a coarse final backstop"*; that exact
  string IS present in `pare/agent.py:600`. Verified programmatically (`in` test
  against the file's text, plus the surrounding context printed). The reviewer's
  "missing the word 'as'" is incoherent, since the doc never quoted "as". See the
  reusable fact on naming finding shapes — my brief primed this.
- **F-D1 REFUTED AS FILED, re-filed narrowly as W10.** Its claim was that "the implicit
  claim 'these are the only two' is imprecise — there are at least four distinct guard
  mechanisms". Wrong at that level: there are two guard MODULES and the heading is
  right. The real defect is that the handback bullet lists two of four triggers.
- **F-A1 REFUTED AS A FINDING, accepted as fix scope.** All four literals are correct.
  See the reusable fact above.

### Verified correct, so they are not re-opened

- `ARCHITECTURE.md:153`'s budget formula is EXACT against `pare/agent.py:200`.
- `README.md:60`, `ARCHITECTURE.md:151` — "capped at 512 bytes" is correct
  (`agent_core/capture/stub.py:14`, not overridden at `layer.py:71`).
- `ARCHITECTURE.md:170` — "A body over 64 KiB is written out to a separate file" is
  correct for PARE (`agent_core/capture/store.py:56` default, reached via
  `pare/capture_store.py:64` `CaptureStore.open`).
- `MAX_TOOL_ROUNDS = 50` (`pare/agent.py:608`), used at `:695`, comment at `:600`.
  `ARCHITECTURE.md:20-24` is consistent with all three.
- The reviewer additionally reported the three mermaid diagrams, the `README.md:90`
  Status assertions, and the `frida`/`static`/`mitm` registry claims in `WORKERS.md` as
  checked and correct. Synthesis spot-checked the Status block (`README.md:92-95`) —
  its claims are structural ("one of two agents on agent_core", pointers into
  `docs/superpowers/`) and hold. The diagram and WORKERS checks are accepted on the
  reviewer's reading and NOT independently re-verified; they are the weakest-evidence
  part of this dispatch and are flagged as such for step 8.


## Step 7b-i — ruled out (2026-11-26)

- **The UART write path is CLEAN, and the clean result is CONFIRMED.** Six hops from
  `uart.py:192-202` `on_input_submitted` to the wire, with no approval, tier check or
  sanitisation — and that is the documented design (`uart.py:368-374`: the risk gate
  "exists to contain a WORKER the model dispatched to", not "an operator typing at a
  console they are already looking at"). The MODEL's route is separate and IS gated:
  `RiskAwareToolPool.call_tool` → `_resolve_declared` → `risk_pool.py:513` →
  `_await_operator`, with `workers.yaml:133` `risk_default: high` supplying the tier.
  Verified by synthesis: the floor is applied as a RATCHET in `_resolve_declared`, so a
  worker advertising `low` cannot undercut it.
- **`hardware_console_send` being session-approvable is NOT a finding** — documented and
  accepted at spec B6. See the reusable fact.
- **The ~60 `risk_pool.py:NNN` citations in `docs/superpowers/` are NOT stale findings.**
  A dated spec or plan citing the code as it stood is a historical record. Only live
  files — config read at runtime, and code — are in the W8/W9/W11 class. Recorded so a
  later dispatch does not file fifty-odd W-class rows off one grep.

## Step 7b-ii — mitm risk tiers: clean, confirmed, measured (2026-11-26)

Reviewer `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 199-line RETURN,
exit 0, 421s; read-receipt `INDEX.md` `wc -l = 104` CORRECT; report
`docs/audit/qwen/verified/step7bii_mitm_risk_tiers.1.verified.md`.

- **MEASURED, the whole tier table.** Against `WorkerRegistry.load(workers.yaml)`
  + `RiskGate(overrides=reg.risk_overrides())` + `resolve_declared_tier`, all
  eleven mitm tools under three worker behaviours (advertises the contract /
  advertises nothing / advertises `low` for everything): the four dangerous
  tools hold in all three — `mitm_inject_request` → `critical`,
  `mitm_add_blocking_rule` / `mitm_add_modification_rule` / `mitm_replay_flow`
  → `high`. The other seven stay `low` in all three. Reusable: this is the
  cheap discriminating experiment for any "could a tampered worker downgrade
  X" question on this codebase — build the real gate from the real
  workers.yaml and feed it None and "low". Do not reason it out.
- **`risk_default: low` CONTRIBUTES NOTHING, by arithmetic, and that is not a
  finding.** The floor ratchet is `if _TIER_ORDER[floor_high] >
  _TIER_ORDER[declared]` (`risk_pool.py:345-350`) and `low` is rank 0
  (`risk_pool.py:44`), so it is unsatisfiable for every declared tier. mitm has
  NO counterpart to the hardware floor ratchet that step 7b-i confirmed
  (`risk_default: high`, `workers.yaml:133`). The protection is entirely the
  `risk_overrides` pins, and that is the DOCUMENTED design, not an oversight:
  spec `2026-09-04-dynamic-worker-loading-design.md:829-844` (§8.8) named this
  exposure in its purest form ("a mitm reload against a build that advertises
  nothing drops request injection from critical to low and it auto-executes")
  and `054d970` added the four pins in response. Rule 19 applies.
- **`mitm_delete_rule` / `mitm_clear_rules` unpinned at `low` is a recorded
  operator decision**, not a finding: `2026-09-05-dynamic-workers-build-record.md`
  "Open decisions deliberately left to the operator" states it with the
  reasoning (they mutate interception state, not target state) and says
  pinning them is a one-line change. Both `workers.yaml:91` and
  `docs/mitm-quickstart.md:42-48` say so plainly — re-verified accurate.
- **A third protective layer, verified, that neither the floor nor the pins
  provide:** `_tier_highwater[(worker, tool)]` (`risk_pool.py:178`) is fed
  from `list_tools` (`:419-421`) and is NOT cleared when `_tool_tiers` is
  (`:278-281`, "`_tier_highwater` is deliberately NOT cleared"), so a tool once
  discovered at `critical` cannot be reloaded down to `low` within the
  process. It is per-process, so it is lost on a daemon restart and the pins
  remain the only durable layer.
- **mitm is `kind: internal` by default** (`agent_core/workers/types.py:84`),
  which matters: had it been `external_mcp`, `resolve_declared_tier` returns
  `(floor, "floor")` at `risk.py:67-68` and per-tool wire tiers are not
  honored at all — every mitm tool would resolve `low` and the pins would be
  the ONLY gate. Worth knowing before anyone adds `kind:` to this entry.
- **`tier_source` reads `"floor"` for a pin-carried tier.** In cases (b) and
  (c) the audit row's `tier_source` is `"floor"` even though the tier came from
  the pin — the pin's trace is in `gate_override` ("name pattern
  'mitm_inject_request' forces critical", `risk.py:147-150`), passed to
  `_emit`/`_execute_and_audit`. NOT a finding; the provenance is recorded, just
  in the other field. Record it so a later dispatch reading `tier_source` in
  isolation does not mistake it for a floor claim.
- **No model route to `/mitm up`'s subprocess spawn.** `pare/commands/mitm.py`
  `_launch_daemon` (`:29-31`) spawns `pare-mitm-daemon` outside the gate, but
  `Command`s are not model-callable: the model's tool list is
  `ToolExecutor.schemas()` (`agent_core/tools/executor.py:133-146`, called at
  `pare/agent.py:597`), which holds worker tools plus the declarative tools
  registered at `pare/agent.py:220-236` (`StaticAnalyze`, `PublishFinding`);
  commands arrive as `CommandMessage` from the client (`agent_core/daemon.py:123`).
  The reviewer established only that `/mitm up` "does NOT reach any mitm tool",
  which leaves the question open; this closes it. The one gated call on the
  operator path is `mitm.py:77` `call_tool("mitm", "capture_health", {})`.
- **`/mitm` output reaching the terminal is already X6.** `_launch_daemon`'s
  relayed output (`mitm.py:68`) carries the mitmweb UI URL and its auth token
  and is not sanitised, but that is the filed X6 class (`pare/tui/app.py:736`
  `_write_entry`, both sinks) and `findings.md:985` already lists
  `mitm.py:68/:79/:88` among its upstream sites. Not re-filed.
- **Reviewer slip worth not inheriting:** its Q1 arithmetic cites tier ranks
  "9≤9" and "12≤12"; `_TIER_ORDER` is `{"low": 0, "medium": 1, "high": 2,
  "critical": 3}` (`risk_pool.py:44`). Invented numbers, right conclusion — the
  verdicts in its table match the measurement exactly. Its `risk.py:77` cite
  for the no-tier return is off by one (`:77` computes `source`, `:78`
  returns).
- **A REFUTED `MATCHES`, and the lesson generalises.** The reviewer validated
  `workers.yaml:87` "five reads plus list_rules are wire tier low" as MATCHES
  and listed FIVE tools as the evidence, `list_rules` among them — evidence for
  a five-tool claim against a sentence that names six. **Treat a MATCHES whose
  evidence list has a different cardinality from the claim as unadjudicated.**
  Filed as W13. This is the same failure mode as a clean finding: the reviewer
  did the read and then did not compare the count it had just produced.
- **A new mechanism in the rotting-literal class: WRONG WHEN WRITTEN.** W8, W9
  and W11 are all "exact when written, then the cited file moved underneath
  it". W13 was false on the day of its commit — and that commit's own subject
  is "correct the mitm worker's tool count and risk profile". So
  `rules/01-name-the-commit-that-broke-a-rotting-literal` has a sibling case:
  sometimes no commit broke it, and the diff to name is the one that wrote it.
  Check the cited artifact's state AT the literal's commit date, not only now.
- **A second new mechanism, W15: a migration that fixed the machine-read paths
  and skipped the human-read ones IN THE SAME FILE.** `af2e082` rewrote
  `workers.yaml`'s three `command:` paths off `/home/edible/Projects/` and left
  `~/Projects/...` at `:75` and `:94`. Reusable heuristic: after any path
  migration, grep for the old root in COMMENTS and STRINGS, not just in the
  keys a loader reads.
- **AND THE AUDIT'S OWN BLIND SPOT, recorded because it recurs:** dispatch 30
  declared `pare/commands/mitm.py` complete at zero findings while quoting
  `pip install -e ~/Projects/pare-mitm-mcp` twice (`findings.md:2231`,
  `established_context.md:3749`) as the reason a claim was "not resolvable
  in-repo". `/home/edible/Projects` does not exist. A path quoted to explain
  why something is out of scope is still a claim about the world — `ls` it.

## Step 7c-i — the daemon's local trust boundary (2026-11-26)

Reviewer `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 425-line RETURN,
exit 0, 436s; read-receipt `INDEX.md` `wc -l = 107` CORRECT; report
`docs/audit/qwen/verified/step7ci_daemon_trust_boundary.1.verified.md`.
Outcome: three reviewer rows collapsed to **S3 [Medium]**; the capture store's
`$HOME` ceiling confirmed CLEAN.

- **THE REVIEWER HAD NO SHELL.** Every `stat`/`umask` it attempted returned
  `Permission denied: shell`. `PROTOCOL.md` documents the reviewer slots as
  carrying `edit: "*": deny`; it does not say the shell is denied too, and it is.
  **This is a brief-design constraint, not a reviewer failure:** the 7c-i brief
  asked it to "run the read-only command that settles it" for machine state,
  which it could not do, so it predicted instead. **Never ask a reviewer for a
  measurement. Ask it for the code path, and measure the machine yourself.**
  PROTOCOL's "Writing a brief" section should carry this.
- **MEASURED, so no later dispatch has to re-derive it:**
  - `connect(2)` on an AF_UNIX socket requires **WRITE** permission on the
    inode. Five-case local experiment: `0400` → `PermissionError` errno 13;
    `0600`/`0755`/`0775` → CONNECTED; `0000` → EACCES. Therefore a `0755`
    socket is connectable by owner only, and a `0775` one by owner + primary
    group — "other" has `r-x` and cannot connect. Any reasoning about unix
    socket exposure that uses read permission is wrong.
  - Audited host, at filing: `srwxrwxr-x 775 edible:edible /run/user/1000/pare.sock`
    inside `drwx------ 700 edible:edible /run/user/1000`; `getent group edible`
    → `edible:x:1000:` (empty). Daemon umask measured `0o2`.
  - Replaying `agent_core/daemon.py:52` and `:62-67` verbatim against a `0755`
    parent produces socket `0775` in an auto-created dir `0775`. So moving the
    socket out of `$XDG_RUNTIME_DIR` removes BOTH barriers at once.
  - `PARE_SOCKET_PATH=/tmp/zzz/pare.sock` → `cfg.socket_path =
    /tmp/zzz/pare.sock` through `load_config(PAREConfig, 'pare')`. The env var
    is real and unconstrained. (Note for a later dispatch: the class is
    `PAREConfig`, not `PareConfig` — the reviewer and synthesis both guessed
    wrong first.)
  - `daemon.py:53-54` `if socket_path.exists(): socket_path.unlink()` deletes a
    `0600` regular file at that path. Measured.
- **The capture store's `$HOME` ceiling is CLEAN, and the reviewer's walk of it
  was correct.** `agent_core/capture/project.py:14-16` checks `d == home or
  d == d.parent` BEFORE the marker test, so: a marker in a subdirectory of
  `$HOME` is found; a marker exactly at `$HOME` is ignored; a marker at `/` is
  never reached (the root check fires first). Outside `$HOME` the walk runs to
  `/`, so `/tmp/x/.pare/` IS admitted — which matters only to whoever controls
  `cwd`, and `cwd` is the client's, which lands it in S3's territory rather
  than the capture store's. The ceiling does what it says.
- **SAME-USER REACH IS NOT A FINDING, and this ruling should hold for the rest
  of the audit.** A process already running as the operator can read
  `~/.config/llama/token.env` (`0600`), rewrite `workers.yaml`, and replace the
  venv. There is no privilege boundary between it and the daemon, and none can
  be built from a secret that process can also read. Any future row whose
  mechanism is "another process of the same user could ..." needs a privilege
  difference named, or it is not a finding.
- **Classification ruling: S, not X.** Every X row in this register is
  "untrusted data reaches a sink". S3 is host/deploy posture on a control
  plane, which is where S1 put the token handling. Recorded so the step-8
  dedup pass does not reclassify it.
- **Severity ruling: Medium, not High.** Nil on the default path; needs a
  non-default `PARE_SOCKET_PATH` AND a second account in the daemon user's
  primary group; the audited host's group is empty. Said explicitly because the
  finding reads alarming and an inflated High would have been easy.

### REUSABLE — a reviewer that cannot measure will predict, and a prediction that contradicts its own conclusion is the tell

Step 7c-i's F1 asserted the socket "default[s] to `0666 & ~umask`. On a typical
system (umask 022), the socket is created as mode 0644 — world-readable and
world-writable", and concluded from it that any local process can connect.

Three errors stacked in one sentence, and the third is the useful one:

1. The measured mode is `0775`, not `0644` (the daemon's umask is `0o2`).
2. `0644` is not world-writable.
3. **A `0644` socket is connectable by NOBODY but the owner**, because
   `connect(2)` needs write permission. The number the reviewer invented would
   have disproved the finding it was invented to support.

So when a report states a figure it had no way to obtain, do not just re-measure
it — **carry the figure forward into the claim it supports and see whether it
survives.** A prediction that refutes its own conclusion marks a chain assembled
from plausibility rather than from the mechanism, and the rest of that row needs
re-deriving, not correcting. Here the substance (no chmod, no `UMask=`, no
`SO_PEERCRED`) was all true; only the consequence was fabricated, which is the
hardest version to catch.

### REUSABLE — a conditional exposure needs its condition measured, not assumed absent

S3's exposure is real only when `PARE_SOCKET_PATH` moves the socket out of
`$XDG_RUNTIME_DIR`. Two measurements decided the severity, and neither was
guessable: the runtime dir is `0700` (so the default path is nil), and
`getent group edible` is empty (so even the group reach is theoretical on this
host). Without them the row is either an inflated High or an unfiled Low.

The rule: when a finding's severity turns on a precondition — a directory mode,
a group's membership, whether a service is reachable, whether a package is
installed — measure the precondition and PUT THE MEASUREMENT IN THE ROW. A
severity that rests on an unstated assumption about the host rots the moment the
host changes, and the next reader cannot tell which way.

## Step 7c-ii — the bench poweroff path (2026-11-26)

Reviewer `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 252-line RETURN,
exit 0, 435s; read-receipt `INDEX.md` `wc -l = 110` CORRECT; report
`docs/audit/qwen/verified/step7cii_bench_poweroff.1.verified.md`.
Reviewer outcome: zero findings, sixteen claims checked-and-correct, a ten-item
list of what is verifiable only on the Pi. Synthesis outcome: the clean result
is CONFIRMED on substance, one sub-claim REFUTED, **S4 [Low]** filed.

- **THE CROSS-REPO CLAIM HOLDS, AND IT IS NOW MEASURED RATHER THAN READ.** Three
  places in PARE assert that model-authored markdown is safe in ArcticBase's
  un-sandboxed, same-origin iframe solely because markdown is rendered with
  `html: False` — `bench/status_server.py:549-552`, `pare/arcticbase.py:10-14`,
  and `specs/2026-09-06-arcticbase-artifacts-design.md:76-94`. **The register had
  never adjudicated it** (`grep 'html: False' findings.md established_context.md`
  → nothing before this step). Verified at ArcticBase `bbf9a7e`:
  - CENSUS, not examples: `grep -rn 'MarkdownIt(' --include=*.py` over the repo
    finds exactly THREE construction sites — `api/render.py:22`,
    `api/workbenches.py:507` and `:511` — and all three pass `{"html": False,
    ...}`. There is no fourth render path. `render.py:36` `_md = _make_md()` is
    the module singleton used at `:205`, so the configured object is the one
    that renders.
  - What is `.enable`d cannot reintroduce raw HTML: `table`, `strikethrough`
    (`render.py:22-24`) and `mdit_py_plugins.tasklists` (`:27-29`, wrapped in
    try/except so a missing plugin degrades to literal text). Tasklists emits
    generated `<input>`, not caller HTML.
  - MEASURED: the config replicated verbatim and fed 20 hostile payloads — raw
    `<script>`, `<img onerror>`, `<svg onload>`, `javascript:` links in six
    encodings (plain, mixed-case, `&#106;`-entity, tab-split, newline-split,
    leading-space), reference-style `javascript:` links, bare-`javascript:`
    linkify, `data:text/html`, `data:` image src, attribute-break attempts via
    link title and image alt, HTML comment prefix, `<iframe>`, HTML inside a
    tasklist item and inside a table cell. **Zero produced dangerous markup**,
    judged by an `HTMLParser` that looks for real tags, real `on*` attributes
    and dangerous URL schemes — not substrings.
  - CAVEAT, stated because it is the one thing not settled: tested on
    `markdown-it-py 4.2.0` (PARE's venv). ArcticBase pins `markdown-it-py>=3.0`
    (`backend/pyproject.toml:12`) — a floor with NO ceiling — and what is
    installed on the ArcticBase host is not checkable from here.
  - The no-sandbox half also holds, and is a census: exactly two `<iframe>` in
    `frontend/src` (`lib/themed/MdViewer.svelte:32`,
    `lib/themed/HtmlViewer.svelte:32`), and `grep -rn sandbox frontend/src`
    returns **0**. So the PARE comments are accurate about the container too.
- **MY OWN FIRST FILTER WAS WRONG, AND THIS IS THE SIXTH INSTANCE OF THAT CLASS.**
  The first pass judged leakage by substring (`onerror=`, `javascript:`, `<script`)
  and reported 8 of 13 payloads as LEAKS. All eight were ESCAPED TEXT —
  `&lt;img src=x onerror=&quot;...` matches `onerror=` and is inert, and
  `[click](javascript:alert(1))` left as literal text is the defence WORKING.
  Rewritten to parse the output and judge real markup, with a true-positive
  control (the same judge against `html: True`, which flags all three of
  `<script>`, `onerror=` and a `javascript:` iframe src). **A security filter
  needs a case it must FLAG as well as cases it must pass** — rule 20's inverse:
  over-reporting is as blinding as under-reporting, because the next reader
  cannot tell which of the eight was real.
- **The polkit rule's ten premises are each TRUE**, verified individually
  (reviewer's Q1, re-checked): the enclosure argument (`DEPLOY.md:52-53`),
  `User=pare` with no TTY (`bench/systemd/pare-bench-status.service:20`), both
  logind action ids granted (`:32-33`), `PAMName=login` on the KIOSK unit not the
  status unit (`bench/systemd/pare-bench-kiosk.service:43` — the reviewer reasoned
  this correctly but did not cite it; the line is now on record), the grant scoped
  to `subject.user === "pare"` and power-off only (`:29-34`), the loopback bind
  (`service:27-28`), and the cross-origin refusal (`status_server.py:597-603`).
- **S4's mechanism: four unsynchronised copies of one fact.** The unit's
  `--bind 127.0.0.1 --port 8080`, `ALLOWED_ORIGIN` at `status_server.py:539`,
  `tests/test_bench_status.py:415`'s own hardcoded origin, and the rule file's
  prose premise. MEASURED: no test reads the unit file, none pins `--bind`, and
  `grep -rln polkit tests/` is empty. `test_a_same_origin_post_powers_off`
  (`:412`) therefore passes unchanged under `--bind 0.0.0.0`, because the test
  supplies the `Origin` header itself.
- **The REFUTED sub-claim, and why it matters more than the verdict.** The
  reviewer's Q3 Direction 1 said that with a wide bind "a remote attacker on the
  network could POST to the endpoint, but their browser would send `Origin:
  http://<attacker-site>`, which would be rejected." An attacker does not use a
  browser. `curl` sends no `Origin`, takes the `origin is None` arm
  (`status_server.py:560`), and halts the machine. The docstring's own
  justification for that arm (`:556-558`, "curl-from-the-Pi is the operator, who
  can run `systemctl poweroff` anyway") is sound ONLY while the bind is loopback —
  so the two halves of the defence are mutually load-bearing, and only one of them
  is a code-level check at all. **Ruling for later steps: when a report reasons
  about an attacker, check whether it has quietly assumed a browser.** A header
  that "a browser always sends" is absent from every non-browser client.
- **Ruled out, not filed:** the `Origin: None` acceptance itself (documented with
  its reasoning, rule 19 — S4 is about the unpinned precondition, not the
  acceptance); `data:` and `javascript:` schemes reaching the frame (measured
  blocked); the `--port`-only mismatch (a loud false negative — the operator's
  button stops working, which is self-announcing, and it is subsumed by S4's fix).
- **Not host-checkable, and the reviewer's Q5 list is adopted wholesale** as the
  step-5 hand-over for the Pi (polkit rule installed and reloaded, `pare` user
  exists and has the grant, kiosk actually running, `NoNewPrivileges`/
  `ProtectSystem` enforced at runtime, group membership). Measured at filing:
  `ping -c1 100.97.133.126` → 100% packet loss, so none of it was settled here.

### REUSABLE — a prohibition in the questions does not bind the findings block

Step 7c-i's brief asked a shell-less reviewer to measure a file mode; it predicted,
and the prediction was the one wrong thing in the report. PROTOCOL.md and rule 22
were updated to stop that.

Step 7c-iii's brief then said, in bold near the top, "Do not predict such a value —
say that measuring it belongs to synthesis," and Q2's return-format line repeated
it. **The reviewer complied in Q2 and predicted anyway in its findings section**:
Q2 correctly named the umask as the decider and marked the result a machine
measurement, while F3's body asserted "typically umask 0o022, yielding 0o755 … and
0o644". Measured: umask `0o2`, modes `0775` and `0664`.

The rule: an instruction lands in the section that asks for it. A model reporting
answers obeys; the same model *arguing a finding* reaches for whatever makes the
argument complete, and an unmeasured value is the easiest thing to supply. So
restate the prohibition **inside the findings-block instruction**, not only in the
preamble and the questions — e.g. "a finding may not contain a value you did not
read from a file; name the line that decides it instead."

And weigh the direction of such a guess, not just its accuracy. F3's predicted
`0644` supported "readable by any user"; the measured `0664` is group-**writable**,
on the tamper-evidence trail. The wrong number did not merely weaken the finding —
it concealed the half that mattered.

### REUSABLE — a stub value is a thread; read what the field was FOR

The 7c-iii reviewer filed `session_guid="pending"` (hardcoded at
`risk_pool.py:384` and `:720`) as a [Medium] audit defect: trails cannot be grouped
by session. True — and one level short.

The field's docstring (`types.py:376-378`) names its source: "The daemon-session
boundary GUID … (§4.10.1)". §4.10.1
(`specs/2026-05-12-pare-v1-design.md:253-268`) is not an audit feature at all. It
is the prompt-injection boundary: every worker tool result wrapped in
`<untrusted-content id="{guid}">`, with four system-prompt rules. The primitive was
built (`agent_core/boundary.py`), the sibling agent uses it
(`PAL/pal/summarizer.py:12,65,68`), and PARE calls none of it. So `"pending"` was
never a missing audit value — it was **the one visible trace in shipped code that a
specified security control had not been wired in** (filed X8 [Medium]).

The rule: when a field holds a placeholder — `"pending"`, `None`, `0`, `TODO` — do
not file the placeholder. Find what the field was for, usually via its own docstring
or the spec section it cites, and ask whether the thing that would have populated it
exists. The placeholder is the symptom; the absent producer is the finding.

Corollary worth keeping: a declared-and-never-written field is a cheap grep
(`recipe_id` and `parent_call_id` in `AuditEntry` are two more, both
benign-reserved) and a good entry point into unbuilt design.

## Step 3a — the round loop × the approval flow (2026-11-26)

Reviewer `reviewer-egpu`, 382-line RETURN, 645s, read-receipt 117 CORRECT. **Four
items, none of them a finding**: F1/F3/F4 are confirmations whose bodies state the
code is correct, F2 is a coverage gap. The clean result is CONFIRMED on the question
asked. **O1 [Medium]** filed for a consumer the question did not cover.

**THE LESSON OF THIS DISPATCH IS ABOUT MY BRIEF, NOT THE REVIEWER.** Q2 asked it to
trace the arguments object to *three* named destinations — prompt, audit row, worker.
It traced all three correctly and found them consistent, because they are: the
`copy.deepcopy` at `risk_pool.py:456` is re-taken at `:501` after the artifact
injection, so the operator sees the injected values. **The defect is in a fourth
consumer: PARE's `RepeatGuard`, which keys on `tc.arguments` at `agent.py:757`
before the dispatch and `:782` after it, while `risk_pool.py:499-500` mutates that
dict in between.** Enumerating three destinations told the reviewer there were
three. A census question — "name every consumer of this object, including outside
this package" — was available and would have reached the guard. See `rules/26`.

This is also the clearest **offloading** lever found so far: O1 was work a reviewer
could have done, and synthesis did it instead, by pre-reading the same surface the
dispatch was adjudicating. Pre-reading a live dispatch's surface duplicates it;
measurements and closeout for the PREVIOUS dispatch do not.

**Confirmed by re-reading (do not re-derive):**
- `call_tool` is the single chokepoint. `tool_factory.py:70` is the only hop from a
  synthesized tool into the pool and passes `args` through **with no copy** — the
  mechanism O1 depends on. `manager.py:152-165` **raises TypeError** when the pool
  lacks `emit_lifecycle`; its comment records that a bare `MCPClientPool` once gave
  "a fully working worker fleet with NO risk gate, NO approval and NO audit, whose
  only symptom was one logger.warning per load." A hard refusal, not a warning.
- `risk_pool.py:605-620` re-checks the worker generation *after* the approval wait,
  and its comment explains that the earlier `:597` check "holds only because the path
  from there to `self._inner.call_tool` happens to contain no await that yields."
  Complementary, not redundant. An unusually good comment: it names the hazard, says
  why the existing guard was accidental, and removes the reliance structurally.
- Tool calls are **strictly sequential within a round** (`agent.py:703` iterates,
  `:759` awaits each to completion), so tc1's approval resolves before tc2 begins.
  This bounds O1: the mutation cannot race another call from the same handler.
- Everything the resuming code needs is captured before the wait; only the operator's
  `decision` (`:582`) and `self.generation(worker)` (`:597`, `:605`) are read fresh.

**Facts measured here.** `WorkerRegistry.load("workers.yaml").get("hardware")` has
`artifact_root='/mnt/bench-store'`, `artifact_drive_id='b2657680-…'`,
**`artifact_host='100.97.133.126'` (defaulted from `endpoint`, NOT in the YAML)**,
`transport='streamable_http'`, `risk_default='high'`. The registry API is
`reg.get(name)` / `reg.all()` / `reg.risk_overrides()` — there is no `.spec()` or
`.specs()`; guessing those cost two calls. `RepeatGuard` thresholds:
`_SOFT_AFTER=1`, `_HARD_AFTER=3`, `_CALL_CEILING=5` (`repeat_guard.py:28-30`).
`RESERVED_SLUG_ARG="project_slug"`, `RESERVED_DRIVE_ID_ARG="expected_drive_id"`
(`artifacts.py:42,56`). The only tool with `produces=artifact` anywhere is
`console_capture` (`pare-hardware-mcp/contract.py:107,130` at `34dcda3`).

**O1's first filing was wrong and the row says so.** Filed "LATENT — no live
exposure" from `grep -n artifact_host workers.yaml` returning only a comment:
accurate about the YAML, wrong about the object the gate reads.
`tests/test_workers_yaml_hardware_artifact_fields.py:82-91` pins the defaulting and
documents it as deliberate — two greps away. "Verify state, not just code" in
miniature: a runtime precondition asserted from a config file. Ruling: **before
filing a reachability claim that rests on config, load the config and read the
resolved object.**

**Left for a dedicated walk**, not taken from this report: the reviewer's Q4 claim
that a tc1 handback settles tc2's id and ends the turn (`agent.py:701-702`,
`_settle_and_handback`). Belongs to 3b/3d.

### REUSABLE — enumerating destinations caps the search at your enumeration

Step 3a's brief asked a reviewer to trace one object "to each of these three
destinations" and name every line that copies or mutates it. It did exactly that,
correctly, and reported the three consistent — which they are. The defect was in a
**fourth** consumer, in a different package, that the enumeration excluded by
implication. Synthesis found it by reading the caller; the reviewer never looked
there, because it had been told how many places to look.

The rule: a question that lists the places to check converts a census into a
checklist. Where the point is coverage — every consumer, every call site, every
construction, every writer of a field — **ask for the census and say the count is
unknown to you**: "list every consumer of this object anywhere in the repo or its
installed dependencies, including ones outside this package; state how many you
found." Keep enumerations for when the list genuinely IS the scope, and say so.

Corollary, learned the same way: when a brief asks for a trace of a mutable object,
ask explicitly **who else holds a reference to it**. The three destinations in step
3a were all deep copies; the only consumer holding the live object was the one not
asked about.

## Step 3b — worker load/unload → tool registration → prompt (2026-11-26)

Reviewer `reviewer-egpu`, 305-line RETURN, 841s, read-receipt 122 CORRECT. One
finding returned, **ruled out**; the registration surface is **clean and
confirmed**; **W18 [Low]** filed for something its Q5 reasoning stepped over.

**THE CENSUS QUESTIONS WORKED — `rules/26` paid off on its first use.** Q3 and Q4
were phrased "a census, and I do not know the count … state how many you found,
and say what you searched for." Both came back with a count (7 and 5), a methodology
line listing the search terms, and a live-versus-captured column I did not ask for
by name. That is a better instrument than the three-destination enumeration of 3a,
and it is what surfaced the dead `render_tools_catalog` unprompted. Keep writing
coverage questions this way.

**Registration ordering, CONFIRMED by re-reading:**
- Load: `agent.py:246` → `load_autoload` (`manager.py:609`) → `load` (`:331`,
  under `self._locks[name]`) → `_load_body` (`:377`): `add_spec` (`:380`),
  `connect` (`:398`), `list_tools` (`:420`), `make_tool_class` per tool
  (`:430-435`), **`self._executor.add_all(classes)` (`:437`) — the tool becomes
  callable here**, `self._loaded[name] = names` (`:447`).
- Unload: `unload` (`:530`) → `_unload_locked` (`:534`):
  **`self._executor.remove_worker(name)` (`:545`) — stops being callable here**,
  `remove_spec` (`:546`, bumps generation and evicts approvals), then
  `disconnect` (`:552`).
- **Both directions change the tool set BEFORE the model is told**, because the
  model is only ever told at the next turn's `schemas()` (`agent.py:597`, `:846`).
  There is no window in which the model is offered a tool it cannot call.
- The reason there cannot be one: `executor.py:133-146` `schemas()` reads
  `self._tools` **at call time** — a live read, not a captured value. The reviewer's
  Q3 census found 7 sites touching the offered set and only ONE captured value
  (`inference.py:242-243`, which receives the list from its caller). Verified.

**W18 — the prompt names tools that do not exist.** `tool_factory.py:52`
`prefixed = f"{worker.name}_{tool_name}"`, `:61` `_DynamicTool.name = prefixed`, so
the model sees `frida_execute_script`. `pare/prompts/system.md` names frida's seven
tools **unprefixed at eleven sites** (`:69,90,93,94,103,109,111,112,114,115,116`)
including as an instructed workflow at `:114-115`, while naming all eight
`hardware_*` tools correctly in the same file. **The inconsistency within one file
is the tell.** MEASURED: the prefix convention is never stated in the prompt (one
grep hit, `:135`, about `/`-prefixed slash commands). Low, because the schemas are
authoritative, `:149-152` tells the model to read the live list, and frida is
`autoload: false`.

**Two rulings worth keeping.**

1. **`render_tools_catalog()` is dead code and NOT a finding — it is a documented
   decline.** `builder.py:72-80` would emit the live, correctly-prefixed names
   (`:79` uses `f['name']`), and nothing calls it in PARE, PAL or agent_core
   (census). But `PAL/pal/prompts/system.py:7-8` states the reason: "PAL keeps its
   hand-curated tool catalog here (grouped by purpose) rather than using framework's
   `render_tools_catalog` (alphabetical/registration-order)." Rule 19 applies. **The
   near-miss worth noticing: I had already drafted this as the X6/X8 shape — "the
   mechanism exists, the sibling uses it, PARE does not" — on the strength of a
   single grep line that turned out to be a docstring, not a call.** Reading the
   docstring reversed the direction completely: PAL does not use it either, and says
   why. A grep hit naming a function is not evidence that the function is called.
2. **The fix being test-safe is why W18 survived.**
   `tests/test_system_prompt.py:80` asserts `"execute_script" in p` and `:106`
   asserts `"read_hook_events" in f` — substring assertions that pass equally
   against the prefixed spelling. They neither require the wrong name nor detect it.
   A test that cannot fail for the thing it appears to cover is the quiet form of
   the vacuous-assertion class.

**Facts for later steps.** **CORRECTED 2026-11-27 — this block said "exactly
three" and the set is FIVE.** It counted only what `register_tools` can return
and missed the class-level list. PARE's declarative tools are
`pare/agent.py:87` `tools = [ReadVaultDoc, SearchCapture, ReadCapture]` PLUS
the two `register_tools` (`agent.py:220-236`) appends conditionally:
`StaticAnalyze` only when `enable_apk_re_agents` and `PublishFinding` only when
`arcticbase_url` is set — a tool whose backend is unconfigured is absent rather than present-and-failing,
with the reasoning at `:232-234`. System-prompt contributors are 5
(`agent.py:394-400`: `system.md` base, then `render_profile`, `render_wisdom`,
`render_scratchpad`, `render_commands_catalog`), each self-suppressing by returning
"" when empty.

**Unresolved and NOT claimed:** `search_vault`, `search_capture` and `read_capture`
appear in `system.md` and are neither frida tools nor in PARE's declarative set.
`search_vault` is referenced in `agent_core/tools/_framework.py` and `_shell.py`.
Whether the prompt names these three correctly is open — W18's census boundary says
so explicitly rather than implying coverage.

### REUSABLE — a file mode is not an exposure; measure the traversal chain

A permission bit on the leaf says what the leaf permits. It does not say who can
reach the leaf. `-rw-rw-r--` is only world-readable if every directory above it
grants `x` to other, and one `750` anywhere in the chain closes the whole branch
no matter how permissive everything below it is.

**Measured instance (2026-11-26).** S5 was filed with the audit log's modes
correctly measured — `775` on the directory, `0664` on each day's file — and
concluded both "group-writable" and "world-readable". The group half holds. The
world half does not: the chain is `/home` `755` -> **`/home/edible` `750`** ->
`.local` `775` -> `.local/share` `775` -> `pare` `775` -> `audit` `775`. Other
has no `x` on `$HOME`, so no second user reaches the directory at all. The leaf
mode was right and the exposure claim drawn from it was one hop too wide.

**The habit.** When filing or re-adjudicating any finding whose severity rests on
who can read or write a path, `stat` EVERY component from `/` down, not just the
target, and put the chain in the row. Two numbers decide a permissions finding:
the leaf's mode and the narrowest `x` above it. Reporting the first without the
second is how a correct measurement produces an overstated conclusion — the same
shape as rule 20's over-reporting case, but sourced from a real measurement
rather than a bad filter, which makes it harder to spot.

**Corollary for secrets.** The reverse also holds and is worth stating: a `0600`
file under a `771` directory is still protected by its own mode, but it is
protected by ONE bit. `~/.config/llama` is `700` and `token.env` is `600` — two
independent barriers, which is why that one is clean rather than merely lucky.

### REUSABLE — a timeout is not a cost; measure one before multiplying it

`join(timeout=5.0)` costs five seconds only when the thing it waits on is
stuck. A healthy wait costs the drain, which may be microseconds. So any
severity argument of the form "N items x T timeout = N*T" is an arithmetic
claim about a pathological case presented as a normal one, and it is cheap to
check.

**Measured instance (step 3c, 2026-11-26).** The reviewer filed
`agent_core/capture/store.py:262` `self._writer_thread.join(timeout=5.0)` as
blocking the loop "up to N*5 seconds" with N cached stores. Measured:
`close_all()` over **21 healthy stores = 40ms** — about 1.9ms each, three
orders of magnitude off. The 5s is reached only by a writer thread that does
not answer `_SHUTDOWN`, and when that happens the code logs it (`:263-267`).

**The second half of the ruling, which matters more than the arithmetic.** The
blocking join is not a defect at all: it IS the durability guarantee. The
spec's R4 requires that a failed write never be silent, and
`pare/capture_store.py:107-119` explains that this only works if the call does
not return until the commit has happened. Deferring or removing the join
reintroduces exactly the loss it exists to prevent. **Before filing a
synchronous wait as a defect, ask what breaks if it is removed** — a wait that
is load-bearing for durability looks identical, in a diff, to one that is
careless.

**Corollary.** Where an external supervisor bounds the wait, measure that too
and put it in the row: `systemctl --user show pare-daemon.service -p
TimeoutStopUSec` → `1min 30s`, which caps the worst case regardless of N.

### REUSABLE — "fully adjudicated" is scoped to the questions that were asked

A file closed with zero findings is closed against the axis it was walked on,
not against every axis. Re-opening it on a different axis is not redundant
work and it is not a reversal of the earlier pass.

**Measured instance (step 3c, 2026-11-26).** `pare/capture_store.py` was
already fully adjudicated — 43 leads, 0 confirmed, recorded at
`findings.md:1846-1858` — and that pass examined `:73`
`self._cache[db_path] = store` and correctly cleared it as "a single
synchronous-path write with no interleaving." True, and it answers whether
concurrent tasks interleave. It does not answer whether anything is ever
REMOVED from that dict. Q12 came out of asking the second question of a line
the first pass had already read and cleared.

**The habit.** When a step re-enters a closed file, say which axis closed it
and which axis is now open, in the row. Async interleaving, resource
lifecycle, permission reachability and ordering are four different walks over
the same lines, and a clean result on one is silent about the other three.

### REUSABLE — check that the documented rationale addresses YOUR gap

Rule 19 says a documented accepted risk is not a finding. The failure mode of
rule 19 is accepting a rationale that is adjacent to the gap rather than on
it. A docstring that admits a limitation earns rule 19 only for the
limitation it actually names.

**Three instances now.** X8: `types.py:376-378` justified `session_guid="pending"`
by citing the spec section for the injection boundary — a different feature
from the audit field it sat on. Q12: `agent_core/capture/project.py:9-10`
documents the per-launch PATH ("a per-launch path under xdg_state keyed by
channel_id") and nothing documents the per-launch RETENTION of a thread and a
connection. W19: `pare/agent.py:323-327` says `_active_slug` is "Best-effort
by design" and then justifies only `None`-versus-dead — not ambiguity among
several simultaneously live projects.

**The test.** Read the rationale and the gap as two sentences, side by side. If
the rationale would still be true after the gap were fixed, it was never a
justification for the gap. All three above pass that test, which is why all
three were filed rather than waived.

**Facts for later steps (step 3c).** The ascent is
`agent_core/capture/project.py:6-20` `resolve_capture_db`: walks `[cwd,
*cwd.parents]` (`:14`), breaks at `$HOME` or filesystem root (`:15`), matches
`(d / marker).is_dir()` (`:17`), returns `d/marker/"capture.db", True` (`:18`)
or the XDG per-channel fallback `(xdg_state/captures/<channel_id>.db, False)`
(`:19-20`). Marker defaults to `.pare` (`pare/config.py:42`). Exactly ONE lock
on the surface: `fcntl.LOCK_EX|LOCK_NB` on `.pare/daemon.lock`
(`pare/capture_store.py:84-87`), second holder gets a `RuntimeError` naming the
path (`:90-93`), handle closed before the raise (`:89`). `resolve()` is
synchronous throughout and called from `_bind_store` (`pare/agent.py:155-161`),
a `@contextmanager` entered at `:534`, `:562`, `:576`. One store per resolved
`db_path`, cached at `:73`, never evicted; `close_all` (`:127-136`) is the only
release and runs once from `ashutdown` (`pare/agent.py:386`, called
synchronously inside the async method's `finally`). Measured costs:
`CaptureStore.open` 12.25ms cold / 0.37ms warm; `close_all` 40ms for 21 healthy
stores; daemon `TimeoutStopUSec=1min 30s`, `Restart=always`, `RestartSec=5`.

### REUSABLE — a race is a finding only if an implementation exists that lacks it

Every check-then-use has a window. "X could change between the check and the
use" is true of all of them, so on its own it describes computing, not a
defect. The discriminating question is: **name the implementation that does not
have this property.** If you can name it, the gap is real and the name is the
fix shape. If you cannot, you are filing physics.

**Measured instance (step 3d, 2026-11-26).** Three of five reviewer findings
were this shape. F1: the daemon "could crash between the probe (`:364`) and the
return (`:365`)" — true, and equally true of any probe, any handshake, and any
authenticated connection, because the peer can always die one instruction
later. F5: `_wait_for_starting_daemon` "can return failure for a daemon that
starts just after the deadline check" — that is what a deadline IS; moving the
check does not remove the property, it moves the boundary. Both bodies conceded
the failures were narrow and recoverable, which is the tell.

**The contrast that makes the rule usable.** S6's race, from the same dispatch,
IS closable and that is exactly why it was filed: the daemon could take the
same `pare-spawn.lock` the TUI already takes, and then the two agree by
construction instead of by timing. A nameable fix is the difference between a
finding and a fact about the universe.

**Corollary for severity.** When a race IS real, its weight is the width of the
window times the cost of losing it — and the width is a measurement. Two
adjacent syscalls and a half-second process startup are both "a race"; they are
not the same finding.

### REUSABLE — follow the adversary a comment names

When a comment explains a guard by naming the party it is defending against,
that party is a lead, and usually a better one than the guard. The guard's
author already thought about their own side; the named party is the side nobody
audited.

**Measured instance (step 3d, 2026-11-26).** `pare/tui/daemon_lifecycle.py:359-362`
justifies re-checking before its unlink "because **a lock-less starter (the
systemd unit) may have bound since our first probe**." The reviewer quoted that
comment verbatim, correctly, and then filed a Medium about the two-syscall
window on the TUI's own side. Going instead to the named starter —
`agent_core/daemon.py:53-54` — found `if socket_path.exists():` /
`socket_path.unlink()`: no lock, no staleness test, no single-instance guard
anywhere in the file. The careful side's comment was an accurate map to the
careless side, and the half-second window there is four orders of magnitude
wider than the one that got filed.

**The habit.** Grep the comment for the actor: "the systemd unit", "a
concurrent spawner", "the operator", "another daemon", "the worker". Then open
that actor's code and ask whether it upholds the assumption the comment is
working around. A guard tells you where its author believed the boundary was;
the other side of that boundary is where the register's findings have come from
three times now (S5, W19, S6).

**Facts for later steps (step 3d).** `detect_or_spawn`
(`pare/tui/daemon_lifecycle.py:251`) has defaults `connect_timeout=0.25`,
`startup_timeout=5.0`; the lock is `(lock_dir or socket_path.parent) /
"pare-spawn.lock"`, opened `0o600` (`:310`), `flock(LOCK_EX|LOCK_NB)` (`:316`),
released in nested `finally`s (`:330` `LOCK_UN`, `:332` `os.close`); a
`BlockingIOError` loser goes to `_wait_for_concurrent_spawn` (`:317-319`), which
only polls and never reaps or unlinks. The unlink happens at exactly one site
(`:381`) behind four conditions. `agent_core/daemon.py:49-67`: `serve()` does
`parent.mkdir` (`:52`, no mode — see S3), unconditional `unlink` (`:53-54`),
then `start_unix_server(..., start_serving=False)` (`:62-67`) so the socket file
exists after `bind()` while `listen()` waits for `astartup()` to return — a
connect in that window gets ECONNREFUSED, which the TUI handles via
`_bound_in_kernel` -> True -> `_wait_for_starting_daemon`. Default socket path is
`$XDG_RUNTIME_DIR/<agent_name>.sock` (`agent_core/config.py:16-19`); measured
live, `/run/user/1000` is `700 edible:edible` and `/run/user/1000/pare.sock` is
`srwxrwxr-x` — the leaf is group-writable and the parent closes it, rule 27.
Measured: interpreter start + `import agent_core.daemon, pare.agent` = 0.44-0.45s.

### REUSABLE — "hand it to synthesis" must name what is still the reviewer's job

Telling a reviewer not to predict machine measurements fixes fabrication and
creates deferral. Both are failures to read. The instruction has to carry its
own boundary: **defer only what is genuinely outside your reach, and a fact in
this repo — or in a sibling repo on the same disk — is inside it.**

**Measured instance (step 6c, 2026-11-26).** The 6c brief opened with three
kinds of fact the reviewer could not settle (path existence, binary presence,
any count), written in response to 3c and 3d, where it had twice asserted a
magnitude it had no way to obtain. It worked: nothing was fabricated. Then two
of its five findings were the new failure:

- **F5** deferred `PARE_AUDIT_DIR`'s default as a machine measurement. It is
  `pare/config.py:39-41`, nine lines of plain source in the repo it was
  reading, and the quickstart's claim MATCHES.
- **F4** deferred two of `/mitm`'s operator-visible strings because the
  behaviour lives in `pare-mitm-mcp`, "external code." That repo is at
  `/mnt/secondary/projects/pare-mitm-mcp`, W13 had already measured its
  contract, and both strings are at `daemon/launcher.py:184` and `:202`. Both
  claims are TRUE.

**The two-sided instruction, which is what later briefs should carry.** Say
what to hand over AND what handing over does not excuse:
"A value only a running machine can supply — a file mode, a process's uptime, a
duration, whether a path exists on a disk you cannot see — name it and hand it
to synthesis. **A value written in source you can open is not one of these,
including source in a sibling repository.** Before deferring, say where you
looked for it."

**Why it matters beyond tidiness.** A deferred claim costs a synthesis
measurement, which is the scarce resource — reviewers have no shell, so every
deferral lands on the one party that cannot parallelise. Three of the four
deferrals across 3c/3d/6c were readable, so the instruction as written was
moving work the wrong way down the pipeline.

**Facts for later steps (step 6c).** The three framework builtins the register
had left open are resolved: `search_capture` (`agent_core/capture/tools.py:10`,
`class SearchCapture(Tool)`), `read_capture` (`:44`) and `search_vault`
(`agent_core/tools/_framework.py:87`) are `agent_core.tools.base.Tool`
subclasses, NOT worker tools, so they never pass through
`tool_factory.py:52`'s prefixing and are correctly written bare everywhere.
PARE's own declarative set is FIVE, not three (**corrected 2026-11-27**):
`read_vault_doc`, `search_capture` and `read_capture` from the class-level
`tools` list at `pare/agent.py:87`, plus `static_analyze` and `publish_finding`
appended conditionally by `register_tools`. Counting `register_tools` alone
undercounts, and this register did so twice before the T4 dispatch caught it. The prefix convention IS stated in the
operator docs — `docs/frida-quickstart.md:25-26` and
`docs/mitm-quickstart.md:38-39` — and nowhere in `pare/prompts/system.md`.
`~/Projects` does not exist (measured); the sibling repos live under
`/mnt/secondary/projects/`. Claim counts for the three quickstarts, as checked:
frida 32, mitm 48, tui 22.

### REUSABLE — a document written because it could not be tested is a lead, not a caveat

When a document says in its own words that its procedure was never run, that
sentence is the highest-value line in the file. It tells you the author's
confidence is derived rather than measured, and it marks every step below it as
unverified. Treat it as a pointer to walk the procedure against the repo
step by step, not as a disclaimer that excuses what follows.

**Measured instance (step 6d, 2026-11-26).** `bench/INSTALL.md:139-143` sends
the operator to a sibling document in bold — "**Follow `KIOSK-UBUNTU.md`
instead of copying the unit straight in.**" — and gives the reason plainly: "I
had no access to the Pi and could not test any of it, so that file proves one
layer at a time — a failure tells you which layer instead of leaving you with a
blank screen and four candidates."

The method described there is good, and the document is honest. It is also
where W20 lives: §4, "Install the unit," points at `~/pare-bench/systemd/`,
which is the Pi's HOSTNAME rather than the `~/PARE` checkout the sibling
document creates four sections earlier. The untested step is the one that
fails, and the author said in advance which steps those were.

**The habit.** Grep the operator docs for the admission — "untested",
"could not test", "I had no access", "should work", "in theory", "not verified
on" — and walk every procedure under it against the repo. A caveat is a map of
where the defects are.

**Related and distinct from rule 19.** A documented accepted risk is not a
finding. "I could not test this" is not an accepted risk; it is an unmeasured
claim, and unmeasured is exactly what this audit exists to measure.

**Facts for later steps (step 6d).** `bench/INSTALL.md` (221 lines) and
`bench/KIOSK-UBUNTU.md` (141) had no prior coverage; 66 claims checked, one
finding (W20). The bench deploy path is `scripts/bench_deploy.sh`, which
installs BOTH units from the repo (`:30-31`,
`bench/systemd/pare-bench-{status,kiosk}.service` -> `/etc/systemd/system/`) and
is invoked by `INSTALL.md:53-54`; it is the tested path and the kiosk document's
manual `install` block is redundant to it. The checkout on the Pi is `~/PARE`
(`INSTALL.md:51`); `pare-bench` is the HOSTNAME (`workers.yaml:113`), not a
directory. **Neither bench document adds a copy of the loopback bind** — S4's
four copies remain four. **Neither document contains a `dd` or raw-device
command**, so the recorded `uutils` hazard (the Pi's coreutils are the Rust
implementations, whose failures "look like disk errors") has no site in these
files; that note is recorded project knowledge and was NOT re-measured, since
the Pi is down. The only GNU-style flags in either file are `head -12` and
`head -c 400`, both supported by `uutils`; `curl` is not a coreutil at all.

### REUSABLE — read a spec's exclusion list before filing a mechanism as missing

A spec that asserts a mechanism in one section and disclaims it in another will
send you hunting for something that was never meant to exist. The disclaimer is
usually the more authoritative of the two, because exclusion lists are written
deliberately and restatements drift. So before filing "specified and not built",
find the section that DEFINES the mechanism and read its limits paragraph.

**Measured instance (apk_re_agents step, 2026-11-26).** Walking the
apk_re_agents trust boundary turned up
`specs/2026-05-12-pare-v1-design.md:395`: "Taint propagation (§4.5/§4.10)
raises the tier of any subsequent tool call whose args derive from these
fields." `grep -rniE taint` over `pare/` and the whole installed `agent_core/`
returns **zero hits**, and §4.9 lists `taint_propagation` as an audit-entry
field that `AuditEntry` does not have. That is three signals pointing at an
X8-class finding — a specified security mechanism entirely unbuilt — and it was
being drafted as one.

§4.10.1's closing sentence reversed it: "No HMAC, no side-index, no substring
matching, **no taint propagation**, no guardrail model." The exclusion is
explicit and reasoned, calibrated to the §1 benign threat model. The code is
right; `:395` and `:236` are the drift. The finding inverted from "a mechanism
is missing" to "the spec contradicts itself, and `:395` cites as its authority
the very section that denies it" — which became W21.

**The habit.** When a spec sentence asserts a mechanism, do two things before
filing its absence: follow the cross-reference it gives (`:395` cites
§4.5/§4.10 — read them), and grep the spec for its own negations ("no ", "not
", "does not", "out of scope", "deferred", "sufficient for"). A design document
states what it declines as carefully as what it requires, and the decline is
where the calibration lives.

**Corollary, and it is the same shape as rule 30 from the other direction.**
Rule 30 says check that a documented rationale addresses YOUR gap. This says
check that a documented ASSERTION is not contradicted by its own authority.
Both failures come from reading one sentence of a spec and treating it as the
spec's position.

**Facts for later steps (apk_re_agents).** `StaticAnalyze` is one of PARE's
three declarative tools and is NOT registered on the audited host
(`enable_apk_re_agents` False; the live daemon sets only `PARE_ARCTICBASE_URL`
and `PARE_MANAGER_TOKEN`). **Declarative tools bypass the risk gate and the
audit log entirely**: `ToolExecutor.run` (`agent_core/tools/executor.py:122-131`)
is `await tool.run(arguments, ctx)` with no pool, while worker tools are gated
inside `_DynamicTool.run` -> `RiskAwareToolPool.call_tool`. So no `AuditEntry`
is ever written for `static_analyze`, `publish_finding` or `read_vault_doc`.
**OPEN LEAD — CLOSED 2026-11-27, NO NEW FINDING. The spec DOES account for
it, and the gap is in the spec rather than in the implementation.**
`publish_finding` MUTATES an external system (ArcticBase) and is therefore an
ungated, unaudited write — whether the ArcticBase artifacts spec documents that
was NOT checked. Worth a step of its own.

**The check, finally run.** Four measurements settle it:

1. **The bypass is real and is W24's, already filed.** `ToolExecutor.run`
   (`agent_core/tools/executor.py:122-127`) is a lookup then
   `return await tool.run(arguments, ctx)` — no pool, no gate, no audit. A
   WORKER tool reaches the gate only because the factory-generated `run` calls
   it: `agent_core/workers/tool_factory.py:70`
   `result = await pool.call_tool(worker.name, tool_name, args, ctx=ctx)`. A
   declarative tool's `run` is PARE's own code. `register_tools`
   (`pare/agent.py:220-236`) says so in its first line: "Declarative tools
   only."
2. **§4.9's audit-entry schema CANNOT be populated for a declarative tool, so
   it never specified one.** `specs/2026-05-12-pare-v1-design.md:233-241`
   requires `request_id` ("the MCP request ID"),
   `worker_contract_version`, `mcp_protocol_version`, `worker`,
   `declared_tier`, `effective_tier`, `override_reason`,
   `taint_propagation`. A declarative tool has no MCP request, no worker and
   **no tier at all** — verified: neither `agent_core/tools/base.py` nor
   `pare/tools/publish_finding.py` declares any risk or approval attribute.
   "Per-tool" in §4.9 therefore means "per worker-tool" by construction.
3. **§4.10's trust boundary is scoped to worker output, not to tools.**
   `:245`: "**Worker outputs** are treated as untrusted-but-not-adversarial
   content ... Five enforcement points". Nothing there reaches a declarative
   tool.
4. **The artifacts spec names this exact state and ACCEPTS it.**
   `specs/2026-09-06-arcticbase-artifacts-design.md:399-400`: "**Two audit
   logs, unreconciled.** ArcticBase's `audit.jsonl` and PARE's dispatch rows
   are separate records, and nothing joins them. **Acceptable while one person
   operates both.**" It is carried as a known issue at `:614` (§7) and the
   retention table at `:479` scopes PARE's rows to "one row per dispatch" of
   the pool. Rule 19 applies squarely: a documented accepted risk is not a
   finding.

**So the implementation does what the specs describe, and no finding is filed.**
What the specs did not anticipate is a DECLARATIVE tool performing an external
mutating write — §4.9's schema presumes every audited dispatch is an MCP worker
dispatch, and `publish_finding` is neither audited nor expected to be. That is
a spec gap, not an implementation defect, and it is recorded here rather than
filed because every consequence of it is either documented and accepted (4) or
argued the other way by W24 itself (gating a publish tool would be perverse,
since publishing is its whole purpose).

**AND IT CORRECTS ONE CLAUSE OF W24, which is why this closure matters.** W24's
body reads "its external writes produce no `AuditEntry` at all ... There is no
gate to stop it and **no trail of what it published**." The first half is
right. The last clause is too strong: the artifacts spec states ArcticBase
keeps its own `audit.jsonl`, so a trail plausibly exists on the far side of the
write — PARE simply cannot join it. **Not verified from this repo**, because
ArcticBase is a separate system and only its client (`pare/arcticbase.py`)
lives here; the claim rests on the spec's own sentence. W24's finding is
unchanged — the defect is the docstring's false description of the chain — and
its row now says "no trail in PARE's audit log" with this caveat attached. `AuditEntry` has 16 fields; the four
specified-and-absent ones are `mcp_protocol_version`, `findings_ref`,
`session_id`, `session_epoch` (`args_redacted` is W17; `taint_propagation` is
W21). `_http.py` builds URLs from configuration only — the model's `apk_path`
reaches the JSON body and nothing else.

### REUSABLE — run the register's own rules against the register

An audit accumulates bookkeeping — class headers, counts, cross-references,
ID sequences — and that bookkeeping rots exactly like the product's. The
findings it files are a checklist to turn on itself before closing.

**Measured instance (step 8 numbering pass, 2026-11-26).** The X section header
read "Six confirmed. The class is one shape repeated: attacker-influenced text
reaches a Rich/Textual sink." It was written when X held six rows, all of that
shape. X7 (shell metacharacters in a documented paste command) and X8 (a
specified boundary never called) are neither counted by it nor instances of it.
**Both halves had rotted** — the same defect as W13's "ELEVEN tools" and D1's
pinned model literal, sitting in the register that files them.

Fixed per the register's own prescription rather than by re-numbering: the count
dropped and replaced by the command that reports it
(`grep -cE '^\| X[0-9]+ \|' docs/audit/findings.md`, run and verified), and the
shape claim scoped to the rows it describes.

**The checklist that found things, in the order it found them.**
1. **IDs unique?** Extract every `^| <ID> |`, sort, look for repeats.
   Mechanically, not by eye.
2. **Gaps explained where a register READER will see them?** D6 was refuted and
   retired, and that was recorded only in a report file. A gap with no note
   reads as a lost row.
3. **Cross-references resolve?** Extract every `[AOQDSWXI]\d+` from every row
   body and diff against the real IDs. One dangling reference found (Q11 citing
   the retired D6).
4. **Counts and class claims still true?** This is where the rot was.
5. **Dedup per CLAIM, not per file.** Co-citation is normal and dense —
   `pare/agent.py` is cited by nine rows. Review each multi-cited file pair by
   pair and ask what each row asserts.
6. **Severity tally derived from the rows**, never carried forward from the last
   summary.

**A refuted number is never reused.** Reuse makes every earlier reference to it
ambiguous, including references in commit messages and reports already written.
Retire it and say so.

### REUSABLE — never tell a reviewer a readable path is unreachable, and say where to write

Two brief defects from T1 of the agent.py recovery sub-audit, both mine, both
of the same family as rule 33: an instruction written to SAVE the dispatch
effort instead degraded its output.

**1. Scope an exclusion to the leads, never to a capability.** The T1 brief
settled five cross-file leads for the reviewer and justified it like this:
"claims about code in `agent_core`, an installed dependency **you cannot
usefully reach from the repo tree**." That clause is false — `agent_core` is
readable at `.venv/lib/python3.12/site-packages/agent_core/` — and it did not
stay in its lane. It bled onto **L16, a lead synthesis had NOT settled**, whose
claim was that closing `mcp_pool` directly "ensures its worker subprocesses
don't outlive the daemon". The reviewer declared it unverifiable, wrote the
exact grep that would have settled it, and declined to run it — correctly, by
the brief it was given. It then reported the non-finding as its only finding.

MEASURED afterwards by synthesis, in three reads: `MCPClientPool.close_all()`
(`agent_core/workers/client_pool.py`) is a "Shutdown reaper. EVERY wait here is
bounded", it disconnects each worker under a bounded timeout, and its final
pass calls `_kill_pid(worker, pid)` for every orphan whose owner task is not
done. `_kill_pid` is `os.kill(pid, signal.SIGKILL)` — "Spec section 7: on
timeout, HARD-KILL the recorded child pid" — guarded against `pid <= 1`
precisely so it cannot signal the daemon's own process group. **The claim is
true, and it was verifiable the whole time.**

So: write "leads L5, L6, L11, L12 and L14 are settled; do not re-derive them",
and nothing about what the reviewer can or cannot read. If a path IS readable,
name it — `.venv/lib/python3.12/site-packages/agent_core/` — because a reviewer
that believes a dependency is out of reach will file "unverifiable" against
every claim that touches it.

**2. Tell the reviewer where to put its report, because `context/` is
destroyed.** T1's reviewer wrote
`docs/audit/qwen/verified/context/report-task1-lifecycle.md`. That directory is
WHOLLY GENERATED — `mkctx.py` opens with `shutil.rmtree(OUT)` — so the next
regeneration would have deleted it without a word, and in the meantime it sat
as an untracked foreign file inside the reviewer's own context input. Moved to
`docs/audit/qwen/returns/`. Every brief should name a write target outside
`context/`, or tell the reviewer the RETURN is the whole deliverable.

**The shared lesson, which is now four for four.** Every defect this audit has
found in its own briefs came from an instruction added to make the dispatch
cheaper or safer: rule 33 (deferring facts that were readable), rule 29
(scoping "fully adjudicated"), and both halves above. An instruction that
narrows what the reviewer does is exactly as capable of producing a wrong
answer as the surface under review, and it is not reviewed by anyone.

### REUSABLE — withhold the answer and ask for the walk, when you already know

T2 of the agent.py recovery sub-audit ran an experiment worth repeating.
Synthesis had already found the finding — `_drain_pane_activity_queue`'s early
return at `pare/agent.py:417` discards queued records with no counter bump and
no log line, which is verbatim the failure the same docstring calls "the bug"
it fixed. Instead of putting it in the brief, or omitting the subject, the brief
asked the reviewer to **walk every path by which the function can return and
name any path where the docstring's promise does not hold**, and said nothing
about what it would find.

It found `:417` unprompted, produced a loses/counted/logged table for all three
return paths identical to the one synthesis had measured, and independently
established that only cancellation can kill the consumer task (`while True:` at
`:470`, `except Exception:` at `:474`, `CancelledError` being a `BaseException`
subclass). Filed as W23.

**Why this is worth doing rather than just filing your own finding.** W23 is
not reachable by any runtime condition today, which is the class of finding
most likely to be an analysis error — a story that holds together in one
reader's head. Two independent walks of the same source reaching the same table
is stronger evidence than one careful reader plus a reviewer who was told the
answer. It also costs nothing: the brief had to describe the surface anyway.

**The form that works:** name the promise, demand the enumeration ("walk EVERY
path, including each early return"), require a per-path verdict in the RETURN,
and add "if every path holds, say that, and quote the lines that make it hold"
so the honest negative is an available answer. Do not hint. Do not ask "is
there a bug at :417".

**And it still has to be re-adjudicated.** The same dispatch filed two further
findings, both refuted here: one objected to hedged language around a guard
that handles a real state (rule 31), and one read the wrong counter site —
there are two drop counters in this file, intake-overflow at `:544-555` and
shutdown-drain at `:426-436`, and the docstring it called wrong was talking
about the other one. Corroboration on the finding you planted is not a reason
to relax on the findings you did not.

**One synthesis error, recorded because it changed a recommendation.** My first
reading of W23's fix said deleting the `task.done()` clause would make
`queue_.join()` hang forever against a dead consumer. It would not: `:425` is
`asyncio.wait_for(queue_.join(), timeout=timeout)` and is bounded either way.
Deleting it is safe but spends the full 5s window on every shutdown where the
consumer is already gone. Check whether a wait is already bounded before
calling an unbounded-wait hazard.

### REUSABLE — a branch the consumer cannot reach is not a finding, and the test suite is where you check

T3 of the agent.py recovery sub-audit produced a textbook near-miss, filed
nowhere, worth keeping as the shape to recognise.

`pare/agent.py:454-455` claims the capture write happens "on its own dedicated
thread -- not on this task, and **not on the event loop at all**". An absolute
claim, and `CaptureStore.write` does have a second path:
`agent_core/capture/store.py:196-202`, `if self._writer_thread is None:` →
`_insert_record(...)` **inline on the caller's thread**. Found independently by
synthesis and by the reviewer, which rated it [Medium].

**It is not a finding, for a reason the reviewer itself established and then
overrode.** The docstring names `CaptureStoreManager.write_async` — PARE's
method — and PARE's manager only ever builds disk-backed stores
(`pare/capture_store.py:64` `CaptureStore.open(db_path)`;
`store.py:78-79` starts the writer thread whenever `db_path is not None`). The
inline path needs `CaptureStore.open_memory()`, which appears in eight test
files and **nowhere in `pare/`**. A claim scoped to the pipeline it documents
is not falsified by a capability of the dependency that the pipeline never
invokes. The reviewer wrote "Reachable from PARE production: NO" in the same
RETURN and filed it Medium regardless — reachability stated but not applied.

**THE CHECK THAT TURNS THIS FROM A NEAR-MISS INTO A REAL FINDING, when it
fires.** If a test asserted the guarantee against a store lacking the
mechanism, that assertion would be VACUOUS — green forever, proving nothing,
and the docstring would then be backed by coverage that cannot fail. So go
look. Measured here: every `write_async` test is in
`tests/test_capture_store_manager.py` against `tmp_path` (real writer threads);
the timing test at `test_tui_handle_other.py:187` uses `_real_manager(tmp_path)`
and injects a blocking `time.sleep` through `_pre_write_hook` **on the writer
thread**, with its own docstring explaining that monkeypatching
`CaptureStore.write` wholesale would bypass the isolation under test; and the
eight `open_memory()` sites assert command output, artifact descriptors,
snapshot listings and a ContextVar property. **No overlap. No vacuous
assertion.** Clean.

**So the rule has two halves.** When a dependency offers a branch that would
falsify an absolute docstring claim: (1) establish whether the documented
pipeline can reach it, by finding the constructor and grepping production code
separately from tests; (2) if it is tests-only, check whether any test rides
that branch while asserting the property the branch removes. Half (1) usually
refutes the finding. Half (2) is where the real one hides, and skipping it is
how a guarantee ends up resting on a test that would pass without it.

### REUSABLE — a registry assembled from two sources will be miscounted if you read one

T4 of the agent.py recovery sub-audit produced the same synthesis error twice
in one task, in two different registries, and the dispatch caught both.

**Error 1.** W24 was filed saying PARE has "exactly three" declarative tools.
There are **five**. `pare/agent.py:87` is a class-level
`tools = [ReadVaultDoc, SearchCapture, ReadCapture]`, and `register_tools`
(`:220-236`) appends two more conditionally — `StaticAnalyze` at `:230`,
`PublishFinding` at `:235`. I read `register_tools`, because that is where the
`"Declarative tools only"` docstring lives, and took its contents for the set.

**Error 2.** W25 was filed saying `handle_command`'s docstring names 2 of 12
commands. It names **5 of 25**. `CommandRegistry.build`
(`agent_core/commands/registry.py`) is
`BUILTIN_COMMANDS + list(agent_command_classes)` minus `disabled`;
`BUILTIN_COMMANDS` holds 13, and PARE's `disabled_builtins`
(`pare/agent.py:102-104`) disables none of them because it holds TOOL names
(`cat`, `head`, `tail`, `ls`, `grep`, `find`, `read_lines`) — a different
namespace that looks like it should be relevant and is not.

**Both are one error: the set has two sources and I measured one.** A
class-level list plus a runtime extension; framework builtins plus agent
classes. In each case the source I read was the one with the explanatory
docstring attached, which is exactly why it felt authoritative.

**And the error propagated before it was caught.** "Exactly three" had been
written into this file twice as a REUSABLE fact, so `mkctx` was shipping it to
every reviewer. Both occurrences are now corrected. A wrong count in a
reusable-facts block is worse than a wrong count in a finding, because the
finding gets re-read and the fact gets inherited.

**The procedure.** Before stating the size of any registered set: find the
assembly point — the `build`, the `register`, the `+` — and enumerate **every**
operand. Then grep for a disable/filter set and check which namespace it is in.
Then state the number with the assembly point cited, so the next reader can
re-derive it. Better still, per the stop-the-clock rule, state the sources
rather than the total.

**The irony is worth keeping as the memory hook:** W25 is a finding about a
docstring that enumerates part of a set, and synthesis's version of it
enumerated part of a set. If you are filing a finding about an incomplete
count, that is the moment to re-derive your own.

### REUSABLE — "no guard at the route" and "the route cannot be entered" are different claims

T5 of the agent.py recovery sub-audit found an unprotected route and filed
nothing. The distinction is worth stating because it is the difference between
W23 (filed) and this (not).

`_settle`'s docstring (`pare/agent.py:665-670`) asserts a universal: every
tool_call id "must be settled before this round can be abandoned **by any
route**". Enumerating the routes out of `handle_chat`'s tool loop finds seven,
and the outer `except Exception` near `:862` has **no `_settle` call of its
own**. That is a real asymmetry.

It is not a finding, and three separate tests all say so:

1. **Reachability.** Nothing between `:696` (where the round's tool_calls are
   written) and `:818` (where results are written) can raise an `Exception`.
   `ToolExecutor.run` returns an error string for every `Exception` and
   re-raises only `CancelledError`; `_publish_artifact_descriptor` catches
   `ArcticBaseError`/`OSError` and never raises; `guard.should_run`/`record` do
   not raise. The only thing that CAN arrive is `CancelledError`, and `:772`
   settles it explicitly before re-raising.
2. **The author documented the mechanism at the relevant site.** The comment at
   `:764-769` says "ToolExecutor.run re-raises CancelledError — a
   BaseException — so the `except Exception` below never sees it, and without
   this the round's add_assistant_tool_calls entry would keep ids that no tool
   result ever answers, invalidating this channel's NEXT request." Rule 30's
   test is whether a documented rationale addresses YOUR gap. This one does.
3. **The register's bar.** Name what a reader would WRONGLY conclude. A reader
   concludes every route settles; that is true. There is no wrong belief
   available, so there is no finding.

**Contrast with W23, filed the same sub-audit on a similar-looking shape.**
There the unprotected path was reachable by a condition in the same file
(`task.done()`), the docstring named the exact resulting failure as "the bug"
it had fixed, and the obvious fix was the wrong one. Shape alone does not
decide; reachability, documentation at the site, and an available wrong
conclusion decide.

**The question to put in the brief**, which is what produced this cleanly:
ask the reviewer to enumerate every route AND to "state whether a route is
unreachable because of a guard at the route itself, or because of something a
DIFFERENT function happens to do — those are not the same, and I want to know
which." It found all seven routes including the withheld one and answered the
reachability question directly.

**The residue, recorded because it is real and is not a defect.** The
invariant's safety on the exception route rests on `ToolExecutor.run`'s
behaviour, which lives in **another package**. W9 proved in this codebase that
one dependency-bump commit (`49ba3bc`) silently broke five cross-repo citations
at once. If that method ever let an `Exception` through, `:862` would persist
dangling tool_call ids to the Conversation's JSONL and the channel's NEXT
request would be invalid. A cross-package durability exposure, not a finding.

### REUSABLE — verifying the hard half of a claim is not verifying the claim

T6 of the agent.py recovery sub-audit: synthesis checked the difficult,
cross-package half of a claim, got it right, and never read the three
consecutive lines in the open file that falsified the rest of it.

The claim (`pare/agent.py:871-872`): "The content is the descriptor's **eight
fields as-is plus a retrieval command**" — i.e. a 9-key object.

**What I verified, correctly and at some effort.** That "eight" is right:
`ARTIFACT_DESCRIPTOR_FIELDS` (`agent_core/workers/artifacts.py:27`) is seven,
its docstring explains that `produced_by` is "the eighth field of the object
that gets published, added by the daemon AFTER validation", and
`risk_pool.py:684-687` builds the descriptor from exactly those seven plus
`produced_by`. Two files in an installed dependency, and the count is subtle
enough that a reviewer who "corrects" 8 to 7 has misread which object is
counted.

**What I did not read.** `:906-908`, three consecutive lines in the function
already open: `content = dict(descriptor)` (8), `content["retrieval"] = ...`
(9), `content["produced_at_project"] = slug` (**10**). The docstring omits a
field. W26.

**The failure mode has a shape worth recognising.** A claim with a hard part
and an easy part attracts all the effort to the hard part, and the easy part
gets credited by association — "I checked the count, the count is right, R5 is
right." Verifying a hard sub-claim produces the FEELING of having verified the
claim, which is exactly when to re-read the sentence and ask what else it
asserts.

**The procedure:** after settling the difficult half, re-read the claim as a
sentence and list every assertion in it separately. Here: (a) the content
includes the descriptor's fields, (b) there are eight of them, (c) as-is,
(d) plus a retrieval command, (e) and nothing else. (e) is the one nobody
checks, because it is implied rather than stated — and an enumeration always
implies it.

**Second finding from the same dispatch, a different class.**
`tests/test_publish_artifact_descriptor.py:68` is
`EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."` — the
expectation is built by the same f-string, from the same dict, as the code under
test. With respect to quoting it is a tautology: green for any path value,
before a fix and after. So the test that appears to cover the retrieval line
cannot detect X7's injection vector, and X7's regression test must be NEW, must
pin a LITERAL string containing metacharacters, and must be verified failing
against pre-fix code. **When a test's expected value is computed the same way
as the actual value, it pins the shape and tests nothing about the
transformation.** That is the second instrument in this audit unable to see
what it appears to measure, after `sweep_rejects.py`.

### REUSABLE — a line number is a measurement; one taken from a note gets shipped to every reviewer

T7 of the agent.py recovery sub-audit: the dispatch's citation was right and
mine was wrong, and mine had been copied into four places.

**The error.** `pare/agent.py:87` is
`tools = [ReadVaultDoc, SearchCapture, ReadCapture]`. I had recorded it as
`:98`, which is a **comment line** about `vault_path`, eleven lines further
down. The true layout of that class block, now verified by reading it with line
numbers attached: `:87` the `tools` list, `:88-89` a comment saying
StaticAnalyze and PublishFinding are appended in `register_tools()` when their
backend is configured, `:90-96` the `commands` list, `:98-101` the
`disabled_builtins` rationale, `:102-104` `disabled_builtins` itself.

**Why it spread.** The number entered a note early, and every later use copied
the note instead of re-opening the file — including W24's row and **two
REUSABLE facts in this file**, which `mkctx.py` renders into `context/*.md` and
ships to every subsequent reviewer. Four occurrences, one never-measured
number. This is the second time an unmeasured detail reached this file and was
broadcast (the first was "exactly three declarative tools", rule 40), and both
times a dispatch caught it rather than synthesis.

**So this file is an amplifier and needs a stricter standard than a finding's
prose.** Before a fact with a line number enters here, open the file at that
line and confirm the quoted text is on it. A citation copied from an earlier
message of my own is not a measurement, however recently it was written.

**Corollary worth having, because it is cheap.** When reading a region to check
one citation, print the whole block with real line numbers
(`sed -n 'A,Bp' f | cat -n` plus an offset, or equivalent) and fix every
citation into that region at once. Checking `:98` alone would have corrected
one number and left `:90-97` — also wrong, the `commands` list ends at `:96` —
untouched, and both were fixed in the same pass only because the block was read
whole.

**And verify the fix landed.** The replacement was followed by a grep proving
zero occurrences of the old number remain, per CLAUDE.md's rule that a
`replace()` matching nothing is not an error.

**One substantive consequence for W24.** `:88-89` is a comment that already
names StaticAnalyze and PublishFinding as conditional appends, so the file DOES
document the five-tool set at the declaration site — two lines below where I
stopped reading. W24's finding (the docstring's blanket gating assurance) is
unaffected, but "no docstring on the path says it" is too strong about the tool
SET: what is undocumented is the gating and audit bypass, not the membership.

### REUSABLE — run the canonical instrument; a mirror of it inherits your assumptions

Measuring the recovery scope, synthesis wrote a script that "mirrors
`sweep_rejects.py`'s dedup and `mkbrief.py`'s locate, so the set this prints is
the same set those two count." It did not print the same set. The mirror said
**219 locatable across 10 files**; the canonical
`.venv/bin/python docs/audit/qwen/sweep_rejects.py` says **222 across 11**, and
the register had been carrying 222/11 correctly all along.

**The cause.** The mirror globbed `p5_claims__*` only. The sweep also covers the
other passes, and three locatable rows live there: two in
`p4_external_effects__pare_agent` (`pare/agent.py:196,197`) and one in
`p1_timeouts_waits__pare_tools__http` (`pare/tools/_http.py:89`). Per-file the
two instruments agreed EXACTLY wherever both looked — `app.py` 95, `uart` 5,
`protocol` 3, `read_vault_doc` 2 — so the dedup and locate logic really was
faithfully mirrored. **The scope was not, and scope is the part a mirror cannot
inherit, because it is the part you re-decide when you write the glob.**

**Consequence that mattered.** The agent.py sub-audit was built from
`p5_claims__pare_agent` and declared "all 103 deduped leads adjudicated". Two
locatable agent.py rows from another pass were outside it, so the claim was too
strong and had to be narrowed to "all CLAIM leads". The two rows turned out to
be quote-only POINTERS with empty `verdict`, `about` and `claim` — the p1/p4/p6
passes record code locations, not assertions — so nothing was mis-adjudicated,
but that was luck, not method.

**This is the third instance of one shape** (rule 40: a registry assembled from
two sources, one measured; rule 42: a claim with two halves, the hard one
verified). Here: **a corpus assembled from several passes, one pass globbed.**
The common tell is a set whose membership comes from more than one place, and
the common error is measuring the place you were already looking at.

**The procedure, cheap and decisive.** When a canonical instrument exists —
especially when the record you are correcting explicitly says "run
`sweep_rejects.py` for the live numbers" — RUN IT, and use a mirror only to
explain a number the instrument already gave you. If the two disagree,
reconcile to the last row before writing anything down: summing the
instrument's own column (`grep -oE "locatable=[0-9]+" | cut -d= -f2 | awk
'{s+=$1} END{print s}'` → 222) is what located the three missing rows in one
step, and no amount of re-reading the mirror would have.

### REUSABLE — NEVER regenerate the context between filing a finding and dispatching a brief that withholds it

**This rule exists because the small-file sweep's withholding FAILED and the
failure was mine, discovered afterwards.** Record it before the one below,
which was written from the spoiled dispatch and is now scoped down.

`mkctx.py` renders every filed row into `context/*.md` AND writes a one-line
summary per finding into `INDEX.md` — and every brief REQUIRES reading
`INDEX.md` in full, with a `wc -l` read-receipt to prove it. So a finding filed
before the regeneration is **handed to the reviewer as a headline**, no matter
how carefully the brief withholds it.

What leaked, verbatim from `INDEX.md` at the time of that dispatch:

    88: **W28** [Low] — THE PANE-ACTIVITY MESSAGE EXPLAINS ITS OWN EXISTENCE
        WITH A LOCK THAT IS NOT ON THE THING IT N…
    89: **W29** [Low] — "THE SLUG AND THE CAPTURE STORE ALWAYS RESOLVE TO THE
        SAME PROJECT" IS TRUE OF THE TWO WALKS A…

Line 88 gives away W28's whole point. Line 89 is worse: truncated mid-phrase it
still reads "is true of the two walks a[nd false of their callers]", which is
the complete answer to the question the brief asked blind. The reviewer's tool
calls confirm it read `INDEX.md` and did NOT open `W28.md` or `W29.md` — the
titles alone were enough.

**The procedure.** Dispatch FIRST, regenerate AFTER. Concretely: adjudicate →
write the brief against the CURRENT generated tree → dispatch → re-adjudicate
the return → file → `mkcarry.py` + `mkctx.py` → gate → commit. If a finding is
already filed and a later brief must withhold it, either dispatch before
regenerating or accept that it is exposed and say so in the report. Never claim
independence for a dispatch whose INDEX carried the answer.

**Where this bites hardest:** the withhold-and-ask design is this audit's best
instrument — it produced W23 and the T5 and A3 enumerations — and it is worth
exactly nothing if the answer is sitting on line 88 of the required reading.

### REUSABLE — a reviewer's decomposed sub-answers can beat its verdict line, but check for answer leakage first

The small-file sweep produced one dispatch in which the structured answers were
right twice and the one-line verdicts were wrong twice, in opposite directions.
Both are arguments for the same brief design.

**Direction 1: sub-answers prove a finding the verdict denies.** The brief
withheld W28 and asked in four parts what the flock locks, when it is taken,
what its error message excludes, and whether the TUI opens the store. The
answers were all correct — `daemon.lock` not the store, only under
`is_project`, "another PARE daemon", TUI no — and those three facts ARE the
finding. The verdict line then said "stated reason is the real mechanism: yes".

**Direction 2: the verdict is right and the stated reasoning is false.** On the
project-slug invariant it answered "always survives: no" — correct — but argued
it from `_active_slug` catching a `NoProjectError`, which never happens, since
`_active_slug` does not call `resolve_project_slug` at all. Chasing the thing
the answer gestured at rather than the argument it gave produced **W29**.

**CORRECTION, and it rescopes this whole entry: direction 2 was almost
certainly ANSWER LEAKAGE, not insight.** `INDEX.md` line 89 — required reading
for that dispatch — carried W29's title, which even truncated reads "is true of
the two walks a[nd false of their callers]". So the reviewer had the conclusion
and produced support for it that does not exist. That is the signature of
confabulation from a leaked answer, and it is a much better explanation than
"a wrong argument that happened to point the right way". The finding was still
synthesis's: the callers were checked because the answer pointed there, and the
asymmetry was real.

Direction 1 survives the correction and is the sturdier half — there the
headline was leaked too (line 88) and the reviewer STILL concluded "stated
reason is the real mechanism: yes" while its own four sub-answers said
otherwise. Leakage cannot explain that; only the decomposition saved it.

**So the usable lesson is narrower than first written.** Ask for named parts,
because the parts are more reliable than the verdict. But before crediting any
agreement as independent confirmation, check what `INDEX.md` was carrying at
dispatch time — see the rule above.

**What to do with this.** Ask for the decomposition, and treat the sub-answers
as the evidence and the verdict as an opinion. Concretely:

- **Write briefs that force named parts** — "(a) what file, (b) under what
  condition, (c) what does the error say, (d) does X actually happen" — rather
  than "is this claim true?". A model that cannot hold four facts together into
  a conclusion can still report four facts correctly, and four correct facts
  are a finding whoever assembles them.
- **Re-derive the conclusion from the sub-answers yourself** before accepting
  or rejecting the verdict. The contradiction between (a)-(c) and "yes" was
  visible without reading any source.
- **When a verdict is right but its reasoning is false, do not file the
  reasoning and do not discard the verdict — go look where it pointed.** W29
  was found because the wrong argument was about CALLERS, and the callers were
  in fact where the asymmetry lived. The pointer survived the argument.
- This is the inverse of rule 24's hazard (inheriting a clean verdict). Here
  the hazard is discarding a correct verdict because its justification is
  visibly bad.

### REUSABLE — citation rot is predicted by the CHURN of the cited region, not the age of the citation

Measured across this audit, with both outcomes in the same package and the same
dependency version (agent_core 1.13.0):

**Rotted** — all into `agent_core/workers/risk_pool.py`, a large file under
active change, plus one into `agent_core/agent.py`:
- `pare/tui/widgets/approval.py:34` cites `risk_pool.py:409-414` for the gate's
  accepted decision set; that span is now a comment about `or {}` collapsing
  falsy non-dicts in tier normalization. Real gate: `:513-521`.
- `approval.py:37` cites `risk_pool.py:481-482` for the critical re-check; that
  span is now an f-string about an undeclared `artifact_drive_id`. Real
  re-check: `:586-587`.
- `pare/agent.py:571-573` cites `agent_core/agent.py:147`, which now names the
  opposite of what it claims (W9's fifth site).

**Survived** — all into small, stable, single-purpose methods:
- `pare/tui/app.py:815-816` → `agent_core/client.py:53`
  `assert self.writer is not None, "connect() before send()"` — EXACT.
- `approval.py:41-45` → `agent_core/adapters/cli.py:64-75` — exact.
- `pare/capture_store.py:108` → `capture/store.py:191-208` (`async def write`)
  and `:116` → `:210-214` (`async def get`) — both still exact after two minor
  bumps, 1.11.0 → 1.13.0, which an earlier note had PREDICTED would rot.

**The pattern.** Every rotted citation points into a file whose body is being
actively reworked; every surviving one points at a short method whose shape is
settled. Age is not the variable — the `capture_store.py` pair is among the
oldest and is intact, while `approval.py`'s pair broke on a single version
bump.

**Use it to prioritise, since replacing every line-number citation at once is
not worth it.** Convert to method names (or drop) the citations that point into
large, churning files — in this codebase that means `risk_pool.py` and
`agent_core/agent.py` above all. A citation into something like
`client.py`'s three-line `send` is cheap to leave alone, and naming the method
instead buys little.

**And check both questions separately when one is found stale**, because they
have very different consequences: does the cited LINE still hold what it is
cited for, and does the BEHAVIOUR still exist anywhere in that file? A rotted
pointer to a control that is intact is a documentation defect. A rotted pointer
to a control that is GONE is a security finding. Both of `approval.py`'s were
the former, and `risk_pool.py:586-587` turned out to be *stricter* than the
docstring's quoted code — it also rejects a whitespace-only justification.

### REUSABLE — a TRUE sentence whose referent is misreadable is filable, but only once the misreading is observed

Most W-class findings are about statements that are false. This is the other
kind: a statement that is true as the author meant it, phrased so that a
careful reader takes the wrong referent and concludes it is false.

`pare/tui/app.py:474-479` is the worked example. "Reaches
`Pane._daemon_session` directly ... rather than adding a public setter there,
since that file is out of scope for this task; **confined to this one call
site**" bounds the cost of reaching into another widget's private attribute,
and the private write does occur exactly once, at `:486`. But "call site"
ordinarily means a place where a FUNCTION is called, and the method has two
callers (`:578`, `:835`). The G4 dispatch counted the callers and filed
"[Medium] Docstring falsely claims ..." as its headline finding.

**The discipline: do not file ambiguity you merely notice; file ambiguity that
has already misled someone.** Rule 41's "available wrong conclusion" test is
cheap to satisfy in the abstract — almost any sentence can be misparsed if you
try — and a register full of speculative ambiguities is worth nothing. A
reviewer actually spending its best finding on the wrong reading is evidence of
a different quality, and it is free: it already happened.

**Then file it narrow, and say in the row that the claim is TRUE.** The risk
unique to this shape is that a reader of the REGISTER "fixes" working code. The
row must name the fix as documentation-only and, where the prose records a
deliberate design decision (here: not adding a setter to a file that was out of
scope), say explicitly that the decision is not what is being questioned.

**Severity stays Low when the wrong conclusion is cheap to discover.** A
refactorer greps and resolves this in seconds and no behaviour depends on it,
which is what separates it from a false mechanism claim.

### REUSABLE — when a finding's own supporting text restates the thing it denies, that is the tell

The G4 dispatch filed "[Low] SIGHUP handler docstring rationale is inverted"
against `pare/tui/app.py:526`, arguing that "it is in its own session, so it
gets no hangup" explains why the daemon is SAFE rather than why the handler is
needed. Its own next sentence was: "The daemon's session isolation means it
won't receive SIGHUP, but the TUI's death without cleanup would orphan it."

That is precisely what the docstring says. Read whole, it is: SIGHUP's default
"kills the process without running on_unmount -- **orphaning a daemon we
spawned** (it is in its own session, so it gets no hangup)" — the parenthetical
exists to explain why the daemon is ORPHANED instead of dying alongside us,
which is the entire justification for installing the handler.

**So when adjudicating a "the stated reason is wrong" finding, read the
finding's own explanation as a candidate paraphrase of the docstring before
reading it as a refutation of it.** If the two say the same thing, the finding
is self-refuting and the reviewer has mistaken a fragment for the whole
sentence. This is the specific failure mode of quoting a parenthetical without
its main clause — and it is the mirror of rule 42, where synthesis settled the
hard half of a claim and credited the rest: here a reviewer settled the whole
claim and then disbelieved it.

**Generalisation worth holding:** a reviewer that is reasoning soundly and
labelling badly is far more common than one reasoning unsoundly. Check the
reasoning before the label, and keep the reasoning when the label is wrong —
the G5 dispatch's best contribution (the generation check guards the indicator,
not the content) arrived attached to six findings that were not findings.

### REUSABLE — a claim quantified over a SET is settled by a census, not by one member of it

"Tests pass a tmp path" (`pare/tui/app.py:353-354`) is a claim about every
test that constructs the app. Synthesis settled it by grepping, finding
`tests/test_tui_operator_fixes.py:74`'s
`kwargs.setdefault("tui_config_path", tmp_path / ...)`, and marking the lead
CONSISTENT. The claim is false: `tests/test_tui_app_integration.py` constructs
`PareTUI(` eight times and never passes it. The G2+G6 dispatch caught it.

**This is rule 42 recurring in a new costume** — settle the hard or convenient
part, then credit the quantifier — and it recurred one audit session after rule
42 was written, which is the useful fact. Rule 42 said "re-read the claim and
enumerate every assertion". That is not enough on its own, because here there
was only ONE assertion; what went unenumerated was the SET the assertion ranges
over.

**The operational form: when a claim says tests, callers, panes, workers, every
or all, produce the list and count it before judging.** The cost is one command
in this codebase:

    for f in $(grep -rln "PareTUI(" tests/); do \
      echo "$f: $(grep -c 'PareTUI(' $f) ctor / $(grep -c tui_config_path $f) cfg"; done

Two columns per file, and the outlier is visible immediately. A single `grep -rn`
that returns a hit answers "does any member do this", which is a different
question and usually the wrong one.

**And when a census finds a split, check whether the suite states a policy
somewhere**, because that converts a doc defect into a code defect: here
`test_tui_operator_fixes.py:9` says "nothing touches the real `~/.config`", so
the docstring is right and the other test file is the party out of line. That
decides which side the fix belongs on, and most W-class findings get fixed in
the prose — this one must not be.

### REUSABLE — a census by CLASS NAME cannot see a subclass, and that is how a discharged sweep stays wrong

The fix phase broke the X-class SINK INVENTORY, which `findings.md` recorded as
"complete", "DISCHARGED", and "No other Rich/Textual display sink exists in
`pare/`". Two sinks were missing and both were missing for the same reason: the
inventory was built by grepping two widget class names, `Static(` and
`RichLog`.

- `StatusBar` (`pare/tui/widgets/statusbar.py:28`) is `class StatusBar(Static)`.
  It is a display sink with `Static`'s `markup=True` default, and `Static(`
  cannot match its construction, which reads `StatusBar(id="status-bar")`.
- `Markdown(id="live-reply")` (`pare/tui/app.py:465`) is a third widget class
  the grep never asked about.

**This is rule 50 in a new costume, one session after rule 50 was written.**
Rule 50 says a claim quantified over a SET needs a census of the set. The new
part is that *the census instrument itself can be narrower than the set*: a
grep for class names enumerates constructions of those names, which is not the
same set as "display sinks", because inheritance and other classes both escape
it. Producing a list and counting it — rule 50's remedy — does not help if the
list was generated by the too-narrow filter.

The same shape bit a second time in the same session, on a smaller scale:
`grep "Text("` over `pare/tui/` returned only `panes/uart.py:338` and so
`_write_entry`'s `Text` arm was briefly recorded as declared-but-unentered.
The live caller is `Text.assemble(...)` at `app.py:807` — the operator's echoed
input, carrying a style span. A constructor grep does not find a classmethod
constructor.

**The operational form.** For "every X in this codebase", do not grep for X's
name. Enumerate in three steps and say you did: (1) the names imported from the
providing module anywhere in the tree, (2) every `class _(<any of those>)`
defined in the tree, (3) every construction of either set, including
classmethod constructors (`.assemble`, `.from_markup`, `.from_*`). Then attach
the property you care about to each member found, rather than to the two you
started from.

And when the sweep is recorded, record the METHOD that regenerates the list
instead of the counts it produced — a count is the thing that rots, and
"`Static(` ×5" is what made this one look settled.

### REUSABLE — put the oracle at the layer where the defect lives, not one layer upstream of it

Four instruments in this audit could not see what they appeared to measure, and
all four failed the same way: they asserted on a value one layer UPSTREAM of
the layer where the behaviour goes wrong. Collected here because the fix phase
hit three of them in one session and the pattern is now cheap to recognise.

| instrument | asserts on | where the defect lives | so it cannot see |
|---|---|---|---|
| `tests/test_publish_artifact_descriptor.py:68` | an f-string built from the same dict as the code | the SHELL that parses the line | quoting, at all (rule 42) |
| `tests/test_tui_approval.py:291-310` | `Static.content`, the source string | the RENDERER, which interprets markup | markup interpretation (X1/X4) |
| `test_status_bar_reflects_source_failure` | `render_for`, the pure-text seam | `Static.update`'s markup parse | `[fake cursor=0]` being eaten |
| `shlex.split`, considered as X7's oracle | a word-splitter that is not a shell | `/bin/sh`'s metacharacter handling | any payload without whitespace |

The pull is real in each case: `.content` is a public attribute, `render_for`
is documented as the test seam precisely because it needs no mounted App, and
`shlex` is in the standard library and feels authoritative about shell words.
The upstream layer is always the convenient one.

**The test.** Name the component that actually produces the wrong output —
the shell, the renderer, the markup parser — and ask whether your assertion
runs that component. If it does not, the assertion is about the input to the
thing that misbehaves, which is exactly where the bug is invisible.

**What it cost and what it bought.** The `render_for` case is the sharpest: the
seam is CORRECT and unaffected by the defect, so the test is green, honest, and
blind, and a live operator-visible defect (pane health and the `fake` marker
absent from the status bar) survived every run of it. Moving the oracle down
one layer — `render_line(y).text` off the mounted widget, `Strip.text` off the
live `RichLog`, a real `/bin/sh` with a recording `scp` on `PATH` — found all
four, and in the X7 case the recording `scp` also proved the fix, since a
quoted path yields exactly one invocation with one literal argument.

**Keep a KEEP case at the same layer.** An oracle moved down a layer is
easy to satisfy by emptying the sink. Each round of the fix phase therefore
carries one test asserting what must SURVIVE at that same rendered layer —
Markdown styling still renders, plain command output keeps its column
alignment, the echo keeps its `bold cyan` span, a benign approval still names
its tool and tiers. Those passed before the fix as well as after, which is the
point: they are the half of the invariant that stops the other half from being
satisfiable by deletion.

### REUSABLE — a brief that withholds the tests must also forbid findings about test coverage

The FIX-1-2 dispatch asked the reviewer to break two invariants and, correctly,
told it "do not reason from the tests" and gave it a diff scoped to `pare/`.
Both of its two [High] findings were then "there is no regression test for this
invariant" — and both were false. The tests existed, were committed before the
dispatch ran, and were the thing the brief had deliberately kept out of view.

**The mechanism is worth separating from the reviewer's error.** Withholding
the tests is the RIGHT call for an adversarial question: tests share an author
with the code, so a reviewer that reads them inherits the author's
misconceptions and tends to re-file what the tests already assert. But the same
withholding makes any claim about COVERAGE unfalsifiable from where the
reviewer sits. The brief created a question the reviewer could not answer and
did not tell it so, and a model that cannot run `ls` will answer anyway.

It compounded with a partial read. The reviewer opened
`tests/test_publish_artifact_descriptor.py` at `offset=1 limit=100` and
`offset=200 limit=100`; the new test begins near line 600. So "no test exists"
was quantified over two 100-line windows of a 678-line file — rule 50's set
problem and rule 42's hard-half problem at once, with no shell to check itself.

**The rule, in two parts.**

1. When a brief withholds the tests, add the prohibition explicitly: *"You
   cannot see the test suite. Do not report anything about test coverage,
   missing tests, or whether a fix is tested; those are not answerable from
   what you have. If you want to claim a gap in coverage, name the behaviour
   you think is untested and stop."* The last clause keeps the signal and drops
   the verdict.
2. When a reviewer makes any claim of the form "there is no X in this file",
   check how it read the file before adjudicating the claim. A `Read` with an
   `offset`/`limit` in the transcript is a partial census, and the return will
   not say so.

**The corollary for the register.** One of the two findings — "no test imports
`_transcript_safe`" — was LITERALLY TRUE and materially false: the tests drive
that function end to end through the mounted app instead of importing it. Keep
that distinction when adjudicating, because the literal half is sometimes a
real fact about the suite's shape, and only the inference is wrong.

54. **A test whose verdict depends on `PYTHONHASHSEED` is a coin, not a
    test — and the fix is a different SHAPE, not a bigger sample.** An
    ordering assertion fed ONE collection and checked the output order
    caught a `set`-based implementation at five of six hash seeds and let
    it through at the sixth (measured, `PYTHONHASHSEED=4`). Feeding more
    keys only biases the coin further. What makes it deterministic is
    removing the coincidence: feed the SAME key set in two different input
    orders and require the two outputs to DIFFER. An unordered
    implementation has one order per key set, so it fails for every seed.
    Generally: when asserting that output order follows INPUT order, vary
    the input order and hold the content fixed — never the reverse.

55. **Ask a reviewer to break the ORACLE, not to re-derive the defect, and
    hand it the tests to do it.** Rule 53 said to withhold the tests and
    forbid coverage findings; the next dispatch filed one anyway, having
    read both test files by name, so a prohibition is not a control. The
    brief that worked instead SUPPLIED the test diff and asked for three
    specific things: a wrong implementation that still passes, a vacuous
    assertion, and an input the fix mishandles — with coverage claims
    admitted ONLY alongside the concrete breaking input. That framing
    returned the hash-seed dependence of rule 54, which four rounds of
    self-review had missed, and made the two bogus findings cost one
    command each to refute. Supersedes 53's prescription.

56. **A claim about the source that cites a PLAN is not a claim about the
    source.** Two refuted reviewer findings in consecutive dispatches share
    one shape: a confident statement about what the code catches or filters,
    sourced from a design document or a mental model rather than the
    installed library. One cited "plan line 874" for an exception tuple that
    the library contradicts; the other quoted a comment and asserted its
    negation. When adjudicating, read the artefact the claim is ABOUT
    before weighing the argument — it is usually one command, and it ends
    the question without debate.

57. **A one-word fix to a "make this function total" finding is almost
    always incomplete, because the FALLBACK is a path out of the function
    too.** `_signature` caught `(TypeError, ValueError)` around a
    `json.dumps` and fell back to `repr`. Adding `RecursionError` to the
    tuple looked like the whole fix; it moved the raise into the handler,
    because `repr` recurses on a deeply nested structure exactly as
    `json.dumps` does. Caught only by the totality test written in the same
    breath as the fix. Enumerate every exit — the happy path, each handler,
    and the handler's handler — before calling a function total.

58. **For a guard or counter that cannot compute its key, choose the
    failure DIRECTION explicitly and write it in the code.** A unique
    per-call fallback makes the guard silently stop blocking; a constant
    fallback makes it over-block. Over-blocking is visible and recoverable
    (the caller is told why); not counting is silent and unbounded, and is
    the defect O1 itself was. `_signature` now falls back to a constant
    `"<unkeyable>"` with that reasoning in a comment. Generally: a
    safety mechanism that cannot evaluate its input should degrade toward
    acting, not toward abstaining — and the chosen direction belongs beside
    the code, because the next person will otherwise "fix" the collision.

59. **An unreachable finding still deserves a decision, and the decision is
    usually about direction rather than about a fix.** Two reviewer findings
    against `_signature` were both real mechanisms and both unreachable,
    because tool arguments arrive as parsed JSON and the parser hits the
    same limits first. Neither needed fixing on reachability grounds. One
    was fixed anyway (totality), one deliberately NOT (the `default=str`
    collision, because `repr` would trade over-blocking for under-counting
    — the worse direction). What changed is that the function now has a
    stated bias where it had none. Record the reasoning on the row, or the
    next reader fixes the half that was left alone on purpose.

60. **A fix scoped to "the one chokepoint" is scoped to ONE FRONT END. Count
    ENTRY POINTS, not sinks.** X6 was filed, reviewed and fixed as "the TUI
    has exactly ONE chokepoint for everything operator-visible in the chat
    transcript" -- a true sentence, carefully measured, about one of PARE's
    two front ends. `pare-cli` had no chokepoint at all, and raw ESC reached
    the terminal byte-identically through it the whole time. The phrase "one
    chokepoint" is what made the gap invisible: it sounds like completeness,
    and it is a statement about a single entry point. The step-7a reviewer
    (X6-SCOPE) insisted a second surface existed and was RIGHT about the
    class while wrong about the location -- it named a command module when
    the answer was a whole second front end. **When a sanitisation finding is
    closed, enumerate the declared entry points (`[project.scripts]`) and
    show that each one either funnels through the fix or renders nothing
    untrusted.** A front end described in a docstring as "replaced" is still
    live if it is still a console script.

61. **The renderer/formatter hook of a library is usually the consuming
    app's own chokepoint, so check for one before escalating to the
    library.** This gap looked like an `agent_core` change -- the
    unsanitised line is `agent_core/adapters/cli.py:108` -- and it was not:
    `_TurnPrinter.emit` consults the app's `format_message` FIRST and uses
    the default only on `None`. The fix belonged in PARE, in a class PARE
    already owned. Before escalating anything display-shaped across a
    package boundary, read the call site to see whether the library already
    offers the override, and prefer sanitising the library's OUTPUT over
    reimplementing its formatting: reimplementation duplicates wording that
    drifts AND re-opens the hole for any type added upstream.

62. **A test that passes against pre-fix code is not automatically
    worthless, but it owes you a different proof.** Four tests in this round
    passed before the fix. Two guard against the WRONG FIX (the half-fix
    that duplicates every streamed turn; the over-fix that flattens UART
    output), one guards a private cross-package import against a version
    bump. None of them can be verified RED, so each was instead verified by
    MUTATION -- install the plausible wrong fix, confirm the specific test
    kills it. State which tests were red-verified and which were
    mutation-verified; claiming "all tests verified failing first" when four
    could not be is the kind of overstatement that makes the rest of a
    register untrustworthy.

63. **Any test asserting that a filter PRESERVES something must contain, in
    the same input, something the filter must REMOVE.** Otherwise it passes
    against an empty implementation. Measured, not argued: the "legitimate
    newlines and tabs survive" test fed only exempt characters, and a
    renderer doing NO sanitisation at all passed it and three siblings. This
    is the second dispatch running where the defective oracle was the one
    guarding against OVER-fixing -- and that is not a coincidence. Such
    tests are written with safe inputs by their nature, which is precisely
    what blinds them to the fix being absent. Write the both-directions
    assertion as one oracle: the tab survives AND the escape does not.

64. **A relative oracle ("no worse than upstream", "no fewer than before")
    is vacuous whenever the quantity it measures is empty -- which, in a
    codebase that currently passes, is always.** `assert not leaked -
    theirs_leaked` held for free because `leaked` was `set()`. Assert the
    ABSOLUTE property, which is usually the one the finding was about, and
    keep the relative form only as an explicitly labelled drift detector.
    Note the honest qualifier: that test still caught the real defect when
    run pre-fix, so the vacuity was a co-drift hazard rather than a failure
    to catch the bug -- when adjudicating a reviewer's claim, separate "the
    assertion is vacuous" from "the test never worked", because a reviewer
    reasoning from source alone will often merge them.

65. **A sanitiser's SCOPE BOUNDARY is usually the hard part of the finding,
    not the filter.** X3 reads as "widen the regex past `\x9f`", and the
    real work was deciding where to stop. Measured: stripping U+200C/U+200D
    along with the bidi controls splits a family emoji into two glyphs and
    changes the spelling of a Persian word, and PARE renders strings pulled
    out of APKs, so those codepoints are CONTENT. The attack class and the
    content class are adjacent in the code chart and look identical to a
    grep. **Before widening any character filter, construct a legitimate
    input that the wider filter would corrupt, and keep it as a test.** If
    no such input can be constructed, say so -- but construct it first.

66. **Check the ENCODING of a security fix, not just its behaviour.** In a
    Python 3 raw string `\uXXXX` IS processed while `\xXX` is NOT -- they
    are not symmetric. So appending `\u202a-\u202e` to an existing
    `r"[\x00-\x1f]"` writes literal invisible bidi characters into the
    source file, which is the exact hazard the filter exists to remove, and
    leaves a character class no reviewer can read. Build such a class from
    integer codepoints, and keep a test asserting the tree is free of them.
    The general rule: when the thing being filtered can also be written into
    source, the fix can carry the attack. Also -- verify what the edit
    actually wrote. The first trial of this fix reported a clean suite
    against UNMODIFIED code because the substitution never landed; `grep -c`
    on the inserted text caught it, and without that the whole measurement
    would have been reported as evidence.

67. **Write a sanitiser's oracle against the SCREEN, never against the
    attribute a wrong fix would set -- and mutation-test every new test
    against the specific wrong fix that is already documented.** X6
    established that a `rich.markdown.Markdown` must be REBUILT, because it
    renders from `self.parsed` and assigning `.markup` cleans the attribute
    while leaving the screen dirty. One round later, answering a review, I
    wrote a bidi test asserting `chr(0x202E) not in out.markup` -- and the
    `.markup`-assignment mutant PASSED it, in a test whose own docstring
    cited the X6 finding. Rewritten to render through a `Console` and assert
    on the output, with a non-vacuity check that anything rendered at all.
    The general form: when a finding's row already names the plausible wrong
    fix, that wrong fix is the mutant your new test must be run against
    before you call the path covered.

68. **A test that names the directories it checks will be wrong the next
    time a directory is added; derive the set and assert a floor.** The
    bidi source-cleanliness scan said "the whole tree" in its docstring and
    walked `pare/` and `tests/`, missing 18 files in `bench/`, `scripts/`
    and `docs/`. Fixed by walking the root and skipping only
    `.venv/.git/__pycache__/node_modules`. A derived set brings its own
    failure mode -- a glob that silently matches nothing -- so it carries
    `assert len(paths) > 50`. Derive the population, then assert the
    population is non-trivial.

69. **A reviewer that cites a line without naming the file it read is
    reporting from somewhere other than the source.** Three times now from
    the same reviewer: `fix4`'s `\r`-is-unfiltered claim (arithmetic on a
    two-character gap), `q46`'s citation of "plan line 874" for a guard that
    is in the installed library, and `x3`'s "no test exercises
    _PareRenderer.format_message" in a paragraph that admits the test file
    "was not among the files reviewed". Brief against it explicitly: require
    that every quoted line be attributed to a file the reviewer states it
    opened, and treat an unattributed quote as unverified.

