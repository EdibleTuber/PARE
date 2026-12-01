# REUSABLE — run the register's own rules against the register


An audit accumulates bookkeeping — class headers, counts, cross-references,
ID sequences — and that bookkeeping rots exactly like the product's. The
findings it files are a checklist to turn on itself before closing.

**Measured instance (step 8 numbering pass, 2026-11-26).** The X section header
read "Six confirmed. The class is one shape repeated: attacker-influenced text
reaches a Rich/Textual sink." It was written when X held six rows, all of that
shape. X7 (shell metacharacters in a documented paste command) and X8 (a
specified boundary never called) are neither counted by it nor instances of it.
**Both halves had rotted** — the same defect as W13's "ELEVEN tools" and D1's
pinned model literal, sitting in the register that files them.

Fixed per the register's own prescription rather than by re-numbering: the count
dropped and replaced by the command that reports it
(`grep -cE '^\| X[0-9]+ \|' docs/audit/findings.md`, run and verified), and the
shape claim scoped to the rows it describes.

**The checklist that found things, in the order it found them.**
1. **IDs unique?** Extract every `^| <ID> |`, sort, look for repeats.
   Mechanically, not by eye.
2. **Gaps explained where a register READER will see them?** D6 was refuted and
   retired, and that was recorded only in a report file. A gap with no note
   reads as a lost row.
3. **Cross-references resolve?** Extract every `[AOQDSWXI]\d+` from every row
   body and diff against the real IDs. One dangling reference found (Q11 citing
   the retired D6).
4. **Counts and class claims still true?** This is where the rot was.
5. **Dedup per CLAIM, not per file.** Co-citation is normal and dense —
   `pare/agent.py` is cited by nine rows. Review each multi-cited file pair by
   pair and ask what each row asserts.
6. **Severity tally derived from the rows**, never carried forward from the last
   summary.

**A refuted number is never reused.** Reuse makes every earlier reference to it
ambiguous, including references in commit messages and reports already written.
Retire it and say so.
