# REUSABLE — withhold the answer and ask for the walk, when you already know


T2 of the agent.py recovery sub-audit ran an experiment worth repeating.
Synthesis had already found the finding — `_drain_pane_activity_queue`'s early
return at `pare/agent.py:417` discards queued records with no counter bump and
no log line, which is verbatim the failure the same docstring calls "the bug"
it fixed. Instead of putting it in the brief, or omitting the subject, the brief
asked the reviewer to **walk every path by which the function can return and
name any path where the docstring's promise does not hold**, and said nothing
about what it would find.

It found `:417` unprompted, produced a loses/counted/logged table for all three
return paths identical to the one synthesis had measured, and independently
established that only cancellation can kill the consumer task (`while True:` at
`:470`, `except Exception:` at `:474`, `CancelledError` being a `BaseException`
subclass). Filed as W23.

**Why this is worth doing rather than just filing your own finding.** W23 is
not reachable by any runtime condition today, which is the class of finding
most likely to be an analysis error — a story that holds together in one
reader's head. Two independent walks of the same source reaching the same table
is stronger evidence than one careful reader plus a reviewer who was told the
answer. It also costs nothing: the brief had to describe the surface anyway.

**The form that works:** name the promise, demand the enumeration ("walk EVERY
path, including each early return"), require a per-path verdict in the RETURN,
and add "if every path holds, say that, and quote the lines that make it hold"
so the honest negative is an available answer. Do not hint. Do not ask "is
there a bug at :417".

**And it still has to be re-adjudicated.** The same dispatch filed two further
findings, both refuted here: one objected to hedged language around a guard
that handles a real state (rule 31), and one read the wrong counter site —
there are two drop counters in this file, intake-overflow at `:544-555` and
shutdown-drain at `:426-436`, and the docstring it called wrong was talking
about the other one. Corroboration on the finding you planted is not a reason
to relax on the findings you did not.

**One synthesis error, recorded because it changed a recommendation.** My first
reading of W23's fix said deleting the `task.done()` clause would make
`queue_.join()` hang forever against a dead consumer. It would not: `:425` is
`asyncio.wait_for(queue_.join(), timeout=timeout)` and is bounded either way.
Deleting it is safe but spends the full 5s window on every shutdown where the
consumer is already gone. Check whether a wait is already bounded before
calling an unbounded-wait hazard.
