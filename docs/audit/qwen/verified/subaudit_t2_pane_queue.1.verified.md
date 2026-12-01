# Verified: agent.py recovery sub-audit, T2 (pane-activity queue)

- Repo: PARE, `main`, HEAD `9a40e1e`.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 178-line
  RETURN, exit 0, **690 seconds** — the longest dispatch of this sub-audit so
  far, and the one that earned it.
- Read-receipt: **not reported in the RETURN block**, though the brief asked
  for it. Recorded as a miss; it did not affect the work, since every claim it
  made was re-grounded here against the source.
- Leads: **14**, all arriving marked `consistent`.
- Reviewer outcome: 14 of 14 adjudicated, **three findings**, plus a complete
  drain-return-path table and a correct answer on what kills the consumer task.
- Synthesis outcome: **F1 CONFIRMED and filed as W23 [Low]**; **F2 and F3
  REFUTED**. Two of the fourteen `consistent` verdicts were wrong, and the
  reviewer caught them.

## This is the dispatch that justified the sub-audit

T2's brief asked the reviewer to walk **every** path by which
`_drain_pane_activity_queue` can return and name any path where the docstring's
promise fails. Synthesis had already found the answer — `:417`'s early return
discards queued records with no counter bump and no log line — and
**deliberately withheld it**, to test whether an independent read would reach
it.

It did, unprompted, and produced a table identical to the one synthesis had
measured:

| return path | loses records? | counted? | logged? |
|---|---|---|---|
| `:417` early return | yes | **no** | **no** |
| `:425` normal join | no | n/a | n/a |
| `:426-436` timeout | yes | yes | yes |

It also independently established what kills the consumer task — "only
cancellation", citing `while True:` at `:470` and `except Exception:` at `:474`
with the observation that `CancelledError` is a `BaseException` subclass. That
is the same conclusion synthesis reached by the same route.

**Two independent analyses of the same code agreeing is the strongest evidence
this register carries for a finding nothing can currently reach.** It is filed
as W23, with the reachability argument, and with the point neither analysis
made at first: the obvious fix is the wrong one.

**Correction to synthesis's own first reading, recorded because it changed the
fix recommendation.** My initial note said deleting the `task.done()` clause
would make `queue_.join()` hang forever against a dead consumer. It would not:
`:425` is `asyncio.wait_for(queue_.join(), timeout=timeout)`, so the wait is
bounded regardless. Deleting the clause is therefore safe but costs the full
5-second window on every shutdown where the consumer is already gone — 5s
closer to systemd's `SIGKILL`. The right fix is to count and log inside the
early-return branch, which no reader will choose while the code reads as a
deliberate fast path.

## F2 refuted — defensive language about a correct defensive guard

F2 [Low], `:444-445`: the docstring's "safe to call again after the task
somehow died (`task.done()`), which would otherwise silently stop draining the
queue" **overstates the risk**, because the task can only die by cancellation.

The premise is right — the reviewer established it itself, and synthesis agrees
— and the conclusion does not follow. `task.done()` is **genuinely true after a
cancellation**, which is a state that really occurs (`:369-373` cancels it on
every shutdown, and a bare test agent that cancels and then calls
`handle_other` again hits the recreate path). So the guard handles a real
state, not an imaginary one. "Somehow" is the author signalling their own
uncertainty about the cause, not a claim that arbitrary deaths occur. Rule 31:
an implementation that HAS the guard is not where a missing-guard finding goes,
and a correct guard described in hedged terms is not a defect.

## F3 refuted — the two drop counters live at different sites, and the
## docstring means the other one

F3 [Low], `:410-411`: "the exact silent loss the bound on the queue exists to
make visible" allegedly conflates two mechanisms — the bound caps memory, while
visibility comes from the drain timeout's count-and-log.

**It conflates nothing; the reviewer read the wrong counter site.** There are
two, and they mean different things, which the code says in as many words:

- **Intake overflow** `:544-555`: `except asyncio.QueueFull:` →
  `self.pane_activity_drops += 1` → `logger.warning("pane-activity queue full
  (maxsize=%d); dropping record...")`. Its comment: "Bounded queue,
  deliberately: dropped, not blocked... Counted as a DROP (the record never
  reached the writer), not a write_failure."
- **Shutdown drain** `:426-436`: counts `dropped` and warns about the window.

The docstring's clause is about the FIRST. The bound at `:111`
(`_PANE_ACTIVITY_QUEUE_MAXSIZE = 256`) is precisely what converts silent
unbounded growth into a counted, logged drop at `:551` — remove the bound and
there is no loss to see and no counter to bump, just a queue that grows until
the process dies. The sentence's actual point is subtler than either reading
suggests: records that had already got PAST the bound were then thrown away by
the cancel-without-drain bug, so they never hit the intake counter either —
"the exact silent loss the bound... exists to make visible", in a path where the
bound could not see it. **Accurate as written.** L4's `CONTRADICTED` verdict is
wrong; it is CONSISTENT.

## L10 also re-adjudicated against the reviewer

It marked L10 CONTRADICTED on the reasoning "re-creation doesn't save the
queue; guard prevents concurrent tasks, not data loss". Recreating the consumer
**does** resume draining — that is what a consumer task does — and the
docstring claims only that a dead task "would otherwise silently stop draining
the queue", which is true. CONSISTENT. (Also noted: the reviewer's lead
numbering drifted from the brief's from L7 onward, collapsing L12-L14 into
"covered by L9-L11". The substance maps cleanly onto the two docstrings, so
nothing was lost, but a future brief should number leads so that drift is
visible rather than inferable.)

## Net

Of 14 leads that arrived marked `consistent`, **twelve are**, and the two that
are not were found by the dispatch, not by synthesis. One finding filed. The
surface's comments are otherwise accurate and unusually specific — several name
the requirement number (`req. 1`, `req. 5`) and the test that pins the
behaviour.

## Not claimed

Whether `write_async`'s own durability guarantee holds (Q12 and the agent_core
R4 follow-up own that). Whether the 5-second drain window is the right value —
no measurement of real queue depth at shutdown was taken, and the brief did not
ask for one.
