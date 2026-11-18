# Verified: pare_tui_panes_uart p5 (task 4/4)

## Ruled out

p5:114 — `_sync_input_state` receives `session` as parameter; attach at :216 assigns local `session`, not `self.session`. Comment at :347–348 is accurate.
p5:115 — `_sync_input_state` has `try/except NoMatches` at :350–353 around `query_one`. Code matches.
p5:116 — Same guard at :352: unmounted tests have no `#uart-input` child, and the `except NoMatches` returns early.
p5:117 — `submit` at :386 encodes the line and calls `await super().send(data)` at :389. One line, sent on Enter.
p5:118 — Spec S3.3 reference (line-at-a-time editing). Requires external spec docs; cannot tell from this file.
p5:119 — `submit` calls `super().send(data)` at :389 with no approval gate. Verified via base.py:213–218 (Pane.send raises for no-session, else delegates to `source.send`).
p5:120 — Chain confirmed: UartPane.submit → Pane.send (base.py:213–218) → `source.send(self.session, data)`. No approval prompt, no daemon tool-pool call.
p5:121–125 — All reference risk-pool architecture (agent_core/workers/risk_pool.py, workers.yaml, spec S3.2). Requires files outside this dispatch; cannot tell from this file.
p5:126 — `try:` at :388 wraps `await super().send(data)` at :389. Write attempted first in try.
p5:127 — `finally:` at :392 contains `await self._log_activity("sent", data, self.cursor, self.cursor)`. Emitted unconditionally after the try/except.
p5:128–130 — The finally at :392 runs regardless of exceptions from `super().send(data)` at :389. The record (via `_log_activity`) is never suppressed by source.send failures. Claim as written is accurate.
p5:131 — On success, `error` stays `None` and no marker is written. On failure, `if error is not None:` at :394 triggers `self._mark(...)` at :395. Only on failure is anything visible.
p5:132–134 — `submit` reads `self.cursor` at :393 but never writes it. No state is advanced as though the write succeeded. Verified against the full method body :364–395.
p5:135 — `_accumulate_observed` at :422 does `self._observed_buf.extend(slice_.data)`. Folds one poll's bytes into the pending batch.
p5:136 — Method signature at :399 is `def _accumulate_observed(self, slice_: ConsoleSlice) -> None:` — sync, no `await`, no I/O.
p5:137 — `on_slice` at :251 is sync. base.py:163 shows `_succeed` calls `self.on_slice(slice_)` as a plain (non-awaited) call. Verified cross-file.
p5:138 — `advance` at :247–248: `if self._observed_should_flush: await self._flush_observed()`. Flush is gated and happens back in advance.
p5:139 — Two flush triggers: (1) `_observed_should_flush = True` at :417 (empty poll with pending buffer), (2) at :426 (poll count threshold). Both set the flag.
p5:140–142 — At :424 `self._observed_polls_since_flush += 1`, checked at :425 against `self._observed_flush_polls`. This is a latency cap for continuous streams.
p5:143 — At :415–418: when `slice_.data` is empty and `self._observed_buf` has data, `_observed_should_flush` is set. Empty poll with pending batch triggers flush.
p5:144 — Same mechanism at :417: empty poll signals the stream went quiet, closing out a burst.
p5:145 — At :415–418: when `slice_.data` is empty, only the `if self._observed_buf:` branch is taken; the buffer is never extended. Empty poll never starts a batch.
p5:146 — The guard `if self._observed_buf:` at :416 prevents flushing an already-empty buffer.
p5:147 — At :418: `return` after the empty-buffer check. An empty poll on its own produces no observed log.
p5:148 — `_flush_observed` at :439 calls `await self._log_activity("observed", data, start, self._observed_end)`, emitting one PaneActivityMessage.
p5:149 — At :435: `if not self._observed_buf: return`. No-op when nothing is pending.
p5:150–152 — Verified: `_observed_should_flush` is only set at :417 (inside `if self._observed_buf:`) and :426 (after incrementing poll count, which only happens when data exists). Nothing today sets it on empty buffer.
p5:153 — `_log_activity` at :456–465 constructs a `PaneActivityMessage` and sends it at :467.
p5:154–156 — At :454–455: `if self._daemon_session is None: return`. Silent no-op when no session.
p5:157–158 — The early return at :454–455 means the pane still reads and writes locally; it just isn't recorded via the daemon.
p5:159–160 — Timing between daemon crash and `DaemonDisconnected` notification involves cross-file timing (app, session, daemon). Cannot tell from this file.
p5:161 — Comment at :471–472 says `_flush_observed` is called from a Textual timer. Direct caller is `advance` at :248, which is called from base.py's `set_interval` timer. Indirectly true but requires base.py to confirm the timer mechanism.
p5:162 — `on_input_submitted` at :192–202 calls `await self.submit(line)` at :202. Submit is called from user input. Verified.
p5:163–164 — At :475 `logger.exception(...)` plus :476–478 visible marker on first failure of streak. R4's "not silent" is met.
p5:165 — `snapshot_lines` at :482–491 returns `list[str]`. Plain-text seam for tests.
p5:166 — At :490: markers get `f"-- {text} --"` framing. Distinct from device text.
p5:167–169 — At :337–340, `is_marker` drives `MARKER_STYLE` application in `_append`. The real distinctness guarantee is the flag, not the text framing. Verified.

## Notes

- p5 verdict counts: consistent=47, cannot_tell_from_this_file=9, contradicted=0
- No findings to report. All 47 "consistent" claims hold against the code; all 9 "cannot_tell_from_this_file" claims are appropriately scoped to external specs (S3.2, S3.3), external architecture (risk pool, workers.yaml), or cross-file timing that requires base.py / agent_core to verify.
- Quote/schema mismatches: none observed in this range (the 6 rejects at lines 15, 75, 76, 136, 214, 318 were already noted in earlier tasks and fall outside lines 114–169).
- Unverifiable: none — all 9 "cannot_tell" leads are correctly scoped; all 47 "consistent" leads were verified against the cited code.
