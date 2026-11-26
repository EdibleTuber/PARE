# Verified: step 3b — worker load/unload → tool registration → prompt

- Repo: PARE, `main`, HEAD `b76683e`. Installed `agent_core` 1.13.0.
- Reviewer: `reviewer-egpu`, 305-line RETURN, exit 0, **841 seconds**.
- Read-receipt: `INDEX.md wc -l = 122` — **correct**.
- Reviewer outcome: **one finding** (`render_tools_catalog` is dead code), plus two
  censuses with counts, and a clean verdict on the core question.
- Synthesis outcome: **the registration ordering is CLEAN and confirmed**; the
  reviewer's finding is **RULED OUT** as a documented decline; **W18 [Low]** filed
  for the thing its Q5 reasoning stepped over.

## The census questions worked

`rules/26` was written after 3a, where enumerating three destinations capped the
reviewer's search at three. This brief replaced the enumerations with "a census, and
I do not know the count … state how many you found, and say what you searched for."

Both censuses came back with a count (7 sites touching the offered tool set, 5
system-prompt contributors), an explicit methodology line listing search terms, and
a live-versus-captured column I had not asked for by name. The dead
`render_tools_catalog` surfaced unprompted. That is a materially better instrument
than 3a's enumeration, on its first use.

## The core result: there is no window where the two disagree

**Load**, re-read and confirmed: `agent.py:246` → `load_autoload`
(`manager.py:609`) → `load` (`:331`, under `self._locks[name]`) → `_load_body`
(`:377`): `add_spec` (`:380`), `connect` (`:398`), `list_tools` (`:420`),
`make_tool_class` per tool (`:430-435`), then **`self._executor.add_all(classes)`
(`:437`) — the tool becomes callable here** — then `self._loaded[name] = names`
(`:447`).

**Unload**: `unload` (`:530`) → `_unload_locked` (`:534`):
**`self._executor.remove_worker(name)` (`:545`) — stops being callable here** —
then `remove_spec` (`:546`, which bumps the generation and evicts approvals), then
`disconnect` (`:552`).

Both directions change the tool set **before** the model is told, because the model
is only ever told at the next turn's `schemas()` (`agent.py:597`, `:846`). So the
model is never offered a tool it cannot call.

**The reason it cannot drift** is one line: `executor.py:133-146` `schemas()` reads
`self._tools` **at call time**. The reviewer's census found seven sites that build,
read or change the offered set and exactly one captured value
(`inference.py:242-243`, which receives the list from its caller). There is no
cached schema list to go stale. Verified by re-reading all seven.

## W18 — the prompt names seven tools that do not exist

The model sees prefixed names: `tool_factory.py:52` `prefixed =
f"{worker.name}_{tool_name}"`, `:61` `_DynamicTool.name = prefixed`.

`pare/prompts/system.md` names frida's tools **unprefixed at eleven sites** —
`:69`, `:90`, `:93`, `:94`, `:103`, `:109`, `:111`, `:112`, `:114`, `:115`, `:116` —
including as an instructed sequence at `:114-115`: "`attach` → (`enumerate_methods`
…) → `java_hook` → … → `read_hook_events`". The worker is `frida`
(`workers.yaml:62`), so the offered names are `frida_attach`,
`frida_execute_script`, and so on.

**The tell is inside one file**: all eight `hardware_*` tools are named *with* their
prefix in the same prompt. One group must be wrong, and it is the frida group.

MEASURED: the convention is never stated in the prompt —
`grep -niE "prefix|worker_|\{worker\}|named after|qualified"` returns one line,
`:135`, about `/`-prefixed slash commands. Nothing tells the model to prepend
`frida_` itself.

**Low**, and the mitigations are named so the grade is auditable: the schemas are
authoritative and built live, `:149-152` tells the model "Read the live list; do not
recite a stale one", and frida is `autoload: false` (`workers.yaml:68`). The cost is
wasted rounds, not a wrong action.

**Why it survived**: `tests/test_system_prompt.py:80` asserts `"execute_script" in
p` and `:106` asserts `"read_hook_events" in f` — substring assertions that pass
equally against the prefixed spelling. They neither require the wrong name nor
detect it. The fix is therefore test-safe, and the stop-the-clock version is a test
that extracts backticked tool-shaped names from `system.md` and asserts each is
either a declarative tool or `{worker}_{tool}` for a worker in `workers.yaml`.

**Census boundary, stated rather than implied.** Verified correct: hardware's eight
prefixed names, and `read_vault_doc` (declarative, `pare/tools/read_vault_doc.py:19`
— PARE's declarative set is exactly `publish_finding`, `read_vault_doc`,
`static_analyze`). **Not resolved and not claimed:** `search_vault`,
`search_capture`, `read_capture`.

## The reviewer's finding, ruled out — and a near-miss of my own

`render_tools_catalog()` (`builder.py:72-80`) would emit the live, correctly-prefixed
names (`:79` uses `f['name']`), and `agent.py:394-400` does not call it. A census
found **no caller in PARE, PAL or agent_core**. The reviewer's own body says "this is
not a defect," which by the protocol's rule 5 means it is not a finding — and it is
right, because the decline is documented: `PAL/pal/prompts/system.py:7-8` says "PAL
keeps its hand-curated tool catalog here (grouped by purpose) rather than using
framework's `render_tools_catalog` (alphabetical/registration-order)." Rule 19.

**Worth recording because I nearly filed the opposite.** I had this drafted as the
X6/X8 shape — "the mechanism exists, the sibling consumer uses it, PARE does not" —
on the strength of a single grep hit in PAL naming the function. Reading the line in
context showed it was a docstring explaining why PAL *declines* it. The direction
reversed completely. **A grep hit naming a function is not evidence that the function
is called**, and on this surface the difference was between a finding and a ruling.

## Note on the dispatch

841 seconds, the longest of the audit. The Q1/Q2 walks are accurate step by step
across two packages, and the live-versus-captured distinction in Q3 is the single
most useful thing in the report — it is what makes the clean verdict provable rather
than plausible. Its Q5 is where it stopped short: having established that the prompt
gives examples rather than an enumeration, it concluded "in agreement" without
checking whether the examples were spelled correctly.
