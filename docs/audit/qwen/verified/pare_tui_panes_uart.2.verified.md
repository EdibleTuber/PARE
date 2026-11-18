# Verified: pare_tui_panes_uart p4+p5:1-56 (task 2/4)

(Persisted by synthesis after re-adjudication + spot-checks — subagent
write denied, expected. Line refs below are synthesis' corrected version:
the `_log_send_failure_marked` set is at :478, not :477.)

## Ruled out

p4 leads (all 3 — mislabeled `kind: "db"`; all are real external effects
but all are guarded):
- p4:237 — `source.read()` at :237 is guarded by `try/except Exception`
  :236–240 → `_fail(exc)` (base `_fail` → healthy=False + last_error +
  on_error → the :292 marker); failure does not lose work.
- p4:389 — `super().send(data)` at :389 (the UART device write) is
  guarded by `except Exception` at :390–391 capturing into `error` for
  the :395 marker; the unguarded finally-await at :393 on the same
  construct is A2 (already filed).
- p4:467 — `_daemon_session.send(msg)` at :467 (the activity log) is
  guarded by `try/except Exception` at :466–478 → `logger.exception` +
  first-of-streak marker; failure is surfaced, not silent.

p5 leads (56 — all consistent or cannot_tell; zero contradicted):
- p5:1,2 (lines 7, 8) — `dropped` semantics defined in `ConsoleSlice` (pare/tui/sources/base.py); cannot tell from this file alone.
- p5:3,4 (lines 13, 14) — hypothetical pane ignoring honesty fields; the code at :262–288 marks `dropped`, `capture_gaps`, `remaining` (limit_applied proxy), and `alive` → consistent.
- p5:5,6,7 (lines 35, 36, 37) — `MARKER_STYLE` at :39 is applied only when `is_marker=True` (:337–340); `is_marker` is set by `_mark()` (pane logic) at :307, never from parsing bytes → consistent.
- p5:8 (line 73) — device text at :257 goes through `for_display(slice_.data)` (imported from pare.tui.sanitize) → consistent.
- p5:9 (line 74) — `_lines` at :144 stores `(text, is_marker)` pairs → consistent.
- p5:10 (line 79) — `snapshot_lines` at :490 wraps markers as `-- {text} --` → consistent.
- p5:11 (line 80) — security-boundary claim requires external context → cannot_tell_from_this_file.
- p5:12 (line 92) — `can_send = True` at :94; `on_input_submitted` at :192–202 calls `submit` → consistent.
- p5:13 (line 93) — requires checking other panes → cannot_tell_from_this_file.
- p5:14 (line 97) — requires checking workers.yaml → cannot_tell_from_this_file.
- p5:15 (line 126) — requires checking Task 9 callers → cannot_tell_from_this_file.
- p5:16,17 (lines 127, 128) — `_log_activity` at :454–455 returns immediately when `_daemon_session is None` → consistent.
- p5:18 (line 131) — scenario described in comment at :131–138; code handles it via the try/except at :466–478 → consistent.
- p5:19 (line 132) — `DaemonSession._read_loop` dispatch is in another module → cannot_tell_from_this_file.
- p5:20 (line 133) — the app's `_set_pane_daemon_session(None)` call is in another module → cannot_tell_from_this_file.
- p5:21,22 (lines 134, 135) — `_daemon_session.send` at :467 can raise (socket gone); guarded by try/except → consistent.
- p5:23,24 (lines 137, 138) — `_log_send_failure_marked` flag set at :478, reset at :480 (else clause on success); one marker per streak → consistent.
- p5:25,26,27 (lines 141, 142, 143) — `is_marker` drives visual distinction at :337–340; never derived from text → consistent. (Minor imprecision: the claim says "in render()" but the mechanism is in `_append()`, not a `render()` method; substance is correct.)
- p5:28 (line 145) — `alive=False` at :286 sets `_session_dead = True` (:288); no code resets it (only other occurrences: :149 init, :354 read) → consistent.
- p5:29 (line 146) — connect-retry behavior is in the base class → cannot_tell_from_this_file.
- p5:30,31 (lines 147, 148) — `_sync_input_state` at :354 computes `live = session is not None and not self._session_dead`; both conditions disable the input → consistent.
- p5:32,33 (lines 150, 151) — `_accumulate_observed` at :399 is sync (no await); `_flush_observed` at :428 does the async flush → consistent.
- p5:34,35,36,37 (lines 159, 160, 161, 162) — `compose()` at :158–167 creates the RichLog (can_focus=False at :165) and the Input at :167; no whole-line-list render → consistent.
- p5:38 (line 163) — UX reasoning about Tab stops → cannot_tell_from_this_file.
- p5:39 (line 170) — `on_focus` at :189–190 calls `inp.focus()` when the input is enabled → consistent.
- p5:40,41 (lines 171, 172) — `PaneDock` focus-cycle behavior is in another module → cannot_tell_from_this_file.
- p5:42,43 (lines 173, 174) — the guard at :183 (`self.screen.focused is not self`) returns early when focus is already on the pane/input → consistent.
- p5:44 (line 175) — the guard at :189 (`if not inp.disabled:`) skips `inp.focus()` when disabled → consistent.
- p5:45,46 (lines 177, 178) — Textual 8.x MRO dispatch is framework behavior → cannot_tell_from_this_file.
- p5:47 (line 179) — mount/input setup lives in `attach()` at :204 → consistent.
- p5:48,49 (lines 180, 181) — `on_mount` vs `attach()` behavior is a framework detail → cannot_tell_from_this_file.
- p5:50 (line 193) — `on_input_submitted` at :202 calls `await self.submit(line)` → consistent.
- p5:51 (line 194) — the comment at :368 says "Deliberately NOT gated"; `submit` calls `Pane.send` directly → consistent.
- p5:52 (line 195) — at :386, `line.encode("utf-8", errors="replace") + b"\n"` always appends a newline, even for an empty line → consistent.
- p5:53 (line 196) — `compose()` yields exactly one `Input` widget at :167 → consistent.
- p5:54 (line 197) — the guard at :198–199 returns early when `event.input.disabled` → consistent.
- p5:55,56 (lines 205, 206) — `attach()` at :217–220 checks `session is None` and displays the `console_open` marker → consistent.

## Notes

- p4 mislabeled `kind`: all 3 p4 leads carry `kind: "db"` but none is a
  database. The quotes are the real leads: :237 is an MCP hardware read,
  :389 is a device write via `Pane.send` → `source.send`, :467 is a
  daemon-session send. All three are real external effects but all are
  guarded.
- p5 verdicts seen in scope (56 leads): consistent=40, contradicted=0,
  cannot_tell_from_this_file=16.
- Quote/schema mismatches (rejects file): 6 rows in
  `p5_claims__pare_tui_panes_uart.rejects.jsonl` — multi-line docstring
  quotes rejected by the single-line gate at source lines 15, 75, 76,
  136, 214, 318. These are not in the jsonl and do not affect
  verification.
- Minor claim imprecision: p5:25 says "in render()" but uart.py has no
  `render()` method; the visual distinction mechanism is in `_append()`
  at :331–340. The claim's substance (is_marker → visual distinction) is
  correct.
- Synthesis spot-checks (8 lead groups, own ranged reads, all rulings
  hold): p5:1/2 + p5:3/4 (:1–16, :251–289), p5:10 (:482–491), p5:25–27
  (:306–341), p5:28 (:286–289 + `_session_dead` grep :149/:288/:354),
  p5:51/52 (:364–395), p5:55/56 (:204–223), p4:237 (:224–250),
  p5:16/17 + p5:23/24 (:444–481). Also verified before persisting:
  MARKER_STYLE :35–39, can_send :92–94, compose :158–167, on_focus
  :169–190, on_input_submitted :192–202.
