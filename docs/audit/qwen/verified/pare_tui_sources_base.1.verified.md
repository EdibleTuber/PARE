# Verified: pare_tui_sources_base p5(1)+rec(9) = 10 leads (task 1/1)

FIRST DISPATCH WHERE RECOVERED LEADS WERE THE BULK OF THE WORK — 9 of 10, all
from the `quote_mismatch` class that entered no brief before dispatch 49. All
10 leads ruled out; both findings below come from the brief's questions, which
is the dispatch-43 pattern (Q5/Q6 were found the same way) and is why
"10 ruled out + 2 filed" is internally consistent rather than a counting
error. Fourth consecutive dispatch with no counting issue.

THE SUBAGENT'S WORK WAS EXCELLENT AND IS ACCEPTED IN FULL. It performed
five-commit cross-repo git archaeology across two repositories and every
number it reported is exact — re-verified here commit by commit. Synthesis
EXTENDED rather than corrected it: the sweep below found a second instance of
its F1 that lay outside this dispatch's file, in a CLOSED file.

## W8 [W][Low] every cross-repo line citation in `pare/` was exact when written and has since drifted — two instances, one in a closed file

`pare/` contains exactly two citations that point into a sibling worker repo by
line number (swept with `grep -rnoE 'pare-(hardware|frida|mitm|static|worker-kit)[a-z-]*(/[A-Za-z0-9_./-]+)?\.py:[0-9]+(-[0-9]+)?' --include=*.py pare/`).
BOTH were precisely accurate when written, and BOTH have drifted by 4 lines,
because the lines they point at live in a repo PARE does not control and
cannot see.

**Instance 1 — `pare/tui/sources/base.py:12` → `tools.py:194-198`** (the
subagent's F1, verified exact). Written in PARE `4f000f7` (2026-09-18,
confirmed with `git log -S`). At worker `d4aec5d` (2026-09-13) the
`return _ok(session=session, ...)` block began at line **194** — the citation
was exact. It then drifted with each worker change: `2009760` (09-28) → :195,
`a6bbe7e` (09-28) → :197, `f99af82` (10-14) → :198, unchanged at worker HEAD
`34dcda3`. Today the return is at `:198-202` and `:194-198` lands on an
unrelated `limit_applied` comment. The code block the docstring REPRODUCES at
`base.py:14-18` still matches the worker character-for-character, so the
content is right and only the coordinates are wrong.

**Instance 2 — `pare/tui/panes/uart.py:5` → `tools.py:181-186`** — FOUND BY
SYNTHESIS, outside this dispatch's scope, and worse than instance 1. Written
in PARE `b8316b8` (2026-09-19). At worker `d4aec5d` the comment it points at
("`dropped` only ever counts bytes evicted by ring-buffer wraparound...")
began at line **181** — again exact. It drifted :181 → :182 → :184 → :185,
and today occupies `:185-191`. So the cited span `:181-186` now STRADDLES A
BOUNDARY: `:181-184` is an unrelated `console_close`/`_err` comment, and only
`:185-186` is the intended content, truncated mid-sentence. A reader following
the citation lands on the wrong comment first. The comment also GREW from 6
lines to 7, so the span's length is wrong as well as its offset.
**`pare/tui/panes/uart.py` IS A CLOSED FILE** (dispatches 10-13, where A2 was
filed). This is the second time a cross-file sweep has found a live defect in
a file the audit already signed off — the first was W6's second site in
`pare/tui/app.py`.

WHY THIS IS NOT FOLDED INTO W7, which the brief asked to be argued either way.
W7 (dispatch 49, `protocol.py:16-18`) also involves a drifted line citation,
but its PRIMARY defect is a mechanism claim that was wrong when written, and
its citation is INTRA-repo — one commit stream, where a single change can move
both sides together and a reviewer of that change can see both. W8's instances
have no wrong claim at all (both quoted contents remain accurate) and no
commit in either repo can keep them in sync: the worker's own history shows
four separate unrelated changes each silently invalidating a PARE docstring.
Different hazard, different fix, so a separate id — with the relationship to
W7 recorded here.
FIX: drop the line numbers at both sites and keep the reproduced content, which
is self-identifying. Naming the function (`console_read`'s `_ok` return;
`_record_gap`'s comment) is stable where a line number is not. Do NOT renumber
to `:198-202` and `:185-191` — that only resets the clock, and this one has
already run down twice. This is the rotting-literal class the audit files as
D1 and names in its own standing rule.

Leads: none — found via brief question Q-A, extended by a synthesis sweep.

## Q8 [Q][Low] `capture_gaps` is the one untyped field on the boundary, and its real shape is documented in prose at three hops and typed at none

`pare/tui/sources/base.py:62` declares `capture_gaps: list` — a bare `list`,
the only unparameterised annotation among `ConsoleSlice`'s seven fields
(`:58-64`). The elements are in fact a fixed 4-key dict, built at
`pare-hardware-mcp/src/pare_hardware_mcp/session.py:228-229`:
`{"at_cursor": ..., "duration_s": round(duration_s, 3), "reason": ...,
"in_progress": ...}`. The sole consumer reads all four at
`pare/tui/panes/uart.py:268-273`, and THREE OF THEM BY SUBSCRIPT —
`gap['duration_s']`, `gap['at_cursor']`, `gap['reason']` — so a gap missing
any of those raises `KeyError`; only `in_progress` is read defensively with
`.get`.
The contract is honoured everywhere today and written down in PROSE at every
hop, which is the point: `base.py:44-46` describes the elements in English,
`fake_console.py:19-21` spells the four key names in English, the worker's
`session.py:166` comment gives `{at_cursor, duration_s, reason}` in English,
and the worker's own `gaps_overlapping` returns bare `list[dict]`
(`session.py:241`). Nothing types it at any hop.
REACHABILITY is via this file's OWN STATED EXTENSION POINT, which is why it is
filed rather than ruled out: `ConsoleSource` is a `@runtime_checkable
Protocol` whose module docstring says the real source "is built to this
Protocol rather than the other way around" (`:8-9`), so a future source
implementation is an expected event, and its author gets no type-level signal
about what belongs in `capture_gaps`. `@runtime_checkable` checks method
presence only, never element shapes, so the Protocol cannot catch it either.
LOW and LATENT: no failure exists today — worker, fake and tests all agree
(`tests/test_tui_mcp_console.py:320`, `tests/test_tui_fake_console.py:101`
both assert the 4-key shape). Same shape as Q5 (an unenforced annotation at a
boundary), but WITHOUT Q5's measured failure, and that difference is stated
rather than elided. FIX: a `TypedDict` for the gap entry, or at minimum
`list[dict]` matching the worker's own annotation.

Leads: none — found via brief question Q-C.

## Ruled out

All 10 leads. Every claim holds against the actual source chains.

p5:55 (kept) — `alive` docstring accurate; worker sends `alive=sess.alive`.
p5-rec:20-23 — `session`-not-carried justification holds; see Q-B below.
p5-rec:23-25 — `data_b64` → `data: bytes` decode happens in the source, as
  documented (`mcp_console.py:214`).
p5-rec:40-42 — `dropped` description matches the worker's own comment.
p5-rec:44-46 — `capture_gaps` description matches `gaps_overlapping`'s
  semantics; the ANNOTATION is Q8, the description is accurate.
p5-rec:48-50 — `remaining` description accurate and relied on at
  `uart.py:280`.
p5-rec:52-53 — `limit_applied` description accurate; worker passes `capped`.
p5-rec:69-71 — the no-MCP-assumption claim holds; see Q-D below.
p5-rec:74-76 — `attach()` returning `None` for "no live session" is accurate.
p5-rec:80-83 — `read()` raising on source failure, with the pane owning the
  error render and backoff, is accurate.

## Notes

**Q-A — answered, verified exact, and EXTENDED.** The subagent established
both halves correctly: the cited span no longer carries the return, and the
reproduced block still matches character-for-character. Its git archaeology
was re-verified commit by commit here and every line number is right. It filed
F1 and argued for separate filing from W7; synthesis agrees, and the sweep for
the class found the second instance in `pare/tui/panes/uart.py:5`. Filed
together as W8.

**Q-B — field-for-field claim is TRUE as stated; ruled out.** Worker `_ok`
passes 8 kwargs (`session`, `data_b64`, `next_cursor`, `dropped`, `remaining`,
`limit_applied`, `alive`, `capture_gaps`); `ConsoleSlice` declares 7 fields.
The two documented departures are both justified and both hold: `session` is
omitted because the pane already owns it — `self.session: str | None = None`
(`panes/base.py:78`), set from `self.session = await self.attach()` (`:108`),
and supplied to `await self.source.send(self.session, data)` (`:218`) — and
`data_b64` becomes `data: bytes` through a decode the source performs
(`mcp_console.py:214`). The remaining six keep their exact names. The claim
that dropping a field would make Task 9's honesty rendering impossible is
supported: `uart.py:262-289` consumes `dropped`, `capture_gaps`,
`limit_applied` and `remaining`.

**Q-C — answered; filed as Q8.** Element shape followed to
`session.py:228-229` via `gaps_overlapping`. The subagent's "latent —
worker/fake/tests all agree today" is accurate and is preserved in Q8's
severity reasoning. Synthesis added the subscript-vs-`.get` asymmetry at
`uart.py:269-272` and the fact that the shape is typed at no hop, including in
the worker.

**Q-D — both claims hold; ruled out.** `pare/tui/panes/base.py` names no MCP
and no concrete source, and `tests/test_tui_pane_dock.py` exists (17,685
bytes) and exercises the boundary against stub sources constructing
`ConsoleSlice` directly (`:63`, `:95`, `:136`). No contradiction in the closed
file on this axis — the contradiction found in a closed file this dispatch is
W8's second instance, in `panes/uart.py`, and it is reported as such rather
than quietly.

**p5 verdicts seen:** kept consistent=1 contradicted=0 cannot_tell=0.
Recovered: consistent=7, cannot_tell=2 — both resolved TRUE by chain-following
(`p5-rec:74-76`, `p5-rec:80-83`), the known within-file-boundary artifact.
**Quote/schema mismatches:** none.
**carry_context.md:** subagent measured 901; matches synthesis.
