"""Tests for the read_vault_doc Tool."""
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from pare.tools.read_vault_doc import ReadVaultDoc


@pytest.mark.asyncio
async def test_read_vault_doc_returns_content():
    tool = ReadVaultDoc()
    ctx = MagicMock()
    ctx.agent.retrieval.get_document = AsyncMock(return_value={
        "id": "AI/agents",
        "name": "Agents",
        "summary": "about agents",
        "content": "FULL BODY TEXT",
    })

    result = await tool.run({"path": "AI/agents.md"}, ctx)

    payload = json.loads(result)
    assert payload["status"] == "ok"
    assert payload["content"] == "FULL BODY TEXT"
    assert payload["name"] == "Agents"
    ctx.agent.retrieval.get_document.assert_awaited_once_with("AI/agents")


@pytest.mark.asyncio
async def test_read_vault_doc_not_found_returns_error_string():
    tool = ReadVaultDoc()
    ctx = MagicMock()
    ctx.agent.retrieval.get_document = AsyncMock(side_effect=FileNotFoundError("nope"))
    result = await tool.run({"path": "missing.md"}, ctx)
    payload = json.loads(result)
    assert payload["status"] == "error"
    assert "not found" in payload["reason"].lower()


@pytest.mark.asyncio
async def test_read_vault_doc_traversal_returns_error_string():
    tool = ReadVaultDoc()
    ctx = MagicMock()
    ctx.agent.retrieval.get_document = AsyncMock(side_effect=ValueError("Invalid doc_id"))
    result = await tool.run({"path": "../etc/passwd"}, ctx)
    payload = json.loads(result)
    assert payload["status"] == "error"


@pytest.mark.asyncio
async def test_read_vault_doc_missing_path_returns_error_string():
    tool = ReadVaultDoc()
    ctx = MagicMock()
    result = await tool.run({}, ctx)
    payload = json.loads(result)
    assert payload["status"] == "error"


def test_read_vault_doc_metadata():
    assert ReadVaultDoc.name == "read_vault_doc"
    assert ReadVaultDoc.requires == ("retrieval",)
    assert "path" in ReadVaultDoc.parameters["properties"]
    assert "path" in ReadVaultDoc.parameters.get("required", [])


def test_read_vault_doc_registered_on_agent():
    from pare.agent import PareAgent
    assert ReadVaultDoc in PareAgent.tools


async def _read(content, **args):
    ctx = MagicMock()
    ctx.agent.retrieval.get_document = AsyncMock(return_value={"name": "D", "content": content})
    return json.loads(await ReadVaultDoc().run({"path": "d.md", **args}, ctx))


LONG = "\n".join(f"line {n} " + "x" * 90 for n in range(1, 1001))


@pytest.mark.asyncio
async def test_reads_the_lines_asked_for_past_the_old_cutoff():
    out = await _read(LONG, start_line=900, end_line=902)
    assert [ln.split(" x")[0] for ln in out["content"].split("\n")] == ["line 900", "line 901", "line 902"]
    assert (out["lines"], out["total_lines"]) == ([900, 902], 1000)
    assert "next_line" not in out


@pytest.mark.asyncio
async def test_a_long_document_can_be_read_to_its_end_without_gaps():
    parts, start = [], 1
    while start:
        out = await _read(LONG, start_line=start)
        assert len(out["content"]) <= 20000 and out["lines"][0] == start
        parts.append(out["content"])
        start = out.get("next_line")
    assert len(parts) > 1 and "\n".join(parts) == LONG


@pytest.mark.asyncio
async def test_one_line_over_the_limit_is_cut_and_the_next_is_reachable():
    out = await _read("y" * 30000 + "\nafter")
    assert out["lines"] == [1, 1] and out["next_line"] == 2
    assert "left out" in out["content"] and len(out["content"]) < 20100


@pytest.mark.asyncio
async def test_lines_split_only_where_the_index_splits():
    """str.splitlines would also break on these, and shift every later line."""
    out = await _read("a\x0cb\u2028c\x85d\ntwo", start_line=2)
    assert out["content"] == "two" and out["total_lines"] == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("args", [
    {"start_line": 0}, {"start_line": -3}, {"end_line": 0}, {"start_line": 3, "end_line": 2},
    {"start_line": "x"}, {"start_line": True}, {"start_line": 1.5}, {"start_line": [1, 2]},
    {"start_line": float("inf")}, {"start_line": 4},
])
async def test_a_bad_range_is_an_error(args):
    out = await _read("1\n2\n3", **args)
    assert out["status"] == "error" and "line" in out["reason"]


@pytest.mark.asyncio
@pytest.mark.parametrize("args,content", [
    ({"start_line": "2", "end_line": "2"}, "2"), ({"start_line": 2.0}, "2\n3"),
    ({"start_line": 2, "end_line": 99}, "2\n3"), ({"start_line": None, "end_line": 1}, "1"),
])
async def test_spellings_models_use_are_accepted(args, content):
    assert (await _read("1\n2\n3", **args))["content"] == content


@pytest.mark.asyncio
async def test_search_tells_the_model_which_lines_matched():
    """read_vault_doc needs a range, and search_vault is where it comes from."""
    from agent_core.tools._framework import SearchVault

    ctx = MagicMock()
    ctx.agent.retrieval.search = AsyncMock(return_value=[{
        "id": "sources/x", "name": "x", "summary": "s", "score": 0.5,
        "passage": "the fact", "heading": "H", "lines": [40, 44]}])
    [hit] = json.loads(await SearchVault().run({"query": "q"}, ctx))["results"]
    assert (hit["passage"], hit["lines"]) == ("the fact", [40, 44])
