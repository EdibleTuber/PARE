"""Deterministic, width-clipped table rendering for /snapshot.

Pure functions: the command runs in the daemon and yields a string over a
socket, so it cannot see the user's TTY or spawn a pager — columns are clipped
to a conservative fixed width instead of allowed to hard-wrap.

WIDTHS ARE MEASURED IN TERMINAL CELLS, NOT CODE POINTS. `len()` counts code
points, and an East Asian Wide/Fullwidth character occupies two terminal
columns, so `len()` under-measures exactly the data this table receives most
often: Android app labels arrive CJK from the worker (see
`frida_views.py`, `/apps`). Measured skew on one real label,
`微信支付宝应用程序管理器`: 12 code points, 24 terminal columns.

Note the behaviour this corrects, because it is a trade and not a pure win:
while widths were computed with `len()`, an under-measured column OVERFLOWED
the bound instead of truncating, so no characters were ever lost -- only the
alignment was wrong. Measuring in cells means such a value is now clipped to
fit. That is what this module is for (the daemon cannot see the TTY, so the
bound has to hold), and every clip is marked with an ellipsis, so it is
visible rather than silent.
"""
from __future__ import annotations

from rich.cells import cell_len, set_cell_size


def _clip(value: str, width: int) -> str:
    """Clip to `width` TERMINAL COLUMNS, marking any clip with an ellipsis.

    `set_cell_size` is what makes this correct for wide characters: it will
    not split one down the middle, and it pads or trims to an exact cell
    count. The ellipsis costs one cell, hence `width - 1`; at `width == 1`
    that leaves `set_cell_size(value, 0)` and the result is the ellipsis
    alone, which is still exactly one cell.
    """
    if cell_len(value) <= width:
        return value
    return set_cell_size(value, max(0, width - 1)) + "…"


def _pad(value: str, width: int) -> str:
    """`str.ljust` pads to a code-point count, which is the same bug as
    measuring with `len()`: a CJK value would be padded as though it were
    half as wide and every column after it would shift. Pad by cells."""
    return value + " " * max(0, width - cell_len(value))


def _as_row(row) -> dict:
    """Coerce one row to a mapping, so a malformed row costs its own cell
    rather than the whole table.

    `rows: list[dict]` is not enforced at runtime, and the callers pass
    worker-supplied values straight in (`frida_views.py`), so a buggy or
    hostile worker could make one row a string and take the operator's
    entire snapshot with it: `rows[0].keys()` raised `AttributeError`, the
    daemon caught it, logged it and returned an ErrorMessage, and the
    operator got nothing. Loud and contained, but nothing.

    For a diagnostic view that is the wrong trade -- rendering what was
    given, imperfectly and visibly, beats rendering nothing. A non-mapping
    row becomes a single `value` column, which keeps it VISIBLE; dropping
    it would leave a shorter table that looks complete, the same silent
    omission this module's `dict.fromkeys` comment below was written about.
    """
    if hasattr(row, "keys") and hasattr(row, "get"):
        return row
    return {"value": row}


def render_table(rows: list[dict], max_width: int = 100) -> str:
    if not rows:
        return "(no rows)"
    rows = [_as_row(r) for r in rows]
    # EVERY row's keys, not just the first row's. Taking `rows[0].keys()`
    # dropped any key absent from the first row with no error and no marker,
    # and the omission is SILENT -- the operator sees a complete-looking
    # table. It is also influenceable: the party supplying the rows chooses
    # their order, so it could decide which columns exist by controlling
    # which row lands first.
    #
    # `dict.fromkeys` is what makes this deterministic, which this module's
    # docstring promises: it keeps first-appearance order, where a set would
    # not. `cell` below already reads `r.get(c, "")`, so a row missing a
    # column renders blank and stays aligned.
    cols = list(dict.fromkeys(key for row in rows for key in row))
    cell = {c: [str(r.get(c, "")) for r in rows] for c in cols}
    # Natural width per column, then shrink the widest until the line fits.
    widths = {c: max(cell_len(c), *(cell_len(v) for v in cell[c])) for c in cols}
    sep = 2  # spaces between columns
    def line_len() -> int:
        return sum(widths.values()) + sep * (len(cols) - 1)
    while line_len() > max_width and any(w > 6 for w in widths.values()):
        widest = max(widths, key=lambda c: widths[c])
        widths[widest] -= 1
    def fmt(vals: list[str]) -> str:
        return (" " * sep).join(_pad(_clip(v, widths[c]), widths[c])
                                for c, v in zip(cols, vals)).rstrip()
    out = [fmt(cols), fmt(["-" * widths[c] for c in cols])]
    out += [fmt([cell[c][i] for c in cols]) for i in range(len(rows))]
    # `line[:max_width]` sliced by code point here too, which is how a wide
    # line escaped the bound it was supposed to be held to. Trim by cells.
    return "\n".join(
        line if cell_len(line) <= max_width else set_cell_size(line, max_width)
        for line in out
    )


def render_catalog(sources: list[dict]) -> str:
    if not sources:
        return "(no snapshots captured yet)"
    return "\n".join(f"{s['count']:>6}  {s['source']}" for s in sources)
