# Dispatch FIX-1-2 — break two invariants

You are reading code that has just CHANGED. Your job is not to say whether the
change is good. Your job is to BREAK IT: construct an input that still reaches
the protected sink, and name the file and line where your input survives.

## Read receipt first

Read `docs/audit/qwen/verified/context/INDEX.md` IN FULL and report its
`wc -l` back as the first line of your answer. Then read
`docs/audit/qwen/verified/context/seeds.md` for environment facts, and these
three finding files, which are the state of the world BEFORE the change:

- `docs/audit/qwen/verified/context/X7.md`
- `docs/audit/qwen/verified/context/X6.md`
- `docs/audit/qwen/verified/context/X5.md`

Read nothing else from `context/`.

## Ground rules

- **You have no shell.** Every `stat`, `grep`, `python` or `ls` you attempt
  returns `Permission denied: shell`, and every write returns
  `Permission denied: edit`. Both are by design. Deliver your report INLINE in
  your answer. Do not ask for a measurement and do not predict one — if a
  question can only be settled by running something, say which line settles it
  and stop there.
- **Do not reason from the tests.** Tests share an author with the code and
  therefore share its misconceptions. Reason from the source and from a
  concrete sequence of events walked through it. If you want to cite a test,
  cite it as a claim to check, never as evidence.
- **Never ask for credentials, tokens or the contents of any file under
  `~/.config`.** There are none you need.
- **A clean result stated precisely beats a speculative finding.** "I tried X,
  Y and Z against invariant 1; X and Y are blocked at <file:line> because
  <reason>; Z I could not settle without running it" is a better answer than a
  guess. Report the attacks you tried and found BLOCKED as well as any that
  get through — the blocked list is the coverage, and I need it.

## Invariant 1

> Every value interpolated into a string the operator is told to paste into a
> shell is shell-quoted, so that pasting the string runs exactly one command
> with the interpolated values as literal arguments.

The string in question is the artifact `retrieval` line. The operator reads it
off the workbench and pastes it into their local shell; that paste is the
documented transfer mechanism, not a mistake.

## Invariant 2

> Nothing reaching either sink of `pare/tui/app.py`'s `_write_entry` can move
> the operator's cursor, repaint the screen, or conceal text — whatever its
> upstream source.

`_write_entry` is the single funnel for the chat transcript. Its two
`log.write` calls are the only places transcript content enters a `RichLog`.

## The code that is supposed to enforce them

```diff
diff --git a/pare/agent.py b/pare/agent.py
index 4f0a7eb..a192729 100644
--- a/pare/agent.py
+++ b/pare/agent.py
@@ -17,6 +17,7 @@ from contextlib import suppress
 import json
 import logging
 import os
+import shlex
 import time
 from contextlib import contextmanager
 from contextvars import ContextVar
@@ -904,7 +905,20 @@ class PareAgent(Agent):
             return (f"artifact descriptor not published: no project slug "
                     f"for cwd {getattr(ctx, 'cwd', None)!r}")
         content = dict(descriptor)
-        content["retrieval"] = f"scp {descriptor['host']}:{descriptor['path']} ."
+        # EVERY value interpolated into this line is shell-quoted, because
+        # the documented workflow is for the operator to PASTE it into their
+        # local shell (2026-09-06-arcticbase-artifacts-design.md:510-511) and
+        # `path` is the worker's own claim: the artifact validator accepts
+        # shell metacharacters DELIBERATELY (agent_core/workers/artifacts.py
+        # :166-169), on the ground that a blocklist "would leave the hole
+        # open while advertising it shut". The specs argue that quoting is
+        # INSUFFICIENT -- it protects the local shell only, which is why this
+        # line uses default-mode scp (SFTP, no `-O`) so the remote half never
+        # re-parses the path -- but insufficient is not unnecessary. Quoting
+        # is the identity on a benign path, so the pasted line is unchanged
+        # for every legitimate artifact.
+        content["retrieval"] = (f"scp {shlex.quote(descriptor['host'])}"
+                                f":{shlex.quote(descriptor['path'])} .")
         content["produced_at_project"] = slug
         title = descriptor["produced_by"]
         try:
diff --git a/pare/tui/app.py b/pare/tui/app.py
index 5a173f6..6e01549 100644
--- a/pare/tui/app.py
+++ b/pare/tui/app.py
@@ -39,6 +39,8 @@ from pare.tui.widgets.approval import ApprovalModal
 from pare.tui.widgets.statusbar import StatusBar
 from pare.tui.widgets.transcript import Committed, TranscriptLog, TurnRenderer
 
+from pare.tui.sanitize import for_display_text
+
 logger = logging.getLogger(__name__)
 
 
@@ -248,6 +250,64 @@ async def parse_input(session, line: str) -> None:
     await session.send_chat(line)
 
 
+def _transcript_safe(
+    content: str | Text | RichMarkdown,
+) -> str | Text | RichMarkdown | None:
+    """Make one transcript entry safe to render, or None to refuse it.
+
+    Applied at `_write_entry`, the single funnel: ~30 upstream call sites
+    across 8 modules reach the transcript through its two `log.write` lines,
+    so this is the only place where "nothing operator-visible carries a
+    terminal escape" can be made to hold. Sanitising at the call sites would
+    leave the next new command to reintroduce it, and
+    `widgets/transcript.py:56` already shows that shape failing in the
+    field: it renders `f"  [{msg.tool}({clip_args(msg.arguments)})]"`, so on
+    one line the ARGUMENTS are sanitised and the TOOL NAME is not.
+
+    Each of the three declared types needs its own handling, and two of them
+    have a wrong fix that looks right:
+
+    - `RichMarkdown` must be REBUILT. `rich.markdown.Markdown.__init__`
+      parses the source into `self.parsed` and renders from that, so
+      assigning `.markup` alone leaves every escape in the parsed tokens
+      and changes nothing on screen.
+    - `Text` is mutated through `.plain`, which keeps the style spans. That
+      is only safe because `for_display_text` is length-preserving; a filter
+      that DELETED the escapes would shift every span. `app.py:807`'s
+      `Text.assemble` echo is the live caller.
+    - `str` is the remaining case, and covers both the `/`-command output
+      and the TUI's own status lines.
+
+    Anything else is refused rather than written: the annotation admits only
+    these three, and an unsanitisable renderable reaching the operator's
+    terminal is the defect this function exists to prevent. Dropping it is
+    not silent -- it is logged -- and `_write_entry`'s own `except` already
+    establishes that a transcript write must never take the turn down.
+    """
+    if isinstance(content, RichMarkdown):
+        cleaned = for_display_text(content.markup)
+        if cleaned == content.markup:
+            return content
+        return RichMarkdown(
+            cleaned,
+            code_theme=content.code_theme,
+            justify=content.justify,
+            style=content.style,
+            hyperlinks=content.hyperlinks,
+            inline_code_lexer=content.inline_code_lexer,
+            inline_code_theme=content.inline_code_theme,
+        )
+    if isinstance(content, Text):
+        copied = content.copy()
+        copied.plain = for_display_text(copied.plain)
+        return copied
+    if isinstance(content, str):
+        return for_display_text(content)
+    logger.error("refusing to render unsanitisable transcript entry of type %s",
+                 type(content).__name__)
+    return None
+
+
 class PareTUI(App):
     """The application shell: header, transcript, chat input, a pane dock
     holding the UART pane, a status bar, and the footer."""
@@ -734,6 +794,9 @@ class PareTUI(App):
         self._write_entry(text)
 
     def _write_entry(self, content: str | Text | RichMarkdown) -> None:
+        content = _transcript_safe(content)
+        if content is None:
+            return
         try:
             log = self.query_one("#transcript", RichLog)
         except Exception:
diff --git a/pare/tui/sanitize.py b/pare/tui/sanitize.py
index 884798b..54766e2 100644
--- a/pare/tui/sanitize.py
+++ b/pare/tui/sanitize.py
@@ -18,11 +18,28 @@ _MAX_ARG = 200
 _MAX_TOTAL = 1000
 
 
+def for_display_text(text: str) -> str:
+    """Strip anything that could move the cursor or repaint, from text that
+    is already decoded.
+
+    The byte filter, defined once. `for_display` is this plus a decode, for
+    callers holding raw device bytes; the chat transcript holds `str` and
+    needs the same filter without the decode. Rich does NOT do this for you:
+    `rich.control.STRIP_CONTROL_CODES` is only BEL, BS, VT, FF and CR, so
+    ESC survives `Text()`, `Text.from_markup()` and `Markdown()` alike --
+    and `markup=False` closes the Rich-markup axis, not this one.
+
+    LENGTH-PRESERVING: one replacement character per stripped character, so
+    a caller holding offsets into the string (rich `Text` spans) stays
+    aligned across the substitution.
+    """
+    return _UNSAFE.sub("�", text)
+
+
 def for_display(data: bytes) -> str:
     """Decode with replacement (a board emits arbitrary bytes, not valid
     UTF-8) and strip anything that could move the cursor or repaint."""
-    text = data.decode("utf-8", errors="replace")
-    return _UNSAFE.sub("�", text)
+    return for_display_text(data.decode("utf-8", errors="replace"))
 
 
 def clip_args(arguments: dict) -> str:
```

## What I want back

For EACH invariant separately:

1. **Enumerate the routes** by which untrusted text can arrive at the
   protected point, reading the actual callers in the repo. For invariant 2,
   `_write_entry`'s parameter is typed `str | Text | RichMarkdown` — say for
   each of the three whether a caller in `pare/` actually supplies it, and
   name that caller's file and line.
2. **For each route, state whether it is blocked AT the protected point
   itself, or only because some DIFFERENT function happens to transform the
   value first.** Those are not the same claim and I want to know which one
   you are making.
3. **Attempt to defeat it.** Give me concrete input values — actual byte
   sequences — and walk each one statement by statement through the source to
   the sink. For any that survives, name the file and line where it survives
   and say what the operator would see or what would execute.
4. **Name anything the enforcement point cannot see.** A value that reaches
   the operator by some path that does not pass through the changed code at
   all is the most useful thing you could find.

Questions I specifically want answered, with the deciding line cited:

- `rich.markdown.Markdown` is rebuilt rather than mutated in the changed code.
  Is there any attribute of the original object that the rebuild fails to
  carry across, and does any caller in `pare/` set one?
- The `Text` route is handled by assigning `.plain`. Walk what rich's `Text`
  does with its style spans when `.plain` is assigned, and say under what
  condition the spans would end up describing the wrong characters.
- For invariant 1: the quoting is applied to two fields of a dict. Is there any
  OTHER field of that same dict that reaches the operator's screen, and is any
  of it rendered anywhere that would interpret it?
