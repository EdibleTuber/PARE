"""Tests for PARE's CLI launcher (pare.cli).

Covers per-launch channel-id minting: each pare-cli invocation must start a fresh
conversation (its own channel + transcript file) instead of sharing the daemon's
cli-default channel, which leaked context across separate sessions.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from agent_core.channels import validate_channel_id

from pare import cli


def test_new_channel_id_format():
    """Minted ids are cli-<YYYYMMDD>-<HHMMSS>-<hex> so the channel dir is
    human-readable and sorts by launch time on disk.

    UPDATED for W6, and the old version of this docstring is why the finding
    existed: it read "so each launch is unique", which the format alone
    never delivered -- `%H%M%S` is one-second granularity, and two launches
    inside one second minted the same id and shared a replayed conversation.
    The uniqueness claim now belongs to
    `test_channel_ids_are_distinct_within_the_same_second`, which actually
    tests it; this one keeps only the readability contract it can honestly
    assert.

    The trailing entropy is matched loosely on purpose: its width is the
    fix's business, not this test's."""
    cid = cli._new_channel_id()
    assert re.fullmatch(r"cli-\d{8}-\d{6}-[0-9a-f]+", cid), cid


def test_new_channel_id_is_a_valid_channel_id():
    """The minted id must satisfy agent_core's channel_id validation, or
    get_or_create raises."""
    assert validate_channel_id(cli._new_channel_id())


def test_main_passes_a_per_launch_channel_id_to_repl(monkeypatch):
    """main() mints a fresh cli- channel id and hands it to run_repl, so the
    daemon routes to a per-launch channel instead of cli-default."""
    captured: dict = {}

    async def fake_run_repl(socket_path, renderer, channel_id=None, cwd=None):
        captured["socket_path"] = socket_path
        captured["channel_id"] = channel_id
        captured["cwd"] = cwd

    class _FakeConfig:
        socket_path = Path("/ignored.sock")

    monkeypatch.setattr(cli, "load_config", lambda: _FakeConfig())
    monkeypatch.setattr(cli, "run_repl", fake_run_repl)

    cli.main()

    assert captured["channel_id"] is not None
    assert captured["channel_id"].startswith("cli-")
    assert validate_channel_id(captured["channel_id"])
    # cwd is stamped so the daemon can resolve a per-project capture store
    assert captured["cwd"] == os.getcwd()


# --- W6: per-launch channel ids collide inside one second -----------------

def test_channel_ids_are_distinct_within_the_same_second():
    """W6. Both minting sites used `strftime` to one-second granularity with
    no entropy -- `cli-%Y%m%d-%H%M%S` and `tui-%Y%m%d-%H%M%S` -- while
    `pare/cli.py`'s own docstring asserts unconditionally that "Each
    pare-cli invocation gets its own channel". MEASURED before the fix: 2000
    calls inside one second returned exactly ONE distinct id.

    The consequence is the leak the function exists to prevent.
    `ChannelStore` replays an existing transcript on first access, and a
    long-lived daemon serves both sessions one cached `Conversation` -- so
    two same-second launches share a channel, the second opens with the
    first's conversation replayed into it, and both append to one
    history.jsonl.

    Asserts the PROPERTY (every id distinct) over a batch big enough to
    span well under a second, not a format or a length, so the fix is free
    to choose its own entropy shape.
    """
    from pare.cli import _new_channel_id as cli_id
    from pare.tui.app import _new_channel_id as tui_id

    for mint, label in ((cli_id, "cli"), (tui_id, "tui")):
        ids = [mint() for _ in range(2000)]
        assert len(set(ids)) == len(ids), (
            f"{label}: {len(ids)} launches inside one second produced "
            f"{len(set(ids))} distinct channel ids; the colliding launches "
            f"share a conversation and a transcript"
        )


def test_channel_ids_still_pass_the_daemons_validator():
    """The fix's own trap: an id that fails agent_core's
    `_CHANNEL_ID_PATTERN` (`^[A-Za-z0-9_-]+$`) is REPLACED by the
    `cli-default` fallback -- the shared channel this finding is about,
    reached by a different route. Adding entropy in a character outside that
    class would therefore have made the leak unconditional instead of
    same-second.

    So the validator is asserted directly rather than the character class
    being assumed, and against the INSTALLED agent_core rather than a copy
    of its regex here.
    """
    from agent_core.channels import validate_channel_id
    from pare.cli import _new_channel_id as cli_id
    from pare.tui.app import _new_channel_id as tui_id

    for mint, label in ((cli_id, "cli"), (tui_id, "tui")):
        for _ in range(50):
            cid = mint()
            assert validate_channel_id(cid), (
                f"{label}: {cid!r} is rejected by the daemon's validator, so "
                f"it would fall back to the shared cli-default channel"
            )


def test_channel_ids_keep_their_sortable_timestamp_prefix():
    """Entropy must not cost the readable, sortable prefix: the id is what
    an operator greps for in `<vault>/_channels/pare/<id>/` and what orders
    those directories by launch time. Pins the PREFIX contract without
    pinning the entropy."""
    import re
    from pare.cli import _new_channel_id as cli_id
    from pare.tui.app import _new_channel_id as tui_id

    assert re.match(r"^cli-\d{8}-\d{6}", cli_id()), cli_id()
    assert re.match(r"^tui-\d{8}-\d{6}", tui_id()), tui_id()
