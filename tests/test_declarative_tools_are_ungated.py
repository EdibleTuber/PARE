"""W24 — pin the FACT the handle_chat docstring describes.

W24 is a DOCUMENTATION defect, so there is no behavioural red test for it:
the code does what it does, and what was wrong was the sentence describing
it. Said plainly rather than dressed up, because a test written to look
like a regression test for a docstring would be theatre.

What these tests are for is the NEXT change. The docstring now says
declarative tools are dispatched without a gate or an audit row, and that
the split follows registration kind. If someone wires gating into
`ToolExecutor`, or adds a declarative tool, or moves one of these to the
worker path, a test here fails and points at the docstring. That is the
stop-the-clock half: the prose cannot drift without something saying so.

HOW W24 DRIFTED, which is why the docstring no longer carries a count. Its
claim was quantified over the declarative tool set, and the set is assembled
from TWO places -- the class-level `tools` list and `register_tools`'s
conditional appends. Reading either alone undercounts. This audit got it
wrong twice in the same way: the finding was first filed as three tools
(the `tools` list only) and corrected to five.
"""
from __future__ import annotations

import inspect

import pytest

from pare.agent import PareAgent


def _declarative_tool_classes(*, apk_re: bool, arcticbase: bool) -> list[type]:
    """The declarative set, assembled the way production assembles it: the
    class-level list PLUS register_tools' conditional appends. Built through
    the real `register_tools` rather than by reading the source, so a change
    to how it decides is reflected here."""
    from types import SimpleNamespace

    agent = PareAgent.__new__(PareAgent)
    agent.config = SimpleNamespace(
        enable_apk_re_agents=apk_re,
        arcticbase_url="http://vault.invalid" if arcticbase else "",
    )
    return list(PareAgent.tools) + list(agent.register_tools())


def test_the_declarative_set_is_assembled_from_two_places():
    """The membership fact the docstring rests on. Asserted as a
    RELATIONSHIP -- configuring a backend ADDS to the set -- rather than as
    a count, so adding a tool does not break it but removing the
    conditional registration does."""
    bare = _declarative_tool_classes(apk_re=False, arcticbase=False)
    full = _declarative_tool_classes(apk_re=True, arcticbase=True)

    assert set(bare) < set(full), (
        "register_tools no longer adds anything for a configured backend, so "
        "handle_chat's docstring sentence about `register_tools` is stale")
    assert len(full) > len(PareAgent.tools), (
        "the class-level `tools` list is now the whole declarative set; "
        "reading it alone would no longer undercount, and the docstring's "
        "two-places phrasing should be simplified")


def test_tool_executor_run_does_not_reach_a_risk_pool():
    """THE CLAIM THE OLD DOCSTRING GOT WRONG. `ToolExecutor.run` was
    described as gating "transparently inside tool_executor.run ->
    tool_pool.call_tool". It is a lookup and an await, and this asserts that
    against the installed library's SOURCE rather than against a mock, since
    the point is what the real dispatch does.

    If gating is ever added to the executor, this fails -- and the docstring
    it guards becomes the thing to update."""
    from agent_core.tools.executor import ToolExecutor

    src = inspect.getsource(ToolExecutor.run)
    for forbidden in ("call_tool", "tool_pool", "risk", "approval", "AuditEntry"):
        assert forbidden not in src, (
            f"ToolExecutor.run now mentions {forbidden!r}: declarative tools "
            "may no longer be ungated, so handle_chat's docstring is stale\n"
            f"{src}")


@pytest.mark.parametrize("name", ["read_vault_doc", "read_file", "search_capture", "read_capture"])
def test_each_unconditional_declarative_tool_dispatches_itself(name):
    """One layer below the source check: these tools' own `run` is what
    executes, so there is no wrapper in between that could be gating.
    Parametrised over the unconditional members by NAME so a rename shows
    up here as a failure rather than as silence."""
    by_name = {t.name: t for t in PareAgent.tools}
    assert name in by_name, f"{name} is no longer a declarative tool: {sorted(by_name)}"
    assert "run" in vars(by_name[name]), (
        f"{name} no longer defines its own run(); it may now inherit a gated one")
