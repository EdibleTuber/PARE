# REUSABLE — a line number is a measurement; one taken from a note gets shipped to every reviewer


T7 of the agent.py recovery sub-audit: the dispatch's citation was right and
mine was wrong, and mine had been copied into four places.

**The error.** `pare/agent.py:87` is
`tools = [ReadVaultDoc, SearchCapture, ReadCapture]`. I had recorded it as
`:98`, which is a **comment line** about `vault_path`, eleven lines further
down. The true layout of that class block, now verified by reading it with line
numbers attached: `:87` the `tools` list, `:88-89` a comment saying
StaticAnalyze and PublishFinding are appended in `register_tools()` when their
backend is configured, `:90-96` the `commands` list, `:98-101` the
`disabled_builtins` rationale, `:102-104` `disabled_builtins` itself.

**Why it spread.** The number entered a note early, and every later use copied
the note instead of re-opening the file — including W24's row and **two
REUSABLE facts in this file**, which `mkctx.py` renders into `context/*.md` and
ships to every subsequent reviewer. Four occurrences, one never-measured
number. This is the second time an unmeasured detail reached this file and was
broadcast (the first was "exactly three declarative tools", rule 40), and both
times a dispatch caught it rather than synthesis.

**So this file is an amplifier and needs a stricter standard than a finding's
prose.** Before a fact with a line number enters here, open the file at that
line and confirm the quoted text is on it. A citation copied from an earlier
message of my own is not a measurement, however recently it was written.

**Corollary worth having, because it is cheap.** When reading a region to check
one citation, print the whole block with real line numbers
(`sed -n 'A,Bp' f | cat -n` plus an offset, or equivalent) and fix every
citation into that region at once. Checking `:98` alone would have corrected
one number and left `:90-97` — also wrong, the `commands` list ends at `:96` —
untouched, and both were fixed in the same pass only because the block was read
whole.

**And verify the fix landed.** The replacement was followed by a grep proving
zero occurrences of the old number remain, per CLAUDE.md's rule that a
`replace()` matching nothing is not an error.

**One substantive consequence for W24.** `:88-89` is a comment that already
names StaticAnalyze and PublishFinding as conditional appends, so the file DOES
document the five-tool set at the declaration site — two lines below where I
stopped reading. W24's finding (the docstring's blanket gating assurance) is
unaffected, but "no docstring on the path says it" is too strong about the tool
SET: what is undocumented is the gating and audit bypass, not the membership.
