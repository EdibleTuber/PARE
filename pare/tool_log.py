"""ToolLog: which tools really ran in a turn, for the line under the answer.

In one session the model claimed the firmware worker had refused a file when
it had not called the worker at all. PARE knows which calls ran, so it says so
itself. The line is shown to the operator and is kept out of the conversation:
a model that sees the line in its own past answers can learn to write one.

One ToolLog per turn. A call the repeat guard blocked, or one never reached
because the turn was handed back, did not run and is not counted.
"""
from __future__ import annotations

import json


def call_failed(name: str, result: str | None) -> bool:
    """Did this call fail, going by the raw result?

    Prefixes, not substrings: a decompiled method or a log can contain
    "call failed:" as ordinary content. `name` is the model-facing tool name,
    which is what agent_core puts in front of its own failure texts.
    """
    if not result:
        return False
    if result.startswith((f"{name} call failed:", f"{name} returned an error:",
                          f"Error in {name}:", f"Unknown tool: {name}")):
        return True
    if not result.lstrip().startswith("{"):
        return False
    try:
        data = json.loads(result)
    except (ValueError, RecursionError):
        return False
    return bool(data.get("error")) or data.get("status") == "error"


class ToolLog:
    def __init__(self) -> None:
        self._ran: dict[str, list[int]] = {}      # name -> [calls, failures]

    def record(self, name: str, result: str | None) -> None:
        counts = self._ran.setdefault(name, [0, 0])
        counts[0] += 1
        counts[1] += call_failed(name, result)

    def line(self) -> str:
        parts = []
        for name, (calls, failed) in self._ran.items():
            part = f"{name} ×{calls}" if calls > 1 else name
            if failed:
                part += " (failed)" if failed == calls else f" ({failed} failed)"
            parts.append(part)
        return "Tools run: " + (", ".join(parts) or "none")

    def under(self, answer: str) -> str:
        """The answer as the operator sees it."""
        return f"{answer}\n\n{self.line()}"
