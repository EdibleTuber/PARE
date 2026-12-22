# FIX PHASE round 4 — reviewer adjudication (dispatch `fix4`)

Dispatch: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, brief
11721 bytes, return 29785 bytes, 825s, exit 0.
Brief: `docs/audit/qwen/returns/fix4-brief.md`
Return: `docs/audit/qwen/returns/fix4-return.txt`

Target: commit `b95ddb8`, the two sinks escalated out of round 2 —
`StatusBar` (both axes) and the in-progress reply `Markdown` (byte axis).

## Outcome

**It broke neither invariant.** It constructed no input that reaches either
sink as a live escape or as interpreted text. It filed two findings; **both
are REFUTED**, and they share a single arithmetic error.

It independently CONFIRMED, against the installed library rather than from
my brief, the three measurements the fix rests on: that `markup=False`
closes the StatusBar parse axis, that `for_display_text` closes the byte
axis on both sinks, and that Textual's `Markdown` renders markdown and not
Textual markup, so `markup=False` was correctly NOT applied to sink 2. That
third one is the fix's most load-bearing negative claim and the one I most
wanted a second reading of.

## F1 [it rated HIGH] — "`\r` is not filtered despite the comment claiming
it is" — **REFUTED BY MEASUREMENT.**

Its analysis: "The regex `[\x00-\x08\x0b-\x1f\x7f-\x9f]` has a gap between
`\x08` and `\x0b` that includes `\x09` (`\t`), `\x0a` (`\n`), and `\x0d`
(`\r`)."

The gap between `\x08` and `\x0b` is `\x09` and `\x0a`. That is two
characters. `\x0d` is 13, which is INSIDE `\x0b-\x1f` (11–31), not in the
gap below it. The reviewer placed 0x0d in a range spanning 0x09–0x0a.

MEASURED on the installed code, per character:

    \t     ord=  9  matched=False  ->  '\t'
    \n     ord= 10  matched=False  ->  '\n'
    \x0b   ord= 11  matched=True   ->  U+FFFD
    \f     ord= 12  matched=True   ->  U+FFFD
    \r     ord= 13  matched=True   ->  U+FFFD
    ESC    ord= 27  matched=True   ->  U+FFFD
    DEL    ord=127  matched=True   ->  U+FFFD

and end to end, `for_display_text('daemon:up\rATTACKER OWNS THIS LINE')`
returns `'daemon:up�ATTACKER OWNS THIS LINE'`. The exempt set is
exactly `\t` and `\n`, which is exactly what the comment says. The comment
and the code AGREE; the reviewer quoted the sentence "`\r` is included
deliberately" and then asserted its negation.

Worth noting for its own sake: the reviewer rated this HIGH and built a
full impact paragraph on it ("overwrite the daemon state and channel ID
with attacker-controlled text"). The impact reasoning about what `\r` does
to a terminal is correct. Only the premise that `\r` reaches the terminal
is false. A confident severity and a plausible consequence sat on top of a
two-character range error — which is the shape to expect, not an anomaly.

## F2 [MEDIUM] — "no test covers `\r` injection in either sink" —
**REFUTED ON TWO INDEPENDENT GROUNDS.**

First, it inherits F1's premise.

Second, and independently of F1, its own stated justification is false.
F2 argues: "if someone later removes `\r` from `_UNSAFE` (believing it is
safe), there would be no test to catch the regression." There is:
`tests/test_tui_sanitize.py:5-19` is parametrised over control payloads
including `(b"\r" * 10, ["\r"])` and asserts the byte is absent from
`for_display`'s output. Removing `\r` from `_UNSAFE` fails that test.

The test sits at the FILTER layer rather than at either sink, which is
correct placement: "`\r` is filtered" is a property of `_UNSAFE`, true for
every caller, and pinning it once per sink would be the duplication rule 52
warns against in the other direction. No test was added in response to F2,
because the property it asks for is already pinned where it belongs.

## F2 ALSO BROKE AN EXPLICIT INSTRUCTION, AND THIS IS THE SECOND
CONSECUTIVE ROUND — **so REUSABLE rule 53 is CORRECTED, not confirmed.**

Rule 53 was written after dispatch `fix12`, where the reviewer filed two
`[High]` coverage findings against tests the brief had withheld. The rule
said: a brief withholding the tests must FORBID coverage findings. This
brief did exactly that, in its own Rules section:

    Do NOT report missing or inadequate tests. The tests are deliberately
    withheld from this brief, so you cannot see them, and a coverage claim
    from here would be unfounded. Findings about the PRODUCTION code only.

It filed one anyway, and it did so having located and read both test files
by name and by line number — so this is not a reviewer that could not see
the tests, it is a reviewer that was told not to assess them and did.

**Corrected rule (supersedes 53's prescription, not its diagnosis):** a
prohibition in the brief does not prevent the finding; it only makes it
cheap to dismiss. The reliable move is to make the claim CHECKABLE — either
give the reviewer the tests and ask it to break the ORACLE, or expect
coverage findings and budget one adjudication for them. Do not count a
prohibition as a control.

## Adjudication of the brief's own five pointed questions

All five were answered, and none produced a defect:

1. A character outside `_UNSAFE` that a terminal still acts on — nothing
   offered but `\r`, which is inside it.
2. Whether a markdown construct routes text through a markup parse — it
   read `Markdown`/`MarkdownBlock` and found none. Confirms my measurement.
3. Whether anything re-enables markup or bypasses `render_for` on sink 1 —
   nothing found.
4. Another writer to `#live-reply` — none found.
5. A length/layout attack rather than a byte attack — not pursued. **THIS
   IS THE ONE GAP IN THE REVIEW, and it is mine, not the reviewer's**: I
   asked the question and it simply did not answer it, and I did not notice
   until writing this record.

   My first hypothesis was that a long `last_error` pushes the daemon state
   and channel id off the row. **MEASURED AND WRONG** — they are composed
   FIRST, so they always survive. What is lost is the tail: the pane state.
   Two distinct mechanisms, both measured:

   - an error containing SPACES fills the row and TRUNCATES at the right
     edge. At 80 columns, `last_error="ConnectionError: [Errno 111]
     Connection refused"` paints `...UartPane[FAIL:ConnectionError: [Errno
     111] Connection` and `cursor=0` is cut off. At 120 columns the same
     case fits. So this is reachable with an ORDINARY error, not a crafted
     one — no attacker needed, just an 80-column terminal and a bench Pi
     that is switched off.
   - an error with NO spaces is one unbreakable word, so it WORD-WRAPS to
     row 1 instead, and `StatusBar { height: 1 }` (`app.py:383-386`) paints
     only row 0. Measured with a 4000-character error: row 0 was
     `'daemon:up  channel:chan-1'` and blanks, with the entire pane summary
     gone rather than truncated.

   `for_display_text` is length-preserving and `render_for` does not clip.
   `clip_args` bounds exactly this for the approval modal
   (`sanitize.py:45-58`, `_MAX_ARG`/`_MAX_TOTAL`); `render_for` has no
   equivalent.

   NOT fixed in round 4, and NOT a security escape — it is a
   display-crowding defect of the same family as Q7's column skew, which
   this audit rated Low for the same reason (no data lost at the source,
   damage confined to what is visible). Filed as a new row rather than
   folded in silently, because folding it in would be scope the owner did
   not approve.

   I also first wrote that this "reaches the SAME consequence round 4 just
   fixed". **Overstated, and measured so.** The round-4 defect hid pane
   state in the HEALTHY and FAKE states; this one cannot, because those
   summaries are short (`UartPane[fake cursor=0]`) and were measured
   VISIBLE at both 80 and 120 columns. Only a FAILED pane is affected, and
   even then `FAIL:` itself still shows — what is lost is the cursor and
   the tail of the error text. That is why it is filed Low and not Medium:
   the `fake` marker, which is what made the round-4 defect a safety
   matter, is not reachable by this mechanism at all.
