"""W27 regression — `_active_slug`'s documented `None` must actually occur.

THE CONTRACT. `pare/agent.py` `_active_slug`: "The project the daemon most
recently served, **or None outside one**." Its stated rationale is that "a
daemon serving no project is a different fact from a dead daemon, and must
not be reported as one" -- so the `None` exists specifically to keep the
no-project case legible, and the code defeated it exactly there.

THE CHAIN, as filed, every link in PARE or its library:

1. `agent_core/capture/project.py` -- with no marker found walking up from
   the channel's cwd, `resolve_capture_db` returns
   `(<xdg_state>/captures/<channel>.db, False)`, the second value being
   `is_project`.
2. `pare/capture_store.py` -- `resolve()` set `self.last_db_path`
   UNCONDITIONALLY, before the `if is_project:` branch, so the non-project
   fallback was recorded exactly like a real project's. The information
   needed to answer correctly was DISCARDED one line too early.
3. `_active_slug` read `last_db_path`, found it non-None, skipped its
   `return None`, and called `read_or_create_slug(<xdg_state>/captures)`.
4. `pare/project_slug.py` `derive_slug` is PERMISSIVE -- it sanitises
   `resolved.name` and appends a hash -- so for `<xdg_state>` it yields
   `pare-<hash>`, which `ARCTIC_BASE_SLUG_RE.fullmatch` ACCEPTS. It does
   not raise, so `_active_slug`'s `except Exception -> None` never fired.

TWO DISTINCT CONSEQUENCES, so two distinct tests. A daemon serving no
project published a plausible-looking project named after PARE's own state
directory, identically for every non-project channel; and evaluating a
READ-SHAPED accessor CREATED a file on disk, because `read_or_create_slug`
writes on a miss (`os.open(..., O_CREAT | O_EXCL, 0o600)`).

RULE 19 ("best-effort by design") was checked and does not cover this: it
excuses imprecision, not a documented return value that cannot occur.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from pare.capture_store import CaptureStoreManager


def _manager(tmp_path: Path) -> CaptureStoreManager:
    """A manager whose $HOME and XDG state both sit under tmp_path, so the
    non-project fallback lands somewhere observable and the operator's real
    state directory is never touched."""
    home = tmp_path / "home"
    state = tmp_path / "state"
    home.mkdir()
    state.mkdir()
    return CaptureStoreManager(marker=".pare", home=home, xdg_state=state)


class _Agent:
    """Just enough PareAgent to call the real `_active_slug` unbound."""

    def __init__(self, stores):
        self._capture_stores = stores


def _active_slug(stores):
    from pare.agent import PareAgent
    return PareAgent._active_slug(_Agent(stores))


def test_outside_a_project_the_active_slug_is_none(tmp_path):
    """The contract, asserted directly. A cwd with no marker anywhere up the
    tree is the case the docstring was written for."""
    stores = _manager(tmp_path)
    cwd = tmp_path / "home" / "nowhere"
    cwd.mkdir()
    stores.resolve(str(cwd), "chan-1")

    assert _active_slug(stores) is None, (
        "a daemon serving no project reported a project: "
        f"{_active_slug(stores)!r}")


def test_evaluating_the_active_slug_creates_no_file(tmp_path):
    """The second consequence, which is independent of the first: a
    read-shaped accessor must not mutate the filesystem. Asserted as a
    RELATIONSHIP -- the set of files under the state dir is unchanged across
    the call -- rather than by naming the file, so it still holds if the
    slug file is ever renamed or relocated.
    """
    stores = _manager(tmp_path)
    cwd = tmp_path / "home" / "nowhere"
    cwd.mkdir()
    stores.resolve(str(cwd), "chan-1")

    state = tmp_path / "state"
    before = {p.relative_to(state) for p in state.rglob("*")}
    _active_slug(stores)
    after = {p.relative_to(state) for p in state.rglob("*")}

    assert after == before, (
        f"reading the active slug created {sorted(after - before)}")


def test_inside_a_project_the_active_slug_is_still_reported(tmp_path):
    """The case the fix must KEEP, so it cannot be "always return None".
    This is the whole purpose of the accessor: a real project IS reported.
    """
    stores = _manager(tmp_path)
    project = tmp_path / "home" / "proj"
    (project / ".pare").mkdir(parents=True)
    stores.resolve(str(project), "chan-1")

    slug = _active_slug(stores)
    assert slug, "a daemon serving a real project reported no project"
    assert "proj" in slug, (
        f"the slug does not name the project it was derived from: {slug!r}")


def test_two_different_non_project_channels_do_not_share_a_fabricated_name(tmp_path):
    """Pins WHY the fabricated value was worse than an ambiguous one, which
    is what makes this rate above W19: pre-fix every non-project channel
    derived the SAME slug, from PARE's own state directory, so the value
    named nothing real and could not even distinguish the channels it was
    reported for. `None` for both is the correct answer and is what this
    asserts; it would fail against any fix that merely made the fabricated
    names distinct.
    """
    stores = _manager(tmp_path)
    for channel in ("chan-1", "chan-2"):
        cwd = tmp_path / "home" / channel
        cwd.mkdir()
        stores.resolve(str(cwd), channel)
        assert _active_slug(stores) is None
