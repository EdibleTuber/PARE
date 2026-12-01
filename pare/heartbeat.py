"""The daemon heartbeat — liveness the bench can see.

Spec: docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md §8.2.

The Pi at the bench needs to distinguish a daemon that is working from one that
is wedged, and those look identical from a page that can only see its own
failure to fetch. A beat that stops is the signal.

Three constraints follow from what the beat is FOR:

* **It rides the sweep.** A beat on its own timer keeps ticking through a wedged
  daemon, which is the state it exists to reveal. `beat()` is therefore called by
  the task that has just completed a worker sweep, and not called at all when
  that sweep failed -- see `agent.py`. This module deliberately owns no timer.
* **It goes in its own workbench.** `put_object_content` appends an `audit.jsonl`
  row on every call, there is no rotation anywhere, and `read_audit` reads the
  whole file. Measured at 206 bytes a row, a 60s beat writes ~289 KiB/day. In a
  project's workbench that would bury the audit trail you actually want after a
  bricked target under a day's worth of "still alive".
* **It carries a boot id.** A restarted daemon that reused the same object would
  look continuous. The boot id changes when the process does, so "it has been up
  the whole time" is a checkable claim rather than an assumption.

`beat()` is synchronous because the client is. The caller runs it off the event
loop (`asyncio.to_thread`) -- a blocking urllib call in the daemon's loop would
stall every channel for the request timeout on each beat.
"""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

# Never a project's workbench. See the module docstring.
HEARTBEAT_WORKBENCH = "pare-daemon-status"
HEARTBEAT_TITLE = "heartbeat"

# §8.2: beat at 60s, stale at 3 minutes. The staleness bound is published in the
# payload rather than hard-coded into the reader, so the Pi's status page and the
# daemon cannot disagree about what "stale" means.
BEAT_INTERVAL_SECONDS = 60.0
STALE_AFTER_SECONDS = 180.0


class Heartbeat:
    def __init__(self, client: Any, *, boot_id: str | None = None,
                 workbench: str = HEARTBEAT_WORKBENCH) -> None:
        self._client = client
        self._workbench = workbench
        self.boot_id = boot_id or uuid.uuid4().hex[:12]
        self.last_error: str | None = None
        self.last_beat_at: str | None = None
        self._ensured = False

    def beat(self, *, active_slug: str | None,
             active_slugs: list[str] | None = None,
             workers: dict[str, bool] | None = None) -> bool:
        """Write one beat. Returns whether it landed; never raises.

        Never raises because the `try` below wraps everything this method
        does -- building the payload as well as the conditional
        `ensure_workbench` and the `upsert` -- and its handler records
        `last_error`, resets `_ensured` so the next beat re-ensures, and
        returns False. That in-file guard is the whole of the guarantee, and
        it is what a caller may rely on.

        The guarantee is NOT load-bearing for the daemon's survival, which an
        earlier version of this docstring claimed: it said an exception here
        "would take worker liveness down with it". It would not. The call
        site wraps `beat` in its own belt-and-braces `except Exception`, and
        the sweep loop body wraps that in a catch-all which logs and probes
        again on the next interval. MEASURED: with `beat` raising,
        `_sweep_and_beat` still returns True and probing continues. Only
        CancelledError stops the loop, which is the shutdown path.

        So this is defence in depth, not the last line of it -- stated
        accurately because "the daemon dies otherwise" is the kind of reason
        that makes a later reader afraid to touch correct code.
        """
        # THE PAYLOAD IS BUILT INSIDE THE TRY, and it has to be. For a long
        # time everything here was literals and dict lookups, which cannot
        # raise, so "never raises" held even with the construction outside
        # the guard. W19 added `list(active_slugs)` -- a call that raises
        # TypeError on a non-iterable -- and quietly moved a raise outside
        # the only thing protecting callers. Keeping the construction in
        # here means the guarantee does not depend on every future field
        # being raise-free.
        try:
            now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
            payload = {
                "boot_id": self.boot_id,
                # W19: `active_slug` is the most recently served project and is
                # KEPT unchanged -- it is honestly named and something may read
                # it. What it cannot do is answer the question an operator
                # actually has of a daemon built to serve several projects at
                # once: WHICH ones. It is derived from a single
                # last-writer-wins field, so "the daemon serves P2" and "the
                # daemon serves P1 and P2, and P2 went last" are
                # indistinguishable in it.
                #
                # `active_slugs` is therefore additive rather than a
                # replacement, and OPTIONAL: `beat` runs inside the worker
                # sweep loop and must never raise, so a caller that has not
                # been updated has to keep working. Absent, it degrades to the
                # single slug rather than to an empty list, so a reader can
                # always use it and never has to special-case the older shape.
                "active_slug": active_slug,
                "active_slugs": (
                    list(active_slugs) if active_slugs is not None
                    else ([active_slug] if active_slug else [])
                ),
                "ts": now,
                "workers": workers or {},
                "beat_interval_seconds": BEAT_INTERVAL_SECONDS,
                "stale_after_seconds": STALE_AFTER_SECONDS,
            }
            if not self._ensured:
                self._client.ensure_workbench(self._workbench, "PARE daemon status")
                self._ensured = True
            self._client.upsert(self._workbench, kind="file",
                                title=HEARTBEAT_TITLE,
                                content=json.dumps(payload, indent=2, sort_keys=True))
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            # Re-ensure next time: the workbench may be gone (a restarted
            # ArcticBase with a fresh data dir), not merely unreachable.
            self._ensured = False
            return False
        self.last_error = None
        self.last_beat_at = now
        return True
