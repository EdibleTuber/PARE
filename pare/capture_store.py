"""Per-project capture store manager for the PARE daemon.

The daemon is one long-lived process that many CLI launches attach to. Each
launch stamps its os.getcwd() onto every message (see pare/cli.py); this
manager resolves that cwd to a project store (git-style .pare/ walk-up, $HOME
ceiling, XDG fallback outside a project), opens it once, caches it per resolved
root, writes a .pare/.gitignore, and holds an advisory lock so a second daemon
on the same project fails loudly instead of racing FTS writes.

Off-event-loop capture writes (see write_async) are now owned by
agent_core.CaptureStore itself (agent_core 1.11.0): each disk-backed store
opens its own writer thread with its own sqlite connection, so this manager
no longer needs a writer thread of its own -- it just awaits store.write().
"""
from __future__ import annotations

import fcntl
import logging
import os
from pathlib import Path
from typing import IO

from agent_core.capture import CaptureRecord, CaptureStore, resolve_capture_db

logger = logging.getLogger(__name__)


class CaptureStoreManager:
    def __init__(self, *, marker: str | None, home: Path, xdg_state: Path) -> None:
        self._marker = marker
        self._home = Path(home)
        self._xdg_state = Path(xdg_state)
        self._cache: dict[Path, CaptureStore] = {}
        self._locks: dict[Path, IO[str]] = {}
        # Q12 bookkeeping. `_project_paths` marks entries exempt from the
        # non-project ceiling; `_evicted` remembers paths that WERE resolved
        # and were later closed, so `write_async` can tell an evicted path
        # (reopen it) from one nobody ever resolved (a programming mistake,
        # which still raises).
        self._project_paths: set[Path] = set()
        self._evicted: set[Path] = set()
        self.last_db_path: Path | None = None
        # Recorded BESIDE last_db_path because the two are only meaningful
        # together: a non-project fallback db is a perfectly real path, so a
        # caller holding the path alone cannot tell whether a project was
        # served. W27 is what that cost -- `_active_slug` read the path,
        # found it non-None, and reported a project that did not exist.
        self.last_db_is_project: bool = False

    # Q12: the ceiling on NON-PROJECT stores.
    #
    # Outside a project the db is keyed per CHANNEL, not per root
    # (`agent_core/capture/project.py:19`), and `pare/cli.py` mints a fresh
    # channel id per launch. Each resolve therefore opened a NEW store, and
    # each disk-backed store starts its own `capture-store-writer` thread
    # with its own sqlite connection. The cache had no eviction, no ceiling
    # and no TTL, so a daemon with `Restart=always` retained a thread, a
    # connection and a db file for every `pare-cli` launch it had ever
    # served. MEASURED before this fix: 20 launches from a marker-less cwd
    # gave 20 cache entries, 20 writer threads and 20 db files.
    #
    # A small number rather than a tuned one: these stores exist to serve
    # the handful of launches currently attached, and a channel that goes
    # quiet has no further writes. PROJECT stores are exempt and never
    # evicted -- they hold the advisory flock that makes a second daemon
    # fail loudly, and every channel under one root collapses to a single
    # db_path anyway, so there is nothing there to bound. The TEST asserts
    # the RELATIONSHIP (thread count does not grow with N) rather than this
    # constant, so retuning it cannot silently un-fix the finding.
    _MAX_NON_PROJECT_STORES = 8

    def resolve_db_path(self, cwd: str | None, channel_id: str) -> Path:
        """Pure resolution of cwd -> db_path, with no I/O beyond the marker
        walk-up's stat() calls -- no store is opened. Used by callers (e.g.
        PareAgent.handle_other) that need to know WHERE a write will land
        without paying to open a main-thread connection there, most notably
        when the actual write is going to happen on write_async's dedicated
        thread instead. Shares resolve()'s exact logic (same pure function,
        same inputs) so the two can never disagree on a given (cwd,
        channel_id)."""
        base = Path(cwd) if cwd else Path(os.getcwd())
        db_path, _is_project = resolve_capture_db(
            base, self._marker, home=self._home, xdg_state=self._xdg_state,
            channel_id=channel_id,
        )
        return Path(db_path).resolve()

    def resolve(self, cwd: str | None, channel_id: str) -> CaptureStore:
        base = Path(cwd) if cwd else Path(os.getcwd())
        db_path, is_project = resolve_capture_db(
            base, self._marker, home=self._home, xdg_state=self._xdg_state,
            channel_id=channel_id,
        )
        db_path = Path(db_path).resolve()
        self.last_db_path = db_path
        self.last_db_is_project = is_project
        cached = self._cache.get(db_path)
        if cached is not None:
            # Move to the end so insertion order is LRU, not open order:
            # a channel still in use must not be evicted ahead of one that
            # has gone quiet.
            self._cache[db_path] = self._cache.pop(db_path)
            return cached
        store = CaptureStore.open(db_path)          # 0o700 dir / 0o600 db (Plan 1)
        pare_dir = db_path.parent
        try:
            if is_project:
                self._write_gitignore(pare_dir)
                self._take_lock(pare_dir)
        except Exception:
            store.close()  # don't leak the handle if gitignore/lock fails (e.g. lock contested)
            raise
        self._cache[db_path] = store
        if is_project:
            self._project_paths.add(db_path)
        else:
            self._evict_non_project_overflow(keep=db_path)
        return store

    def _evict_non_project_overflow(self, *, keep: Path) -> None:
        """Close the oldest non-project stores past the ceiling.

        Insertion order in `_cache` is the eviction order: a dict preserves
        it, and `resolve` re-inserts on a cache HIT (see there), so the
        order is least-recently-used rather than merely oldest-opened.

        `keep` is the store `resolve` is about to hand back, which must
        never be the victim however full the cache is -- evicting it would
        return a closed store to the caller.

        `CaptureStore.close()` puts a shutdown sentinel on the writer queue
        and joins the thread (`agent_core/capture/store.py:259-268`), so
        rows already enqueued are drained before the connection closes. A
        write that arrives AFTER eviction is handled by `write_async`,
        which reopens an evicted path rather than raising.
        """
        victims = [
            p for p in self._cache
            if p not in self._project_paths and p != keep
        ]
        overflow = len(victims) + 1 - self._MAX_NON_PROJECT_STORES
        for path in victims[:max(0, overflow)]:
            store = self._cache.pop(path)
            self._evicted.add(path)
            try:
                store.close()
            except Exception:
                logger.warning("capture store %s failed to close on eviction",
                               path, exc_info=True)

    @staticmethod
    def _write_gitignore(pare_dir: Path) -> None:
        gi = pare_dir / ".gitignore"
        if not gi.exists():
            gi.write_text("*\n")
            gi.chmod(0o600)

    def _take_lock(self, pare_dir: Path) -> None:
        lock_path = pare_dir / "daemon.lock"
        fh = open(lock_path, "w")
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            fh.close()
            raise RuntimeError(
                f"another PARE daemon holds {lock_path}; refusing to share a "
                f"capture store (set a different project dir or stop the other daemon)"
            ) from exc
        self._locks[pare_dir] = fh  # held for process lifetime

    async def write_async(self, db_path: Path, record: CaptureRecord) -> None:
        """Delegate to the store's own writer thread (agent_core 1.11.0),
        and wait for the write to actually COMMIT before returning.

        Task 3's per-manager writer thread is gone: one writer per store now,
        owned by agent_core.CaptureStore, so a manager holding N stores has
        N writer threads (one per db_path), not one thread with N connections.
        That's the correct pattern -- a store owns its connection, so the
        thread that writes to it must too. See
        docs/superpowers/specs/2026-09-19-on-loop-capture-write-design.md D3.

        store.write() itself only enqueues the row and returns `ref`
        immediately (agent_core capture/store.py:191-208) -- it does NOT wait
        for the writer thread's INSERT to commit. Task 3's contract (spec
        R4: "a write that fails must not be silent") requires this method to
        surface a failed write to its caller (_pane_activity_worker's
        try/except), which only works if this coroutine doesn't return until
        the commit (or its failure) has actually happened. store.get(ref)
        awaits exactly that: the pending-writes future for `ref`, which the
        writer thread resolves (with an exception, if the INSERT raised)
        once the row is committed (agent_core capture/store.py:210-214). The
        extra indexed SELECT this costs is cheap relative to a silently
        dropped write, and none of it blocks the event loop -- the future is
        set from the writer thread via call_soon_threadsafe.
        """
        store = self._cache.get(db_path)
        if store is None:
            if db_path not in self._evicted:
                raise RuntimeError(f"write_async before resolve for {db_path}")
            # Q12: this path WAS resolved and was then evicted by the
            # non-project ceiling. The guard above exists to catch a
            # programming mistake -- writing to a path nobody resolved --
            # and must not turn a bounded cache into a lost write. Reopen
            # and cache it; it becomes the most recent entry, so it will
            # not be evicted again before this write lands.
            store = CaptureStore.open(db_path)
            self._cache[db_path] = store
            self._evicted.discard(db_path)
            self._evict_non_project_overflow(keep=db_path)
        ref = await store.write(record)   # returns once enqueued, not once committed
        await store.get(ref)              # awaits the pending-writes future -> commit (or raises)

    def project_db_paths(self) -> list[Path]:
        """Every PROJECT store currently open, for reporting (W19).

        Public because the heartbeat needs it: `last_db_path` answers "which
        project went last", and for a daemon built to serve several at once
        that is not the same question as "which projects are being served".

        Project paths only -- `_project_paths` already excludes the
        non-project fallback stores, which are keyed per channel and name
        PARE's own state directory rather than any project (the mistake W27
        was). Returned sorted so a status surface does not reorder between
        beats for no reason; `_cache` order is LRU and would.
        """
        return sorted(p for p in self._cache if p in self._project_paths)

    def close_all(self) -> None:
        for store in self._cache.values():
            store.close()
        self._cache.clear()
        for fh in self._locks.values():
            try:
                fh.close()
            except Exception:
                pass
        self._locks.clear()
