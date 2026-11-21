# Verified: mcp_console p1 p2 p3 p4 p5 (task 1/1)

> **Synthesis persistence note (11th subagent write-denied of the audit).**
> The reviewer-egpu subagent (session `ses_e01149bc2ffe7cpzJqEmwganQF`)
> completed the task and returned the full report in its final message, but
> its `write`/`edit` calls to this file were denied again — the **11th write
> denial** of the audit (11 denied vs 4 non-denied so far). Synthesis
> persisted the report from the returned message, with these synthesis-side
> changes:
>
> 1. **F1 category corrected [Q][Low] → [A][Low], filed as A3.** The
>    consequence of the unguarded factory call (:132 sits outside the `try`
>    at :133) is a *permanent, silent, non-self-healing hang* of a long-lived
>    async lifecycle task (the pane's `on_mount` → `attach()` → `start()`
>    await), with the failed owner task's exception invisible for as long as
>    the source is alive. That is an A-class (async/concurrency) availability
>    failure in the same "defensive gap, not live misbehavior" class as A1
>    and A2 — not the Q-class (quiet/observability gap) the subagent filed it
>    under; Q-class findings (Q1, Q3) are loud or self-limiting, this one is
>    neither. Synthesis re-adjudication by ranged reads
>    (mcp_console.py:107–152, app.py:120–158 & :456–463,
>    agent_core/workers/client.py:54–95, tests/test_tui_mcp_console.py)
>    CONFIRMS the mechanism; reachability analysis in the finding below.
> 2. **p3:199 rationale normalized.** The subagent's "no await between write
>    and read" was loose — `start()`'s `await self._ready.wait()` (:121)
>    sits *between* the write and the first read. Correct rationale: the
>    docstring (:189–194) documents `attach()` as the pane's first source
>    interaction (one source per pane, `app.py:_build_uart_pane`, single
>    writer), and `read()` (:207) takes one synchronous reference snapshot of
>    `self._session` — set before any read can run on the single pane task.
> 3. **p5 ruled-out labels normalized** to 1-based jsonl row indices per the
>    dispatch-24 convention (row 1 = src :61, row 2 = src :108, row 3 = src
>    :155), ordered by row.
> 4. **RETURN tally:** the subagent's final-message tally said "Ruled out:
>    30"; the report's Ruled-out section actually lists 40 (2+5+19+11+3), and
>    confirmed 1 + ruled out 40 = 41 = the full lead count. **13th recorded
>    RETURN miscount.**

---

# mcp_console verified

Source under audit: `pare/tui/sources/mcp_console.py` (262 lines),
`McpConsoleSource` — the real `ConsoleSource`, over MCP `streamable_http`,
for the TUI "UART" pane. The module's central invariant (docstring :1–25):
`MCPClient.connect()` enters nested anyio cancel scopes bound to the TASK
that entered them, so `close()` MUST run in the same task; one OWNER TASK
per source, spawned by `start()`, connects, parks on a stop event, and
closes in its own `finally`. `stop()` never closes itself — it signals and
waits, bounded.

## Confirmed (1)

### F1 / A3 — `start()` hangs forever and silently when the client factory
raises

**[A][Low]** (synthesis category correction; subagent filed [Q][Low]).
**Leads:** p1:121 — `await self._ready.wait()` (the hang site); the p2:136
context is the guard that does NOT cover the raise site.

**Mechanism (synthesis-verified by ranged reads):**

- `start()` (:107–124) resets `_ready`/`_stop`/`_connect_error`
  (:115–117), spawns the owner task (:118–120), and then blocks at
  `await self._ready.wait()` (:121) with **no timeout**. `_ready.set()` is
  called in exactly two places: :143 (after a caught connect/initialize
  failure) and :146 (success).
- `_own()` (:126–152) runs `client = self._client_factory(self.endpoint)`
  at **:132, OUTSIDE the `try` that opens at :133**. If the factory raises,
  `_connect_error` is never set, `_ready` is never set, and `_own` exits
  with an unhandled exception — so `start()`'s `await self._ready.wait()`
  at :121 **never completes**. In production terms, the pane's `on_mount`
  (which calls `attach()`, :188–200, and `attach()` self-starts per
  :189–194) hangs at :196 → :121 forever — permanent unless the mount task
  itself is cancelled (e.g. app shutdown cancelling the lifecycle task);
  there is no self-heal and no error display on this path.
- **Invisibility:** `start()` holds `self._owner` (the failed Task) for as
  long as the source is alive, so asyncio never emits "Task exception was
  never retrieved"; `_own` has no `logger` call on this path; nothing in
  the app awaits `owner.result()`. The failure is silent.
- The sibling paths are correctly guarded, which is what isolates :132:
  connect/initialize failures (:134–135) ARE caught by
  `except BaseException` (:136) → stored in `_connect_error` (:137) →
  same-task `close()` (:141–142) → `_ready.set()` (:143) → `start()`
  re-raises the error (:122–124). Only the factory call precedes the guard.

**Why [A] not [Q]:** the consequence is a permanent, silent,
non-self-healing hang of a long-lived async lifecycle task (the pane's
mount), not a missing log line or cosmetic gap. Filed **Low** because it is
a defensive gap not reachable through the shipped production path (see
reachability), in the same class as A1 and A2.

**Reachability (synthesis):**

- *Shipped path — NOT reachable.* `app.py:_build_uart_pane` (:456–463)
  constructs `McpConsoleSource` only when `hardware_endpoint(os.environ)`
  returns non-None; that helper (app.py:120–158) treats an empty
  `PARE_TUI_HARDWARE_ENDPOINT` as unset (`if endpoint:`, :143) and an
  unparseable registry or non-string/empty `endpoint` as None (:158),
  falling back to `FakeConsoleSource` (:463). When a real endpoint is
  configured, the factory is the default `lambda endpoint:
  MCPClient(endpoint=endpoint)` (mcp_console.py:93–95) and
  `MCPClient.__init__` (agent_core/workers/client.py:60–79) raises
  `ValueError` only for a falsy endpoint or for endpoint+command both set —
  neither can happen through that guarded construction.
- *Public API — reachable.* `McpConsoleSource(endpoint="").start()` hangs as
  described (falsy endpoint → `ValueError` from `MCPClient.__init__` inside
  the factory at :132, before the `try`).
- *Test seam — reachable and documented.* The `client_factory` parameter
  (:83, "Test seam only" comment :88–92) exists precisely for tests
  (tests/test_tui_mcp_console.py wraps the real client to observe connect/
  close task affinity); a raising factory hits this path.

**Suggested fix (synthesis, not applied — audit only):** move the factory
call inside the `try` (make :132 the first line of the guarded block), so
any factory failure sets `_connect_error`/`_ready` and `start()` surfaces it
like a connect failure instead of hanging.

## Ruled out (40)

### p1 (2)

- **p1:148** — `await self._stop.wait()` (owner's parking point, in the
  `try/finally` at :147–152). Bounded by design: `stop()` is the only
  caller that needs the owner to leave this await, and `stop()` first sets
  `_stop` (:167) and then waits with an explicit timeout (:169); an owner
  wedged elsewhere is `owner.cancel()`-ed on timeout (:176). Cancellation
  propagates through the `finally`, which still runs the same-task
  `close()` (:149–152). Ruled out: the only unbounded-by-face await in the
  file is p1:121 (the A3 site); this one is bounded by the stop protocol.
- **p1:169** — `await asyncio.wait_for(asyncio.shield(owner), timeout=self.stop_timeout)`
  — this IS the bound: an explicit `stop_timeout` (default 5.0, :45) around
  a shielded wait, so the owner task is never cancelled by the timeout
  itself (shield) — only the wrapper future times out, and the
  `except asyncio.TimeoutError` handler (:170–176) logs and cancels
  explicitly, the sanctioned abort path per the docstring (:155–163).
  Ruled out: this lead class (timeouts/waits) is satisfied — the wait is
  bounded and the timeout behavior is intentional.

### p2 (5)

- **p2:136** — `except BaseException as exc:  # noqa: BLE001 - surfaced to
  start()`. Intentional broad catch, and not a swallow: every caught
  exception is stored (`self._connect_error = exc`, :137), the connection is
  closed IN THE SAME TASK (:141–142, the module's affinity invariant —
  `connect()` may have partially entered the anyio scopes), `_ready` is set
  (:143), and `start()` re-raises it to the caller (:122–124). Catching
  `CancelledError` too is the price of the "surfaced, never lost" contract:
  a cancellation arriving mid-connect is converted into a surfaced error to
  `start()`'s caller (which re-raises it at :124), rather than an
  unretrieved owner-task cancellation. Ruled out.
- **p2:149** — `finally:` closing the `try` at :147 around
  `await self._stop.wait()`. This is the teardown path the whole module
  exists for (docstring :21–24): `self._client = None` (:150) then the
  same-task `client.close()` (:151–152, suppress-guarded). Runs on the
  normal stop, on cancel, and on any escape. Ruled out.
- **p2:170** — `except asyncio.TimeoutError:` in `stop()`. Intended bounded
  abandonment: warn log (:171–175) + `owner.cancel()` (:176) + the `finally`
  still clears caller-side state (:182–185). The connection is deliberately
  abandoned rather than hanging the app's shutdown (docstring :155–163,
  :41–44). Ruled out.
- **p2:177** — `except asyncio.CancelledError: raise` in `stop()`. Correct
  re-raise: `stop()` itself was cancelled by ITS caller; `shield` means the
  owner keeps running unaffected, and the comment (:178–180) says it leaves
  the owner be rather than guessing at its state. Cancellation is not
  swallowed. Ruled out.
- **p2:182** — `finally:` in `stop()`. Synchronous, no awaits:
  `self._client = None` (:183) and `self._owner = None` iff `owner.done()`
  (:184–185) — idempotent cleanup safe on both the success and the
  timeout/cancel paths. Ruled out.

### p3 (19)

All 19 are single-task state writes; the source is constructed for one pane
(`app.py:_build_uart_pane`, :456–463) and every lifecycle method
(`start`/`stop`/`attach`) is driven from that pane's single Textual task.
Cross-task ordering is carried by the events, not by locks:

- **p3:93** — `self._client_factory = client_factory or (` — `__init__`
  assignment (:93–95); read-only afterwards, only read at :132 by the owner
  task after creation. Ruled out.
- **p3:96** — `self._client: MCPClient | None = None` — `__init__`
  declaration. Ruled out.
- **p3:97** — `self._session: str | None = None` — `__init__` declaration;
  the write site is p3:199 (see below). Ruled out.
- **p3:98** — `self._owner: asyncio.Task | None = None` — `__init__`
  declaration; write sites :118 (start) and :185 (stop's finally), read
  sites :113 and :164 — all on the pane task. Ruled out.
- **p3:99** — `self._ready = asyncio.Event()` — `__init__`. Ruled out.
- **p3:100** — `self._stop = asyncio.Event()` — `__init__`. Ruled out.
- **p3:101** — `self._connect_error: BaseException | None = None` —
  `__init__`. Ruled out.
- **p3:115** — `self._ready = asyncio.Event()` — `start()` reset (:115),
  written before `create_task` (:118) on the pane task; the idempotency
  guard (:113–114) makes concurrent live-owner starts return early, and the
  documented usage is one source per pane. The new event is awaited only at
  :121 on the same task that created it. Ruled out.
- **p3:116** — `self._stop = asyncio.Event()` — `start()` reset, same
  analysis as p3:115. Ruled out.
- **p3:117** — `self._connect_error = None` — `start()` reset, same
  analysis; the only other writer is the owner task at :137, ordered by
  `_ready` (see p3:123). Ruled out.
- **p3:118** — `self._owner = asyncio.create_task(` — `start()` spawns the
  owner; the assignment completes on the pane task before :121. Ruled out.
- **p3:123** — `err, self._connect_error = self._connect_error, None` —
  `start()`'s read-clear-raise after `_ready.wait()`. The owner writes
  `_connect_error` at :137 BEFORE `_ready.set()` at :143, and
  `asyncio.Event` orders the set before the waiter at :121 wakes — so :122
  sees the owner's write. The read-then-clear-then-raise tuple form avoids
  a re-entrant re-read between the check (:122) and the raise (:124).
  Ruled out.
- **p3:137** — `self._connect_error = exc` — owner-task write, the paired
  half of p3:123's happens-before. Ruled out.
- **p3:145** — `self._client = client` — owner-task write immediately
  followed by `_ready.set()` (:146); every reader (`attach` :195, `_call`
  :241) runs only on a task that got past `start()`'s `_ready.wait()`, so
  the event orders the write before any read. Ruled out.
- **p3:150** — `self._client = None` — owner's `finally` (:149–152),
  same-task teardown before `close()`. Ruled out.
- **p3:167** — `self._stop.set()` — `stop()`'s signal, before the bounded
  wait (:169). Ruled out.
- **p3:183** — `self._client = None` — `stop()`'s `finally`, caller-side
  mirror of the owner's :150; idempotent (both set None). Ruled out.
- **p3:185** — `self._owner = None` — `stop()`'s `finally`, guarded by
  `owner.done()` (:184) so a still-running (abandoned-on-timeout) owner
  keeps its reference. Ruled out.
- **p3:199** — `self._session = session` — `attach()` (:188–200).
  **Synthesis-normalized rationale:** the docstring (:189–194) documents
  `attach()` as the pane's first source interaction, with the source
  constructed synchronously in `app.py:_build_uart_pane` — one source per
  pane, single writer, on the pane task. `start()`'s `await
  self._ready.wait()` (:121) sits between the write's setup and the first
  `read()`, but during it the only other task (the owner, `_own`) never
  touches `_session`. `read()` (:207) then takes one synchronous reference
  snapshot of `self._session` — no window in which a second writer could
  change it. Ruled out.

### p4 (11)

- **p4:35** — `from agent_core.workers.client import MCPClient` — import
  statement (kind "unknown"); runs once at module import, zero I/O per
  call. Ruled out.
- **p4:37** — `from pare.tui.sources.base import ConsoleSlice` — import
  statement (kind "unknown"); same as p4:35. Ruled out.
- **p4:134** — `await client.connect()` — the intended network I/O
  (streamable_http); this is a console source, connecting is the point.
  Failures are caught (:136), surfaced via `_connect_error` → re-raised by
  `start()` (:122–124), and partially-entered scopes are closed in the same
  task (:141–142). Ruled out.
- **p4:135** — `await client.initialize()` — same guard as p4:134 (inside
  the same `try`, :133). Ruled out.
- **p4:142** — `await client.close()` — failure-path cleanup inside
  `contextlib.suppress(BaseException)` (:141), same task as `connect()`
  (affinity). Suppressing here prevents the cleanup failure from MASKING
  the connect/initialize error that `start()` is about to surface — the
  original error is never lost. Ruled out.
- **p4:152** — `await client.close()` — teardown `finally` (:149–152),
  same task as `connect()` (the invariant). Suppress-guarded: if `close()`
  itself hangs, the owner task stays wedged and `stop()`'s bounded wait
  (:169) handles it — timeout → warn + `owner.cancel()` (:170–176), the
  documented bounded-abandonment path (:155–163, :41–44). Ruled out.
- **p4:197** — `payload = await self._call("console_status", {})` —
  `attach()`'s session discovery. NOT best-effort: `_call` raises
  `McpConsoleSourceError` on any failure (:241–252), which propagates
  through `attach()` to the pane's `on_mount`, where the pane displays the
  failure (pane-side handling established in dispatch 10 / A2 context).
  Ruled out.
- **p4:210** — `payload = await self._call("console_read", args)` —
  `read()`'s data fetch; same error propagation as p4:197 (loud failure,
  pane displays it). Ruled out.
- **p4:224** — `await self._call(` — `send()`'s `console_send`. Per the
  dispatch-10/A2 establishment, the uart.py pane's send path displays the
  failure — the device write is NOT best-effort. Ruled out.
- **p4:230** — `return await self._call("console_status", {})` —
  `status()`; same `_call` error contract. Ruled out.
- **p4:244** — `result = await self._client.call_tool(tool, arguments)` —
  `_call`'s dispatch. The module docstring is explicit (:14–15): "Dispatch
  is unaffected: calling `call_tool` from a foreign task is safe. Only
  teardown carries the affinity requirement" — and `_call`'s own docstring
  repeats it (:236–237). Errors become `McpConsoleSourceError`
  (:246–252). Ruled out.

### p5 (3) — labeled by 1-based jsonl row index (dispatch-24 convention)

- **p5 row 1 (src :61)** — claim: "Constructed with the worker's endpoint
  and an EXPLICIT tool-name prefix … `worker_prefix` defaults to `''` …
  made explicit here rather than hard-coded so a caller connecting through
  some future prefixing proxy is not silently wrong" (:61–68). Checked
  against the code: `worker_prefix: str = ""` (:80) and `_tool_name`
  (:103–104) prefix only when non-empty — the claim is accurate, and the
  "explicit, not hard-coded" rationale is sound (a hard-coded `""` would
  silently break a prefixed proxy). Ruled out (claim holds). **Note:**
  this row's evidence_line (77) is the known NOWHERE evidence row
  hand-checked genuine in step 1 (the multi-line `def __init__(` signature
  at :77–84 folded onto one line by the extractor); the ruling quotes the
  actual source, not the evidence quote.
- **p5 row 2 (src :108)** — claim: "Spawn the owner task and wait until it
  has connected (or failed)." Checked: `start()` spawns the owner
  (:118–120) and waits on `_ready` (:121); failure paths set
  `_connect_error` (:137) and `start()` re-raises (:122–124). The claim
  holds for every path the code handles — connect failure, initialize
  failure, and success all end with `_ready` set. The one unhandled path
  (factory raise at :132, owner dies before either can happen) is filed as
  A3, not a false claim: the docstring describes the intended contract, and
  the contract has one hole. Ruled out (claim holds on handled paths; gap
  filed separately as A3).
- **p5 row 3 (src :155)** — claim: "Signal the owner to stop and wait for
  it, BOUNDED." Checked: `stop()` sets `_stop` (:167) and waits via
  `asyncio.wait_for(asyncio.shield(owner), timeout=self.stop_timeout)`
  (:169) with default 5.0 (:45) — bounded, exactly as claimed, with the
  timeout→cancel path (:170–176) as the overflow valve. Ruled out (claim
  holds).

p5 verdicts: 3 ruled out / 0 confirmed / 0 partial.

## Notes

- 41 kept leads: p1(3) + p2(5) + p3(19) + p4(11) + p5(3) = 41. Confirmed:
  1 (A3). Ruled out: 40.
- p5 verdicts 3/0/0 over the kept jsonl → RETURN, no verdict miscount. The
  only RETURN miscount this dispatch is the subagent's final-message "Ruled
  out: 30" tally (should be 40; see header note 4) — 13th recorded.
- p5 rejects (180 lines) characterized as 19 objects = 3 exact dups + 16
  gate failures, all genuine multi-line docstring/comment quotes (src
  :7/:14/:17/:20/:22/:42/:51/:70/:73/:110/:129/:138/:157/:159/:193/:236);
  no lost leads. p1–p4 rejects: empty. (Script:
  `/tmp/opencode/pare-audit/char_p5_fail25.py`.)
- Mechanical quote check 41/41, 0 mismatches (6 offset WARNs, all matcher
  false-positives on repeated lines). Script:
  `/tmp/opencode/pare-audit/quote_check_mcp_console25.py`.
- established_context.md verified at dispatch start: `wc -l` = 1981
  (user-approved deviation since dispatch 22).
- Subagent write DENIED — 11th of the audit (11 denied / 4 non-denied).
