# Medium round 3 (O1) — reviewer adjudication (dispatch `o1`)

Dispatch: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, brief
18934 bytes, return 15160 bytes, 1335s, exit 0.
Target: commit `7e34931` — the `_Dispatch` handle that fixed O1.

## Outcome

**It did not break the O1 fix.** It found no sequence where a dispatch
handle fails to block a repeat or blocks a non-repeat. Both findings are
about `_signature`, which the fix did not change, and both are correctly
labelled pre-existing.

Both findings are **UNREACHABLE through the production path**, and both
were things I had already probed before dispatching — the collision and the
nesting question were two of the seven items I put in the brief myself.
Neither premise fully survived checking. **But chasing F2 found a real
defect in the one-word fix I wrote in response to it**, which is the part of
this round worth keeping.

## F1 [Medium] — "signature collision via `default=str` blocks a non-repeat"
— **MECHANISM CONFIRMED, UNREACHABLE, DELIBERATELY NOT FIXED.**

Measured: `_signature('t', {'x': A()}) == _signature('t', {'x': B()})` is
True for two distinct classes whose `__str__` both return `"foo"`. The
reviewer's walked sequence is correct.

Unreachable: tool arguments are produced by the inference layer parsing the
model's JSON, so they are always plain primitives — `default=` is never
invoked. The reviewer's reproduction constructs the objects directly in
Python, bypassing the only path that produces arguments.

NOT fixed, and the reasoning is on the row rather than left implicit:
switching to `repr` would embed object identity, so two equal-but-distinct
argument objects would never match and the guard would stop blocking REAL
repeats. That is the worse direction, and it is the direction O1 itself
was. `str` is the better of the two imperfect choices. Documented in the
docstring instead.

## F2 [Low] — "`json.dumps` raises `RecursionError`; the guard crashes" —
**REFUTED ON ITS PREMISE AND ITS INPUT, YET IT LED TO A REAL FIX.**

Its stated reason is backwards. It argued `RecursionError` escapes
`except (TypeError, ValueError)` "because `RecursionError` is a
`BaseException`, not an `Exception` subclass". Measured:

    issubclass(RecursionError, Exception) -> True
    MRO: RecursionError -> RuntimeError -> Exception -> BaseException

Its named input does not reproduce. It gave 2000 levels of nesting;
measured, `_signature` handles that fine and returns a 24016-character key.
Its predicted behavioural consequence also does not occur — driving the real
guard with that argument blocks at call 3, exactly as designed.

**The narrow point nonetheless stands**, for a depth it did not name:
`RecursionError` is neither `TypeError` nor `ValueError`, so it DID escape
the old tuple, and measured, `json.dumps` raises it at 20000 levels. And a
key function that raises is uniquely bad here — no entry is stored, so every
later identical call misses and nothing is ever blocked. That is O1's exact
failure shape arriving by another route.

Still unreachable: `json.loads` hits the same recursion limit, so arguments
that deep cannot survive being parsed in the first place. Measured in both
directions — 5000 serialises and round-trips fine, 20000 raises in BOTH. **No
depth both survives the wire and breaks the key.** So this is totality
hygiene for a key function, not a live hole, and it is recorded that way.

### WHAT THE FIX EXPOSED, which is the actual result of this round

Adding `RecursionError` to the tuple was a one-word change. **It did not
work, and my own new test caught it:**

    FAILED test_the_signature_function_is_total - RecursionError
    pare/repeat_guard.py:59

Line 59 was the `repr(arguments)` FALLBACK. `repr` recurses on a deeply
nested structure exactly as `json.dumps` does, so catching the error around
the `dumps` call only MOVED the raise into the handler. A one-word fix to a
totality problem that leaves the fallback unguarded has not made anything
total.

Fixed properly: the fallback gets its own `try`, and the final fallback is a
CONSTANT, `"<unkeyable>"`. The constant is a deliberate choice of failure
direction — every unkeyable argument set for one tool collides on one key,
so the guard OVER-blocks rather than stops counting. Over-blocking is
visible and recoverable, because the model is handed the "change approach"
note; not counting is silent and unbounded, and is what O1 was. **Degrade
toward over-blocking, never toward not counting.**

## The reusable part

Two things, both about my own work rather than the reviewer's:

1. **A one-word fix to a "make this total" finding is almost always
   incomplete**, because totality is a property of every path out of the
   function and the fallback is a path. The test I wrote in the same breath
   is the only reason I know that; had I written the fix without it and
   trusted a one-word diff, I would have shipped a function that still
   raises, with a comment claiming it could not.
2. **When a finding is unreachable, decide the failure DIRECTION anyway and
   write it down.** Both findings here are unreachable, so neither needed a
   fix on reachability grounds — but `_signature` now has a stated bias
   (over-block, never under-count) that did not exist before, and that bias
   is the thing a future change should be held to.

Suite after the round: 2 failed, 713 passed, 7 skipped — only the two
pre-existing `pare_frida_mcp` failures, with Q10 green on an idle box.
