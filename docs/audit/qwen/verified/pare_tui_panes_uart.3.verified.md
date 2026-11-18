# Verified: pare_tui_panes_uart p5:57-113 (task 3/4)

(Persisted by synthesis after re-adjudication + spot-checks — subagent
write denied, expected. Lead labels are jsonl line numbers; "(lines ...)"
gives the cited source lines.)

## Ruled out

p5 leads (57 — all consistent or cannot_tell; zero contradicted;
mechanically measured over the input lines: 43 consistent / 14 cannot_tell):

- p5:57,58 (lines 207, 208) — "never retry on a timer" is about UartPane.attach not retrying; session=None at :217 triggers a marker and return, not a retry.
- p5:59 (line 210) — "the one place the session can be set" hinges on the base's attach paths → cannot_tell_from_this_file (synthesis resolved cross-file: TRUE, see Notes).
- p5:60,61 (lines 211, 212) — `_sync_input_state(session)` at :221 confirms the input's enabled state is synced in attach, not on_mount.
- p5:62 (line 213) — `session = await super().attach()` at :216 shows the session passed explicitly; the base assigns self.session only after this returns.
- p5:63 (line 225) — `self.source.read(self.cursor, self.read_limit)` at :237 confirms read_limit is passed.
- p5:64 (line 227) — `async def advance(self)` at :224 confirms the override of Pane.advance().
- p5:65 (line 228) — UartPane.advance() differs from the base only in threading read_limit through to source.read.
- p5:66,67 (lines 229, 230) — base implementation location + its no-limit read are cross-file claims → cannot_tell_from_this_file (synthesis resolved: base.py:129, see Notes).
- p5:68 (line 231) — without the override read_limit would be a dead constructor argument; consistent with the base's no-limit read.
- p5:69,70,71 (lines 232, 233, 234) — `_fail(exc)` at :239 and `_succeed(slice_)` at :241 delegate success/failure bookkeeping to the base methods.
- p5:72 (line 242) — base's `_succeed` calls `on_slice` synchronously (not awaited there) → cross-file claim (synthesis confirmed base.py:157–163, see Notes).
- p5:73,74 (lines 243, 244) — `_accumulate_observed` at :399 is sync (no await), pure bytes bookkeeping, no I/O.
- p5:75,76 (lines 245, 246) — `await self._flush_observed()` at :248 sits in `advance` (already async), not inside `on_slice`.
- p5:77 (line 252) — `text = for_display(slice_.data)` at :257 confirms the device-text append.
- p5:78,79 (lines 253, 254) — on_slice appends text first (:257–260), then honesty markers (:262–288) — order matches the read.
- p5:80-84 (lines 275-279) — the remaining/limit_applied semantics live in the ConsoleSlice docstring (pare/tui/sources/base.py) → cannot_tell_from_this_file (synthesis resolved: TRUE, see Notes).
- p5:85 (line 295) — `self._mark(f"read failed: {exc}")` at :292 confirms the read-failure marker.
- p5:86 (line 296) — `self._mark(f"connect failed: {exc} -- retrying ...")` at :303 confirms the connect failure names the retrying.
- p5:87 (line 297) — the base's connect-retry backoff timer is cross-file → cannot_tell_from_this_file (synthesis resolved: base.py:178–197, see Notes; the "spec I3" reference is external).
- p5:88 (line 298) — the f-string at :303 keeps the raw exception text verbatim.
- p5:89,90 (lines 299, 300) — the mcp client SDK's HTTP 404 → "Session terminated" rendering is a venv claim → cannot_tell_from_this_file (synthesis resolved: TRUE for the installed SDK, see Notes).
- p5:91,92 (lines 301, 302) — the "check the endpoint" text at :303 confirms the operator guidance.
- p5:93 (line 310) — `self._lines.append((text, is_marker))` at :331 confirms the record append.
- p5:94 (line 311) — `log.write(...)` at :338/:340 confirms the visible log write while mounted.
- p5:95-99 (lines 313-317) — `follow = log.is_vertical_scroll_end` at :336 is decided per write at write time; tail-follow behavior matches the claim.
- p5:100-102 (lines 319, 320, 321) — `if is_marker:` at :337 branches to MARKER_STYLE or plain write; is_marker is the sole styling input, never the text.
- p5:103,104 (lines 323, 324) — the guard is the log child's existence: `try: log = self.query_one("#uart-log", RichLog)` at :332–333.
- p5:105,106 (lines 325, 326) — is_mounted-during-on_mount and RichLog write deferral are Textual/RichLog internals → cannot_tell_from_this_file.
- p5:107 (line 327) — the write at :338 happens for any existing child; a mount-time line still reaches the display.
- p5:108 (line 328) — unmounted test panes having no children at all is a test-file claim → cannot_tell_from_this_file.
- p5:109 (line 329) — `except NoMatches:` at :334 returns, keeping only the `_lines` record.
- p5:110 (line 343) — `live = session is not None and not self._session_dead` at :354 confirms the session-state-driven sync.
- p5:111,112 (lines 344, 345) — `inp.disabled = not live` at :355 disables the input when there is no session (or a dead one).
- p5:113 (line 346) — `def _sync_input_state(self, session: str | None)` at :342 confirms the explicit session parameter.

## Notes

- p5 verdicts, mechanically measured over the 57 input lines (jsonl lines
  57–113): consistent=43, contradicted=0, cannot_tell_from_this_file=14
  (the 14: jsonl lines 59, 66, 67, 80, 81, 82, 83, 84, 87, 89, 90, 105,
  106, 108). The subagent's RETURN aggregate (consistent=40 /
  cannot_tell=15) was a miscount — its per-lead rulings cover all 57
  leads; measured counts canonical (standing count rule).
- Cross-file resolutions (synthesis spot-checks, own ranged reads, all
  claims TRUE):
  - p5:59 + the :214 rejects row ("self.session is still the stale value
    in attach") — base.py assigns `self.session` only at :108 (initial
    attach) and :191 (`_retry_attach`), both `self.session = await
    self.attach()`, i.e. only after UartPane.attach returns: "the one
    place the session can be set (mount AND every connect retry go
    through it)" is true.
  - p5:66/67 — base.py:129 `slice_ = await self.source.read(self.cursor)`
    has no limit argument, so without the override `read_limit` would be
    dead; the :229–231 claims are true.
  - p5:72 — base.py:157–163: `_succeed` is a sync `def` whose last
    statement is the plain (not awaited) call `self.on_slice(slice_)`
    (:163).
  - p5:80-84 — the ConsoleSlice docstring (pare/tui/sources/base.py:48–53):
    `remaining` is "bytes still unread past `next_cursor` at the source,
    so a caller can tell a clamped read from a buffer that happened to
    end exactly at `limit_applied`"; `limit_applied` is "the ceiling
    actually used for this read" — the :275–279 claim is true.
  - p5:87 — the base retries attach on its own timer: `_poll_tick`
    (base.py:178–182) → `_retry_attach` (:184–197) → (on except)
    `_fail_attach` → `_backoff` → `_reschedule` (a fresh `set_interval`
    timer, :165–176) — "the base keeps retrying attach() on its own
    backoff timer" is true.
  - p5:89/90 — the installed mcp client SDK:
    .venv/lib/python3.12/site-packages/mcp/client/streamable_http.py:372–374
    `if response.status_code == 404: await
    self._send_session_terminated_error(...)`, which sends
    `ErrorData(code=32600, message="Session terminated")` (:534–540) —
    the :299–300 claim is true for this SDK build (resolves the
    subagent's Unverifiable flag).
- Still cannot_tell after chain-following (left as-is): p5:105/106
  (Textual's `is_mounted` during on_mount + RichLog write deferral —
  framework internals) and p5:108 (the unmounted tests' panes having no
  children — a test-file claim); the in-file substance (the NoMatches
  guard at :332–335) is consistent.
- Rejects file: 6 quote_mismatch rows in
  `p5_claims__pare_tui_panes_uart.rejects.jsonl` (multi-line docstring
  quotes rejected by the single-line gate at source lines 15, 75, 76,
  136, 214, 318) — not in the jsonl, not a verification gap; the :214 row
  is the same claim family as p5:59/p5:62 (resolved TRUE cross-file
  above) and the :318 row as p5:99.
- A2 (:386–395 + :444–481) and the adjudicated p4 guards (:236–240,
  :390–391, :466–478) were NOT re-filed.
- No confirmed findings in this pass.
