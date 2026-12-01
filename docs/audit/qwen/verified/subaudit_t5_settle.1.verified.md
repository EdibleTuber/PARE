# Verified: agent.py recovery sub-audit, T5 (round settlement)

- Repo: PARE, `main`, HEAD `80ca9ec`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 97-line
  RETURN, exit 0, **975 seconds**.
- Read-receipt: `INDEX.md wc -l = 146` — **correct**.
- Leads: **12**, every one arriving marked `consistent`.
- Outcome: **12 of 12 settled, ZERO FINDINGS, and the clean result is the
  finding.** The reviewer filed nothing, which is the right answer.

## The withhold-and-ask produced a clean negative, and that is a result

Synthesis walked the round loop before dispatch and found what looked like a
gap: of the routes out of a tool round, the outer `except Exception` near
`:862` has **no `_settle` call at the route itself**. The four
`_settle_and_handback` returns settle at `:685`; the text-response `return` at
`:854` and the `MAX_TOOL_ROUNDS` exhaustion at `:859` are both safe because all
results were already written at `:818`; the `CancelledError` path settles
explicitly at `:772`. The outer handler settles nothing.

The brief withheld that entirely and asked the reviewer to **enumerate every
route out of a round** and, crucially, to "state whether a route is unreachable
because of a guard at the route itself, or because of something a DIFFERENT
function happens to do — those are not the same, and I want to know which."

It found **all seven routes, including the one withheld**, and answered the
reachability question directly: `:862` is "reachable today? **no** (no
exception can raise between 696-818; ToolExecutor.run catches all exceptions
except CancelledError which is handled at 761-773)". It also independently
identified the two protecting facts — `ToolExecutor.run` returns an error
string for every `Exception` and re-raises only `CancelledError`, and
`_publish_artifact_descriptor` catches `ArcticBaseError`/`OSError` and never
raises.

Two independent enumerations of a 170-line loop agreeing on all seven routes is
the strongest negative result this audit has produced.

## Why it is NOT filed, decided against this register's own bar

The register's test is: name the file, the line, and **what a reader or operator
would wrongly conclude.** A reader of `_settle`'s docstring concludes that every
route out of a round settles its ids. That conclusion is **correct**. There is
no wrong belief to name.

And the protection is not accidental. The comment at `:764-769`, at the
`CancelledError` handler, reads: "ToolExecutor.run re-raises CancelledError — a
BaseException — **so the `except Exception` below never sees it**, and without
this the round's add_assistant_tool_calls entry would keep ids that no tool
result ever answers, invalidating this channel's NEXT request." **The author
reasoned about the exact relationship between the executor's exception
behaviour and the outer handler, at the relevant site, and wrote it down.** That
is what rule 30 asks for: a documented rationale that addresses the gap.

Compare W23, filed earlier this sub-audit on a superficially similar shape.
There the unprotected path was reachable by a condition in the same file
(`task.done()`), the docstring named the exact resulting failure as "the bug"
it had fixed, and the obvious fix was the wrong one. None of those hold here.
Filing this would be over-filing, and rule 31 is explicit: an implementation
that HAS the guard on every reachable route is not where a missing-guard
finding goes.

## The one thing worth recording that neither the code nor the docstring says

The invariant's safety on the exception route rests on `ToolExecutor.run`'s
swallowing behaviour, **which lives in another package.** W9 already proved in
this codebase that a one-line dependency bump (`49ba3bc`, "require agent_core
v1.12.0") silently broke five cross-repo citations at once. If `ToolExecutor.run`
ever let an `Exception` through, `:862` would persist dangling tool_call ids to
the Conversation's JSONL and the channel's NEXT request would be invalid — a
durable, user-visible failure.

That is a cross-package durability observation, not a defect, and it is recorded
in `established_context.md` rather than filed. Nothing is wrong today.

## One imprecision in the RETURN, recorded for accuracy

For route `:862` the reviewer wrote "unsettled ids? no | **settled by 818**".
`:818` is `conv.add_tool_result(tc.id, result)` inside the per-tool loop, so it
settles only the ids already processed; had an exception fired mid-loop, the
remaining ids would be unsettled. The accurate statement is "no unsettled ids
**because the route cannot be entered**", not "settled by 818". Its reachability
conclusion is right and its reasoning for it is right; only that one cell is
mislabelled.

## Q2 answered and confirmed

S12's "never" is earned, twice over: `round_failures.clear()` at `:690` empties
the list before `_settle_and_handback` returns, AND every caller `return`s
immediately afterwards (`:745`, `:755`, `:795`, `:816`), so the end-of-round
flush at `:843-845` never executes after a handback at all. Synthesis reached
the same conclusion independently, including the second reason, which the
reviewer also stated.

## O1

Site at `:757`/`:782` acknowledged, not re-filed, and no different defect found
there by either side.

## Not claimed

Whether `conv.add_tool_result` or `conv.add_assistant` can raise — both treated
as non-raising by both analyses, and `agent_core/conversation.py` was not read
line by line. Whether a provider other than a "strict OpenAI-compatible" one
would in fact reject the dangling shape the docstring warns about.
