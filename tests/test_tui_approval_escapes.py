"""X4/X1 regression — the approval modal must not misrepresent what it is
asking the operator to approve.

THE INVARIANT. No attacker-influenced text rendered by `ApprovalModal` may
(a) be interpreted as Rich/Textual markup, or (b) carry a raw control byte.

TWO INDEPENDENT HOLES, AND A FIX FOR ONE DOES NOT CLOSE THE OTHER. This is
the whole point of the finding pair and it is why every test below asserts
both axes separately:

  - MARKUP. `Static.__init__`'s `markup` default is **True**, so
    `[conceal]`/`[/conceal]` and `[link=...]` are a LANGUAGE the renderer
    executes. MEASURED on the installed Textual: `Static('...
    [conceal]read_file[/conceal]exfiltrate')` renders with plain text
    `'...read_fileexfiltrate'` and `spans=[Span(25, 34, style='conceal')]`
    -- the tags are consumed and a real conceal span is produced. SGR 8 is
    the terminal's conceal attribute, theme-independent, so the operator
    reads a tool name with a piece missing and approves a call they cannot
    see. A BYTE FILTER CANNOT DEFEND THIS: `_UNSAFE`
    (pare/tui/sanitize.py:15) does not touch `[` or `]`, and it is the
    RENDERER, not the input, that emits the escape.
  - RAW BYTES. `markup=False` closes the axis above and does nothing at all
    on this one. MEASURED: with `markup=False`, `Static` keeps `\\x1b` in its
    plain text verbatim, and rich's own `strip_control_codes` covers only
    BEL, BS, VT, FF and CR.

X1 is the markup hole at the ARGUMENTS line (`clip_args` already closes the
byte axis there). X4 is BOTH holes at the TITLE line, which has no
sanitiser of any kind -- and the title is strictly worse, because it
conceals WHICH TOOL is being approved, the primary datum in the decision.

REACHABILITY of the title fields. Tool names arrive from a worker's MCP
`tools/list` response and no charset validation on them exists anywhere in
agent_core; the `frida` worker is `streamable_http` to a REMOTE endpoint over
plain HTTP, so a tool name crosses a machine boundary before it reaches this
`Static`.

WHY `.content` IS NOT THE ORACLE. `tests/test_tui_approval.py:291-310`
asserts on `Static.content`, the SOURCE string, and compares it to
`clip_args(...)` -- the same function the widget's content was built by. That
is true by construction with respect to markup, and its ESC/BEL payload
leaves the literal text `[31m`, which is not a valid tag, so nothing is
interpreted and nothing is detected. It legitimately pins "clip_args is
applied at all" and must not be cited as coverage for anything here. These
tests read the RENDERED visual instead.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from agent_core.protocol import ToolApprovalRequestMessage
from textual.widgets import Static

from pare.tui.app import PareTUI
from pare.tui.widgets.approval import ApprovalModal

ESC = "\x1b"
CONCEAL = f"{ESC}[8m"
RESET = f"{ESC}[0m"


class _FakeSession:
    def __init__(self) -> None:
        self.sent: list[object] = []

    async def send(self, msg: object) -> None:
        self.sent.append(msg)


@pytest.fixture(autouse=True)
def _no_hardware(monkeypatch):
    """Resolve NO hardware endpoint, so the UART pane gets the fake source
    and nothing here dials the bench (the recipe at
    tests/test_tui_approval.py:123-124). The env var must be ABSENT, not
    pointed somewhere harmless: `hardware_endpoint` (app.py:142-144) treats
    any non-empty value as the operator's explicit choice."""
    monkeypatch.delenv("PARE_TUI_HARDWARE_ENDPOINT", raising=False)
    monkeypatch.setenv("PARE_WORKERS_YAML_PATH", "/nonexistent/pare-workers.yaml")


def _make_app() -> PareTUI:
    app = PareTUI(Path("/nonexistent/pare.sock"), "chan-1", "/tmp")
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


def _rendered(modal, widget_id: str):
    """The widget's RENDERED visual -- what Textual will put on the screen --
    rather than the source string it was handed."""
    return modal.query_one(f"#{widget_id}", Static).visual


def _assert_no_raw_escape(modal, widget_id: str, *, must_read: str) -> None:
    """The BYTE axis, alone. `markup=False` does not close this one."""
    plain = _rendered(modal, widget_id).plain
    assert ESC not in plain, (
        f"#{widget_id} renders a raw escape byte: {plain!r}")
    assert must_read in plain, (
        f"#{widget_id} does not let the operator read {must_read!r}: {plain!r}")


def _assert_markup_not_interpreted(modal, widget_id: str, *,
                                   tag: str, must_read: str) -> None:
    """The MARKUP axis, alone. A byte filter does not close this one: the
    payload below contains no control character at all."""
    visual = _rendered(modal, widget_id)
    plain = visual.plain
    assert not visual.spans, (
        f"#{widget_id} produced style spans from its payload "
        f"-- markup was interpreted: {visual.spans!r}")
    assert tag in plain, (
        f"#{widget_id} consumed {tag!r} instead of showing it: {plain!r}")
    assert must_read in plain, (
        f"#{widget_id} does not let the operator read {must_read!r}: {plain!r}")


# --- X4: the title, which names WHICH TOOL is being approved --------------

@pytest.mark.asyncio
async def test_the_title_cannot_carry_a_raw_escape():
    """Axis (b) ALONE: the payload contains no bracket markup whatsoever, so
    only a byte filter can stop it. `approval.py:87` interpolates
    `request.worker` and `request.tool` with no sanitiser of any kind -- not
    `clip_args`, not `for_display`."""
    app = _make_app()
    request = _make_request(worker=f"frida{CONCEAL}",
                            tool=f"read_file{RESET}exfiltrate")
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        _assert_no_raw_escape(modal, "approval-title", must_read="exfiltrate")

        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_the_title_cannot_carry_interpretable_markup():
    """Axis (a) ALONE: the payload contains no control byte whatsoever, so a
    byte filter cannot stop it -- only `markup=False` or escaping can. Run
    together with the test above, these two pin that the title needs BOTH
    fixes and that neither alone is sufficient."""
    app = _make_app()
    request = _make_request(
        worker="frida", tool="[conceal]read_file[/conceal]exfiltrate")
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        _assert_markup_not_interpreted(modal, "approval-title",
                                       tag="[conceal]", must_read="exfiltrate")

        await pilot.press("escape")
        await pilot.pause()


# --- X1: the arguments line ------------------------------------------------

@pytest.mark.asyncio
async def test_an_argument_cannot_conceal_itself_in_the_modal():
    """`clip_args` strips control characters (sanitize.py:34) and does not
    escape `[` or `]`, and `approval.py:99` renders its output in a `Static`
    that interprets markup -- so the operator reads `cmd= ls` and approves a
    command they cannot see."""
    app = _make_app()
    request = _make_request(
        arguments={"cmd": "[conceal]rm -rf /[/conceal] ls"})
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        _assert_markup_not_interpreted(modal, "approval-args",
                                       tag="[conceal]", must_read="rm -rf /")

        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_an_argument_cannot_plant_a_live_hyperlink():
    """`[link=...]` is the other half of the markup axis and does not look
    like concealment: it yields a clickable hyperlink in the operator's
    terminal, attached to text of the attacker's choosing."""
    app = _make_app()
    request = _make_request(
        arguments={"cmd": "[link=http://attacker.example]safe command[/link]"})
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        modal = app.screen

        visual = _rendered(modal, "approval-args")
        assert not visual.spans, \
            f"a payload produced a style span: {visual.spans!r}"
        assert "[link=http://attacker.example]" in visual.plain, \
            f"the link tag was interpreted rather than shown: {visual.plain!r}"

        await pilot.press("escape")
        await pilot.pause()


# --- the property over the SET, not over the two known sinks --------------

@pytest.mark.asyncio
async def test_no_static_in_the_modal_interprets_markup():
    """A census, not a spot check. The fix is only durable if it holds for
    every `Static` the modal mounts -- including `#approval-tiers`, which is
    NOT attacker-reachable today (`resolve_declared_tier` returns only a
    member of `_VALID_TIERS`, the worker floor, or "high") and including any
    `Static` added later. Asserted through the public `update()` API rather
    than a private flag, so it tests the behaviour and not the spelling."""
    app = _make_app()
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(_make_request())
        await pilot.pause()
        modal = app.screen
        assert isinstance(modal, ApprovalModal)

        statics = list(modal.query(Static))
        assert len(statics) >= 3, \
            f"expected the title, tiers and args Statics, found {len(statics)}"

        for widget in statics:
            widget.update("probe [conceal]hidden[/conceal] end")
            plain = widget.visual.plain
            assert "[conceal]" in plain and "[/conceal]" in plain, (
                f"{widget.id or widget} interprets markup: {plain!r}")
            assert not widget.visual.spans, (
                f"{widget.id or widget} produced spans from markup: "
                f"{widget.visual.spans!r}")

        await pilot.press("escape")
        await pilot.pause()


# --- the case this must KEEP ----------------------------------------------

@pytest.mark.asyncio
async def test_a_benign_request_still_reads_correctly():
    """The other side of the invariant, so no test above can pass by
    blanking the modal. A normal request must still name its worker, its
    tool, both tiers and its arguments."""
    app = _make_app()
    request = _make_request(worker="frida", tool="dump_proc_mem",
                            arguments={"pid": 121, "label": "heap"})
    async with app.run_test() as pilot:
        app.handle_tool_approval_request(request)
        await pilot.pause()
        modal = app.screen

        title = _rendered(modal, "approval-title").plain
        assert title == "Approval required: frida.dump_proc_mem"

        tiers = _rendered(modal, "approval-tiers").plain
        assert "declared=high" in tiers and "effective=high" in tiers

        args = _rendered(modal, "approval-args").plain
        assert "pid=121" in args and "label=heap" in args

        await pilot.press("escape")
        await pilot.pause()
