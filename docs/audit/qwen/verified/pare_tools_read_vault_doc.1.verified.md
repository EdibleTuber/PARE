# Verified: pare_tools_read_vault_doc p2(2)+p4(1)+p5(23) (task 1/1)

(p1 and p3 for this file are `{"none": true}` — zero leads.
Synthesis-persisted after re-adjudication: the subagent's write
tool was DENIED — 18th denied write of the audit (18 denied vs
4 non-denied) — and it returned the full report in RETURN; this
file records that adjudication, re-verified by synthesis's own
full re-read of the 61-line source plus ranged cross-file reads
into the installed agent_core package (agent_core is an installed
dependency, NOT in the repo, so "cross-file" here means the venv
copy at .venv/lib/python3.12/site-packages/agent_core/:
tools/base.py:28-30 error contract, tools/executor.py:130-131
catch-all, retrieval.py:57-72 get_document, runtime.py:107-109
retrieval wiring). No subagent ruling was flipped. Spot-checks
re-adjudicated: p5:41 (both branches), p5:53, p5:58, p2-A:47,
p2-A:50, p4:46; p5 raw tally consistent=23 contradicted=0
cannot_tell=0 matches the RETURN exactly.)

## Ruled out

p2-A:47 — correct per framework contract (returns descriptive string, not raised)
p2-A:50 — correct per framework contract (returns descriptive string, not raised)
p4:46 — HTTP GET is guarded by try/except, bounded by 30s timeout; "computed" label is imprecise (target is retrieval service, not doc_id)
p5:30 — consistent (type: string)
p5:33 (×2) — consistent (required: ["path"])
p5:38 — consistent (strip() on path)
p5:39 — consistent (empty path → error JSON)
p5:40 — consistent (error reason text matches)
p5:41 (×2) — consistent (doc_id extraction both branches)
p5:42 — consistent (empty doc_id → error)
p5:43 — consistent (error includes original path)
p5:44 — consistent (error reason text matches)
p5:46 — consistent (retrieval.get_document call)
p5:47 — consistent (FileNotFoundError handled)
p5:48 — consistent (error status on FNE)
p5:49 — consistent (error reason on FNE)
p5:50 — consistent (broad Exception handled)
p5:51 — consistent (error status on Exception)
p5:52 — consistent (error reason includes type+message)
p5:53 — consistent (content extraction with or "" fallback)
p5:54 — consistent (truncation at 20000 chars)
p5:55 — consistent (truncation appends \n…[truncated])
p5:58 — consistent (name fallback to doc_id)
p5:59 — consistent (summary defaults to "")

## Notes

- p2-A handlers (:47-49, :50-52) return JSON error strings per the Tool base class contract (agent_core/tools/base.py:28-30: "errors that should reach the LLM are returned as descriptive strings, not raised"). Neither handler logs or re-raises, which is correct — the returned string reaches the LLM via the executor's normal path. The executor's own catch-all (agent_core/tools/executor.py:130-131) is a safety net, not the primary mechanism.
- p4:46 "target": "computed" is over-labeled. The external effect is an HTTP GET to the retrieval service (agent_core/retrieval.py:66-67), not the doc_id computed at :41. This is instance #19 of the "computed" over-label family identified in dispatch 31.
- p5 verdict tallies (RAW mechanical tallies over the kept jsonl): consistent=23, contradicted=0, cannot_tell=0.
- No previously adjudicated findings exist for read_vault_doc.py in established_context.md.
- established_context.md wc -l: 2896 (confirmed).
