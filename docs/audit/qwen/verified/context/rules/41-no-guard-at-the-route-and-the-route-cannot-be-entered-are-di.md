# REUSABLE — "no guard at the route" and "the route cannot be entered" are different claims


T5 of the agent.py recovery sub-audit found an unprotected route and filed
nothing. The distinction is worth stating because it is the difference between
W23 (filed) and this (not).

`_settle`'s docstring (`pare/agent.py:665-670`) asserts a universal: every
tool_call id "must be settled before this round can be abandoned **by any
route**". Enumerating the routes out of `handle_chat`'s tool loop finds seven,
and the outer `except Exception` near `:862` has **no `_settle` call of its
own**. That is a real asymmetry.

It is not a finding, and three separate tests all say so:

1. **Reachability.** Nothing between `:696` (where the round's tool_calls are
   written) and `:818` (where results are written) can raise an `Exception`.
   `ToolExecutor.run` returns an error string for every `Exception` and
   re-raises only `CancelledError`; `_publish_artifact_descriptor` catches
   `ArcticBaseError`/`OSError` and never raises; `guard.should_run`/`record` do
   not raise. The only thing that CAN arrive is `CancelledError`, and `:772`
   settles it explicitly before re-raising.
2. **The author documented the mechanism at the relevant site.** The comment at
   `:764-769` says "ToolExecutor.run re-raises CancelledError — a
   BaseException — so the `except Exception` below never sees it, and without
   this the round's add_assistant_tool_calls entry would keep ids that no tool
   result ever answers, invalidating this channel's NEXT request." Rule 30's
   test is whether a documented rationale addresses YOUR gap. This one does.
3. **The register's bar.** Name what a reader would WRONGLY conclude. A reader
   concludes every route settles; that is true. There is no wrong belief
   available, so there is no finding.

**Contrast with W23, filed the same sub-audit on a similar-looking shape.**
There the unprotected path was reachable by a condition in the same file
(`task.done()`), the docstring named the exact resulting failure as "the bug"
it had fixed, and the obvious fix was the wrong one. Shape alone does not
decide; reachability, documentation at the site, and an available wrong
conclusion decide.

**The question to put in the brief**, which is what produced this cleanly:
ask the reviewer to enumerate every route AND to "state whether a route is
unreachable because of a guard at the route itself, or because of something a
DIFFERENT function happens to do — those are not the same, and I want to know
which." It found all seven routes including the withheld one and answered the
reachability question directly.

**The residue, recorded because it is real and is not a defect.** The
invariant's safety on the exception route rests on `ToolExecutor.run`'s
behaviour, which lives in **another package**. W9 proved in this codebase that
one dependency-bump commit (`49ba3bc`) silently broke five cross-repo citations
at once. If that method ever let an `Exception` through, `:862` would persist
dangling tool_call ids to the Conversation's JSONL and the channel's NEXT
request would be invalid. A cross-package durability exposure, not a finding.
