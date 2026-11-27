# REUSABLE — a registry assembled from two sources will be miscounted if you read one


T4 of the agent.py recovery sub-audit produced the same synthesis error twice
in one task, in two different registries, and the dispatch caught both.

**Error 1.** W24 was filed saying PARE has "exactly three" declarative tools.
There are **five**. `pare/agent.py:98` is a class-level
`tools = [ReadVaultDoc, SearchCapture, ReadCapture]`, and `register_tools`
(`:220-236`) appends two more conditionally — `StaticAnalyze` at `:230`,
`PublishFinding` at `:235`. I read `register_tools`, because that is where the
`"Declarative tools only"` docstring lives, and took its contents for the set.

**Error 2.** W25 was filed saying `handle_command`'s docstring names 2 of 12
commands. It names **5 of 25**. `CommandRegistry.build`
(`agent_core/commands/registry.py`) is
`BUILTIN_COMMANDS + list(agent_command_classes)` minus `disabled`;
`BUILTIN_COMMANDS` holds 13, and PARE's `disabled_builtins`
(`pare/agent.py:102-104`) disables none of them because it holds TOOL names
(`cat`, `head`, `tail`, `ls`, `grep`, `find`, `read_lines`) — a different
namespace that looks like it should be relevant and is not.

**Both are one error: the set has two sources and I measured one.** A
class-level list plus a runtime extension; framework builtins plus agent
classes. In each case the source I read was the one with the explanatory
docstring attached, which is exactly why it felt authoritative.

**And the error propagated before it was caught.** "Exactly three" had been
written into this file twice as a REUSABLE fact, so `mkctx` was shipping it to
every reviewer. Both occurrences are now corrected. A wrong count in a
reusable-facts block is worse than a wrong count in a finding, because the
finding gets re-read and the fact gets inherited.

**The procedure.** Before stating the size of any registered set: find the
assembly point — the `build`, the `register`, the `+` — and enumerate **every**
operand. Then grep for a disable/filter set and check which namespace it is in.
Then state the number with the assembly point cited, so the next reader can
re-derive it. Better still, per the stop-the-clock rule, state the sources
rather than the total.

**The irony is worth keeping as the memory hook:** W25 is a finding about a
docstring that enumerates part of a set, and synthesis's version of it
enumerated part of a set. If you are filing a finding about an incomplete
count, that is the moment to re-derive your own.
