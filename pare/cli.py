"""PARE terminal CLI entry point.

Wires agent_core's generic REPL (`run_repl`) to PARE's config — same
`socket_path` the daemon binds — and a renderer. Run the daemon first
(`python -m pare`), then this in a second terminal:

    pare-cli              # console script, or
    python -m pare.cli

agent_core.adapters.cli is a library (no __main__); each agent provides its
own launcher so it can supply its config + renderer.
"""
from __future__ import annotations

import asyncio
import os
import secrets
from datetime import datetime

from agent_core.adapters.cli import _default_format, run_repl
from pare.config import load_config
from pare.tui.sanitize import for_display_text


class _PareRenderer:
    """Renderer for the agent_core REPL `Renderer` protocol (splash +
    format_message), which is also this front end's ONLY sanitisation
    chokepoint.

    X6's fix closed the TUI, whose transcript funnels through
    `_write_entry`. This is the OTHER front end, and it had no chokepoint at
    all: `format_message` used to return None for every message, which
    deferred to agent_core's `_default_format`, and that returns `msg.text`
    verbatim. Measured before this fix -- ESC and U+202E both survive
    byte-identically, so a prompt-injected model addressed the operator's
    terminal directly through `pare-cli`. The same ~30 upstream sources X6
    enumerates reach here, by a path that never touched
    `pare/tui/sanitize.py`.

    `pare/tui/__init__.py` describes the TUI as "the operator surface that
    replaces pare-cli", but `pare-cli` remains a declared console script
    (`pyproject.toml:20`) and is installed and runnable, so this is a live
    surface rather than a legacy path.

    WHY THIS DELEGATES rather than formatting each type itself: returning a
    string from `format_message` REPLACES the default rendering, so writing
    PARE's own `f"Error: {msg.error}"` here would duplicate upstream wording
    that then drifts, and -- worse -- a message type added upstream would
    fall through to the unsanitised default again. Sanitising the OUTPUT of
    `_default_format` covers every type, present and future, with one
    filter and no duplicated formatting.

    The cost is a dependence on a private upstream name across a pinned
    package boundary. That is deliberate and it FAILS CLOSED: if
    `_default_format` is renamed or removed, the import raises at module
    load and `pare-cli` does not start, rather than starting and quietly
    rendering unsanitised. `tests/test_cli_renderer_sanitizes.py` asserts
    the name still resolves so a version bump breaks loudly in CI first.

    BOTH SIDES OF A STREAMED TURN MUST GO THROUGH HERE. `_TurnPrinter.emit`
    suppresses a closing `ResponseMessage` that merely repeats what was
    streamed by comparing the two RENDERED strings. Sanitising only the
    response would make them diverge and print every streamed turn twice --
    measured, not theorised, against a half-sanitising renderer. Because
    this method filters whatever `_default_format` produced, both the chunk
    and the response take the same path and the comparison still holds.
    """

    def splash(self) -> str:
        return "PARE — Personal Agentic Reverse Engineer. Type a message, or /help."

    def format_message(self, msg) -> str | None:
        # Never returns None: None would re-open the unsanitised default.
        return for_display_text(_default_format(msg))


def _new_channel_id() -> str:
    """Mint a fresh per-launch channel id (cli-<YYYYMMDD>-<HHMMSS>).

    Each pare-cli invocation gets its own channel, so the conversation starts
    clean and is persisted to its own transcript file under
    <vault>/_channels/pare/<id>/history.jsonl — instead of every launch sharing
    (and replaying) the daemon's cli-default channel, which leaked context
    across unrelated sessions."""
    # W6: the timestamp alone is one-second granularity with no entropy,
    # so two launches inside the same second minted the SAME id. That is
    # not a theoretical collision -- `ChannelStore` replays an existing
    # transcript on first access and a long-lived daemon serves both
    # sessions one cached `Conversation`, so the second launch opened with
    # the first's conversation replayed in and both appended to one
    # history.jsonl: exactly the cross-session leak this function exists to
    # prevent. MEASURED before the fix: 2000 calls inside one second
    # returned one distinct id.
    #
    # `token_hex` rather than a counter or a pid: a counter resets with the
    # process, and two `pare-cli` launches are two processes, so a
    # per-process counter collides for precisely the case this fixes. A pid
    # is reused by the OS and is not random. The suffix stays inside
    # agent_core's `^[A-Za-z0-9_-]+$` channel-id class -- an id that failed
    # it would be replaced by the shared `cli-default` channel, making the
    # leak unconditional instead of same-second.
    #
    # The timestamp prefix is kept, and kept first: it is what an operator
    # greps for and what sorts `<vault>/_channels/pare/<id>/` by launch time.
    return datetime.now().strftime("cli-%Y%m%d-%H%M%S-") + secrets.token_hex(4)


def main() -> None:
    config = load_config()
    asyncio.run(run_repl(config.socket_path, _PareRenderer(),
                         channel_id=_new_channel_id(), cwd=os.getcwd()))


if __name__ == "__main__":
    main()
