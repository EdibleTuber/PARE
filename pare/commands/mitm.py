"""/mitm — operator control for the HTTPS-traffic daemon + worker."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from collections.abc import AsyncIterator

from agent_core.commands.base import Command
from agent_core.protocol.messages import ResponseMessage


_NOT_FOUND = (
    "pare-mitm-daemon not found — install the worker into PARE's venv, from "
    "the PARE folder: .venv/bin/pip install -e ../pare-mitm-mcp --no-deps")
# W15: this path has to exist on the operator's host, because the message is
# read when the worker is missing. It is relative because the checkouts sit side
# by side, in different places on different hosts. tests/test_mitm_commands.py
# checks it.


class DaemonNotFound(Exception):
    """Raised when the pare-mitm-daemon executable can't be found."""


def _launcher() -> str:
    """The launcher beside this interpreter, else whatever PATH finds.

    systemd starts the daemon by the venv's python and does not put the venv's
    bin/ on PATH, so the bare name alone is not found there.
    """
    beside = os.path.join(os.path.dirname(sys.executable), "pare-mitm-daemon")
    return beside if os.access(beside, os.X_OK) else "pare-mitm-daemon"


async def _launch_daemon(subcommand: str) -> tuple[int, str]:
    """Run `pare-mitm-daemon <subcommand>` and return (rc, full output).

    The full output is relayed, not just the last line: `up` prints the
    mitmweb UI URL (which carries the auth token) on its own line, and the
    operator needs that to open the side-by-side view.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            _launcher(), subcommand,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    except FileNotFoundError:
        raise DaemonNotFound(_NOT_FOUND)
    out, _ = await proc.communicate()
    return proc.returncode or 0, (out or b"").decode().strip()


def _result_text(result) -> str:
    for block in getattr(result, "content", []) or []:
        if getattr(block, "type", None) == "text":
            return block.text
    return "{}"


_SUBCOMMANDS = ("up", "down", "status")


class Mitm(Command):
    name = "mitm"
    args = "[up|down|status]"
    description = "Start / stop / check the HTTPS-traffic (mitmproxy) daemon"

    async def run(self, raw_args: str, ctx) -> AsyncIterator:
        sub = raw_args.strip().split()[0] if raw_args.strip() else "status"

        if sub not in _SUBCOMMANDS:
            yield ResponseMessage(
                text=f"unknown /mitm subcommand {sub!r} — usage: /mitm {self.args}")
            return

        if sub in ("up", "down"):
            try:
                rc, output = await _launch_daemon(sub)
            except (DaemonNotFound, FileNotFoundError):
                yield ResponseMessage(text=_NOT_FOUND)
                return
            prefix = "" if rc == 0 else f"(exit {rc}) "
            yield ResponseMessage(text=prefix + (output or f"started pare-mitm-daemon {sub}"))
            return

        # status (default)
        from pare.commands._frida import unavailable
        why = unavailable(ctx, "mitm")
        if why:
            yield ResponseMessage(text=why)
            return
        result = await ctx.agent.tool_pool.call_tool("mitm", "capture_health", {}, ctx=ctx)
        if getattr(result, "isError", False):
            yield ResponseMessage(text=_result_text(result))
            return
        try:
            payload = json.loads(_result_text(result))
        except (json.JSONDecodeError, ValueError):
            yield ResponseMessage(
                text="mitm capture_health returned no/invalid JSON — is the "
                     "daemon running? (/mitm up)")
            return
        yield ResponseMessage(text=payload.get("summary", "no status"))
