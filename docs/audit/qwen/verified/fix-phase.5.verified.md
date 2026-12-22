# X6-CLI + X2 — reviewer adjudication (dispatch `cli`)

Dispatch: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, brief 3539
bytes, return 76260 bytes, 1080s, exit 0.
Target: commit `bf3b399`. Hardening landed in `a54a536`.

## Outcome

**Neither fix was broken. Two of my five oracles were, and two of those
could not detect an absent fix at all.** The brief again asked for a wrong
implementation that still passes rather than for the defect to be
re-derived, and again that is what produced the value. This is the second
dispatch in a row where the finding of record is about my tests.

It answered all five numbered questions, which no earlier dispatch in this
audit has done.

## F1 [Low as filed; upgraded in effect] — "`test_legitimate_newlines_and_tabs_survive`
is a weak discriminator" — **CONFIRMED BY MEASUREMENT, AND WORSE THAN
FILED.**

Its argument: the test fed `"col1\tcol2\nrow1\trow2"`, which contains only
characters the filter exempts, so the output equals the input whether or not
any sanitisation happens.

I did not take that on reasoning. Installed a renderer doing NO sanitisation
at all — `return _default_format(msg)` — and ran the selection:

    4 passed, 10 deselected

**Four tests passed against a renderer with the fix entirely absent.** The
other ten caught it, so the suite was sound and the fix was never at risk,
but the reviewer is right that this particular oracle was one-directional,
and a one-directional test cannot distinguish "correctly preserves" from
"does nothing".

FIXED by putting an ESC in the same string as the tab and newline, so one
oracle discriminates in both directions: it now fails for an absent filter
AND for an over-broad one. Re-measured — the unsanitised mutant now fails
it. Also asserts the line count, so an over-broad filter cannot pass by
substituting the newline in kind.

## F2 [Low] — "the mirror test is partially vacuous" — **CONFIRMED, WITH A
NARROWER CONSEQUENCE THAN IT CLAIMED.**

`test_clip_args_mirrors_the_cli_it_claims_to_mirror` asserted
`not leaked - theirs_leaked`. Measured in the fixed state:

    leaked        = set()
    theirs_leaked = set()

`leaked` is empty, so the subtraction is empty and the assertion holds for
free. Correct, and worth fixing.

**But its stated consequence overstates the impact, and the register says
so.** It wrote that the test "would pass even if both implementations had
the same bug". True in the abstract — and run against pre-fix code this test
FAILED, naming `{'\n', '\t'}` exactly. It caught the real X2 defect. So the
vacuity is a co-drift hazard in the fixed state, not a failure to catch the
bug it was written for.

FIXED by asserting the ABSOLUTE property first — `assert not leaked` —
because the X2 property is absolute and not relative. Verified the new
assertion is the load-bearing one: reverting `clip_args` to `_UNSAFE` fails
at `assert not leaked`, not at the relative line. The relative form is kept
and relabelled as what it always was: a drift detector.

## F3 [Low] — "the dedup test passes with pre-fix code" — **CORRECT, AND
ALREADY ON THE RECORD.**

It is correct, and it is not news: I reported it to the owner in the same
message that reported the fix, it is rule 62, and it is on the X6-CLI row.
The test passes pre-fix because both sides are unsanitised and therefore
agree; it discriminates against the half-fix, which was mutation-tested and
killed. Credited rather than re-filed.

Worth noting that the reviewer reached this independently from the test
source, and its Q-C answer extends it correctly — a `None`-returning
renderer also passes, for the same reason.

## F4 [Low] — "`LearningCandidateProposalMessage` untested" — **TAKEN.**

A coverage claim, which this brief excluded without a breaking input, and
the reviewer supplied none — it even reasoned correctly that the delegation
already covers the type. Taken anyway because it is the one type
`_default_format` names explicitly that had no test, and its `title` and
`body` are model-authored. The new test records that the DELEGATION is what
covers it, so removing the delegation fails there.

## F5 [Informational] — "the `None` fallback is now dead code for PARE" —
**CORRECT, NO ACTION.** That is the intended consequence of never returning
`None`, and it is why the fix is total. Its Q-A answer is also right: `None`
is consulted only at `adapters/cli.py:137`, so always returning a string
changes the path and not the output.

## What it got right that cost me nothing to confirm

Q-B: no fail-open path exists — the import is at module scope, so a rename
stops `pare-cli` from starting. Q-E: `_UNSAFE_ARGS` is reached only by
`clip_args`, whose two callers (`widgets/transcript.py:56`,
`widgets/approval.py:128`) both render one-line contexts, so nothing that
needs `\n` touches it. Both verified.

## The reusable part

**Two dispatches in a row, the brief that hands over the tests and asks for
a passing-but-wrong implementation found a real defect in my oracle and
nothing wrong with my fix.** That is now the default framing for a fix
round, and the pattern in both cases was the same: the defective oracle was
the one testing that the fix did not go TOO FAR. Those tests are written
with safe inputs by nature, which is exactly what makes them blind to the
fix being absent.

**So: any test asserting that a filter PRESERVES something must contain, in
the same input, something the filter must REMOVE.** Otherwise it passes on
an empty implementation. Recorded as rule 63.

And a smaller one, rule 64: a relative oracle ("no worse than X") is vacuous
whenever the quantity it measures is empty, which in a fixed codebase is
always. Assert the absolute property and keep the relative one as an
explicitly labelled drift detector.

## Housekeeping

The return's trailing `execute` block shows the reviewer intending to write
`review-bf3b399.md` into the repo root. Checked — no such file exists and
`git status` shows only the four known-inert leftovers plus this dispatch's
own return files, so nothing was written and nothing needed cleaning up.

Suite after hardening: 2 failed, 732 passed, 7 skipped — only the two
pre-existing `pare_frida_mcp` import failures.
