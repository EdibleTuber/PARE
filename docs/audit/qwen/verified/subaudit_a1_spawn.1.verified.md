# Verified: pare/tui/app.py sub-audit, GROUP A1 (spawn / daemon lifecycle)

- Repo: PARE, `main`, HEAD `4e2374a`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 442-line
  RETURN, exit 0, **751 seconds**. Read-receipt `INDEX.md wc -l = 156` —
  **correct**.
- Leads: **24**.
- Outcome: **24 of 24 settled. A4 [A][Low] filed by synthesis, and the dispatch
  found the same mechanism INDEPENDENTLY — this time the withholding genuinely
  held.** The reviewer declined to file it on unreachability; the facts agree
  and only the filing judgment differs. It also supplied a strictly better
  reachability argument than synthesis had.

## The withholding held, and this is what that is worth

A4 was filed BEFORE this dispatch, so under rule 47 the context was NOT
regenerated first: `INDEX.md` stayed at 156 lines and a grep confirmed zero
occurrences of "A4" in it before the brief went out. The brief then asked, with
no hint of the answer, for a statement-by-statement walk of
`_reap_owned_daemon` enumerating every way control can leave it, with a nudge
to "remember what class `asyncio.CancelledError` descends from in current
Python."

It produced the walk and found the path:

    c) shield raises CancelledError → NOT caught (CancelledError is subclass
       of BaseException, not Exception) → propagates out of
       _reap_owned_daemon
       → PID reaped? NO (line 717 never reached)

That is A4's mechanism, reached from the source by a second party who had not
been told it existed. Contrast the small-file sweep, where `INDEX.md` lines
88-89 carried W28's and W29's headlines into the required reading and the
"agreement" was worth nothing.

**Where we differ is the filing decision, not the facts.** It marked
`app.py:712` CONSISTENT because the path is unreachable; synthesis filed it
because the docstring states "rather than orphaned" as an unconditional
guarantee, nothing at the site documents why `except Exception` suffices, and
`:684` twenty-seven lines up proves the author knows the distinction. Both
positions are defensible; the register's bar (what would a reader wrongly
conclude) decides it, and A4 records the unreachability prominently so the
severity cannot be misread.

## The reachability argument got BETTER, and the dispatch owns that

Synthesis argued "not reachable" from the absence of cancellation:
`textual/app.py:3737-3751` dispatches `events.Unmount()` with plain sequential
awaits, no timeout, no cancel.

The reviewer found the affirmative protection one level up, which is a stronger
kind of argument: **Textual deliberately shields its own shutdown.**
`textual/app.py:2300` is `await asyncio.shield(app._shutdown())`, with
`:2301-2302` `except asyncio.CancelledError: pass`. So in the production
`run_async` path a cancel arriving there neither interrupts `_shutdown` nor
propagates. The only other call site is `:2214`, the plain `await
app._shutdown()` in the `run_test` pilot, which nothing cancels during normal
teardown. Both lines read directly; `grep -nE '_shutdown\(\)'` returns exactly
those two. A4's row now cites this instead.

**Residual, recorded and not claimed:** at `:2300` the shield means that if a
cancel IS delivered, `_shutdown()` continues as a detached task while the
caller proceeds to `:2303 app._loop = None`. A reap racing loop teardown is a
different and deeper question than A4, and was not pursued.

## Two reviewer errors, both with right conclusions

- **"The task is never awaited anywhere."** Said of the spawn task to argue
  that a `CancelledError` escaping the shield at `:655` is harmless and would
  only produce a "Task exception was never retrieved" log. **False**:
  `on_unmount:683` does `await task` immediately after `task.cancel()` at
  `:681`, and `:684` is `except (asyncio.CancelledError, Exception): pass`. The
  cancel is awaited and caught by design, so no such log occurs. Its verdict —
  the `:656` handler is correct — is right for the wrong reason.
- **Its `:655` verdict line** says the shield means the await "cannot be
  cancelled in practice even though the task is cancelled in on_unmount". That
  conflates two objects: the shield protects the *executor future*, while the
  *awaiting coroutine* genuinely is cancelled — which is the intended design,
  since that is what lets `on_unmount` become the backstop.
- Minor transcription noise: its walk labels `await asyncio.shield(fut)` as
  line 708 in one place and `:711` in another, and lists
  `self._record_spawn(fut)` at both 714 and 716. The reasoning is unaffected.

## Q4 answered exactly as asked, which is worth recording

The brief told it that several claims are about THIS HOST, that it has no
shell, and that those are `NEEDS MEASUREMENT` with the command — "do not guess
whether it is still true." **It complied**: it marked `_daemon_command`'s
"checked on agenthost" parenthetical NEEDS MEASUREMENT and supplied commands,
rather than predicting. It then correctly separated the second host-shaped
claim as settleable from the repo, quoting
`deploy/systemd/pare-daemon.service:24` `WorkingDirectory=/mnt/secondary/projects/PARE`,
and added a citation synthesis had not made: `app.py:111-113` mirrors the unit
by resolving `root` and returning `SpawnCwd(cwd=root)` when
`root / "workers.yaml"` exists.

**Synthesis measured the host claims, since it can.** This host IS `agenthost`
(`hostname`); `env -i PATH=/usr/local/sbin:...:/bin sh -c 'command -v
pare-daemon'` prints nothing, so a plain PATH still does not resolve it — the
docstring's own recorded measurement, re-verified; and `.venv/bin/pare-daemon`
exists and is executable, so `_daemon_command` returns the sibling
(`app.py:76-78`) and the bare-name fallback never fires in this deployment.

## The other claims, confirmed

- `_record_spawn` is genuinely idempotent: `:618` returns early on
  `self._spawn_recorded or not fut.done()`, and `:620` sets the flag **before**
  the `:621` cancelled/exception check, so a late done-callback cannot
  resurrect an already-reaped PID (`:613-616`). Reviewer and synthesis agree.
- `_systemd_unit_enabled` is `-> bool | None`, and `:183-184`
  `except FileNotFoundError: return False` makes a missing `systemctl` a
  definite False — with `FileNotFoundError` caught before the broader
  `except (OSError, subprocess.SubprocessError)` at `:185`, which is the
  correct order since the former is a subclass of the latter.
- `_on_sighup` (`:546-548`) calls `self.exit()`, a graceful shutdown. The
  ordering at `on_unmount:692-694` — remove the SIGHUP handler only AFTER the
  reap, under its own `finally` — is deliberate and correct: it keeps a second
  SIGHUP landing on `self.exit()` rather than on SIG_DFL, which would kill the
  process mid-reap. The comment says exactly that.
- `SpawnCwd`'s "`error` set means: do not spawn" (`:84`) is honoured at
  `:114-116`, which returns the error when `workers.yaml` is absent.

## Not claimed

Whether SIGTERM or SIGKILL to the TUI orphans a spawned daemon — they almost
certainly do, since no handler is installed for either and `on_unmount` never
runs, but the docstrings claim only that SIGHUP is handled
(`:524-530`), so no promise is broken and nothing was filed. Whether a reap
racing Textual's loop teardown after a cancel at `textual/app.py:2300` can
leave a PID unkilled.
