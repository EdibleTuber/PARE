# Verified: pare_tools__http p1(5)+p4(3)+p5(12)+p1-rec(1) (task 1/1)

(p2/p3 for this file are `{"none": true}` (15 bytes each) — zero leads; the
 file contains no try/except and no state writes at all. Synthesis-persisted
 after re-adjudication: the subagent's write tool was DENIED — 23rd denied
 write of the audit — and it returned the full report in its RETURN.
 21 leads = the 20 kept jsonl leads + 1 RECOVERED pre-dispatch from the p1
 rejects file (reason "quote_mismatch": a real
 `await asyncio.sleep(poll_interval_s)` lead cited at :88 when the statement
 is at :89 — the citation gate correctly rejected an unverifiable citation,
 but the lead itself is sound, so it was dispatched as p1-rec:89).
 TWO RETURN CORRECTIONS, both of the recorded classes:
 (1) p5 verdict tally — the RETURN reports consistent=10 cannot_tell=2;
 measured over the kept jsonl it is consistent=11 contradicted=0
 cannot_tell=1. Only p5:26 (the JobResult docstring) carries
 cannot_tell_from_this_file; p5:33 is `consistent` in the jsonl, and the
 RETURN's own Ruled-out line rules p5:33 out AS consistent, contradicting its
 own Notes. 22nd recorded RETURN miscount.
 (2) "Ruled out: 21" — the report body covers 20: it lists 11 of the 12 p5
 leads and leaves p5:26 in Notes only. Moved into Ruled out below per house
 style, so all 21 leads are accounted for.
 No subagent ruling was flipped. established_context.md wc -l 3565 confirmed
 in the RETURN as the brief required. Pre-dispatch mechanical checks: quote
 check 20/20 kept leads, 0 mismatches; p5 evidence 11/11 of the 11 cited;
 p5 rejects 7804 bytes / 108 not_json line-fragments reassemble to exactly
 the 12 kept leads, 1:1, zero extras and zero unparsed tail — no lost leads
 in this file's rejects. Citation base 050751e→b349c25 (tree code-identical:
 `git log --oneline 050751e..HEAD -- pare/ bench/ scripts/` returns nothing).
 No W findings.)

## Ruled out

p1:37 — `httpx.AsyncClient(timeout=timeout_s)` SETS a bound (30.0 s default, :35); not an unbounded wait.
p1:61 — `poll_interval_s: float = 5.0` is a parameter default, not a wait; kind mislabeled.
p1:62 — `timeout_s: float = 1800.0` is a parameter default, not a wait; kind mislabeled.
p1:70 — `deadline = ...time() + timeout_s` is arithmetic, not a wait; kind mislabeled.
p1:84 — `if ...time() > deadline:` is the deadline test itself, not a wait; kind mislabeled.
p1-rec:89 — `await asyncio.sleep(poll_interval_s)` is bounded (5.0 s default) and the enclosing `while True` (:71) is bounded by the deadline raise at :85; nothing waits unboundedly.
p4:37 — `httpx.AsyncClient(...)` construction performs zero I/O (no connection is opened until a request); not an external effect. LIFECYCLE (asked in the brief, unanswered in the RETURN, resolved by synthesis): the client is constructed ONCE per daemon process at `pare/agent.py:171-172`, not per call, and `close()` (:39-40) has no caller anywhere in `pare/` — see Notes; not a per-call leak and not a finding.
p4:44 — `await self._client.post(...)` IS a real external effect (POST `{base}/jobs`), and it is LOUD rather than guarded: `resp.raise_for_status()` (:48) turns an error status into httpx.HTTPStatusError and transport errors propagate; both escape to the executor's catch-all (established context, dispatch 36) and surface to the operator. No silent loss, no data loss. (The RETURN's phrase "guarded by raise_for_status()" is imprecise — raise_for_status RAISES; the ruling stands on loudness, not on a guard.)
p4:53 — `await self._client.get(...)` — same mechanism as p4:44 (GET `/jobs/{job_id}`, raise_for_status :54).
p5:3 — consistent, TRUE: "Wraps the legacy /jobs HTTP API with async submit + poll semantics" — submit_job POSTs /jobs (:44-47), run_to_completion polls (:71-89).
p5:4 — consistent, TRUE: "submit_job(apk_path) → job_id" — returns `resp.json()["job_id"]` (:49).
p5:5 — consistent, TRUE: "get_status(job_id) → status dict" — returns `resp.json()` (:55).
p5:6 — consistent, TRUE: "run_to_completion(...) → JobResult (submit + poll until done)" — submit :69, poll loop :71-89, JobResult built :75-79.
p5:8 — consistent, TRUE: "does no schema enrichment beyond the API's own shape" — get_status returns the raw dict (:55); run_to_completion copies job_id/state/results only (:75-79).
p5:26 — cannot_tell_from_this_file, and it STANDS: the JobResult docstring ("Result of a completed apk_re_agents job") describes a frozen dataclass (:24-29) whose only construction site in this file is the "completed" branch (:74-79), which is consistent with the claim; but the claim is about what the type means to its callers, which this file cannot settle. Not promoted. (Was in the RETURN's Notes only; moved here per house style.)
p5:33 — consistent, TRUE: "Thin async client for apk_re_agents /jobs HTTP API" — three methods, no state beyond base_url and the client (:35-37).
p5:43 — consistent, TRUE: "POST /jobs. Returns the job_id." matches :44-49.
p5:52 — consistent, TRUE: "GET /jobs/{job_id}. Returns the raw status dict." matches :53-55.
p5:64 — consistent, TRUE: "Submit a job then poll until state ∈ {completed, failed} or timeout" matches :69-89.
p5:67 (a) — consistent, TRUE: "Raises: RuntimeError: if the job reports state=\"failed\"" — :80-83.
p5:67 (b) — consistent, TRUE: "... or polling times out" — :84-88.

## Notes

- p1 kind over-label, 5 of 5: not one p1 lead cites a wait. Four cite
  parameter defaults or arithmetic (:61, :62, :70, :84) and :37 cites the line
  that SETS a bound. The only actual wait in the file
  (`await asyncio.sleep`, :89) is the lead the citation gate rejected — the
  pass labelled five non-waits and mis-cited the one real wait. Recorded as
  the p1 counterpart of the standing p4 over-label class.
- p4 over-label: p4:37 is zero-I/O construction. The file's only real external
  effects are :44 and :53.
- UNCLOSED httpx.AsyncClient (observation, NOT a finding): `close()` (:39-40)
  has no caller in `pare/`, and the client is built once at
  `pare/agent.py:171-172`. Consequence is one unclosed connection pool per
  daemon process, released at process exit, behind a default-off integration
  (`enable_apk_re_agents: bool = False`, `pare/config.py:37`) — no
  accumulation and no operator-visible effect, so below the finding bar.
  Worth a line in a cleanup pass, not a Q finding.
- p5 verdict counts measured over the kept jsonl: consistent=11,
  contradicted=0, cannot_tell=1. The RETURN said 10/0/2 — see the header note.
