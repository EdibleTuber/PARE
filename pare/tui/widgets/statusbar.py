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

from textual.widgets import Static

from pare.tui.panes.base import Pane
from pare.tui.sanitize import for_display_text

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
        return for_display_text(f"{daemon}  {channel}  {panes_text}")

    def refresh_for(self, panes: list[Pane]) -> None:
        """Re-render and push the text to screen in one call -- what the
        app's periodic refresh and message handlers call. `render_for`
        itself stays side-effect-free so a test needs no mounted widget."""
        self.update(self.render_for(panes))


def _pane_summary(pane: Pane) -> str:
    # A fake-backed pane says `fake`, not its health: `ok` would read as
    # live hardware, which is exactly the lie this flag exists to stop.
    # Its failures (if a scripted fake read fails) are still visible as
    # markers inside the pane itself.
    if pane.fake:
        health = "fake"
    else:
        health = "ok" if pane.healthy else f"FAIL:{pane.last_error}"
    return f"{type(pane).__name__}[{health} cursor={pane.cursor}]"
