# ADVERSARIAL REVIEW: PARE's RepeatGuard, just restructured

Repo: /mnt/secondary/projects/PARE. Read the real files.

## The defect that was fixed

`RepeatGuard` (pare/repeat_guard.py) detects no-progress tool-call loops in
one turn. It keys every entry on `_signature(name, arguments)`, which
includes the WHOLE argument dict.

`pare/agent.py` `handle_chat` calls the guard several times around ONE tool
dispatch. In between, for a tool whose `produces` is `artifact`,
`agent_core/workers/risk_pool.py:499-500` writes into the caller's own
argument dict, in place, with no copy:

    arguments[RESERVED_SLUG_ARG] = slug
    arguments[RESERVED_DRIVE_ID_ARG] = spec.artifact_drive_id

So the pre-dispatch key and the post-dispatch key differed. `should_run`
missed on the first, `record` wrote the second, the first was never stored,
and both hard-block triggers (`hard_after`, `call_ceiling`) could never
fire for any artifact tool. Measured: 50 backend calls (the round cap) for
one identical call.

## THE INVARIANT NOW

For one tool dispatch, every guard operation uses ONE key, taken before the
dispatch runs. `RepeatGuard.dispatch(name, arguments)` returns a `_Dispatch`
holding that key; its methods never recompute it.

## YOUR JOB

Find an input or a sequence that makes the guard FAIL TO BLOCK a genuinely
repeating call, or BLOCK a call that is not a repeat. Either direction is a
finding. Give the concrete sequence.

Think about, and check in the source:

1. `_signature` uses `json.dumps(arguments, sort_keys=True, default=str)`
   with a fallback to `repr`. Can two DIFFERENT calls collide on one
   signature? `default=str` is the interesting part -- what do two distinct
   unserialisable objects stringify to? What about a dict whose keys sort
   equal but differ, or values whose `str()` is identical?
2. Can `json.dumps` with `sort_keys=True` RAISE for an input the fallback
   does not catch? It catches `(TypeError, ValueError)` only.
3. `_Dispatch` holds a reference to the guard and a key. The guard is
   per-turn (`pare/agent.py` constructs one per `handle_chat`). Is there any
   path where a handle outlives its turn, or where two turns share a guard?
4. `record` mutates `_Entry` in place. Is there a sequence of
   `should_run`/`record`/`blocked`/`tripped`/`entry` on ONE handle, or on
   two handles for the same signature, that corrupts the counts -- e.g.
   `record` called twice without `should_run`, or `blocked` before anything
   was recorded?
5. The `else:` branch in agent.py (the short-circuit path) calls
   `tripped()`, `entry()` and `blocked()`. Can `tripped()` return True when
   `entry()` returns None, and if so what does the handback question get?
6. POLL_TOOLS is exempted from the handback but NOT from the guard. Is that
   consistent after this change?
7. Does anything still call the single-shot `guard.should_run(name, args)`
   form inside `pare/`? If so, is that call site safe?

## Rules

- Cite path:line you actually read; name concrete inputs or sequences.
- No verdict labels; I re-adjudicate every claim against the repo myself.
- Do NOT report missing tests UNLESS you also name the concrete input that
  breaks the code. A coverage claim alone is not a finding here.
- If you cannot break it, list what you tried and why each failed.
- Do not ask for, read or reference any credential, token or env file.

## The diff

```diff
commit 7e3493161fb3d666e86989530ad096bf90712b2b
Author: Shane Kell <5720177+EdibleTuber@users.noreply.github.com>
Date:   Fri Nov 27 16:53:46 2026 +0000

    fix(O1): the repeat guard's hard-block triggers were unreachable for every
    artifact-producing tool
    
    RepeatGuard keys on _signature(name, arguments), which includes the whole
    argument dict. handle_chat called the guard twice around one dispatch with
    the same object, and in between risk_pool.py:499-500 writes project_slug and
    expected_drive_id into that very dict — the caller's own object, no copy —
    for any tool whose `produces` is `artifact`. should_run missed on the
    pre-injection key; record stored under the post-injection one; the
    pre-injection key was never written. So every later identical call missed
    again and BOTH triggers, hard_after and call_ceiling, could never fire. The
    soft no-progress note kept working, because record is self-consistent on the
    post-injection key — which is what made the guard look alive.
    
    Measured at the production layer: 50 backend calls (the round cap) for one
    identical call, pre-fix. Post-fix, 3.
    
    Fixed via a HANDLE, not a passed-around sig. RepeatGuard.dispatch() returns
    a _Dispatch whose five methods all read one signature taken at
    construction, and none of them can recompute it — so no future in-place
    mutation downstream can reopen this and no caller has to remember to copy.
    That is what O1's row meant by "reordering alone would not hold". The
    single-shot forms are kept and now delegate to the handle, so there is
    exactly one keying path.
    
    A FIRST VERSION OF THE TEST WAS VACUOUS AND PASSED PRE-FIX. It drove
    inference.complete with return_value, so every round got the same ToolCall
    object; the injected keys stayed in the dict and from round 2 both guard
    calls agreed on the post-injection signature by accident. The real path
    parses a fresh dict per round. Corrected to a side_effect building a fresh
    ToolCall each round.
    
    Four tests. Two controls: two genuinely different durations must all reach
    the backend (so the fix cannot be "ignore the arguments"), and the existing
    test_repeat_guard_short_circuits_a_spinning_tool_call is the same scenario
    without the injection. One test pins the LIMIT of the fix — the single-shot
    form still cannot survive mutation — so that anyone routing a mutating
    caller through it meets a test describing what they just did.
    
    Suite: 3 failed, 696 passed, 7 skipped. Two are the pre-existing
    pare_frida_mcp ModuleNotFoundError; the third is Q10, the already-filed
    load-sensitive timing flake, verified 3/3 passing in isolation and whose own
    row names this exact condition (a box concurrently running llama-servers and
    a reviewer dispatch).
    
    Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
    Claude-Session: https://claude.ai/code/session_01KFXxAbBmgVBgZLa8o1JKwt

diff --git a/pare/agent.py b/pare/agent.py
index a192729..62e0eab 100644
--- a/pare/agent.py
+++ b/pare/agent.py
@@ -755,7 +755,22 @@ class PareAgent(Agent):
                                         yield message
                                     return
                         yield ToolProgressMessage(tool=tc.name, arguments=tc.arguments)
-                        if guard.should_run(tc.name, tc.arguments):
+                        # ONE handle for this dispatch, keyed on the
+                        # arguments as they are NOW. `tool_executor.run`
+                        # below mutates this very dict for an
+                        # artifact-producing tool -- risk_pool.py:499-500
+                        # writes `project_slug` and `expected_drive_id` into
+                        # the caller's object with no copy -- so re-deriving
+                        # the key per guard call derived a DIFFERENT key
+                        # after the await than before it. `should_run`
+                        # missed on the pre-injection key, `record` stored
+                        # under the post-injection one, the pre-injection
+                        # key was never written, and both hard-block
+                        # triggers were therefore unreachable for every
+                        # artifact tool. The soft note still fired, which is
+                        # what made it look alive.
+                        dispatch = guard.dispatch(tc.name, tc.arguments)
+                        if dispatch.should_run():
                             try:
                                 result = await self.tool_executor.run(
                                     tc.name, tc.arguments, ctx)
@@ -780,7 +795,7 @@ class PareAgent(Agent):
                             # one line they need to tell a dead host from a
                             # quiet one.
                             raw_result = result
-                            result = guard.record(tc.name, tc.arguments, result)
+                            result = dispatch.record(result)
                             if tc.name in POLL_TOOLS:
                                 if is_worker_failure(raw_result):
                                     poll_failures[tc.name] = poll_failures.get(tc.name, 0) + 1
@@ -807,15 +822,15 @@ class PareAgent(Agent):
                         else:
                             # Identical call already returned the same result too many
                             # times this turn — short-circuit instead of re-running.
-                            if tc.name not in POLL_TOOLS and guard.tripped(tc.name, tc.arguments):
+                            if tc.name not in POLL_TOOLS and dispatch.tripped():
                                 pat = str((tc.arguments or {}).get("pattern", ""))
-                                total, last_result = guard.entry(tc.name, tc.arguments) or (0, "")
+                                total, last_result = dispatch.entry() or (0, "")
                                 q = spin_question(tc.name, tc.arguments, total, last_result,
                                                   name_searches.get(pat, set()))
                                 for message in _settle_and_handback(q, done_ids):
                                     yield message
                                 return
-                            result = guard.blocked(tc.name, tc.arguments)
+                            result = dispatch.blocked()
                         conv.add_tool_result(tc.id, result)
                         done_ids.add(tc.id)
                         # RiskAwareToolPool._execute_and_audit lands a
diff --git a/pare/repeat_guard.py b/pare/repeat_guard.py
index db5283b..e07b223 100644
--- a/pare/repeat_guard.py
+++ b/pare/repeat_guard.py
@@ -39,6 +39,94 @@ def _signature(name: str, arguments: object) -> str:
     return f"{name}\x00{args}"
 
 
+class _Dispatch:
+    """One tool dispatch's guard operations, all keyed on a signature taken
+    ONCE, when this object is made.
+
+    WHY THIS EXISTS. The signature includes the whole argument dict, and a
+    caller holds the guard across an `await` that can MUTATE that dict:
+    `agent_core/workers/risk_pool.py:499-500` writes `project_slug` and
+    `expected_drive_id` into the caller's own dict, with no copy, for any
+    tool whose `produces` is `artifact`. So a guard that re-derived the key
+    per method call derived a DIFFERENT key before and after the dispatch:
+    `should_run` missed on the pre-injection key, `record` stored under the
+    post-injection one, and the pre-injection key was never written. Both
+    hard-block triggers became unreachable for every artifact-producing
+    tool, while the soft note kept working -- so the guard looked alive.
+
+    Taking the key once is what makes that impossible, rather than merely
+    not-currently-happening: there is no method here that recomputes it, so
+    no future in-place mutation anywhere downstream can reopen the gap, and
+    no caller has to remember to copy. Reordering the two calls would have
+    fixed today's symptom and left the shape intact.
+    """
+
+    __slots__ = ("_guard", "_name", "_sig")
+
+    def __init__(self, guard: "RepeatGuard", name: str, sig: str) -> None:
+        self._guard = guard
+        self._name = name
+        self._sig = sig
+
+    def should_run(self) -> bool:
+        """False once either hard-block trigger has fired for this call."""
+        entry = self._guard._seen.get(self._sig)
+        if entry is None:
+            return True
+        return (entry.count < self._guard.hard_after
+                and entry.total < self._guard.call_ceiling)
+
+    def record(self, result: str) -> str:
+        """Record a real tool result and return it -- appending a
+        no-progress note once the identical (call, result) pair recurs past
+        soft_after."""
+        guard = self._guard
+        entry = guard._seen.get(self._sig)
+        if entry is None:
+            guard._seen[self._sig] = _Entry(result=result, count=1, total=1)
+            return result
+        entry.total += 1
+        if result != entry.result:
+            # Progress: the call returned something new -- reset the streak
+            # but keep counting total invocations (the call-count trigger
+            # still bites).
+            entry.result = result
+            entry.count = 1
+            return result
+        entry.count += 1
+        if entry.count > guard.soft_after and isinstance(result, str):
+            return result + guard._note(
+                self._name, entry.count, entry.total, blocked=False)
+        return result
+
+    def blocked(self) -> str:
+        """Synthetic result returned in place of a short-circuited call (one
+        for which should_run() returned False)."""
+        guard = self._guard
+        entry = guard._seen.get(self._sig)
+        count = entry.count if entry is not None else guard.hard_after
+        total = entry.total if entry is not None else guard.call_ceiling
+        return guard._note(self._name, count, total, blocked=True)
+
+    def tripped(self) -> bool:
+        """True the first time this signature is hard-blocked and has not
+        yet handed back this turn. Used to escalate a confirmed spin to the
+        operator exactly once (not on every subsequent blocked call)."""
+        if self.should_run():
+            return False
+        if self._sig in self._guard._handed_back:
+            return False
+        self._guard._handed_back.add(self._sig)
+        return True
+
+    def entry(self) -> tuple[int, str] | None:
+        """Read-only accessor for the operator-handback question builder:
+        (total invocations, last-seen result) for this call this turn, or
+        None if it was never recorded."""
+        e = self._guard._seen.get(self._sig)
+        return None if e is None else (e.total, e.result)
+
+
 @dataclass
 class _Entry:
     result: str
@@ -67,60 +155,46 @@ class RepeatGuard:
         self._seen: dict[str, _Entry] = {}
         self._handed_back: set[str] = set()
 
+    def dispatch(self, name: str, arguments: object) -> _Dispatch:
+        """A handle for ONE tool dispatch, keyed on the arguments as they are
+        RIGHT NOW. Callers that hold the guard across the tool `await` must
+        use this and reuse the handle, because the dispatch can mutate the
+        argument dict in place -- see `_Dispatch` for the mechanism and the
+        consequence.
+        """
+        return _Dispatch(self, name, _signature(name, arguments))
+
+    # --- single-shot forms -------------------------------------------------
+    # Each takes the key at the moment it is called, so they are correct ONLY
+    # when the argument dict cannot have changed since the related calls.
+    # Anything spanning a tool dispatch must use `dispatch()` instead. They
+    # delegate rather than duplicate, so there is exactly one keying path.
+
     def should_run(self, name: str, arguments: object) -> bool:
         """False once either hard-block trigger has fired for this exact call."""
-        entry = self._seen.get(_signature(name, arguments))
-        if entry is None:
-            return True
-        return entry.count < self.hard_after and entry.total < self.call_ceiling
+        return self.dispatch(name, arguments).should_run()
 
     def record(self, name: str, arguments: object, result: str) -> str:
         """Record a real tool result and return it — appending a no-progress
         note once the identical (call, result) pair recurs past soft_after."""
-        sig = _signature(name, arguments)
-        entry = self._seen.get(sig)
-        if entry is None:
-            self._seen[sig] = _Entry(result=result, count=1, total=1)
-            return result
-        entry.total += 1
-        if result != entry.result:
-            # Progress: the call returned something new — reset the streak but
-            # keep counting total invocations (the call-count trigger still bites).
-            entry.result = result
-            entry.count = 1
-            return result
-        entry.count += 1
-        if entry.count > self.soft_after and isinstance(result, str):
-            return result + self._note(name, entry.count, entry.total, blocked=False)
-        return result
+        return self.dispatch(name, arguments).record(result)
 
     def blocked(self, name: str, arguments: object) -> str:
         """Synthetic result returned in place of a short-circuited call (one for
         which should_run() returned False)."""
-        entry = self._seen.get(_signature(name, arguments))
-        count = entry.count if entry is not None else self.hard_after
-        total = entry.total if entry is not None else self.call_ceiling
-        return self._note(name, count, total, blocked=True)
+        return self.dispatch(name, arguments).blocked()
 
     def tripped(self, name: str, arguments: object) -> bool:
         """True the first time this signature is hard-blocked and has not yet
-        handed back this turn. Used to escalate a confirmed spin to the operator
-        exactly once (not on every subsequent blocked call)."""
-        if self.should_run(name, arguments):
-            return False
-        sig = _signature(name, arguments)
-        if sig in self._handed_back:
-            return False
-        self._handed_back.add(sig)
-        return True
+        handed back this turn."""
+        return self.dispatch(name, arguments).tripped()
 
     def entry(self, name: str, arguments: object) -> tuple[int, str] | None:
         """Read-only accessor for the operator-handback question builder:
         (total invocations, last-seen result) for this call signature this
         turn, or None if it was never recorded. Callers outside this module
         should use this instead of reaching into `_seen`/`_Entry`."""
-        e = self._seen.get(_signature(name, arguments))
-        return None if e is None else (e.total, e.result)
+        return self.dispatch(name, arguments).entry()
 
     def _note(self, name: str, count: int, total: int, *, blocked: bool) -> str:
         if blocked:
```

## Also read

- `pare/repeat_guard.py` -- the whole file (it is short)
- `pare/agent.py`, the tool-dispatch loop around the `dispatch =` line
- `agent_core/workers/risk_pool.py` around :454, :499-501 -- confirm for
  yourself that the dict is the caller's and that the deepcopy at :456/:501
  protects something else
