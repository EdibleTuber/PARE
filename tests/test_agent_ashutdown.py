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


async def test_ashutdown_tears_down_workers_even_when_cancelled_mid_drain():
    """A1 again, after the `a12` reviewer dispatch found (F2) that the first
    fix did not go far enough.

    Guarding the drain with `except Exception` let a plain exception fall
    through to the teardown, but a CancelledError still propagated and
    still skipped `pane_task.cancel()`, `stop_liveness()` and
    `close_all()`. MEASURED on that build: stop_liveness False, close_all
    False, capture-store close True -- so worker subprocesses were left
    running while the `finally` closed the stores, which is the exact harm
    A1 was filed for, arriving by the one route A1's own row waved through
    as "correctly propagates".

    The cancel must STILL propagate -- this is a teardown path and
    swallowing cancellation would be its own defect -- so the fix records
    it, completes the teardown, and re-raises, the same shape as A4.

    The earlier version of this test asserted only
    `_capture_stores.close_all`, which the outer `finally` makes true in
    every implementation; the reviewer was right to call that vacuous
    (F1/F4). It now asserts the teardown that actually distinguishes the
    fix.
    """
    agent = PareAgent()
    agent.worker_manager = MagicMock()
    agent.worker_manager.stop_liveness = AsyncMock()
    agent.worker_manager.close_all = AsyncMock()
    agent._capture_stores = MagicMock()
    agent._drain_pane_activity_queue = AsyncMock(side_effect=asyncio.CancelledError())

    pane_task = asyncio.create_task(asyncio.sleep(3600))
    agent._pane_activity_task = pane_task
    try:
        with pytest.raises(asyncio.CancelledError):
            await agent.ashutdown()

        agent.worker_manager.stop_liveness.assert_called_once()
        agent.worker_manager.close_all.assert_called_once()
        agent._capture_stores.close_all.assert_called_once()
        assert pane_task.cancelled() or pane_task.done(), (
            "the pane-activity task was left running after a cancelled shutdown"
        )
    finally:
        pane_task.cancel()


async def test_a_failed_drain_is_logged_and_not_merely_swallowed(caplog):
    """The `a12` dispatch found (F5) that replacing the fix's
    `logger.warning(...)` with a bare `pass` passes every other A1 test --
    the diagnostic value of the guard was untested, which for a shutdown
    path is the only value it has. An operator who loses pane activity on
    shutdown needs a reason in the log."""
    import logging

    agent = PareAgent()
    agent.worker_manager = MagicMock()
    agent.worker_manager.stop_liveness = AsyncMock()
    agent.worker_manager.close_all = AsyncMock()
    agent._capture_stores = MagicMock()
    agent._drain_pane_activity_queue = AsyncMock(side_effect=RuntimeError("boom"))

    with caplog.at_level(logging.WARNING, logger="pare.agent"):
        await agent.ashutdown()

    assert any("boom" in r.getMessage() or (r.exc_info and "boom" in str(r.exc_info[1]))
               for r in caplog.records), (
        "the drain failure was swallowed without a trace in the log; "
        f"records={[r.getMessage() for r in caplog.records]!r}"
    )


async def test_one_failing_teardown_step_does_not_skip_the_others():
    """The `a34` dispatch (F1) found that `_shielded` closes the cancel hole
    but not the general one: a plain Exception from any teardown step still
    propagates and skips every step after it. MEASURED: with
    `stop_liveness` raising RuntimeError, `close_all` was never called --
    on the normal path AND after a cancel had been absorbed.

    That is the A1 harm one step further along -- worker subprocesses left
    running -- so it is fixed as the same class rather than filed again.
    Not reachable today: `stop_liveness`
    (`agent_core/workers/manager.py:258-264`) suppresses
    `(CancelledError, Exception)` around its only await and otherwise just
    swaps an attribute and cancels a task, and `close_all` suppresses plain
    Exception internally, as `ashutdown`'s own docstring records. Injected
    accordingly.

    The reviewer also called this "pre-existing in landed code". Half
    right, and the distinction matters: the missing per-step guards ARE
    pre-existing, but `_shielded` landed in this same fix round, and its
    comments claimed more coverage than it gave. Both are addressed.
    """
    agent = PareAgent()
    agent.worker_manager = MagicMock()
    agent.worker_manager.stop_liveness = AsyncMock(side_effect=RuntimeError("liveness boom"))
    agent.worker_manager.close_all = AsyncMock()
    agent._capture_stores = MagicMock()

    await agent.ashutdown()

    agent.worker_manager.close_all.assert_called_once()
    agent._capture_stores.close_all.assert_called_once()


async def test_a_failing_teardown_step_still_lets_the_cancel_through():
    """The combination case, which is where the two guards could fight: a
    cancel absorbed from the drain AND a teardown step that then raises.
    The remaining steps must still run, and the cancel must still be the
    thing that comes out -- not the teardown exception, which would
    silently convert a cancelled shutdown into a failed one."""
    agent = PareAgent()
    agent.worker_manager = MagicMock()
    agent.worker_manager.stop_liveness = AsyncMock(side_effect=RuntimeError("liveness boom"))
    agent.worker_manager.close_all = AsyncMock()
    agent._capture_stores = MagicMock()
    agent._drain_pane_activity_queue = AsyncMock(side_effect=asyncio.CancelledError())

    with pytest.raises(asyncio.CancelledError):
        await agent.ashutdown()

    agent.worker_manager.close_all.assert_called_once()
    agent._capture_stores.close_all.assert_called_once()
