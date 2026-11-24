# Verified: pare_tools_static_analyze p2(1)+p4(2)+p5(18) (task 1/1)

(p1/p3 for this file are `{"none": true}` (15 bytes each) — zero leads.
 Synthesis-persisted after re-adjudication: the subagent's write
 tool was DENIED — 22nd denied write of the audit (22 denied vs
 4 non-denied) — and it returned the full report in RETURN; this
 file records that adjudication, re-verified by synthesis's own
 full re-read of the 58-line source (every in-file cite re-checked
 against the tree at HEAD cdb9721, code-identical to the cited
 base 050751e). No subagent ruling was flipped. The RETURN's
 "Ruled out: 9 leads" is a miscount — the report body actually
 covers all 21 leads (p2:1 + p4:2 + p5:18); the 12 consistent p5
 claims the subagent parked in its Notes are moved into Ruled-out
 below per house style. 21st recorded RETURN miscount.
 established_context.md wc -l 3365 confirmed in the RETURN as the
 brief required. p5 raw tallies consistent=12 contradicted=0
 cannot_tell=6 match the RETURN and the kept jsonl exactly. The 6
 cannot_tell p5 claims were the target of a read-only grant to
 /mnt/secondary/apk-re-agents (HEAD 794844b); 5 resolved
 cross-file as TRUE against the real pipeline file
 src/apk_re/coordinator/pipeline.py, 1 (p5:26) stands
 cannot_tell. No W findings.)

## Ruled out

p2:48 — `except RuntimeError as exc:` guards the docstring-declared failure modes only (job reports state="failed" → RuntimeError _http.py:81-83; poll timeout → RuntimeError _http.py:85-88). Other exceptions escaping it — httpx.HTTPStatusError from `resp.raise_for_status()` (_http.py:48/:54), httpx transport errors (ConnectError/TimeoutException) from `submit_job`/`get_status`, and `JSONDecodeError` from `resp.json()` — are NOT a contract violation: the Tool base class (agent_core/tools/base.py:28-30) requires `run()` to "return a string; errors that should reach the LLM are returned as descriptive strings, not raised. Unhandled exceptions are caught by the executor and converted" — the executor's catch-all (agent_core/tools/executor.py:130-131) converts any escape to `f"Error in static_analyze: {exc}"` and surfaces it to the operator. No crash, no silent loss, no data loss. The read_vault_doc.py precedent (findings.md, dispatch 32) cites exactly this mechanism ("the executor's catch-all (executor.py:130-131) is a safety net, not the primary mechanism"). Q2 precedent (bench/status_server.py) considered and distinguished: Q2's escape reached an unguarded `do_GET` with NO HTTP response — silent to the kiosk; here the escape is caught and surfaced. Reachability is opt-in only: the tool's `requires` (`apk_re_agents_client`, :41) is None by default (`enable_apk_re_agents: bool = False`, config.py:37; the live daemon env carries only PARE_ARCTICBASE_URL + PARE_MANAGER_TOKEN). Ruled out.
p4:45 — `client = ctx.agent.apk_re_agents_client` is a plain attribute read; `requires` is validated at registration (ToolExecutor.build._validate_requires, executor.py:65-73), so the attribute always exists; when it is None (the default) the failure lands on :47 (AttributeError) which is likewise caught and converted by the executor's catch-all → surfaced. No crash, no silent loss. Ruled out.
p4:47 — `result = await client.run_to_completion(apk_path=apk_path)` — the external effect is the HTTP POST /jobs + poll loop (ApkReAgentsClient.run_to_completion, _http.py:57-89, via submit_job :42-49 and get_status :51-55). The RuntimeError path (job failed / poll timeout) is handled in-line at :48-49; the httpx path is caught and converted by the executor's catch-all (executor.py:130-131) → surfaced to the operator. No crash, no silent loss, no data loss. Ruled out.
p5:1 — consistent, TRUE: module docstring "wrapping apk_re_agents /jobs" — the tool's sole effect is `client.run_to_completion` (:47), which wraps /jobs (submit_job POSTs `{base}/jobs`, _http.py:44-47).
p5:3 — consistent, TRUE: "submits an APK to the apk_re_agents coordinator" — run_to_completion's first act is submit_job (POST /jobs, _http.py:42-49).
p5:4 — consistent, TRUE: "polls until completion" — run_to_completion's while-loop polls get_status until state ∈ {completed, failed} or the deadline (_http.py:71-89).
p5:6 — consistent, TRUE: "the LLM gets a reference, not the raw content" — run returns the per-analyser path string (`lines.append(f"  {analyser}: {path}")`, :57), never file contents.
p5:7 — consistent, TRUE: "Reading the actual findings is a separate operation" — the tool returns only paths (:55-58); no read is performed in-file.
p5:18 — consistent, TRUE: "returns findings refs on completion" — :55-58 builds the findings-refs list from `result.results`.
p5:23 (a) — consistent, TRUE: "waits for the job to complete" — run_to_completion blocks until a terminal state (_http.py:71-89).
p5:23 (b) — consistent, TRUE: "returns a summary listing the findings file paths per analyser" — :55-57.
p5:49 — consistent, TRUE: returns `static_analyze failed: {exc}` on RuntimeError (:49).
p5:52 — consistent, TRUE: the completion-but-no-findings string when `result.results` is empty (:50-54).
p5:55 — consistent, TRUE: the findings summary when `result.results` is non-empty (:55).
p5:56 — consistent, TRUE: findings are listed sorted by analyser name (`sorted(result.results.items())`, :56).
p5:5 — cannot_tell → resolved TRUE cross-file: "Findings remain on the apk_re_agents shared volume" — apk-re-agents src/apk_re/coordinator/pipeline.py:60 `job_dir = self.shared_volume / "findings" / job.job_id` (+ :61 mkdir) in `run()`, and :96-97 the per-call `findings_dir` + :103 `findings_file = findings_dir / f"{agent_name}.json"` + :119 `findings_file.write_text(...)` in `_call_agent`: each analyser's findings JSON is written under the shared volume's `findings/<job_id>/`. TRUE.
p5:24 — cannot_tell → resolved TRUE cross-file: "The summary lists findings for manifest_analyzer" — pipeline.py:26-30 `AGENT_NAMES = ["unpacker", "manifest_analyzer", "string_extractor", "network_mapper", "code_analyzer", "api_extractor", "report_synthesizer", "mobsf_analyzer"]`; manifest_analyzer is a pipeline stage (:50) and its findings file is written under the shared volume. TRUE.
p5:25 — cannot_tell → resolved TRUE cross-file: "The summary lists findings for string_extractor, network_mapper, code_analyzer, api_extractor" — all four are in AGENT_NAMES (pipeline.py:26-30) and are pipeline stages (:50-55); their findings files are written under the shared volume. TRUE.
p5:26 — cannot_tell (stands): "The tool should be used as the first step on a new APK" — a usage recommendation in the description, not a code-verifiable factual claim; no contradiction.
p5:27 — cannot_tell → resolved TRUE cross-file: "The path must be reachable by the apk_re_agents coordinator's shared volume" — pipeline.py:135 `agent_apk_path = job.apk_path.replace(str(self.shared_volume), "/work")` maps a shared-volume path to the agent container's `/work` mount, so the coordinator expects apk_path on its shared volume. TRUE.
p5:36 — cannot_tell → resolved TRUE cross-file: "The apk_path parameter is the absolute path to the APK on the apk_re_agents shared volume" — same evidence: pipeline.py:135 (shared-volume→`/work` translate) + :96 (findings rooted at `self.shared_volume`). TRUE.

## Notes

- p2/p4 ruling (whole family): the Tool base-class contract (agent_core/tools/base.py:28-30) — "return a string; errors that should reach the LLM are returned as descriptive strings, not raised. Unhandled exceptions are caught by the executor and converted" — is the governing rule, and the executor's catch-all (agent_core/tools/executor.py:130-131, `except Exception as exc: return f"Error in {name}: {exc}"`) guarantees any escape (httpx.HTTPStatusError / transport / JSONDecodeError / AttributeError on a None client) is surfaced to the operator, never crashed or silently lost. The in-file `except RuntimeError` (:48) is the tool's best-effort handler for the two docstring-declared failure modes (job failed / poll timeout); the httpx escape is the documented "caught by the executor" path, not a defect. Distinct from Q2 (bench/status_server.py), whose escape terminated at an unguarded `do_GET` with no HTTP response (silent to the kiosk) — that is the "loud/self-limiting" vs "silent" line the Q2 filing turns on. This file's escape is surfaced, and the tool is unreachable by default (enable_apk_re_agents=False, config.py:37). Q/Low considered and not filed: no operator-visible failure.
- p5 verdict tallies (RAW mechanical tallies over the kept jsonl): consistent=12, contradicted=0, cannot_tell=6 — matches the RETURN and the kept jsonl exactly.
- p5 cannot_tell resolution: 5 of 6 resolved TRUE cross-file (p5:5, p5:24, p5:25, p5:27, p5:36) via the read-only grant to /mnt/secondary/apk-re-agents (HEAD 794844b); 1 stands (p5:26, usage recommendation). Citation verification against the REAL file: the subagent cited the file as `pipeline.py` (root); the real path is `src/apk_re/coordinator/pipeline.py` (located by `ls` + `grep -rn AGENT_NAMES`). The subagent's `:60` (job_dir findings) and `:135` (`/work` replace) line cites are accurate; its AGENT_NAMES cite ":36" is imprecise (the real list is :26-30; line 36 is `else:` in `__init__`) — the content claim is correct, only the line number is off. No lead changed class as a result.
- Grant: read-only grant to /mnt/secondary/apk-re-agents (HEAD 794844b) — first use of this checkout in the audit; ranged reads only, solely to resolve the 6 cannot_tell p5 claims. No writes, no out-of-scope reads.
- Rejects: the p5 rejects file (12065 bytes / 171 `not_json` line-fragments) reassembles to 19 objects = the 18 kept leads (1:1 stream-order-identical, no `file` field) + 1 extra (rejects line 22, claim "The tool submits an APK file to the apk_re_agents static-analysis pipeline.", verdict consistent, evidence :47 hits, but its quote carries a spurious `"""` prefix → gate-fail; the claim is subsumed by the kept p5:23 description lead). Not a verification gap, no lost leads, no new leads; left untouched for the step-8 manual p5-rejects review (dispatch-32 precedent). p1/p2/p3/p4 rejects files 0 bytes.
- No previously adjudicated findings exist for static_analyze.py in established_context.md (the only reference is the agent.py unloaded-worker-gate context at established_context.md:228).
- established_context.md wc -l: 3365 (confirmed in the RETURN per the brief requirement).
