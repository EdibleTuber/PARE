"""X9: the status line must stay inside one row.

`StatusBar` is `height: 1`, so anything the composed line does not fit into
one terminal row is either truncated at the right edge or -- worse, for an
error with no spaces -- word-wrapped to a row that is never painted.

WHAT THESE TESTS CAN AND CANNOT SEE. `render_for` is documented as pure
text with no DOM lookups, so it has no idea how wide the terminal is; the
losses the X9 row MEASURED were measured against `render_lines` in a
mounted `run_test` at 80 columns, and that harness lives in
`tests/test_tui_app_integration.py`. What is testable here is the property
the fix actually provides: the composed line's length is BOUNDED, and the
bound is not paid for by dropping the cursor or the daemon state.
"""


# --- X9: the status line is unbounded and overflows the terminal ----------

import pytest
from textual.app import App

from pare.tui.widgets.statusbar import StatusBar


class _X9Pane:
    """Minimal stand-in: `render_for` is documented as pure text with no DOM
    lookups, so it needs only the four attributes `_pane_summary` reads."""
    def __init__(self, healthy=True, last_error="", cursor=0, fake=False):
        self.healthy = healthy
        self.last_error = last_error
        self.cursor = cursor
        self.fake = fake


def _cells(s: str) -> int:
    from rich.cells import cell_len
    return cell_len(s)


def test_a_long_error_does_not_push_the_cursor_off_the_status_line():
    """X9's primary case, as a GUARD rather than a reproduction -- and the
    distinction is worth being exact about.

    The row measured that at 80 columns an ordinary `ConnectionError:
    [Errno 111] Connection refused` painted
    `...UartPane[FAIL:ConnectionError: [Errno 111] Connection` with
    `cursor=0` GONE. That loss happens at PAINT time, against a width
    `render_for` cannot see, so this test passes against the pre-fix code
    too and does not reproduce the finding.

    What it does pin is the fix's chosen priority: the row says the cursor
    is fixed-width and more useful than the tail of an error message, so
    the ERROR TEXT is what gets clipped and the cursor must never be the
    casualty. A fix that bounded the line by trimming its end would fail
    this.
    """
    from pare.tui.widgets.statusbar import StatusBar

    bar = StatusBar(daemon_state="up", channel_id="chan-1")
    out = bar.render_for([_X9Pane(healthy=False, cursor=42,
                                  last_error="ConnectionError: [Errno 111] "
                                             "Connection refused")])

    assert "cursor=42" in out, (
        f"the cursor was pushed off the status line by an ordinary "
        f"connection error:\n{out}"
    )
    assert "FAIL:" in out, f"the failure itself stopped being visible:\n{out}"


def test_an_unbreakable_error_cannot_wrap_the_line_out_of_existence():
    """Mechanism (2), which is the worse one: an error with NO spaces is a
    single unbreakable word, so the line WORD-WRAPS to row 1 -- which
    `height: 1` never paints. Measured with a 4000-character error, row 0
    held only `daemon:up  channel:chan-1` and the entire pane summary was
    ABSENT rather than truncated.

    Asserts the PROPERTY -- the composed line stays within the module's
    stated bound -- rather than any particular width, so retuning the bound
    does not break it.
    """
    from pare.tui.widgets import statusbar as sb

    bar = sb.StatusBar(daemon_state="up", channel_id="chan-1")
    out = bar.render_for([_X9Pane(healthy=False, cursor=7,
                                  last_error="E" * 4000)])

    assert _cells(out) <= sb._MAX_LINE_CELLS, (
        f"the status line is {_cells(out)} cells against a stated bound of "
        f"{sb._MAX_LINE_CELLS}; at height:1 the overflow is not truncated, "
        f"it wraps to a row that is never painted:\n{out}"
    )
    assert "cursor=7" in out, f"the cursor was lost:\n{out}"


def test_the_daemon_state_and_channel_always_survive():
    """The row is explicit that these were never affected -- they are
    composed first -- and that an early draft wrongly claimed otherwise. So
    this pins what was already true, to keep a future bound from being
    implemented by trimming the front of the line."""
    from pare.tui.widgets.statusbar import StatusBar

    bar = StatusBar(daemon_state="spawn-failed", channel_id="chan-xyz")
    out = bar.render_for([_X9Pane(healthy=False, cursor=1,
                                  last_error="Z" * 4000)])

    assert "daemon:spawn-failed" in out and "channel:chan-xyz" in out, (
        f"the bound was implemented by dropping the front of the line:\n{out}"
    )


def test_a_clipped_error_is_marked_as_clipped():
    """A clip the operator cannot see is a lie about the failure. The full
    text is not lost -- `Pane._fail` keeps it on `last_error` and renders an
    in-place marker through `on_error` -- but the status line must say that
    what it shows is partial."""
    from pare.tui.widgets.statusbar import StatusBar

    bar = StatusBar(daemon_state="up", channel_id="c")
    out = bar.render_for([_X9Pane(healthy=False, cursor=0,
                                  last_error="X" * 500)])

    assert "…" in out, f"a clipped error carries no clip marker:\n{out}"


def test_a_short_error_is_left_exactly_as_it_is():
    """The bound must not cost anything in the ordinary case: a short error
    is the diagnostic the operator wants in full, and clipping it (or
    marking it) would be a regression dressed as a fix."""
    from pare.tui.widgets.statusbar import StatusBar

    bar = StatusBar(daemon_state="up", channel_id="c")
    out = bar.render_for([_X9Pane(healthy=False, cursor=3,
                                  last_error="timeout")])

    assert "FAIL:timeout cursor=3" in out, out
    assert "…" not in out, f"a short error was clipped anyway:\n{out}"


def test_many_failed_panes_still_cannot_overflow_the_line():
    """Per-error clipping alone does not bound the LINE -- enough panes
    still would. This is the case that decides whether the fix needs a
    total bound as well as a per-item one, which is the shape `clip_args`
    already uses for the approval modal."""
    from pare.tui.widgets import statusbar as sb

    bar = sb.StatusBar(daemon_state="up", channel_id="chan-1")
    panes = [_X9Pane(healthy=False, cursor=i, last_error=f"failure number {i} happened")
             for i in range(12)]
    out = bar.render_for(panes)

    assert _cells(out) <= sb._MAX_LINE_CELLS, (
        f"twelve failed panes composed a {_cells(out)}-cell line against a "
        f"bound of {sb._MAX_LINE_CELLS}:\n{out}"
    )


# --- the paint-level test: a bounded string is not a visible row ----------

class _PaintApp(App):
    """Mounts a real StatusBar at `height: 1`, which is what makes the X9
    mechanisms reachable: the losses happen in Textual's layout, not in
    `render_for`."""
    CSS = "StatusBar { height: 1; }"

    def __init__(self, panes):
        super().__init__()
        self._panes = panes

    def compose(self):
        yield StatusBar(daemon_state="up", channel_id="chan-1", id="sb")

    def on_mount(self):
        self.query_one("#sb", StatusBar).refresh_for(self._panes)


async def _painted_row0(panes, width=80) -> str:
    app = _PaintApp(panes)
    async with app.run_test(size=(width, 10)):
        bar = app.query_one("#sb", StatusBar)
        lines = bar.render_lines(bar.size.region)
        return "".join(seg.text for seg in lines[0]).rstrip() if lines else ""


@pytest.mark.asyncio
async def test_at_80_columns_an_ordinary_connection_error_keeps_the_cursor():
    """X9 mechanism (1), measured the way the row measured it: mounted, at
    80 columns, reading `render_lines`. This is the test the unit tests
    above cannot be -- `render_for` cannot see the width, so a bounded
    string is not the same fact as a painted row.

    MEASURED against the pre-fix code, reproducing the row verbatim: row 0
    was `daemon:up  channel:chan-1  _P[FAIL:ConnectionError: [Errno 111]
    Connection` and `cursor=42` was absent.
    """
    row0 = await _painted_row0(
        [_X9Pane(healthy=False, cursor=42,
                 last_error="ConnectionError: [Errno 111] Connection refused")]
    )

    assert "cursor=42" in row0, (
        f"an ordinary connection error still costs the cursor at 80 "
        f"columns:\n  {row0!r}"
    )


@pytest.mark.asyncio
async def test_at_80_columns_a_space_free_error_does_not_erase_the_panes():
    """X9 mechanism (2), the worse one: a single unbreakable word wraps to
    row 1, which `height: 1` never paints, so the pane summary disappears
    ENTIRELY rather than being truncated.

    MEASURED against the pre-fix code: row 0 was exactly
    `daemon:up  channel:chan-1` -- no pane summary at all.
    """
    row0 = await _painted_row0([_X9Pane(healthy=False, cursor=7,
                                        last_error="E" * 4000)])

    assert "FAIL:" in row0 and "cursor=7" in row0, (
        f"the whole pane summary wrapped off the painted row:\n  {row0!r}"
    )


class _McpConsoleSourceLikePane(_X9Pane):
    """Named to the length of the real `McpConsoleSource`, which is the
    longest pane class the status line renders and the one whose
    `last_error` originates off-host."""


@pytest.mark.asyncio
async def test_the_cursor_survives_even_for_the_longest_pane_class_name():
    """THE CASE THAT DROVE THE FIX'S SHAPE, and it was found by painting
    rather than by reasoning.

    The first version used a FLAT error budget, and it kept `cursor=N` on
    screen at 80 columns -- for a stub class called `_P`. The fixed parts of
    a summary are not fixed across panes: `McpConsoleSource` is fourteen
    cells longer, so the same budget pushed the cursor off for the one pane
    class whose error text is externally influenced. The first measurement
    passed only because the stub's name was two characters.

    So the budget now applies to the whole summary and the error gets
    what is left, with the cursor-bearing suffix reserved first.
    """
    row0 = await _painted_row0(
        [_McpConsoleSourceLikePane(
            healthy=False, cursor=99,
            last_error="ConnectionError: [Errno 111] Connection refused")]
    )

    assert "cursor=99" in row0, (
        f"the longest pane class name costs the operator the cursor:\n  {row0!r}"
    )
    assert "FAIL:" in row0, f"the failure stopped being visible:\n  {row0!r}"


def test_a_long_class_name_never_starves_the_error_entirely():
    """The floor. An empty `FAIL:` would say a pane failed and refuse to say
    how, which is worse than a hard-clipped message -- so when the class
    name has eaten the budget, the summary overruns it rather than the
    error disappearing."""
    from pare.tui.widgets import statusbar as sb

    class AnAbsurdlyLongPaneClassNameThatEatsTheEntireSummaryBudget(_X9Pane):
        pass

    out = sb.StatusBar(daemon_state="up", channel_id="c").render_for(
        [AnAbsurdlyLongPaneClassNameThatEatsTheEntireSummaryBudget(
            healthy=False, cursor=5, last_error="ConnectionError: refused")]
    )

    assert "cursor=5" in out, f"the cursor was dropped:\n{out}"
    assert "FAIL:Conn" in out, (
        f"the error was starved to nothing, so the line reports a failure "
        f"without saying what failed:\n{out}"
    )
