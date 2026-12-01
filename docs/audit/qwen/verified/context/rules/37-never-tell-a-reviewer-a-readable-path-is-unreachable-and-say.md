# REUSABLE — never tell a reviewer a readable path is unreachable, and say where to write


Two brief defects from T1 of the agent.py recovery sub-audit, both mine, both
of the same family as rule 33: an instruction written to SAVE the dispatch
effort instead degraded its output.

**1. Scope an exclusion to the leads, never to a capability.** The T1 brief
settled five cross-file leads for the reviewer and justified it like this:
"claims about code in `agent_core`, an installed dependency **you cannot
usefully reach from the repo tree**." That clause is false — `agent_core` is
readable at `.venv/lib/python3.12/site-packages/agent_core/` — and it did not
stay in its lane. It bled onto **L16, a lead synthesis had NOT settled**, whose
claim was that closing `mcp_pool` directly "ensures its worker subprocesses
don't outlive the daemon". The reviewer declared it unverifiable, wrote the
exact grep that would have settled it, and declined to run it — correctly, by
the brief it was given. It then reported the non-finding as its only finding.

MEASURED afterwards by synthesis, in three reads: `MCPClientPool.close_all()`
(`agent_core/workers/client_pool.py`) is a "Shutdown reaper. EVERY wait here is
bounded", it disconnects each worker under a bounded timeout, and its final
pass calls `_kill_pid(worker, pid)` for every orphan whose owner task is not
done. `_kill_pid` is `os.kill(pid, signal.SIGKILL)` — "Spec section 7: on
timeout, HARD-KILL the recorded child pid" — guarded against `pid <= 1`
precisely so it cannot signal the daemon's own process group. **The claim is
true, and it was verifiable the whole time.**

So: write "leads L5, L6, L11, L12 and L14 are settled; do not re-derive them",
and nothing about what the reviewer can or cannot read. If a path IS readable,
name it — `.venv/lib/python3.12/site-packages/agent_core/` — because a reviewer
that believes a dependency is out of reach will file "unverifiable" against
every claim that touches it.

**2. Tell the reviewer where to put its report, because `context/` is
destroyed.** T1's reviewer wrote
`docs/audit/qwen/verified/context/report-task1-lifecycle.md`. That directory is
WHOLLY GENERATED — `mkctx.py` opens with `shutil.rmtree(OUT)` — so the next
regeneration would have deleted it without a word, and in the meantime it sat
as an untracked foreign file inside the reviewer's own context input. Moved to
`docs/audit/qwen/returns/`. Every brief should name a write target outside
`context/`, or tell the reviewer the RETURN is the whole deliverable.

**The shared lesson, which is now four for four.** Every defect this audit has
found in its own briefs came from an instruction added to make the dispatch
cheaper or safer: rule 33 (deferring facts that were readable), rule 29
(scoping "fully adjudicated"), and both halves above. An instruction that
narrows what the reviewer does is exactly as capable of producing a wrong
answer as the surface under review, and it is not reviewed by anyone.
