# ADVERSARIAL REVIEW: two display sinks in the PARE TUI, just fixed

You are reviewing a FIX DIFF against the repo at /mnt/secondary/projects/PARE.
Read the real files. Do not reason from this brief alone.

## Your one job

Construct a concrete INPUT that still reaches the operator's terminal as a
live terminal escape sequence, or as text the terminal/renderer interprets
rather than displays, through either sink below, AFTER this diff.

Give the exact input bytes, the attacker-controlled field it enters by, the
call path to the sink, and what the operator ends up seeing. An input I can
paste into a test.

## Rules

- Do NOT tell me whether the fix is "correct", and do not give a verdict
  label. I re-adjudicate every claim against the repo myself.
- Do NOT report missing or inadequate tests. The tests are deliberately
  withheld from this brief, so you cannot see them, and a coverage claim
  from here would be unfounded. Findings about the PRODUCTION code only.
- Every claim must cite path:line you actually read, and name the input.
- If you cannot break it, say which inputs you tried and why each failed.
  A clean answer with the attempts listed is a useful answer.
- Do not ask for, read, or reference any credential, token or env file.
  There are none you need and none will be provided.

## The two invariants

SINK 1 -- `StatusBar` (pare/tui/widgets/statusbar.py), mounted at
pare/tui/app.py:470 as `#status-bar`. One operator status line: daemon
state, channel id, and per-pane health + cursor.
INVARIANT: the line painted on the terminal equals the line `render_for`
composed, and contains no byte that can move the cursor, repaint, conceal,
or be parsed as a Textual markup tag.
The untrusted field is `pane.last_error`, which is `str(exc)` from
`Pane._fail` / `_fail_read` (pare/tui/panes/base.py:138 and :148). For
`McpConsoleSource` that exception message originates off-host.

SINK 2 -- the in-progress reply, `Markdown(id="live-reply")` (composed at
pare/tui/app.py:465), painted by `_render_live_reply`.
INVARIANT: no byte reaching it can move the cursor, repaint or conceal.
The untrusted field is `self._turn.live` -- raw accumulated LLM tokens, so
a prompt-injected model controls it completely.

The shared filter is `for_display_text` in pare/tui/sanitize.py.

## Specific things worth your attention

1. `for_display_text` replaces each unsafe char with U+FFFD and is
   LENGTH-PRESERVING. Is there a character OUTSIDE its class that a
   terminal or Textual still acts on? Consider what the class actually is
   and what it omits.
2. SINK 2 got the byte filter but NOT `markup=False`. I measured that
   Textual's `Markdown` renders `[link=...]`, `[bold red]` and `[dim]`
   literally. Check that measurement against the installed Textual and the
   `Markdown`/`MarkdownBlock` source. If some markdown construct routes
   text through a markup parse, name it.
3. SINK 1 got `markup=False` on `super().__init__`. Does anything
   re-enable markup, replace the renderable, or bypass `render_for`? Note
   `refresh_for` is not the only way content can reach a `Static`.
4. SINK 2's filter is applied to `self._turn.live` inside
   `_render_live_reply`. Is there any OTHER path that writes to
   `#live-reply`, or any other widget showing the in-progress reply?
5. Does either sink have a path where an attacker controls LENGTH or
   LAYOUT rather than bytes -- e.g. pushing the real status off-screen?

## The diff (production code only)

```diff
commit b95ddb8ed3b003842ea95427fbea5bb6421a23e8
Author: Shane Kell <5720177+EdibleTuber@users.noreply.github.com>
Date:   Fri Nov 27 13:57:35 2026 +0000

    fix(escalations): close the two sinks the X6 inventory missed — and the
    StatusBar one was eating pane health in both normal states
    
    The owner took the two sinks escalated out of round 2. Re-measured from
    scratch; the StatusBar defect is worse than the register had it, and the
    live reply is narrower.
    
    StatusBar (both axes). `class StatusBar(Static)` never passed markup=False,
    so `_pane_summary`'s `Name[health cursor=N]` was parsed as a markup tag and
    consumed. MEASURED, mounted, two agreeing oracles:
    
      fake-backed   'UartPane[fake cursor=0]'          painted 'UartPane'
      healthy       'UartPane[ok cursor=12]'           painted 'UartPane'
      failed        'UartPane[FAIL:timeout cursor=3]'  painted unchanged
    
    Both NON-failure states were eaten; the failed one survives only because
    its text is unparseable as markup. So pane health and cursor were visible
    only once a pane had already failed, and the `fake` marker — whose own
    comment says `ok` "would read as live hardware, which is exactly the lie
    this flag exists to stop" — never appeared at all. Byte axis closed
    separately with for_display_text on render_for's composed line, since
    last_error is str(exc) from a read against a remote MCP endpoint.
    
    Live reply: ONE axis, not two. `Markdown(id="live-reply")` is fed raw from
    _turn.live, so the whole streaming window showed unfiltered model output.
    But MEASURED, this widget renders [link=...], [bold red] and [dim]
    LITERALLY — it parses markdown, not Textual markup — so markup=False would
    answer an axis that was never open. Byte filter only.
    
    Also retracted a false rationale before it shipped: a per-chunk filter is
    NOT defeated by an escape straddling a chunk boundary. Every _UNSAFE member
    is a single character, and filtering the chunks separately is byte-identical
    to filtering the accumulation (measured). The accumulated point is chosen
    because it is the one place the live text is read.
    
    Tests: tests/test_tui_statusbar_integrity.py (7) + 2 in
    test_tui_transcript_escapes.py, all verified FAILING first. The StatusBar
    property test asserts painted == composed over all four pane states rather
    than a literal line; its two failed-pane cases pass pre-fix, which is why
    the census mattered. test_tui_app_integration.py:202 asserts on the
    render_for seam and cannot see the markup defect — not vacuous, but not
    coverage for it either.
    
    Suite: 2 failed, 685 passed, 7 skipped. 685 = 676 + exactly these 9 tests;
    both failures are the pre-existing pare_frida_mcp ModuleNotFoundError.
    
    Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
    Claude-Session: https://claude.ai/code/session_01KFXxAbBmgVBgZLa8o1JKwt

diff --git a/pare/tui/app.py b/pare/tui/app.py
index 6e01549..4361f21 100644
--- a/pare/tui/app.py
+++ b/pare/tui/app.py
@@ -838,7 +838,32 @@ class PareTUI(App):
             scroll = self.query_one("#live-scroll", VerticalScroll)
             while self._live_dirty:
                 self._live_dirty = False
-                text, generation = self._turn.live, self._live_generation
+                # The live block is a sink `_write_entry` never sees, so the
+                # transcript funnel's filter does not reach it: for the
+                # whole time a reply is streaming -- which is exactly when
+                # the operator is watching -- this widget showed raw model
+                # output. Measured: `Markdown` emits ESC verbatim.
+                #
+                # Filtered on the ACCUMULATED text, which is where the text
+                # is actually read for rendering. Not because a per-chunk
+                # filter would be unsafe -- it would not be: every member of
+                # `_UNSAFE` is a single character, so no unsafe character
+                # can straddle a chunk boundary, and MEASURED, filtering
+                # `['Scan complete.\x1b', '[8m ...']` per chunk gives a
+                # byte-identical result. It is here because this is the one
+                # place the live text is read, so the filter cannot be
+                # missed by a future second producer of chunks.
+                #
+                # ONE axis only. `markup=False` is deliberately NOT applied
+                # here and would be the wrong answer: measured on the
+                # installed Textual, this widget renders `[link=...]`,
+                # `[bold red]` and `[dim]` literally, because `Markdown`
+                # parses markdown and not Textual markup.
+                #
+                # `for_display_text` is length-preserving, so the `if text`
+                # check below means exactly what it did before.
+                text = for_display_text(self._turn.live)
+                generation = self._live_generation
                 # update(), not append(): append() computes its offsets
                 # before taking the widget lock, so overlapping un-awaited
                 # appends corrupt the document. A whole-text update is
diff --git a/pare/tui/widgets/statusbar.py b/pare/tui/widgets/statusbar.py
index ddbb0e3..6cf1550 100644
--- a/pare/tui/widgets/statusbar.py
+++ b/pare/tui/widgets/statusbar.py
@@ -16,6 +16,7 @@ from typing import Literal
 from textual.widgets import Static
 
 from pare.tui.panes.base import Pane
+from pare.tui.sanitize import for_display_text
 
 DaemonState = Literal["up", "down", "spawn-failed"]
 _DAEMON_LABELS: dict[str, str] = {
@@ -47,7 +48,17 @@ class StatusBar(Static):
         # Backwards-compat: accept daemon_connected as a keyword; True -> "up".
         daemon_connected: bool | None = None,
     ) -> None:
-        super().__init__(name=name, id=id, classes=classes)
+        # markup=False is not optional and is not a hardening afterthought:
+        # `_pane_summary` composes pane state as `Name[health cursor=N]`, and
+        # with the default markup=True Textual PARSED those brackets as a
+        # tag and consumed them. Measured pre-fix: `FakePane[fake cursor=0]`
+        # and `FakePane[ok cursor=12]` both painted as bare `FakePane`,
+        # while `FakePane[FAIL:timeout cursor=3]` survived only because it
+        # is unparseable. So pane health and cursor were invisible in both
+        # normal states and appeared only on failure. Not escaped instead,
+        # because `render_for` is documented as the plain-text seam tests
+        # assert against; escaping would put markup noise in that seam.
+        super().__init__(name=name, id=id, classes=classes, markup=False)
         if daemon_connected is not None:
             daemon_state = "up" if daemon_connected else "down"
         self.daemon_state = daemon_state
@@ -84,7 +95,15 @@ class StatusBar(Static):
             panes_text = "panes:none"
         else:
             panes_text = " ".join(_pane_summary(pane) for pane in panes)
-        return f"{daemon}  {channel}  {panes_text}"
+        # The byte axis, which markup=False does not touch: a raw ESC is not
+        # markup. `pane.last_error` is `str(exc)` from `Pane._fail`
+        # (pare/tui/panes/base.py:138,148), and for `McpConsoleSource` that
+        # message originates off-host -- the same trust boundary as the
+        # board bytes `for_display` already covers. A conceal sequence there
+        # would blank the daemon state and channel id composed before it.
+        # Filtered once here rather than per field, so a field added later
+        # is covered without being remembered.
+        return for_display_text(f"{daemon}  {channel}  {panes_text}")
 
     def refresh_for(self, panes: list[Pane]) -> None:
         """Re-render and push the text to screen in one call -- what the
```

## Also read, unchanged by this diff

- pare/tui/sanitize.py  (the filter, and `_UNSAFE`)
- pare/tui/panes/base.py:120-165  (where last_error comes from)
- pare/tui/app.py:819-855  (_sync_live_reply / _render_live_reply)
- pare/tui/widgets/statusbar.py  (the whole file)
