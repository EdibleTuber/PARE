# REUSABLE — a prohibition in the questions does not bind the findings block


Step 7c-i's brief asked a shell-less reviewer to measure a file mode; it predicted,
and the prediction was the one wrong thing in the report. PROTOCOL.md and rule 22
were updated to stop that.

Step 7c-iii's brief then said, in bold near the top, "Do not predict such a value —
say that measuring it belongs to synthesis," and Q2's return-format line repeated
it. **The reviewer complied in Q2 and predicted anyway in its findings section**:
Q2 correctly named the umask as the decider and marked the result a machine
measurement, while F3's body asserted "typically umask 0o022, yielding 0o755 … and
0o644". Measured: umask `0o2`, modes `0775` and `0664`.

The rule: an instruction lands in the section that asks for it. A model reporting
answers obeys; the same model *arguing a finding* reaches for whatever makes the
argument complete, and an unmeasured value is the easiest thing to supply. So
restate the prohibition **inside the findings-block instruction**, not only in the
preamble and the questions — e.g. "a finding may not contain a value you did not
read from a file; name the line that decides it instead."

And weigh the direction of such a guess, not just its accuracy. F3's predicted
`0644` supported "readable by any user"; the measured `0664` is group-**writable**,
on the tamper-evidence trail. The wrong number did not merely weaken the finding —
it concealed the half that mattered.
