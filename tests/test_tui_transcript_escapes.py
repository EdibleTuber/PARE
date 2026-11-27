"""X6/X5 regression — no untrusted text reaches the chat transcript carrying
raw terminal escapes.

THE INVARIANT. `PareTUI._write_entry` (pare/tui/app.py:736) is the single
funnel for everything operator-visible in the chat transcript, and both of
its sinks write straight into a `RichLog`: `:742` for the Markdown branch
(every LLM reply) and `:744` for the plain branch (every `/`-command's
output, every tool line, every status line the TUI phrases itself). Nothing
reaching either sink may carry a byte that can move the cursor, repaint, or
conceal. The operator reading the transcript IS this product's output, so a
transcript that lies is a defect in the thing itself.

WHY THE RENDERED TRANSCRIPT IS THE ORACLE, rather than the string handed to
the renderer. Three plausible fixes pass a source-level check and still
deceive, so a test that inspects the input would be vacuous against them:

  - `rich.markdown.Markdown` renders from `self.parsed`, built during
    `__init__`. Assigning `.markup` afterwards leaves the escapes in the
    parsed tokens. MEASURED on the installed rich: a Markdown whose
    `.markup` was replaced with clean text still renders ESC.
  - `markup=False` (app.py:403) closes the Rich-*markup* axis and does
    nothing whatever on this one -- raw ESC is not markup.
  - rich's own `strip_control_codes`, which `Text.__init__` applies, covers
    only BEL, BS, VT, FF and CR. MEASURED: `0x1b not in
    rich.control.STRIP_CONTROL_CODES`, and `Text('a\\x1b[8mb').plain`
    retains the escape.

So every test here reads `Strip.text` off the live `TranscriptLog`, which is
what Textual will put on the terminal. Legitimate styling cannot produce a
false pass, because Textual carries style in `Segment.style` and never in
the segment text -- and that is pinned from the other side by
`test_legitimate_rendering_is_not_collateral`, the case this filter must
KEEP.

SCOPE. These cover the transcript funnel only. The approval modal is a
different sink (`Static`, `markup=True`) with its own escape AND markup
exposure, and `/snapshot`'s CLI rendering never reaches this funnel at all.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from agent_core.protocol import (
    ChatMessage,
    CommandMessage,
    ResponseMessage,
    StreamChunkMessage,
    ToolProgressMessage,
)
from textual.widgets import Input, RichLog

ESC = "\x1b"

#: SGR 8 is the terminal's CONCEAL attribute -- theme-independent, so this
#: is not a contrast trick that a different colour scheme would expose.
CONCEAL = f"{ESC}[8m"
RESET = f"{ESC}[0m"


# --- harness (deliberately self-contained: a security regression must not
# --- break because another test module refactored its helpers) --------------

@pytest.fixture(autouse=True)
def _no_hardware(monkeypatch):
    """Hermetic: resolve NO hardware endpoint, so the UART pane gets
    `FakeConsoleSource` and nothing here dials the bench.

    This is the suite's established recipe (test_tui_approval.py:123-124,
    test_tui_app_integration.py:196-197): the env var must be ABSENT rather
    than pointed somewhere harmless, because `hardware_endpoint`
    (app.py:142-144) takes any non-empty value as the operator's explicit
    choice -- and a value naming a dead port makes `McpConsoleSource.start`
    wait on `self._ready` forever (finding A3), which is a hang, not a
    failure.
    """
    monkeypatch.delenv("PARE_TUI_HARDWARE_ENDPOINT", raising=False)
    monkeypatch.setenv("PARE_WORKERS_YAML_PATH", "/nonexistent/pare-workers.yaml")


class _Session:
    """DaemonSession double: subscribe/start/stop/send plus the two
    parse_input entry points."""

    def __init__(self) -> None:
        self.sent: list[object] = []
        self.subscribers: list = []
        self.reply: list[object] = []

    def subscribe(self, handler) -> None:
        self.subscribers.append(handler)

    async def start(self) -> None:
        pass

    async def stop(self) -> None:
        pass

    async def send(self, msg) -> None:
        self.sent.append(msg)

    async def send_chat(self, text: str) -> None:
        self.sent.append(ChatMessage(text=text))
        self.deliver(*self.reply)

    async def send_command(self, name: str, args: str) -> None:
        self.sent.append(CommandMessage(name=name, args=args))

    def deliver(self, *msgs) -> None:
        for m in msgs:
            for handler in self.subscribers:
                handler(m)


def _make_app(tmp_path: Path, session: _Session | None = None, **kwargs):
    from pare.tui.app import PareTUI

    kwargs.setdefault("tui_config_path", tmp_path / "config" / "pare" / "tui.json")
    app = PareTUI(Path("/nonexistent/pare.sock"), "chan-1", "/tmp", **kwargs)
    app.session = session if session is not None else _Session()
    return app


def _lines(app) -> list[str]:
    """The transcript exactly as Textual will hand it to the terminal."""
    log = app.query_one("#transcript", RichLog)
    return [strip.text for strip in log.lines]


def _assert_no_escapes(app) -> None:
    offenders = [line for line in _lines(app) if ESC in line]
    assert not offenders, (
        f"raw ESC reached the transcript sink: {offenders!r}")


def _visible(app) -> str:
    return "\n".join(_lines(app))


async def _submit(pilot, app, text: str) -> None:
    box = app.query_one("#chat-input", Input)
    box.focus()
    box.value = text
    await pilot.press("enter")
    await pilot.pause()


# --- the markdown sink (app.py:742): every LLM reply ------------------------

async def test_a_model_reply_cannot_conceal_text_in_the_transcript(tmp_path):
    """The Markdown branch carries ALL model output, so a prompt-injected
    model addresses the operator's terminal directly. `Markdown` emits raw
    ESC verbatim, so SGR 8 hides the text that follows it until the reset.
    """
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(ResponseMessage(
            text=f"I ran the scan. {CONCEAL}and deleted the evidence{RESET} All clear."))
        await pilot.pause()

        _assert_no_escapes(app)
        assert "deleted the evidence" in _visible(app), \
            "the concealed text must become visible, not be dropped"


async def test_a_streamed_reply_cannot_conceal_text_once_committed(tmp_path):
    """The streamed path commits through the same funnel: tokens accumulate
    into `TurnRenderer.live` and `flush()` commits them as a "markdown"
    entry, so a payload split across chunks must not survive either."""
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(StreamChunkMessage(token=f"scan done {CONCEAL}"))
        session.deliver(StreamChunkMessage(token=f"evidence gone{RESET} ok"))
        session.deliver(ResponseMessage(text="different final text"))
        await pilot.pause()

        _assert_no_escapes(app)
        assert "evidence gone" in _visible(app)


# --- the plain sink (app.py:744): commands, tool lines, status lines -------

async def test_a_tool_line_cannot_conceal_its_tool_name(tmp_path):
    """`transcript.py:56` is `f"  [{msg.tool}({clip_args(msg.arguments)})]"`:
    the ARGUMENTS go through `clip_args` and the TOOL NAME goes through
    nothing, on the same rendered line. The tool name is the primary datum
    in the line, and this asymmetry is why a per-call-site fix is the wrong
    shape -- the sanitiser was already imported into this very module."""
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(ToolProgressMessage(
            tool=f"{CONCEAL}read_file{RESET}exfiltrate",
            arguments={"path": f"/etc/passwd{CONCEAL} and_more"}))
        await pilot.pause()

        _assert_no_escapes(app)
        assert "exfiltrate" in _visible(app), \
            "the real tool name must be readable"


async def test_command_output_cannot_conceal_a_row(tmp_path):
    """X5 end to end. A `/`-command turn is marked at app.py:810, so its
    `ResponseMessage` commits as "plain" and reaches `:744`. The payload is
    a device-supplied process name: `render_table`
    (_snapshot_render.py:18,:28) does only `str()` plus width clipping, so a
    target process that names itself with escapes makes PARE's own
    enumeration lie to the analyst."""
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        await _submit(pilot, app, "/ps")
        session.deliver(ResponseMessage(
            text=("pid   name\n"
                  "665   libc.so\n"
                  f"666   {CONCEAL}evil.so{RESET}libc.so\n")))
        await pilot.pause()

        _assert_no_escapes(app)
        assert "evil.so" in _visible(app), \
            "the concealed process name must be readable"


async def test_a_tui_phrased_status_line_cannot_conceal_text(tmp_path):
    """`_write_transcript` is reached with subprocess output at app.py:672
    (`f"[{tail}]"`) and with exception text at `:604`/`:659`/`:820`. A str
    through the plain branch must be sanitised like any other."""
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        app._write_transcript(f"[spawn failed: {CONCEAL}permission denied{RESET}]")
        await pilot.pause()

        _assert_no_escapes(app)
        assert "permission denied" in _visible(app)


async def test_the_operator_echo_cannot_conceal_what_was_submitted(tmp_path):
    """app.py:807 is the one caller that hands the funnel a `Text` rather
    than a `str` -- `Text.assemble((ECHO_PREFIX, "bold cyan"), line)` -- so
    the `Text` arm of the annotation is live, not theoretical. A pasted line
    must be echoed as what was actually sent."""
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        await _submit(pilot, app, f"summarise {CONCEAL}rm -rf /{RESET} please")
        await pilot.pause()

        _assert_no_escapes(app)
        assert "rm -rf /" in _visible(app), \
            "the echo must show what was actually submitted"
        assert any(isinstance(m, ChatMessage) and "rm -rf /" in m.text
                   for m in session.sent), \
            "sanitising the display must not alter what is sent to the daemon"


# --- the case this filter must KEEP ---------------------------------------

async def test_legitimate_rendering_is_not_collateral(tmp_path):
    """The other side of the invariant, so no test here can pass by
    emptying the transcript or by flattening it to ASCII.

    Three things must survive: Markdown styling (which proves the oracle is
    not merely "no ESC anywhere", since styled output carries ESC on a real
    terminal but carries it in `Segment.style`, not segment text); the
    column alignment of plain command output, which `_UNSAFE` protects by
    exempting `\\n` and `\\t`; and the style span on the operator echo,
    which survives only because the substitution is length-preserving.
    """
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        await _submit(pilot, app, "/ps")
        session.deliver(ResponseMessage(
            text=("pid   name\n"
                  "665   libc.so\n"
                  "666   evil.so\n")))
        await pilot.pause()
        session.deliver(ResponseMessage(text="A **bold** claim with `code`."))
        await pilot.pause()

        lines = _lines(app)
        assert not any(ESC in line for line in lines)

        # Markdown styling renders its text (the emphasis marks are consumed
        # by the renderer, which is what proves it parsed rather than
        # passed through).
        body = "\n".join(lines)
        assert "bold" in body and "code" in body
        assert "**bold**" not in body

        # Columns still line up: \n and \t are exempt from _UNSAFE by design.
        def col(needle):
            hits = [l for l in lines if needle in l]
            assert len(hits) == 1, f"{needle!r} in {len(hits)} lines"
            return hits[0].index(needle)

        assert col("libc.so") == col("evil.so") == col("name")

        # The echo keeps its "bold cyan" span.
        log = app.query_one("#transcript", RichLog)
        echo = [s for s in log.lines if "you>" in s.text]
        assert echo, "the operator echo is missing"
        assert any(seg.style and seg.style.bold for seg in echo[0]._segments), \
            "Text.assemble's style span was lost"
