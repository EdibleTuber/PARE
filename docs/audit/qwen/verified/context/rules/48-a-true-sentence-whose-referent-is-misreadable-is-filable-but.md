# REUSABLE — a TRUE sentence whose referent is misreadable is filable, but only once the misreading is observed


Most W-class findings are about statements that are false. This is the other
kind: a statement that is true as the author meant it, phrased so that a
careful reader takes the wrong referent and concludes it is false.

`pare/tui/app.py:474-479` is the worked example. "Reaches
`Pane._daemon_session` directly ... rather than adding a public setter there,
since that file is out of scope for this task; **confined to this one call
site**" bounds the cost of reaching into another widget's private attribute,
and the private write does occur exactly once, at `:486`. But "call site"
ordinarily means a place where a FUNCTION is called, and the method has two
callers (`:578`, `:835`). The G4 dispatch counted the callers and filed
"[Medium] Docstring falsely claims ..." as its headline finding.

**The discipline: do not file ambiguity you merely notice; file ambiguity that
has already misled someone.** Rule 41's "available wrong conclusion" test is
cheap to satisfy in the abstract — almost any sentence can be misparsed if you
try — and a register full of speculative ambiguities is worth nothing. A
reviewer actually spending its best finding on the wrong reading is evidence of
a different quality, and it is free: it already happened.

**Then file it narrow, and say in the row that the claim is TRUE.** The risk
unique to this shape is that a reader of the REGISTER "fixes" working code. The
row must name the fix as documentation-only and, where the prose records a
deliberate design decision (here: not adding a setter to a file that was out of
scope), say explicitly that the decision is not what is being questioned.

**Severity stays Low when the wrong conclusion is cheap to discover.** A
refactorer greps and resolves this in seconds and no behaviour depends on it,
which is what separates it from a false mechanism claim.
