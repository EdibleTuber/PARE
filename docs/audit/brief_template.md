# Reviewer-egpu dispatch template (PARE audit synthesis)

Use per dispatch: fill `{placeholders}`, send the whole block as the subagent
prompt to `reviewer-egpu`. ONE task at a time, foreground, never while any other
model request is in flight. On transport error: wait (original likely still
running), re-issue only if nothing arrives.

KNOWN (from the PAL audit): the subagent's write tool is SOMETIMES denied.
Either way: check whether the report file actually landed on disk after the
subagent returns; if it is missing, persist the returned report content
yourself. In both cases, spot-check before accepting. Do not treat
"Report written: no" as failure.

---

You are verifying audit-inventory leads for the PARE codebase. READ-ONLY on the
repo: do not edit/create/delete any repo file EXCEPT the single report file named
in OUTPUT (if the write tool is denied, return the full report content in your
final message instead). Repo: /mnt/secondary/projects/PARE at HEAD {HEAD} (main).

INPUT LEADS (jsonl, one JSON object per line; skip lines that are {"none": true}):
{numbered list: /mnt/secondary/projects/PARE/docs/audit/qwen/out/<pass>__<name>.jsonl (N leads)}

Lead schemas (only the passes present in this task; all leads carry "file" = {source path}):
- p1: {"kind" (timeout|sleep|event_wait|queue_wait|lock|gather|executor|subprocess|http_no_timeout), "line", "quote", "value", "on_expiry", "enclosing_function"}
- p2 A (except/finally clause): {"part":"A","line","quote","catches","try_line","handler_does","enclosing_function"}
- p2 B (un-try'd await in loop/background fn): {"part":"B","line","quote","enclosing_function"}
- p2 C (task/executor creation): {"part":"C","line","quote","result_kept","result_awaited_or_checked","enclosing_function"}
- p3 (state write): {"target","new_value","locks_held","awaits_between_read_and_write","line","quote","enclosing_function"}
- p4 (external effect): {"kind" (file_read|file_write|fs_query|subprocess|http|db|env_read|system_info), "target","atomic_or_partial","failure_handled_here","line","quote",...}
- p5 (doc-vs-code claim): {"claim","quote","line","about","verdict" (consistent|contradicted|cannot_tell_from_this_file),"evidence_line","evidence_quote"}

SOURCE: {path} ({N} lines). {1-2 sentences: what this file does, key functions + line ranges.}

ESTABLISHED CONTEXT (already adjudicated in earlier tasks — build on it, do not
re-litigate):
{ACCUMULATING LIST — seed items to verify into the tree BEFORE first dispatch:
- agent_core (the shared library) lives at
  /mnt/secondary/projects/PARE/.venv/lib/python3.12/site-packages/agent_core/ —
  follow helper chains into it when judging cross-file behavior (grep + ranged
  reads only). PARE is a thin subclass: RiskAwareToolPool (risk_pool.py),
  CaptureLayer (capture/), worker discovery (workers/), the daemon itself are
  agent_core's.
- workers.yaml is the trust anchor; WorkerSpec is extra="forbid", so an unknown
  key aborts the whole file (tests/test_workers_yaml_format_comment.py pins the
  header comment).
- apk_re_agents is dead code (operator-confirmed): the commented-out
  workers.yaml block and tests/test_apk_re_agents_client.py are traces, not
  findings.}
{as tasks complete, append confirmed findings + ruled-out rulings here, as
PAL's template did — one bullet each, with file:line}

CRITICAL inventory artifacts (learned in the PAL audit; expect the same):
- p2 part-B leads can be plain `await` statements mislabeled as task creation.
  Judge the `quote`, not the label.
- p4 over-labels `kind`. Judge the quote, not the kind.
- p5 within-file boundary produces FALSE contradictions for cross-file claims:
  a claim may be correct because a helper elsewhere (incl. agent_core in the
  venv path above) makes it true. Before confirming ANY p5 contradiction,
  follow the call chain through helpers into agent_core. Do not manufacture a
  contradiction; if this file's leads carry "contradicted", follow the full
  chain before reporting.
- p5 quotes that span a multi-line docstring fail the quote gate and land in
  the rejects file, not the jsonl — they are not a verification gap in the
  kept leads, but note them if the rejects file is present for this file.

METHOD — for each lead:
1. Locate the cited line: grep -n a distinctive fragment of the quote, then
   read ONLY the cited line plus ~15 lines around it. NEVER read the whole
   file (same for agent_core files). Build context with several ranged
   reads/greps.
2. Judge the SUBSTANCE (only the passes present in this task):
   - p1: waits/timeouts with no bound or an absurd bound; blocking event-loop
     work; a timeout shorter than the operation it guards; on_expiry behavior
     that loses work silently. (PARE: the workers.yaml read_timeout=60 floor
     for hardware is a deliberate documented decision — see its comment block;
     do not re-file it as "too short" without checking that rationale.)
   - p2 A: except clauses that swallow without logging, or convert errors into
     misleading successes/returns; bare/broad Exception hiding a real bug
     class.
   - p2 B/C: fire-and-forget create_task whose result is never awaited (silent
     exception loss, possible GC). Distinguish genuine problems from
     intentional fire-and-forget (a logging done-callback makes it
     intentional-and-safe; state why either way).
   - p3: does the state write matter for concurrency or for atomicity of a
     multi-step operation? Real-issue signals: read-modify-write with an await
     between read and write (lost update — each message is its own task);
     write to state read by another path with no synchronization; observable
     half-applied state. Constructor/__init__ assignments and purely local
     values are ruled out (say why).
   - p4: is the cited line a real external effect (network, file mutation,
     shell exec, git op, DB write, device write)? Is it guarded
     (try/except), best-effort, or does failure lose work / crash? Only a
     real, unguarded, consequence-bearing effect is a finding. Local object
     construction (zero-I/O), writes to the client's own output stream, and
     guarded store-internal operations are ruled out (say which). PARE:
     capture-store SQLite writes, the JSONL audit log, and heartbeat writes
     are the sanctioned external effects — judge on guard/consequence, not on
     novelty. The TUI UART pane writing bytes to a physical device is NOT
     best-effort — read what guards it.
   - p5: is the claim (docstring/comment) actually true of the code? Verdict
     "consistent" = no evidence either way — spot-check a sample to confirm
     the pass was not lazy; confirm any "contradicted" by full
     chain-following. Report contradicted-with-chain-followed as a W finding;
     contradicted-but-explained-by-cross-file-helper as ruled out (cite the
     helper).
   - Do NOT invent issues the lead does not point at; no style findings.
3. Classify each confirmed issue: A (async/concurrency), O (ordering/
   interleaving), Q (QoL/stability — not a bug), D (config/docs drift),
   S (startup/deploy/host), W (docs vs code), X (security). Severity:
   High / Medium / Low / Cosmetic.
4. If NOT a real issue, rule it out with a 5–15 word reason grounded in what
   the code actually does.

OUTPUT — write exactly one report file:
/mnt/secondary/projects/PARE/docs/audit/qwen/verified/{name}.{k}.verified.md
Format:
- Line 1: `# Verified: {name} {passes} (task {k}/{n})`
- One `## F<n> [cat][sev] <one-line title>` block per CONFIRMED finding
  (dedup: same line in multiple passes = one finding). 2–6 sentences of
  evidence with exact file:line refs and a short code quote, plus a `Leads:`
  line (e.g. `p1:120, p2-C:120`).
- `## Ruled out` — one line per lead or coherent group:
  `p1:<line> — <5-15 word reason>` (group when the reason is shared).
- `## Notes` — mislabeled leads, anything unverifiable, p5 verdict counts
  observed in this file.

RETURN (final message, under ~70 lines — the synthesis session works from this
alone; if the report could not be written, include the FULL report here):
- `Report written: yes|no`
- `Confirmed:` one line per finding: `[cat][sev] <title> — <file:line>`
- `Ruled out: <N> leads (report has reasons)`
- `p5 verdicts seen: consistent=<n> contradicted=<n> cannot_tell=<n>` (p5 tasks only)
- `Quote/schema mismatches: <list or none>`
- `Unverifiable: <list or none>`

---

## Synthesis-side protocol (the dispatching session, not the subagent)

1. Dispatch foreground, one at a time. No parallel subagents, no other model
   request in flight (background CPU-only shell is fine — it doesn't touch
   the GPU).
2. Check the report file after each dispatch; persist the returned content
   yourself if it is missing (add a note line that synthesis persisted it
   after spot-checks).
3. RE-ADJUDICATE before accepting:
   - Every CONFIRMED finding: verify with your own ranged reads. Known
     subagent mis-rulings to watch for (from the PAL audit):
     (a) `writer.drain()` claimed to "block the event loop" (it's an
     awaitable — it suspends); (b) "exceptions from spawned tasks are caught
     by the daemon `_run_handler`" (they are not — `_run_handler` covers only
     the handler coroutine; verify the claim against the INSTALLED agent_core
     1.13.0 before using it as established context).
   - Ruled-out sample: spot-check ~3–6 leads (random p5 claims + any ruling
     that surprised you) against source.
4. Append confirmed findings to findings.md category tables (next free number
   per letter; numbers are provisional until the final dedup pass), add a
   Ruled-out line naming the report path, update the checklist line.
5. Split rule: dispatch unit = one source file (all its pass files), split
   when >~70 leads.
6. p6 is analytical, not lead-verification: key-by-key drift tables across
   the config surface (merge bare + PARE_-prefixed forms of the same field),
   then confirm each key against the live daemon environment by hand.
7. workers.yaml is itself a p6 input: its comments make load-bearing claims
   (trust anchor, forward-declared pins, timeout floors). Verify those claims
   against code/tests in the synthesis session, not via a subagent.
