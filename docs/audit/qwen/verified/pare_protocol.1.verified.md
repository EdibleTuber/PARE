# Verified: pare_protocol p5(1)+rec(3) = 4 leads (task 1/1)

FIRST DISPATCH GENERATED WITH THE FIXED mkbrief, and it vindicated the fix
immediately: the finding below comes from a RECOVERED `quote_mismatch` lead —
the class that had never entered any brief in any dispatch until this one. One
of the first three such leads ever dispatched produced a confirmed finding,
which is the strongest available evidence that the 222-lead backlog is
substantive rather than noise.

Third consecutive dispatch with no counting issue. The RETURN's accounting was
EXACT (3 ruled out + 1 filed = 4) and its carry_context measurement (792)
matched. Every file:line it cited was re-checked against the repo and holds.

## W7 [W][Low] the docstring's flock sentence is wrong in its mechanism, and its cross-file line citation has silently drifted 24 lines

`pare/protocol.py:16-18` states: "logged through the daemon because the TUI
cannot open the capture store itself — the daemon holds an exclusive flock on
it (pare/capture_store.py:59-69)". The sentence's FIRST half is accurate: no
TUI code path opens a store (the only `capture_store` string in `pare/tui/` is
a docstring mention at `app.py:106`; the TUI logs via
`await self._daemon_session.send(msg)`, `panes/uart.py:467`). The second half
is false, and it fails in two independent ways that need separating because
they have different fixes.

**(a) The mechanism claim was wrong when written and is still wrong.** The
flock is not on the capture store. `_take_lock` opens a SIDECAR:
`lock_path = pare_dir / "daemon.lock"` (`capture_store.py:84`) and
`fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)` (`:87`), while the
store itself is `store = CaptureStore.open(db_path)` (`:64`). It is taken only
on the in-project path — `if is_project:` → `self._take_lock(pare_dir)`
(`:67-69`) — and a non-project cwd resolves to an XDG fallback with
`is_project=False` (`agent_core/capture/project.py:19-20`,
`return fallback, False`) and gets no lock at all. And the mechanism cannot do
what the sentence claims regardless: an advisory flock on a sidecar file stops
only another process that also calls `_take_lock`, which the error text itself
says — "another PARE daemon holds {lock_path}" (`:90-93`). Nothing prevents a
TUI process from opening the db file.
CORROBORATED BY THE AUDIT'S OWN SEEDS: `established_context.md:36` already
recorded the lock as being on `.pare/daemon.lock`, and `:2258` as
"the daemon.lock flock (capture_store.py:83–94)". The ledger had the mechanism
right in two places; this docstring contradicts it.

**(b) The cross-file line citation was EXACTLY RIGHT when written and has
drifted 24 lines.** Synthesis resolved this from git, which the subagent could
not read (its shell was denied, and it correctly marked the point
UNVERIFIED rather than guessing). The docstring was introduced in `f5a44bf`
("feat(tui): a registered message for pane activity the daemon logs"), and at
that commit `pare/capture_store.py:59-69` was `_take_lock` IN FULL — the
`def` at :59, `lock_path` at :60, the flock at :63, the RuntimeError through
:69. The citation was precise. Ordinary editing of an unrelated part of
capture_store.py has since moved `_take_lock` to `:83-94`, so `:59-69` now
lands inside `resolve()` — the opener (`:64`) plus the lock CALL (`:69`), but
neither the flock (`:87`) nor its target (`:84`). A reader who follows the
citation today sees the call and never learns what is locked.

CLASS AND FIX. Half (a) is the W1/W2/W4 class: a comment asserting a mechanism
that is not what the code does, with harmless code underneath — the practice
is right and only the stated reason is wrong. Half (b) is the rotting-literal
class the audit files as D1, and it must not be "fixed" by correcting `:59-69`
to `:83-94`, which only resets the clock until the next edit of
capture_store.py. Correct fix for the whole sentence: name the mechanism and
drop the line numbers — e.g. "the daemon holds an exclusive flock on
`.pare/daemon.lock` (in-project stores only), so a second daemon cannot share
the store; see `CaptureStoreManager._take_lock`". LOW: documentation-only, no
code impact, and the behaviour the sentence exists to justify is correct.

Leads: p5-rec:17-18 (recovered; verdict cannot_tell_from_this_file, resolved
contradicted cross-file). The kept lead p5:17 covers the sentence's accurate
first half and is ruled out below.

## Ruled out

p5:17 — No TUI code path opens a store; TUI logs via the daemon session.
p5-rec:22-23 (2 leads) — Sole producer passes `self.cursor` twice; `submit`
never advances the read cursor.

## Notes

**Q-A (is the flock claim true as stated?) — FALSE as stated; see W7(a).**
(a) A lock IS taken as part of the cited span, which ends on
`self._take_lock(pare_dir)` (`:69`), but the `fcntl.flock` itself is at `:87`,
outside it. (b) Exclusive: `fcntl.LOCK_EX | fcntl.LOCK_NB` (`:87`). (c) Taken
on the sidecar `.pare/daemon.lock` (`:84`), NOT on the store's db. (d) Only
some paths: `_take_lock` runs only under `if is_project:` (`:67`). Every store
open in the repo does go through `resolve()` (the sole `CaptureStore.open` at
`:64`, invoked from `_bind_store`, `pare/agent.py:156`), so the daemon does
hold the lock while serving TUI activity for in-project cwds — but XDG-fallback
stores get no lock.

**Q-B (the cross-file line citation) — ANSWERED AND UPGRADED by synthesis.**
The subagent answered the maintenance question correctly (a cross-file line
citation cannot survive ordinary editing; any insert before `:59` shifts it)
and correctly distinguished this from the dispatch-23 precedent
(`pare_capture_store.1.verified.md:41`, a "~1 line" drift with "substance
intact, not a finding") on the grounds that here the span does not contain the
mechanism at all. It marked "was it ever accurate when written" UNVERIFIED
because its shell was denied. SYNTHESIS RESOLVED IT FROM GIT: it was exactly
accurate at `f5a44bf` and has drifted 24 lines. This is the right way round —
the subagent declined to guess, and the question was answerable from the audit
trail, which synthesis had access to and it did not.

**Q-C (is the cursor equality enforced?) — benign documented convention, ruled
out.** The sole producer's "sent" path passes the same value twice —
`await self._log_activity("sent", data, self.cursor, self.cursor)`
(`panes/uart.py:393`) — so equality holds by construction; "observed" passes
possibly-differing values (`:439`). NOTHING enforces it: `PaneActivityMessage`
is a plain `@dataclass` with no validation (`protocol.py:13-33`, not filed per
the brief), `handle_other` never checks the fields, and the only consumer
formats them into a summary string —
`f"[{msg.cursor_start}:{msg.cursor_end}]"` (`pare/agent.py:505`). Repo-wide
grep confirms `agent.py:505` is the only read; no code computes a range, slice
or count from them. A future producer violating the invariant would cause no
functional break, only a misleading non-zero range on a "sent" record.
NOTABLE CORROBORATION the subagent found: the repo's own
`tests/test_tui_protocol.py:9-12` constructs a `kind="sent"` message with
`cursor_start=10, cursor_end=12` — violating the documented invariant — and
asserts only round-trip equality, which is consistent with there being no
message-layer enforcement. `tests/test_tui_uart_write.py:66` does pin the
producer side (`sent[0].cursor_start == sent[0].cursor_end`).

**Subagent imprecision, conclusion unaffected:** it reported "grep: no
CaptureStore reference anywhere in pare/tui". There is one textual reference,
in a docstring at `pare/tui/app.py:106`. No TUI code path opens a store, which
is the substantive claim, so the ruling stands.

**OPEN QUESTION for step 7, NOT a finding and explicitly UNVERIFIED for
reachability:** the XDG-fallback path takes no lock, so two daemons resolving
the same `captures/{channel_id}.db` (`agent_core/capture/project.py:19`) would
share an unlocked store. Both would need the same channel id, a non-project
cwd, and separate socket paths via `PARE_SOCKET_PATH`. Whether sqlite's own
locking makes this benign was NOT measured. `pare/capture_store.py` is a
CLOSED file (dispatch 23), so this is recorded for the step-7 walk rather than
filed here, and it is beyond what the lead pointed at.

**p5 verdicts seen:** kept leads consistent=0 contradicted=0 cannot_tell=1.
Recovered: p5-rec:17-18 cannot_tell → contradicted cross-file (W7);
p5-rec:22-23 ×2 cannot_tell → consistent cross-file. All three cannot_tells
are the known within-file-boundary artifact for cross-file claims.
**Mislabeled leads:** none. The two `:22-23` leads are two sentences sharing
one span, correctly split.
**carry_context.md:** subagent measured 792; matches synthesis.
