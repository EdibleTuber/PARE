"""StatusBar: a one-line operator summary of daemon connection state,
per-pane source health, the active channel id, and the UART cursor.

`render_for` is the plain-text seam tests assert against -- mirroring
`UartPane.snapshot_lines()`'s pattern in `pare/tui/panes/uart.py` -- and it is
deliberately callable with no live App and no mounted widget: see
`tests/test_tui_app_integration.py::test_status_bar_reflects_source_failure`,
which constructs a bare `StatusBar()` and calls `render_for` directly against
a list of panes, asserting only that the healthy and failed renders DIFFER
(never an exact string, per the plan's "assert the difference" rule).
"""
from __future__ import annotations

from typing import Literal

from rich.cells import cell_len, set_cell_size
from textual.widgets import Static

from pare.tui.panes.base import Pane
from pare.tui.sanitize import for_display_text

# X9: the composed line had NO width bound of any kind while `StatusBar` is
# `height: 1`, so an ordinary `ConnectionError` was enough to lose
# information. Two distinct mechanisms, both measured at 80 columns: an
# error containing spaces truncated at the right edge and took `cursor=N`
# with it; an error with NO spaces was one unbreakable word that
# WORD-WRAPPED to row 1, which `height: 1` never paints, so the entire pane
# summary vanished rather than being truncated.
#
# Two bounds, the per-item-plus-total shape `clip_args`
# (`pare/tui/sanitize.py`) already uses for the approval modal:
#
#   _MAX_SUMMARY_CELLS bounds one pane's whole summary, and the error gets
#   WHATEVER IS LEFT after the fixed parts. A flat error budget was the
#   first attempt and it does not work: the fixed parts are not fixed
#   across panes -- `McpConsoleSource` is fourteen cells longer than `_P`
#   -- so a budget that kept `cursor=N` on screen for one class pushed it
#   off for another. That was caught only by painting a mounted bar at 80
#   columns with a realistically named class; the first measurement used a
#   two-character stub and passed for that reason alone.
#
#   Bounding the summary is also what closes the WRAP mechanism, the worse
#   of the two: no single word in the line can then approach a terminal
#   width, because the only space-free run is `Name[FAIL:<error>`.
#
#   The CURSOR IS NEVER THE CASUALTY -- the row is explicit that it is
#   fixed-width and more useful than the tail of an error message. The
#   suffix is measured and reserved BEFORE the error is clipped, and
#   `_MIN_ERROR_CELLS` floors the result, so a very long class name costs
#   the summary its budget rather than costing the operator the cursor.
#
#   _MAX_LINE_CELLS is a backstop against unbounded GROWTH, not an attempt
#   to fit the terminal -- `render_for` is documented as pure text with no
#   DOM lookups, so it cannot see the width. Per-error clipping alone does
#   not bound the line, because enough failed panes still would.
#
# MEASURED IN CELLS, not code points, for the reason Q7 records: an East
# Asian Wide character occupies two terminal columns, and an exception
# message can contain one.
#
# WHAT IS DELIBERATELY NOT CLAIMED. At 80 columns with many failed panes the
# right edge still truncates; something must be dropped at any width in that
# case, and the line is at least bounded now. And the clip is of the DISPLAY
# only: `Pane._fail` keeps the full string on `last_error` and renders an
# in-place marker through `on_error`, so the operator loses nothing -- which
# is what makes clipping here legitimate rather than data loss.
# 48 cells leaves a one-pane line inside 80 columns: `daemon:up` plus
# `channel:<id>` plus their separators is about 27, and 27 + 48 = 75.
_MAX_SUMMARY_CELLS = 48
# Never show less error than this, even when the class name has eaten the
# budget: an empty `FAIL:…` would say a pane failed and refuse to say how.
_MIN_ERROR_CELLS = 8
_MAX_LINE_CELLS = 200

DaemonState = Literal["up", "down", "spawn-failed"]
_DAEMON_LABELS: dict[str, str] = {
    "up": "daemon:up",
    "down": "daemon:DOWN",
    "spawn-failed": "daemon:spawn-failed",
}


class StatusBar(Static):
    """Renders one status line from ambient connection state plus whatever
    panes it is handed.

    Connection state (`daemon_state`, `channel_id`) is set by the app as
    the daemon connection and active channel change; per-pane health and
    cursor come from the `panes` argument to `render_for` on each refresh --
    `Pane` already tracks `healthy`/`last_error`/`cursor` (`pare/tui/panes/
    base.py`), so this widget does not duplicate that state, only reads it.
    """

    def __init__(
        self,
        *,
        daemon_state: DaemonState = "down",
        channel_id: str = "",
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        # Backwards-compat: accept daemon_connected as a keyword; True -> "up".
        daemon_connected: bool | None = None,
    ) -> None:
        # markup=False is not optional and is not a hardening afterthought:
        # `_pane_summary` composes pane state as `Name[health cursor=N]`, and
        # with the default markup=True Textual PARSED those brackets as a
        # tag and consumed them. Measured pre-fix: `FakePane[fake cursor=0]`
        # and `FakePane[ok cursor=12]` both painted as bare `FakePane`,
        # while `FakePane[FAIL:timeout cursor=3]` survived only because it
        # is unparseable. So pane health and cursor were invisible in both
        # normal states and appeared only on failure. Not escaped instead,
        # because `render_for` is documented as the plain-text seam tests
        # assert against; escaping would put markup noise in that seam.
        super().__init__(name=name, id=id, classes=classes, markup=False)
        if daemon_connected is not None:
            daemon_state = "up" if daemon_connected else "down"
        self.daemon_state = daemon_state
        self.channel_id = channel_id

    @property
    def daemon_state(self) -> DaemonState:
        return self._daemon_state

    @daemon_state.setter
    def daemon_state(self, value: DaemonState) -> None:
        if value not in _DAEMON_LABELS:
            raise ValueError(
                f"invalid daemon_state {value!r}; expected one of "
                f"{sorted(_DAEMON_LABELS)}"
            )
        self._daemon_state = value

    @property
    def daemon_connected(self) -> bool:
        """Backwards-compat: True iff daemon_state == 'up'."""
        return self.daemon_state == "up"

    @daemon_connected.setter
    def daemon_connected(self, value: bool) -> None:
        self.daemon_state = "up" if value else "down"

    def render_for(self, panes: list[Pane]) -> str:
        """Pure text: no widget lookups, no DOM -- safe to call on an
        unmounted, even un-composed, StatusBar instance."""
        daemon = _DAEMON_LABELS[self.daemon_state]
        channel = f"channel:{self.channel_id or '-'}"
        if not panes:
            panes_text = "panes:none"
        else:
            panes_text = " ".join(_pane_summary(pane) for pane in panes)
        # The byte axis, which markup=False does not touch: a raw ESC is not
        # markup. `pane.last_error` is `str(exc)` from `Pane._fail`
        # (pare/tui/panes/base.py:138,148), and for `McpConsoleSource` that
        # message originates off-host -- the same trust boundary as the
        # board bytes `for_display` already covers. A conceal sequence there
        # would blank the daemon state and channel id composed before it.
        # Filtered once here rather than per field, so a field added later
        # is covered without being remembered.
        line = for_display_text(f"{daemon}  {channel}  {panes_text}")
        # The total backstop. Applied AFTER the filter so the bound is on
        # what is actually rendered, and last so it cannot be defeated by a
        # field added above it.
        if cell_len(line) > _MAX_LINE_CELLS:
            line = set_cell_size(line, _MAX_LINE_CELLS - 1) + "…"
        return line

    def refresh_for(self, panes: list[Pane]) -> None:
        """Re-render and push the text to screen in one call -- what the
        app's periodic refresh and message handlers call. `render_for`
        itself stays side-effect-free so a test needs no mounted widget."""
        self.update(self.render_for(panes))


def _clip_error(text: str, budget: int) -> str:
    """Clip one pane's error to `budget` terminal cells, marking any clip.

    The exception's LEADING text is kept, because that is where the class
    name is: `ConnectionError: [Errno 111]` tells the operator what to do
    and the rest rarely changes that. The ellipsis says the line is showing
    part of a longer message, so a truncated error can never be mistaken
    for a complete one.
    """
    if cell_len(text) <= budget:
        return text
    return set_cell_size(text, max(0, budget - 1)) + "…"


def _pane_summary(pane: Pane) -> str:
    # A fake-backed pane says `fake`, not its health: `ok` would read as
    # live hardware, which is exactly the lie this flag exists to stop.
    # Its failures (if a scripted fake read fails) are still visible as
    # markers inside the pane itself.
    if pane.fake:
        health = "fake"
    elif pane.healthy:
        health = "ok"
    else:
        # Reserve the fixed parts FIRST, then give the error what is left.
        # The suffix carries the cursor, which must never be the thing
        # dropped, so it is measured before anything is clipped.
        prefix = f"{type(pane).__name__}[FAIL:"
        suffix = f" cursor={pane.cursor}]"
        budget = _MAX_SUMMARY_CELLS - cell_len(prefix) - cell_len(suffix)
        health = f"FAIL:{_clip_error(pane.last_error, max(_MIN_ERROR_CELLS, budget))}"
    return f"{type(pane).__name__}[{health} cursor={pane.cursor}]"
