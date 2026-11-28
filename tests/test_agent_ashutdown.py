"""ashutdown must never leave subprocesses or capture stores dangling.

Two failure modes fixed here:
  - worker_manager.close_all() suppresses plain Exception internally but not
    CancelledError; if that propagates, the capture stores below it in
    ashutdown's body never ran.
  - astartup can raise before self.worker_manager is ever assigned (e.g.
    WorkerManager() rejecting a misconfigured pool) -- worker_manager stays
    None, and the mcp_pool it would have wrapped was never closed at all.
"""
import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from pare.agent import PareAgent

pytestmark = pytest.mark.asyncio


async def test_ashutdown_closes_capture_stores_even_if_worker_close_raises_cancelled():
    agent = PareAgent()
    agent.worker_manager = MagicMock()
    # ashutdown stops the liveness probe before closing connections, so a
    # probe cannot fire against a worker being torn down and log a spurious
    # "unreachable" for a shutdown the operator asked for.
    agent.worker_manager.stop_liveness = AsyncMock()
    agent.worker_manager.close_all = AsyncMock(side_effect=asyncio.CancelledError())
    agent._capture_stores = MagicMock()

    with pytest.raises(asyncio.CancelledError):
        await agent.ashutdown()

    agent._capture_stores.close_all.assert_called_once()


async def test_ashutdown_closes_mcp_pool_directly_when_worker_manager_never_built():
    agent = PareAgent()
    agent.worker_manager = None
    agent.mcp_pool = MagicMock()
    agent.mcp_pool.close_all = AsyncMock()
    agent._capture_stores = MagicMock()

    await agent.ashutdown()

    agent.mcp_pool.close_all.assert_awaited_once()
    agent._capture_stores.close_all.assert_called_once()


async def test_ashutdown_still_tears_down_workers_when_the_drain_raises():
    """A1. `ashutdown`'s body had no `except` between its `try` and its
    `finally`. The `await self._drain_pane_activity_queue(timeout=5.0)` sat
    in that bare try, and the drain catches only `asyncio.TimeoutError`
    internally -- so any other exception escaping it propagated out of the
    try, SKIPPING the pane-activity task cancellation and
    `worker_manager.stop_liveness()` / `close_all()`, which can leave worker
    subprocesses running. The `finally` still closed the capture stores, so
    the damage was invisible from the store's point of view.

    Asserts the PROPERTY -- the daemon's teardown steps all ran -- rather
    than an ordering or a call count, so it survives a reordering of the
    body that keeps the guarantee.
    """
    agent = PareAgent()
    agent.worker_manager = MagicMock()
    agent.worker_manager.stop_liveness = AsyncMock()
    agent.worker_manager.close_all = AsyncMock()
    agent._capture_stores = MagicMock()

    # A plain Exception, which is what the drain is NOT guarded against.
    # Deliberately not CancelledError: that must still propagate, and the
    # test below pins it.
    agent._drain_pane_activity_queue = AsyncMock(side_effect=RuntimeError("boom"))

    pane_task = asyncio.create_task(asyncio.sleep(3600))
    agent._pane_activity_task = pane_task
    try:
        await agent.ashutdown()

        agent.worker_manager.stop_liveness.assert_called_once()
        agent.worker_manager.close_all.assert_called_once()
        agent._capture_stores.close_all.assert_called_once()
        assert pane_task.cancelled() or pane_task.done(), (
            "the pane-activity task was left running after shutdown"
        )
    finally:
        pane_task.cancel()


async def test_ashutdown_still_propagates_cancellation_from_the_drain():
    """The other half of A1's fix, so it cannot be 'fixed' by swallowing
    everything. `ashutdown` being cancelled mid-drain must still cancel --
    the row says so explicitly, and a bare `except Exception` leaves that
    intact because CancelledError is a BaseException."""
    agent = PareAgent()
    agent.worker_manager = MagicMock()
    agent.worker_manager.stop_liveness = AsyncMock()
    agent.worker_manager.close_all = AsyncMock()
    agent._capture_stores = MagicMock()
    agent._drain_pane_activity_queue = AsyncMock(side_effect=asyncio.CancelledError())

    with pytest.raises(asyncio.CancelledError):
        await agent.ashutdown()

    # And the capture stores still close, which is what the `finally` is for.
    agent._capture_stores.close_all.assert_called_once()
