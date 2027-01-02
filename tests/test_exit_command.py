"""/exit ends the session the same way as the builtin /quit."""
import pytest

from agent_core.commands.registry import CommandRegistry
from agent_core.commands.builtin import Quit

from pare.agent import PareAgent
from pare.commands.exit import Exit


def test_exit_is_declared():
    assert Exit in PareAgent.commands


@pytest.mark.asyncio
async def test_exit_matches_quit():
    registry = CommandRegistry({"quit": Quit(), "exit": Exit()})
    quit_msgs = [m async for m in registry.dispatch("quit", "", None)]
    exit_msgs = [m async for m in registry.dispatch("exit", "", None)]
    assert exit_msgs == quit_msgs
    assert exit_msgs[-1].end_session is True
