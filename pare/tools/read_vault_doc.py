"""read_vault_doc — fetch a vault document, or some of its lines, over the retrieval service.

Companion to the framework `search_vault` builtin: `search_vault` returns hits
with a `path` field (`"{id}.md"`); this tool takes that `path`, recovers the
`doc_id`, and returns the document's text. A hit's `lines` are file lines, and the
service returns the whole file, so the same numbers work here. RAG-only — no local filesystem
access, so PARE never needs PAL's vault mounted locally.
"""
from __future__ import annotations

import json
import sys
from typing import Any, ClassVar

from agent_core.tools.base import Tool

_MAX_CONTENT_CHARS = 20000


def _line_number(value: Any, default: int) -> int | None:
    """A 1-based line number, or None if value is not one."""
    if value is None or value == "":
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = int(value)
    except (ValueError, OverflowError):
        return None
    return number if number >= 1 and (isinstance(value, str) or number == value) else None


class ReadVaultDoc(Tool):
    name: ClassVar[str] = "read_vault_doc"
    description: ClassVar[str] = (
        "Read a vault document found via search_vault. Pass the `path` value "
        "from a search_vault result. For part of a long document, also pass "
        "start_line and end_line: a result's `lines` gives the range that "
        "matched, so start a little before it. Returns JSON: {status, name, "
        "summary, lines: [first, last], total_lines, content}. If the text is "
        "too long for one call, next_line says where to continue."
    )
    parameters: ClassVar[dict] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "The `path` field from a search_vault result, e.g. 'AI/agents.md'.",
            },
            "start_line": {
                "type": "integer",
                "description": "First line to read, counted from 1. Default 1.",
            },
            "end_line": {
                "type": "integer",
                "description": "Last line to read. Default: as far as fits.",
            },
        },
        "required": ["path"],
    }
    requires: ClassVar[tuple[str, ...]] = ("retrieval",)

    async def run(self, args: dict[str, Any], ctx: Any) -> str:
        path = (args.get("path") or "").strip()
        if not path:
            return json.dumps({"status": "error", "reason": "'path' parameter is required."})
        doc_id = path[:-3] if path.endswith(".md") else path
        if not doc_id:
            return json.dumps({"status": "error", "path": path,
                               "reason": "Invalid path: resolves to an empty doc_id."})
        start = _line_number(args.get("start_line"), 1)
        end = _line_number(args.get("end_line"), sys.maxsize)
        if start is None or end is None or end < start:
            return json.dumps({"status": "error", "path": path, "reason": (
                "start_line and end_line must be whole numbers from 1, with "
                "end_line not before start_line.")})
        try:
            doc = await ctx.agent.retrieval.get_document(doc_id)
        except FileNotFoundError:
            return json.dumps({"status": "error", "path": path,
                               "reason": f"Document not found: {path}"})
        except Exception as exc:
            return json.dumps({"status": "error", "path": path,
                               "reason": f"{type(exc).__name__}: {exc}"})
        content = doc.get("content", "") or ""
        # Split as the index does, so its line numbers mean the same lines.
        lines = content.split("\n")
        if start > len(lines):
            return json.dumps({"status": "error", "path": path, "reason": (
                f"start_line {start} is past the end: the document has {len(lines)} lines.")})
        end = min(end, len(lines))
        taken: list[str] = []
        size = 0
        for line in lines[start - 1:end]:
            size += len(line) + 1
            if taken and size > _MAX_CONTENT_CHARS:
                break
            taken.append(line)
        last = start + len(taken) - 1
        text = "\n".join(taken)
        if len(text) > _MAX_CONTENT_CHARS:  # a single line over the limit
            text = text[:_MAX_CONTENT_CHARS] + "\n…[rest of this line left out]"
        result = {
            "status": "ok",
            "name": doc.get("name") or doc_id,
            "summary": doc.get("summary", ""),
            "lines": [start, last],
            "total_lines": len(lines),
            "content": text,
        }
        if last < end:
            result["next_line"] = last + 1
        return json.dumps(result)
