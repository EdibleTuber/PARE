import sqlite3
import stat
from pathlib import Path

import pytest

from agent_core.capture import CaptureRecord, CaptureStore
from pare.capture_store import CaptureStoreManager


def _mgr(tmp_path):
    return CaptureStoreManager(marker=".pare", home=tmp_path / "home",
                               xdg_state=tmp_path / "state")


def test_project_store_is_cached_and_gitignored(tmp_path):
    proj = tmp_path / "home" / "work" / "acme"
    (proj / ".pare").mkdir(parents=True)
    mgr = _mgr(tmp_path)
    s1 = mgr.resolve(str(proj / "src"), "c1")
    s2 = mgr.resolve(str(proj), "c1")
    assert s1 is s2  # same resolved root -> one cached store
    gi = proj / ".pare" / ".gitignore"
    assert gi.read_text().strip() == "*"
    assert stat.S_IMODE((proj / ".pare").stat().st_mode) == 0o700
    mgr.close_all()


def test_outside_project_uses_xdg_fallback_keyed_by_channel(tmp_path):
    mgr = _mgr(tmp_path)
    store = mgr.resolve(str(tmp_path / "elsewhere"), "cli-xyz")
    assert (tmp_path / "state") in Path(mgr.last_db_path).parents
    assert "cli-xyz" in Path(mgr.last_db_path).name
    mgr.close_all()


def test_none_cwd_does_not_crash(tmp_path):
    mgr = _mgr(tmp_path)
    store = mgr.resolve(None, "c1")  # falls back to os.getcwd() internally
    assert store is not None
    mgr.close_all()


def test_contended_lock_raises_and_does_not_leak_store(tmp_path):
    """A second manager on the same project can't take the advisory lock; it
    must raise RuntimeError AND not cache/leak the store it opened."""
    proj = tmp_path / "home" / "work" / "acme"
    (proj / ".pare").mkdir(parents=True)
    holder = _mgr(tmp_path)
    holder.resolve(str(proj), "c1")           # takes the flock
    contender = _mgr(tmp_path)
    with pytest.raises(RuntimeError):
        contender.resolve(str(proj), "c2")
    # the store opened before the failed lock must not be retained (leak-free)
    assert contender._cache == {}
    holder.close_all()


async def test_write_async_delegates_to_store_and_persists(tmp_path):
    """write_async's public contract (agent_core 1.11.0): it delegates to
    CaptureStore.write on the store's own writer thread. close_all()'s
    cascade to store.close() does a bounded drain, so once it returns the
    record must be durably committed -- verified here by reopening the same
    db_path as a fresh CaptureStore and reading the row back. Replaces the
    Task 3-era coverage that asserted on this manager's own
    _writer_thread/_writer_queue, which no longer exist."""
    proj = tmp_path / "home" / "work" / "acme"
    (proj / ".pare").mkdir(parents=True)
    mgr = _mgr(tmp_path)
    mgr.resolve(str(proj), "c1")
    db_path = mgr.last_db_path
    record = CaptureRecord(
        worker="pane:sent", tool="tmux", session_id="s1", launch_ts=0.0,
        summary="hi", body="hello world", rows=1, addrs=[],
    )
    await mgr.write_async(db_path, record)
    mgr.close_all()

    reopened = CaptureStore.open(db_path)
    try:
        rows = reopened.recent(limit=5)
        assert any(r["summary"] == "hi" for r in rows)
    finally:
        reopened.close()


async def test_write_async_before_resolve_raises(tmp_path):
    """write_async requires resolve() to have opened (and cached) the store
    first -- there is no implicit open-on-write, unlike the Task 3 writer
    thread, which opened its own connection lazily on first use."""
    mgr = _mgr(tmp_path)
    record = CaptureRecord(
        worker="pane:sent", tool="tmux", session_id=None, launch_ts=0.0,
        summary="x", body="y", rows=1, addrs=[],
    )
    with pytest.raises(RuntimeError, match="write_async before resolve"):
        await mgr.write_async(tmp_path / "never-resolved.db", record)


async def test_write_async_propagates_write_failure(tmp_path):
    """Spec R4 ("a write that fails must not be silent"): write_async must
    surface a failed commit to ITS OWN caller, not just enqueue-and-forget.
    Regression guard for fix-round-1: store.write() alone returns once the
    record is queued, not once committed (agent_core capture/store.py:
    191-208), so a write_async that only awaited store.write() would never
    see the writer thread's INSERT exception -- _pane_activity_worker's
    try/except (pare/agent.py) would never bump
    pane_activity_write_failures. write_async must instead await
    store.get(ref) so the pending-writes future's exception propagates."""
    proj = tmp_path / "home" / "work" / "acme"
    (proj / ".pare").mkdir(parents=True)
    mgr = _mgr(tmp_path)
    mgr.resolve(str(proj), "c1")
    db_path = mgr.last_db_path
    store = mgr._cache[db_path]

    def _boom(conn, ref, record):
        raise sqlite3.OperationalError("simulated disk failure")

    store._insert_record = _boom  # instance-level override of the writer-thread's insert

    record = CaptureRecord(
        worker="pane:sent", tool="tmux", session_id=None, launch_ts=0.0,
        summary="x", body="y", rows=1, addrs=[],
    )
    with pytest.raises(sqlite3.OperationalError):
        await mgr.write_async(db_path, record)
    mgr.close_all()


# --- Q12: unbounded retention of per-channel stores ----------------------

def _writer_threads() -> int:
    import threading
    return sum(1 for t in threading.enumerate() if t.name == "capture-store-writer")


def test_resolving_many_channels_outside_a_project_does_not_grow_without_bound(tmp_path):
    """Q12. Outside a project the capture db is keyed per CHANNEL, not per
    root (`agent_core/capture/project.py:19`), and `pare/cli.py` mints a
    fresh channel id per launch. Each resolve opened a store, each
    disk-backed store starts its own `capture-store-writer` thread with its
    own sqlite connection, and the manager's cache had no eviction, no
    ceiling and no TTL -- so a long-lived daemon retained a thread, a
    connection and a db file for every `pare-cli` launch it had ever
    served.

    ASSERTS THE RELATIONSHIP, NOT A TUNED NUMBER, as the row prescribes:
    the live writer-thread count must not grow with N. It is checked
    against the count BEFORE the loop, so an unrelated thread belonging to
    another test cannot make this pass or fail by accident.
    """
    mgr = CaptureStoreManager(marker=".pare", home=tmp_path / "home",
                              xdg_state=tmp_path / "xdg")
    (tmp_path / "home").mkdir(parents=True, exist_ok=True)
    cwd = tmp_path / "home" / "nowhere"      # no .pare marker anywhere up to home
    cwd.mkdir(parents=True, exist_ok=True)

    before = _writer_threads()
    paths = set()
    try:
        for i in range(40):
            mgr.resolve(str(cwd), f"cli-2026-{i:04d}")
            paths.add(mgr.last_db_path)

        assert len(paths) == 40, (
            "sanity: these channels must resolve to DISTINCT db paths, or "
            "this test is not exercising the growth it exists to bound"
        )
        grew_by = _writer_threads() - before
        assert grew_by < 40, (
            f"the daemon retained {grew_by} writer threads for 40 channel "
            "launches -- retention is still unbounded"
        )
        assert len(mgr._cache) < 40, f"cache holds {len(mgr._cache)} of 40 stores"
    finally:
        mgr.close_all()


def test_a_project_store_is_never_evicted(tmp_path):
    """Project stores hold an advisory flock for the process lifetime
    (`_take_lock`, held in `self._locks`), so evicting one would drop the
    guard that makes a second daemon fail loudly. Every channel inside a
    project collapses to one db_path anyway, so there is nothing to bound."""
    home = tmp_path / "home"
    proj = home / "proj"
    (proj / ".pare").mkdir(parents=True)
    mgr = CaptureStoreManager(marker=".pare", home=home, xdg_state=tmp_path / "xdg")
    try:
        first = mgr.resolve(str(proj), "tui-0000")
        for i in range(40):
            mgr.resolve(str(proj), f"cli-2026-{i:04d}")
        assert mgr.resolve(str(proj), "tui-9999") is first, (
            "the project store was replaced or evicted"
        )
    finally:
        mgr.close_all()


def test_a_write_still_lands_after_its_store_was_evicted(tmp_path):
    """THE HAZARD THE FIX INTRODUCES, pinned.

    `write_async` looked the store up in the cache and raised
    `RuntimeError("write_async before resolve")` on a miss. With eviction
    that guard would start firing for a legitimate sequence -- resolve a
    channel, serve many others, then write to the first -- turning a leak
    into a lost write. The guard still exists for genuine misuse (a path
    never resolved at all), but an EVICTED path must be reopened and
    written, not rejected.
    """
    import asyncio

    from agent_core.capture import CaptureRecord

    mgr = CaptureStoreManager(marker=".pare", home=tmp_path / "home",
                              xdg_state=tmp_path / "xdg")
    (tmp_path / "home").mkdir(parents=True, exist_ok=True)
    cwd = tmp_path / "home" / "nowhere"
    cwd.mkdir(parents=True, exist_ok=True)
    try:
        mgr.resolve(str(cwd), "cli-first")
        victim = mgr.last_db_path
        for i in range(40):
            mgr.resolve(str(cwd), f"cli-2026-{i:04d}")
        assert victim not in mgr._cache, "sanity: the first store was not evicted"

        rec = CaptureRecord(worker="w", tool="t", session_id="s",
                            launch_ts=0.0, summary="sum", body="hello",
                            rows=1, addrs=[])
        asyncio.run(mgr.write_async(victim, rec))

        store = mgr.resolve(str(cwd), "cli-first")
        assert store.recent(limit=1), "the write did not land"
    finally:
        mgr.close_all()


def test_write_async_still_rejects_a_path_that_was_never_resolved(tmp_path):
    """The eviction fallback must not become a blanket 'open anything'."""
    import asyncio

    import pytest
    from agent_core.capture import CaptureRecord

    mgr = CaptureStoreManager(marker=".pare", home=tmp_path / "home",
                              xdg_state=tmp_path / "xdg")
    try:
        with pytest.raises(RuntimeError, match="before resolve"):
            asyncio.run(mgr.write_async(
                tmp_path / "never" / "resolved.db",
                CaptureRecord(worker="w", tool="t", session_id="s",
                              launch_ts=0.0, summary="s", body="x",
                              rows=1, addrs=[]),
            ))
    finally:
        mgr.close_all()
