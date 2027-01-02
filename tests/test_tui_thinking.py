"""The model's reasoning in the TUI: live while it arrives, then kept in the
transcript as dim text."""
import pytest
from textual.widgets import RichLog, Static

from agent_core.protocol import (
    ResponseMessage, StreamChunkMessage, ThinkingChunkMessage, ToolProgressMessage,
)
from pare.tui.widgets.transcript import Committed, TurnRenderer
from tests.test_tui_operator_fixes import _index, _lines, _make_app, _Session

THINK = ThinkingChunkMessage
TEXT = StreamChunkMessage


@pytest.fixture(autouse=True)
def _no_hardware(monkeypatch):
    monkeypatch.delenv("PARE_TUI_HARDWARE_ENDPOINT", raising=False)


def _feed(*msgs):
    renderer = TurnRenderer()
    return renderer, [entry for m in msgs for entry in renderer.feed(m)]


# --- TurnRenderer ----------------------------------------------------------

def test_reasoning_is_committed_when_the_answer_starts():
    renderer, out = _feed(THINK("a"), THINK("b"))
    assert (renderer.thinking, renderer.is_thinking, out) == ("ab", True, [])
    assert renderer.feed(TEXT("x")) == [Committed("thinking", "ab")]
    assert (renderer.thinking, renderer.is_thinking, renderer.live) == ("", False, "x")


def test_text_before_reasoning_is_committed_first():
    renderer, out = _feed(TEXT("first"), THINK("then"))
    assert out == [Committed("markdown", "first")]
    assert renderer.live == ""


def test_reasoning_is_committed_before_a_tool_line():
    _, out = _feed(THINK("why"), ToolProgressMessage(tool="grep", arguments={}))
    assert [e.kind for e in out] == ["thinking", "plain"]


def test_hidden_reasoning_is_signalled_and_commits_nothing():
    renderer, out = _feed(THINK())
    assert renderer.is_thinking and out == []
    assert renderer.feed(TEXT("x")) == []
    assert not renderer.is_thinking


@pytest.mark.parametrize("close", ["flush", "end_turn"])
def test_closing_commits_and_clears_reasoning(close):
    renderer, _ = _feed(THINK("a"))
    assert getattr(renderer, close)() == [Committed("thinking", "a")]
    assert not renderer.is_thinking and renderer.thinking == ""


def test_reasoning_does_not_affect_the_duplicate_check():
    _, out = _feed(THINK("a"), TEXT("one"), THINK("b"), TEXT("two"),
                   ResponseMessage(text="onetwo"))
    assert [e.text for e in out] == ["a", "one", "b", "two"]


# --- the app ---------------------------------------------------------------

def _live(app) -> str:
    return str(app.query_one("#live-thinking", Static).render())


def _shown(app) -> bool:
    return app.query_one("#thinking-area").display


async def test_reasoning_is_live_then_kept_as_dim_text(tmp_path):
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        assert not _shown(app)
        session.deliver(THINK("checking the "), THINK("[bold]header"))
        await pilot.pause()
        assert _shown(app)
        assert "checking the [bold]header" in _live(app)
        assert not any("header" in line for line in _lines(app))

        session.deliver(TEXT("It is a CRC."), ResponseMessage(text="It is a CRC."))
        await pilot.pause()
        assert not _shown(app)
        lines = _lines(app)
        assert _index(lines, "checking the [bold]header") < _index(lines, "It is a CRC.")
        strip = app.query_one("#transcript", RichLog).lines[_index(lines, "checking the")]
        assert all(seg.style and seg.style.dim for seg in strip if seg.text.strip())


async def test_hidden_reasoning_shows_the_area_without_text(tmp_path):
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        before = _lines(app)
        session.deliver(THINK())
        await pilot.pause()
        assert _shown(app)
        assert _live(app).strip() == ""
        session.deliver(TEXT("x"))
        await pilot.pause()
        assert not _shown(app)
        assert _lines(app) == before


async def test_long_reasoning_keeps_its_end_visible(tmp_path):
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(THINK("START " + "word " * 2000 + "END"))
        await pilot.pause()
        await pilot.pause()
        assert _live(app).endswith("END") and "START" not in _live(app)
        scroll = app.query_one("#thinking-scroll")
        assert scroll.scroll_offset.y == scroll.max_scroll_y > 0
        area = app.query_one("#chat-area").region.height
        assert scroll.region.height <= area * 0.3 + 1


async def test_reasoning_cannot_carry_escapes_to_the_screen(tmp_path):
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(THINK("plan \x1b[8mhidden\x1b[0m " + chr(0x202E) + "rtl"))
        await pilot.pause()
        for bad in ("\x1b", chr(0x202E)):
            assert bad not in _live(app)
        assert "hidden" in _live(app)
        session.deliver(TEXT("x"))
        await pilot.pause()
        body = "\n".join(_lines(app))
        assert "hidden" in body
        for bad in ("\x1b", chr(0x202E)):
            assert bad not in body
