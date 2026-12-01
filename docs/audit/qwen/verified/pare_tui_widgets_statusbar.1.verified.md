# Verified: pare_tui_widgets_statusbar p3(4)+p5(12)+rec(3)+hand(1) (task 1/1)

(p1/p2/p4 for this file are `{"none": true}` (15 bytes each) — zero leads.
 MEASURED pre-dispatch: the file contains ZERO `await`, ZERO `async def` and
 ZERO `try:`, which is WHY those three passes are empty — so no p3 lead here
 can be a lost-update-across-an-await. Synthesis-persisted after
 re-adjudication: the subagent's write tool was DENIED — 26th denied write.
 20 leads = 16 kept (p3(4)+p5(12)) + 3 RECOVERED via
 docs/audit/qwen/reflow.py + 1 HAND-TRANSCRIBED.
 THE RECOVERY IS THE POINT OF THIS DISPATCH. Two of the three recovered leads
 (p5-rec:100 and the duplicate at :97) were invisible to the previous
 reassembler: a malformed object at rejects-stream position :92 — the model
 quoted a docstring line INCLUDING its closing triple quote, producing an
 unterminated JSON string — poisoned the buffer, and everything after it was
 swallowed into an 859-character "unreassembled tail". reflow.reassemble() now
 takes objects off the buffer with raw_decode and resyncs past a poisoned
 prefix (fixed 2026-11-24, commit 3c2a76e), which turns 13 reassembled objects
 into 15 and isolates the one genuinely malformed object. That object is
 p5-hand:92, hand-transcribed into the brief with its span verified (the quote
 is line 92 verbatim); it is a real, consistent claim that no tool can parse.
 COUNTS CLEAN: "Ruled out: 20" matches the body (4+12+3+1) and the p5 raw
 tally consistent=12 contradicted=0 cannot_tell=0 is EXACT against the kept
 jsonl. established_context.md wc -l 3759 confirmed in the RETURN.
 Pre-dispatch mechanical checks: quote check 16/16 kept leads, 0 mismatches;
 p5 evidence 12/12 of the 12 cited. Citation base 050751e→3c2a76e, tree
 code-identical. No subagent ruling was flipped; every cross-file cite it used
 was re-verified by synthesis (see Notes). No W findings.)

## Ruled out

p3:53 — `self.daemon_state = daemon_state` in `__init__`; the object is not reachable by any reader until `__init__` returns, and there are no awaits in the file.
p3:54 — `self.channel_id = channel_id` in `__init__`; same reason. (The two together cannot be observed half-applied: no await separates them and no other path reads the instance during construction.)
p3:67 — `self._daemon_state = value` in the `daemon_state` property setter, AFTER validation: the setter raises `ValueError` for a value outside `_DAEMON_LABELS` (:61-66) and only then writes (:67). A rejected value leaves the previous state intact, so there is no half-applied write.
p3:76 — `self.daemon_state = "up" if value else "down"` in the `daemon_connected` setter: delegates to the validated setter above, so it inherits the same atomicity. No awaits anywhere in the file.
p5:1 — consistent, TRUE: the one-line summary is the single f-string returned at :87.
p5:2 — consistent, TRUE: that f-string carries daemon state, channel id and the per-pane summaries (:86-87).
p5:4 — consistent, TRUE, and verified against the TEST rather than the docstring: `StatusBar().render_for([pane])` is called on a bare, unmounted instance at tests/test_tui_app_integration.py:79 and :83.
p5:6 — consistent, TRUE: `render_for` (:79-87) reads only `self.daemon_state`, `self.channel_id` and its `panes` argument — no App, no mount required.
p5:29 — consistent, TRUE: one status line from ambient state, :87.
p5:32 — consistent, TRUE: the write paths for connection state are the constructor (:53-54) and the two setters (:67, :76); nothing else writes them.
p5:33 — consistent, TRUE: per-pane health and cursor come from the `panes` argument via `_pane_summary` (:86), which reads `pane.healthy` / `pane.last_error` / `pane.cursor`.
p5:47 — consistent, TRUE: the bool→label mapping at :51-52 / :76.
p5:71 — consistent, TRUE: `daemon_connected` returns `self.daemon_state == "up"` (:72) — if and only if, as claimed.
p5:79 — consistent, TRUE: no widget lookup or DOM access in :81-86; the docstring's own assertion was NOT taken as its own evidence — the body was read.
p5:90 — consistent, TRUE: `refresh_for` re-renders and pushes in one statement, `self.update(self.render_for(panes))` (:93).
p5:97 — consistent, TRUE: `health = "fake"` for a fake-backed pane (:101-102).
p5-rec:10 — cannot_tell RESOLVED, TRUE: the claim is about the TESTS ("assert the difference", never an exact string), and the tests bear it out — `assert failed != healthy` (test_tui_app_integration.py:85), `assert up_text != down_text` / `!= failed_text` / `down_text != failed_text` (:99-101), `assert fake_text != live_text` (:281). Not one exact-string assertion on the rendered line. (Recovered lead.)
p5-rec:36 — consistent, TRUE: `Pane` owns `cursor` / `healthy` / `last_error` (pare/tui/panes/base.py:79-81) and `_pane_summary` (:96-105) only reads them, so this widget duplicates no pane state. (Recovered lead.)
p5-rec:100 — consistent, TRUE: a fake-backed pane renders "fake" (:101-102) and its failures are not surfaced in the status line, which is what the comment claims. (Recovered lead — one of the two that the reassembler bug had swallowed.)
p5-hand:92 — consistent, TRUE: `render_for` (:79-87) performs no writes and no side effects — it reads self attributes and the argument and returns a string; `refresh_for` (:89-93) is the side-effecting wrapper, exactly as the docstring splits them. (Hand-transcribed lead; its rejects JSON is unparseable.)

## Notes

- THE DIFFERENCE-ONLY TEST STYLE IS DELIBERATE AND CORRECT, not a weakness.
  The tests assert `failed != healthy` rather than an exact rendered string
  (test_tui_app_integration.py:85, :99-101, :281), per the plan's "assert the
  difference" rule quoted in the module docstring (:9-10). Recorded explicitly
  so a later reader does not file "the status-line tests do not pin the output"
  as a gap: an assertion on a relationship survives a legitimate label change,
  while one on a magic string breaks on it.
- RETURN FIELD SLIP (no ruling affected): "Quote/schema mismatches: none (no
  rejects file exists for this target)" — the parenthetical is false.
  docs/audit/qwen/out/p5_claims__pare_tui_widgets_statusbar.rejects.jsonl does
  exist; it is where this dispatch's three recovered leads and the
  hand-transcribed one came from, as the brief stated. The field's answer
  ("none") is right; the explanation is not.
- The subagent's header notation `p3(4)+p5(12)+rec(3)` = 19 and it noted
  itself that the hand-transcribed lead is the 20th, outside that notation.
  This report's header counts all four groups.
- Synthesis re-verified every cross-file cite rather than inheriting it:
  tests/test_tui_app_integration.py:79/:83/:85/:99-101/:281,
  pare/tui/panes/base.py:79-81, and the validate-then-write order in the
  statusbar setter (:61-67). All check out.
- p5 raw tally over the kept jsonl: consistent=12, contradicted=0,
  cannot_tell=0. Recovered: consistent=3 (p5-rec:10 was cannot_tell in the
  inventory and resolved to consistent against the tests). Hand-transcribed:
  consistent=1.
