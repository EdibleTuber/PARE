"""handle_chat: streaming, tool-loop, loop-cap, and error paths."""
import itertools
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from agent_core.agent import HandlerContext
from agent_core.capture import CaptureStore
from agent_core.conversation import Conversation
from agent_core.inference import ToolCall, Usage
from agent_core.protocol import (
    ErrorMessage, ResponseMessage, StreamChunkMessage, ThinkingChunkMessage,
    ToolProgressMessage,
)
from pare.agent import PareAgent
from pare.project_slug import ARCTIC_BASE_SLUG_RE
from pare.tui.widgets.transcript import TurnRenderer
from tests.model_fake import reply, script


def _make_agent(mode="off"):
    """A PareAgent with the framework-populated attrs stubbed for unit testing."""
    agent = PareAgent()
    agent.decide_mode = lambda conv: mode
    agent.system_prompt = lambda ctx: "SYSTEM"
    agent.tool_executor = MagicMock()
    agent.tool_executor.schemas = MagicMock(return_value=[])
    agent.inference = MagicMock()
    agent.inference.default_model = "Qwen3.6-35B-A3B"
    # Stub the capture store manager so _bind_store works without full setup().
    agent._capture_stores = MagicMock()
    agent._capture_stores.resolve.return_value = CaptureStore.open_memory()
    # setup() isn't run in these unit tests; stub the attrs it would create.
    agent._disambig_resolved = {}
    agent.worker_manager = None
    # The framework populates config in run_daemon; handle_chat's slug stamp
    # reads project_marker.
    agent.config = SimpleNamespace(project_marker=".pare", max_response_tokens=4096)
    return agent


def _ctx():
    ctx = MagicMock()
    # Conversation is a dataclass whose first field `history_depth` is required.
    ctx.conversation = Conversation(history_depth=50)
    ctx.channel_id = "test"
    return ctx


def _text_turn(agent):
    """Give the agent a model that answers once, without tools."""
    usage = Usage(prompt_tokens=1, completion_tokens=2, total_tokens=3)
    script(agent, [reply("ok", usage=usage)])


@pytest.mark.asyncio
async def test_streaming_text_turn():
    agent = _make_agent(mode="off")
    usage = Usage(prompt_tokens=1, completion_tokens=2, total_tokens=3)
    script(agent, [reply("Hello world", usage=usage)])
    ctx = _ctx()
    msg = MagicMock(); msg.text = "hi"

    out = [m async for m in agent.handle_chat(msg, ctx)]

    assert [type(m) for m in out] == [StreamChunkMessage] * 2 + [ResponseMessage]
    assert out[-1].text == "Hello world\n\nTools run: none"
    assert agent.last_usage["test"] is usage


@pytest.mark.asyncio
async def test_tool_round_then_text():
    agent = _make_agent(mode="off")
    call = ToolCall(id="t1", name="search_vault", arguments={"query": "x"})
    script(agent, [reply(calls=[call]), reply("final answer")])
    agent.tool_executor.run = AsyncMock(return_value="search-result")
    ctx = _ctx()
    msg = MagicMock(); msg.text = "hi"

    out = [m async for m in agent.handle_chat(msg, ctx)]

    assert [type(m) for m in out] == [
        ToolProgressMessage, StreamChunkMessage, StreamChunkMessage, ResponseMessage]
    assert out[0].tool == "search_vault"
    assert out[-1].text == "final answer\n\nTools run: search_vault"
    agent.tool_executor.run.assert_awaited_once_with("search_vault", {"query": "x"}, ctx)


@pytest.mark.asyncio
async def test_loop_cap_emits_cap_message():
    """Genuine round-cap scenario: arguments change every round, so
    RepeatGuard never trips (each signature is new) and the spin handback
    never fires — the coarse MAX_TOOL_ROUNDS backstop is what has to end
    the turn. (A verbatim-repeat scenario is now covered by the spin
    handback tests instead — see test_spin_hands_back_wellformed.)"""
    agent = _make_agent(mode="on")
    counter = itertools.count()

    def _round():
        i = next(counter)
        return reply(calls=[
            ToolCall(id=f"t{i}", name="search_vault", arguments={"query": str(i)})])

    script(agent, _round)
    agent.tool_executor.run = AsyncMock(return_value="r")
    ctx = _ctx()
    msg = MagicMock(); msg.text = "hi"

    out = [m async for m in agent.handle_chat(msg, ctx)]

    assert isinstance(out[-1], ResponseMessage)
    assert "limit" in out[-1].text.lower()
    assert agent.tool_executor.run.await_count == 50


@pytest.mark.asyncio
async def test_repeat_guard_short_circuits_a_spinning_tool_call():
    """When the model re-issues the SAME call returning the SAME result, the
    guard stops hitting the backend after the hard limit — and now (with the
    spin handback wired in) the turn ends by handing back to the operator
    rather than grinding on to the round cap. See test_spin_hands_back_wellformed
    for the well-formedness assertion on this same scenario."""
    agent = _make_agent(mode="on")
    call = ToolCall(id="t1", name="apk_grep_smali", arguments={"pattern": "X"})
    # Model keeps asking for the identical call forever; tool always returns "0 matches".
    script(agent, [reply(calls=[call])], repeat_last=True)
    agent.tool_executor.run = AsyncMock(return_value="0 matches")
    ctx = _ctx()
    msg = MagicMock(); msg.text = "hi"

    out = [m async for m in agent.handle_chat(msg, ctx)]

    # The turn ends with the operator handback question, not the loop-cap...
    assert isinstance(out[-1], ResponseMessage)
    assert "stuck" in out[-1].text.lower()
    # ...and the backend was invoked only up to the guard's hard limit (3),
    # not once per round (50) — the guard, not the blanket cap, did the stopping.
    assert agent.tool_executor.run.await_count <= 3
    # The model was told to change approach.
    assert any(getattr(m, "arguments", None) == {"pattern": "X"} for m in out
               if isinstance(m, ToolProgressMessage))


@pytest.mark.asyncio
async def test_exception_yields_error_message():
    agent = _make_agent(mode="off")
    script(agent, [RuntimeError("boom")])
    ctx = _ctx()
    msg = MagicMock(); msg.text = "hi"

    out = [m async for m in agent.handle_chat(msg, ctx)]

    assert any(isinstance(m, ErrorMessage) for m in out)
    assert "boom" in out[-1].error


# --- Operator-handback checkpoints (spin trigger + commit-time disambiguation) ---

def _msg(text):
    msg = MagicMock()
    msg.text = text
    return msg


def _assert_toolcalls_paired(msgs):
    """Every assistant message carrying `tool_calls` must be followed by a
    `tool` message for each of its ids — a dangling id makes the next API
    request invalid."""
    for i, m in enumerate(msgs):
        if m.get("role") != "assistant" or not m.get("tool_calls"):
            continue
        ids = {tc["id"] for tc in m["tool_calls"]}
        seen = set()
        j = i + 1
        while j < len(msgs) and msgs[j].get("role") == "tool":
            seen.add(msgs[j]["tool_call_id"])
            j += 1
        missing = ids - seen
        assert not missing, f"tool_calls {missing} at index {i} have no tool result"


# Two near-duplicate classes referenced by one grep result — the smali tokens
# are scanned by candidate_classes() regardless of which JSON field holds them.
_GREP_RESULT_2VARIANTS = json.dumps({"rows": [
    {"match": "Lsg/vp/owasp_mobile/OMTG_Android/OMTG_DATAST_001_SQLite_Encrypted;->test()V"},
    {"match": "Lsg/vp/owasp_mobile/OMTG_Android/OMTG_DATAST_001_SQLite_Not_Encrypted;->test()V"},
]})

# A single candidate — nothing to disambiguate.
_GREP_RESULT_1VARIANT = json.dumps({"rows": [
    {"match": "Lsg/vp/owasp_mobile/OMTG_Android/OMTG_DATAST_001_SQLite_Encrypted;->test()V"},
]})


@pytest.mark.asyncio
async def test_spin_hands_back_wellformed():
    """Trigger 1 (spin): once RepeatGuard.tripped fires for a non-poll tool,
    the turn ends with an operator question instead of grinding to the
    round cap — and the message list stays well-formed (every tool_calls id
    settled before the handback text is appended)."""
    agent = _make_agent(mode="on")
    call = ToolCall(id="t1", name="apk_grep_smali", arguments={"pattern": "X"})
    script(agent, [reply(calls=[call])], repeat_last=True)
    agent.tool_executor.run = AsyncMock(return_value='{"rows": []}')
    ctx = _ctx()

    out = [m async for m in agent.handle_chat(_msg("hi"), ctx)]

    assert isinstance(out[-1], ResponseMessage) and "stuck" in out[-1].text.lower()
    msgs = ctx.conversation.get_messages_for_api(system_prompt="S")
    _assert_toolcalls_paired(msgs)


@pytest.mark.asyncio
async def test_ambiguous_commit_not_dispatched():
    """Trigger 2 (commit-time disambiguation): a prior grep surfaced two
    near-duplicate classes; when the model commits to one of them, the
    commit tool must NOT run — the turn hands back with the choice instead."""
    agent = _make_agent(mode="off")
    grep = ToolCall(id="g", name="apk_grep_smali", arguments={"pattern": "OMTG_DATAST_001_SQLite"})
    commit = ToolCall(id="c", name="apk_decompile_method",
                      arguments={"cls": "sg.vp.owasp_mobile.OMTG_Android.OMTG_DATAST_001_SQLite_Encrypted"})
    script(agent, [
        reply(calls=[grep]),
        reply(calls=[commit]),
    ])
    agent.tool_executor.run = AsyncMock(return_value=_GREP_RESULT_2VARIANTS)
    ctx = _ctx()

    out = [m async for m in agent.handle_chat(_msg("hi"), ctx)]

    dispatched = [c.args[0] for c in agent.tool_executor.run.await_args_list]
    assert "apk_decompile_method" not in dispatched
    assert isinstance(out[-1], ResponseMessage) and "Not_Encrypted" in out[-1].text
    msgs = ctx.conversation.get_messages_for_api(system_prompt="S")
    _assert_toolcalls_paired(msgs)


@pytest.mark.asyncio
async def test_unambiguous_commit_runs():
    """A grep that surfaces exactly one candidate class is not ambiguous —
    committing to it must dispatch normally, no handback."""
    agent = _make_agent(mode="off")
    grep = ToolCall(id="g", name="apk_grep_smali", arguments={"pattern": "OMTG_DATAST_001_SQLite"})
    commit = ToolCall(id="c", name="apk_decompile_method",
                      arguments={"cls": "sg.vp.owasp_mobile.OMTG_Android.OMTG_DATAST_001_SQLite_Encrypted"})
    script(agent, [
        reply(calls=[grep]),
        reply(calls=[commit]),
        reply("decompiled it"),
    ])
    agent.tool_executor.run = AsyncMock(return_value=_GREP_RESULT_1VARIANT)
    ctx = _ctx()

    out = [m async for m in agent.handle_chat(_msg("hi"), ctx)]

    dispatched = [c.args[0] for c in agent.tool_executor.run.await_args_list]
    assert dispatched == ["apk_grep_smali", "apk_decompile_method"]
    assert isinstance(out[-1], ResponseMessage) and out[-1].text.startswith("decompiled it\n\nTools run: ")
    msgs = ctx.conversation.get_messages_for_api(system_prompt="S")
    _assert_toolcalls_paired(msgs)


@pytest.mark.asyncio
async def test_answer_turn_resolves_without_second_handback():
    """Cross-turn resolution (guards the operator ping-pong must-fix): once the
    operator has answered a disambiguation question, a LATER turn that
    re-greps (repopulating the same near-duplicate candidate set, since
    `name_searches` is rebuilt fresh each turn) and re-commits to a class in
    that set must NOT hand back a second time — `self._disambig_resolved`
    persists per channel_id across separate `handle_chat` calls on the same
    agent (same daemon session), not just within one turn's tool-call loop."""
    agent = _make_agent(mode="off")
    ctx = _ctx()

    # --- Turn 1: grep surfaces 2 near-duplicates; commit to one -> handback.
    grep1 = ToolCall(id="g1", name="apk_grep_smali",
                     arguments={"pattern": "OMTG_DATAST_001_SQLite"})
    commit1 = ToolCall(id="c1", name="apk_decompile_method",
                       arguments={"cls": "sg.vp.owasp_mobile.OMTG_Android.OMTG_DATAST_001_SQLite_Encrypted"})
    script(agent, [
        reply(calls=[grep1]),
        reply(calls=[commit1]),
    ])
    agent.tool_executor.run = AsyncMock(return_value=_GREP_RESULT_2VARIANTS)

    out1 = [m async for m in agent.handle_chat(_msg("what handles storage?"), ctx)]

    dispatched1 = [c.args[0] for c in agent.tool_executor.run.await_args_list]
    assert "apk_decompile_method" not in dispatched1
    assert isinstance(out1[-1], ResponseMessage) and "Not_Encrypted" in out1[-1].text
    resolved_after_turn1 = agent._disambig_resolved[ctx.channel_id]
    assert len(resolved_after_turn1) == 1
    variant_group = next(iter(resolved_after_turn1))
    assert "sg.vp.owasp_mobile.OMTG_Android.OMTG_DATAST_001_SQLite_Not_Encrypted" in variant_group

    # --- Turn 2: same agent + same ctx (same channel_id), a fresh
    # handle_chat call. The operator answered "the non-encrypted one"; the
    # model re-greps the same pattern (a new tool_call id, fresh per-turn
    # name_searches dict) and re-commits to a class from the now-resolved
    # group -> this time the commit must actually dispatch, no handback.
    grep2 = ToolCall(id="g2", name="apk_grep_smali",
                     arguments={"pattern": "OMTG_DATAST_001_SQLite"})
    commit2 = ToolCall(id="c2", name="apk_decompile_method",
                       arguments={"cls": "sg.vp.owasp_mobile.OMTG_Android.OMTG_DATAST_001_SQLite_Not_Encrypted"})
    script(agent, [
        reply(calls=[grep2]),
        reply(calls=[commit2]),
        reply("Here's the Not_Encrypted decompile."),
    ])
    agent.tool_executor.run = AsyncMock(side_effect=[_GREP_RESULT_2VARIANTS, "decompiled body"])

    out2 = [m async for m in agent.handle_chat(_msg("the non-encrypted one"), ctx)]

    dispatched2 = [c.args[0] for c in agent.tool_executor.run.await_args_list]
    assert dispatched2 == ["apk_grep_smali", "apk_decompile_method"]
    agent.tool_executor.run.assert_any_await("apk_decompile_method", commit2.arguments, ctx)
    assert isinstance(out2[-1], ResponseMessage)
    assert out2[-1].text.startswith(
        "Here's the Not_Encrypted decompile.\n\nTools run: ")
    # No second handback question was raised, and the resolved set didn't grow
    # (same group, not re-recorded).
    assert len(agent._disambig_resolved[ctx.channel_id]) == 1
    msgs = ctx.conversation.get_messages_for_api(system_prompt="S")
    _assert_toolcalls_paired(msgs)


@pytest.mark.asyncio
async def test_poll_spin_does_not_handback():
    """A poll tool (frida_read_hook_events / list_sessions) that keeps
    returning the same result is exempt from the spin handback — legitimate
    re-polls must not be penalized into an early stop (see repeat_guard.py).
    The backend still stops being hit once the guard's hard limit kicks in,
    but the turn runs to the round cap instead of handing back early."""
    agent = _make_agent(mode="on")
    call = ToolCall(id="t1", name="frida_list_sessions", arguments={})
    script(agent, [reply(calls=[call])], repeat_last=True)
    agent.tool_executor.run = AsyncMock(return_value="no sessions")
    ctx = _ctx()

    out = [m async for m in agent.handle_chat(_msg("hi"), ctx)]

    assert isinstance(out[-1], ResponseMessage)
    assert "stuck" not in out[-1].text.lower()
    assert "limit" in out[-1].text.lower()
    assert agent.tool_executor.run.await_count <= 3
    msgs = ctx.conversation.get_messages_for_api(system_prompt="S")
    _assert_toolcalls_paired(msgs)

# --- Task 6: the ctx slug stamp (D41-D47) -----------------------------------

@pytest.mark.asyncio
async def test_d41_stored_slug_stamped(tmp_path):
    """D41: cwd inside a project with a valid stored slug -> the stamp puts
    the stored slug on ctx after one turn."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    slug = "bench-store-abc123"
    marker = tmp_path / ".pare"
    marker.mkdir()
    (marker / "project").write_text(slug + "\n")
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug == slug


@pytest.mark.asyncio
async def test_d42_no_project_slug_none(tmp_path):
    """D42: cwd with no marker anywhere up the tree -> NoProjectError caught
    -> ctx.project_slug is None (fail closed downstream)."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug is None


@pytest.mark.asyncio
async def test_d43_invalid_stored_slug_none(tmp_path):
    """D43: .pare/project holds something ArcticBase rejects ->
    InvalidStoredSlugError caught -> ctx.project_slug is None."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    marker = tmp_path / ".pare"
    marker.mkdir()
    (marker / "project").write_text("UPPER-SLUG\n")
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug is None


@pytest.mark.asyncio
async def test_d44_missing_project_file_created(tmp_path):
    """D44: marker dir present but no stored slug -> the stamp creates the
    file (documented, idempotent behavior) and stamps the derived slug."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    (tmp_path / ".pare").mkdir()
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    proj = tmp_path / ".pare" / "project"
    assert proj.exists()
    stored = proj.read_text().strip()
    assert ARCTIC_BASE_SLUG_RE.fullmatch(stored)
    assert ctx.project_slug == stored


@pytest.mark.asyncio
async def test_d45_none_cwd_attribute_untouched(tmp_path):
    """D45 (P-pin): a real HandlerContext with cwd=None -> the project_slug
    value is never set (stays at its v1.12.0 declared default None; the
    isinstance(cwd, str) guard skips)."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    ctx = HandlerContext(conversation=Conversation(history_depth=50),
                         channel_id="test", writer=None, cwd=None)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug is None  # v1.12.0 default; guard must not set it


@pytest.mark.asyncio
async def test_d46_path_cwd_attribute_untouched(tmp_path):
    """D46 (P-pin): real HandlerContext, cwd a Path (R11: str-only) -> the
    value is never set, even though a valid project sits there."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    marker = tmp_path / ".pare"
    marker.mkdir()
    (marker / "project").write_text("bench-store-abc123\n")
    ctx = HandlerContext(conversation=Conversation(history_depth=50),
                         channel_id="test", writer=None, cwd=tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug is None  # v1.12.0 default; guard must not set it


@pytest.mark.asyncio
async def test_d47_custom_marker_resolves(tmp_path):
    """D47: config.project_marker='.projx' -> the stamp resolves via the
    custom marker dir, not .pare."""
    agent = _make_agent(mode="off")
    agent.config = SimpleNamespace(project_marker=".projx", max_response_tokens=4096)
    _text_turn(agent)
    slug = "projx-slug-0001"
    marker = tmp_path / ".projx"
    marker.mkdir()
    (marker / "project").write_text(slug + "\n")
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug == slug


@pytest.mark.asyncio
async def test_d48_unreadable_project_file_none(tmp_path):
    """D48: .pare/project holds non-UTF-8 bytes -> read_text() raises
    UnicodeDecodeError (not a ProjectSlugError) -> caught at the stamp ->
    ctx.project_slug is None; the turn itself completes."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    marker = tmp_path / ".pare"
    marker.mkdir()
    (marker / "project").write_bytes(b"\xff\xfe\x00not-utf8")
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug is None


@pytest.mark.asyncio
async def test_d49_project_path_is_directory_none(tmp_path):
    """D49: .pare/project exists as a DIRECTORY -> read_text() raises
    IsADirectoryError (OSError, not a ProjectSlugError) -> caught at the
    stamp -> ctx.project_slug is None; the turn itself completes."""
    agent = _make_agent(mode="off")
    _text_turn(agent)
    (tmp_path / ".pare" / "project").mkdir(parents=True)
    ctx = _ctx()
    ctx.cwd = str(tmp_path)
    msg = MagicMock(); msg.text = "hi"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert ctx.project_slug is None


@pytest.mark.asyncio
async def test_the_repeat_guard_still_blocks_when_the_library_injects_reserved_args():
    """O1 regression. THE GUARD'S TWO HARD-BLOCK TRIGGERS WERE UNREACHABLE
    FOR ANY ARTIFACT-PRODUCING TOOL.

    `RepeatGuard` keys every entry on `_signature(name, arguments)`, which
    includes the WHOLE argument dict. `handle_chat` calls the guard twice
    around one dispatch with the same object -- `should_run` before,
    `record` after -- and in between, for a tool whose `produces` is
    `artifact`, `agent_core/workers/risk_pool.py:499-500` writes into that
    very dict:

        arguments[RESERVED_SLUG_ARG] = slug
        arguments[RESERVED_DRIVE_ID_ARG] = spec.artifact_drive_id

    It is the caller's dict, passed through with no copy. So `should_run`
    computed signature S1 from the pre-injection dict and found nothing;
    `record` stored the entry under the post-injection S2. S1 was never
    written, so every later identical call missed again and BOTH triggers --
    `hard_after` and `call_ceiling` -- could never fire. The soft
    no-progress note still worked, because `record` is self-consistent on
    S2, which is what made the guard look alive.

    This test is the sibling of
    `test_repeat_guard_short_circuits_a_spinning_tool_call`, which is its
    CONTROL: identical scenario without the injection, blocking at the hard
    limit. The only difference between the two is the side effect, which is
    what makes the side effect the cause.

    THE ORACLE IS THE BACKEND CALL COUNT, not the guard's internals: the
    whole point of the guard is that it stops spending backend round-trips,
    and `await_count` is the only thing that measures that. Reserved-arg
    names are imported from `agent_core` rather than written as literals, so
    this test follows a rename instead of silently stopping testing.
    """
    from agent_core.workers.artifacts import RESERVED_DRIVE_ID_ARG, RESERVED_SLUG_ARG

    agent = _make_agent(mode="on")

    def _fresh_round():
        # A FRESH dict per round, which is what the real path does: every
        # completion is parsed off the wire into new objects. Reusing ONE
        # ToolCall makes this test VACUOUS -- the injected keys stay in the
        # dict, so from round 2 on both guard calls agree on the
        # post-injection signature by accident and the guard blocks even
        # unfixed. Measured: that version passed against the pre-fix code.
        return reply(calls=[ToolCall(id="t1", name="console_capture",
                                     arguments={"duration_s": 5})])

    script(agent, _fresh_round)

    async def _run_and_inject(name, arguments, ctx):
        # Exactly what risk_pool does to the caller's dict, in place.
        arguments[RESERVED_SLUG_ARG] = "proj-abc123"
        arguments[RESERVED_DRIVE_ID_ARG] = "2f1a9c6e-0000-4000-8000-000000000000"
        return "0 bytes captured"

    agent.tool_executor.run = AsyncMock(side_effect=_run_and_inject)
    ctx = _ctx()
    msg = MagicMock(); msg.text = "capture the console"

    out = [m async for m in agent.handle_chat(msg, ctx)]

    assert agent.tool_executor.run.await_count <= 3, (
        "the guard never blocked: the backend was hit "
        f"{agent.tool_executor.run.await_count} times for one identical "
        "call, so both hard-block triggers are unreachable")
    assert isinstance(out[-1], ResponseMessage)
    assert "stuck" in out[-1].text.lower(), (
        "the spin never escalated to the operator, so `tripped` is keyed "
        "on a signature the dispatch no longer has")


@pytest.mark.asyncio
async def test_injection_does_not_merge_two_genuinely_different_calls():
    """The other side of O1, so the fix cannot be "ignore the arguments".
    The argument dict is part of the key ON PURPOSE -- two different calls
    to the same tool must stay distinct, or the guard would block a
    legitimate second query. Two distinct calls, each issued twice, must all
    four reach the backend: four is below the hard limit for either
    signature, and would be above it if they shared one.
    """
    from agent_core.workers.artifacts import RESERVED_SLUG_ARG

    agent = _make_agent(mode="on")
    def _round(duration):
        # Fresh dict per round, for the reason given in the test above.
        return reply(calls=[ToolCall(id=f"t{duration}", name="console_capture",
                                     arguments={"duration_s": duration})])

    script(agent, [_round(5), _round(9), _round(5), _round(9), reply("done")])

    seen: list[int] = []

    async def _run_and_inject(name, arguments, ctx):
        seen.append(arguments["duration_s"])
        arguments[RESERVED_SLUG_ARG] = "proj-abc123"
        return f"captured {arguments['duration_s']}s"

    agent.tool_executor.run = AsyncMock(side_effect=_run_and_inject)
    ctx = _ctx()
    msg = MagicMock(); msg.text = "capture twice at two durations"

    [m async for m in agent.handle_chat(msg, ctx)]

    assert sorted(seen) == [5, 5, 9, 9], (
        f"the two distinct calls were not kept distinct: {seen}")


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["on", "auto"])
async def test_the_configured_reply_limit_reaches_every_model_call(mode):
    """PARE_MAX_RESPONSE_TOKENS, on the turn's first call and on the call after
    a tool result."""
    agent = _make_agent(mode=mode)
    agent.config.max_response_tokens = 10000
    agent.tool_executor.run = AsyncMock(return_value="result")
    call = ToolCall(id="1", name="read_file", arguments={})
    model = script(agent, [reply(calls=[call]), reply("done")])
    async for _ in agent.handle_chat(SimpleNamespace(text="hi"), _ctx()):
        pass
    assert [c.kwargs["max_tokens"] for c in model.call_args_list] == [10000, 10000]


# --- One streaming path for every model call ---

def _call(name="grep", id_="t1"):
    return ToolCall(id=id_, name=name, arguments={"q": id_})


async def _turn(agent, ctx):
    return [m async for m in agent.handle_chat(_msg("hi"), ctx)]


def _streamed(messages):
    return "".join(m.token for m in messages if isinstance(m, StreamChunkMessage))


@pytest.mark.parametrize("mode", ["auto", "on"])
async def test_every_round_streams(mode):
    agent = _make_agent(mode=mode)
    agent.tool_executor.run = AsyncMock(return_value="r")
    model = script(agent, [reply(calls=[_call()]), reply("done")])
    await _turn(agent, _ctx())
    assert [c.kwargs["reasoning"] for c in model.call_args_list] == [mode, mode]
    agent.inference.stream.assert_not_called()
    agent.inference.complete.assert_not_called()


async def test_text_sent_with_tool_calls_is_saved():
    agent = _make_agent()
    agent.tool_executor.run = AsyncMock(return_value="r")
    script(agent, [reply("Looking.", calls=[_call()]), reply("done")])
    ctx = _ctx()
    await _turn(agent, ctx)
    record = ctx.conversation.messages[1]
    assert record["content"] == "Looking."
    assert record["tool_calls"][0]["id"] == "t1"


async def test_closing_message_equals_the_stream_across_rounds():
    """Both clients drop the closing message only when it equals the stream."""
    agent = _make_agent()
    agent.tool_executor.run = AsyncMock(return_value="r")
    script(agent, [reply("Looking.", calls=[_call()]), reply("Found it.")])
    out = await _turn(agent, _ctx())
    assert out[-1].text == _streamed(out)
    renderer = TurnRenderer()
    shown = "".join(c.text for m in out for c in renderer.feed(m))
    assert shown.count("Found it.") == 1
    assert shown.count("Looking.") == 1


async def test_reasoning_is_shown_and_not_saved():
    agent = _make_agent(mode="auto")
    agent.tool_executor.run = AsyncMock(return_value="r")
    script(agent, [reply(calls=[_call()], reasoning="secret one"),
                   reply("done", reasoning="secret two")])
    ctx = _ctx()
    out = await _turn(agent, ctx)
    assert [m.token for m in out if isinstance(m, ThinkingChunkMessage)] == [
        "secret one", "secret two"]
    assert "secret" not in json.dumps(ctx.conversation.messages)
    assert "secret" not in out[-1].text


async def test_hidden_reasoning_sends_one_empty_chunk_per_call():
    from agent_core.inference import ReasoningDelta, TextDelta
    agent = _make_agent(mode="auto")
    last = reply("done", reasoning="ab")

    async def _stream(*_a, **_k):
        for item in (ReasoningDelta("a"), ReasoningDelta("b"), TextDelta("done"), last):
            yield item

    agent.inference.reply_stream = _stream
    ctx = _ctx()
    ctx.conversation.overrides["reasoning_display"] = "hide"
    out = await _turn(agent, ctx)
    assert [m.token for m in out if isinstance(m, ThinkingChunkMessage)] == [""]


async def test_usage_recorded_for_every_call():
    agent = _make_agent()
    agent.tool_executor.run = AsyncMock(return_value="r")
    agent.record_usage = MagicMock()
    one, two = (Usage(prompt_tokens=n, completion_tokens=n, total_tokens=n) for n in (1, 2))
    script(agent, [reply(calls=[_call()], usage=one), reply("done", usage=two)])
    await _turn(agent, _ctx())
    assert [c.args for c in agent.record_usage.call_args_list] == [
        ("test", one), ("test", two)]


async def test_answer_after_publish_failure_does_not_repeat_earlier_text():
    """The failure notice is a ResponseMessage, which ends the turn for a
    client, so the closing message covers only what streamed after it."""
    agent = _make_agent()
    agent.tool_executor.run = AsyncMock(return_value="r")
    agent._publish_artifact_descriptor = MagicMock(return_value="publish failed")
    script(agent, [reply("Looking.", calls=[_call()]), reply("Found it.")])
    out = await _turn(agent, _ctx())
    failed = next(i for i, m in enumerate(out) if getattr(m, "text", "") == "publish failed")
    assert out[-1].text == _streamed(out[failed:])
    assert "Looking." not in out[-1].text
