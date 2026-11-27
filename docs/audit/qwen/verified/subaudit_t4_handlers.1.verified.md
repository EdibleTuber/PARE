# Verified: agent.py recovery sub-audit, T4 (the handlers)

- Repo: PARE, `main`, HEAD `84ac2fe`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 192-line
  RETURN, exit 0, **1125 seconds** — the longest dispatch of this sub-audit.
- Read-receipt: reported.
- Leads: **20**, all arriving `consistent` or `cannot_tell`.
- Outcome: **20 of 20 settled. Two findings, W24 [Medium] and W25 [Low]** —
  both found by synthesis before dispatch, both independently confirmed by the
  reviewer, and **both CORRECTED by it.** Nothing refuted in either direction.

## The dispatch corrected synthesis twice, the same way, in one task

This is the most useful thing T4 produced, and it is not a finding about PARE.

**W24 said "exactly three" declarative tools. There are five.** The reviewer
listed them — `ReadVaultDoc`, `SearchCapture`, `ReadCapture`, `StaticAnalyze`,
`PublishFinding` — and it is right. MEASURED: `pare/agent.py:98` is a
class-level `tools = [ReadVaultDoc, SearchCapture, ReadCapture]`, and
`register_tools` (`:220-236`) appends only the two conditional ones,
`StaticAnalyze` at `:230` and `PublishFinding` at `:235`. I read
`register_tools`, which is where the "Declarative tools only" docstring lives,
and took its contents for the whole set. The error made W24 narrower than the
truth — five tools bypass the gate, not three — so the finding strengthens; but
it was wrong, and I carried it from an earlier note rather than re-reading.

**W25 said 2 of 12 commands named, 10 omitted. It is 5 of 25, 20 omitted.**
MEASURED: `CommandRegistry.build` (`agent_core/commands/registry.py`) is
`BUILTIN_COMMANDS + list(agent_command_classes)` filtered by `disabled`;
`BUILTIN_COMMANDS` holds **13** (`/clear`, `/context`, `/help`, `/learnings`,
`/model`, `/profile`, `/promote`, `/quit`, `/rate`, `/scratch`, `/status`,
`/think`, `/wisdom`); and PARE's `disabled_builtins` (`pare/agent.py:102-104`)
disables **none** of them, because it holds TOOL names — `cat`, `head`, `tail`,
`ls`, `grep`, `find`, `read_lines` — which are a different namespace. So the
registry serves 25 and the docstring names 5.

**And the correction took a claim of mine down with it.** W25's fix shape
praised the docstring for saying "the builtins" generically "rather than naming
them, which is why that clause has not rotted." It does name them —
"the builtins `/help`, `/clear`, `/context`" — 3 of 13. That clause has rotted
exactly like the PARE half, and I credited it for a virtue it does not have
**because I never counted the builtins.** Both rows now carry the corrected
numbers and the correction note.

**The two errors are one error.** Each of these registries is assembled from
TWO sources — a class-level list plus a runtime extension, framework builtins
plus agent classes — and in both cases I measured one source and reported it as
the set. Rule 40. The irony is exact: W25 is a finding about an enumeration
that counts part of a set, and my version of it counted part of a set.

## W24 confirmed, and the reviewer added the right distinction

It marked P16 and P17 CONTRADICTED and named the deciding line itself —
`agent_core/tools/executor.py` `return await tool.run(arguments, ctx)` — then
made a distinction the leads did not: the chain **holds for worker tools**, via
`_DynamicTool.run` → `pool.call_tool`, and fails only for declarative ones. It
also reached the consequence independently: "`PublishFinding.run` performs
mutating writes to an external system without risk gating."

That is the finding as filed, and the per-tool-type framing is better than
"blanket failure". W24's row already carries it.

## W25 confirmed

P15 CONTRADICTED, with its own count. Confirmed and absorbed, numbers corrected
upward as above.

## W9's site handled exactly right, unprompted

The brief said one of the docstring's two cross-file citations was already
filed and one was not, and asked the reviewer to work out which from what it
read. Q4: "`agent_core/agent.py:147` = `) -> AsyncIterator[object]:` (signature
tail of handle_command, NOT a no-op) ... The agent_core cite is the filed W9;
the daemon cite is correct and NOT filed." Both halves right, and it did not
re-file W9. It reported the site as F3 "already filed, verified, do not
re-file" — which is bookkeeping, not a finding, and is treated as such.

Synthesis had independently reproduced the same measurement, including
`handle_other`'s real location at `:152`. **W9's census held** — `pare/agent.py:515`
is its fifth site, listed.

## P18 settled, which the reviewer could not

It marked P18 CANNOT_TELL ("approval future resolution mechanism not fully
visible"). MEASURED: `Daemon._route_approval_response`
(`agent_core/daemon.py`) is called at `:128-129` from inside
`_handle_connection`'s read loop and calls
`registry.resolve(msg.proposal_id, ToolDecision(...))` on
`agent.tool_approval_registry`. `handle_chat` runs as a separate task
(`asyncio.create_task(self._run_handler(...))`), so the read loop does keep
reading and does resolve the approval while that task is parked on its await.
**P18 is CONSISTENT.**

## Considered and not filed

`:516-520` reads "there is exactly one non-PARE-specific thing routed through
handle_other today (nothing; PAL's approval routing happens earlier...)".
Synthesis read "exactly one ... (nothing)" as self-contradictory and asked the
reviewer to judge it cold; it answered that clause A is corrected by
parenthetical B and the sentence means "one thing to discuss: the answer is
nothing". That is a strained but available reading, the parenthetical carries
the actual information, and no reader is misled about the code. Awkward, not
defective. Not filed.

## Not claimed

Whether the five declarative tools SHOULD be gated — §4.10's enforcement point
3 scopes HITL to operator-destructive operations, and that question belongs to
the open ungated/unaudited-declarative-tools lead, still unexamined against its
own spec. Whether `search_capture` and `read_capture` mutate anything (they read
by name; not verified).
