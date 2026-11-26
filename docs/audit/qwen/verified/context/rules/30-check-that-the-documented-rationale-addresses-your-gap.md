# REUSABLE — check that the documented rationale addresses YOUR gap


Rule 19 says a documented accepted risk is not a finding. The failure mode of
rule 19 is accepting a rationale that is adjacent to the gap rather than on
it. A docstring that admits a limitation earns rule 19 only for the
limitation it actually names.

**Three instances now.** X8: `types.py:376-378` justified `session_guid="pending"`
by citing the spec section for the injection boundary — a different feature
from the audit field it sat on. Q12: `agent_core/capture/project.py:9-10`
documents the per-launch PATH ("a per-launch path under xdg_state keyed by
channel_id") and nothing documents the per-launch RETENTION of a thread and a
connection. W19: `pare/agent.py:323-327` says `_active_slug` is "Best-effort
by design" and then justifies only `None`-versus-dead — not ambiguity among
several simultaneously live projects.

**The test.** Read the rationale and the gap as two sentences, side by side. If
the rationale would still be true after the gap were fixed, it was never a
justification for the gap. All three above pass that test, which is why all
three were filed rather than waived.

**Facts for later steps (step 3c).** The ascent is
`agent_core/capture/project.py:6-20` `resolve_capture_db`: walks `[cwd,
*cwd.parents]` (`:14`), breaks at `$HOME` or filesystem root (`:15`), matches
`(d / marker).is_dir()` (`:17`), returns `d/marker/"capture.db", True` (`:18`)
or the XDG per-channel fallback `(xdg_state/captures/<channel_id>.db, False)`
(`:19-20`). Marker defaults to `.pare` (`pare/config.py:42`). Exactly ONE lock
on the surface: `fcntl.LOCK_EX|LOCK_NB` on `.pare/daemon.lock`
(`pare/capture_store.py:84-87`), second holder gets a `RuntimeError` naming the
path (`:90-93`), handle closed before the raise (`:89`). `resolve()` is
synchronous throughout and called from `_bind_store` (`pare/agent.py:155-161`),
a `@contextmanager` entered at `:534`, `:562`, `:576`. One store per resolved
`db_path`, cached at `:73`, never evicted; `close_all` (`:127-136`) is the only
release and runs once from `ashutdown` (`pare/agent.py:386`, called
synchronously inside the async method's `finally`). Measured costs:
`CaptureStore.open` 12.25ms cold / 0.37ms warm; `close_all` 40ms for 21 healthy
stores; daemon `TimeoutStopUSec=1min 30s`, `Restart=always`, `RestartSec=5`.
