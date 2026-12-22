"""The daemon heartbeat — §8.2.

The beat exists to reveal a wedged daemon, so the tests that matter are about
what makes it STOP, and about it never being mistaken for a different daemon's.
"""
from __future__ import annotations

import json

import pytest

from pare.heartbeat import HEARTBEAT_WORKBENCH, Heartbeat


class _FakeClient:
    """Records calls. Not a stand-in for ArcticBase's behaviour -- the real
    round-trip is covered against a live instance in test_heartbeat_live.py."""

    def __init__(self, fail=False):
        self.fail = fail
        self.workbenches = []
        self.writes = []

    def ensure_workbench(self, slug, title):
        self.workbenches.append(slug)
        return True

    def upsert(self, slug, *, kind, title, content):
        if self.fail:
            raise RuntimeError("workbench host is down")
        self.writes.append({"slug": slug, "kind": kind, "title": title,
                            "content": content})
        return "obj_fake"


def _payload(client, i=-1):
    return json.loads(client.writes[i]["content"])


def test_the_beat_goes_to_the_dedicated_workbench_never_a_project():
    """§8.2: put_object_content appends an audit row per call with no rotation.
    A 60s beat in a project's workbench would make its audit trail -- the record
    you want after a bricked target -- mostly heartbeat noise."""
    c = _FakeClient()
    Heartbeat(c, boot_id="b1").beat(active_slug="some-project-1a2b3c4d")
    assert c.writes[0]["slug"] == HEARTBEAT_WORKBENCH
    assert HEARTBEAT_WORKBENCH != "some-project-1a2b3c4d"


def test_the_beat_carries_the_boot_id_and_the_active_slug():
    """A restarted or differently-scoped daemon must be visible, not continuous."""
    c = _FakeClient()
    Heartbeat(c, boot_id="boot-abc").beat(active_slug="proj-1a2b3c4d")
    p = _payload(c)
    assert p["boot_id"] == "boot-abc"
    assert p["active_slug"] == "proj-1a2b3c4d"


def test_the_boot_id_is_stable_across_beats_but_differs_per_daemon():
    a, b = Heartbeat(_FakeClient()), Heartbeat(_FakeClient())
    assert a.boot_id == a.boot_id
    assert a.boot_id != b.boot_id


def test_the_beat_timestamp_is_utc_and_iso():
    c = _FakeClient()
    Heartbeat(c, boot_id="b").beat(active_slug="p-1a2b3c4d")
    ts = _payload(c)["ts"]
    assert ts.endswith("Z") or "+00:00" in ts


def test_a_beat_with_no_active_project_still_reports_liveness():
    """The daemon can be perfectly alive outside a project. That must not look
    like a dead daemon -- it is a different fact."""
    c = _FakeClient()
    Heartbeat(c, boot_id="b").beat(active_slug=None)
    p = _payload(c)
    assert p["active_slug"] is None
    assert p["boot_id"] == "b"


def test_the_beat_records_the_worker_fleet_when_given_one():
    c = _FakeClient()
    Heartbeat(c, boot_id="b").beat(active_slug=None, workers={"frida": True, "mitm": False})
    assert _payload(c)["workers"] == {"frida": True, "mitm": False}


def test_a_failing_workbench_host_does_not_propagate():
    """A beat that raises would kill the sweep loop it rides on, taking worker
    liveness down with it -- the heartbeat must never be the thing that breaks
    the daemon it reports on."""
    hb = Heartbeat(_FakeClient(fail=True), boot_id="b")
    hb.beat(active_slug=None)          # must not raise
    assert hb.last_error is not None


def test_the_workbench_is_ensured_once_not_on_every_beat():
    """1440 beats a day; ensure_workbench is a GET plus maybe a POST each time."""
    c = _FakeClient()
    hb = Heartbeat(c, boot_id="b")
    for _ in range(5):
        hb.beat(active_slug=None)
    assert c.workbenches == [HEARTBEAT_WORKBENCH]
    assert len(c.writes) == 5


# --- W19: one slug for a daemon designed to serve several projects --------

def test_the_beat_reports_every_live_project_not_just_the_last_one():
    """W19. `active_slug` is derived from `last_db_path`, a plain instance
    attribute assigned on EVERY resolution by EVERY channel -- so for a
    daemon serving P1 and P2 the beat reports whichever had a turn most
    recently, and an operator reading a status surface cannot tell "the
    daemon serves P2" from "the daemon serves P1 and P2, and P2 went last".

    The contrast is the diagnostic and it is fourteen lines away in the same
    file: the per-turn store is deliberately a ContextVar "so concurrent
    channels on the one daemon never see each other's store", while the
    project IDENTITY -- which answers the same "whose turn is this"
    question -- is deliberately global. One of those two models has to be
    wrong for a multi-project daemon, and the capture-store module docstring
    says multi-project is the designed-for case.

    `active_slug` is KEPT and unchanged, because it is honestly named and
    something may read it; the fix is the additive `active_slugs`.
    """
    c = _FakeClient()
    Heartbeat(c, boot_id="b1").beat(active_slug="p2-1a2b3c4d",
                                    active_slugs=["p1-aaaabbbb", "p2-1a2b3c4d"])

    assert _payload(c)["active_slugs"] == ["p1-aaaabbbb", "p2-1a2b3c4d"]
    # and the single field keeps its old meaning, unchanged
    assert _payload(c)["active_slug"] == "p2-1a2b3c4d"


def test_an_older_caller_still_gets_a_usable_active_slugs():
    """The additive half must not become required, and absent it must
    DEGRADE to the single slug rather than to an empty list -- so a reader
    can always use `active_slugs` and never has to special-case the older
    shape.

    `beat` runs inside the worker sweep loop and its own docstring says it
    never raises, because an exception there would take worker liveness down
    with it, so a caller that has not been updated has to keep working.

    CAUGHT BY MUTATION TESTING, TWICE. The first version asserted
    `beat(...) is not None`, true of every implementation. The second tried
    to string-match the rendered JSON and got the escaping wrong, so it also
    passed against the mutant. This one parses the payload with the
    `_payload` helper that was already in this file -- which is what both
    earlier attempts should have used.
    """
    c = _FakeClient()
    Heartbeat(c, boot_id="b1").beat(active_slug="solo-1a2b3c4d")

    assert _payload(c)["active_slugs"] == ["solo-1a2b3c4d"], (
        "active_slugs must degrade to the single slug, not to an empty list"
    )


def test_a_daemon_serving_nothing_reports_no_slugs():
    """The other side of the degradation: `None` must not become `[None]`,
    which a status surface would render as a project named "None". A daemon
    serving no project is a real state -- it is why `_active_slug` returns
    None at all."""
    c = _FakeClient()
    Heartbeat(c, boot_id="b1").beat(active_slug=None)

    assert _payload(c)["active_slugs"] == []
    assert _payload(c)["active_slug"] is None


def test_beat_never_raises_even_for_a_malformed_active_slugs():
    """`beat`'s docstring promises it never raises, and W19's own change
    weakened that without noticing.

    Before W19 the payload was built from literals and dict lookups, none of
    which can raise, so the promise held even though the payload is
    constructed OUTSIDE the `try`. W19 added `list(active_slugs)` there -- a
    call that raises TypeError on a non-iterable -- so a bad argument now
    escaped the guard entirely.

    Found by re-reading the whole docstring while fixing W4, which is the
    point of reading the block rather than the cited line: the false
    sentence W4 was filed for and the hole W19 had just opened were four
    lines apart.

    Not reachable from `PareAgent._active_slugs`, which always returns a
    list. Asserted anyway, because "never raises" is a contract the sweep
    loop is written against and a contract is not conditional on its
    current callers.
    """
    c = _FakeClient()
    bar = Heartbeat(c, boot_id="b1")

    assert bar.beat(active_slug="p-1a2b3c4d", active_slugs=5) is False, (
        "a malformed active_slugs must be reported as a failed beat, not "
        "raised at the sweep loop"
    )
    assert bar.last_error, "the failure was swallowed without a reason"
