"""RepeatGuard — detect no-progress tool-call loops within a single turn.

A model can get stuck re-issuing the *same* tool call and getting the *same*
result. In one observed OMTG-SQLite run, 41% of the turn's tool calls were
verbatim repeats returning identical (usually empty) results — one exact
`grep_smali` ran six times — burning the whole tool-call budget without
progress.

The guard keys on the actual pathology, not on a tool allowlist: a call whose
(name, arguments) AND result are unchanged from an earlier invocation this turn
carries no new information. It escalates — appending a nudge to the repeated
result — then, past a hard limit, short-circuits the call so the model stops
spending backend round-trips on it and is told to change approach.

Legitimate re-polls are NOT penalized. The dynamic flow deliberately re-runs
`read_hook_events` / `list_sessions` after the operator triggers an action;
those return a *different* result once data arrives, which resets the baseline.
Only a genuinely stuck repeat (same call → same result) is ever flagged.

Scope is one turn (one `handle_chat` call): construct a fresh guard per turn so
a re-poll on a *later* turn always starts clean.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

_SOFT_AFTER = 1     # identical (call, result) repeats tolerated before a nudge
_HARD_AFTER = 3     # identical (call, result) repeats after which the call is blocked
_CALL_CEILING = 5   # total identical *calls* per turn, regardless of result, before block


def _signature(name: str, arguments: object) -> str:
    """Stable key for a (tool, arguments) pair, independent of dict key order.

    The exception tuple matches the one `agent_core/capture/layer.py` uses
    around its own `json` call, and for the same reason: this must be TOTAL.
    A key function that raises takes the guard out entirely -- no entry is
    stored, so every later identical call misses and nothing is ever
    blocked. `RecursionError` is in the tuple because `json.dumps` raises it
    past about 10000 levels of nesting (measured: fine at 5000, raises at
    20000). It is NOT reachable through the wire path -- the model's
    arguments are produced by `json.loads`, which hits the same limit first,
    so there is no depth that both survives parsing and breaks this -- but a
    key function has no business being the thing that fails.

    `default=str` means two DISTINCT unserialisable objects whose `__str__`
    agrees collide on one key, which would block a genuinely different call.
    Measured real, and left alone deliberately: `repr` would embed object
    identity, so two equal-but-distinct argument objects would never match
    and the guard would stop blocking real repeats -- the worse failure of
    the two. Unreachable either way, because tool arguments arrive as parsed
    JSON and are therefore always plain primitives, never objects needing
    `default`.
    """
    try:
        args = json.dumps(arguments, sort_keys=True, default=str)
    except (TypeError, ValueError, RecursionError):
        try:
            # The fallback needs its OWN guard: `repr` recurses on a deeply
            # nested structure just as `json.dumps` does, so catching
            # RecursionError only around the dumps moved the raise here
            # rather than removing it. Measured -- the first version of this
            # fix failed its own totality test at this line.
            args = repr(arguments)
        except (TypeError, ValueError, RecursionError):
            # Deliberately a CONSTANT, so every unkeyable argument set for
            # one tool collides on one key. That direction is chosen: a
            # collision makes the guard block a call it need not have, which
            # is visible and recoverable because the model is told to change
            # approach, whereas a unique-per-call fallback would make the
            # guard silently stop blocking -- the exact failure O1 was.
            # Degrade toward over-blocking, never toward not counting.
            args = "<unkeyable>"
    return f"{name}\x00{args}"


class _Dispatch:
    """One tool dispatch's guard operations, all keyed on a signature taken
    ONCE, when this object is made.

    WHY THIS EXISTS. The signature includes the whole argument dict, and a
    caller holds the guard across an `await` that can MUTATE that dict:
    `agent_core/workers/risk_pool.py:499-500` writes `project_slug` and
    `expected_drive_id` into the caller's own dict, with no copy, for any
    tool whose `produces` is `artifact`. So a guard that re-derived the key
    per method call derived a DIFFERENT key before and after the dispatch:
    `should_run` missed on the pre-injection key, `record` stored under the
    post-injection one, and the pre-injection key was never written. Both
    hard-block triggers became unreachable for every artifact-producing
    tool, while the soft note kept working -- so the guard looked alive.

    Taking the key once is what makes that impossible, rather than merely
    not-currently-happening: there is no method here that recomputes it, so
    no future in-place mutation anywhere downstream can reopen the gap, and
    no caller has to remember to copy. Reordering the two calls would have
    fixed today's symptom and left the shape intact.
    """

    __slots__ = ("_guard", "_name", "_sig")

    def __init__(self, guard: "RepeatGuard", name: str, sig: str) -> None:
        self._guard = guard
        self._name = name
        self._sig = sig

    def should_run(self) -> bool:
        """False once either hard-block trigger has fired for this call."""
        entry = self._guard._seen.get(self._sig)
        if entry is None:
            return True
        return (entry.count < self._guard.hard_after
                and entry.total < self._guard.call_ceiling)

    def record(self, result: str) -> str:
        """Record a real tool result and return it -- appending a
        no-progress note once the identical (call, result) pair recurs past
        soft_after."""
        body, note = self.record_parts(result)
        return body + note

    def record_parts(self, result: str) -> tuple[str, str]:
        """`record`, but with the tool's own output and PARE's no-progress
        note returned SEPARATELY.

        Exists because the caller has to put a trust boundary between them.
        Worker output is wrapped in `<untrusted-content id=...>` and the
        system prompt tells the model never to follow instructions found
        inside those tags -- so PARE's own "change approach" nudge must land
        OUTSIDE the closing tag, or adding the boundary would instruct the
        model to ignore the guard. Returning the two halves is what lets the
        caller assemble them in that order.

        What is STORED is the raw result, not the wrapped form: the progress
        comparison and the operator's spin question both want the tool's own
        text.
        """
        guard = self._guard
        entry = guard._seen.get(self._sig)
        if entry is None:
            guard._seen[self._sig] = _Entry(result=result, count=1, total=1)
            return result, ""
        entry.total += 1
        if result != entry.result:
            # Progress: the call returned something new -- reset the streak
            # but keep counting total invocations (the call-count trigger
            # still bites).
            entry.result = result
            entry.count = 1
            return result, ""
        entry.count += 1
        if entry.count > guard.soft_after and isinstance(result, str):
            return result, guard._note(
                self._name, entry.count, entry.total, blocked=False)
        return result, ""

    def blocked(self) -> str:
        """Synthetic result returned in place of a short-circuited call (one
        for which should_run() returned False)."""
        guard = self._guard
        entry = guard._seen.get(self._sig)
        count = entry.count if entry is not None else guard.hard_after
        total = entry.total if entry is not None else guard.call_ceiling
        return guard._note(self._name, count, total, blocked=True)

    def tripped(self) -> bool:
        """True the first time this signature is hard-blocked and has not
        yet handed back this turn. Used to escalate a confirmed spin to the
        operator exactly once (not on every subsequent blocked call)."""
        if self.should_run():
            return False
        if self._sig in self._guard._handed_back:
            return False
        self._guard._handed_back.add(self._sig)
        return True

    def entry(self) -> tuple[int, str] | None:
        """Read-only accessor for the operator-handback question builder:
        (total invocations, last-seen result) for this call this turn, or
        None if it was never recorded."""
        e = self._guard._seen.get(self._sig)
        return None if e is None else (e.total, e.result)


@dataclass
class _Entry:
    result: str
    count: int   # identical (call, result) streak this turn (>= 1)
    total: int   # total times this call signature has been executed this turn (>= 1)


class RepeatGuard:
    """Two independent hard-block triggers, both poll-aware:

    - **Result-aware** (`hard_after`): the same call returning the *same* result
      too many times carries no new information. A *changed* result resets the
      streak, so a re-poll that eventually returns data is never penalized.
    - **Call-count** (`call_ceiling`): the exact same call issued too many times
      in one turn is pathological even if the result wobbles between a couple of
      values (e.g. a grep flipping 0↔1 rows). Re-issuing an identical query many
      times within a single turn — before any operator action — is itself the
      waste the doctrine warns against.
    """

    def __init__(self, soft_after: int = _SOFT_AFTER, hard_after: int = _HARD_AFTER,
                 call_ceiling: int = _CALL_CEILING):
        self.soft_after = soft_after
        self.hard_after = hard_after
        self.call_ceiling = call_ceiling
        self._seen: dict[str, _Entry] = {}
        self._handed_back: set[str] = set()

    def dispatch(self, name: str, arguments: object) -> _Dispatch:
        """A handle for ONE tool dispatch, keyed on the arguments as they are
        RIGHT NOW. Callers that hold the guard across the tool `await` must
        use this and reuse the handle, because the dispatch can mutate the
        argument dict in place -- see `_Dispatch` for the mechanism and the
        consequence.
        """
        return _Dispatch(self, name, _signature(name, arguments))

    # --- single-shot forms -------------------------------------------------
    # Each takes the key at the moment it is called, so they are correct ONLY
    # when the argument dict cannot have changed since the related calls.
    # Anything spanning a tool dispatch must use `dispatch()` instead. They
    # delegate rather than duplicate, so there is exactly one keying path.

    def should_run(self, name: str, arguments: object) -> bool:
        """False once either hard-block trigger has fired for this exact call."""
        return self.dispatch(name, arguments).should_run()

    def record(self, name: str, arguments: object, result: str) -> str:
        """Record a real tool result and return it — appending a no-progress
        note once the identical (call, result) pair recurs past soft_after."""
        return self.dispatch(name, arguments).record(result)

    def blocked(self, name: str, arguments: object) -> str:
        """Synthetic result returned in place of a short-circuited call (one for
        which should_run() returned False)."""
        return self.dispatch(name, arguments).blocked()

    def tripped(self, name: str, arguments: object) -> bool:
        """True the first time this signature is hard-blocked and has not yet
        handed back this turn."""
        return self.dispatch(name, arguments).tripped()

    def entry(self, name: str, arguments: object) -> tuple[int, str] | None:
        """Read-only accessor for the operator-handback question builder:
        (total invocations, last-seen result) for this call signature this
        turn, or None if it was never recorded. Callers outside this module
        should use this instead of reaching into `_seen`/`_Entry`."""
        return self.dispatch(name, arguments).entry()

    def _note(self, name: str, count: int, total: int, *, blocked: bool) -> str:
        if blocked:
            lead = (f"`{name}` was NOT re-run: you have issued this identical call "
                    f"{total} times this turn.")
        else:
            lead = (f"`{name}` has now returned the same result {count} times.")
        return (f"\n\n[repeat-guard] {lead} Re-issuing an identical call yields no "
                f"new information. Change approach — try a different class, method, "
                f"or search pattern; or step back and reconsider whether you are "
                f"looking at the right target: re-read what the operator said they "
                f"observed and start from the class or activity it points to.")
