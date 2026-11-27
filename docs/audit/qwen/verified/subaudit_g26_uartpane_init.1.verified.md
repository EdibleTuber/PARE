# Verified: pare/tui/app.py sub-audit, GROUPS G2 + G6 (_build_uart_pane, PareTUI.__init__)

- Repo: PARE, `main`, HEAD `7084a96`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, exit 0,
  **375 seconds**. Read-receipt `INDEX.md wc -l = 161` — **correct**.
- Leads: **32** (G2 27, G6 5). This dispatch closed the sub-audit.
- Outcome: **32 of 32 settled. W31 [W][Low] filed by synthesis; W32 [W][Low]
  filed on a gap the DISPATCH caught in synthesis's own adjudication. The
  dispatch marked FOUR true claims CONTRADICTED.**

## The four CONTRADICTED verdicts are all wrong, and one mistake produced them

It marked R2.1-R2.4 CONTRADICTED — the docstring's entire description of the
crash `_build_uart_pane`'s construction was changed to avoid. The mistake is a
single misread: it took `uart.py:454` `if self._daemon_session is None: return`
to be a guard against "a session that exists but was never connected".

**It is not. Such a session is not `None`, so the guard does not intercept
it.** The brief had asked for exactly this distinction ("those are different
conditions and the docstring names the second one"), which is why the question
was put that way.

Its own next paragraph then supplies the right answer:

> The crash is avoided by construction: `daemon_session=None` at build time,
> set only after `on_mount` confirms connection (app.py:578).

That is a restatement of R2.4, "gating on an actually established connection
avoids the crash" — the claim it had just marked CONTRADICTED. **Rule 49's
shape for the second consecutive dispatch.**

**The docstring's description is accurate in every part**, re-verified:
`_log_activity` -> `self._daemon_session.send(msg)` ->
`pare/tui/session.py:102-110` `send`, whose body is `await self._conn.send(msg)`
-> `agent_core/client.py:53`
`assert self.writer is not None, "connect() before send()"` — character for
character, message string included.

**And the two protections cover different windows, which is worth stating
because the dispatch collapsed them into one.** The structural gate (`:469`
builds with `daemon_session=None`; `:578` attaches only after `:576` sets
`_daemon_connected = True`; `:835` detaches to `None` on disconnect) is what
makes the unconnected-session state unreachable. `uart.py:454` is what keeps
the pre-connect and post-disconnect windows SILENT — and those windows are real
rather than theoretical, because `panes/base.py:96-113` starts the poll timer
in `on_mount` via `:176` `set_interval(interval, self._poll_tick)`, with no
reference to the daemon at all. Remove either and the other does not cover for
it.

## W31 is synthesis-only, and the dispatch walked past it

`app.py:436` cites `_log_activity` at `pare/tui/panes/uart.py:290-312`. It is at
`:444` — about 154 lines off in a 491-line file, with the error-rendering
cluster (`on_error`, `on_attach_error`, `_mark`) now occupying the cited range.

**The dispatch wrote the correct location itself** — its Q1 chain opens
`_log_activity (pare/tui/panes/uart.py:444-480)` — and never compared it with
the number in the sentence it was adjudicating. The brief did not quote the
`:290-312` citation, so this is not a withholding failure; it is a reminder
that a reviewer asked to trace a mechanism will trace the mechanism and not
audit the pointer.

What makes it filable rather than noted is where the stale range lands:
`on_attach_error:294-304`, whose own docstring is about "A failed CONNECT (the
pane never attached)". A reader chasing "session exists but never connected"
arrives at topically adjacent code, finds no `send` and no guard, and can
conclude the mechanism was fixed or that the protection lives in the
connect-failure path. Both are wrong. A dangling range sends the reader back to
grep; this one does not.

## W32: the dispatch caught synthesis crediting a quantifier

The G6 lead was "tests pass a tmp path" (`app.py:353-354`). **Synthesis
adjudicated it CONSISTENT** after grepping, finding
`tests/test_tui_operator_fixes.py:74`'s
`kwargs.setdefault("tui_config_path", tmp_path / ...)`, and stopping. **The
dispatch returned PARTIALLY HOLDS with the reason: `test_tui_app_integration.py`
does not pass it at all.**

Census, run properly afterwards: `test_tui_operator_fixes.py` has 4
constructions and 18 `tui_config_path` mentions; `test_tui_app_integration.py`
has **8 constructions and 0 mentions**, the `_make_auto_spawn_app` helper at
`:465-473` included.

**Escalated from a doc defect to a measured one.** `XDG_CONFIG_HOME` is unset
on this host, so `prefs.py:25-27` resolves to `~/.config/pare/tui.json`; that
file exists (`-rw-------`, 28 bytes) and holds `{"theme": "ansi-light"}`, a
valid built-in theme, so it survives `app.py:869`'s `available_themes` check
and `:875-876` sets `self.theme`. **Those eight apps mount with this
developer's theme while a clean CI runner mounts on Textual's default.**

Not claimed: no test failure is demonstrated. The assertions sampled are on
text and state, not rendered colour, and the suite is green here. The write
path is real but currently suppressed by `watch_theme:881-882`'s
`getattr(self, "_saved_theme", theme)` default, which makes the first theme
change always compare equal — a test changing the theme a SECOND time would
write to the developer's real config. That is the escalation condition, not a
present defect.

This is rule 42's failure mode recurring one session after rule 42 was written,
in a new costume: there was only one assertion, and what went unenumerated was
the SET it ranged over. New rule 50.

## Confirmed, traced end to end

- **`fake=True` reaches the screen**, which was the one claim that would have
  been a real finding if the flag died in transit: `app.py` -> `uart.py:110,118`
  -> `panes/base.py:69,87` `self.fake = fake` -> `widgets/statusbar.py:101-102`
  `if pane.fake: health = "fake"` -> `:105`
  `f"{type(pane).__name__}[{health} cursor={pane.cursor}]"`. `statusbar.py:97-100`
  carries the same rationale the app.py docstring gives, and records that `fake`
  deliberately outranks a `FAIL:` state because "`ok` would read as live
  hardware, which is exactly the lie this flag exists to stop".
- **The spec citation resolves**:
  `docs/superpowers/specs/2026-09-20-bench-integration-design.md:202` is
  `### 5.1 pare-tui env-var wiring`, and it is about this behaviour.
- **Both G6 "only" claims hold under census**: `self.systemd_managed` has
  exactly one behavioural read, `:573`, in the attach-failure branch; every
  other hit is the `LaunchPolicy` field (`:165`, `:209-212`), the parameter
  (`:346`) or `main()`'s wiring (`:942`). `auto_spawn=True` comes only from
  `launch_policy:212`, called only by `main():936`.
- `hardware_endpoint` returns the env value without reading a file, with the
  `workers.yaml` path taken only when the variable is unset.
- `prefs.py:20-27` adds precision app.py's shorthand omits — an empty or
  relative `XDG_CONFIG_HOME` is ignored, per the XDG spec. Documented at the
  authoritative site one call away, so not filed.

## Not claimed

Whether a disconnect that never produces a `DaemonDisconnected` message could
leave a stale session attached and re-open the documented crash. `uart.py:470`
shows the authors reasoned about a race between "crash and `DaemonDisconnected`
reaching the app", and `pare/tui/session.py:123` says the reader task
dispatches it on read error or clean EOF, but no attempt was made to enumerate
socket-death modes that bypass both.
