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
