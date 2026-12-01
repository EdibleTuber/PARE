# REUSABLE — a reviewer that cannot measure will predict, and a prediction that contradicts its own conclusion is the tell


Step 7c-i's F1 asserted the socket "default[s] to `0666 & ~umask`. On a typical
system (umask 022), the socket is created as mode 0644 — world-readable and
world-writable", and concluded from it that any local process can connect.

Three errors stacked in one sentence, and the third is the useful one:

1. The measured mode is `0775`, not `0644` (the daemon's umask is `0o2`).
2. `0644` is not world-writable.
3. **A `0644` socket is connectable by NOBODY but the owner**, because
   `connect(2)` needs write permission. The number the reviewer invented would
   have disproved the finding it was invented to support.

So when a report states a figure it had no way to obtain, do not just re-measure
it — **carry the figure forward into the claim it supports and see whether it
survives.** A prediction that refutes its own conclusion marks a chain assembled
from plausibility rather than from the mechanism, and the rest of that row needs
re-deriving, not correcting. Here the substance (no chmod, no `UMask=`, no
`SO_PEERCRED`) was all true; only the consequence was fabricated, which is the
hardest version to catch.
