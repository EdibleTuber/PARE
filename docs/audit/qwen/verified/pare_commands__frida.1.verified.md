# Verified: pare_commands__frida p2(1)+p5(15)+rec(1) (task 1/1)

(p1/p3/p4 for this file are `{"none": true}` (15 bytes each) — zero leads,
 verified pre-dispatch. Synthesis-persisted after re-adjudication: the
 subagent's write tool was DENIED — 25th denied write — and it returned the
 full report in its RETURN. 17 leads = 16 kept (p2(1)+p5(15)) + 1 RECOVERED
 pre-dispatch from the p5 rejects via docs/audit/qwen/reflow.py
 (p5-rec:37, the reflowed `call` docstring sentence).
 THE SUBAGENT'S ONE CONFIRMED FINDING WAS FLIPPED TO RULED OUT — the THIRD
 synthesis-side flip of this audit (after pare/tui/app.py:684 and
 daemon_lifecycle p5:65). See "Flipped" below; the mechanism matters more than
 the ruling, because it is a NEW artifact class.
 established_context.md wc -l 3695 confirmed in the RETURN as the brief
 required. Pre-dispatch mechanical checks: quote check 16/16 kept leads, 0
 mismatches; p5 evidence 7/7 of the 7 cited; the p5 rejects file (144 not_json
 line-fragments) reassembles to the 15 kept leads + the 1 recovered lead and
 nothing else. Citation base 050751e→1e4bb0c, tree code-identical.
 All 8 cannot_tell claims were resolved cross-file this dispatch, 8 of 8 —
 the highest cross-file resolution rate of any dispatch so far — and
 synthesis re-verified every one of the agent_core cites rather than
 inheriting them.)

## Flipped (subagent CONFIRMED → ruled out)

The subagent filed `F1 [W][Low] Docstring misstates where unavailability
enforcement occurs` against `_frida.py:23`, arguing that "enforcement stays in
RiskAwareToolPool.call_tool" is false because the unavailability check actually
happens locally at `_frida.py:45-47` and the pool never checks `unavailable()`.
Flipped, on three grounds:

1. THE CLAIM UNDER TEST IS THE INVENTORY'S PARAPHRASE, NOT THE DOCSTRING. The
   lead's `quote` is `Advisory only — enforcement stays in
   RiskAwareToolPool.call_tool. Its value`; the lead's `claim` field reads
   "Enforcement **of the unavailability status** stays in
   RiskAwareToolPool.call_tool." The p5 pass inserted a narrowing qualifier the
   docstring does not contain, and the subagent adjudicated the paraphrase. The
   docstring asserts where enforcement lives, not that the pool re-checks
   availability.
2. THE SENTENCE IS INHERITED VERBATIM FROM THE HELPER IT WRAPS.
   `unavailable()` (:20-32) is a thin wrapper over
   `mgr.unavailable_reason(worker)` (:32), and agent_core's own
   `WorkerManager.unavailable_reason` docstring opens: "Advisory only —
   enforcement stays at RiskAwareToolPool.call_tool."
   (.venv/.../agent_core/workers/manager.py). PARE did not invent the claim; it
   carried the upstream contract line onto its wrapper, where it remains true.
3. IT IS TRUE ON THE PLAIN READING, VERIFIED END TO END. `unavailable()`
   enforces nothing — it returns a string or None, and `call` uses it only to
   short-circuit before the prompt (:45-47), exactly as the next docstring
   sentence says ("Its value here is avoiding a pointless approval prompt").
   The pool is what actually enforces: the gate at `risk_pool.py:504`
   (`self._gate.evaluate`), the operator approval at `:511-521`, and the hard
   failure for a worker with no spec at
   `client_pool._ensure_connected` → `raise KeyError(f"no worker named
   {worker!r} in this pool")`. Remove `unavailable()` and the call is still
   gated and still fails — the definition of advisory.

No W finding. The docstring is accurate.

## Ruled out

p2:53 — `except (json.JSONDecodeError, ValueError)` converts a non-JSON envelope into the error-shaped dict (:54); a caller distinguishes it from success by the `error` key, so this is conversion, not a swallow. The tuple IS redundant (`json.JSONDecodeError` subclasses `ValueError`) and harmlessly so; it documents the expected case.
p5:4 — consistent, TRUE: `call` goes straight to `tool_pool.call_tool` (:48); no model is consulted on this path.
p5:5 — consistent, TRUE: every call is risk-gated and audited by the pool — gate at risk_pool.py:504, audit emission in `_execute_and_audit` (the `self._emit(...)` calls around the dispatch).
p5:6 — cannot_tell RESOLVED, TRUE: identical treatment to an agent-initiated call, because there is one entry point — `RiskAwareToolPool.call_tool(worker, tool, arguments, ctx=..., capture=...)` (risk_pool.py:454) — and it branches on tier and `produces`, never on who called it.
p5:16 — consistent, TRUE: `result_text` concatenates the text blocks (:17).
p5:21 — consistent, TRUE: `unavailable` returns an operator-facing reason or None; the strings come from `unavailable_reason` (manager.py) and name the remedy ("Ask the operator to run /worker load <name>").
p5:23 — cannot_tell RESOLVED, TRUE as written — see Flipped above.
p5:25 — cannot_tell RESOLVED, TRUE: `resolve_declared_tier` returns `("high", "unknown_worker")` when `spec is None` (agent_core/workers/risk.py:63-64). Note the neighbouring comment at risk_pool.py:456-462 — an unadvertised TOOL resolves to the worker's risk_default FLOOR, not to high — so the "high" here is specifically the unknown-WORKER path, which is what the docstring says.
p5:26 — cannot_tell RESOLVED, TRUE ON BOTH HALVES (the subagent verified only the first): the operator IS prompted, because the unknown worker resolves to "high" (risk.py:63-64) and `effective in ("high","critical")` takes the approval branch (risk_pool.py:511); and the approved call THEN FAILS WITH KeyError, raised by `client_pool._ensure_connected`: `if worker not in self._specs: raise KeyError(f"no worker named {worker!r} in this pool")`. The docstring is accurate down to the exception type. (`_execute_and_audit` catches it with `except Exception` and audits the outcome, so the operator sees a failed, audited call rather than a traceback — which is not a contradiction of "fails with KeyError".)
p5:28 — consistent, TRUE: `getattr(ctx.agent, "worker_manager", None)` (:31) and the `is not None` guard (:32) — exactly the test-fake case the docstring names.
p5:38 — consistent, TRUE: error-shaped dict on the `isError` path (:49-50) and on the non-JSON path (:51-54).
p5:39 — cannot_tell RESOLVED, TRUE: all three failure exits return `{"error": True, "summary": ...}` (:47, :50, :54), so a caller renders failures uniformly on one key.
p5:41 — cannot_tell RESOLVED, TRUE: the capture layer stores unconditionally — `await store.write(CaptureRecord(...))` runs before any substitution decision (agent_core/capture/layer.py:62-66) — and the pool routes every executed result through it (risk_pool.py:536-541), so `capture=False` does not disable storage.
p5:42 — cannot_tell RESOLVED, TRUE: risk-tier auditing runs in `_execute_and_audit`, which both dispatches and emits the audit row, before the capture call at risk_pool.py:536-541.
p5:43 (a) — cannot_tell/consistent RESOLVED, TRUE: `capture=False` reaches the layer as `substitute=capture` (risk_pool.py:539), and `if not substitute or body_bytes <= self._budget: return result  # stored, but the caller sees the real payload` (layer.py:69-70) — no stub is ever substituted. (Errors are additionally never stubbed, layer.py:67-68.)
p5:43 (b) — consistent, TRUE: the operator sees the actual response — `call` parses the real payload with `json.loads(result_text(result))` (:52) and returns it.
p5-rec:37 — consistent, TRUE: the reflowed `call` docstring sentence ("Returns the parsed dict, or an error-shaped dict ({"error": True, "summary": ...}) on a transport error or non-JSON result") matches :47/:50/:52/:54. (Recovered lead; the quote wraps across :36-39, which is why the single-line gate rejected the citation.)

## Notes

- NEW ARTIFACT CLASS — p5 PARAPHRASE DRIFT. The p5 `claim` field is a
  restatement of the quote, and it can be NARROWER or more specific than the
  quote it paraphrases. p5:23 is the instance: quote "enforcement stays in
  RiskAwareToolPool.call_tool", claim "enforcement **of the unavailability
  status** stays in...". A reviewer adjudicating the `claim` rather than the
  `quote` can manufacture a W finding out of the paraphrase. Adjudicate the
  QUOTE; treat `claim` as the pass's reading of it. This is the first recorded
  case and it produced the audit's third synthesis-side flip.
- RETURN COUNTING ISSUE (new sub-class, 23rd recorded): the RETURN's
  "p5 verdicts seen: consistent=15 contradicted=1 cannot_tell=0" is not the
  inventory's tally — it is the subagent's OWN post-adjudication
  reclassification. The RAW tally over the kept jsonl is consistent=7,
  contradicted=0, cannot_tell=8 (cannot_tell at :4/:6/:23/:25/:26/:39/:41/:42).
  The field is meant to report what the pass emitted, so that a later reader
  can tell the pass's verdicts from the reviewer's. Both numbers are recorded
  here.
- Cross-file resolution: 8 of 8 cannot_tell claims resolved, the best rate so
  far. Synthesis re-verified every agent_core cite the subagent used
  (risk.py:63-64, risk_pool.py:454/:504/:511/:536-541, manager.py
  unavailable_reason, capture/layer.py:62-70, client_pool._ensure_connected)
  rather than inheriting them; all check out, and two were extended (p5:26's
  KeyError half, and layer.py:67-68 for the error case).
- p2 part-A count: 1 lead, no mislabel.
