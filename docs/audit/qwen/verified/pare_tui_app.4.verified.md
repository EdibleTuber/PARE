# Verified: pare_tui_app p5:105-154 (task 4/4)

(persisted by synthesis after spot-checks — subagent write denied, expected)

## Ruled out

p5:105 — on_mount returns at once: the spawn lane is a create_task (:516), not an await.
p5:106 — "nothing painted, no key handled, not even quit" is a Textual unready-app claim; cannot_tell.
p5:107 — the run_test() timing measurement is external (test-harness claim).
p5:108 — spawn lane is a background task (asyncio.create_task :516–518).
p5:109 — same as p5:108; on_mount returns at once (:516).
p5:110 — SIGHUP-on-terminal-close/SSH-drop is an OS-level claim; cannot_tell from this file.
p5:111 — the except block logs and continues (logger.exception :569); app stays up.
p5:112 — the spec's "done when" gate is external spec text.
p5:113 — failure caught at :564 → log + transcript, no crash.
p5:114 — same as p5:113; the app never crashes before it can render.
p5:115 — nothing awaits the task: created via create_task :516; only on_unmount cancels+awaits it.
p5:116 — an escaping exception is surfaced: except :601 → logger.exception + transcript write.
p5:117 — Python semantics (CancelledError is a BaseException, not an Exception); cannot_tell from this file.
p5:118 — the code takes the no-spawn lane: _connect(spawned=False, failure_line=...) at :594–597.
p5:119 — same as p5:118; that same _connect still attaches if a daemon is already running.
p5:120 — fut.add_done_callback(self._record_spawn) at :652.
p5:121 — asyncio done-callback scheduling is a language internal; cannot_tell from this file.
p5:122 — run_in_executor at :641 (thread); outcome reported in the transcript :663–672.
p5:123 — the "checking" line (_write_transcript :633–636) is written before run_in_executor :641.
p5:124 — the only awaits of the future are shielded (:655, :711); the future itself is never cancelled.
p5:125 — the attached line is written in _connect's success branch (:579–582), after start() succeeds.
p5:126 — the same _connect path writes it for a non-spawning launch too.
p5:127 — await asyncio.shield(fut) at :711 mirrors the await at :655.
p5:128 — executor-future cancellation semantics are asyncio internals; cannot_tell from this file.
p5:129 — same as p5:128; the shield at :711 is the point, and it is present.
p5:130 — the code calls self._record_spawn(fut) directly at :716 for the late-callback case.
p5:131 — done-callback-vs-set_result ordering is an asyncio internal; cannot_tell from this file.
p5:132 — self._commit(self._turn.flush()) at :733 runs before _write_entry :734.
p5:133 — _sync_live_reply schedules the render task that updates the widget from self._turn.live (:778, :783).
p5:134 — Markdown.append offset/lock internals are Textual internals; cannot_tell from this file.
p5:135 — same as p5:134; the corruption claim is about Textual's append().
p5:136 — the code uses await live.update(text) (:783) — a whole-text update, not append().
p5:137 — coalescing: single _live_render_task under the done() guard (:769–770) + _live_dirty loop (:776–777).
p5:138 — parse_input(self.session, line) at :812 sends the line to the daemon.
p5:139 — the you>-echo _write_transcript :806–808 precedes the send at :812.
p5:140 — the echo is written before the try; the except at :813 does not retract it.
p5:141 — except Exception at :813 → log + "[send failed: ...]" :819–820.
p5:142 — the assertion is at agent_core/client.py:53 (cross-file; synthesis verified it TRUE).
p5:143 — same as p5:142; agent_core/client.py:53's assert matches the comment exactly.
p5:144 — same as p5:141; the handler catches, the app survives.
p5:145 — the UART pane's I3 resilience is a cross-file/spec design claim; cannot_tell.
p5:146 — _on_daemon_message is the single subscribed callback (:507), dispatching by isinstance :827/:830.
p5:147 — end_turn() (transcript.py:105) closes the turn WITHOUT a terminator, committing the streamed text; comment consistent.
p5:148 — end_turn resets the dedup state (self._acc.reset(), transcript.py:109).
p5:149 — a live message clears self._daemon_spawn_failed at :840.
p5:150 — same as p5:149; a spawn failure from launch is stale once a live message arrives.
p5:151 — (index+1) % len(LAYOUT_CLASSES) at :857 steps the 4-state tuple (app.py:59) = 2:1 → 1:1 → 1:2 → dock hidden → 2:1.
p5:152 — save_theme(self.tui_config_path, theme) at :883 persists the operator-picked theme.
p5:153 — self.push_screen(ApprovalModal(message), ...) at :910 mounts the modal.
p5:154 — await self.session.send(response) at :928, in try/except :927–931.

## Notes

- **p5 verdict counts over the 50 in-scope rows (measured mechanically over the input lines): consistent=36, contradicted=0, cannot_tell=14.** The subagent's RETURN/Notes aggregate (40/10) was a miscount; its per-lead labels in the Ruled-out section match the measured 14 cannot_tell rows exactly (106, 107, 110, 112, 117, 121, 128, 129, 131, 134, 135, 142, 143, 145). Measured counts are canonical (standing count rule; fourth instance of the RETURN-aggregate-miscount class: dispatch 3 48/0/20 vs 47/0/21, dispatch 7 17/19 vs 23/13, dispatch 8 39/29 vs 48/20).
- **p5 within-file boundary:** the 14 cannot_tell leads are cross-file or external claims (OS SIGHUP semantics, Textual unready-app/run_test() timing, spec "done when" text, Python CancelledError semantics, asyncio done-callback/shield internals, Textual Markdown.append internals, agent_core DaemonConnection.send assertion, UART-pane I3 spec design) — none is a false contradiction; contradicted=0, so no chain-following was required.
- **Cross-file resolutions (synthesis, own ranged reads):** p5:142/143 — agent_core/client.py:53 is exactly `assert self.writer is not None, "connect() before send()"` — the app.py:815–816 comment is true (resolves the cannot_tell flag). p5:147/148 — end_turn (pare/tui/widgets/transcript.py:105–111, the transcript widget's Turn class, not session.py): "Close the turn without a terminator (the connection dropped): commit the in-progress text and reset the dedup state" — matches app.py:831–832. p5:151 — LAYOUT_CLASSES (app.py:59) = ("", "-layout-even", "-layout-dock-wide", "-layout-dock-hidden") — the 4-state cycle the docstring describes.
- **Subagent reason-text blemishes (rulings held, persisted text corrected above):** p5:106's original reason called the claim "OS-level SIGHUP" (it is the unready-app claim; p5:110 is the SIGHUP one); p5:137's original reason called the done() coalescing guard a "generation guard" (it is the done() guard :769–770; the generation check is :784).
- **p5 rejects file:** docs/audit/qwen/out/p5_claims__pare_tui_app.rejects.jsonl exists (96 quote_mismatch rows, multi-line docstring quotes rejected by the single-line gate). Not a verification gap in the kept leads; its manual review is the separate synthesis class recorded in findings.md "Not yet covered".
- **Synthesis re-adjudication (own ranged reads of :505–933 plus the cross-file reads above): all 50 rulings hold; 0 confirmed findings.**
- **No confirmed findings. All 50 leads ruled out. This completes pare/tui/app.py: 254/254 leads across tasks 1–4 (88 + 48 + 68 + 50), zero findings.**
