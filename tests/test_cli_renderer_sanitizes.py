"""`pare-cli` is a SECOND operator surface, and X6's fix never touched it.

X6 was filed and fixed as "the TUI has exactly ONE chokepoint for everything
operator-visible in the chat transcript" — true of the TUI, and the TUI is
not the only front end. `pare/cli.py` wires agent_core's generic REPL
(`run_repl`), and `_PareRenderer.format_message` returned None for every
message, so everything fell through to agent_core's `_default_format`, which
returns `msg.text` verbatim. Measured before the fix: ESC and U+202E both
survive byte-identically, so a prompt-injected model addresses the
operator's terminal directly through `pare-cli`.

`pare/tui/__init__.py` calls the TUI "the operator surface that replaces
pare-cli", but `pare-cli` is still a declared console script
(`pyproject.toml:20`) and is installed and runnable, so it is a live surface
and not a legacy path.

These tests assert the PROPERTY -- no unsafe byte reaches the printed string
-- rather than any particular filter output, so they survive a change of
replacement character.
"""
from __future__ import annotations

import re

import pytest

from agent_core.protocol.messages import (
    ErrorMessage,
    ResponseMessage,
    StreamChunkMessage,
    ThinkingChunkMessage,
    ToolProgressMessage,
)

from pare.cli import _PareRenderer

# The property under test, stated independently of the implementation: these
# are the bytes that can move a cursor or repaint a terminal. Deliberately
# written out here rather than imported from pare.tui.sanitize, so that
# widening the production filter cannot silently widen the oracle too.
UNSAFE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")

ATTACK = "before\x1b[2J\x1b[1;31mFORGED TIER\x1b[0m after"


def _rendered(msg) -> str:
    out = _PareRenderer().format_message(msg)
    assert out is not None, (
        f"format_message returned None for {type(msg).__name__}, so it falls "
        "through to agent_core's unsanitised _default_format"
    )
    return out


def test_an_escape_in_a_response_cannot_reach_the_terminal():
    """The headline defect: LLM completions arrive as ResponseMessage."""
    assert not UNSAFE.search(_rendered(ResponseMessage(text=ATTACK)))


def test_an_escape_in_a_stream_chunk_cannot_reach_the_terminal():
    """A streamed turn prints chunks live, before any ResponseMessage."""
    assert not UNSAFE.search(_rendered(StreamChunkMessage(token=ATTACK)))


def test_an_escape_in_reasoning_cannot_reach_the_terminal():
    assert not UNSAFE.search(_rendered(ThinkingChunkMessage(token=ATTACK)))


def test_an_escape_in_an_error_cannot_reach_the_terminal():
    """Exception text is attacker-influenced: a tool error can quote input."""
    assert not UNSAFE.search(_rendered(ErrorMessage(error=ATTACK)))


def test_an_escape_in_tool_progress_cannot_reach_the_terminal():
    """Tool arguments are model-chosen, and progress renders them."""
    assert not UNSAFE.search(
        _rendered(ToolProgressMessage(tool="t", arguments={"p": ATTACK}))
    )


def test_sanitising_the_response_but_not_the_stream_would_print_every_turn_twice():
    """THE TRAP, and the reason this test exists as a separate case.

    `_TurnPrinter.emit` suppresses a closing ResponseMessage that merely
    repeats what was streamed, by comparing the RENDERED response against
    the joined RENDERED chunks. Sanitise one side only and they diverge, so
    the whole turn prints a second time -- a visible regression introduced
    by a partial fix. Measured against a half-sanitising renderer before the
    fix landed: it returned the full text instead of the bare newline.

    This asserts the RELATIONSHIP (the duplicate is suppressed), not any
    literal, so it survives a change to either the filter or the formatting.
    """
    from agent_core.adapters.cli import _TurnPrinter

    printer = _TurnPrinter(_PareRenderer())
    printer.emit(StreamChunkMessage(token=ATTACK))
    text, end = printer.emit(ResponseMessage(text=ATTACK))

    assert text == "", (
        "the closing ResponseMessage was not recognised as a duplicate of the "
        "stream, so this turn prints twice -- the two sides are being "
        "rendered through different paths"
    )
    assert end == "\n"


def test_a_turn_that_diverges_from_its_stream_is_still_printed_in_full():
    """The other half of the dedup contract, so the fix cannot pass by
    suppressing everything: a response that genuinely differs from the
    stream must still be emitted."""
    from agent_core.adapters.cli import _TurnPrinter

    printer = _TurnPrinter(_PareRenderer())
    printer.emit(StreamChunkMessage(token="partial"))
    text, _ = printer.emit(ResponseMessage(text="partial plus more"))

    assert "plus more" in text


def test_legitimate_newlines_and_tabs_survive_while_escapes_do_not():
    """The filter must not flatten real output. A CLI response is
    multi-line (tables, `/`-command output), so the newline and tab
    exemption is required, not an oversight -- it is the same exemption
    `for_display` documents.

    BOTH DIRECTIONS IN ONE ORACLE, and that is the point. The `cli`
    reviewer dispatch found (F1) that the original version of this test
    fed a string of only safe characters, so it passed against a renderer
    doing NO sanitisation at all -- MEASURED, not argued: an unsanitised
    mutant passed this and three sibling tests. A one-directional test
    cannot tell "correctly preserves" from "does nothing". Putting an
    escape in the same string makes this discriminate both ways at once,
    so it now fails for an absent filter AND for an over-broad one.
    """
    out = _rendered(ResponseMessage(text="col1\tcol2\nrow1\x1b[2Jrow2"))

    assert "\t" in out and "\n" in out, f"real whitespace was stripped: {out!r}"
    assert not UNSAFE.search(out), f"escape survived: {out!r}"
    # And the newline is still a line break, not something substituted
    # for it -- an over-broad filter cannot pass by replacing it in kind.
    assert len(out.splitlines()) == 2


def test_the_delegation_to_agent_cores_default_format_still_resolves():
    """A STOP-THE-CLOCK guard, not a behaviour test.

    The fix sanitises the output of agent_core's own `_default_format`
    instead of reimplementing the formatting in PARE, so a message type
    added upstream is covered automatically and PARE cannot drift from the
    upstream wording. The cost is a dependence on a private name across a
    pinned package boundary. This test makes that dependence fail LOUDLY on
    a version bump that renames or removes it, rather than silently losing
    sanitisation -- which is exactly how a cross-package guard goes stale.
    """
    from agent_core.adapters import cli as upstream

    fn = getattr(upstream, "_default_format", None)
    assert callable(fn), (
        "agent_core.adapters.cli._default_format is gone or renamed. "
        "pare/cli.py's _PareRenderer delegates to it to sanitise every "
        "message type; update the renderer rather than deleting this test."
    )
    assert fn(ResponseMessage(text="plain")) == "plain"


def test_an_escape_in_a_learning_candidate_cannot_reach_the_terminal():
    """The fifth and last type `_default_format` names explicitly. Raised by
    the `cli` reviewer dispatch (F4) as the one declared type with no test.
    Its `title` and `body` are model-authored, so it is not a formality.
    Covered automatically by the delegation; this test records that the
    delegation is what covers it, so removing the delegation fails here."""
    from agent_core.protocol.messages import LearningCandidateProposalMessage

    assert not UNSAFE.search(
        _rendered(LearningCandidateProposalMessage(
            proposal_id="p1", title=ATTACK, body=ATTACK, trigger_excerpt=ATTACK
        ))
    )


@pytest.mark.parametrize(
    "char,name",
    [("\x1b", "ESC"), ("\x07", "BEL"), ("\r", "CR"), ("\x9b", "C1 CSI"),
     ("\x00", "NUL"), ("\x7f", "DEL")],
)
def test_each_dangerous_byte_class_is_closed(char, name):
    """Per-character rather than one blended string, so a partial filter
    cannot pass by catching the first member of the set."""
    assert not UNSAFE.search(_rendered(ResponseMessage(text=f"a{char}b"))), name
