"""Replies that end without an answer: cut off at the response limit, or empty.

The bug these cover: the model spent the whole limit thinking, and PARE saved
an empty answer and returned to the prompt.
"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from agent_core.inference import ReasoningDelta, ToolCall
from agent_core.protocol import ResponseMessage, StreamChunkMessage, ToolProgressMessage

from pare.agent import CUT_OFF, CUT_OFF_RETRY, EMPTY_RETRY, NO_ANSWER
from tests.model_fake import reply, script
from tests.test_handle_chat import _ctx, _make_agent

TOOL = reply(calls=[ToolCall(id="t1", name="grep", arguments={"q": "x"})])
THINKING = reply(reasoning="hmm", finish="length")
PARTIAL_CALL = reply("Looking.", finish="length", partial_tool_call=True)


async def _run(replies, mode="auto"):
    agent = _make_agent(mode=mode)
    agent.tool_executor.run = AsyncMock(return_value="r")
    model = script(agent, replies)
    ctx = _ctx()
    out = [m async for m in agent.handle_chat(SimpleNamespace(text="hi"), ctx)]
    return SimpleNamespace(
        out=out, saved=ctx.conversation.messages, agent=agent,
        modes=[c.kwargs["reasoning"] for c in model.call_args_list],
        shown="".join(m.token for m in out if isinstance(m, StreamChunkMessage)))


@pytest.mark.parametrize("before, modes", [
    ([], ["auto", "off"]), ([TOOL], ["auto", "auto", "off"])],
    ids=["first call", "after a tool round"])
async def test_cut_off_while_thinking_retries_once(before, modes):
    turn = await _run([*before, THINKING, reply("the answer")])
    assert turn.modes == modes
    assert turn.saved[-1] == {"role": "assistant", "content": "the answer"}
    assert CUT_OFF_RETRY in turn.shown
    assert turn.out[-1].text == turn.shown


async def test_cut_off_with_text_is_kept():
    turn = await _run([reply("Half an ans", finish="length")])
    assert len(turn.modes) == 1
    assert turn.saved[-1]["content"] == f"Half an ans\n\n{CUT_OFF}"
    assert CUT_OFF in turn.shown


async def test_cut_off_inside_a_tool_call_retries():
    turn = await _run([PARTIAL_CALL, reply("the answer")])
    assert turn.modes == ["auto", "off"]
    turn.agent.tool_executor.run.assert_not_awaited()
    assert [m["content"] for m in turn.saved] == ["hi", "the answer"]


async def test_retry_can_call_tools():
    turn = await _run([THINKING, TOOL, reply("done")])
    assert turn.modes == ["auto", "off", "auto"]
    assert any(isinstance(m, ToolProgressMessage) for m in turn.out)
    assert turn.saved[-1]["content"] == "done"


@pytest.mark.parametrize("replies", [[THINKING, THINKING], [THINKING, TOOL, THINKING]])
async def test_second_failure_in_a_turn_ends_it(replies):
    turn = await _run(replies)
    assert len(turn.modes) == len(replies)
    assert turn.saved[-1]["content"] == NO_ANSWER
    assert turn.shown.count(NO_ANSWER) == 1
    assert isinstance(turn.out[-1], ResponseMessage)


@pytest.mark.parametrize("text", ["", "\n\n"])
async def test_whitespace_reply_counts_as_empty(text):
    turn = await _run([reply(text), reply("the answer")])
    assert turn.modes == ["auto", "off"]
    assert EMPTY_RETRY in turn.shown
    assert turn.saved[-1]["content"] == "the answer"


@pytest.mark.parametrize("failed", [reply(finish="length"), reply("")])
async def test_no_retry_when_thinking_is_already_off(failed):
    turn = await _run([failed], mode="off")
    assert turn.modes == ["off"]
    assert turn.saved[-1]["content"] == NO_ANSWER
    assert CUT_OFF_RETRY not in turn.shown and EMPTY_RETRY not in turn.shown


@pytest.mark.parametrize("replies", [
    [THINKING, THINKING], [THINKING, reply("")], [reply(""), reply(" \n")],
    [PARTIAL_CALL, PARTIAL_CALL], [TOOL, THINKING, reply("a")],
    [reply("a", finish="length")]])
async def test_no_blank_assistant_message_is_ever_saved(replies):
    turn = await _run(replies)
    answers = [m for m in turn.saved if m["role"] == "assistant"]
    assert answers
    assert all(m.get("tool_calls") or m["content"].strip() for m in answers)


async def test_disconnect_while_thinking_saves_no_answer():
    agent = _make_agent(mode="auto")
    started = asyncio.Event()

    async def _never_ends(*_a, **_k):
        yield ReasoningDelta("hmm")
        started.set()
        await asyncio.Event().wait()

    agent.inference.reply_stream = _never_ends
    ctx = _ctx()

    async def _turn():
        return [m async for m in agent.handle_chat(SimpleNamespace(text="hi"), ctx)]

    task = asyncio.create_task(_turn())
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert ctx.conversation.messages == [{"role": "user", "content": "hi"}]

    script(agent, [reply("back")])
    await _turn()
    assert ctx.conversation.messages[-1]["content"] == "back"


@pytest.mark.parametrize("model", ["gemma-4-26b", "Devstral-small"])
@pytest.mark.parametrize("failed", [THINKING, reply("")])
async def test_no_retry_when_turning_thinking_off_changes_nothing(model, failed):
    """For these models "auto" and "off" send the same request."""
    agent = _make_agent(mode="auto")
    agent.inference.default_model = model
    mock = script(agent, [failed])
    ctx = _ctx()
    out = [m async for m in agent.handle_chat(SimpleNamespace(text="hi"), ctx)]
    assert mock.call_count == 1
    assert ctx.conversation.messages[-1]["content"] == NO_ANSWER
    assert "Retrying" not in out[-1].text


async def test_an_interrupted_reply_is_an_error_and_is_not_saved():
    """Through the real client: half an answer must not pass for a whole one."""
    import httpx
    from agent_core.inference import InferenceClient
    from agent_core.protocol import ErrorMessage

    client = InferenceClient(base_url="http://test", model="Qwen3.6-35B-A3B")
    body = b'data: {"choices": [{"delta": {"content": "The key is in"}, "finish_reason": null}]}\n'
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, content=body)))
    agent = _make_agent(mode="auto")
    agent.inference = client
    ctx = _ctx()
    out = [m async for m in agent.handle_chat(SimpleNamespace(text="hi"), ctx)]
    assert isinstance(out[-1], ErrorMessage) and "ended the reply early" in out[-1].error
    assert ctx.conversation.messages == [{"role": "user", "content": "hi"}]
