# REUSABLE — a reviewer's decomposed sub-answers can beat its verdict line, but check for answer leakage first


The small-file sweep produced one dispatch in which the structured answers were
right twice and the one-line verdicts were wrong twice, in opposite directions.
Both are arguments for the same brief design.

**Direction 1: sub-answers prove a finding the verdict denies.** The brief
withheld W28 and asked in four parts what the flock locks, when it is taken,
what its error message excludes, and whether the TUI opens the store. The
answers were all correct — `daemon.lock` not the store, only under
`is_project`, "another PARE daemon", TUI no — and those three facts ARE the
finding. The verdict line then said "stated reason is the real mechanism: yes".

**Direction 2: the verdict is right and the stated reasoning is false.** On the
project-slug invariant it answered "always survives: no" — correct — but argued
it from `_active_slug` catching a `NoProjectError`, which never happens, since
`_active_slug` does not call `resolve_project_slug` at all. Chasing the thing
the answer gestured at rather than the argument it gave produced **W29**.

**CORRECTION, and it rescopes this whole entry: direction 2 was almost
certainly ANSWER LEAKAGE, not insight.** `INDEX.md` line 89 — required reading
for that dispatch — carried W29's title, which even truncated reads "is true of
the two walks a[nd false of their callers]". So the reviewer had the conclusion
and produced support for it that does not exist. That is the signature of
confabulation from a leaked answer, and it is a much better explanation than
"a wrong argument that happened to point the right way". The finding was still
synthesis's: the callers were checked because the answer pointed there, and the
asymmetry was real.

Direction 1 survives the correction and is the sturdier half — there the
headline was leaked too (line 88) and the reviewer STILL concluded "stated
reason is the real mechanism: yes" while its own four sub-answers said
otherwise. Leakage cannot explain that; only the decomposition saved it.

**So the usable lesson is narrower than first written.** Ask for named parts,
because the parts are more reliable than the verdict. But before crediting any
agreement as independent confirmation, check what `INDEX.md` was carrying at
dispatch time — see the rule above.

**What to do with this.** Ask for the decomposition, and treat the sub-answers
as the evidence and the verdict as an opinion. Concretely:

- **Write briefs that force named parts** — "(a) what file, (b) under what
  condition, (c) what does the error say, (d) does X actually happen" — rather
  than "is this claim true?". A model that cannot hold four facts together into
  a conclusion can still report four facts correctly, and four correct facts
  are a finding whoever assembles them.
- **Re-derive the conclusion from the sub-answers yourself** before accepting
  or rejecting the verdict. The contradiction between (a)-(c) and "yes" was
  visible without reading any source.
- **When a verdict is right but its reasoning is false, do not file the
  reasoning and do not discard the verdict — go look where it pointed.** W29
  was found because the wrong argument was about CALLERS, and the callers were
  in fact where the asymmetry lived. The pointer survived the argument.
- This is the inverse of rule 24's hazard (inheriting a clean verdict). Here
  the hazard is discarding a correct verdict because its justification is
  visibly bad.
