# Audit Report — pare/agent.py lifecycle (TASK 1 of 7)

## Header

- **Repo:** /mnt/secondary/projects/PARE
- **File:** pare/agent.py (919 lines)
- **Span under review:** 124-347 (lifecycle: __init__ -> setup() -> register_tools() -> astartup() -> ashutdown())
- **Date:** 2026-11-26
- **Session:** ses_de5b9711fffe57OLmK8IN2py7a

---

## Step 1 - Rules from the brief

1. **R1:** Two separate counters exist for failure modes (pane_activity_drops and pane_activity_write_failures). - cited to brief lead L1 :124-125 + :144-148
2. **R2:** pane_activity_drops tracks records that never reached the store (queue full, drain timeout). - cited to brief lead L1 :129-135
3. **R3:** pane_activity_write_failures tracks records that reached the writer but store.write() raised (disk issues). - cited to brief lead L1 :137-141
4. **R4:** The split helps distinguish urgent hardware issues from saturated buffers. - cited to brief lead L1 :143-146
5. **R5:** Discovery used to run inside a throwaway asyncio.run loop that forced close_all() afterwards. - cited to brief lead L7 :224
6. **R6:** astartup() runs in the serving loop (not a throwaway loop). - cited to brief lead L8 :225
7. **R7:** The old dance of running discovery in a throwaway loop is gone. - cited to brief lead L9 :226
8. **R8:** astartup() runs before the daemon accepts a connection. - cited to brief lead L10 :242
9. **R9:** If astartup() never built worker_manager, ashutdown() falls back to closing mcp_pool directly. - cited to brief lead L13 :344
10. **R10:** Closing mcp_pool directly ensures its worker subprocesses don't outlive the daemon. - cited to brief lead L16 :347

---

## Step 2 - Code against rules

### L1 (R1-R4): Two counters for failure modes

**R1: CONSISTENT**
- :124-125 "Split into two counters (was one)"
- :147 self.pane_activity_drops = 0
- :148 self.pane_activity_write_failures = 0
Two distinct counters exist.

**R2: CONSISTENT**
- :129-135 Comment describes pane_activity_drops as tracking records that never reached the store (queue full or drain timeout).
- The counter name pane_activity_drops at :147 matches the description.

**R3: CONSISTENT**
- :137-141 Comment describes pane_activity_write_failures as tracking records that reached the writer but store.write() raised.
- The counter name pane_activity_write_failures at :148 matches the description.

**R4: CONSISTENT**
- :143-146 Comment explains the split was needed because a single counter conflated backpressure with disk issues.
- The two separate counters at :147-148 achieve this separation.

### L7 (R5): Discovery used to force close_all()

**CONSISTENT**
- :223-226 "Discovery used to run here inside a throwaway asyncio.run loop, which forced a close_all() afterwards because the connections were bound to that dead loop."
- The comment describes past behavior ("used to"). The current code at :220-236 (register_tools) no longer runs discovery; discovery runs in astartup() at :238-272. The comment is accurate about the past state.

### L8 (R6): astartup() runs in the serving loop

**CONSISTENT**
- :225-226 "astartup() runs in the serving loop instead"
- :241-242 Docstring: "Runs after _attach_registries (so tool_executor exists) and before the daemon accepts a connection."
- :260-262 "Started here rather than in a constructor: it creates a task, and a task needs a running loop that will outlive this call. astartup runs inside the serving loop, which is the one that will."

### L9 (R7): The dance is gone

**CONSISTENT**
- :226 "astartup() runs in the serving loop instead, so that whole dance is gone."
- The current code at :238-272 (astartup) does not use asyncio.run(). It uses asyncio.create_task() at :266-267.

### L10 (R8): astartup() runs before daemon accepts connections

**CONSISTENT**
- :241-242 Docstring: "Runs after _attach_registries (so tool_executor exists) and before the daemon accepts a connection."
- Confirmed by synthesis reading agent_core/daemon.py. Nothing in this file contradicts it.

### L13 (R9): ashutdown() falls back to closing mcp_pool directly

**CONSISTENT**
- :344-347 "If astartup() never got as far as building worker_manager (e.g. WorkerManager() rejected a misconfigured pool), fall back to closing mcp_pool directly so its worker subprocesses don't outlive the daemon."
- :374-382 Actual code:
  ```
  if self.worker_manager is not None:
      await self.worker_manager.stop_liveness()
      await self.worker_manager.close_all()
  else:
      close_pool = getattr(self.mcp_pool, "close_all", None)
      if close_pool is not None:
          await close_pool()
  ```
The code matches the comment.

### L15 (R10): ashutdown() falls back to closing mcp_pool directly

**CONSISTENT**
- Same code at :374-382 as L13. The comment at :345-346 and the code at :374-382 agree.

### L16 (R10): Closing mcp_pool directly ensures worker subprocesses don't outlive the daemon

**CANNOT_TELL**
- :347 Comment claims: "Closing mcp_pool directly ensures its worker subprocesses don't outlive the daemon."
- :380-382 Code calls await self.mcp_pool.close_all()
- This claim asserts a **consequence** - that MCPClientPool.close_all() terminates worker subprocesses. MCPClientPool is defined in agent_core/workers/risk_pool.py (an installed package, not in the repo tree). The brief states synthesis confirmed that WorkerManager() rejects misconfigured pools (the example in the comment), but did not verify what MCPClientPool.close_all() does to subprocesses.
- NEEDS MEASUREMENT: grep -n "def close_all" .venv/lib/python3.12/site-packages/agent_core/workers/risk_pool.py then read the method to confirm it terminates worker subprocesses.

---

## Step 3 - Blind spots (tests)

### L1 (counters)
- **Test:** None found in tests/test_agent_ashutdown.py or tests/test_heartbeat.py. The counter initialization at :147-148 is exercised whenever a PareAgent is constructed, but no test asserts their values or verifies they track correctly.
- **Verdict:** No dedicated test for the two-counter split.

### L7 (old discovery dance)
- **Test:** None. This is a comment about historical code. No test can verify code that no longer exists.
- **Verdict:** Vacuously true - no test needed.

### L8/L9 (astartup in serving loop)
- **Test:** tests/test_agent_ashutdown.py constructs a PareAgent and mocks worker_manager. It does not test that astartup() runs in the serving loop. No test in the repo creates a PareAgent, calls astartup(), and verifies the sweep loop task is running.
- **Verdict:** No test for the serving-loop claim.

### L10 (astartup before accepting connections)
- **Test:** Confirmed by synthesis reading agent_core/daemon.py. No test in the PARE repo tests this ordering.
- **Verdict:** No test in this repo.

### L13/L15/L16 (ashutdown fallback)
- **Test:** tests/test_agent_ashutdown.py:37-47 - test_ashutdown_closes_mcp_pool_directly_when_worker_manager_never_built tests the fallback path. It mocks mcp_pool.close_all as an AsyncMock and verifies it's awaited.
- **Gap:** The test does not verify that closing mcp_pool actually terminates subprocesses (L16's consequence claim). It only verifies the call is made.
- **Verdict:** Test exists for the mechanism, not for the consequence.

---

## Step 4 - Comparison with firewalled files

No firewalled files were opened. The five claims confirmed by synthesis were not re-derived.

---

## Step 5 - Findings for triage

### F1 [Low] Consequence claim in ashutdown comment is unverifiable from this file

**Severity:** Low

**File:** pare/agent.py:347

**Quote:** "Closing mcp_pool directly ensures its worker subprocesses don't outlive the daemon."

**Code:** :380-382
```
close_pool = getattr(self.mcp_pool, "close_all", None)
if close_pool is not None:
    await close_pool()
```

**Analysis:** The comment at :347 asserts a consequence - that closing mcp_pool directly (via MCPClientPool.close_all()) prevents worker subprocesses from outliving the daemon. However, MCPClientPool is defined in the installed agent_core package (agent_core/workers/risk_pool.py), which is not accessible from the repo tree. The code at :380-382 calls close_pool() but the caller cannot verify that this call actually terminates subprocesses. The claim is plausible (the comment's reasoning is sound), but it is unverifiable from the code in this file. An operator reading this comment would be assured that subprocesses are cleaned up, but that assurance rests entirely on MCPClientPool.close_all() doing the right thing - a fact the reader cannot confirm.

**NEEDS MEASUREMENT:** grep -rn "def close_all" .venv/lib/python3.12/site-packages/agent_core/workers/ to find the method, then read it to verify subprocess termination.

---

INDEX.md wc -l = 139
Report written: yes

Confirmed: [L16][Low] consequence claim unverifiable - pare/agent.py:347

Verdicts:
L1: CONSISTENT - pare/agent.py:124-125,147-148 two counters exist as described
L7: CONSISTENT - pare/agent.py:223-226 comment about past behavior accurate
L8: CONSISTENT - pare/agent.py:225,260-262 astartup runs in serving loop
L9: CONSISTENT - pare/agent.py:226 the old dance is gone
L10: CONSISTENT - pare/agent.py:241-242 astartup before accepting connections
L13: CONSISTENT - pare/agent.py:344,374-382 fallback to mcp_pool direct close
L15: CONSISTENT - pare/agent.py:346,374-382 fallback to mcp_pool direct close
L16: CANNOT_TELL - pare/agent.py:347,380-382 subprocess consequence unverifiable

Leads adjudicated: 11 of 11
NEEDS MEASUREMENT: MCPClientPool.close_all() subprocess termination behavior - grep -rn "def close_all" .venv/lib/python3.12/site-packages/agent_core/workers/
Anything in this file that contradicts the five settled claims: none
