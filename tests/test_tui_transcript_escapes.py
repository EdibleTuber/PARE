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

SCOPE. These cover the two chat-reply surfaces: the transcript funnel, and
the in-progress `Markdown(id="live-reply")` the streamed reply is painted
into before it is committed. The live block is a SEPARATE sink that
`_write_entry` never sees -- `_render_live_reply` (app.py:835) calls
`live.update(text)` directly -- so cleaning the funnel left the operator
reading unfiltered model output for the whole time a reply was streaming.
It needs ONE axis, not two: MEASURED on the installed Textual, the live
block emits raw ESC verbatim but renders `[link=...]`, `[bold red]` and
`[dim]` LITERALLY, because `Markdown` parses markdown and not Textual
markup. See `test_the_in_progress_reply_cannot_conceal_text` below.

Still out of scope: the approval modal (its own file,
test_tui_approval_escapes.py), the `StatusBar` row
(test_tui_statusbar_integrity.py), and `/snapshot`'s CLI rendering, which
never reaches a TUI sink at all.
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
from textual.geometry import Region
from textual.widgets import Input, Markdown, RichLog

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


# --- the live block (app.py:845): the reply while it is still streaming ---

def _live_lines(app) -> list[str]:
    """The in-progress reply exactly as Textual will hand it to the
    terminal. `Markdown` composes one child block per paragraph, so the
    strips come from the children, not from the container."""
    live = app.query_one("#live-reply", Markdown)
    out: list[str] = []
    for block in live.children:
        for strip in block.render_lines(Region(0, 0, 120, 8)):
            out.append(strip.text)
    return out


async def test_the_in_progress_reply_cannot_conceal_text(tmp_path):
    """The window this closes is the whole streaming duration, which is
    exactly when the operator is watching. `_render_live_reply` passes
    `self._turn.live` -- raw accumulated model tokens -- straight to
    `Markdown.update`, and no `ResponseMessage` has arrived yet, so
    `_write_entry` has not run and cannot have filtered it.

    The payload deliberately splits the escape across two chunks, the ESC
    introducer landing at the end of the first. That is the shape a filter
    sitting in the wrong place would be expected to miss -- but it does NOT
    discriminate, and saying so is the point: MEASURED, filtering the two
    chunks separately gives a result byte-identical to filtering the
    accumulated text, because every member of `_UNSAFE` is a single
    character and so cannot straddle a boundary. The split is kept because
    it is the realistic shape of streamed output, not because it is an
    oracle for the fix's location. Nothing here pins that location.
    """
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(StreamChunkMessage(token=f"Scan complete.{ESC}"))
        session.deliver(StreamChunkMessage(token="[8m Found nothing."))
        await pilot.pause()
        await pilot.pause()

        lines = _live_lines(app)
        assert lines, "the live block rendered nothing; the oracle is vacuous"
        offenders = [line for line in lines if ESC in line]
        assert not offenders, (
            f"raw ESC reached the live reply sink: {offenders!r}")
        assert "Found nothing" in "\n".join(lines), (
            "the concealed text must become visible, not be dropped")


async def test_the_live_block_still_renders_markdown(tmp_path):
    """The case the live filter must KEEP, and the reason it is only ONE
    axis. Textual's `Markdown` does not interpret Textual markup -- a
    `[bold red]` tag renders literally -- so the fix here must NOT be
    `markup=False` or an escaping pass, both of which would be answering
    the wrong axis. Markdown emphasis must still be consumed and styled."""
    session = _Session()
    app = _make_app(tmp_path, session)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        session.deliver(StreamChunkMessage(token="A **bold** claim"))
        session.deliver(StreamChunkMessage(token=" and `code`."))
        await pilot.pause()
        await pilot.pause()

        body = "\n".join(_live_lines(app))
        assert "bold" in body and "code" in body
        assert "**bold**" not in body, "markdown was no longer parsed"
        assert "�" not in body, (
            f"the byte filter damaged a benign live reply: {body!r}")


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
