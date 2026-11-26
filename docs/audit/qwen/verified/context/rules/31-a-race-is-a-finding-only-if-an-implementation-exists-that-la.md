# REUSABLE — a race is a finding only if an implementation exists that lacks it


Every check-then-use has a window. "X could change between the check and the
use" is true of all of them, so on its own it describes computing, not a
defect. The discriminating question is: **name the implementation that does not
have this property.** If you can name it, the gap is real and the name is the
fix shape. If you cannot, you are filing physics.

**Measured instance (step 3d, 2026-11-26).** Three of five reviewer findings
were this shape. F1: the daemon "could crash between the probe (`:364`) and the
return (`:365`)" — true, and equally true of any probe, any handshake, and any
authenticated connection, because the peer can always die one instruction
later. F5: `_wait_for_starting_daemon` "can return failure for a daemon that
starts just after the deadline check" — that is what a deadline IS; moving the
check does not remove the property, it moves the boundary. Both bodies conceded
the failures were narrow and recoverable, which is the tell.

**The contrast that makes the rule usable.** S6's race, from the same dispatch,
IS closable and that is exactly why it was filed: the daemon could take the
same `pare-spawn.lock` the TUI already takes, and then the two agree by
construction instead of by timing. A nameable fix is the difference between a
finding and a fact about the universe.

**Corollary for severity.** When a race IS real, its weight is the width of the
window times the cost of losing it — and the width is a measurement. Two
adjacent syscalls and a half-second process startup are both "a race"; they are
not the same finding.
