# REUSABLE — NEVER regenerate the context between filing a finding and dispatching a brief that withholds it


**This rule exists because the small-file sweep's withholding FAILED and the
failure was mine, discovered afterwards.** Record it before the one below,
which was written from the spoiled dispatch and is now scoped down.

`mkctx.py` renders every filed row into `context/*.md` AND writes a one-line
summary per finding into `INDEX.md` — and every brief REQUIRES reading
`INDEX.md` in full, with a `wc -l` read-receipt to prove it. So a finding filed
before the regeneration is **handed to the reviewer as a headline**, no matter
how carefully the brief withholds it.

What leaked, verbatim from `INDEX.md` at the time of that dispatch:

    88: **W28** [Low] — THE PANE-ACTIVITY MESSAGE EXPLAINS ITS OWN EXISTENCE
        WITH A LOCK THAT IS NOT ON THE THING IT N…
    89: **W29** [Low] — "THE SLUG AND THE CAPTURE STORE ALWAYS RESOLVE TO THE
        SAME PROJECT" IS TRUE OF THE TWO WALKS A…

Line 88 gives away W28's whole point. Line 89 is worse: truncated mid-phrase it
still reads "is true of the two walks a[nd false of their callers]", which is
the complete answer to the question the brief asked blind. The reviewer's tool
calls confirm it read `INDEX.md` and did NOT open `W28.md` or `W29.md` — the
titles alone were enough.

**The procedure.** Dispatch FIRST, regenerate AFTER. Concretely: adjudicate →
write the brief against the CURRENT generated tree → dispatch → re-adjudicate
the return → file → `mkcarry.py` + `mkctx.py` → gate → commit. If a finding is
already filed and a later brief must withhold it, either dispatch before
regenerating or accept that it is exposed and say so in the report. Never claim
independence for a dispatch whose INDEX carried the answer.

**Where this bites hardest:** the withhold-and-ask design is this audit's best
instrument — it produced W23 and the T5 and A3 enumerations — and it is worth
exactly nothing if the answer is sitting on line 88 of the required reading.
