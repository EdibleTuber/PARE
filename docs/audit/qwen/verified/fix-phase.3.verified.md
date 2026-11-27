# Medium round 2 (Q4, Q6) — reviewer adjudication (dispatch `q46`)

Dispatch: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, brief
12283 bytes, return 17696 bytes, 870s, exit 0.
Target: commit `d8fdb23`.

## The brief was shaped differently, and it worked

This was the first brief written to the CORRECTED rule 53. Instead of
withholding the tests and forbidding coverage findings — which the `fix4`
dispatch ignored — it HANDED OVER the test diff and asked the reviewer to
attack the ORACLES: write a wrong implementation that still passes, find a
vacuous assertion, or name an input the fix mishandles. Coverage claims were
admitted only when accompanied by the concrete breaking input.

**That change produced the best finding any dispatch in this audit has
returned.** Two of five findings are real, one of them a genuine defect in
MY test that no amount of me re-reading it would have surfaced, because the
defect was a dependence on `PYTHONHASHSEED`. Recorded as the method result:
asking a reviewer to break the oracle is worth more than asking it to
re-derive the defect.

## F5 [it rated Low] — "a `set`-based column collection would pass all Q6
tests by coincidence" — **CONFIRMED, and it was the most valuable finding.**

My `test_the_column_order_follows_first_appearance` fed ONE row set and
asserted the columns came out in first-appearance order. A wrong
implementation, `cols = list({key for row in rows for key in row})`, has
one iteration order per key set — arbitrary, but fixed for a given hash
seed — and for some seeds that order happens to equal first-appearance
order.

MEASURED by installing the mutant and running the file across six seeds:

    PYTHONHASHSEED=0  1 failed, 6 passed   (caught)
    PYTHONHASHSEED=1  1 failed, 6 passed   (caught)
    PYTHONHASHSEED=2  1 failed, 6 passed   (caught)
    PYTHONHASHSEED=3  1 failed, 6 passed   (caught)
    PYTHONHASHSEED=4  7 passed             <-- MUTANT SURVIVED
    PYTHONHASHSEED=5  1 failed, 6 passed   (caught)

A test that catches the wrong implementation five times in six is not a
test, it is a coin. The reviewer reasoned this out from the test source
without running it, and it was right.

**FIXED, and the fix is a shape rather than a bigger sample.** Feeding more
keys would only have made the coin more biased. The replacement feeds the
SAME KEY SET in two different first-appearance orders and requires the two
headers to differ. A set's iteration order depends only on the keys, so any
set-based implementation renders both inputs identically and fails the
inequality — with no probability in it. MEASURED: the new oracle kills the
mutant at 10 of 10 seeds, including seed 4, and passes against the real
implementation at every seed.

## F3 [Low] — "`row["body"]` as `bytes` renders as a Python repr" —
**CONFIRMED by measurement, and FIXED.**

Written to the real store and read back: the body round-trips AS BYTES, and
`render_table` stringifies each cell with `str()`, so `/snapshot` showed

    t [df265b8f40a26d35] · 1 rows | value | --- | b'ERROR: device not found'

the repr, prefix and quotes included, instead of the text.

Fixed inside `_render` rather than filed, because it falls inside the
invariant Q4's fix declared — "renders ANY stored body AND SHOWS its
content" — and a repr does not show it. Decoded with `errors="replace"`,
for the same reason `for_display` does: a capture body is arbitrary bytes.
Two tests, the second one covering invalid UTF-8 so the decode cannot be
tightened to `strict` and still pass.

NOT reachable through the production write path: `layer.py` sets
`body=stringify_result(result)`, which returns `str`. So this is renderer
robustness, not a live defect — stated so the fix is not read as closing a
live hole.

## F1 [it rated MEDIUM] — "`json.loads` can raise `OverflowError`" —
**REFUTED BY MEASUREMENT.**

Its named input was "a JSON number with 300+ digits, e.g. `1` followed by
300 zeros". Measured, all four variants:

    json.loads('1' + '0'*300)  -> int, no raise  (Python ints are unbounded)
    json.loads('1e400')        -> float inf, no raise
    json.loads('-1e400')       -> float -inf, no raise
    json.loads('1e99999')      -> float inf, no raise

CPython's JSON parser does not raise `OverflowError` for numeric literals;
huge integers become arbitrary-precision ints and huge floats become
infinities. The finding named a concrete input, which is what the brief
asked for, and the input simply does not reproduce.

## F2 [Low] — "the comment claims the exception tuple mirrors layer.py but
it doesn't" — **REFUTED, and the way it is wrong is instructive.**

It asserted that "layer.py's guard (plan line 874) catches only
`(ValueError, TypeError)`" and that my comment's claim of "including its
exception tuple" is therefore inaccurate.

Read from the installed library, `agent_core/capture/layer.py` catches
`except (ValueError, TypeError, RecursionError):` — all three. The comment
is accurate.

Note the citation it gave: **"plan line 874"**. It checked a plan document
instead of the code it was told to read. That is the same failure as `fix4`'s
`\r` finding in a different costume — a confident claim about the source,
sourced from something that is not the source. Worth keeping in view, since
this reviewer's two refuted findings across two dispatches both have it.

## F4 [Low] — "no test exercises `OverflowError` input" — **FALLS WITH
F1.** Its named input does not exist, so it is a coverage claim with no
breaking input, which this brief excluded by construction.

## Scoreboard and what carries forward

Five findings: two confirmed and acted on, three refuted. Both refutations
were settled by running one command; neither needed argument.

The reusable result is about the BRIEF, not the reviewer: handing over the
tests and asking for a passing-but-wrong implementation found a hash-seed
dependence in my own oracle that four rounds of self-review had not. Use
that framing by default for a fix round, and keep asking for the concrete
input, which is what made F1 and F4 cheap to dismiss.
