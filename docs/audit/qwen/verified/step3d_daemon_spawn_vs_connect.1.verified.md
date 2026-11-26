# Verified: step 3d — auto-spawn vs connect

- Repo: PARE, `main`, HEAD `c23896e`. Installed agent_core 1.13.0.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 472-line RETURN,
  exit 0, **660 seconds** — the longest dispatch of the audit.
- Read-receipt: `INDEX.md` `wc -l = 129` — **correct**.
- Reviewer outcome: **five findings** (2 Medium, 3 Low), an 11-branch decision map, a
  10-window race census, and a correct analysis of the spawn lock.
- Synthesis outcome: **none of the five filed as written** — three refuted as physics,
  one as a duplicate of S3, one confirmed-but-downgraded and absorbed. **S6 [Low]**
  filed in their place. The structural work (branch map, census, lock analysis) is
  **confirmed and adopted**.

## This was a rule-29 re-entry, and it paid

`pare/tui/daemon_lifecycle.py` was already closed at **142 of 142 leads, zero
findings**, and `pare/tui/app.py` at 254. The brief said so, said those results stand,
and named the axis that was open: ordering between processes, and what the code
TRUSTS rather than verifies. That framing is the only reason this step existed, and it
produced a finding in a file two passes had already cleared — the second time in two
dispatches that rule 29 has done this (Q12 was the first).

## The five findings, adjudicated

**F1 [Low] and F5 [Low] — REFUTED. They describe every check-then-use.**
F1: the daemon "could crash between the probe (`:364`) and the return (`:365`)".
F5: `_wait_for_starting_daemon` "can return failure for a daemon that starts just
after the deadline check" (`:161` vs `:168-171`). The first is true of any probe, any
handshake and any authenticated connection — the peer can always die one instruction
later. The second is the definition of a deadline; moving the check moves the boundary
and removes nothing. Both bodies concede the failure is narrow and recoverable, which
is the tell, and both fall to the brief's "do not file anything whose body says nothing
is wrong." Now rule 31: a race is a finding only if you can name the implementation
that lacks it.

**F4 [Medium] — REFUTED as a duplicate. It is S3.** Its substance is correct: the
probe establishes presence, not identity; `_probe` (`:106-113`) connects and closes
with no protocol exchange; there is no `SO_PEERCRED` and no token; and the exposure is
conditional on `PARE_SOCKET_PATH` pointing somewhere less restricted. Every one of
those sentences is in S3's filed row, which also records the measurement F4 reasons
about without having it — `/run/user/1000` is `0700` and the daemon user's group is
empty, so the default-path exposure is nil. The brief named S3 settled and asked the
narrower question; F4 answered the broader one that was already closed.

**F3 [Low] — REFUTED, with its one true observation kept.**
`_wait_for_concurrent_spawn` (`:336-346`) does not consult `_bound_in_kernel`. True —
and correct by design: the waiter does not hold the lock, and a process without the
lock must never reap or unlink. The docstring at `:339` states exactly that ("never
reap, never spawn; just wait"). The remaining claim, that the timeout message is
misleading, is not a defect.

**F2 [Medium] — CONFIRMED as a mechanism, DOWNGRADED to Low, ABSORBED into S6.** The
window between `_bound_in_kernel` (`:375`) and `os.unlink` (`:381`) is real. It is also
two adjacent syscalls with one `if` between them, and the code narrowed it on purpose:
`:359-362` says the re-check exists "immediately before the unlink, because a
lock-less starter (the systemd unit) may have bound since our first probe." Filing the
residual of a deliberately narrowed window at Medium overstates it.

## S6 [Low] — what the reviewer's own quotation pointed at

The reviewer quoted `:359-362` verbatim and then filed the TUI's side. The comment
names the party it cannot constrain — the lock-less starter — and that party is
`agent_core/daemon.py:53-54`:

```python
if socket_path.exists():
    socket_path.unlink()
```

No lock. No staleness test. No check that the thing being removed is dead. And
`grep -rniE "flock|lockf|single.?instance|already running|pidfile"` over
`agent_core/daemon.py` returns **nothing**, so no single-instance guard makes up the
difference.

**The contrast is the diagnostic.** The TUI will not unlink until four conditions hold
— lock held (`:310-316`), a fresh connect just refused (`:362`), the path is a socket
(`:373`), and the kernel does not list it (`:375`). The daemon unlinks whatever it
finds. One side of the interaction reasoned the problem through; the other takes no
lock at all, and the lock the careful side holds binds only other TUI launches.

**MEASURED, because the window width is the severity.** The daemon's unlink runs after
interpreter start, imports and agent construction:
`.venv/bin/python -I -c "import agent_core.daemon, pare.agent"` is **0.44-0.45s** over
three runs. So the interval in which a starting daemon has not yet displaced the
incumbent is about half a second — **four orders of magnitude wider than the
two-syscall window that was filed as the Medium.** Consequence: the displaced daemon
stays alive, still listening on an unlinked inode, invisible to every new client, and
systemd does not restart it because `Restart=always` watches exit status, not
reachability.

Filed **Low**, not Medium, and the reachability is stated rather than implied: systemd
gives the unit single-instance semantics, and the TUI's probe + lock + `_bound_in_kernel`
deferral covers its own paths correctly. What is unguarded is a daemon started outside
those paths — a hand-run `pare-daemon`, a second supervisor, a packaging change that
drops the unit assumption — plus the TUI's residual. The defect is the absent protocol,
not a reachable bug today.

## Confirmed clean by reading every cited line

- **Lock release is guaranteed on every path.** Nested `finally`s: `:330`
  `fcntl.flock(lock_fd, fcntl.LOCK_UN)` inside `finally`, `:332` `os.close(lock_fd)`
  inside the outer `finally`. A `BlockingIOError` returns before either is needed
  (`:317-319`); every other exit unwinds through both.
- **The lock fd cannot leak into the child**, which would wedge every later launch —
  `os.open` is non-inheritable by default and `Popen`'s `close_fds=True` covers it
  either way. The comment at `:355-357` states both reasons and both are true.
- **The bound-but-not-listening window is handled, and this is the subtle one.**
  `agent_core/daemon.py:62-67` passes `start_serving=False`, so the socket file exists
  after `bind()` while `listen()` waits for `astartup()` to return, and a connect in
  that window gets ECONNREFUSED. That is the same `ConnectionRefusedError` branch the
  unlink lives in — but `bind()` registers the socket in the kernel, so
  `_bound_in_kernel` returns True and `:376-379` routes to
  `_wait_for_starting_daemon` instead of unlinking. A starting daemon is never reaped.
  Both halves of this were verified independently, in both repos.
- **An unopenable lock file is a failure, not a licence to spawn unserialised**
  (`:300-312`) — the comment says so and `:311-312` returns `_failed`.

## Note on the dispatch

660 seconds and the structural work is the best of the audit: eleven branches each with
its outcome, a ten-window census with check-line and act-line per window, and the lock
analysis correct in every particular. The censuses came back as censuses for the third
dispatch running — rule 26 continues to hold.

The failure mode is now consistent enough to name. **It reads code correctly and then
asserts magnitude.** 3c filed a 5-second timeout as a 5-second cost (measured: 40ms).
3d filed a two-syscall window as Medium while quoting the comment that pointed at a
half-second one. The brief for 3d added "a duration is a machine measurement too" and
it was not enough, because the reviewer did not experience its claims as durations —
it experienced them as races. The next brief should say: **if a finding's severity
depends on a window's WIDTH, state the two lines that bound it and hand the width to
synthesis.**

## Not claimed

Whether the systemd unit's single-instance semantics are preserved under every
packaging path (the unit is byte-identical to the repo's today, step 5). Whether any
deployment sets `PARE_SOCKET_PATH` outside `$XDG_RUNTIME_DIR` — S3 owns that question
and it is unresolved there too.
