"""PARE-local protocol messages, registered with agent_core's registry.

Generic primitives (Chat, Command, StreamChunk, Response, Error, ToolProgress,
approval messages) live in agent_core.protocol. Registering here means
encode_message/decode_message round-trip these types too — PAL does the same
in pal/protocol.py.
"""
from dataclasses import dataclass

from agent_core.protocol import register_message


@register_message
@dataclass
class PaneActivityMessage:
    """One slice of operator-visible device activity, logged through the
    daemon because no TUI code path opens a capture store -- the TUI sends
    this message instead, and the daemon owns every store write.

    NOT because a lock prevents it. An earlier version of this docstring
    said the daemon "holds an exclusive flock on it", which was wrong in
    three ways: the flock is on a SIDECAR file (`.pare/daemon.lock`), not on
    the store; it is taken only for a project cwd, so a non-project launch
    resolving to the XDG fallback gets no lock at all; and an advisory flock
    stops only another process that also asks for it, which is why its own
    error text says "another PARE daemon holds ...". It could never have
    stopped a TUI process from opening the db.

    No line numbers: the old citation was exact when written and had already
    drifted onto unrelated code, and correcting it would only reset the clock
    until the next edit of capture_store.py. The mechanism is named instead,
    which stays true.

    kind: "sent" (the operator wrote these bytes) or "observed" (they came
    back from the device). cursor_start/cursor_end locate the slice in the
    worker's cursor space; for "sent" they are equal, since a write occupies
    no range in the read cursor.
    """
    source: str
    session: str
    kind: str
    data_b64: str
    cursor_start: int
    cursor_end: int
    channel_id: str | None = None
    cwd: str | None = None
    type: str = "pane_activity"
