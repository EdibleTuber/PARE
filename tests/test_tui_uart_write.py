"""The UART pane's write path: `submit(line)`.

Four things must hold (task-11-brief.md):

- a failed write is still logged (`kind="sent"`), and surfaces visibly in
  the pane -- an operator needs the record of a write that did NOT reach
  the device, not just the ones that did;
- observed output is logged too, but batched: several polls must produce
  fewer log messages than polls, and an empty poll must never produce an
  observed log on its own;
- `channel_id`/`cwd` are present on every emitted message;
- sending is not gated -- `submit` must go straight to `source.send`, never
  through anything approval-shaped.

All against the real `FakeConsoleSource` (`pare/tui/sources/fake_console.py`)
and a bare spy standing in for `pare.tui.session.DaemonSession` (only
`.send` is used through `DaemonSessionLike`, so the spy needs nothing else).
"""
from __future__ import annotations

import base64

import pytest

from pare.protocol import PaneActivityMessage
from pare.tui.panes.uart import UartPane
from pare.tui.sources.fake_console import FakeConsoleSource


class SpySession:
    """Stands in for `pare.tui.session.DaemonSession`: records every
    message handed to `send` and nothing else -- `UartPane` only ever
    calls `.send` on this collaborator (`DaemonSessionLike`)."""

    def __init__(self) -> None:
        self.sent: list[object] = []

    async def send(self, msg: object) -> None:
        self.sent.append(msg)


async def _attached_pane(**kwargs):
    src = FakeConsoleSource()
    log = SpySession()
    pane = UartPane(source=src, daemon_session=log, channel_id="ch-1", cwd="/tmp/proj", **kwargs)
    # `Pane.on_mount` (never run here -- no Textual app is mounted) is what
    # normally stores `attach()`'s result on `self.session`; do that step
    # by hand, the same way `test_tui_uart_read.py`'s `_pane_after` does
    # for the read path (which never needs `self.session` at all).
    pane.session = await pane.attach()
    return pane, src, log


def _by_kind(log: SpySession, kind: str) -> list[PaneActivityMessage]:
    return [m for m in log.sent if isinstance(m, PaneActivityMessage) and m.kind == kind]


async def test_submit_logs_a_sent_message():
    pane, src, log = await _attached_pane()

    await pane.submit("hello")

    sent = _by_kind(log, "sent")
    assert len(sent) == 1
    assert base64.b64decode(sent[0].data_b64) == b"hello\n"
    assert sent[0].cursor_start == sent[0].cursor_end


async def test_submit_reaches_the_source_directly():
    pane, src, log = await _attached_pane()

    await pane.submit("hello")

    assert src.sent == [b"hello\n"]


async def test_failed_write_is_still_logged_and_shown():
    """The discriminating case: a write that raises must still produce a
    "sent" log (req. 2) and a visible marker in the pane (req. 4) -- and
    must not be silently indistinguishable from a write that succeeded."""
    pane, src, log = await _attached_pane()
    src.fail_next_send(RuntimeError("device gone"))

    await pane.submit("hello")

    sent = _by_kind(log, "sent")
    assert len(sent) == 1, "a failed write must still be logged"
    assert base64.b64decode(sent[0].data_b64) == b"hello\n"

    assert any(is_marker for _, is_marker in pane._lines), (
        "a failed write must surface a visible marker in the pane"
    )
    rendered = "\n".join(pane.snapshot_lines())
    assert "send failed" in rendered
    assert "device gone" in rendered

    # And the source really did see (and reject) the attempt -- this is
    # not a write that silently never happened.
    assert src.sent == []


async def test_observed_output_is_batched_across_polls():
    """Several polls, each with data, must not each produce their own
    observed log -- that is exactly the per-poll flood req. 3 forbids."""
    pane, src, log = await _attached_pane()

    num_polls = 8
    for i in range(num_polls):
        src.feed(f"line {i}\n".encode())
        await pane.advance()

    observed = _by_kind(log, "observed")
    assert len(observed) < num_polls
    assert len(observed) >= 1  # the flush cap must still fire eventually

    # No bytes are lost across the batching -- concatenating every
    # observed message's payload reproduces everything fed.
    all_observed = b"".join(base64.b64decode(m.data_b64) for m in observed)
    expected = b"".join(f"line {i}\n".encode() for i in range(num_polls))
    assert all_observed == expected


async def test_empty_poll_produces_no_observed_log():
    pane, src, log = await _attached_pane()

    await pane.advance()  # nothing fed yet -- an empty read

    assert _by_kind(log, "observed") == []


async def test_quiet_poll_flushes_a_pending_batch():
    """A burst of output followed by a quiet poll closes out the batch on
    that boundary, rather than holding it until the poll-count cap."""
    pane, src, log = await _attached_pane(observed_flush_polls=100)

    src.feed(b"boot ok\n")
    await pane.advance()
    assert _by_kind(log, "observed") == [], "not flushed yet -- still pending"

    await pane.advance()  # empty poll: the stream just went quiet

    observed = _by_kind(log, "observed")
    assert len(observed) == 1
    assert base64.b64decode(observed[0].data_b64) == b"boot ok\n"


async def test_channel_id_and_cwd_present_on_every_message():
    pane, src, log = await _attached_pane()

    await pane.submit("ping")           # a "sent" message
    src.feed(b"hi\n")
    await pane.advance()                # buffered, not yet flushed
    await pane.advance()                # empty poll: flushes the "observed"

    kinds = {m.kind for m in log.sent}
    assert kinds == {"sent", "observed"}, "expected one of each kind logged"
    for msg in log.sent:
        assert isinstance(msg, PaneActivityMessage)
        assert msg.channel_id == "ch-1"
        assert msg.cwd == "/tmp/proj"


async def test_no_daemon_session_makes_logging_a_silent_no_op():
    """Task 9's construction (`UartPane(source=src)`, no daemon_session)
    must keep working -- submit and advance must not raise just because
    there is nowhere to log to."""
    src = FakeConsoleSource()
    pane = UartPane(source=src)
    pane.session = await pane.attach()

    await pane.submit("hello")
    src.feed(b"hi\n")
    await pane.advance()

    assert src.sent == [b"hello\n"]


async def test_submit_requests_no_approval_and_takes_no_gate_path():
    """Regression guard for a future "hardening": submit must call
    `source.send` directly and must never construct, send, or wait on
    anything approval-shaped."""
    from agent_core.protocol import ToolApprovalRequestMessage

    pane, src, log = await _attached_pane()

    await pane.submit("hello")

    assert src.sent == [b"hello\n"], "must reach the source directly"
    assert not any(
        isinstance(m, ToolApprovalRequestMessage) for m in log.sent
    ), "submit must never emit an approval-shaped message"
    # Every message actually emitted is exactly the pane-activity log --
    # nothing else went out over the same channel a gate would use.
    assert all(isinstance(m, PaneActivityMessage) for m in log.sent)


async def test_uart_pane_has_no_tool_pool_collaborator():
    """Structural guard: `UartPane` has no tool-pool-shaped attribute at
    all today. A future "hardening" patch that threads one in and routes
    `submit` through it changes this -- which is the regression this
    plan's brief names explicitly."""
    pane, src, log = await _attached_pane()
    assert not hasattr(pane, "tool_pool")
    assert not hasattr(pane, "_tool_pool")


# --- Task 13 (b) closure: `_log_activity` guards its own send -------------
#
# A daemon can die BETWEEN the socket going bad and `DaemonSession._read_loop`
# dispatching `DaemonDisconnected` (which lets the app detach the session).
# During that window `self._daemon_session.send(msg)` in `_log_activity` can
# raise -- and it is called from two places:
#   - `submit()`'s `finally` (a Textual event handler), and
#   - `_flush_observed()` (from `advance()`, itself scheduled by
#     `Pane`'s `set_interval` timer callback).
# An uncaught raise from either would surface via Textual's error paths --
# `Timer._invoke` catches and logs, but the record is quietly short a batch,
# and `submit`'s call site relies on the guard the app.py layer adds in
# `on_input_submitted`. Guarding inside `_log_activity` closes the gap at
# the smallest scope for both callers.


class _FailingSession:
    """A daemon-session double whose socket has already gone: every `send`
    raises. Matches the shape `DaemonConnection.send` fails in when the
    writer is None (agent_core/client.py:53's assert), which is what a
    real dropped socket looks like from this side."""

    def __init__(self) -> None:
        self.attempts = 0

    async def send(self, msg: object) -> None:
        self.attempts += 1
        raise RuntimeError("socket closed")


async def test_flush_observed_survives_a_dead_log_session():
    """`_flush_observed` runs from a timer callback; a raise here reaches
    Textual's `Timer._invoke`, which catches and logs but leaves the
    record short a batch AND surfaces nothing to the operator. Guard the
    log send instead: the pane keeps polling, and the failure is visible
    in the marker line."""
    src = FakeConsoleSource()
    log = _FailingSession()
    pane = UartPane(
        source=src, daemon_session=log, channel_id="ch-1", cwd="/tmp/proj",
        observed_flush_polls=1,
    )
    pane.session = await pane.attach()

    src.feed(b"hello world")
    # Two advances: the first accumulates+flushes (log.send raises inside
    # `_log_activity`), the second must still succeed -- the pane cannot
    # be left in a broken state by one failed log send.
    await pane.advance()
    await pane.advance()

    assert log.attempts >= 1, "the send was actually attempted"
    # Marker on the first failure of a streak (spec R4: "not silent").
    assert any("log send failed" in text for text, is_marker in pane._lines if is_marker), (
        "the first failed log send must surface a marker; a persistent daemon-down "
        "streak must not spam one marker per flush interval"
    )


async def test_submit_survives_a_dead_log_session():
    """The paired case: `submit`'s `finally` also awaits `_log_activity`;
    a raise there before Task 13 (b) closure would propagate out of the
    Enter-key event handler."""
    src = FakeConsoleSource()
    log = _FailingSession()
    pane = UartPane(
        source=src, daemon_session=log, channel_id="ch-1", cwd="/tmp/proj",
    )
    pane.session = await pane.attach()

    # Must not raise -- the whole point of the guard.
    await pane.submit("hello")

    # The write to the device DID reach the source (that path never touched
    # the daemon session); only the "sent" log entry did.
    assert src.sent == [b"hello\n"]
    assert log.attempts == 1


async def test_log_send_failure_streak_marks_only_once():
    """A daemon that stays down for many flushes must produce one marker,
    not one per flush -- the marker is a signal, not scrollback noise. The
    streak-marker flag resets on the next successful send (covered by
    `test_log_send_failure_marker_resets_after_recovery`)."""
    src = FakeConsoleSource()
    log = _FailingSession()
    pane = UartPane(
        source=src, daemon_session=log, channel_id="ch-1", cwd="/tmp/proj",
        observed_flush_polls=1,
    )
    pane.session = await pane.attach()

    for chunk in (b"a", b"b", b"c", b"d"):
        src.feed(chunk)
        await pane.advance()

    assert log.attempts >= 3, "each flush attempted its send"
    log_markers = [text for text, is_marker in pane._lines
                   if is_marker and "log send failed" in text]
    assert len(log_markers) == 1, (
        f"expected exactly one 'log send failed' marker over a streak; "
        f"got {len(log_markers)}: {log_markers}"
    )


class _FlakyThenFineSession:
    """First send raises; subsequent sends succeed. Models a transient
    socket blip vs. a persistent down."""

    def __init__(self) -> None:
        self.attempts = 0
        self.sent: list[object] = []

    async def send(self, msg: object) -> None:
        self.attempts += 1
        if self.attempts == 1:
            raise RuntimeError("socket blip")
        self.sent.append(msg)


async def test_log_send_failure_marker_resets_after_recovery():
    """The streak flag must clear on the next successful send, so a fresh
    failure later gets its own marker rather than being silently coalesced
    with the earlier one."""
    src = FakeConsoleSource()
    log = _FlakyThenFineSession()
    pane = UartPane(
        source=src, daemon_session=log, channel_id="ch-1", cwd="/tmp/proj",
        observed_flush_polls=1,
    )
    pane.session = await pane.attach()

    src.feed(b"a"); await pane.advance()   # attempt 1: raises, marker
    src.feed(b"b"); await pane.advance()   # attempt 2: succeeds, flag clears

    # Now break it again -- a subsequent failure must be able to produce
    # its OWN marker; if the flag never cleared, the second streak would
    # be silent.
    async def fail_again(msg):
        raise RuntimeError("socket closed again")
    log.send = fail_again  # type: ignore[assignment]
    src.feed(b"c"); await pane.advance()

    log_markers = [text for text, is_marker in pane._lines
                   if is_marker and "log send failed" in text]
    assert len(log_markers) == 2, (
        f"a recovered-then-failed streak must produce two markers; "
        f"got {len(log_markers)}"
    )


async def test_the_send_failure_marker_survives_a_logging_failure():
    """A2. `submit`'s `finally`-await was unguarded.

    The write attempt's `except` captured the send failure into `error`
    without re-raising, but the `await self._log_activity("sent", ...)` in
    the `finally` was NOT covered by it. If `_log_activity` raised, the
    operator's "send failed" marker was skipped and the captured send
    exception was lost from the pane entirely -- the logging exception
    surfaced through Textual's handler machinery instead, so the operator
    saw neither what they tried to send nor that it failed.

    The mirror of A1: there a MISSING except skipped daemon cleanup, here an
    UNGUARDED finally-await skipped the error display. Both are defensive
    today -- `PaneActivityMessage` is a plain dataclass with no validation
    and `_log_activity`'s only await is itself guarded -- which is why the
    trigger has to be injected.
    """
    pane, src, log = await _attached_pane()
    src.fail_next_send(RuntimeError("device gone"))

    async def _boom(*args, **kwargs):
        raise RuntimeError("activity log unavailable")

    pane._log_activity = _boom

    # submit must not raise: a logging fault is not the operator's problem,
    # and swallowing their send failure to report it would be worse.
    await pane.submit("hello")

    markers = [text for text, is_marker in pane._lines if is_marker]
    assert any("device gone" in m for m in markers), (
        "the send failure was never shown to the operator; a fault in "
        f"activity logging erased it. markers={markers!r}"
    )


async def test_the_send_failure_marker_outranks_a_failing_marker_call():
    """A2 again, after the `a12` reviewer dispatch found (F3) that the first
    fix moved the gap rather than closing it.

    The fix reported the logging fault with `self._mark(...)` from inside
    the `finally`'s except handler -- but `_mark` -> `_append` ->
    `log.write` (`uart.py:338-341`) is NOT inside any guard; `_append`
    catches only `NoMatches`, for the unmounted case. A RichLog that exists
    but raises on write therefore propagated out of the `finally` and
    skipped the "send failed" marker below, so the operator again learned
    neither fact.

    Fixed by PRIORITY rather than by another layer of guards: the
    operator's own failed write is marked FIRST, because it is the thing
    they are waiting to learn, and the lower-priority logging fault is
    marked after and cannot pre-empt it.

    `_lines` is the pane's durable record and `_append` writes to it before
    touching the widget (`uart.py:333`), so asserting there sees what the
    operator's record contains even when the display is broken.
    """
    pane, src, log = await _attached_pane()
    src.fail_next_send(RuntimeError("device gone"))

    async def _boom(*args, **kwargs):
        raise RuntimeError("activity log unavailable")

    pane._log_activity = _boom

    real_mark = pane._mark

    def _mark_but_break_on_the_log_fault(text: str) -> None:
        if text.startswith("activity log failed"):
            raise RuntimeError("RichLog write failed")
        real_mark(text)

    pane._mark = _mark_but_break_on_the_log_fault

    await pane.submit("hello")

    markers = [text for text, is_marker in pane._lines if is_marker]
    assert any("device gone" in m for m in markers), (
        "a failing marker call for the LOW-priority logging fault erased the "
        f"operator's send failure. markers={markers!r}"
    )


async def test_a_failing_observed_log_does_not_strand_the_batch():
    """The class sweep the `a12` brief asked for turned up a third instance
    (F6): `_flush_observed` awaits `_log_activity` with no guard of its own
    (`uart.py:452`), and `_log_activity` builds its `PaneActivityMessage`
    BEFORE its internal try/except.

    This one is worse than "silent". The three lines AFTER that await reset
    the batch -- `_observed_buf.clear()`, `_observed_start = None`,
    `_observed_polls_since_flush = 0`. An exception skips all three, so the
    buffer keeps the bytes it just tried to emit, the next poll appends to
    them, and the same data is re-sent with a `cursor_start` that no longer
    describes it. The caller is `advance`, driven by a Textual timer, so
    the operator sees nothing and it repeats every poll.

    Asserts the PROPERTY -- the batch does not grow across a failed flush
    -- rather than the buffer's exact contents, so it survives a change in
    how the batch is represented.
    """
    pane, src, log = await _attached_pane()

    async def _boom(*args, **kwargs):
        raise RuntimeError("daemon session exploded before the send")

    pane._log_activity = _boom

    pane._observed_buf.extend(b"first")
    pane._observed_start = 0
    pane._observed_end = 5
    pane._observed_should_flush = True

    await pane._flush_observed()

    assert not pane._observed_buf, (
        "the observed batch was stranded by a failed flush: these bytes will "
        f"be re-sent with a stale cursor on the next poll. buf={bytes(pane._observed_buf)!r}"
    )
