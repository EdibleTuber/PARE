# REUSABLE — a brief that withholds the tests must also forbid findings about test coverage


The FIX-1-2 dispatch asked the reviewer to break two invariants and, correctly,
told it "do not reason from the tests" and gave it a diff scoped to `pare/`.
Both of its two [High] findings were then "there is no regression test for this
invariant" — and both were false. The tests existed, were committed before the
dispatch ran, and were the thing the brief had deliberately kept out of view.

**The mechanism is worth separating from the reviewer's error.** Withholding
the tests is the RIGHT call for an adversarial question: tests share an author
with the code, so a reviewer that reads them inherits the author's
misconceptions and tends to re-file what the tests already assert. But the same
withholding makes any claim about COVERAGE unfalsifiable from where the
reviewer sits. The brief created a question the reviewer could not answer and
did not tell it so, and a model that cannot run `ls` will answer anyway.

It compounded with a partial read. The reviewer opened
`tests/test_publish_artifact_descriptor.py` at `offset=1 limit=100` and
`offset=200 limit=100`; the new test begins near line 600. So "no test exists"
was quantified over two 100-line windows of a 678-line file — rule 50's set
problem and rule 42's hard-half problem at once, with no shell to check itself.

**The rule, in two parts.**

1. When a brief withholds the tests, add the prohibition explicitly: *"You
   cannot see the test suite. Do not report anything about test coverage,
   missing tests, or whether a fix is tested; those are not answerable from
   what you have. If you want to claim a gap in coverage, name the behaviour
   you think is untested and stop."* The last clause keeps the signal and drops
   the verdict.
2. When a reviewer makes any claim of the form "there is no X in this file",
   check how it read the file before adjudicating the claim. A `Read` with an
   `offset`/`limit` in the transcript is a partial census, and the return will
   not say so.

**The corollary for the register.** One of the two findings — "no test imports
`_transcript_safe`" — was LITERALLY TRUE and materially false: the tests drive
that function end to end through the mounted app instead of importing it. Keep
that distinction when adjudicating, because the literal half is sometimes a
real fact about the suite's shape, and only the inference is wrong.
