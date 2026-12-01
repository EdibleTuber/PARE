# Verified: pare_commands__snapshot_render p5(6) (task 1/1)

Attempt 1 of this dispatch FAILED SILENTLY (exit 0, 299 bytes, no RETURN) — see
`## Notes`. This report is from attempt 2. Synthesis re-adjudicated every claim.

## F1 [Q][Low] `len()` is not display width, so worker-supplied CJK names skew the table

`pare/commands/_snapshot_render.py:20` computes `widths` with `len()`, and :28
(`_clip`) and :32 clip with it too. `len()` counts code points; East Asian Wide
and Fullwidth characters occupy TWO terminal columns. MEASURED: a row named
`微信支付宝应用程序管理器` renders as a line of `len()==15` but **27 display
columns**, against a header line of 16 — the table visibly skews by 11 columns.
Android app labels and process names are routinely CJK, and they arrive from the
worker (frida_views.py:65 `/apps`), so this is reached by ordinary use, not a
crafted input.
SEVERITY IS LOW, NOT the subagent's MEDIUM: synthesis measured that **no data is
lost**. Every character of the value survives (`value in output` is True, no
character dropped), because both `_clip` and the final `line[:max_width]` slice
by code point, so an under-measured column overflows rather than truncating.
The damage is confined to alignment/readability.
CONFIRMED and ruled safe: the shrink loop (:24-26) cannot starve `_clip`. Its
guard `any(w > 6 ...)` stops once no column exceeds 6, so a loop-shrunk column
floors at 6, and `_clip(v, 6)` yields exactly 6 characters. (The subagent
reached the right conclusion by a loose route — it argued the floor was 1; the
actual loop floor is 6, and widths below 6 only occur as NATURAL widths the loop
never touches.)
Leads: brief Q-C.

## Ruled out

p5:3, :4, :5 — module-docstring claims ("Deterministic", "Pure functions",
  columns "clipped to a conservative fixed width... cannot see the user's TTY or
  spawn a pager"): all consistent. Both functions are pure — no I/O, no globals,
  no mutation of their arguments — and the clipping claim is satisfied by
  `_clip` (:11) plus `line[:max_width]` (:32). No TTY or pager call exists.
p5:19 (x3) — the three leads citing the width-computation comment (:19,
  "Natural width per column, then shrink the widest until the line fits") are
  all consistent with :20 and :24-26.

## Notes

carry_context.md lines measured: 627 — CORRECT, matches the file.

p5 verdicts seen: consistent=4 contradicted=0 cannot_tell=2 — MATCHES the raw
pass file exactly (verified: 4 consistent, 2 cannot_tell over 6 leads). Second
dispatch running with no tally discrepancy.

Q-A: answered, and it supplied the increment the brief asked for — see the Q6
  severity escalation below. NOT a new finding.
Q-B: answered and CORRECT — the asymmetry is justified, so no finding.
  Synthesis strengthened the reason: the subagent argued `render_catalog` is
  safe because the capture store has "a known fixed schema", but the real
  guarantee is at the CALL SITE — snapshot.py:35-36 builds the list inline as
  `[{"count": r["rows"], "source": f'...'} for r in store.recent(limit=20)]`,
  so both keys `render_catalog` subscripts are literals in that comprehension
  and its KeyError is UNREACHABLE. (Separately noted, not filed: that same
  comprehension direct-subscripts `r["rows"]`, `r["tool"]`, `r["ref"]` on
  capture-store rows. snapshot.py is CLOSED as of dispatch 41; recorded here so
  step 8 can decide, and Low at most since the store owns that schema.)
Q-C: answered. See F1, severity corrected downward on measurement.

SUBAGENT ERRORS (2):
1. RE-FILED A SETTLED FINDING against an explicit instruction. Its F1 was
   "[Q][Medium] render_table silently drops columns", which IS Q6. The brief
   said, verbatim, "SETTLED BY DISPATCH 43, do NOT re-file" and named Q6 with
   its mechanism. It filed it as its only finding anyway. MITIGATION: it did
   deliver the genuinely new part the brief asked for (that the worker also
   chooses row ORDER, so the row supplier can influence which columns appear),
   which is why Q6's severity moves rather than the finding being discarded.
2. CITATION MISLABELING: its `## Ruled out` lines are numbered p5:1 .. p5:6,
   which are ORDINAL POSITIONS in the jsonl, not the cited source lines. The
   real cited lines are 3, 4, 5, 19, 19, 19. The brief's format spec says
   `p5:<line>`. A reader grepping `p5:19` against its report would find
   nothing. 26th counting/citation issue, and a new sub-class: the lead
   ACCOUNTING was right (6 of 6) while every citation label was wrong.

DISPATCH FAILURE MODE RECORDED (new): attempt 1 exited **0** after reading all
three inputs and returned 299 bytes with no report and no final message. The
opencode log names the cause — `InterruptError: All fibers interrupted without
error`, role=server, ~14.5 min in — i.e. the run's transient server died, not
the model. THE LESSON: an empty or truncated RETURN is a FAILED DISPATCH, never
an empty finding set, and exit 0 does not distinguish them. This is the same
rule run_inventory.py:112 already enforces for the inventory passes
(`finish_reason != "stop"` or empty text raises Incomplete rather than writing
an empty jsonl). Adjudicate on RETURN CONTENT, never on exit status. Attempt 1's
output is kept at scratchpad/d44_return.attempt1-empty.txt.
