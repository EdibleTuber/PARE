"""A scripted model for handle_chat tests: stands in for
InferenceClient.reply_stream()."""
from unittest.mock import MagicMock

from agent_core.inference import ModelReply, ReasoningDelta, TextDelta


def reply(text="", *, calls=(), reasoning="", finish=None,
          partial_tool_call=False, usage=None) -> ModelReply:
    """One model reply. `finish` defaults to what the server would send."""
    return ModelReply(
        text=text, reasoning=reasoning, tool_calls=list(calls),
        finish_reason=finish or ("tool_calls" if calls else "stop"),
        partial_tool_call=partial_tool_call, usage=usage)


def script(agent, replies, *, repeat_last=False) -> MagicMock:
    """Make the agent's model give `replies` in order, and return the mock.

    `replies` is a list, or a function called for each reply. An exception in
    the list is raised. A call past the end fails, unless repeat_last is set.
    """
    remaining = None if callable(replies) else list(replies)

    def _next():
        if remaining is None:
            return replies()
        if not remaining:
            raise AssertionError("the model was called more often than scripted")
        return remaining[0] if repeat_last and len(remaining) == 1 else remaining.pop(0)

    async def _stream(*_args, **_kwargs):
        item = _next()
        if isinstance(item, Exception):
            raise item
        if item.reasoning:
            yield ReasoningDelta(item.reasoning)
        if item.text:
            yield TextDelta(item.text)
        yield item

    agent.inference.reply_stream = MagicMock(side_effect=_stream)
    return agent.inference.reply_stream
