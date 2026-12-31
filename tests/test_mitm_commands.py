import json
import os

import pytest
from pare.commands.mitm import Mitm


class _Block:
    def __init__(self, text):
        self.type = "text"; self.text = text


class _Result:
    def __init__(self, payload):
        self.isError = False; self.content = [_Block(json.dumps(payload))]


class _Pool:
    def __init__(self, payload):
        self._payload = payload; self.calls = []

    async def call_tool(self, worker, tool, args, ctx=None, capture=True):
        self.calls.append((worker, tool, args))
        return _Result(self._payload)


_LOADED = type("M", (), {"unavailable_reason": staticmethod(lambda name: None)})()


class _Agent:
    def __init__(self, pool):
        self.tool_pool = pool
        self.worker_manager = _LOADED


class _Ctx:
    def __init__(self, agent):
        self.agent = agent


async def _run(raw, agent):
    return [m async for m in Mitm().run(raw, _Ctx(agent))]


async def test_status_calls_capture_health():
    agent = _Agent(_Pool({"summary": "proxy reachable — 3 flows, 1 tls-errors",
                          "reachable": True, "flows": 3, "tls_errors": 1}))
    msgs = await _run("status", agent)
    assert "3 flows" in msgs[-1].text
    assert ("mitm", "capture_health", {}) in agent.tool_pool.calls


async def test_up_invokes_launcher(monkeypatch):
    calls = {}

    async def fake_launch(subcommand):
        calls["ran"] = subcommand
        return 0, "mitm daemon up (proxy :8080, ui :8081, control :8788)"

    monkeypatch.setattr("pare.commands.mitm._launch_daemon", fake_launch)
    agent = _Agent(_Pool({}))
    msgs = await _run("up", agent)
    assert calls.get("ran") == "up" and "daemon up" in msgs[-1].text


async def test_up_when_daemon_not_on_path_is_friendly(monkeypatch):
    async def fake_launch(subcommand):
        raise FileNotFoundError("pare-mitm-daemon")

    monkeypatch.setattr("pare.commands.mitm._launch_daemon", fake_launch)
    agent = _Agent(_Pool({}))
    msgs = await _run("up", agent)  # must not raise
    assert len(msgs) == 1
    assert "install" in msgs[-1].text.lower()
    assert "pare-mitm-mcp" in msgs[-1].text


async def test_down_invokes_launcher(monkeypatch):
    calls = {}

    async def fake_launch(subcommand):
        calls["ran"] = subcommand
        return 0, "mitm daemon down"

    monkeypatch.setattr("pare.commands.mitm._launch_daemon", fake_launch)
    agent = _Agent(_Pool({}))
    msgs = await _run("down", agent)
    assert calls.get("ran") == "down" and "daemon down" in msgs[-1].text


async def test_unknown_subcommand_yields_usage_and_makes_no_calls(monkeypatch):
    called = {}

    async def fake_launch(subcommand):
        called["ran"] = subcommand
        return 0, "should not run"

    monkeypatch.setattr("pare.commands.mitm._launch_daemon", fake_launch)
    agent = _Agent(_Pool({}))
    msgs = await _run("foo", agent)
    assert len(msgs) == 1
    assert "unknown" in msgs[-1].text.lower()
    assert "up" in msgs[-1].text and "down" in msgs[-1].text and "status" in msgs[-1].text
    assert agent.tool_pool.calls == []  # no worker call
    assert "ran" not in called  # no subprocess launch


# --- W15: the install path handed to the operator ---------------------------

@pytest.mark.skipif(
    os.environ.get("GITHUB_ACTIONS") == "true",
    reason="checks a path on the operator's host, which a CI runner does not have")
def test_the_install_hint_points_at_a_directory_that_exists():
    """W15. `_NOT_FOUND` is yielded verbatim on the `/mitm up` path when the
    daemon executable is missing, so it is the one command an operator reads
    at the exact moment nothing works. It has twice named a directory that a
    checkout move had left behind.

    Asserts the PROPERTY -- whatever path the message carries must be a real
    directory with a pyproject.toml, so `pip install -e` on it can succeed --
    rather than pinning today's path, which would have to be edited by the
    next host migration instead of failing it. This is the check the earlier
    migration lacked: it moved the machine-read `command:` paths and left the
    human-read hints behind, and nothing noticed because nothing read them.
    """
    import re
    from pathlib import Path

    from pare.commands.mitm import _NOT_FOUND

    paths = re.findall(r"pip install -e (\S+)", _NOT_FOUND)
    assert paths, f"no install path found in the hint: {_NOT_FOUND!r}"
    for raw in paths:
        p = Path(raw).expanduser()
        assert p.is_dir(), (
            f"the install hint operators are given points at {raw!r}, which "
            f"is not a directory on this host — the command cannot run"
        )
        assert (p / "pyproject.toml").is_file(), (
            f"{raw!r} has no pyproject.toml, so `pip install -e` on it fails"
        )


def test_the_quickstart_quotes_the_live_error_message():
    """The troubleshooting table in docs/mitm-quickstart.md reproduces this
    message so an operator can match what they saw against a row. That makes
    it a copy of a literal in another file, which is the rotting-citation
    class this audit keeps finding.

    Asserted as a RELATIONSHIP -- the doc contains whatever the constant
    currently says -- so changing the message fails this test instead of
    silently desynchronising the table. It does not pin the text, so the
    message stays free to change.
    """
    from pathlib import Path

    from pare.commands.mitm import _NOT_FOUND

    doc = (Path(__file__).resolve().parents[1]
           / "docs" / "mitm-quickstart.md").read_text(encoding="utf-8")
    assert _NOT_FOUND in doc, (
        "docs/mitm-quickstart.md no longer quotes the live _NOT_FOUND text, "
        "so its troubleshooting row cannot be matched against what the "
        "operator actually sees"
    )


async def test_the_launcher_is_found_without_the_venv_on_path(tmp_path, monkeypatch):
    """systemd starts the daemon by the venv's python without putting the
    venv's bin/ on PATH, so a bare `pare-mitm-daemon` is not found there."""
    import sys

    from pare.commands import mitm

    launcher = tmp_path / "pare-mitm-daemon"
    launcher.write_text("#!/bin/sh\necho \"launched $1\"\n")
    launcher.chmod(0o755)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python"))
    monkeypatch.setenv("PATH", "/nonexistent")

    assert await mitm._launch_daemon("up") == (0, "launched up")
