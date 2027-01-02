"""system_prompt embeds the base RE-methodology prompt (Orient -> Enumerate ->
Hypothesize -> Verify -> Re-orient), plus vault + live-session mechanics.

Phrase assertions run against a whitespace-collapsed, lowercased copy of the
prompt (`_flat`) so prose can be re-wrapped without breaking tests; beat names
are checked on the raw text (they are distinct capitalized tokens)."""
import re
from pathlib import Path
from unittest.mock import MagicMock

from pare.agent import PareAgent


def _prompt() -> str:
    agent = PareAgent()
    pb = MagicMock()
    pb.render_profile.return_value = ""
    pb.render_wisdom.return_value = ""
    pb.render_scratchpad.return_value = ""
    pb.render_commands_catalog.return_value = ""
    agent.prompt_builder = pb
    ctx = MagicMock(); ctx.channel_id = "c"
    return agent.system_prompt(ctx)


def _flat() -> str:
    """Prompt with runs of whitespace collapsed to single spaces, lowercased."""
    return " ".join(_prompt().split()).lower()


def test_prompt_has_all_five_methodology_beats():
    p = _prompt()
    for beat in ("Orient", "Enumerate", "Hypothesize", "Verify", "Re-orient"):
        assert beat in p, f"missing beat: {beat}"


def test_enumerate_builds_candidate_set_before_committing():
    """The core fix: enumerate the candidate family before committing to one."""
    f = _flat()
    assert "candidate" in f
    assert "family" in f


def test_enumerate_candidates_are_externalized():
    """gemma won't retain an implicit set across turns; it must WRITE the list."""
    f = _flat()
    assert "list the candidates explicitly" in f
    assert "fallback" in f


def test_operator_description_is_a_lead_not_ground_truth():
    """Anti-overfitting: don't anchor on the operator/harness label as the target."""
    f = _flat()
    assert "lead" in f
    assert "corroborate" in f
    assert "menu label" in f or "harness" in f  # the anchor is named to be forbidden


def test_empty_is_not_a_contradiction():
    """Empty capture => action not triggered yet; do NOT change targets."""
    f = _flat()
    assert "triggered" in f
    assert "contradict" in f  # matches "contradict"/"contradicts"/"contradiction"


def test_hypothesis_before_action_is_a_hard_brake():
    """No stated hypothesis, no tool call — the brake against premature hooking."""
    f = _flat()
    assert "until you have written down" in f
    assert "no tool call" in f


def test_preserves_dataflow_exit_point_lesson():
    """Trace data to where it appears, not the named method's argument."""
    assert "doFinal" in _prompt()
    assert "not the named" in _flat()


def test_compute_path_avoids_java_bridge():
    """Preserve main's compute HOW: pure-JS execute_script, no Java, no atob."""
    p = _prompt()
    assert "execute_script" in p
    assert "atob" in p.lower()


def test_reorient_keeps_bidirectional_forward_lead():
    """A runtime-only class / native call is a forward lead back to static,
    not a dead-end."""
    assert "native" in _flat()


def test_no_repeat_discipline_has_requery_carveout():
    """The general no-repeat rule must not suppress the mandatory liveness check."""
    f = _flat()
    assert "list_sessions" in f
    assert "cannot have changed" in f


def test_preserves_vault_discipline():
    p = _prompt()
    assert "search_vault" in p
    assert "read_vault_doc" in p


def test_the_vault_tools_in_the_prompt_are_offered():
    """The installed agent_core has them, and PARE does not switch them off."""
    from agent_core.tools.builtin import BUILTIN_TOOLS

    from pare.agent import PareAgent
    offered = {tool.name for tool in BUILTIN_TOOLS} - PareAgent.disabled_builtins
    for name in ("search_vault", "lookup_name", "outline"):
        assert f"`{name}`" in _prompt()
        assert name in offered, f"the prompt names {name}, which PARE does not offer"


def test_preserves_dynamic_flow_steering():
    f = _flat()
    assert "enumerate_processes" in f
    assert "read_hook_events" in f
    assert "instrument from there" in f


def test_preserves_approval_gate_line():
    assert "least-invasive" in _flat()


# --- The hardware bench ---------------------------------------------------
#
# The live-TUI transcript failure this section pins: the model told the
# operator to type `/hardware_list_devices` and to "run /worker load
# hardware". The first half was a fabrication — `hardware_*` are worker
# tools the MODEL calls (like `frida_*`/`apk_*`), never slash commands an
# operator types; there is no `/hardware_*` command. The second half was a
# real PARE built-in (`/worker load hardware`) the operator DOES type, to
# load a worker that is not present at boot. The prompt must draw that line.


def test_hardware_worker_is_loaded_not_autoloaded():
    """Hardware is a networked worker absent from the toolset at boot; the
    prompt must say so and name the operator command that loads it."""
    f = _flat()
    assert "not autoloaded" in f
    assert "/worker load hardware" in f


def test_hardware_tools_are_model_calls_not_operator_slash_commands():
    """THE fix: `hardware_*` are tools the model invokes, not commands the
    operator types. Pin the correction by naming the exact forbidden form
    the model produced in the transcript (`/hardware_list_devices`)."""
    f = _flat()
    assert "hardware_list_devices" in f
    assert "never types a tool name" in f
    # the prompt names the fabricated slash form, to forbid it
    assert "`/hardware_list_devices`" in f


def test_hardware_tool_list_is_read_live_not_recited():
    """The hardware tool set changes between bench deployments; the model
    must read the live list rather than recite a stale one from memory."""
    f = _flat()
    assert "/worker tools hardware" in f


def test_hardware_mutating_tools_gate_for_approval():
    """The hardware worker's risk floor is high: power/flash/erase/write/
    glitch pause for operator approval and never run unattended."""
    f = _flat()
    assert "approval" in f
    assert "never run unattended" in f


# --- W18: the prompt names tools the model is never offered ----------------

def _worker_names() -> set[str]:
    """Worker names from the live workers.yaml, not a list here: a worker
    added later must widen the allowed prefixes without anyone editing this
    test."""
    import yaml
    data = yaml.safe_load(
        (Path(__file__).resolve().parents[1] / "workers.yaml").read_text(
            encoding="utf-8"))
    return set((data.get("workers") or {}).keys())


def _declarative_tool_names() -> set[str]:
    """PARE's own declarative tools, read from the classes rather than listed
    here: these are registered directly and are legitimately UNPREFIXED, so a
    hardcoded copy of the set would be a second place to update."""
    from pare.tools.publish_finding import PublishFinding
    from pare.tools.read_file import ReadFile
    from pare.tools.read_vault_doc import ReadVaultDoc
    from pare.tools.static_analyze import StaticAnalyze
    # Not a Tool class: handle_chat offers it itself, when a worker is not loaded.
    from pare.handback import REQUEST_WORKER
    return {PublishFinding.name, ReadFile.name, ReadVaultDoc.name, StaticAnalyze.name,
            REQUEST_WORKER}


# Backticked snake_case names in the prompt that are NOT worker tools, so they
# are correctly unprefixed. Framework builtins come from agent_core and never
# pass through `tool_factory`'s prefixing; `session_id` is a field name, and
# `start_line`/`end_line` are read_vault_doc arguments. Short and deliberate: adding to it should be a conscious act, which is
# the point of the check.
_FRAMEWORK_BUILTIN_TOOLS = {"search_vault", "lookup_name", "search_capture", "read_capture"}
_NOT_TOOLS = {"session_id", "start_line", "end_line"}


def test_every_tool_name_in_the_prompt_is_one_the_model_is_actually_offered():
    """W18. Worker tools reach the model under `{worker}_{tool}` --
    `tool_factory.py` sets `_DynamicTool.name = f"{worker.name}_{tool_name}"`
    and that name is what the schemas carry. The prompt named frida's tools
    BARE at fourteen places, while naming all eight of hardware's WITH the
    prefix in the same file, and never stated the convention anywhere, so
    nothing told the model to prepend `frida_` itself.

    Asserts the PROPERTY rather than re-spelling the fourteen sites, which is
    the whole point: a tool renamed or a worker added later fails this test
    instead of rotting into the prompt. The allowlists are of things that are
    NOT worker tools, so they stay small and adding to one is deliberate.

    GAP STATED RATHER THAN IMPLIED: this catches only names containing an
    underscore. `attach` is a real frida tool whose bare form is an ordinary
    English word, so no regex can flag it without the worker's contract
    installed -- and no contract package is installed in this venv (measured:
    `test_risk_overrides_coverage` fails at `assert installed`). After the fix
    it reads `frida_attach` and passes here; a future regression to the bare
    form would not be caught by this test.
    """
    prompt = _prompt()
    workers = _worker_names()
    allowed = (_FRAMEWORK_BUILTIN_TOOLS | _NOT_TOOLS
               | _declarative_tool_names())

    tokens = set(re.findall(r"`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)`", prompt))
    unprefixed = sorted(
        t for t in tokens
        if t not in allowed
        and not any(t.startswith(f"{w}_") for w in workers)
    )

    assert not unprefixed, (
        "the system prompt names these tools in a form the model is never "
        f"offered: {unprefixed}. Worker tools are exposed as "
        f"{{worker}}_{{tool}} (workers here: {sorted(workers)}), so a model "
        "following the prompt emits a name absent from the schemas. Either "
        "prefix the name or, if it is not a worker tool, add it to the "
        "allowlist in this file with a reason."
    )


def test_the_prompt_states_the_worker_prefix_convention():
    """W18's other half. Correcting the fourteen names fixes today's prompt;
    it does not tell the model the RULE, so the next tool named in prose is
    one coin-flip away from the same defect. MEASURED before this was added:
    `grep -niE "prefix|worker_|\\{worker\\}|named after|qualified"` over the
    prompt returned exactly one line, about `/`-prefixed slash commands.

    Asserts the NOTATION rather than a sentence -- `{worker}_{tool}` is what
    the mechanism itself is written in (`tool_factory.py`'s own docstring
    uses it), so it is the most stable string available to assert on. Added
    because deleting the convention paragraph was measured to pass every
    other test in this file.
    """
    assert "{worker}_{tool}" in _prompt(), (
        "the prompt no longer explains that worker tools are exposed as "
        "{worker}_{tool}; a model naming a tool from prose has nothing "
        "telling it to prepend the worker name"
    )
