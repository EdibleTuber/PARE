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
from typing import Any, ClassVar, Iterator, NamedTuple

from agent_core.tools.base import Tool

from pare.project_slug import find_project_marker
from pare.tools.read_vault_doc import _line_number

_MAX_FILE_BYTES = 50 * 1024 * 1024
_MAX_CONTENT_CHARS = 20000
_MAX_LINE_CHARS = 2000      # a longer line is searched a piece at a time
_AROUND_MATCH_CHARS = 200   # shown either side of a match in such a line
_CONTEXT_LINES = 2
_MAX_SEARCH_CHARS = 1000

_SECRET_DIRS = frozenset({".ssh", ".gnupg", ".aws", ".git"})
_SECRET_FILES = (
    ".env", ".env.*", ".envrc", "*.env", "*.pem", "*.ppk", "*.key", "*.p12", "*.pfx", "*.jks",
    "*.keystore", "*.kdbx", "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*",
    ".netrc", ".git-credentials", ".npmrc", ".pypirc", "credentials",
)
_NOT_SECRET = (".example", ".sample", ".template", ".pub")
_BACKUP = re.compile(r"(~|\.(bak|old|orig|save|swp))+$")

_BINARY_HEADS = (b"\x7fELF", b"PK\x03\x04", b"\x1f\x8b", b"\x89PNG", b"SQLite format 3\x00")

# Terminal sequences, then any other control, text-direction or invisible character.
# Neither can match a newline, so line numbers stay those of the file.
_TERMINAL = (r"\x1b\[[0-?]*[ -/]*[@-~]"
             r"|\x1b\][^\x07\x1b\n]*(?:\x07|\x1b\\)"
             r"|\x1b[PX^_][^\x1b\n]*\x1b\\"
             r"|\x1b[ -/]*[0-~]")
_CONTROL = (r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f"
            r"\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069"
            "\u200b\u2060\ufeff\U000e0000-\U000e007f]")
_JUNK = re.compile(f"{_TERMINAL}|{_CONTROL}")


class _Refused(Exception):
    """Why a file is not read, in words for the model and the operator."""


class ReadFile(Tool):
    name: ClassVar[str] = "read_file"
    description: ClassVar[str] = (
        "Read a text file from the operator's project folder, such as a saved "
        "UART log or notes. Use it when the operator names a file. Pass the path "
        "as given. For a long file, pass `search` to get only the parts that "
        "contain some text, instead of reading it all. Returns JSON: {status, "
        "path, lines: [first, last], total_lines, content}, and `matches` for a "
        "search, counted from where it started. If there is more, next_line says "
        "where to continue: call again with it as start_line, with next_char as "
        "start_char if given, and with the same search. Files outside the "
        "project, and likely secrets, are refused."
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
            "start_char": {
                "type": "integer",
                "description": "Where to start within start_line. Only for a next_char.",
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
            char = _line_number(_option(args, "start_char"), 1)
            if start is None or end is None or char is None or end < start:
                raise _Refused("start_line, end_line and start_char must be whole numbers "
                               "from 1, with end_line not before start_line.")
            search = str(_option(args, "search") or "")
            if len(search) > _MAX_SEARCH_CHARS:
                raise _Refused(f"search is limited to {_MAX_SEARCH_CHARS} characters.")
            config = ctx.agent.config
            file = _resolve(path, getattr(ctx, "cwd", None), config.project_marker or ".pare")
            # About a tenth of the context window, since a turn may read several pages.
            page = max(1000, min(_MAX_CONTENT_CHARS, config.context_window_tokens // 10 * 3))
            # Off the event loop: a large log takes a moment to read and clean.
            result = await asyncio.to_thread(_read, file, start, char, end, search, page)
        except (_Refused, OSError) as exc:
            return _dump({"status": "error", "path": path[:200], "reason": str(exc)[:600]})
        if args.get("search") == "None":
            result["note"] = "search 'None' was taken as no search. To find the word, use 'none'."
        return _dump({"status": "ok", "path": str(file), **result})


def _dump(result: dict[str, Any]) -> str:
    """JSON that can always be stored as UTF-8, whatever bytes a file name holds."""
    text = json.dumps(result, ensure_ascii=False)
    return text.encode("utf-8", errors="replace").decode("utf-8")


def _option(args: dict[str, Any], name: str) -> Any:
    """An optional argument. Models also write "None" for one they don't want."""
    value = args.get(name)
    return None if value in (None, "", "None") else value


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
    if marker.casefold() in parts or file.is_relative_to(marker_dir.resolve()):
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
    name = _BACKUP.sub("", parts[-1])
    return (not name.endswith(_NOT_SECRET)
            and any(fnmatch(name, pattern) for pattern in _SECRET_FILES))


def _load(file: Path) -> tuple[list[str], str]:
    """The file's lines without junk, and a description of what was removed."""
    with file.open("rb") as f:
        size = os.fstat(f.fileno()).st_size
        data = f.read(size) if size <= _MAX_FILE_BYTES else b""
    if size > _MAX_FILE_BYTES:
        raise _Refused(f"too large to read: over {_MAX_FILE_BYTES // (1024 * 1024)} MB.")
    nuls = data.count(0)
    text = data.replace(b"\x00", b"").decode("utf-8", errors="replace")
    if data.startswith(_BINARY_HEADS) or (data and not text) or _looks_binary(text[:65536]):
        raise _Refused(f"{file} is not a text file, or not in UTF-8.")
    if "\n" not in text:
        text = text.replace("\r", "\n")  # some terminals log with these alone
    text, junk = _JUNK.subn("", text)
    # A lone carriage return redraws a line, as a progress counter does.
    # The lookbehind keeps a long run of them from being scanned once per character.
    text = re.sub(r"(?<!\r)\r+(?=\n|\Z)", "", text)
    text = re.sub(r"\r+", " ", text)
    lines = text.split("\n")
    if lines[-1] == "" and (not data or data.endswith((b"\n", b"\r"))):
        lines.pop()
    counts = [f"{n} {what}{'' if n == 1 else 's'}" for n, what in
              ((nuls, "NUL byte"), (junk, "other control code" if nuls else "control code")) if n]
    return lines, " and ".join(counts)


def _looks_binary(sample: str) -> bool:
    bad = sample.count("\ufffd") + len(re.findall(_CONTROL, sample.replace("\x1b", "")))
    return bad > 0.3 * len(sample)


class _Piece(NamedTuple):
    line: int
    first: int         # index of its first character in the line
    text: str
    is_match: bool = True
    note: str = ""


def _read(file: Path, start: int, char: int, end: int, search: str,
          page: int) -> dict[str, Any]:
    lines, removed = _load(file)
    total = len(lines)
    if start > max(total, 1):
        raise _Refused(f"start_line {start} is past the end: the file has {total} lines.")
    end = min(end, total)
    result: dict[str, Any] = {"total_lines": total}
    if removed:
        result["removed"] = removed
    if search:
        needle = re.compile(re.escape(search), re.IGNORECASE)
        result["matches"] = sum(
            1 for n in range(start, end + 1)
            for _ in needle.finditer(lines[n - 1], char - 1 if n == start else 0))
        pieces = _found(lines, needle, start, char - 1, end)
    else:
        pieces = (_Piece(n, skip, lines[n - 1][skip:]) for n in range(start, end + 1)
                  for skip in [char - 1 if n == start else 0])

    out: list[str] = []
    size = 0
    shown: list[int] = []
    for piece in pieces:
        where = f" (from character {piece.first + 1})" if piece.first else ""
        label = f"{piece.line}{where}{':' if piece.is_match else '-'} "
        if search and shown and piece.line > shown[-1] + 1:
            label = "--\n" + label
        text = piece.text + piece.note
        room = page - size - len(label) - 1
        if len(text) > room and shown:
            # Lines around the last match are not worth another call.
            if piece.is_match or any(needle.search(lines[n - 1])
                                     for n in range(piece.line, end + 1)):
                result["next_line"] = piece.line
                if piece.first:
                    result["next_char"] = piece.first + 1
            break
        if len(text) > room and not search:
            result["next_line"] = piece.line
            result["next_char"] = piece.first + room + 1
            text = text[:room]
        out.append(label + text)
        shown.append(piece.line)
        if "next_line" in result:
            break
        size += len(label) + len(text) + 1
    if shown:
        result["lines"] = [shown[0], shown[-1]]
    result["content"] = "\n".join(out)
    return result


def _found(lines: list[str], needle: re.Pattern[str], start: int, skip: int,
           end: int) -> Iterator[_Piece]:
    """Each matching line with the lines around it, in order and once each. One
    at a time, because a page needs few of them even when every line matches."""
    done = start - 1
    for hit in range(start, end + 1):
        line, pos = lines[hit - 1], skip if hit == start else 0
        if not needle.search(line, pos):
            continue
        for n in range(max(done + 1, hit - _CONTEXT_LINES), hit):
            yield _around(lines, n)
        if len(line) <= _MAX_LINE_CHARS:
            yield _Piece(hit, 0, line)
        else:
            yield from _windows(hit, line, needle, pos)
        done = hit
        for n in range(hit + 1, min(end, hit + _CONTEXT_LINES) + 1):
            if needle.search(lines[n - 1]):
                break
            yield _around(lines, n)
            done = n


def _around(lines: list[str], n: int) -> _Piece:
    line = lines[n - 1]
    note = (f"… [line cut: {_MAX_LINE_CHARS} of {len(line)} characters]"
            if len(line) > _MAX_LINE_CHARS else "")
    return _Piece(n, 0, line[:_MAX_LINE_CHARS], False, note)


def _windows(n: int, line: str, needle: re.Pattern[str], pos: int) -> Iterator[_Piece]:
    """The parts of a very long line that hold matches. Nearby ones share a part."""
    first = last = None
    for match in needle.finditer(line, pos):
        begin = max(pos, match.start() - _AROUND_MATCH_CHARS)
        stop = min(len(line), match.end() + _AROUND_MATCH_CHARS)
        if first is not None and begin <= last and stop - first <= _MAX_LINE_CHARS:
            last = stop
            continue
        if first is not None:
            yield _Piece(n, first, line[first:last])
        first, last = begin, stop
    yield _Piece(n, first, line[first:last])
