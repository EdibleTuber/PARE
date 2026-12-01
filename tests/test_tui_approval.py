"""The approval modal must collect an operator decision AND route it back to
the daemon WITHOUT stalling anything else on the event loop (spec I2).

Field names for both approval messages come from
agent_core/protocol/messages.py (verified against the installed package,
version 1.10.0):

    ToolApprovalRequestMessage(proposal_id, worker, tool, arguments,
                                declared_tier, effective_tier, type=...)
    ToolApprovalResponseMessage(proposal_id, approved, justification=None,
                                 scope="once", type=...)

The `critical`-never-session-approved rule mirrors the session-approval
condition in `RiskAwareToolPool.call_tool`
(`if effective != "critical" and self.is_session_approved(...)`) and the
critical branch of agent_core's CLI adapter, where a critical tool
additionally requires a non-empty justification to approve.

Cited by name rather than by line: the spans these used to give were exact
against pin v1.10.0 and broke at v1.12.0, in a one-line pyproject bump that
could not have surfaced them.
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest
from agent_core.protocol import ToolApprovalRequestMessage, ToolApprovalResponseMessage
from textual.css.query import NoMatches
from textual.widgets import Button, Static

from pare.tui.app import PareTUI
from pare.tui.sanitize import clip_args
from pare.tui.widgets.approval import ApprovalModal


class _FakeSession:
    """Stands in for DaemonSession: records every message sent through it,
    without needing a real connected socket."""

    def __init__(self) -> None:
        self.sent: list[object] = []

    async def send(self, msg: object) -> None:
        self.sent.append(msg)


_POLLER_INTERVAL = 1 / 50   # seconds; 50 ticks/sec nominal. Chosen against a
                            # shared CI runner's scheduling floor (measured
                            # ~15 ms/tick on GitHub Actions), which cannot
                            # sustain a 10 ms interval and produced false
                            # failures on the 0.7-threshold check even
                            # without any event-loop block. At 20 ms per
                            # tick the scheduler keeps up nominally, and the
                            # discrimination still bites: a 100 ms block in
                            # the 0.3 s measurement window yields 10 ticks
                            # vs. 15 nominal (67 %) — below the 70 %
                            # threshold — and a 150 ms block yields 50 %.


class _FakePoller(Static):
    """A stand-in for a device pane poller (Tasks 7-9 do not exist yet in
    this worktree). What matters for spec I2 is only that SOMETHING keeps
    advancing its own state on the event loop via Textual's own timer
    machinery while a modal sits on top -- exactly the shape a real pane's
    poll-and-render loop has."""

    def __init__(self) -> None:
        super().__init__("cursor=0", id="poller")
        self.cursor = 0

    def on_mount(self) -> None:
        self.set_interval(_POLLER_INTERVAL, self._tick)

    def _tick(self) -> None:
        self.cursor += 1
        self.update(f"cursor={self.cursor}")


class _AppUnderTest(PareTUI):
    """PareTUI plus one fake pane poller mounted alongside Header/Footer."""

    def compose(self):
        yield from super().compose()
        yield _FakePoller()


def _make_app() -> _AppUnderTest:
    app = _AppUnderTest(Path("/nonexistent/pare.sock"), "chan-1", "/tmp")
    app.session = _FakeSession()
    return app


def _make_request(**overrides) -> ToolApprovalRequestMessage:
    fields = dict(
        proposal_id="proposal-1",
        worker="hw0",
        tool="reset_board",
        arguments={"target": "hw0"},
        declared_tier="high",
        effective_tier="high",
    )
    fields.update(overrides)
    return ToolApprovalRequestMessage(**fields)


@pytest.mark.asyncio
async def test_pane_poller_keeps_making_progress_while_modal_is_open(monkeypatch):
    """The discriminating observation is PROGRESS, not mere responsiveness:
    a poller's own cursor must advance while the modal sits open and
    unanswered. This would fail against any implementation that resolves the
    decision via a blocking/synchronous wait on the event loop.

    Measured against REAL wall-clock time (`loop.time()`), not a fixed tick
    count after a fixed pause: a synchronous block anywhere in the mount or
    open-and-waiting path -- including inside the modal's own on_mount,
    before this test gets a chance to sample a "before" cursor value at all
    -- still elapses real time while producing zero ticks during that
    stretch. Comparing ticks actually observed to ticks the nominal rate
    would predict for the real time that passed catches that; a plain
    "some progress happened somewhere in this pause" check would not, since
    a single tick sneaking in after a block released would still satisfy it.
    """
    # Q10 -- A QUIET BOX IS A PRECONDITION OF THIS TEST, NOT A HOPE.
    #
    # The assertion below compares observed ticks against a NOMINAL rate
    # over a window spanning the modal's mount. That measurement is the
    # only one that detects the regression this test exists for, and it is
    # inherently load-fragile, because the thing it measures and the thing
    # load perturbs are the same thing. Three alternatives were measured
    # and all three failed:
    #
    #   1. Widen the margin (this row's own suggestion). IMPOSSIBLE at any
    #      value. At load avg ~20 the idle window holds 39-52 ticks/s while
    #      the window spanning the mount collapses to 11-25 -- ratio
    #      0.27-0.49 -- against ratio 0.55 for a deliberate 250 ms block on
    #      an idle box. The load signal is LARGER than the defect signal.
    #   2. Self-baseline two pure-idle windows, measuring after the mount.
    #      Load-invariant (8/8 at load avg 15) and it LOSES THE CONTROL: a
    #      blocking wait in the mount path, which the original catches 3/3,
    #      passes 3/3, because `pilot.pause` waits the block out before
    #      measurement begins and Textual's timer then catches up.
    #   3. Max event-loop awakening gap, self-baselined. Clean modal
    #      windows already show ~30 ms gaps from Textual's own rendering,
    #      so clean runs sit at ratio 3.5-4.0 and a blocking mutant at
    #      2.8-4.9. The distributions OVERLAP; no threshold exists.
    #
    # So the assertion stays exactly as written -- the row is right that it
    # is the one test that would catch a synchronous block in the modal
    # path, and deleting or blunting it is the wrong trade. What changes is
    # that its precondition is now CHECKED rather than assumed. On a box
    # too busy to sustain the nominal poll rate the test reports SKIPPED,
    # which is visible in the summary, instead of FAILED, which is a lie
    # about the code. The documented failure was exactly this: a full run
    # on a box concurrently serving two llama-servers and a reviewer
    # dispatch, while passing 3/3 alone.
    load1 = os.getloadavg()[0]
    cpus = os.cpu_count() or 1
    if load1 > cpus * 0.75:
        pytest.skip(
            f"box too busy for a wall-clock poll-rate measurement: 1-minute "
            f"load {load1:.1f} on {cpus} CPUs (threshold {cpus * 0.75:.1f}). "
            "This test measures ticks against a nominal rate across the "
            "modal mount, which load perturbs more than the defect it looks "
            "for; running it here would produce a failure that says nothing "
            "about the code. Re-run on an idle box."
        )

    # Hermetic: the mounted app's UART pane must not resolve the
    # checkout's workers.yaml into a live bench connection while this
    # test measures wall-clock progress on a nominal-rate poller.
    monkeypatch.delenv("PARE_TUI_HARDWARE_ENDPOINT", raising=False)
    monkeypatch.setenv("PARE_WORKERS_YAML_PATH", "/nonexistent/pare-workers.yaml")
    app = _make_app()
    async with app.run_test() as pilot:
        poller = app.query_one("#poller", _FakePoller)
        await pilot.pause(0.05)
        baseline = poller.cursor
        assert baseline > 0, "sanity: the fake poller must progress at all before the modal opens"

        loop = asyncio.get_running_loop()
        t0 = loop.time()
        c0 = poller.cursor

        # A single fixed real-time pause spans triggering the request,
        # mounting the modal, AND idling with it open and unanswered --
        # deliberately no bare `await pilot.pause()` (idle-wait, cost
        # highly variable in a headless run) inside this measured window,
        # since its unpredictable overhead would swamp a small injected
        # block and hide exactly the regression this test exists to catch.
        app.handle_tool_approval_request(_make_request())
        await pilot.pause(0.3)
        assert isinstance(app.screen, ApprovalModal), "modal must be mounted and on top"

        elapsed = loop.time() - t0
        ticks = poller.cursor - c0
        expected = elapsed / _POLLER_INTERVAL

        assert ticks >= expected * 0.7, (
            f"pane poller advanced only {ticks} tick(s) over {elapsed:.3f}s "
            f"while the approval modal was open and unanswered (nominal "
            f"rate predicts ~{expected:.0f}) -- something is blocking the "
            "event loop"
        )
        # Never leave the daemon waiting at the end of the test.
        await pilot.press("escape")
        await pilot.pause()


def _button_ids(modal: ApprovalModal) -> set[str | None]:
    return {button.id for button in modal.query(Button)}


@pytest.mark.asyncio
async def test_critical_request_offers_no_session_approval_option():
    app = _make_app()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(
            _make_request(effective_tier="critical", declared_tier="critical")
        )
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        with pytest.raises(NoMatches):
            modal.query_one("#approve-session", Button)

        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_high_request_offers_session_approval_option():
    """Asserting only the critical case's absence would pass against a modal
    that never offers session-approval at all -- this asserts presence too."""
    app = _make_app()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(_make_request(effective_tier="high"))
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        session_button = modal.query_one("#approve-session", Button)
        assert isinstance(session_button, Button)

        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_critical_request_offers_only_justify_and_deny():
    """Fix round 1, Important finding: a critical request must not offer
    "Approve once" either -- call_tool's post-decision critical re-check
    (named, not cited by line; see this file's module docstring) does
    `if effective ==
    "critical" and decision.approved and not justification` and silently
    converts an approve-once decision to a denial server-side, with no
    signal anywhere in the UI. The decision set actually reachable for a
    critical request must be exactly {justify, deny}, matching the CLI's
    `[n/j]` options (agent_core/adapters/cli.py:64) -- never the bare "y"
    equivalent. Checked as an exact set, not just "approve-once is present":
    asserting the two forbidden ids are just ABSENT would still pass if
    other unexpected ids leaked in, and checking only "not in" a query
    result list also would not have distinguished forbidding one button
    from forbidding both -- the paired test below (all four for `high`) is
    what makes this a real two-direction discrimination."""
    app = _make_app()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(
            _make_request(effective_tier="critical", declared_tier="critical")
        )
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        assert _button_ids(modal) == {"approve-justified", "deny"}

        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_high_request_offers_all_four_decisions():
    """The other direction of the fix above: a `high` request must still
    offer the full decision set, so the fix cannot be satisfied by simply
    never offering approve-once to anyone."""
    app = _make_app()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(_make_request(effective_tier="high"))
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        assert _button_ids(modal) == {
            "approve-once",
            "approve-session",
            "approve-justified",
            "deny",
        }

        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_dismissal_without_a_decision_sends_deny():
    app = _make_app()
    request = _make_request()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        assert isinstance(app.screen, ApprovalModal)

        await pilot.press("escape")
        await pilot.pause()

        assert not isinstance(app.screen, ApprovalModal), "modal must actually be dismissed"
        assert len(app.session.sent) == 1
        response = app.session.sent[0]
        assert isinstance(response, ToolApprovalResponseMessage)
        assert response.proposal_id == request.proposal_id
        assert response.approved is False


@pytest.mark.asyncio
async def test_approve_once_sends_approved_response_with_once_scope():
    app = _make_app()
    request = _make_request()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        await pilot.click("#approve-once")
        await pilot.pause()

        assert len(app.session.sent) == 1
        response = app.session.sent[0]
        assert response.approved is True
        assert response.scope == "once"


@pytest.mark.asyncio
async def test_arguments_are_rendered_through_clip_args_not_raw():
    """The modal must render arguments through clip_args, exactly as the CLI
    does (agent_core/adapters/cli.py:31-46), rather than
    str(request.arguments).

    SCOPE, and it is narrower than the name suggests. This asserts on
    `Static.content` -- the SOURCE string -- and compares it to
    `clip_args(dangerous_arguments)`, the same function that built it. With
    respect to markup that is true by construction, and the payload's
    ESC/BEL leaves the literal text `[31m`, which is not a valid Rich tag,
    so nothing is interpreted and nothing would be detected if it were.

    So this test is VACUOUS for X1/X4 and must not be cited as coverage for
    them. It still earns its place: it kills the mutant that renders
    `str(request.arguments)` directly. What it cannot see -- the renderer
    being handed a LANGUAGE, and raw bytes in the title -- is covered by
    tests/test_tui_approval_escapes.py, which asserts on the RENDERED
    visual and on each axis separately.
    """
    app = _make_app()
    dangerous_arguments = {"payload": "abc\x1b[31mRED\x1b[0mdef\x07"}
    request = _make_request(arguments=dangerous_arguments)
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        rendered = modal.query_one("#approval-args", Static).content
        assert isinstance(rendered, str)
        assert "\x1b" not in rendered
        assert "\x07" not in rendered
        # And it must be the REAL sanitiser's output, not some ad hoc
        # stripping that happens to also remove ESC/BEL.
        assert rendered == clip_args(dangerous_arguments)

        await pilot.press("escape")
        await pilot.pause()
