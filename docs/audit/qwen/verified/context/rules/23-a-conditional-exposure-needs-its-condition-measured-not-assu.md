# REUSABLE — a conditional exposure needs its condition measured, not assumed absent


S3's exposure is real only when `PARE_SOCKET_PATH` moves the socket out of
`$XDG_RUNTIME_DIR`. Two measurements decided the severity, and neither was
guessable: the runtime dir is `0700` (so the default path is nil), and
`getent group edible` is empty (so even the group reach is theoretical on this
host). Without them the row is either an inflated High or an unfiled Low.

The rule: when a finding's severity turns on a precondition — a directory mode,
a group's membership, whether a service is reachable, whether a package is
installed — measure the precondition and PUT THE MEASUREMENT IN THE ROW. A
severity that rests on an unstated assumption about the host rots the moment the
host changes, and the next reader cannot tell which way.
