# Verified: agent.py recovery sub-audit, T6 (artifact publish)

- Repo: PARE, `main`, HEAD `4876532`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 191-line
  RETURN, exit 0, **870 seconds**.
- Leads: **14**, every one arriving marked `consistent`.
- Outcome: **13 of 14 consistent, R5 CONTRADICTED. W26 [Low] filed — found by
  the dispatch, and it corrected synthesis.** Plus a test-verification finding
  attached to X7. X7's own site was correctly left alone.

## The dispatch caught what synthesis half-checked

R5: "The content is the descriptor's **eight fields as-is plus a retrieval
command**" (`pare/agent.py:871-872`) — a 9-key object.

Synthesis verified the hard half. `ARTIFACT_DESCRIPTOR_FIELDS`
(`agent_core/workers/artifacts.py:27`) is **seven**, its docstring says "All
seven are required; none is optional. The eighth field of the object that gets
published, `produced_by`, is added by the daemon AFTER validation and never
travels", and `risk_pool.py:684-687` builds the descriptor from exactly those
seven plus `produced_by`, unconditionally. 8 confirmed. I called R5 "exactly
right" and moved on.

**I never read the three lines that build `content`.** `:906`
`content = dict(descriptor)` (8 keys), `:907` adds `retrieval`, `:908` adds
**`produced_at_project`**. Ten keys. The docstring omits one, and it is the key
that makes a published descriptor attributable to a project at all.

The reviewer traced the content construction and reported 10 against the
docstring's 9. It also found that `tests/test_publish_artifact_descriptor.py:228-229`
says it correctly — "carrying its eight fields plus the retrieval line built
from the DESCRIPTOR's host **and produced_at_project**" — so the accurate
sentence already exists in the repo, nine lines of test away from the
inaccurate one. Filed as **W26**.

**The lesson is not "check more".** It is that I spent the effort on the
cross-package half, which was interesting and required reading two files in
`agent_core`, and skipped the half that was three consecutive lines in the
function I already had open. Rule 42.

## The X7 test-verification finding, which matters for a pending decision

The brief put X7 out of scope and told the reviewer not to propose fixing it.
It obeyed, and then reported something adjacent and more useful:
`tests/test_publish_artifact_descriptor.py:68` is

    EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."

**The expectation is built by the same f-string, from the same dict, that the
code under test uses.** With respect to quoting the assertion is a tautology:
it passes for any `path` value, benign or hostile, before a fix and after one.
The pinned path is the benign `/mnt/bench-store/dump.bin`.

So the test that looks like it covers the retrieval line **cannot detect X7's
vector**, and a regression test for X7 must be NEW — pinning a literal expected
string containing shell metacharacters — and must be verified FAILING against
pre-fix code. Confirmed by synthesis by reading `:64-68`. Recorded as a
FIX-VERIFICATION NOTE on X7's row; **the finding itself is unchanged and still
awaiting the owner's decision.** This is the vacuous-assertion class, and it is
the second time this audit has found an instrument that cannot see the thing it
appears to measure (the first was `sweep_rejects.py`).

## What the other 13 leads turned out to be, all confirmed

- **R4, "exactly one workbench object"** — an idempotency claim on a method
  called once per tool result inside a loop, so the strongest candidate for a
  double-publish defect. It holds, with an explicit mechanism PARE owns:
  `:899` `ctx.artifact_descriptor = None` runs **before any publishing work**,
  under a comment saying so ("every failure path below still clears it and a
  second tool call in the same turn can never re-publish or publish a stale
  descriptor"). The reviewer added the sharper detail: the clear is before the
  slug check at `:901`, so even the no-slug failure path clears. The
  docstring's stated reason (agent_core never clears it) is the premise, not
  the mechanism; both are true.
- **R13, "never raises"** — the most load-bearing claim here, because the
  caller repeats it as fact at `:824` and **T5's entire no-finding conclusion
  depends on it.** Synthesis put it at risk deliberately: `:907` and `:909`
  subscript `descriptor['host']`, `['path']` and `["produced_by"]` **outside**
  the `try`, and the method validates only `isinstance(descriptor, dict)`
  (`:890`), never the keys. A `KeyError` there would make T5's `:862` route
  reachable and reopen it. It cannot happen: `validate_descriptor:231-233`
  iterates `ARTIFACT_DESCRIPTOR_FIELDS` and raises `DescriptorError` on any
  missing field, and `risk_pool.py:684-687` rebuilds the dict from scratch with
  all seven plus `produced_by`. **T5's conclusion stands**, checked rather than
  assumed.
- **R8, `spec.artifact_host` "by construction"** — verbatim true.
  `risk_pool.py:686` is
  `desc[f] = spec.artifact_host if f == "host" else descriptor[f]`: the host is
  SUBSTITUTED, not copied from the worker. The worker's reported host is used
  only to build a `host_note` mismatch warning (`:680-682`). This is the one
  claim in the sub-audit whose "by construction" is literally a construction.
- R1-R3, R6-R7, R9-R12, R14 — confirmed against the body.

## Not claimed

Whether `ArcticBaseClient.publish_descriptor` can raise something outside
`(ArcticBaseError, OSError)` — the reviewer raised a `json.dumps` path in
`pare/arcticbase.py` and argued it is prevented by content always being
strings; synthesis did not verify that, and it does not affect R13's verdict
for the subscript paths, which are what T5 depended on. Flagged as the residual
unknown on "never raises".
