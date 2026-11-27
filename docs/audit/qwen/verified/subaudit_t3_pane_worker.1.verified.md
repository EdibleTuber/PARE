# Verified: agent.py recovery sub-audit, T3 (the consumer worker)

- Repo: PARE, `main`, HEAD `1b8db9a`. Installed agent_core **1.13.0**.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 280-line
  RETURN, exit 0, **720 seconds**.
- Read-receipt: `INDEX.md wc -l = 142` — **correct**, and reported this time
  after T2 omitted it (the brief called that out by name).
- Leads: **20**, all arriving `consistent` or `cannot_tell`.
- Reviewer outcome: 20 of 20 adjudicated, three findings (one Medium, two Low).
- Synthesis outcome: **ALL THREE REFUTED. Zero findings.** All 20 claims
  accurate. The reviewer's three structured answers (Q1, Q2, Q3) each match a
  measurement synthesis took independently before dispatch.

## The whole mechanism chain verified, from both ends

The task's central claim is causal: the write is non-blocking **because**
`write_async` awaits a Future resolved by a background thread. Synthesis traced
it before dispatch; the reviewer traced it unprompted. Both arrived at the same
lines:

- `_pane_activity_worker:473` `await self._persist_pane_activity(...)` →
  `pare/capture_store.py:124` `ref = await store.write(record)` — which
  **returns without suspending**: `CaptureStore.write` enqueues at
  `agent_core/capture/store.py:208` and returns `ref` at `:209`, and its body
  contains no `await`, so awaiting the coroutine runs it straight through.
- `pare/capture_store.py:125` `await store.get(ref)` → `store.py:214`
  `await future` — **this is the suspension point**, and the only one.
- The writer thread resolves it at `store.py:147`
  `loop.call_soon_threadsafe(future.set_result, None)`, or `:149`
  `set_exception` on failure.

So the docstring's causal claim is the true mechanism, not a plausible story
told over a different one. Recorded in full because this is the class of claim
the audit most often finds false — see W22 this same sub-audit, where a correct
conclusion rested on an invalid inference.

**Both cross-repo line citations in `pare/capture_store.py` also resolve
exactly**: `:108`'s `capture/store.py:191-208` lands on `async def write` and
its enqueue body; `:116`'s `:210-214` lands on `async def get` awaiting the
pending-writes future. A census of that file found only those two. They were
flagged in 2026-09 as literal counts that "the next agent_core refactor will
silently make lie" — they have now survived 1.11.0 → **1.13.0** intact. The
liability is real and slower than predicted.

## F1 and F2 refuted — the absolute claim is scoped to what it documents

F1 [Medium] / F2 [Low]: the docstring's "not on the event loop **at all**" is
false, because `CaptureStore.write` has a second path —
`agent_core/capture/store.py:196-202`, `if self._writer_thread is None:` →
`self._insert_record(self._conn, ref, record)` inline on the caller's thread.

**The branch is real and the reviewer found it independently; the finding does
not follow.** The docstring names `CaptureStoreManager.write_async` — PARE's
own method — and PARE's manager produces only disk-backed stores:
`pare/capture_store.py:64` is `CaptureStore.open(db_path)`, and
`store.py:78-79` starts the writer thread whenever `db_path is not None`. The
inline path requires `CaptureStore.open_memory()` (`store.py:102`), which
**PARE production code never calls** — a repo-wide grep finds it in eight test
files and nowhere in `pare/`. The reviewer reached that same conclusion
("Reachable from PARE production: NO"), then rated the finding Medium anyway.

**The version of this that WOULD have been a finding was checked for and is not
there.** If a test asserted the non-blocking guarantee against a memory store,
that assertion would be vacuous — passing with no writer-thread isolation
present at all. Measured: every `write_async` test lives in
`tests/test_capture_store_manager.py` and uses `tmp_path`, i.e. real
disk-backed stores with real writer threads; the timing test at
`test_tui_handle_other.py:187` uses `_real_manager(tmp_path)`. The eight
`open_memory()` sites assert other things entirely — command output, artifact
descriptors, snapshot listings, and at
`test_agent_capture_wiring.py:21-27` the `capture_store` ContextVar property
(W19's subject). **No test asserts this guarantee against a store that lacks
the mechanism.**

So: accurate for every store the documented pipeline can produce, with no
misleading coverage behind it. Not a defect in PARE.

## F3 refuted — intent is not a defect

F3 [Low]: docstring B says the seam exists "only so a test can monkeypatch
this one seam", but the separation "also provides clean code organization."

That is a statement about why the author split the method, and it is true —
`test_tui_handle_other.py:233` sets `store._pre_write_hook` and the seam is
used exactly as described. That a separation has a second incidental benefit
does not make the stated reason wrong. No file, line and wrong conclusion can
be named, which is this register's bar.

## Q3 answered well, and it matters

The brief sent the reviewer to read the test cited at `:467-468` and asked
whether it exercises the claim or bypasses the mechanism, with "a test that
replaces the thing under test proves nothing" as an available answer. It read
the test and said YES, citing `:213` (real manager), `:232` (real disk-backed
store), `:233` (`store._pre_write_hook = lambda: time.sleep(DELAY)`, blocking,
on the writer thread), `:257-260` (a separate OS thread feeds the approval) and
`:271` (`assert elapsed < DELAY / 2`).

That is the correct reading, and the test is unusually well built: its own
docstring explains that monkeypatching `CaptureStore.write` wholesale "would
instead run the injected delay on the CALLER's thread/task... bypassing the
writer-thread isolation this test exists to verify", and it records "this test
fails against that version" — a regression test verified failing against
pre-fix code. The two historical leads N10/N11, which arrived `cannot_tell`,
are **CORROBORATED** by that same docstring, which describes the earlier
`store.write(record)`-on-the-worker-task version and the stall it caused.

## Net

20 of 20 settled, **zero findings**, and the reviewer's three structured
answers independently reproduced three measurements synthesis had already
taken. T1 and T3 are now both clean on substance; the sub-audit's two findings
so far (W22, W23) both came from paths adjacent to the leads rather than from
the leads being false.

## Not claimed

Whether the writer thread's death leaves in-flight futures unresolved — a known
triaged agent_core follow-up, re-measured here as still open at 1.13.0 with a
new partial mitigation (`store.write` now raises `RuntimeError` if the thread
is not alive), and out of scope for a PARE finding. Whether `_pre_write_hook`
is a supported public seam or an internal attribute the test reaches into.
