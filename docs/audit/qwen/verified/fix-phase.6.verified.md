# X3 — reviewer adjudication (dispatch `x3`)

Dispatch: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, brief 3335
bytes, return 16817 bytes, 2056s, exit 0.
Target: commit `d8a8825`. Response landed in `df925dd`.

## Outcome

**The fix held on all three claimed constraints.** It confirmed C1
(length-preserving), found no third unsanitised sink for Q-E, and confirmed
the compiled pattern is correct for Q-A. Four findings: **two refuted, one
correct, one correct-in-class-but-wrong-in-claim** — and chasing that last
one found a defect in the test I wrote in response to it, which is the
result of record for this round.

## F1 [Low] — "U+061C's name changed, so the name oracle fails" — **REFUTED
BY MEASUREMENT.**

It claimed that in Unicode 6.3+ U+061C is named "ALPHABETIC SIGN", which
contains none of the five keywords the oracle accepts, so the test "fails on
modern systems despite the code being correct". Measured:

    python 3.12.3, unicodedata 15.0.0
    ud.name(chr(0x061C)) = 'ARABIC LETTER MARK'
    contains a keyword: True

The test passes, on the current Unicode database, which is itself the
refutation. A finding predicting a test failure is checkable in one command.

## F2 [Low] — "the source scan covers only `pare/` and `tests/`" —
**CORRECT AND TAKEN.**

My own docstring said it guarded "the whole tree". It walked two
directories, missing `bench/` (2 files), `scripts/` (4) and `docs/` (12).
This is the stale-claim pattern the project's own rules warn about, written
by me, in the same commit that added the test.

Fixed by DERIVING the file set — walk the root, skip only
`.venv/.git/__pycache__/node_modules` — so a new top-level package is
covered the day it is added rather than the day someone extends a list.
144 files now scanned, repo clean. Plus a floor assertion (`> 50 files`) so
the scan cannot silently stop finding anything, which is the failure mode a
derived file set introduces.

## F3 [it rated Medium] — "no test exercises the `RichMarkdown` rebuild
path" — **CLASS CORRECT, CLAIM WRONG, AND THE RESIDUE WAS REAL.**

Its stated claim — "the test suite only tests `for_display_text` on plain
strings" — is FALSE. `tests/test_tui_transcript_escapes.py` drives the real
widgets and uses `render_lines(Region(...))` as a screen oracle.

But the residue is real and sharper than what it filed: those tests predate
X3 and assert only that **ESC** is stripped. Nothing asserted that a BIDI
control is filtered through the Markdown rebuild or the `Text` arm — and the
`Text` arm is exactly where the length-preservation invariant that forced
the U+FFFD choice has to hold. Three tests added, one per declared type.

### THE PART WORTH KEEPING: my own new test was wrong in the way X6 warned about

The first version of the Markdown test asserted
`chr(0x202E) not in out.markup`. I mutation-tested it against the
precisely-wrong implementation —
`content.markup = for_display_text(content.markup)`, the fix X6 had already
identified as looking right and changing nothing on screen — and **the
mutant PASSED**.

Of course it did. That mutant cleans the very attribute my assertion read,
while leaving `self.parsed`, and therefore the screen, untouched. **An
oracle that reads the attribute a wrong fix updates is not an oracle.** The
X6 row says this in as many words, and I still wrote it, one round later, in
a test whose docstring cites that finding.

Rewritten to render through a `rich.console.Console` and assert on the
output text, with a non-vacuity check that something rendered at all. The
same mutant now fails. Found by mutation-testing my own new test, not by
review.

The `Text` span test earns its place for the same reason: a deleting filter
is killed by it AND by the length-preservation test, and it asserts the real
consequence — every span still covers the same text — rather than a length.

## F4 [it rated Medium] — "no test exercises `_PareRenderer.format_message`"
— **REFUTED, AND IT REFUTED ITSELF.**

The same paragraph that makes the claim admits
`tests/test_cli_renderer_sanitizes.py` "was not among the files reviewed".
That file holds 10 test functions plus parametrised cases doing exactly
this. **Third instance from this reviewer of a confident claim about the
source, sourced from something that is not the source** — after `fix4`'s
`\r` arithmetic and `q46`'s citation of "plan line 874". The pattern is
stable enough to brief against next time: require the quoted line to come
from a file the reviewer names as having read.

## Scoreboard

Four findings: F2 taken as filed, F3 taken with a corrected claim, F1 and F4
refuted by one command each. Three of five questions answered correctly and
usefully (Q-A, Q-B, Q-E); Q-C and Q-D fed F1 and F2.

**Rule 67 is the carry-forward**, and it is about me rather than the
reviewer: when a finding names a sink whose wrong fix is already documented,
write the oracle against the SCREEN, never against the attribute the wrong
fix sets — and mutation-test every new test against that specific documented
wrong fix before claiming coverage. Two rounds running, the defect of record
has been in my tests, and this time it was in a test written to answer a
review.

Suite: 2 failed, 770 passed, 7 skipped — only the two pre-existing
`pare_frida_mcp` import failures.
