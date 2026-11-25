# Verified: pare_tui_sanitize p5(10) (task 1/1)

(Synthesis-persisted after re-adjudication — write DENIED, 28th denied write.
 10 kept p5 leads, all ruled out, PLUS THREE CONFIRMED SECURITY FINDINGS from
 the brief's three directed questions. p1/p2/p3/p4 are all `{"none": true}`
 and synthesis HAND-VERIFIED that this is correct and not the dispatch-41
 under-detection class: zero awaits, zero try/except, zero `self.` writes,
 zero I/O, and the only imports are `annotations` and `re`. The two grep hits
 that looked like a try and an I/O call are comment false positives — "except"
 at :12 and "overwrites" at :13.
 THE SUBAGENT INDEPENDENTLY FOUND F1 AND F3 and reached the markup=False
 asymmetry on its own; synthesis RAISED F1's severity, CORRECTED F3's
 illustration, and ADDED F2, which the subagent did not answer.
 carry_context.md measured 425 lines in the RETURN — the bounded carry worked
 for a second dispatch. Pre-dispatch mechanical checks: quote 10/10, evidence
 0 mismatches. Citation base bcb7151.)

## F1 [X][High] An attacker-controlled tool argument can CONCEAL itself in the approval modal, via Rich markup the sanitiser does not escape

`clip_args` (pare/tui/sanitize.py:28-41) strips control characters —
`s = _UNSAFE.sub(" ", str(value))` (:34) — but does not escape `[` or `]`. The
approval modal renders its output at pare/tui/widgets/approval.py:99 as
`yield Static(clip_args(request.arguments), id="approval-args")`, and
`textual.widgets.Static` defaults to `markup=True` (verified against the
installed Textual 8.2.8 `Static.__init__` signature). So the argument string
is handed to Rich as MARKUP.

MEASURED, not inferred:
`clip_args({"cmd": "[conceal]rm -rf /[/conceal] ls"})` returns
`'cmd=[conceal]rm -rf /[/conceal] ls'`, which Rich renders to the ANSI
sequence `cmd=\x1b[8mrm -rf /\x1b[0m ls` — SGR 8 is the terminal's own
conceal attribute, so `rm -rf /` is INVISIBLE and the operator reads
`cmd= ls`. `[black on black]` works too but depends on the theme; SGR 8 does
not. `[link=http://evil]click[/link]` likewise renders a live hyperlink in the
modal.

WHY THIS IS THE SEVERE ONE: the approval modal is the surface an operator
reads to decide whether to approve a high/critical tool call, and the
arguments Static is the only place the call's actual parameters appear. An
attacker who controls an argument value controls how that value is DISPLAYED,
including hiding part of it. The gate's purpose — informed operator consent —
is defeated for that call while the gate itself still functions. approval.py's
own comment (:95-98) states the arguments "carry attacker-influenced bytes",
so the threat model is the project's own; the defence is simply incomplete.

NOTE THE SHAPE OF THE BYPASS, because it is the instructive part: the module
docstring promises that untrusted text may not "carry terminal escapes into
the renderer" (:5-6), and `_UNSAFE` does strip ESC from the INPUT. The
sequence is not smuggled through — it is MANUFACTURED DOWNSTREAM, by a markup
tag that makes the renderer emit it. A sanitiser that filters bytes cannot
defend a sink that interprets its output as a language.

THE PROJECT ALREADY KNOWS THE DEFENCE AND APPLIED IT TO THE LESS SENSITIVE
SURFACE. `markup=False` occurs EXACTLY ONCE in the whole `pare/` tree —
pare/tui/app.py:403, `TranscriptLog(id="transcript", wrap=True,
markup=False)` — which is why the second `clip_args` consumer
(pare/tui/widgets/transcript.py:56) is NOT exposed. The approval modal's three
`Static(...)` calls (:87, :91, :99) all take the default.

NO TEST COVERS IT, and the nearest test is vacuous for this purpose:
tests/test_tui_approval.py:291-310 uses
`dangerous_arguments = {"payload": "abc\x1b[31mRED\x1b[0mdef\x07"}` and
asserts `"\x1b" not in rendered` and `rendered == clip_args(dangerous_arguments)`.
Once `_UNSAFE` strips ESC and BEL the remainder is `abc[31mRED[0mdef`, and
`[31m`/`[0m` are not valid Rich style tags, so markup injection is never
exercised; the equality assertion is true by construction and proves only that
the modal delegates to `clip_args`. (The subagent found this independently and
stated it more precisely than the brief did.)

Fix shape, for the operator to choose: escape markup inside `clip_args` (one
place, protects every consumer, and matches the function's stated job of
returning text "safe to put on screen"), or pass `markup=False` at
approval.py:99 (matches app.py:403's existing practice). The first is
preferable because `clip_args` promises safety to callers who cannot know the
sink interprets markup.
Leads: none — brief directed question Q-B; no p5 or p4 lead points at it.

## F2 [X][Low] A newline in an argument value forges a second line in the modal, imitating the tier line

`_UNSAFE` (:15) deliberately preserves `\n` and `\t`, and `clip_args` reuses it
(:34), so a newline inside an argument VALUE survives into the modal. MEASURED:
`clip_args({"cmd": "ls", "note": "ok\ndeclared=low  effective=low"})` renders
as two lines — `cmd=ls, note=ok` then `declared=low  effective=low` — and the
forged second line imitates the modal's own tier line at approval.py:91-94
(`f"declared={request.declared_tier}  effective={request.effective_tier}"`),
i.e. precisely the chrome that tells the operator how dangerous the call is.

LOW, deliberately, and the reasoning matters: the REAL tier Static is rendered
at :91, ABOVE the arguments Static at :99, and is not attacker-controlled. So
the forgery ADDS a contradictory line rather than replacing the true one, and
a careful operator sees both. It cannot be combined with F1 to hide the real
line, because that line is a separate widget outside the attacker's string.
The `\n`/`\t` exemption is well justified at :12-14 for `for_display` (board
output genuinely contains newlines); the finding is that `clip_args` INHERITS
an exemption that only `for_display` needs. The CLI function this file says it
mirrors strips `\n` (agent_core/adapters/cli.py:31, `[\x00-\x1f\x7f]`), so the
stricter choice was available and is what the mirror-claim implies.
Leads: none — brief directed question Q-A, WHICH THE SUBAGENT DID NOT ANSWER
(see Notes); adjudicated by synthesis.

## F3 [X][Low] Unicode bidi overrides survive both sanitisers

`_UNSAFE` (:15) tops out at `\x9f`, so U+202A-U+202E and U+2066-U+2069 pass
through both `clip_args` (:34) and `for_display` (:25). MEASURED:
`clip_args({"path": "/tmp/‮gnp.exe"})` retains the override. This is the
Trojan-Source display-reordering class (CVE-2021-42574).

SYNTHESIS CORRECTION TO THE SUBAGENT'S ILLUSTRATION, which was garbled: it
wrote that the value "would visually render as `gnp.exe/tmp/`" and that the
operator "could approve a tool call to write to /tmp/evil.exe because the path
appears to end in .exe/tmp/" — that is not what RLO does and the stated
consequence is incoherent. U+202E reverses the run that FOLLOWS it, so
`/tmp/` + RLO + `gnp.exe` DISPLAYS as `/tmp/exe.png`: an `.exe` that reads as
a `.png`. The class and the severity were right; the mechanism as described
was not. LOW: the real bytes sent to the tool are correct, only the display
misleads, and it requires the operator not to notice.
Leads: none — brief directed question Q-C.

## Ruled out

p5:1 — :1 docstring matches the decode+strip pipeline at :24-25.
p5:2 — board bytes are the stated input (:3-4, :22-23).
p5:3 — "output must not contain terminal escape sequences" (:5): TRUE OF THIS MODULE'S OUTPUT — ESC (\x1b) is inside `\x0b-\x1f` (:15) and is stripped. Deliberately NOT flipped, and the distinction is recorded: the returned STRING carries no escape; F1 is that a downstream renderer manufactures one from markup the string still carries. The claim's letter holds, its intent does not, and F1 is where that gap is filed.
p5:4 — the ranges at :15 were checked character by character: `\x00-\x08` and `\x0b-\x1f` cover all C0 except \t (\x09) and \n (\x0a); `\x7f-\x9f` covers DEL and all C1. Comment at :12 is exact.
p5:5 — \r (\x0d) falls in `\x0b-\x1f`; the :12-14 rationale (a CR run repaints a line in place) is sound.
p5:6 — `data.decode("utf-8", errors="replace")` (:24).
p5:7 — `_UNSAFE.sub("�", text)` (:25) removes the cursor-moving and repainting controls.
p5:8 — `clip_args` sanitises at :34 before any clipping.
p5:9 — per-argument clip at :35-36 (`_MAX_ARG` 200) then total clip at :39-40 (`_MAX_TOTAL` 1000); order is as claimed.
p5:10 — RESOLVED consistent (inventory said cannot_tell): the structure DOES mirror agent_core/adapters/cli.py:35-45 — same loop, same `key=value` form, same `", ".join`, same 200 per-arg clip with the `...(+N chars)` suffix, same 1000 total clip with `...(truncated)`. The CHARACTER CLASS differs deliberately in BOTH directions: PARE keeps \n/\t and adds C1 (`\x80-\x9f`), the CLI strips all C0 and omits C1. So PARE is STRICTER than the CLI on C1 — which matters, since C1 contains CSI at \x9b — and LOOSER on \n/\t, which is F2.

## Notes

- **A BRIEF QUESTION WENT UNANSWERED.** The brief posed three directed
  questions; the subagent answered Q-B and Q-C and never addressed Q-A, the
  newline vector, in its report, its Notes or its RETURN. Synthesis
  adjudicated it (F2). Recurrence of the dispatch-37 class (a brief's
  lifecycle question left unanswered); the per-dispatch lesson is that
  numbered questions in a brief need a numbered answer block in the RETURN.
- **24th RETURN COUNTING ISSUE, and the dispatch-39 sub-class recurring
  THROUGH AN EXPLICIT INSTRUCTION.** The RETURN reports `p5 verdicts seen:
  consistent=10 contradicted=0 cannot_tell=0`. The RAW tally over the kept
  jsonl, measured pre-dispatch and STATED IN THE BRIEF, is consistent=9,
  cannot_tell=1. Those are its post-adjudication counts, not what the pass
  emitted — exactly what the brief told it not to report there. Mitigating,
  and the reason this is an issue and not a flip: it DID disclose the change
  in its Notes ("lead 10 was originally cannot_tell; changed to consistent"),
  so nothing was concealed and no ruling is wrong. The field is still wrong.
- Severity changes by synthesis: F1 raised Medium -> HIGH on the strength of
  the SGR-8 concealment measurement, which the subagent did not test (it had
  only the hyperlink and colour vectors, for which Medium was a fair read).
  This is the first upward severity correction of the audit.
- The subagent reached the `markup=False` asymmetry at app.py:403 by itself
  and correctly scoped F1 to the approval modal, excluding transcript.py. That
  scoping was its own work, and it is right.
- CONSEQUENCE FOR A CLOSED FILE, recorded for step 8: transcript.py was closed
  at dispatch 27 and is NOT implicated, because of app.py:403. But the reason
  is a keyword argument in a DIFFERENT file, which no per-file dispatch of
  either file would surface on its own. Sinks that interpret their input as a
  language are a cross-file property; step 8 should sweep for `Static(` and
  `RichLog(` without `markup=False` rather than trusting per-file closure.
