"""W5: `_frida.call`'s docstring contract vs what it actually returns.

The docstring promises "the parsed dict, or an error-shaped dict ({"error":
True, "summary": ...}) on a transport error or non-JSON result". The return
was `json.loads(result_text(result))` guarded only by
`except (json.JSONDecodeError, ValueError)` -- so valid non-OBJECT JSON
parsed fine and returned a list/str/int/None, and every caller then did
`data.get("error")` and raised AttributeError.

FIXED BY CHANGING THE CODE, NOT THE DOCSTRING, and that choice is the point:
the docstring states the contract the three call sites in
`pare/commands/frida_views.py` are written against, so narrowing it to match
the code would have documented the bug and left the AttributeError in place.
Making the code total is what the callers already assume.

Not reachable through the shipped worker -- `pare_frida_mcp`'s `_ok`/`_err`
both `json.dumps` a dict -- which is why the finding is Low. It needs a
non-conforming worker, possible only because the frida worker speaks
`streamable_http` to a remote endpoint.
"""
import pytest

from pare.commands import _frida


class _Result:
    isError = False
    def __init__(self, text): self._text = text


class _Pool:
    def __init__(self, text): self._text = text
    async def call_tool(self, worker, tool, args, *, ctx=None, capture=False):
        return _Result(self._text)


class _Agent:
    def __init__(self, text):
        self.tool_pool = _Pool(text)
        self.worker_manager = None


class _Ctx:
    def __init__(self, text): self.agent = _Agent(text)


@pytest.mark.asyncio
@pytest.mark.parametrize("payload,label", [
    ("[1, 2, 3]", "a JSON array"),
    ('"just a string"', "a JSON string"),
    ("42", "a JSON number"),
    ("null", "JSON null"),
    ("true", "a JSON boolean"),
])
async def test_valid_non_object_json_still_yields_an_error_shaped_dict(payload, label, monkeypatch):
    monkeypatch.setattr(_frida, "result_text", lambda r: r._text)

    out = await _frida.call(_Ctx(payload), "list_apps")

    assert isinstance(out, dict), (
        f"{label} returned {type(out).__name__}, so every caller's "
        f"data.get('error') raises AttributeError"
    )
    assert out.get("error") is True, f"{label}: {out!r}"
    assert out.get("summary"), f"{label} produced no operator-facing reason"


@pytest.mark.asyncio
async def test_a_conforming_object_envelope_is_passed_through_untouched(monkeypatch):
    """The case the fix must not disturb: a real worker's dict envelope has
    to arrive exactly as sent, including an `error` key of its own. Without
    this, returning a constant error dict would pass every test above."""
    monkeypatch.setattr(_frida, "result_text", lambda r: r._text)

    out = await _frida.call(_Ctx('{"apps": ["com.x"], "count": 1}'), "list_apps")
    assert out == {"apps": ["com.x"], "count": 1}

    passthrough = await _frida.call(
        _Ctx('{"error": true, "summary": "worker said no"}'), "list_apps")
    assert passthrough == {"error": True, "summary": "worker said no"}
