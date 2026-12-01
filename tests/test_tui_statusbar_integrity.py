"""StatusBar display integrity: the status line the operator reads must be
the status line the widget composed.

WHY THIS FILE EXISTS, and why it is not only a security test. `StatusBar`
(pare/tui/widgets/statusbar.py:28) subclasses `Static` and never passed
`markup=False`, so every line it composes was parsed as Textual markup
before being painted. `_pane_summary` (:96-105) wraps pane state in square
brackets -- `f"{type(pane).__name__}[{health} cursor={pane.cursor}]"` --
which is markup syntax. MEASURED on the installed Textual, pre-fix:

    pane state          render_for() seam                      screen
    fake-backed         'FakePane[fake cursor=0]'              'FakePane'
    healthy             'FakePane[ok cursor=12]'               'FakePane'
    failed, no bracket  'FakePane[FAIL:timeout cursor=3]'      unchanged

So in BOTH normal states the operator saw the pane's class name with its
health and cursor silently deleted. `[fake cursor=0]` and `[ok cursor=12]`
parse as valid markup and are consumed; `[FAIL:timeout cursor=3]` does not
parse, so it survives literally. Pane state was therefore visible only when
a pane had already failed -- the inverse of useful.

The `fake` marker is the one that makes this a safety defect rather than a
cosmetic one. `_pane_summary`'s own comment says a fake-backed pane must
say `fake` because `ok` "would read as live hardware, which is exactly the
lie this flag exists to stop". The marker was being dropped, so the status
line read identically whether a real bench Pi or a scripted fake was behind
the pane.

WHY `render_for` IS THE WRONG ORACLE, and why one existing test passes
anyway. `tests/test_tui_app_integration.py:202` asserts `"fake" in
StatusBar().render_for([pane]).lower()`. That was true pre-fix and is true
post-fix: it reads the composed string, one layer above the markup parse
that was eating it. It is not vacuous -- it pins the composition -- but it
cannot see this defect, so it must not be cited as coverage for it. Every
test here reads `render_lines()` off a MOUNTED StatusBar, which is the strip
Textual hands the driver. `visual.plain` was measured to agree with it on
all three cases above; `render_lines` is used because it is the later of the
two.

THE SECOND AXIS. `markup=False` closes the markup parse and does nothing to
raw ESC bytes, which are not markup. `pane.last_error` is `str(exc)` from
`Pane._fail` (pare/tui/panes/base.py:138,148) -- for `McpConsoleSource` that
exception message originates off-host, at the same trust boundary as the
board bytes X5/X6 covered. So `render_for` also runs the byte filter.
"""
from __future__ import annotations

import pytest
from textual.app import App, ComposeResult
from textual.geometry import Region

from pare.tui.widgets.statusbar import StatusBar

ESC = "\x1b"
#: SGR 8 is CONCEAL -- theme-independent, so this is not a contrast trick.
CONCEAL = f"{ESC}[8m"
RESET = f"{ESC}[0m"

#: Wide enough that nothing under test is truncated by the viewport; a
#: clipped line would make a "missing text" assertion pass for the wrong
#: reason.
WIDTH = 200


class _Pane:
    """Pane double: `render_for` reads exactly these four attributes
    (statusbar.py:96-105) and nothing else."""

    def __init__(self, *, fake=False, healthy=True, last_error=None, cursor=0):
        self.fake = fake
        self.healthy = healthy
        self.last_error = last_error
        self.cursor = cursor


class _Host(App):
    """Minimal host. StatusBar's defect is in its own render path, so
    mounting the whole PareTUI would add a daemon and a UART pane without
    moving the oracle any closer to the terminal."""

    def compose(self) -> ComposeResult:
        yield StatusBar(id="status-bar")


async def _painted(pane: _Pane, *, daemon="up", channel="chan-1") -> tuple[str, str]:
    """Return (seam, screen): what `render_for` composed, and what Textual
    would paint for it, for the same pane in the same instant."""
    app = _Host()
    async with app.run_test(size=(WIDTH, 4)) as pilot:
        bar = app.query_one("#status-bar", StatusBar)
        bar.daemon_state = daemon
        bar.channel_id = channel
        bar.refresh_for([pane])
        await pilot.pause()
        seam = bar.render_for([pane])
        screen = bar.render_lines(Region(0, 0, WIDTH, 1))[0].text.rstrip()
    return seam, screen


# --- the markup axis: the composed line must reach the screen intact -------

PANE_STATES = {
    "fake-backed": _Pane(fake=True, cursor=0),
    "healthy": _Pane(healthy=True, cursor=12),
    "failed-plain-error": _Pane(healthy=False, last_error="timeout", cursor=3),
    "failed-bracketed-error": _Pane(
        healthy=False, last_error="ConnectionError: [Errno 111] refused", cursor=3),
}


@pytest.mark.parametrize("state", sorted(PANE_STATES))
async def test_the_screen_shows_the_line_the_widget_composed(state):
    """THE INVARIANT, as a relationship rather than a literal: for every
    pane state, the painted line is the composed line. An assertion on an
    exact expected string would have to be rewritten every time the status
    line's wording changes, and would not say what is actually required.

    The census matters here. `failed-bracketed-error` passes pre-fix, by
    accident -- the nested `[` in `[Errno 111]` makes the whole tag
    unparseable, so Textual falls back to literal text. Verifying only that
    case would have "verified" the claim while the two states a running
    bench spends all its time in were silently broken (rule 42).
    """
    pane = PANE_STATES[state]
    seam, screen = await _painted(pane)
    assert screen == seam, (
        f"{state}: the operator sees a different line than the widget "
        f"composed\n  composed: {seam!r}\n  painted : {screen!r}")


async def test_a_fake_backed_pane_still_says_fake_on_screen():
    """Named separately from the property test above because this is the
    case with a safety consequence, not just an integrity one: if `fake` is
    dropped, the status line for a scripted fake is indistinguishable from
    the line for live hardware. Asserts on the marker, not on the layout."""
    _, screen = await _painted(_Pane(fake=True, cursor=7))
    assert "fake" in screen.lower(), (
        f"the fake-hardware marker never reached the screen: {screen!r}")
    assert "cursor=7" in screen, f"the cursor never reached the screen: {screen!r}"


# --- the byte axis: markup=False does nothing to a raw ESC -----------------

async def test_the_status_line_cannot_carry_a_raw_escape():
    """`pane.last_error` is `str(exc)` from a source read that, for
    `McpConsoleSource`, failed off-host. A conceal sequence in it would
    blank the rest of the status line -- including the daemon state and
    channel id composed BEFORE it, since SGR 8 persists to the reset."""
    pane = _Pane(healthy=False,
                 last_error=f"refused{CONCEAL} daemon:up channel:safe{RESET}",
                 cursor=3)
    seam, screen = await _painted(pane)
    assert ESC not in screen, f"raw ESC reached the status line: {screen!r}"
    assert ESC not in seam, f"raw ESC reached the render_for seam: {seam!r}"
    # AMENDED FOR X9, and deliberately not weakened past the point that
    # still discriminates. This assertion used to require the WHOLE payload
    # (`daemon:up channel:safe`) on screen; X9 added a length bound to
    # `last_error`, so the tail of a long error is now clipped with an
    # ellipsis and the full payload no longer fits.
    #
    # What this test exists to catch is a filter that DROPS the concealed
    # text instead of revealing it -- passing the ESC assertions above by
    # deleting everything after the escape. A prefix of the formerly
    # concealed text still catches exactly that: if the error were dropped,
    # or the escape swallowed its remainder, "daemon:up" would not appear
    # here at all. What is no longer asserted is that nothing is clipped,
    # which is X9's job to decide and is tested there.
    assert "daemon:up" in screen.split("FAIL:", 1)[-1], (
        f"the concealed text was dropped rather than revealed: {screen!r}")
    assert "…" in screen or "channel:safe" in screen, (
        f"the error was truncated with no clip marker, so the operator "
        f"cannot tell the message is partial: {screen!r}")


async def test_a_benign_status_line_still_reads_correctly():
    """The case the two filters must KEEP. Without this, `render_for`
    returning a constant would pass every test above."""
    seam, screen = await _painted(
        _Pane(healthy=True, cursor=4096), daemon="spawn-failed", channel="chan-abc")
    assert screen == seam
    for expected in ("daemon:spawn-failed", "channel:chan-abc", "ok", "cursor=4096"):
        assert expected in screen, f"{expected!r} missing from {screen!r}"
    assert "�" not in screen, (
        f"the byte filter damaged a benign status line: {screen!r}")
