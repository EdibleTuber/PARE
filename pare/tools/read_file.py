"""read_file: read or search a text file in the operator's project.

The project is the folder holding `.pare/`, found from where the operator
launched PARE. Nothing outside it is readable, and neither are likely secrets.
Declarative tools are not gated (see `PareAgent.handle_chat`), so there is no
approval to fall back on and a refused file stays refused.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from fnmatch import fnmatch
from pathlib import Path
from typing import Any, ClassVar

from agent_core.tools.base import Tool

from pare.project_slug import find_project_marker
from pare.tools.read_vault_doc import _line_number

_MAX_FILE_BYTES = 50 * 1024 * 1024
_MAX_CONTENT_CHARS = 20000
_MAX_LINE_CHARS = 2000
_CONTEXT_LINES = 2

_SECRET_DIRS = frozenset({".ssh", ".gnupg", ".aws", ".git"})
_SECRET_FILES = (
    ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks",
    "*.keystore", "*.kdbx", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519",
    ".netrc", ".git-credentials", ".npmrc", ".pypirc", "credentials",
)
_SECRET_EXAMPLES = (".example", ".sample", ".template")

# Terminal sequences, then any other control or text-direction character.
# Neither can match a newline, so line numbers stay those of the file.
_TERMINAL = (r"\x1b\[[0-?]*[ -/]*[@-~]"
             r"|\x1b\][^\x07\x1b\n]*(?:\x07|\x1b\\)"
             r"|\x1b[()][0-9A-Za-z]")
_CONTROL = (r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f"
            r"\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")
_JUNK = re.compile(f"{_TERMINAL}|{_CONTROL}")


class _Refused(Exception):
    """Why a file is not read, in words for the model and the operator."""


class ReadFile(Tool):
    name: ClassVar[str] = "read_file"
    description: ClassVar[str] = (
        "Read a text file from the operator's project folder, such as a saved "
        "UART log or notes. Use it when the operator names a file. Pass the path "
        "as given. For a long file, pass `search` to get only the lines that "
        "contain some text, or start_line and end_line for a part. Returns JSON: "
        "{status, path, lines: [first, last], total_lines, content}, with "
        "`matches` for a search. If there is more, next_line says where to "
        "continue. Files outside the project, and likely secrets, are refused."
    )
    parameters: ClassVar[dict] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "The file, e.g. 'uart_session.log' or '~/Projects/cam/boot.log'.",
            },
            "search": {
                "type": "string",
                "description": "Plain text to find, ignoring case. Not a pattern.",
            },
            "start_line": {
                "type": "integer",
                "description": "First line to read or search, counted from 1. Default 1.",
            },
            "end_line": {
                "type": "integer",
                "description": "Last line to read or search. Default: the end of the file.",
            },
        },
        "required": ["path"],
    }
    requires: ClassVar[tuple[str, ...]] = ("config",)

    async def run(self, args: dict[str, Any], ctx: Any) -> str:
        path = str(args.get("path") or "").strip()
        try:
            start = _line_number(_option(args, "start_line"), 1)
            end = _line_number(_option(args, "end_line"), sys.maxsize)
            if start is None or end is None or end < start:
                raise _Refused("start_line and end_line must be whole numbers from 1, "
                               "with end_line not before start_line.")
            file = _resolve(path, getattr(ctx, "cwd", None),
                            ctx.agent.config.project_marker or ".pare")
            # Off the event loop: a large log takes a moment to read and clean.
            result = await asyncio.to_thread(
                _read, file, start, end, _option(args, "search"))
        except (_Refused, OSError) as exc:
            return json.dumps({"status": "error", "path": path, "reason": str(exc)})
        return json.dumps({"status": "ok", "path": str(file), **result}, ensure_ascii=False)


def _option(args: dict[str, Any], name: str) -> Any:
    """An optional argument. Models also write "None" for one they don't want."""
    value = args.get(name)
    return None if value in (None, "", "None", "null") else value


def _resolve(path: str, cwd: str | None, marker: str) -> Path:
    """The real file behind `path`, if the model may read it."""
    if not path or "\x00" in path:
        raise _Refused("a path is required.")
    marker_dir = find_project_marker(cwd, marker=marker, home=Path.home()) if cwd else None
    if marker_dir is None:
        raise _Refused(f"files can only be read from a project folder. Start PARE "
                       f"inside one, or create {marker}/ in the folder to use.")
    root = marker_dir.parent
    try:
        # Links are followed first, so the checks apply to the real file.
        file = (Path(cwd) / os.path.expanduser(path)).resolve()
    except (OSError, RuntimeError) as exc:
        raise _Refused(f"bad path: {exc}") from exc
    if not file.is_relative_to(root):
        raise _Refused(f"outside the project. Only files in {root} can be read; "
                       f"the operator can copy the file there.")
    parts = [p.casefold() for p in file.relative_to(root).parts]
    if marker.casefold() in parts:
        raise _Refused(f"{marker}/ holds PARE's own data. Use search_capture for captures.")
    if _is_secret(parts):
        raise _Refused("this looks like a secret (a key, password or .env file), so it "
                       "is not read.")
    if not file.exists():
        raise _Refused(f"no such file: {file}")
    if file.is_dir():
        raise _Refused(f"{file} is a folder. Give the path of a file in it.")
    if not file.is_file():
        raise _Refused(f"{file} is not a regular file.")
    return file


def _is_secret(parts: list[str]) -> bool:
    if not parts:
        return False
    if _SECRET_DIRS.intersection(parts):
        return True
    return (not parts[-1].endswith(_SECRET_EXAMPLES)
            and any(fnmatch(parts[-1], pattern) for pattern in _SECRET_FILES))


def _load(file: Path) -> tuple[list[str], str]:
    """The file's lines without junk, and a description of what was removed."""
    with file.open("rb") as f:
        data = f.read(_MAX_FILE_BYTES + 1)
    if len(data) > _MAX_FILE_BYTES:
        raise _Refused(f"too large to read: over {_MAX_FILE_BYTES // (1024 * 1024)} MB.")
    nuls = data.count(0)
    text = data.replace(b"\x00", b"").decode("utf-8", errors="replace")
    if nuls > 0.6 * len(data) or _looks_binary(text[:65536]):
        raise _Refused(f"{file} is not a text file.")
    text, junk = _JUNK.subn("", text)
    # A lone carriage return redraws a line, as a progress counter does.
    text = re.sub(r"\r+(?=\n|\Z)", "", text).replace("\r", " ")
    lines = text.split("\n")
    if lines[-1] == "" and (not data or data.endswith(b"\n")):
        lines.pop()
    counts = [f"{n} {what}{'' if n == 1 else 's'}" for n, what in
              ((nuls, "NUL byte"), (junk, "other control code" if nuls else "control code")) if n]
    return lines, " and ".join(counts)


def _looks_binary(sample: str) -> bool:
    bad = sample.count("\ufffd") + len(re.findall(_CONTROL, sample.replace("\x1b", "")))
    return bad > 0.3 * len(sample)


def _read(file: Path, start: int, end: int, search: Any) -> dict[str, Any]:
    lines, removed = _load(file)
    total = len(lines)
    if start > max(total, 1):
        raise _Refused(f"start_line {start} is past the end: the file has {total} lines.")
    end = min(end, total)
    result: dict[str, Any] = {"total_lines": total}
    if removed:
        result["removed"] = removed
    if search is None:
        wanted = range(start, end + 1)
        needle, hits = None, []
    else:
        needle = re.compile(re.escape(str(search)), re.IGNORECASE)
        hits = [n for n in range(start, end + 1) if needle.search(lines[n - 1])]
        result["matches"] = len(hits)
        wanted = sorted({n for hit in hits for n in
                         range(max(start, hit - _CONTEXT_LINES),
                               min(end, hit + _CONTEXT_LINES) + 1)})

    out: list[str] = []
    size = 0
    shown: list[int] = []
    is_hit = set(hits)
    for n in wanted:
        line = f"{n}{':' if needle is None or n in is_hit else '-'} {_clip(lines[n - 1], needle)}"
        if shown and needle is not None and n > shown[-1] + 1:
            line = "--\n" + line
        size += len(line) + 1
        if shown and size > _MAX_CONTENT_CHARS:
            if needle is None:
                result["next_line"] = n
            elif later := [hit for hit in hits if hit >= n]:
                result["next_line"] = max(n, later[0] - _CONTEXT_LINES)
            break
        out.append(line)
        shown.append(n)
    if shown:
        result["lines"] = [shown[0], shown[-1]]
    result["content"] = "\n".join(out)
    return result


def _clip(line: str, needle: re.Pattern[str] | None) -> str:
    """Shorten a very long line, keeping the match in view."""
    if len(line) <= _MAX_LINE_CHARS:
        return line
    match = needle.search(line) if needle else None
    first = max(0, match.start() - _MAX_LINE_CHARS // 2) if match else 0
    part = line[first:first + _MAX_LINE_CHARS]
    return (f"{'…' if first else ''}{part}… [line cut: characters {first + 1}-"
            f"{first + len(part)} of {len(line)}]")
