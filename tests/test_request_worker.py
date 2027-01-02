"""request_worker: the model asks for a worker that is declared but not loaded.

Only loaded workers' tools are in the model's schema. In session
cli-20270102-084825 the model needed the firmware worker, had no call to make
for it, and went round in its thinking instead of asking the operator.
"""
import contextlib
from unittest.mock import AsyncMock, MagicMock

import pytest

from agent_core.protocol import ChatMessage, ResponseMessage
from agent_core.workers.manager import WorkerStatus
from pare.agent import PareAgent
from tests.model_fake import reply, script

pytestmark = pytest.mark.asyncio

TAGS = {"apk": ["static", "android"], "firmware": ["static", "firmware"],
        "hardware": ["uart"]}


class _Call:
    def __init__(self, name, args=None, id_=None):
        self.id = id_ or f"c-{name}"
        self.name = name
        self.arguments = args or {}


class _Workers:
    """The WorkerManager surface handle_chat reads, with a settable loadout."""

    def __init__(self, loaded):
        self.loaded = set(loaded)

    def status(self):
        return [WorkerStatus(name=n, loaded=n in self.loaded, tool_count=0,
                             transport="stdio", risk_default="low",
                             capability_tags=tags, autoload=False, last_error=None)
                for n, tags in TAGS.items()]

    def worker_of(self, tool):
        return next((n for n in TAGS if tool.startswith(f"{n}_")), None)

    def unavailable_reason(self, name):
        return None if name in self.loaded else f"worker {name!r} is not loaded"


def _agent(replies, loaded=("apk",)):
    agent = PareAgent()
    agent.config = MagicMock(context_window_tokens=8000, history_depth=10)
    agent._disambig_resolved = {}
    agent.worker_manager = _Workers(loaded)
    agent.tool_executor = MagicMock()
    agent.tool_executor.schemas.side_effect = lambda: [
        {"type": "function", "function": {"name": f"{w}_tool"}}
        for w in sorted(agent.worker_manager.loaded)]
    agent.tool_executor.__contains__.side_effect = (
        lambda n: n.split("_")[0] in agent.worker_manager.loaded)
    agent.tool_executor.run = AsyncMock(return_value="ok")
    agent.inference = MagicMock()
    script(agent, replies)
    agent.record_usage = MagicMock()
    agent.decide_mode = MagicMock(return_value="on")
    agent.system_prompt = MagicMock(return_value="")
    return agent


async def _drive(agent, monkeypatch):
    conv = MagicMock()
    conv.get_messages_for_api.return_value = []
    ctx = MagicMock(conversation=conv, channel_id="t", cwd=None)
    monkeypatch.setattr(agent, "_bind_store", lambda c: contextlib.nullcontext())
    msgs = [m async for m in agent.handle_chat(ChatMessage(text="go"), ctx)]
    return [m.text for m in msgs if isinstance(m, ResponseMessage)], conv


def _offered(agent, call=-1):
    """The request_worker schema the model was sent, or None."""
    tools = agent.inference.reply_stream.call_args_list[call].kwargs["tools"]
    return next((t["function"] for t in tools
                 if t["function"]["name"] == "request_worker"), None)


def _results(conv):
    return {c.args[0]: c.args[1] for c in conv.add_tool_result.call_args_list}


async def test_only_unloaded_workers_are_offered(monkeypatch):
    agent = _agent([reply("hi")])
    await _drive(agent, monkeypatch)
    schema = _offered(agent)
    assert schema is not None
    assert schema["parameters"]["properties"]["name"]["enum"] == ["firmware", "hardware"]
    assert "firmware (static, firmware)" in schema["description"]
    assert "apk" not in schema["description"]


async def test_not_offered_when_every_worker_is_loaded(monkeypatch):
    agent = _agent([reply("hi")], loaded=TAGS)
    await _drive(agent, monkeypatch)
    assert _offered(agent) is None


async def test_not_offered_without_a_worker_manager(monkeypatch):
    agent = _agent([reply("hi")])
    agent.tool_executor.schemas.side_effect = lambda: []
    agent.worker_manager = None
    await _drive(agent, monkeypatch)
    assert _offered(agent) is None


async def test_request_ends_the_turn_and_tells_the_operator(monkeypatch):
    agent = _agent([reply(calls=[_Call("request_worker", {
        "name": "firmware", "why": "to map the flash dump"})])])
    texts, conv = await _drive(agent, monkeypatch)
    assert len(texts) == 1
    for part in ("`firmware`", "to map the flash dump", "`/worker load firmware`"):
        assert part in texts[0]
        # Saved too: "continue" on the next turn has only the conversation.
        assert part in conv.add_assistant.call_args.args[0]
    agent.tool_executor.run.assert_not_awaited()
    assert agent.inference.reply_stream.call_count == 1


async def test_request_without_a_reason_still_hands_back(monkeypatch):
    agent = _agent([reply(calls=[_Call("request_worker", {"name": "firmware"})])])
    texts, _ = await _drive(agent, monkeypatch)
    assert "/worker load firmware" in texts[0]
    assert "Why:" not in texts[0]


async def test_every_call_in_the_round_gets_one_result(monkeypatch):
    agent = _agent([reply(calls=[
        _Call("apk_tool", id_="a"),
        _Call("request_worker", {"name": "firmware", "why": "x"}, id_="b"),
        _Call("apk_tool", id_="c")])])
    _, conv = await _drive(agent, monkeypatch)
    assert [c.args[0] for c in conv.add_tool_result.call_args_list] == ["a", "b", "c"]
    assert "not executed" not in _results(conv)["b"]
    assert agent.tool_executor.run.await_count == 1


@pytest.mark.parametrize("args", [{}, {"name": "ghidra"}, {"name": ["firmware"]}])
async def test_unknown_name_is_corrected_and_the_turn_continues(monkeypatch, args):
    agent = _agent([reply(calls=[_Call("request_worker", args, id_="a")]),
                    reply("done")])
    texts, conv = await _drive(agent, monkeypatch)
    assert "done" in texts[-1]
    assert "firmware, hardware" in _results(conv)["a"]
    agent.tool_executor.run.assert_not_awaited()


async def test_worker_loaded_during_the_turn_becomes_usable(monkeypatch):
    """The operator can load it while the model is still replying. Its tools
    then have to reach the model in this turn, or it is told to use tools it
    cannot see."""
    agent = _agent([])

    def _replies(calls=iter([0, 1])):
        if next(calls) == 0:
            agent.worker_manager.loaded.add("firmware")
            return reply(calls=[_Call("request_worker", {"name": "firmware"}, id_="a")])
        return reply("done")

    script(agent, _replies)
    texts, conv = await _drive(agent, monkeypatch)
    assert "done" in texts[-1]
    assert "already loaded" in _results(conv)["a"]
    tools = agent.inference.reply_stream.call_args_list[1].kwargs["tools"]
    assert "firmware_tool" in [t["function"]["name"] for t in tools]
    assert _offered(agent)["parameters"]["properties"]["name"]["enum"] == ["hardware"]


async def test_prompt_tells_the_model_to_ask():
    from pathlib import Path

    import pare
    text = (Path(pare.__file__).parent / "prompts/system.md").read_text()
    assert "`request_worker`" in text
