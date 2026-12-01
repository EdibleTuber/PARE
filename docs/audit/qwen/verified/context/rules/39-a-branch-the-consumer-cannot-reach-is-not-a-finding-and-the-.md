# REUSABLE — a branch the consumer cannot reach is not a finding, and the test suite is where you check


T3 of the agent.py recovery sub-audit produced a textbook near-miss, filed
nowhere, worth keeping as the shape to recognise.

`pare/agent.py:454-455` claims the capture write happens "on its own dedicated
thread -- not on this task, and **not on the event loop at all**". An absolute
claim, and `CaptureStore.write` does have a second path:
`agent_core/capture/store.py:196-202`, `if self._writer_thread is None:` →
`_insert_record(...)` **inline on the caller's thread**. Found independently by
synthesis and by the reviewer, which rated it [Medium].

**It is not a finding, for a reason the reviewer itself established and then
overrode.** The docstring names `CaptureStoreManager.write_async` — PARE's
method — and PARE's manager only ever builds disk-backed stores
(`pare/capture_store.py:64` `CaptureStore.open(db_path)`;
`store.py:78-79` starts the writer thread whenever `db_path is not None`). The
inline path needs `CaptureStore.open_memory()`, which appears in eight test
files and **nowhere in `pare/`**. A claim scoped to the pipeline it documents
is not falsified by a capability of the dependency that the pipeline never
invokes. The reviewer wrote "Reachable from PARE production: NO" in the same
RETURN and filed it Medium regardless — reachability stated but not applied.

**THE CHECK THAT TURNS THIS FROM A NEAR-MISS INTO A REAL FINDING, when it
fires.** If a test asserted the guarantee against a store lacking the
mechanism, that assertion would be VACUOUS — green forever, proving nothing,
and the docstring would then be backed by coverage that cannot fail. So go
look. Measured here: every `write_async` test is in
`tests/test_capture_store_manager.py` against `tmp_path` (real writer threads);
the timing test at `test_tui_handle_other.py:187` uses `_real_manager(tmp_path)`
and injects a blocking `time.sleep` through `_pre_write_hook` **on the writer
thread**, with its own docstring explaining that monkeypatching
`CaptureStore.write` wholesale would bypass the isolation under test; and the
eight `open_memory()` sites assert command output, artifact descriptors,
snapshot listings and a ContextVar property. **No overlap. No vacuous
assertion.** Clean.

**So the rule has two halves.** When a dependency offers a branch that would
falsify an absolute docstring claim: (1) establish whether the documented
pipeline can reach it, by finding the constructor and grepping production code
separately from tests; (2) if it is tests-only, check whether any test rides
that branch while asserting the property the branch removes. Half (1) usually
refutes the finding. Half (2) is where the real one hides, and skipping it is
how a guarantee ends up resting on a test that would pass without it.
