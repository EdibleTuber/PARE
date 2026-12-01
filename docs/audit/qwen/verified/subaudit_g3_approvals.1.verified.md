# Verified: pare/tui/app.py sub-audit, GROUP G3 (the HITL approval path)

- Repo: PARE, `main`, HEAD `79dd072`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 265-line
  RETURN, exit 0, **810 seconds**. Read-receipt `INDEX.md wc -l = 155` —
  **correct**.
- Leads: **15**, all from the `handle_tool_approval_request` and
  `_send_approval_response` docstrings.
- Outcome: **15 of 15 settled, ZERO NEW FINDINGS.** Two reviewer findings are
  W9 sites it labelled as W9 itself; the third is refuted as a mis-scoped
  comparison. **This is the best-built surface the audit has examined, and the
  reasons are worth recording.**

## The question the docstrings do not answer, asked blind and answered fully

Neither docstring says anything about **identity** or about **abandonment** —
all fifteen claims concern non-blocking behaviour and exception safety. So the
brief withheld synthesis's findings and asked for an enumeration: every way the
modal can go away, the callback value each produces, and whether a path exists
that leaves the daemon waiting on a decision that never comes.

It produced the complete table and the right answer:

    Approve once / for session / with justification / Deny -> a
      ToolApprovalResponseMessage -> reaches daemon
    Escape -> action_deny_unanswered() -> _resolve(approved=False) -> reaches daemon
    App quit (Ctrl+Q) -> callback never fires -> no, "but app is dead, not a
      modal defect"

**No path leaves the daemon waiting**, and the line that guarantees it is
`pare/tui/widgets/approval.py:133-137`, whose own docstring states the hazard in
the same words the brief used: "Closing the modal without an explicit decision
(Escape) must deny, never leave the daemon waiting on a decision that never
comes." The Ctrl+Q observation is honest and correctly dismissed — a dead app
has no daemon connection to answer on.

Synthesis had reached the same conclusion independently, including the specific
worry that `_send_approval_response` is annotated
`response: ToolApprovalResponseMessage` while a Textual `push_screen` callback
receives whatever `dismiss()` passes — so a bare `dismiss()` would hand it
`None`. There is no bare `dismiss()`: `_resolve` (`approval.py:139-147`) is the
single funnel and every exit goes through it.

## Identity is safe by construction

`approval.py:142` is `proposal_id=self.request.proposal_id`, and `self.request`
is set once in `__init__` (`:78`). One `ApprovalModal` is constructed per
request (`app.py:910`), so each modal carries its own request and each dismiss
answers that request. Two approvals arriving together cannot cross: the modals
stack, and each callback is bound to its own screen. Reviewer and synthesis
agree, and the reviewer named the mechanism rather than just asserting the
conclusion, which is what the brief asked for.

## F3 REFUTED — it compares more than the claim asserts

The reviewer answered Q3 "**Identical: no**", on the grounds that `_submit_line`
writes the `you>` echo BEFORE its try (`app.py:806-808`) while
`_send_approval_response` writes only on failure, and filed it [Low].

**The claim is about the GUARD, and the guards are identical.** The docstring
says "Guarded the same way as `on_input_submitted`'s chat send" and then says
exactly what it means by it: the send can hit a dead socket, and an uncaught
exception here would exit the whole app, so "Catch it, log it, and surface it in
the transcript instead of crashing." Both sites are `try:` / `except Exception
as exc:` / `logger.exception(...)` / `self._write_transcript(f"[...: {exc}]")` —
same breadth, same logging, same surfacing. The reviewer's own evidence for
"no" lists those three identical properties first.

The pre-send echo is a **different feature with its own documented rationale**
(`:800-801`, `:804-805`: written first because "a reply cannot precede it, and
it stays if the send fails"). It is not part of the guard, and nothing in the
compared sentence claims the two methods write the transcript identically.

**The narrower true observation, recorded and NOT filed:** on failure the
approval line is `[approval response not sent: {exc}]`, which does not name the
decision, so a transcript read later does not say whether the lost response was
an approve or a deny. It does not meet the register's bar — the only person who
sees that line is the operator who just made the decision — and the consequence
is immaterial, since the failure mode is a dead daemon and the turn is lost
regardless.

## F1 and F2 are W9, and the reviewer said so while filing them

Both are `pare/tui/widgets/approval.py`'s citations into `risk_pool.py`, and
both are **stale**, which synthesis measured independently before the dispatch:
`:409-414` is now a comment about `or {}` collapsing falsy non-dicts in tier
normalization, and `:481-482` is an f-string about an undeclared
`artifact_drive_id`. The reviewer found the same and also located the real
behaviour — the gate at `:513-521` and the critical re-check at `:586-587`. Both
are already named sites of **W9**, and the brief put W9 out of scope; it
labelled each "W9 site" in its own findings list, so this is a scope slip rather
than a disagreement. Not filed.

**The control is intact and STRONGER than the docstring quotes, which is the
reassuring half and is why this is not escalated.** The docstring quotes
`if effective == "critical" and decision.approved and not justification:
decision = DENIED`. The real guard (`risk_pool.py:586-587`) is
`if effective == "critical" and decision.approved and not (decision.justification
or "").strip():` — it also rejects a whitespace-only justification. Session
scope is kept away from critical in two more places (`:514`, `:595`).

## The citation that did NOT rot, and why that is informative

`app.py:815-816` cites `agent_core/client.py:53` for
`assert self.writer is not None, "connect() before send()"`. It is **exact** —
line 53, that assert. The reviewer confirmed it too, and separately confirmed
`approval.py:41-45`'s citation of `agent_core/adapters/cli.py:64-75`.

So in one package, citations into the small stable `client.send` and the CLI
adapter survive while two into the large, actively-changed `risk_pool.py`
rotted. That matches what a measurement against agent_core 1.13.0 already found
for `pare/capture_store.py`'s two citations, which also point at small stable
methods and also survived two minor bumps. **The predictor of citation rot is
the churn of the cited region, not the age of the citation** — useful when
deciding which cross-repo pointers are worth replacing with method names.

## Two leads the reviewer resolved that synthesis had left as framework internals

`app.py:921-924` claims an uncaught exception reaches `App._handle_exception`,
"which EXITS the whole app". Synthesis treated this as a Textual internal and
did not confirm it. The reviewer read the installed package and cited
`textual/app.py:3263-3283` — `_handle_exception` calls `panic`/`_fatal_error`
and then `self.exit()`. Claim CONSISTENT, now evidenced rather than assumed.

It also refined the `call_next` claim: the `ResultCallback` runs **after**
`dismiss()` returns, not during it.

## Not claimed

Whether Textual's screen stack can be manipulated by application code to pop an
`ApprovalModal` without invoking its callback — no such call exists in PARE, but
the framework's full API surface was not audited for one.
