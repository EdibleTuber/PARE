# tests/test_snapshot_command.py
import json
import pytest
from agent_core.capture import CaptureStore, CaptureRecord
from pare.commands.snapshot import Snapshot


class _Agent:
    def __init__(self, store): self.capture_store = store


class _Ctx:
    def __init__(self, agent): self.agent = agent


async def _store():
    s = CaptureStore.open_memory()
    await s.write(CaptureRecord(worker="frida", tool="enumerate_processes", session_id=None,
                          launch_ts=1.0, summary="2 processes",
                          body=json.dumps([{"pid": 1, "name": "init"}, {"pid": 9, "name": "zygote"}]),
                          rows=2, addrs=[]))
    return s


async def _collect(agen):
    return [m async for m in agen]


@pytest.mark.asyncio
async def test_snapshot_list_shows_recent_captures():
    out = await _collect(Snapshot().run("list", _Ctx(_Agent(await _store()))))
    assert "enumerate_processes" in out[0].text


@pytest.mark.asyncio
async def test_snapshot_default_renders_latest_rows():
    out = await _collect(Snapshot().run("", _Ctx(_Agent(await _store()))))
    assert "zygote" in out[0].text and "init" in out[0].text


@pytest.mark.asyncio
async def test_snapshot_query_filters_rows():
    out = await _collect(Snapshot().run(" zygote", _Ctx(_Agent(await _store()))))  # leading space -> sub="", rest="zygote"
    assert "zygote" in out[0].text and "init" not in out[0].text


@pytest.mark.asyncio
async def test_snapshot_empty_store_is_friendly():
    out = await _collect(Snapshot().run("", _Ctx(_Agent(CaptureStore.open_memory()))))
    assert "nothing captured" in out[0].text.lower()


@pytest.mark.asyncio
async def test_snapshot_renders_real_frida_envelope_as_rows():
    """A wire-captured frida enumerate stores the FULL 2-key envelope
    {"summary": ..., "processes": [...]} — not a bare list. /snapshot must
    unwrap it to per-process rows, not one mangled cell. Regression for the
    infer_rows annotated-list fix."""
    s = CaptureStore.open_memory()
    await s.write(CaptureRecord(
        worker="frida", tool="enumerate_processes", session_id=None, launch_ts=1.0,
        summary="2 processes",
        body=json.dumps({"summary": "2 processes",
                         "processes": [{"pid": 1, "name": "init"}, {"pid": 9, "name": "zygote"}]}),
        rows=2, addrs=[]))
    out = await _collect(Snapshot().run("", _Ctx(_Agent(s))))
    text = out[0].text
    assert "· 2 rows" in text           # unwrapped to 2 rows, not "1 rows"
    assert "init" in text and "zygote" in text
    assert "pid" in text                 # process columns, not envelope keys
    assert "summary" not in text.split("\n")[0]  # header is not the envelope


@pytest.mark.asyncio
async def test_snapshot_renders_a_capture_whose_body_is_not_json():
    """Q4 regression. The capture layer DELIBERATELY STORES NON-JSON BODIES:
    `agent_core/capture/layer.py` does `text = stringify_result(result)`,
    which concatenates the MCP result's text blocks and does not produce
    JSON, then wraps its own parse in
    `except (ValueError, TypeError, RecursionError): value = text` and
    stores `body=text` -- the RAW text. Error results are stored and never
    stubbed, and those are plain text, so this is a routine class of
    capture, not an edge case.

    `/snapshot <ref>` on one of them raised `JSONDecodeError`. The daemon
    catches it, so the operator saw `"JSONDecodeError: ..."` instead of the
    capture -- no crash and no data loss, the body being intact in the
    store, but the viewer whose stated purpose is a "complete,
    deterministic" view failed for exactly the class the storage layer went
    out of its way to support.

    Driven through the public `run()` rather than `_render` directly: the
    defect is reached by an ordinary operator action, and `run()` is where
    the body comes back out of a real store.
    """
    s = CaptureStore.open_memory()
    await s.write(CaptureRecord(
        worker="frida", tool="frida_list", session_id=None, launch_ts=1.0,
        summary="error", body="ERROR: device not found", rows=1, addrs=[]))

    out = await _collect(Snapshot().run("", _Ctx(_Agent(s))))
    text = out[0].text

    assert "JSONDecodeError" not in text, (
        f"the viewer still reports a parse failure: {text!r}")
    assert "device not found" in text, (
        "the stored text must be SHOWN, not merely not-crashed-on: "
        f"{text!r}")


@pytest.mark.asyncio
async def test_a_non_json_body_is_not_mistaken_for_a_json_one():
    """The other side of Q4, so the fix cannot be "treat everything as
    text". A JSON body must still be unwrapped into columns."""
    out = await _collect(Snapshot().run("", _Ctx(_Agent(await _store()))))
    text = out[0].text
    assert "pid" in text and "zygote" in text
    assert "· 2 rows" in text


@pytest.mark.asyncio
async def test_a_bytes_body_is_shown_as_text_not_as_a_python_repr():
    """Found by the q46 reviewer dispatch, confirmed reachable by
    measurement: a `bytes` body round-trips through SQLite AS BYTES, and
    `render_table` stringifies cells with `str()`, so the operator was shown
    `b'ERROR: device not found'` -- prefix and quotes included -- rather than
    the text.

    Inside Q4's invariant rather than beyond it: the fix's stated property
    is that any stored body renders AND SHOWS its content, and a repr does
    not show it. Asserted on the absence of the repr syntax, not on an exact
    line, so the table's layout can change.
    """
    s = CaptureStore.open_memory()
    await s.write(CaptureRecord(
        worker="frida", tool="frida_list", session_id=None, launch_ts=1.0,
        summary="error", body=b"ERROR: device not found", rows=1, addrs=[]))

    out = await _collect(Snapshot().run("", _Ctx(_Agent(s))))
    text = out[0].text

    assert "device not found" in text
    assert "b'" not in text, f"the body is rendered as a Python repr: {text!r}"
    assert "\\x" not in text, f"escape sequences leaked into the view: {text!r}"


@pytest.mark.asyncio
async def test_a_bytes_body_that_is_not_valid_utf8_still_renders():
    """The decode uses errors="replace" because a capture body is arbitrary
    bytes. Without this case the decode could be `errors="strict"` and pass
    the test above."""
    s = CaptureStore.open_memory()
    await s.write(CaptureRecord(
        worker="frida", tool="frida_list", session_id=None, launch_ts=1.0,
        summary="error", body=b"\xff\xfe device offline", rows=1, addrs=[]))

    out = await _collect(Snapshot().run("", _Ctx(_Agent(s))))
    assert "device offline" in out[0].text


# --- Q5 and Q7: _snapshot_render ------------------------------------------

def _cells(s: str) -> int:
    from rich.cells import cell_len
    return cell_len(s)


def test_a_non_dict_row_does_not_blank_the_whole_table():
    """Q5. `rows[0].keys()` and `r.get(c, "")` assume every row is a dict,
    and the `rows: list[dict]` annotation is not enforced at runtime.
    MEASURED before the fix: `render_table(["alpha", "beta"])` raised
    `AttributeError: 'str' object has no attribute 'keys'`.

    Callers pass worker-supplied values straight in
    (`pare/commands/frida_views.py:24/:41/:65`), so one malformed row from a
    buggy or hostile worker could deny the operator the ENTIRE snapshot --
    the daemon catches the exception, logs it and returns an ErrorMessage
    (`agent_core/daemon.py:167-173`), so the command is loud and contained
    but produces nothing. For a diagnostic view that is the wrong trade:
    rendering what was given, imperfectly and visibly, beats rendering
    nothing.
    """
    from pare.commands._snapshot_render import render_table

    out = render_table(["alpha", "beta"])

    assert "alpha" in out and "beta" in out, (
        f"a list of plain strings produced no usable table:\n{out}"
    )


def test_a_malformed_row_cannot_hide_the_well_formed_ones():
    """The discriminating case for Q5: a mix. A single bad row must not cost
    the operator the rows around it, and the bad row must still be visible
    rather than dropped -- a silently shorter table is the failure mode this
    module's own first comment was written about."""
    from pare.commands._snapshot_render import render_table

    out = render_table([{"pkg": "com.good.one"}, "not-a-dict",
                        {"pkg": "com.good.two"}])

    assert "com.good.one" in out and "com.good.two" in out, (
        f"well-formed rows were lost:\n{out}"
    )
    assert "not-a-dict" in out, (
        f"the malformed row vanished silently, so the table looks "
        f"complete and is not:\n{out}"
    )


def test_wide_characters_keep_the_columns_aligned():
    """Q7. Widths were computed and clipped with `len()`, which counts code
    points, while East Asian Wide/Fullwidth characters occupy TWO terminal
    columns. Android app labels arrive CJK from the worker
    (`frida_views.py:65`, `/apps`), so this is reached by ordinary use.

    RE-MEASURED: the row cites `len()==15` and 27 display columns for
    `微信支付宝应用程序管理器`; that string is 12 code points and 24
    cells. The 12-column skew the row describes is real and reproduces --
    its two absolute figures do not.

    Asserts the PROPERTY -- the second column begins at the same terminal
    column on every line -- rather than any particular width, so it survives
    a change to the clip width or the separator.
    """
    from pare.commands._snapshot_render import render_table

    rows = [
        {"name": "ascii", "mark": "X"},
        {"name": "微信支付宝应用程序管理器", "mark": "X"},
        {"name": "mixed 微信 text", "mark": "X"},
    ]
    out = render_table(rows)

    offsets = {_cells(line[: line.index("X")])
               for line in out.splitlines() if "X" in line}
    assert len(offsets) == 1, (
        f"the second column starts at different terminal columns per row "
        f"({sorted(offsets)}), so the table is skewed:\n{out}"
    )


def test_no_rendered_line_overflows_the_width_in_terminal_columns():
    """The other half of Q7, and the reason the fix is a behaviour change
    worth stating: before it, an under-measured CJK column OVERFLOWED the
    bound rather than truncating, which is why the row records that no data
    was lost. Measuring in cells means such a value is now CLIPPED to fit.

    That is the intended trade -- this module's docstring says columns are
    clipped to a conservative fixed width precisely because the daemon
    cannot see the user's TTY -- and the clip is marked with an ellipsis, so
    it is visible rather than silent.
    """
    from pare.commands._snapshot_render import render_table

    rows = [{"a": "微信支付宝应用程序管理器" * 4,
             "b": "应用程序管理器" * 4,
             "c": "x" * 30}]
    out = render_table(rows, max_width=40)

    for line in out.splitlines():
        assert _cells(line) <= 40, (
            f"line is {_cells(line)} terminal columns against a 40-column "
            f"bound: {line!r}"
        )


def test_a_clipped_wide_value_is_marked_as_clipped():
    """A clip the operator cannot see is a lie about the data. The ellipsis
    must survive the move from code points to cells."""
    from pare.commands._snapshot_render import render_table

    out = render_table([{"name": "微信支付宝应用程序管理器"}], max_width=12)

    assert "…" in out, f"a clipped value carries no clip marker:\n{out}"


def test_a_wide_value_is_not_clipped_when_the_line_has_room():
    """CAUGHT BY MUTATION TESTING, not by writing it first: with `_clip` and
    the padding both measuring in cells, reverting the WIDTH computation to
    `len()` survived all five of the other tests here. Internally consistent
    narrow columns stay aligned and stay inside the bound -- they just clip
    data that had room to be shown, which is the actual cost of measuring
    widths in code points.

    So this is the test that discriminates `widths`, and it is honest about
    what it is: a guard against a HALF-fix, not a regression test for the
    original defect. Against the true pre-fix code it PASSES, because
    `_clip` compared code points there too (12 <= 12) and returned the value
    whole -- overflowing the line rather than truncating it, exactly as the
    finding row records.
    """
    from pare.commands._snapshot_render import render_table

    label = "微信支付宝应用程序管理器"          # 12 code points, 24 cells
    out = render_table([{"name": label}], max_width=100)

    assert label in out, (
        f"a {_cells(label)}-column value was clipped inside a 100-column "
        f"bound, so the column was sized by code points:\n{out}"
    )
    assert "…" not in out, f"unnecessary clip marker:\n{out}"
