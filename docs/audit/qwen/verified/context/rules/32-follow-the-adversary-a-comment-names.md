# REUSABLE — follow the adversary a comment names


When a comment explains a guard by naming the party it is defending against,
that party is a lead, and usually a better one than the guard. The guard's
author already thought about their own side; the named party is the side nobody
audited.

**Measured instance (step 3d, 2026-11-26).** `pare/tui/daemon_lifecycle.py:359-362`
justifies re-checking before its unlink "because **a lock-less starter (the
systemd unit) may have bound since our first probe**." The reviewer quoted that
comment verbatim, correctly, and then filed a Medium about the two-syscall
window on the TUI's own side. Going instead to the named starter —
`agent_core/daemon.py:53-54` — found `if socket_path.exists():` /
`socket_path.unlink()`: no lock, no staleness test, no single-instance guard
anywhere in the file. The careful side's comment was an accurate map to the
careless side, and the half-second window there is four orders of magnitude
wider than the one that got filed.

**The habit.** Grep the comment for the actor: "the systemd unit", "a
concurrent spawner", "the operator", "another daemon", "the worker". Then open
that actor's code and ask whether it upholds the assumption the comment is
working around. A guard tells you where its author believed the boundary was;
the other side of that boundary is where the register's findings have come from
three times now (S5, W19, S6).

**Facts for later steps (step 3d).** `detect_or_spawn`
(`pare/tui/daemon_lifecycle.py:251`) has defaults `connect_timeout=0.25`,
`startup_timeout=5.0`; the lock is `(lock_dir or socket_path.parent) /
"pare-spawn.lock"`, opened `0o600` (`:310`), `flock(LOCK_EX|LOCK_NB)` (`:316`),
released in nested `finally`s (`:330` `LOCK_UN`, `:332` `os.close`); a
`BlockingIOError` loser goes to `_wait_for_concurrent_spawn` (`:317-319`), which
only polls and never reaps or unlinks. The unlink happens at exactly one site
(`:381`) behind four conditions. `agent_core/daemon.py:49-67`: `serve()` does
`parent.mkdir` (`:52`, no mode — see S3), unconditional `unlink` (`:53-54`),
then `start_unix_server(..., start_serving=False)` (`:62-67`) so the socket file
exists after `bind()` while `listen()` waits for `astartup()` to return — a
connect in that window gets ECONNREFUSED, which the TUI handles via
`_bound_in_kernel` -> True -> `_wait_for_starting_daemon`. Default socket path is
`$XDG_RUNTIME_DIR/<agent_name>.sock` (`agent_core/config.py:16-19`); measured
live, `/run/user/1000` is `700 edible:edible` and `/run/user/1000/pare.sock` is
`srwxrwxr-x` — the leaf is group-writable and the parent closes it, rule 27.
Measured: interpreter start + `import agent_core.daemon, pare.agent` = 0.44-0.45s.
