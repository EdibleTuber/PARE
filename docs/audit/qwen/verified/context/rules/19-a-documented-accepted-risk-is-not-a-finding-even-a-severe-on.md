# REUSABLE — a documented accepted risk is not a finding, even a severe one


Synthesis found the session-approval consequence above and nearly filed it X-class. It
is NOT a finding. `specs/2026-09-12-pare-hardware-mcp-design.md:124-145` (B6) decides
the tier deliberately — "The tier encodes **persistence**, not direction"; `critical`
"would mean a typed justification per keystroke, and the realistic outcome of that is
the operator abandoning the tool for `picocom`" — and then states the accepted risk in
more detail than synthesis had derived, under the heading "The accepted risk is larger
than an earlier draft stated".

RULE: before filing a design-shaped security finding, grep the specs for the component
and read the section that decides the tier or the boundary. A spec that names the risk,
quantifies it and accepts it converts a finding into a ruled-out ruling. The residue is
usually a DOCUMENTATION defect nearby — here, B6's claim of a pin that does not exist
(W12) — which is what to file instead.
