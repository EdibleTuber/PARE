# Verified: pare/tui/app.py sub-audit, GROUPS G4 + G5 (signals/session, message/IO)

- Repo: PARE, `main`, HEAD `c11c887`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, exit 0,
  **690 seconds**. Read-receipt `INDEX.md wc -l = 158` — **correct**.
- Leads: **24** (G4 10, G5 14).
- Outcome: **24 of 24 settled. W30 [W][Low] filed, re-framed from a dispatch
  finding that was wrong as filed. The dispatch reported EIGHT findings and
  NONE survives as filed** — two refuted, one re-filed narrower, five recorded
  as coverage gaps under `## Tests`. Its single best contribution was not one
  of its findings.

## The dispatch could not write this time, and that is worth recording

Every `write` attempt failed with `Permission denied: edit` — four paths tried,
including `docs/audit/qwen/returns/`, which earlier dispatches wrote to
successfully. It adapted correctly: it stopped retrying after the fourth
refusal and delivered the whole report inline in its final message, which is
what the RETURN contract asks for anyway. **No information was lost**, but the
`Report written: yes|no` line in future briefs should not be read as a health
check on the dispatch: `no` is now the normal answer.

## The eight findings, adjudicated

**F1 [Medium] "docstring falsely claims `_set_pane_daemon_session` is confined
to this one call site" — REFUTED AS STATED, RE-FILED NARROWER AS W30.**
The sentence is "Reaches `Pane._daemon_session` directly (private to
`UartPane`, Task 9's file) rather than adding a public setter there, since that
file is out of scope for this task; confined to this one call site." Its whole
purpose is to justify reaching into another widget's private attribute, and
"confined to this one call site" bounds the cost of that choice: the private
reach happens once. Measured — `pane._daemon_session = session` is at `:486`
and nowhere else; the eight `_daemon_session` occurrences in the file are
`:434`, `:437`, `:476` (prose), `:474` (def), `:485` (hasattr guard), `:486`
(the write), `:578` and `:835` (calls to the method). The dispatch counted the
method's callers, found two, and declared the sentence false. Under reading (a)
the clause is also a non-sequitur after "out of scope for this task"; under
reading (b) it is coherent and true. **But "call site" IS the wrong noun for an
attribute write, and the misreading is now observed rather than hypothesised**,
which is exactly what makes a true-but-misreadable sentence filable — W30,
Low, documentation-only, with the row stating plainly that the claim is true
and that the design decision is not in question. New rule 48.

**F2 [Low] "SIGHUP handler docstring rationale is inverted" — REFUTED, AND
SELF-REFUTING.** It argued `:526`'s "it is in its own session, so it gets no
hangup" explains why the daemon is safe rather than why the handler exists. Its
own next sentence: "The daemon's session isolation means it won't receive
SIGHUP, but the TUI's death without cleanup would orphan it." That is what the
docstring says. Read whole: SIGHUP's default "kills the process without running
on_unmount -- **orphaning a daemon we spawned** (it is in its own session, so
it gets no hangup)" — the parenthetical explains why the daemon is ORPHANED
rather than dying with us, which is the justification for the handler. The
error is quoting a parenthetical without its main clause. New rule 49.

**F3, F4, F6, F7, F8 — TRUE, and deliberately not filed.** All five are "X has
no dedicated test". `is_sendable`'s is verified: it appears at exactly `:215`
(def) and `:803` (its only call), with zero test references anywhere in the
repo. But none alleges a false statement, and this register records docs-vs-code
drift and code defects. All five are recorded under `## Tests` so a future TUI
test pass has them in one place.

**F5 [Low] "SIGHUP nohup case only commented, not tested" — REFUTED on its own
terms.** It read `tests/test_tui_app_integration.py:923-924` as asserting
coverage. The comment sits on `:925`
`monkeypatch.setattr(signal, "getsignal", lambda sig: signal.SIG_DFL)` and
explains why that patch is needed: without it the test inherits the runner's
SIGHUP disposition, and under `nohup pytest` the app would correctly decline to
install and the test would fail spuriously. It documents a test-isolation
measure and it is accurate. The guard-B branch is in any case covered by
`test_sighup_handler_does_not_clobber_an_existing_one` (`:945`).

## Its best contribution was not a finding

Asked whether `_sync_live_reply`'s "the block is never revealed still holding
the previous, committed reply" holds, it found the mechanism both sides agree
on — `:778` captures `(text, generation)` together, `:784` re-adds
`-streaming` only `if text and generation == self._live_generation`, and
`_commit:753` bumps the generation — and then added the distinction synthesis
had not drawn:

> **What it does NOT prevent:** the widget content itself is still updated with
> the old (now-committed) text in that same iteration. The generation check is
> a visual indicator guard, not a content guard.

**That is correct**, and it raises the question it does not answer: if the
widget can hold stale text, what guarantees the block is hidden while it does?
The answer is in a third file neither the docstring nor the dispatch names.
`pare/tui/widgets/transcript.py:99-102` sets `self.live = ""` as it commits,
and `:116` shows token messages only GROW `live` without committing — so the
two cases are disjoint and `_turn.live` is **always** empty at `_commit:754`.
`:766-767` therefore removes `-streaming` **synchronously** on every commit,
before any in-flight render can resume. The stale content exists only while the
block is hidden, which is precisely the scope of the word "revealed" and no
more. **The docstring is more carefully worded than it first appears, and the
dispatch's caveat is what proves it.**

Lost-render window, asked as the harder follow-up: **absent.** Between `:776`'s
`while self._live_dirty` test and the task's completion, a returning
coroutine's Task is marked done within the same loop step, so `:769`'s
`done()` test cannot observe a still-pending task whose loop has already
exited, and the dirty latch cannot be set with no task to consume it. The
dispatch reached the same verdict by a different and also valid route (the
loop re-reads `self._turn.live` each iteration, so fresh content is always
picked up).

## Measured, not inherited

- **"It is in its own session, so it gets no hangup"** needed a different file,
  and the dispatch found it: `pare/tui/daemon_lifecycle.py:419`
  `"start_new_session": True` in the Popen kwargs (`:415-421`). **Real, so the
  SIGHUP rationale rests on something true.** Synthesis had confirmed the same
  from `:30-31`'s prose; the kwarg itself is the better citation.
- **The three guards in `_install_sighup_handler`**, read whole:
  `:531-532` `hasattr(signal, "SIGHUP")` (platform), `:533-534`
  `threading.current_thread() is not threading.main_thread()` (where it runs),
  `:535-536` `signal.getsignal(...) != signal.SIG_DFL` (what is installed).
  The dispatch's Q4 answer substituted the platform guard for the main-thread
  guard the question named, though its verdict line for `:523-544` lists the
  main-thread guard correctly — a labelling slip, not a reasoning error.
- **The nohup parenthetical is right.** Under `nohup` SIGHUP is `SIG_IGN`, so
  `:535` fires and the handler is declined, and `SIG_IGN` does mean SIGHUP
  cannot kill the process. Guard and stated reason line up.
- `action_show_help:862-863` is `await self._submit_line("/help")` — F1 routes
  through the same path as typed input, as claimed.

## Not claimed

Whether the `-streaming` reveal can flicker stale text in some interleaving
that bypasses `transcript.py:102` — the two message kinds are disjoint by
construction there, so no such interleaving was found, but the argument rests
on that file continuing to commit-then-clear in one step.
