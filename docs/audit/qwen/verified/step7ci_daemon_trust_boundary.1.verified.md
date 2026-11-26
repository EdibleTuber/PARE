# Verified: step 7c-i — the daemon's local trust boundary

- Repo: PARE, `main`, HEAD `c9f47c8`. agent_core 1.13.0 (installed;
  `importlib.metadata`).
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 425-line RETURN,
  exit 0, **436 seconds**, under `dispatch.sh`'s watchdog.
- Read-receipt: `INDEX.md` `wc -l = 107` — **correct** (107 after the 7b-ii
  regeneration).
- Reviewer outcome: **three findings** — F1 [Medium] socket mode is umask-derived,
  F2 [Low] `PARE_SOCKET_PATH` unvalidated, F3 [Low] nothing documents the boundary.
- Synthesis outcome: **one finding, S3 [Medium]**. F1 is **refuted as filed** and
  re-derived; F2 is re-filed narrower inside S3; F3 is folded in as fix shape under
  rule 04. The capture store's `$HOME` ceiling is **CLEAN, confirmed**.

## Step 7c was split

The original line bundled three surfaces — polkit poweroff, the capture store `$HOME`
boundary, audit-log directory permissions. PROTOCOL forbids that, so 7c became three
briefs. This is 7c-i: the socket, and what a connected client can direct. The `$HOME`
boundary came with it, because what the ceiling is worth depends entirely on who
controls `cwd`.

## The reviewer had no shell, and that is a brief defect

Every `stat` and `umask` it attempted returned `Permission denied: shell`.
`PROTOCOL.md` documents the reviewer slots as carrying `edit: "*": deny`; it does not
say the shell is denied too, and it is. The brief asked it to "run the read-only
command that settles it" for machine state — an instruction it could not follow — so
it predicted instead, and the prediction is where it went wrong.

**The rule, now in the archive: never ask a reviewer for a measurement. Ask it for the
code path, and measure the machine yourself.** PROTOCOL's "Writing a brief" section
should carry this.

## What was measured

Synthesis measured everything the reviewer predicted, before the dispatch and again at
filing.

**`connect(2)` on an AF_UNIX socket requires WRITE permission on the inode.** A
five-case local experiment, same user:

| chmod | result |
|---|---|
| `0600` | CONNECTED |
| `0400` | `PermissionError: Permission denied (errno 13)` |
| `0755` | CONNECTED (owner; group/other have no `w`) |
| `0775` | CONNECTED (owner and primary group) |
| `0000` | `PermissionError` errno 13 |

So a `0755` socket is connectable by its owner alone, and a `0775` one by owner plus
primary group. "Other" at `r-x` cannot connect. Any reasoning about unix-socket
exposure that uses *read* permission is wrong.

**The audited host, re-measured at filing:**

```
srwxrwxr-x 775 edible:edible /run/user/1000/pare.sock
drwx------ 700 edible:edible /run/user/1000
getent group edible -> edible:x:1000:        (empty)
daemon umask -> 0o2
```

**Replaying `agent_core/daemon.py:52` and `:62-67` verbatim** against a `0755` parent:
socket `srwxrwxr-x` (`0775`) in an auto-created directory `drwxrwxr-x` (`0775`).

**`PARE_SOCKET_PATH` is real and unconstrained:** `PARE_SOCKET_PATH=/tmp/zzz/pare.sock`
→ `cfg.socket_path = /tmp/zzz/pare.sock` through `load_config(PAREConfig, 'pare')`.

**`daemon.py:53-54` deletes what is already there:** `if socket_path.exists():
socket_path.unlink()` removed a `0600` regular file at that path.

## S3 [Medium] — the control plane has no access control of its own

`agent_core/daemon.py:62-67` binds and never chmods. `:52` creates the parent with no
mode. The unit sets no `UMask=`. `_handle_connection` (`:84-157`) does no peer-credential
check — no `SO_PEERCRED`, no token, nothing between `accept()` and `decode_message`. The
socket's mode is therefore whatever the umask makes it, and on this host that is `0775`.

**On the default path the exposure is nil**, and that has to be said so nobody reads the
row as live: `/run/user/1000` is `0700` and the primary group is empty. Two independent
barriers — and **neither is PARE's.** The directory is created and owned by
systemd-logind.

**The exposure is conditional on a setting the docs present as a connectivity knob.**
`QUICKSTART.md:173` is the only place `PARE_SOCKET_PATH` appears — "confirm the socket
path matches" — a troubleshooting hint with no caveat. Move the socket out of
`$XDG_RUNTIME_DIR` and both barriers go at once: a `0775` socket in a `0775`
auto-created directory hands every member of the daemon user's primary group an
unauthenticated channel for `ChatMessage`/`CommandMessage` — model prompts, slash
commands, and gated tool dispatch through the approval channel.

**Same-user reach is explicitly not part of this finding.** A process already running as
the operator can read `~/.config/llama/token.env` (`0600`), rewrite `workers.yaml` and
replace the venv. There is no privilege boundary there to cross, and none could be built
from a secret that process can also read. That ruling should hold for the rest of the
audit: a row whose mechanism is "another process of the same user could…" needs a
privilege difference named, or it is not a finding.

Second hazard in the same three lines: a mistyped `PARE_SOCKET_PATH` deletes whatever is
at that path when the daemon starts (`:53-54`, measured).

No test pins any of this. `tests/test_daemon_lifecycle.py`'s `chmod` calls (`:240`,
`:248`, `:266`) are the spawn-lock's directory, not the socket.

Classified **S, not X**: every X row in this register is "untrusted data reaches a sink",
and this is host/deploy posture on a control plane — where S1 put the token handling.
Severity **Medium, not High**, said explicitly because the finding reads alarming: nil on
the default path, needs a non-default env var *and* a second account in the daemon user's
primary group, and that group is empty here.

## The capture store's `$HOME` ceiling — CLEAN, confirmed

`agent_core/capture/project.py:14-16` checks `d == home or d == d.parent` **before** the
marker test. Walked:

- marker in a subdirectory of `$HOME` → found, returns `<dir>/.pare/capture.db`;
- marker exactly at `$HOME` → ignored, falls back to the XDG path, exactly as the
  docstring says;
- marker at `/` → never reached; the root check fires first.

Outside `$HOME` the walk runs to `/`, so `/tmp/x/.pare/` **is** admitted. That matters
only to whoever controls `cwd` — and `cwd` is the client's, which puts it in S3's
territory rather than the ceiling's. The ceiling does what it claims. The reviewer's walk
of all three cases was correct and is confirmed.

## Adjudication of the reviewer's three rows

**F1 [Medium] — REFUTED AS FILED.** It asserted the socket "default[s] to `0666 & ~umask`.
On a typical system (umask 022), the socket is created as mode 0644 — world-readable and
world-writable", and concluded any local process can connect. Measured mode is `0775`, not
`0644`; `0644` is not world-writable; and **a `0644` socket is connectable by nobody but
the owner**, so the figure it invented disproves the conclusion it was offered for. The
substance underneath — no chmod, no `UMask=`, no `SO_PEERCRED` — is all true and is S3's
spine. Only the consequence was fabricated, which is the hardest version to catch, and the
method rule is now in the archive: carry a report's unobtainable figure forward into the
claim it supports and see whether it survives.

**F2 [Low] — correct in substance, re-filed narrower.** The override is real and
unvalidated. It named `/dev/log` without noticing the `unlink` two lines up, and closed on
a non-sequitur about the capture store operating "in unexpected locations", which the
socket path does not touch.

**F3 [Low] — not filed.** "No document states the trust boundary" is the admissible D7
class, but standing alone its body says nothing is wrong (rule 04). Folded into S3's fix
shape, where it has a consequence attached: the operator needs to know the default
location is load-bearing *before* they move it.

**Ten claims checked and found correct**, all re-verified: the socket path derivation, the
capture store's `0700`/`0600` modes, both ceiling branches, the stale-socket unlink, both
`flock` uses, the `.gitignore` `0600`, the slug file's `O_EXCL | 0o600`, and the
`channel_id` validation at `daemon.py:32-36`.

## Note on the dispatch

436 seconds. The reviewer read widely and correctly — it found the `cwd` trace through
seven hops unaided, and its `$HOME` walk needed no correction. What it could not do was
measure, and the one place it substituted a guess is the one place it was wrong. That is a
cleaner signal than it looks: the brief asked for something the harness forbids.
