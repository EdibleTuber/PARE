"""The "Tools run" line: what PARE itself saw run, under every answer."""
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agent_core.inference import CompletionResult, StreamEnd, ToolCall
from agent_core.protocol import ResponseMessage, StreamChunkMessage
from pare.tool_log import ToolLog, call_failed
from pare.tui.widgets.transcript import TurnRenderer
from tests.test_handle_chat import _Stream, _ctx, _make_agent


def _msg():
    msg = MagicMock(); msg.text = "hi"
    return msg


async def _turn(agent, ctx):
    return [m async for m in agent.handle_chat(_msg(), ctx)]


def test_line_counts_calls_and_failures():
    log = ToolLog()
    assert log.line() == "Tools run: none"
    log.record("firmware_load", '{"error": "no such image file: x"}')
    log.record("search_vault", '{"status": "ok"}')
    log.record("search_vault", '{"status": "ok"}')
    assert log.line() == "Tools run: firmware_load (failed), search_vault ×2"
    log.record("firmware_load", '{"summary": "loaded"}')
    assert log.line() == "Tools run: firmware_load ×2 (1 failed), search_vault ×2"


@pytest.mark.parametrize("result", [
    "t call failed: refused", "t returned an error: x", "Error in t: x",
    "Unknown tool: t", '{"error": "x"}', '{"status": "error"}'])
def test_failures(result):
    assert call_failed("t", result)


@pytest.mark.parametrize("result", [
    None, "", "log: other call failed: x", '{"error": null}', '{"error": ""}',
    '{"broken', "[1]", '{"text": "t returned an error: x"}'])
def test_not_failures(result):
    assert not call_failed("t", result)


@pytest.mark.asyncio
async def test_answer_without_a_call_says_none_and_is_shown_once():
    agent = _make_agent(mode="off")
    agent.inference.stream = MagicMock(return_value=_Stream(
        ["The worker ", "refused it.",
         StreamEnd(finish_reason="stop", chunks_yielded=2, usage=None)]))
    ctx = _ctx()
    out = await _turn(agent, ctx)

    assert out[-1].text == "The worker refused it.\n\nTools run: none"
    # Both clients drop the closing answer only if it equals the stream.
    assert out[-1].text == "".join(
        m.token for m in out if isinstance(m, StreamChunkMessage))
    renderer = TurnRenderer()
    shown = [c.text for m in out for c in renderer.feed(m)]
    assert "".join(shown).count("The worker refused it.") == 1


@pytest.mark.asyncio
async def test_line_after_tools_and_not_in_the_conversation():
    agent = _make_agent(mode="on")
    agent.inference.complete = AsyncMock(side_effect=[
        CompletionResult(type="tool_calls", usage=None, tool_calls=[
            ToolCall(id="a", name="firmware_load", arguments={"p": 1}),
            ToolCall(id="b", name="search_vault", arguments={"q": 1})]),
        CompletionResult(type="text", content="done", usage=None)])
    agent.tool_executor.run = AsyncMock(
        side_effect=['{"error": "no such image file"}', "hit"])
    ctx = _ctx()
    out = await _turn(agent, ctx)

    assert out[-1].text == "done\n\nTools run: firmware_load (failed), search_vault"
    saved = json.dumps(ctx.conversation.get_messages_for_api(system_prompt="S"))
    assert "Tools run" not in saved


@pytest.mark.asyncio
async def test_blocked_repeats_are_not_counted():
    agent = _make_agent(mode="on")
    agent.inference.complete = AsyncMock(return_value=CompletionResult(
        type="tool_calls", usage=None,
        tool_calls=[ToolCall(id="a", name="x_y", arguments={})]))
    agent.tool_executor.run = AsyncMock(return_value="same")
    out = await _turn(agent, _ctx())
    ran = agent.tool_executor.run.await_count
    assert isinstance(out[-1], ResponseMessage) and "stuck" in out[-1].text
    assert out[-1].text.endswith(f"Tools run: x_y ×{ran}")
