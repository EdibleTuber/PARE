# REUSABLE — a timeout is not a cost; measure one before multiplying it


`join(timeout=5.0)` costs five seconds only when the thing it waits on is
stuck. A healthy wait costs the drain, which may be microseconds. So any
severity argument of the form "N items x T timeout = N*T" is an arithmetic
claim about a pathological case presented as a normal one, and it is cheap to
check.

**Measured instance (step 3c, 2026-11-26).** The reviewer filed
`agent_core/capture/store.py:262` `self._writer_thread.join(timeout=5.0)` as
blocking the loop "up to N*5 seconds" with N cached stores. Measured:
`close_all()` over **21 healthy stores = 40ms** — about 1.9ms each, three
orders of magnitude off. The 5s is reached only by a writer thread that does
not answer `_SHUTDOWN`, and when that happens the code logs it (`:263-267`).

**The second half of the ruling, which matters more than the arithmetic.** The
blocking join is not a defect at all: it IS the durability guarantee. The
spec's R4 requires that a failed write never be silent, and
`pare/capture_store.py:107-119` explains that this only works if the call does
not return until the commit has happened. Deferring or removing the join
reintroduces exactly the loss it exists to prevent. **Before filing a
synchronous wait as a defect, ask what breaks if it is removed** — a wait that
is load-bearing for durability looks identical, in a diff, to one that is
careless.

**Corollary.** Where an external supervisor bounds the wait, measure that too
and put it in the row: `systemctl --user show pare-daemon.service -p
TimeoutStopUSec` → `1min 30s`, which caps the worst case regardless of N.
