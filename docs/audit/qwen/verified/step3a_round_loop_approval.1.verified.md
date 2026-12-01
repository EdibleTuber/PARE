# Verified: step 3a — the round loop × the approval flow

- Repo: PARE, `main`, HEAD `2b9c125`. Installed `agent_core` 1.13.0.
  `pare-hardware-mcp` at `34dcda3`.
- Reviewer: `reviewer-egpu`, 382-line RETURN, exit 0, **645 seconds**.
- Read-receipt: `INDEX.md wc -l = 117` — **correct**.
- Reviewer outcome: four items, **none of which is a finding** — F1, F3 and F4 are
  confirmations whose own bodies state the code is correct, and F2 is a
  test-coverage gap. Its own summary says "the ordering surface is clean."
- Synthesis outcome: **the clean result is CONFIRMED on the question asked**, and
  **O1 [Medium]** is filed for a consumer the question did not cover.

## What the dispatch confirmed, and what it could not see

The brief's Q2 asked the reviewer to trace the arguments object to **three**
destinations: the operator prompt, the audit row, and the worker call. It did that
correctly and completely:

- prompt and audit row both receive `snapshot`, a `copy.deepcopy` taken at
  `risk_pool.py:456` and **re-taken at `:501`** after the artifact injection, so the
  operator sees the injected values;
- the worker receives `arguments`, the caller's own dict, at `:622`;
- all three therefore hold the same *values*, and the re-snapshot at `:501` is what
  makes that true.

That is right, and it is the reassuring answer. **The defect is in a fourth consumer
the brief never named** — PARE's own `RepeatGuard`, which keys on `tc.arguments`
both before the dispatch (`agent.py:757`) and after it (`:782`), while
`risk_pool.py:499-500` mutates that dict in between. Filed as **O1 [Medium]**,
measured with a control: eight identical `console_capture`-shaped calls never
trip `should_run`, where the same loop without the injection blocks at call 4.

**The brief caused the blind spot, not the reviewer.** Enumerating three
destinations told it there were three. A census question — "name every consumer of
this object, including outside this package" — was available and would have reached
the guard. Recorded as `rules/26`; it is also the clearest offloading lever found so
far, since this is work the reviewer could have done and synthesis did instead.

## Confirmed by re-reading, not inherited

- **`call_tool` really is the single chokepoint.** `tool_factory.py:70` is the only
  hop from a synthesized tool into the pool, and it passes `args` through with no
  copy. `manager.py:152-165` *raises TypeError* if the pool lacks `emit_lifecycle`,
  with a comment naming the mis-wire it exists to stop: a bare `MCPClientPool`
  produced "a fully working worker fleet with NO risk gate, NO approval and NO
  audit, whose only symptom was one logger.warning per load." A hard refusal, not a
  warning. Reviewer's claim 2 — correct.
- **The post-wait generation re-check is deliberate and well-reasoned.**
  `risk_pool.py:605-620` re-checks the generation inside `_execute_and_audit`, and
  its comment states why the earlier check at `:597` is not enough: it "holds only
  because the path from there to `self._inner.call_tool` happens to contain no await
  that yields. Insert one anywhere on that path … and a reload landing in the new
  window dispatches an operator-approved high/critical call against a DIFFERENT
  subprocess." It then says it re-checks "rather than documenting it." The two checks
  are complementary. The reviewer's F3 says the same and is correct — it is a
  confirmation, not a finding.
- **Tool calls are strictly sequential within a round.** `agent.py:703` iterates and
  `:759` awaits each to completion, so tc1's approval must resolve before tc2 begins.
  No interleaving between calls in one round — which also bounds O1: the mutation
  cannot race a concurrent call from the same handler.
- **Values are captured before the approval wait and not re-read after it**, except
  the two that must be fresh: the operator's `decision` (`:582`) and
  `self.generation(worker)` (`:597`, `:605`). Correct by design.

## The test-coverage gap (reviewer's F2), and why it is O1's enabler

No test compares what the operator approved against what the worker received, and
**the artifact injection at `:499-500` is exercised by no test at all** — the
`project_slug`/`expected_drive_id` matches in `tests/` are config and slug-resolution
tests, not dispatch tests. That absence is why O1 could land and sit. It is folded
into O1's fix shape rather than filed separately: the test O1 needs (an artifact tool
driven past `call_ceiling`, asserting `should_run` goes False) is the same test that
closes this gap.

## A correction to O1's own first filing

O1 was filed minutes earlier as "LATENT — no live exposure," on the strength of
`grep -n artifact_host workers.yaml` returning only a comment. That grep was accurate
about the YAML and **wrong about the object the gate reads**: measured,
`WorkerRegistry.load("workers.yaml").get("hardware").artifact_host` is
`'100.97.133.126'`, defaulted from the endpoint, and
`tests/test_workers_yaml_hardware_artifact_fields.py:82-91` pins that defaulting as
deliberate. The row now says live, severity Medium, with the correction written into
it. The error is "verify state, not just code" in miniature — a runtime precondition
asserted from a config file. The test file that disproved it was two greps away.

## Note on the dispatch

645 seconds, the longest so far, and the Q1 walk is accurate step by step across
three packages. Its weakest section is Q5 (what can run during each await), which it
largely answered by naming plausible tasks rather than by finding them — it says so
in the "cannot be settled from these files" list, which is the honest form. Q4's
claim that a tc1 handback settles tc2's id and ends the turn is worth a dedicated
walk in 3b/3d rather than being taken from here.
