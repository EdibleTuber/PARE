# PARE audit — working ledger

Mirrors the PAL audit (`/mnt/secondary/projects/PAL/docs/audit/notes.md`) and the
inference-server audit. This file is the handoff state for a fresh session.

## Scope and inputs

- **Wave 1 (this audit):** the PARE repo. Audited code: `pare/` + `bench/` +
  `scripts/` Python (stubs <10 lines skipped); the shell scripts
  (`bench_deploy.sh`, `bench_doctor.sh`) are covered by hand in the S/drift
  synthesis phase — the inventory passes are Python-specific.
- Repo HEAD at audit start: `959f247` (Merge PR #86, agent_core 1.13.0 bump).
  `git status` at start: clean except 4 untracked leftovers:
  `mutants-task-3-and-1.yaml`, `mutations-task-5.yaml`, `test-write.txt`,
  `docs/superpowers/plans/2026-10-06-artifact-wiring-p4.md` (mutation-test
  residue from prior fix rounds — same class as PAL's untracked searxng
  units). Load-bearing check — CLOSED 2026-11-15 (repo-wide grep, excl.
  .git and out/): the three mutant/test-write files are referenced
  NOWHERE except this ledger; the plan file is cited in two test module
  docstrings (tests/test_workers_yaml_hardware_artifact_fields.py:4,
  tests/test_publish_artifact_descriptor.py:4 — provenance notes, not code
  dependencies) and in .superpowers process docs, but no code loads it.
  All four are inert; deletion is the operator's call (not done this
  round).
- **Deploy is in-place.** The daemon runs from the repo tree:
  user unit `/home/edible/.config/systemd/user/pare-daemon.service`
  (`WorkingDirectory=/mnt/secondary/projects/PARE`,
  `ExecStart=.../.venv/bin/python -m pare`), with a HOST-ONLY drop-in
  `pare-daemon.service.d/manager-token.conf`
  (`EnvironmentFile=/home/edible/.config/llama/token.env`) that is not in the
  repo — D-candidate. Repo-vs-deployed-tree drift therefore reduces to
  unit/drop-in + live process environment.
- Live daemon at audit start: pid 1560, started before this audit.
  Provenance check — CLOSED 2026-11-15 (re-verified that day, not copied):
  `ps -o pid,lstart,cmd -p 1560` still shows pid 1560, started
  Thu Nov 12 20:30:53 2026, `.venv/bin/python -m pare`. Since that start
  there are exactly 4 commits, all audit-docs (24fd0ee, ea9daa5,
  01f1a83, e742b73 — e742b73 touches only docs/audit/notes.md);
  `git -C /mnt/secondary/projects/PARE log --since='2026-11-12 20:30:53'
  -- pare/` is EMPTY, and `git status --short -- pare/` is empty (working
  tree clean in pare/). agent_core in the venv is 1.13.0
  (importlib.metadata.version), matching the pyproject.toml:11 pin
  (`agent_core @ git+https://github.com/EdibleTuber/agent_core.git@v1.13.0`);
  dist-info mtime 2026-11-07 23:37 — installed before the daemon started,
  unchanged since. Conclusion: the live process runs pare/ code identical
  to `959f247` (and to current HEAD e742b73 — no commit since the start
  touched pare/) with the pinned agent_core.
- agent_core 1.13.0 pinned AND installed in the repo venv (matches at start).
  agent_core is followed into as chain-context (PAL pattern), NOT inventoried —
  it has its own audit (wave 3).
- Inventory model: `Qwen3.6-35B-A3B-UD-IQ4_NL_XL` on the egpu slot
  (`127.0.0.1:11434`, manager token `~/.config/llama/manager-token`), same
  choice as PAL — keeps the orchestrating session's slot free.
- **Workers (wave 2, same order):** `pare-worker-kit` (shared contract package,
  4.8k lines) → `pare-static-mcp` (2.1k) → `pare-mitm-mcp` (2.1k) →
  `pare-frida-mcp` (2.8k) → `pare-hardware-mcp` (11.5k). All check out on this
  host under `/mnt/secondary/projects/`. PARE-side contracts (workers.yaml
  pins, timeouts, TUI `mcp_console.py`, smoke scripts) ARE in wave 1 scope.
- **Wave 3:** agent_core as its own audit (it is now the core machinery of
  both agents and has never been audited).
- **Known dead code (operator-confirmed, do not audit):** `apk_re_agents` —
  the 8 commented-out `workers.yaml` entries, the
  `/mnt/secondary/apk-re-agents` repo, and
  `tests/test_apk_re_agents_client.py` are traces of it. Removal is a
  post-audit cleanup candidate (X/W check: confirm the commented block still
  matches reality, nothing references the workers anymore).
- Known context, do not re-file: the agent_core discovery-cascade bug that
  disabled the apk_re_agents HTTP workers (workers.yaml NOTE 2026-05-30) is an
  agent_core issue, moot while the entries stay commented; the hardware
  `risk_overrides` pins are FORWARD-DECLARED and reported unchecked by
  `test_risk_overrides_coverage.py` because the hardware contract package is
  not in the venv (workers.yaml says installing it + adding the map entry is
  the point) — surface in findings as a known gap, not a fresh finding.

## Tooling

- `docs/audit/qwen/` — copied from PAL (`run_inventory.py` adapted:
  `code_files()` = pare/ + bench/ + scripts/; `config_files()` = pare/config.py
  + workers.yaml + .env.example + agent_core config from repo venv + deploy/**
  + bench units + installed user unit incl. drop-in; output names
  `<full_pass_name>__<slash_escaped_path>`), prompts verbatim (they are
  project-agnostic), `recover_fragments.py` + `derive_summaries.py` verbatim.
- p6 input surface measured ~30.8k chars (PAL's failed run was 93k) — one p6
  run should fit the 16k output cap; if it does not, re-run as subsets with
  `--p6-files`/`--p6-name` at 32k like PAL did.
- Live daemon env (`/proc/<pid>/environ`) is NOT a p6 input (NUL blob); the
  live-env drift check is by hand at synthesis.
- Probe 2026-11-14: `p1 --files config.py` OK (`{"none": true}`, verified
  plausible — no timeout/wait identifiers in the file).

## Run log

- 2026-11-14: tooling landed; probe OK; full run launched detached
  (setsid nohup stdbuf), pid 225081 at launch. 211 passes:
  42 substantive files × 5 + p6 (12-file p6 surface).
  Log: `/tmp/opencode/pare-audit-run.log` (kept/rejected lines are the
  `name: N kept, M rejected` lines). Output: `docs/audit/qwen/out/`.
  NOTE for future status checks: `pgrep -f run_inventory` self-matches the
  probing shell; check the log mtime or `ps -o etime -p <pid>` instead.
- 21:40: full run COMPLETE. 208/211 passes kept; 3 FAILED, all
  `finish_reason=length` at the 16k token cap — the claim-dense p5 files and
  p6, exactly PAL's failure mode:
  - `p5_claims__pare_agent` (57,539 chars at cap; agent.py 919 lines)
  - `p5_claims__pare_tui_app` (57,492 chars at cap; tui/app.py 944 lines)
  - `p6_config_surface` (46,832 chars at cap; 12 files, ~31k chars input)
- ~21:55: re-run launched detached (pid 235220), `--passes p5_claims
  p6_config_surface --files agent.py app.py --max-tokens 32768` (PAL used a
  32k cap for its claim-dense p5 and for p6 subsets). Log:
  `/tmp/opencode/pare-audit-rerun.log`.
  FALLBACKS if a pass still hits the 32k cap:
  - p5: split the file by line range — a wrapper in /tmp importing
    run_inventory and rendering halves, output names
    `p5_claims__pare_agent.1/.2` etc. NEVER split by editing the repo
    tree: the daemon runs in-place from it.
  - p6: `--p6-files`/`--p6-name` subsets (p6a: pare/config.py + agent_core
    config + .env.example + workers.yaml; p6b: deploy/** + bench units +
    user unit + drop-in), per-subset summaries merged by hand.
- 22:18: re-run results — BOTH p5 PASSES COMPLETE at 32k:
  - `p5_claims__pare_agent`: 250 kept, 103 rejected
  - `p5_claims__pare_tui_app`: 154 kept, 96 rejected
  - `p6_config_surface`: FAILED again at 32k (91,719 chars at cap) — the
    12-file surface exceeds it, PAL's original p6 failure mode.
  - NOTE for synthesis: the large p5 reject counts (103/96) likely contain
    field-per-line fragments — run `recover_fragments.py` on these two
    passes first; also check for multi-line-docstring p5 quotes in the
    rejects (PAL's promote_synthesis class, verify by hand).
- ~22:25: p6 SPLIT launched detached (bash wrapper pid 237826, && chain so
  if p6a exits non-zero p6b is SKIPPED — watcher fires early, re-run the
  missing subset alone):
  - `p6a_code` = pare/config.py + workers.yaml + .env.example + agent_core
    config (venv)
  - `p6b_units_deploy` = deploy/{arcticbase/README.md,
    arcticbase/docker-compose.override.yml, polkit/50-pare-poweroff.rules,
    systemd/pare-daemon.service} + bench/systemd/{kiosk,status}.service +
    installed user unit + manager-token drop-in
  Log: `/tmp/opencode/pare-audit-p6.log`, ends with `P6 SPLIT RUNS COMPLETE`.
  Summaries are per-subset — merge by hand at synthesis.
- 22:26: p6 split results:
  - `p6b_units_deploy`: CLEAN — 15 kept (9 occurrences + 6 summaries), 0 rejected,
    across 6 of the 8 files (deploy/arcticbase/README.md, polkit rule have no env
    keys — expected).
  - `p6a_code`: DEGENERATE — 1650 field-per-line fragments (all not_json) + 39
    bare JSON strings that slipped through the gate: `check_object` returns
    "summary" for ANY parsed JSON lacking line/quote, so bare strings pass
    (GATE LOOPHOLE — record in findings Inventory quality).
  - RECOVERY: wrote `/tmp/opencode/recover_p6.py` (generic p6 fragment
    recovery: builds the source map for the named files; appends keep AND
    summary rows — unlike recover_fragments.py which drops summaries and
    can't map p6 pass names). Result: 1650 fragments -> 185 objects
    (179 keep + 6 summary), 0 gate failures.
  - p6a coverage after recovery:
    - agent_core/config.py: 160 rows — COMPLETE and itself a FINDING:
      lines 94/95/97 are the generic dynamic reader
      (`env_name = f"{prefix}{f.name.upper()}"`); the model cited it for all
      23 PARE_* keys (role read_by_code). agent_core reads every PARE_* key
      by prefix+field name, not explicit os.getenv calls.
    - .env.example: 16 keys — file has 15 `^KEY` lines; ONE discrepancy to
      resolve at synthesis (dup row or missed line).
    - pare/config.py: only 3 rows (PARE_MODEL l30, PARE_APK_RE_AGENTS_URL
      l32, PARE_ARCTICBASE_URL l48) — UNDERCOVERED.
    - workers.yaml: ZERO rows — MISSED entirely (the trust anchor!).
  - CLEANUP INCIDENT (my error): an inline python script truncated
    p6a_code.jsonl while cleaning the 39 bare strings (opened 'w' before the
    read loop). Rebuilt from the untouched .rejects by re-running the
    recovery (idempotent, dedups). The 39 bare-string lines were lost in the
    process — they contained only file paths and literal config values (zero
    lead value; raw model output is not archived by runner design).
  - p6a_code.jsonl now = 185 dict rows only.
- ~22:50: `p6c_gapfill` launched (pid 239438): workers.yaml + pare/config.py
  only, 32k cap. Log `/tmp/opencode/pare-audit-p6c.log`.
  Fallback if it fragments:
  `/tmp/opencode/recover_p6.py p6c_gapfill /mnt/secondary/projects/PARE/workers.yaml /mnt/secondary/projects/PARE/pare/config.py`
- NOTE: `out/p6_config_surface.FAILED` (44 bytes, mtime 22:17) is STALE —
  leftover from the failed 32k full-surface run; superseded by
  p6a_code + p6b_units_deploy (+ p6c_gapfill). Renamed to
  `p6_config_surface.FAILED-superseded` — no .FAILED files remain.
- 22:43: p6c_gapfill landed: 14 kept (pare/config.py now FULLY covered:
  7 keys — PARE_MODEL, PARE_APK_RE_AGENTS_URL, PARE_ENABLE_APK_RE_AGENTS,
  PARE_WORKERS_YAML_PATH, PARE_AUDIT_DIR, PARE_PROJECT_MARKER,
  PARE_ARCTICBASE_URL — + 7 summaries), 7 rejected (all CORRECT gate
  behavior: model cited `return _load_base_config(...)` at L52; it is L53).
  workers.yaml: ZERO rows AGAIN — and this time it's verified CORRECT:
  grep shows workers.yaml contains no $KEY/${KEY} env references at all,
  and the p6 prompt only counts env-style keys. The YAML's structural keys
  (risk floors, pins, timeout floors) are out of p6's key definition —
  verify the trust anchor BY HAND at synthesis (it is the anchor; the
  reader-side contract is in p1–p5 leads over agent.py / commands/worker.py).
- Open points RESOLVED:
  - .env.example 16 rows = 15 live keys + 1 COMMENTED key
    (L12 `# PARE_SOCKET_PATH=/run/user/1000/pare.sock`), legitimately
    quoted. No dups. — bookkeeping correct; it closed the row-count
    question, not the surface question (D-candidate below, 2026-11-15).
  - p6c rejects all off-by-one line cites, correctly rejected.
- D-CANDIDATE (2026-11-15; RECORD ONLY — .env.example not edited):
  `.env.example` documents 15 of the 23 PARE_* keys the loader actually
  reads. `PAREConfig` subclasses `BaseConfig` (pare/config.py:16) and
  agent_core's loader reads EVERY dataclass field by prefix —
  agent_core/config.py:93-94, `for f in fields(config_cls): env_name =
  f"{prefix}{f.name.upper()}"` — so all 23 `fields(PAREConfig)` names are
  live env vars (list derived by running that field iteration against
  pare.config.PAREConfig and diffing it against .env.example, not copied).
  The eight not documented as live keys: PARE_ARCTICBASE_URL,
  PARE_AUDIT_DIR, PARE_CONTEXT_WINDOW_TOKENS, PARE_ENABLE_APK_RE_AGENTS,
  PARE_MANAGER_TOKEN, PARE_PROJECT_MARKER, PARE_SOCKET_PATH (commented
  only, L12), PARE_WORKERS_YAML_PATH. Two are load-bearing:
  - PARE_ARCTICBASE_URL — pare/config.py:44-48 documents its own failure
    mode: empty means "not configured" and the daemon "publishes nothing
    rather than defaulting to localhost — a default that is right for one
    deployment and wrong for every other one sends findings into a void
    that looks like success". An operator configuring from .env.example
    lands in exactly that void: there is no line to find.
  - PARE_MANAGER_TOKEN — agent_core/config.py:47 (field, repr=False),
    :98-102 (empty value coerced to None = no Authorization header);
    attached to every manager call by agent_core/runtime.py:105
    (InferenceClient) and :109 (RetrievalClient). Supplied only by the
    host-only drop-in (pare-daemon.service.d/manager-token.conf ->
    ~/.config/llama/token.env), which is not in the repo.
  Corroboration: the live daemon's environment (/proc/1560/environ,
  checked 2026-11-15) sets exactly two PARE_* keys — PARE_ARCTICBASE_URL
  and PARE_MANAGER_TOKEN. The two keys this deployment actually depends
  on are the two .env.example does not document.
- DE-DUP NOTE for synthesis: pare/config.py rows exist in BOTH p6a_code
  (3 rows) and p6c_gapfill (7 rows, superset, different quote styling).
  Treat p6c as authoritative for pare/config.py.
- INVENTORY COMPLETE (2026-11-14; counts STOPPED 2026-11-15 — cite the
  command, not a number). Structure: 426 .jsonl files = 213 data + 213
  rejects; 210 per-file outputs (37 of them finished 0-byte — recovered
  2026-11-15, see below) + 3 p6 subset outputs. Row/lead counts move with
  recoveries; the census is `docs/audit/qwen/census.py out` (committed:
  outputs / rows / leads / none / EMPTY_outputs + reject-reason
  breakdown; exit 1 while any output is 0-byte). Measured 2026-11-15:
  post-recovery rows=2273 leads=2184 none=89 EMPTY_outputs=0; pre-recovery
  rows=1792 leads=1703 none=89 EMPTY_outputs=37.
  LABELLING SLIP (record; moot now): the original "grand total: 1703 rows"
  sat beside components summing to 1,792 (1,489 per-file kept leads +
  89 none-rows + 214 p6 rows) — 1,703 is the non-`none` row count (leads),
  not the row total.
  - egpu slot state — CORRECTED 2026-11-15: what was true is "no
    inventory REQUESTS in flight" (the run was done) — NOT "no model
    resident". The manager (queried 2026-11-15, 127.0.0.1:11434
    /v1/models with Bearer token) reports the inventory model RESIDENT on
    its home slot: Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded_on=["egpu"] (PARE's
    requests target it — pare/config.py:24-29). `loaded_on` is the
    residency field: the same query showed all three states at once
    (["egpu"], ["main"], []). The false "egpu slot is now FREE" also lives
    in commit e742b73's subject line; history is not rewritten — this
    entry is the correction. Synthesis step 2 is consistent with the true
    statement: reviewer-egpu needs a loaded, idle model, and that is what
    the slot holds; the standing rule "never while another model request
    is in flight" is what keeps it single-booked.
- p5 reject check: p5_claims__pare_agent and p5_claims__pare_tui_app have NO
  not_json rejects — all 103/96 rejects are quote_mismatch (multi-line
  docstring quotes failing the single-line substring gate). Manual review
  class at synthesis (rejects files are the evidence).
  CORRECTION (2026-11-15): this check sampled exactly the two passes that
  were re-run at 32k, and it was generalized to "p5 reject files contain
  NO not_json fragments" in Inventory quality. Measured truth (all 213
  reject files, 2026-11-15): 7,521 not_json fragments in total; p6a_code
  holds 1,650; the other 5,871 sit in 38 passes — the 37 that finished
  0-byte (29 p5_claims, 6 p4_external_effects, 2 p2_exceptions_tasks;
  holding 5,870 of the fragments) plus p3_state_writes__scripts_check_
  arcticbase_md_escaping, which kept rows and held 1. The sample was
  unrepresentative BECAUSE of the re-run: a clean 32k re-run looks
  identical to a pass that never fragmented, so a kept-count sample cannot
  distinguish them. Next wave: check every pass's kept-count, not a
  sample. Standing invariant: **no pass may finish with a 0-byte .jsonl** —
  the cheap check that would have caught this on day one; census.py
  enforces it (exit 1 lists every empty output).

- 2026-11-15 (audit-tooling repair round — scope: tooling + ledger only,
  no product code): runner defects fixed TDD (docs/audit/qwen/
  test_run_inventory.py, 12/12 green — see Inventory quality);
  recover_fragments.py run for real on out/: +481 rows across the 37
  empty passes (p2 13, p4 49, p5 419; p6a_code untouched by design —
  source_for() can't map p6 names, its 185 rows came from recover_p6.py);
  census.py committed; hand-check of 10 recovered rows vs source: 9 sane,
  1 evidence off-by-one (recorded in Inventory quality).
  RESCUE: /tmp/opencode/recover_p6.py copied VERBATIM into
  docs/audit/qwen/recover_p6.py and committed — it is the only thing that
  can reproduce p6a's 185 rows (the four run logs live beside it in /tmp,
  not rescued). It carries hardcoded host paths (sys.path.insert and
  out_dir both /mnt/secondary/projects/PARE/...) — noted, not fixed:
  this is a rescue of an artifact, not a port.
  DURABILITY NOTE (flagged, NOT decided — operator call): out/ is
  gitignored (docs/audit/qwen/.gitignore line 1) and untracked, and raw
  model output is not archived by runner design (only parsed keep/reject
  rows are kept); the cleanup incident above already destroyed 39 rows
  that existed only in raw output. Whether out/ stays ignored is an open
  operator decision.

- 2026-11-19: dispatch 16/52 closed — scripts/live_worker_lifecycle.py
  (71 leads: p1:1 + p2:3 + p3:39 + p4:14 + p5:14, single task 1/1).
  One foreground reviewer-egpu (Qwen3.6 on the idle egpu slot, checked
  before dispatch); subagent RETURN: 0 confirmed, 71 ruled out, p5
  10/0/4 — matched the measured input (no miscount, the first clean
  p5 RETURN since dispatch 10). Write tool DENIED (4th denied write of
  the audit) → synthesis persisted the report itself:
  docs/audit/qwen/verified/scripts_live_worker_lifecycle.1.verified.md
  (added the p5 Ruled-out lines the subagent covered only in Notes,
  recorded the cross-file resolutions). Synthesis re-adjudication
  (own ranged reads over all 171 lines + cross-file targets): all 71
  rulings hold, no flips; mechanical quote check 71/71. p5:28/p5:4/
  p5:76/p5:30 resolved TRUE cross-file (audit.py:28; workers.yaml:79;
  manager.py:152; three successful loads :85/:123/:127); p5:58's
  "hardware not declared" is STALE (workers.yaml:115 now declares it,
  networked streamable_http — unusable locally, ghost stand-in
  correct). Rejects: 180 not_json fragments → 14 exact dups of the
  kept set + 6 gate failures (new sub-flavor: dropped leading `\n` in
  `print("\n<n>. …")` strings). p4 kind-mislabels #5–#7 recorded.
  State files updated (findings.md Status/Not-yet-covered/
  Ruled-out/Inventory-quality/checklist — the Status counters had been
  left one dispatch behind by the dispatch 15 close; established_
  context.md; this entry). Gate: pytest --collect-only -q = 670
  (including the 15 docs/audit/qwen/test_run_inventory.py gate
  tests). Commit: audit docs only (the 4 files); the 4 untracked
  leftovers (docs/superpowers/plans/2026-10-06-artifact-wiring-p4.md,
  mutants-task-3-and-1.yaml, mutations-task-5.yaml, test-write.txt)
  stay untracked; out/ stays gitignored. Tally: 16 of 52 closed;
  fully adjudicated files now 6 (pare/agent.py A1; pare/tui/app.py
  zero; pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1; scripts/live_worker_lifecycle.
  py zero). Next dispatch 17/52: bench/status_server.py (68 leads);
  re-check the egpu slot first (Qwen3.6 may now be idle/unloaded
  after the subagent finished).

- 2026-11-19: dispatch 17/52 closed — bench/status_server.py (68 leads:
  p1:8 + p2:17 + p4:9 + p5:34, single task 1/1; p3 = {"none": true}).
  One foreground reviewer-egpu (egpu slot checked before dispatch; no
  other model request in flight). Subagent RETURN: F1 confirmed (its
  report F1), F2/F3 label observations, "Ruled out: 65" (internally
  inconsistent with its own 3 findings — 66 is correct), p5 26/5/0
  (sums to 31, not 34 — 8th recorded RETURN miscount). Write tool
  DENIED (5th denied write of the audit) → synthesis persisted the
  report itself:
  docs/audit/qwen/verified/bench_status_server.1.verified.md.
  Synthesis re-adjudication (own ranged reads over all cited regions,
  including the stdlib escape path at /usr/lib/python3.12): 1 finding —
  Q2 [Q][Low] (the subagent's F1, corrected and widened):
  probe_heartbeat's second fetch :186 and the payload parse sites
  :180–:191 sit outside every try (the try at :170 covers only :171);
  a transport failure or malformed payload there raises URLError /
  TimeoutError / JSONDecodeError / KeyError / TypeError / ValueError —
  none a ProbeError — escaping collect's per-probe `except ProbeError`
  (:363/:371/:379/:386) and the unguarded `collect(...)` in do_GET
  (:585–586) to the stdlib: NO HTTP response (non-TimeoutError →
  socketserver handle_error traceback to stderr; body-read TimeoutError
  → handle_one_request's except-TimeoutError log-only, log_message
  no-op :620–621). Kiosk consequence: fetch('/status.json') :453
  rejects → catch :487–494 paints "LOCAL STATUS SERVICE NOT ANSWERING
  (pare-bench-status)" :491–492 — misattributing a remote transient or
  a malformed heartbeat payload to local-service death (inverts the
  page's docstring :5–10 distinction). Only the per-request thread dies
  (ThreadingHTTPServer :644; 10 s poll :527 recovers); no data loss;
  same class as A1/A2/Q1. Corrections to the RETURN: (1) "sends a
  generic 500" → NO response is sent (a 500 would at least have been an
  answer); (2) region widened :186 → :180–:191; (3) F2 ("p1 on_expiry
  claims misleading") and F3 ("p4 failure_handled_here misattributes
  handling") demoted to Notes — meta-observations about the inventory
  pass's labels, not code findings (the p4:186 `failure_handled_here:
  "yes"` IS a mislabel and is absorbed into Q2). p5 measured over the
  kept jsonl (canonical): 29 consistent / 5 cannot_tell / 0
  contradicted; the 5 cannot_tell: p5:554/p5:557 browser/HTTP-spec
  Origin behavior (the origin == ALLOWED_ORIGIN check :560 is
  consistent), p5:558 design intent (both units run as `pare` — kiosk
  unit User=pare :37), p5:577 cross-project ArcticBase claim
  (corroborated in-repo by the kiosk unit comment :62–64 citing §8.3),
  p5:578 corroborated by the kiosk unit's --incognito flag :67.
  Rejects: 9 rows, all quote_mismatch; the row-16 "There are five
  probe candidates." (verdict "contradicted" vs the 4-element
  PROBE_ORDER :46) is a FALSE within-file-boundary contradiction —
  resolved by spec §10 (arcticbase-artifacts-design.md:487–490: five
  diagnostic categories — tailnet, ArcticBase, daemon, worker, drive —
  not five probes); not a lead; the p1/p2/p3/p4 rejects files are
  empty. 66 leads ruled out (p1 7 of 8, p2 17/17 part A by design, p4
  8 of 9, p5 34). No test pins :186 (tests/test_bench_status.py
  `_hb_fetch` :147–155 never raises on the content URL; the sibling pin
  :118–122 covers probe_arcticbase only). PROBE_TIMEOUT=3.0 rationale
  (:56) not re-filed (design note). Pure-stdlib synchronous file on the
  Pi — live-process checks N/A. Mechanical quote check at dispatch
  time: 68/68 hits, 0 mismatches. State files updated (findings.md
  Status/Q-table/Ruled-out/Not-yet-covered/checklist;
  established_context.md; this entry). Gate: pytest --collect-only -q
  = 670 (including the 15 docs/audit/qwen/test_run_inventory.py gate
  tests). Commit: audit docs only (the 4 files); the 4 untracked
  leftovers (docs/superpowers/plans/2026-10-06-artifact-wiring-p4.md,
  mutants-task-3-and-1.yaml, mutations-task-5.yaml, test-write.txt)
  stay untracked; out/ stays gitignored. Tally: 17 of 52 closed; fully
  adjudicated files now 7 (pare/agent.py A1; pare/tui/app.py zero;
  pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1; scripts/live_worker_lifecycle.
  py zero; bench/status_server.py Q2). Next dispatch 18/52:
  pare/tui/panes/base.py (56 leads); re-check the egpu slot first.
- 2026-11-19: dispatch 18/52 closed — pare/tui/panes/base.py (56
  leads: p1:11 + p2:4 + p3:28 + p5:13, single task 1/1; p4 =
  {"none": true}). One foreground reviewer-egpu (egpu slot re-verified
  immediately before dispatch: Qwen3.6-35B-A3B-UD-IQ4_NL_XL
  loaded_on=["egpu"], Qwen3.8-27B-UD-Q6_K loaded_on=["main"], no third
  model loaded — correct state). Pre-dispatch: the 612 p5-rejects
  fragments reconstructed via recover_fragments.py (612 fragments → 68
  objects → 13 EXACT duplicates of the 13 kept rows + 55 gate
  failures; all 55 verified as the known line-split artifact class —
  quotes genuine, within ≤7-line spans, line numbers point elsewhere;
  zero new or lost leads, p5 count of 13 confirmed). Mechanical quote
  check over all 56 kept leads: 56/56 hits, 0 mismatches (whitespace-
  normalized single-line exact match or ≤7-line span containment).
  Subagent RETURN: 0 CONFIRMED, all 56 ruled out, p5 measured over the
  kept jsonl = 13 consistent / 0 cannot_tell / 0 contradicted — RETURN
  matched exactly, NO miscount this dispatch (8th recorded miscount
  tally unchanged). Write tool DENIED (6th denied write of the audit —
  6 denied vs 2 non-denied) → synthesis persisted the returned report
  content after spot-checks (own full read of all 284 lines of
  base.py at session start covers every ruled-out ruling):
  docs/audit/qwen/verified/pare_tui_panes_base.1.verified.md.
  Synthesis re-adjudication: 0 CONFIRMEDs to re-adjudicate; all 56
  ruled-out rulings hold — no flips. base.py is FILE COMPLETE with
  zero findings. Notable report content: 7 of the 11 p1 leads are
  mislabeled "timeout" (they are _reschedule/set_interval timer setup
  :113/:155/:162/:176/:197 or constructor defaults :67–:68); the 4
  "event_wait" p1 leads are awaits wrapped in try/except
  (:108→:107–112, :116 pass-through wrapped by callers :107/:190,
  :129→:128–132, :191→:190–195); all 3 `except Exception` are
  deliberate spec-I3 design (docstrings :103–105/:121–126/:185–189);
  `except ValueError` :282 is the defensive focus fallback in
  _cycle_focus; all 28 p3 writes are event-loop safe. State files
  updated (findings.md Status/Ruled-out/Not-yet-covered/checklist;
  established_context.md; this entry). Gate: pytest --collect-only -q
  = 670 (including the 15 docs/audit/qwen/test_run_inventory.py gate
  tests). Commit: audit docs only (findings.md, notes.md,
  established_context.md, pare_tui_panes_base.1.verified.md); the 4
  untracked leftovers (docs/superpowers/plans/2026-10-06-artifact-
  wiring-p4.md, mutants-task-3-and-1.yaml, mutations-task-5.yaml,
  test-write.txt) stay untracked; out/ stays gitignored. Tally: 18 of
  52 closed; fully adjudicated files now 8 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero; scripts/smoke_worker_commands.py
  Q1; scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero). Next dispatch 19/52:
  pare/commands/health.py (50 leads: p1:3 + p2:5 + p4:2 + p5:40 — HAS
  p4 leads; include the p4 schema in the brief); re-check the egpu
  slot first.
- 2026-11-19: dispatch 19/52 closed — pare/commands/health.py (50
  leads: p1:3 + p2:5 + p4:2 + p5:40, single task 1/1; p3 =
  {"none": true}). One foreground reviewer-egpu (egpu slot re-verified
  immediately before dispatch: expected only the two Qwen models
  loaded; a THIRD model observed — gemma-4-26b-a4b-it-q4_k_m present
  but loaded_on=[] (idle, never loaded) — inventory deviation,
  flagged for close-out, proceeded). Pre-dispatch: mechanical quote
  check over all 50 kept leads: 50/50 hits, 0 mismatches (whitespace-
  normalized single-line exact match or ≤7-line span containment;
  script at /tmp/opencode/pare-audit/quote_check_health19.py).
  Subagent RETURN: 1 CONFIRMED (W1) + all 49 others ruled out; p5
  measured over the kept jsonl = 23 consistent / 17 cannot_tell / 0
  contradicted — RETURN matched exactly, NO miscount this dispatch
  (8th recorded miscount tally unchanged). Write tool DENIED (7th
  denied write of the audit — 7 denied vs 2 non-denied) → synthesis
  persisted the returned report content after spot-checks (own full
  re-reads this session: health.py all 188 lines, arcticbase.py all
  213, project_slug.py all 148, plus all 5 lead jsonls + the p5
  rejects): docs/audit/qwen/verified/pare_commands_health.1.verified.
  md. W1 [W][Low] CONFIRMED and filed (FIRST W of the audit): the
  :63 comment "cannot happens given the guard above" on
  except NotConfigured is false — a slash-only URL (e.g. "///")
  passes the :55 falsy guard; ArcticBaseClient.__init__
  (arcticbase.py:70–74) does (base_url or "").rstrip("/") at :72 with
  no raise (client built at health.py:59, OUTSIDE the :60 try); _api
  (arcticbase.py:78–86) then raises NotConfigured from inside
  client.health (health.py:61, INSIDE the :60–73 try) → caught by the
  :63 handler, informative line :64, no crash. Impact: misleading
  comment only. Except ordering verified correct (child :63 before
  parent :65; NotConfigured ⊂ ArcticBaseError, arcticbase.py:49/:45).
  Derived from p5 row 10 (within-file "consistent" vs :55 — true and
  incomplete — overturned by chain-following into arcticbase.py).
  Stands against the dispatch-14 precedent (that F1 was flipped as
  speculative future drift; W1 asserts "cannot happen" of PRESENT
  code, falsified by a concrete input). Synthesis corrections to the
  report (2): (1) subagent p2-A:63 text "Dead code (guard at :55)"
  contradicted W1 → corrected to "defensive handler for a
  near-impossible state; informative, not silent"; (2) p2-A:94 cite:
  ProjectSlugError is at project_slug.py:45 — :49 is the
  NoProjectError subclass (raised at project_slug.py:145–148).
  Notable rulings: p4:93 Path.home() — env lookup, no I/O, no
  external effect; only theoretical raise (HOME unset AND no pwd
  entry → RuntimeError) unreachable in the daemon context (systemd
  user service — user manager sets HOME;
  deploy/systemd/pare-daemon.service has no HOME env line) and would
  not be caught anyway (:90–98 except is ProjectSlugError-specific);
  the row's failure_handled_here: "no" is a p4 kind-mislabel of a
  non-effect. p5 rejects: 2 rows, both quote_mismatch docstring-tail
  artifacts (`beating."""` src :51; `away from the bench."""` src
  :84) — both claim families covered by kept rows (the :51 row's
  three-separable-facts claim kept at :49/:50 consistent; the :84
  row's claim kept at :83 cannot_tell) — no lost leads. EV-134
  (p5:133): evidence_line 134 vs quoted text at :133 (one line off;
  already in Inventory quality above) — lead sound, noted in report.
  Corroboration re-verified this session: no worker-side bench_status
  tool in the repo — the only component is the Pi-local status server
  bench/status_server.py (dispatch 17); tests/test_health_arcticbase.
  py:107 only pins health.py's "needs the worker's own bench_status
  tool" wording. established_context Confirmed-findings: W1 appended
  after A2 (pattern: Q1/Q2 were skipped there — no backfill this
  dispatch); no p3 leads, nothing to backfill. State files updated
  (findings.md Status/W table/Ruled-out/Not-yet-covered/checklist;
  established_context.md; this entry). Gate: pytest --collect-only -q
  = 670 (including the 15 docs/audit/qwen/test_run_inventory.py gate
  tests). Commit: audit docs only (findings.md, notes.md,
  established_context.md, pare_commands_health.1.verified.md); the 4
  untracked leftovers (docs/superpowers/plans/2026-10-06-artifact-
  wiring-p4.md, mutants-task-3-and-1.yaml, mutations-task-5.yaml,
  test-write.txt) stay untracked; out/ stays gitignored. Tally: 19 of
  52 closed; fully adjudicated files now 9 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero; scripts/smoke_worker_commands.py
  Q1; scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1). Next
  dispatch 20/52: pare/project_slug.py (49 leads: p2:2 + p4:4 +
  p5:43 — HAS p4 leads; include the p4 schema in the brief); re-check
  the egpu slot first (expect only the two Qwen models loaded; gemma
  currently present but unloaded).
- 2026-11-20: dispatch 20/52 closed — pare/project_slug.py (49 leads:
  p2:2 + p4:4 + p5:43, single task 1/1; p1 = p3 = {"none": true}).
  One foreground reviewer-egpu. Pre-dispatch: egpu slot re-checked —
  gemma-4-26b-a4b-it-q4_k_m STILL present, loaded_on=[] (idle, never
  loaded) — the dispatch-19 inventory deviation persists (expected-gone
  did not materialize); proceeded per the dispatch-19 precedent (the
  slot has the loaded Qwen models reviewer-egpu needs; gemma occupies
  no GPU), recorded here for close-out. Mechanical quote check over all
  49 kept leads: 49/49 hits, 0 mismatches (script at
  /tmp/opencode/pare-audit/quote_check_slug20.py). Subagent RETURN:
  Confirmed: none; "Ruled out: 6" — the 9th recorded RETURN miscount
  (it counted only the 6 non-p5 leads; the report's Ruled-out section
  covers all 49); p5 verdicts 32/0/11 matched the mechanical
  measurement exactly (no verdict miscount — standing count rule
  holds). Report written by the subagent itself (3rd non-denied write
  of the audit — 7 denied vs 3 non-denied):
  docs/audit/qwen/verified/pare_project_slug.1.verified.md.
  Synthesis re-adjudication (own full re-reads: project_slug.py all 148
  lines, agent_core/capture/project.py all 20 lines, mechanical
  re-runs of the Python-semantics claims; no flips, no CONFIRMEDs to
  re-adjudicate): all 49 ruled out — 0 findings. p5 (43) measured over
  the kept jsonl (canonical): 32 consistent / 11 cannot_tell / 0
  contradicted. Resolutions: (a) p5:3 (source :15) + p5:41 (source
  :133) resolved TRUE cross-file — agent_core/capture/project.py's
  resolve_capture_db walk (project.py:14–16) is shape-identical to
  project_slug.py:140–142 AND the fallback IS a per-launch path under
  xdg_state keyed by channel_id (project.py:9–10, :19) — cross-file
  confirms the in-file-consistent rows 42/43 ($HOME ceiling,
  filesystem-root stop) + the docstring "always resolve to the same
  project"; (b) p5:8/10/11 (source :31/:33/:35) Python semantics
  mechanically verified TRUE (unanchored re.match accepts
  "proj/../../etc"; "evil\n" passes $ not \Z; IGNORECASE [a-z] matches
  U+212A and U+0130); (c) 6 cannot_tell remain, all external (source
  :16 workbench consequence; :36 ArcticBase byte-level rule — the
  external backend codebase; :69 shared-workbench consequence; :79
  ArcticBase publish-time reject; :120/:121 repaired-slug /
  wrong-project consequences). W1's corrected project_slug cites
  re-verified intact (ProjectSlugError :45, NoProjectError :49/:50,
  raised :145–148). p5 rejects: 2 rows, both quote_mismatch
  docstring-tail (source :134–135; claim families covered by kept rows
  41–43 + the in-file substance — not lost leads); p1/p2/p3/p4 rejects
  empty. State files updated (findings.md Status + citation-base HEAD
  cd6a124→51b9548 + Ruled-out + Not-yet-covered + checklist;
  established_context.md; this entry). Gate: pytest --collect-only -q
  = 670. Commit: audit docs only (findings.md, notes.md,
  established_context.md, pare_project_slug.1.verified.md); the 4
  untracked leftovers stay untracked; out/ stays gitignored. Tally: 20
  of 52 closed; fully adjudicated files now 10 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero; scripts/smoke_worker_commands.py
  Q1; scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero). Next dispatch 21/52: pare/arcticbase.py
  (47 leads: p1:3 + p2:2 + p4:12 + p5:30, single task) — W1's
  mechanism is this file (:72 no-raise rstrip + :79–85 `_api` raise);
  established_context now also records agent_core/capture/project.py
  as fully adjudicated (per-launch fallback keyed by channel_id).
- 2026-11-20: dispatch 21/52 closed — pare/arcticbase.py (47 leads:
  p1:3 + p2:2 + p4:12 + p5:30, single task 1/1; p3 = {"none": true}).
  One foreground reviewer-egpu. Pre-dispatch: the first dispatch-21
  issue was aborted before/at send (the user asked to check on the
  agent — verified: no report on disk, git clean at 66c69a7, no live
  subagent session; nothing had run); re-issued the same brief. egpu
  slot re-checked: gemma-4-26b-a4b-it-q4_k_m still present,
  loaded_on=[] (Qwen3.6-35B on egpu, Qwen3.8-27B on main) — proceeded
  per the dispatch-19 precedent, deviation persists (3rd recorded
  occurrence), recorded here. Mechanical quote check over all 47 kept
  leads: 47/47 hits, 0 mismatches (script at
  /tmp/opencode/pare-audit/quote_check_arcticbase21.py; 4 offset
  warnings on the repeated line `status, raw = self._request(` are
  matcher false-positives — the line genuinely repeats at
  :105/:120/:155/:163/:187/:195). Subagent RETURN: Confirmed: none;
  "Ruled out: 47" (no total miscount this time); p5 verdicts 30/0/0
  matched the mechanical measurement exactly (no verdict miscount).
  Write DENIED — 8th denied of the audit (8 denied vs 3 non-denied):
  report returned in the final message and persisted by synthesis
  after spot-checks to
  docs/audit/qwen/verified/pare_arcticbase.1.verified.md.
  Synthesis re-adjudication (own full re-read of all 213 lines +
  targeted spot-checks: p5:1, p5:2–6 group, p5:14, p5:28, p5:29–30,
  the p4:6–12 group, p2:1/p4:4, p4:1 — all hold; 0 CONFIRMEDs to
  re-adjudicate; no flips): all 47 ruled out — 0 findings.
  Highlights: p1:71 constructor default (the dispatch-18 base.py
  class; the row's on_expiry "not caught in this function" is a label
  artifact — expiry is handled by this file's own :99 except), p1:99
  except-line mislabeled kind "timeout", p4:1 `_URL_ENV` constant
  assignment mislabeled env_read (the file never reads os.environ —
  the constant appears only in the :84 error-message string — p4
  kind-mislabel instance #8), the single network effect (urlopen
  :94) guarded at :93–100 with every in-file caller converting an
  unexpected status to PublishFailed. W1's mechanism (:72 no-raise
  rstrip + :79–85 `_api` raise) judged as W1, not re-filed. p5 (30)
  measured over the kept jsonl (canonical): 30 consistent /
  0 contradicted / 0 cannot_tell. p5 rejects: 7 rows, all
  quote_mismatch docstring fragments (module docstring :9 ×1, :15 ×1,
  :23 ×4; publish_report docstring tail :205 ×1) — not lost leads
  (families covered by kept rows / verified in code at the :131
  allowlist + the :138–145 pre-write check + the hardcoded kinds
  :207/:212–213 / external objects.py cap lines — cannot_tell from
  this repo); p1/p2/p3/p4 rejects empty. Brief deviation:
  established_context.md carried in condensed form (all per-file
  rulings present, abridged) rather than the full 1571 lines —
  dispatch unaffected (0 CONFIRMEDs, no re-litigated rulings, all
  spot-checks hold); recorded for the record. State files updated
  (findings.md Status + citation-base HEAD 51b9548→66c69a7 +
  Ruled-out + checklist; established_context.md; this entry). Gate:
  pytest --collect-only -q = 670. Commit: audit docs only (findings.md,
  notes.md, established_context.md, pare_arcticbase.1.verified.md); the
  4 untracked leftovers stay untracked; out/ stays gitignored. Tally:
  21 of 52 closed; fully adjudicated files now 11 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero; scripts/smoke_worker_commands.py
  Q1; scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero). Next dispatch
  22/52: scripts/smoke_networked_frida.py (47 leads: p1:3 + p2:2 +
  p3:21 + p4:11 + p5:10 — HAS p3 leads; include the p3 schema in the
  brief).
- 2026-11-20: dispatch 22/52 closed — scripts/smoke_networked_frida.py
  (47 leads: p1:3 + p2:2 + p3:21 + p4:11 + p5:10, single task 1/1).
  One foreground reviewer-egpu. The first TWO issues of this
  dispatch were aborted ("Tool execution interrupted: subagent")
  and delivered nothing; post-abort diagnosis from opencode.db:
  NO child session was ever created — the stalls were this
  synthesis session's own ~20-minute brief streams (19 min and
  17.5 min) carrying the then-1652-line established_context.md
  verbatim as tool-call arguments from a bloated context; both
  dispatch messages hit finish=length at the 32k output cap
  (32768 n-predict), and tool calls execute only at stream end —
  the user interrupted at the moment each tool call began. At
  re-issue the egpu slot was verified healthy (P40 server up,
  Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded, /health 200 in <1 ms, GPU
  idle). Third issue used a carry-BY-REFERENCE for the
  established context: the brief instructs the reviewer to read
  docs/audit/qwen/verified/established_context.md in full and
  verify wc -l = 1652 before adjudicating — USER-APPROVED
  2026-11-20; the content reaching the reviewer is the same full
  file verbatim, only the transport differs (its own read vs
  brief text); recorded as a template deviation, distinct from
  dispatch-21's condensed carry (no content abridged). egpu slot
  note: gemma-4-26b-a4b-it-q4_k_m no longer appears in the model
  list at all (previously present with loaded_on=[]);
  reviewer-egpu is pinned to Qwen3.6-35B-A3B-UD-IQ4_NL_XL, which
  is loaded and serving — 4th recorded occurrence of the slot
  deviation, no impact. Pre-dispatch mechanical quote check:
  47/47 hits, 0 mismatches (script
  /tmp/opencode/pare-audit/quote_check_smoke_net_frida22.py; 2
  offset warnings on the repeated line `failures += not ok(` are
  matcher false-positives — the line repeats at 15 sites).
  Rejects characterized pre-dispatch: p1/p2/p3 empty (0 bytes);
  p4 99 fragments = 11 exact dups of kept p4 leads (src lines
  52/58/61/71/91/102/132/155/167/178/188); p5 126 fragments =
  10 dups + 4 quote-gate failures (multi-line spans: the :6–7
  docstring, two :104–106 pseudo-device comment variants, the
  :190–191 print variant) — all in regions covered by kept leads
  (p5:5/6, p5:105, p5:191); no lost leads, canonical kept set
  stays 47. Subagent RETURN: F1 [Q][Low] the :134 broad except
  in the poll loop (leads p2-A:134, p4:132); "Ruled out: 32"
  (miscount — see below); p5 verdicts consistent=5
  contradicted=0 cannot_tell=5 matched the mechanical
  measurement over the kept jsonl exactly (no verdict
  miscount); 2 p4 kind mislabels (p4:52 "http" on the WorkerSpec
  constructor — zero I/O; p4:61 "file_write" on constructor
  argument passing — AuditLog is a sanctioned effect anyway).
  Write NOT denied — 4th non-denied write (8 denied vs 4
  non-denied): report on disk at
  docs/audit/qwen/verified/scripts_smoke_networked_frida.1.verified.md.
  Synthesis re-adjudication (own ranged reads :45–80 and
  :125–203 + spot-checks: p1:53/63/167, p2-A:168,
  p4:52/58/61/71/167, p4:155/178/188, p5 consistent sample
  p5:5/6/123/142/147, cannot_tell sample p5:86/105/125/191 —
  all hold; F1 re-confirmed: :134 `except Exception:` → :135
  `errors += 1` only, no logging, counter reported at
  :140–141/:151 — QoL not a bug, [Q][Low] stands; no flips): Q3
  filed, 45 ruled out. Mechanical coverage check over the
  report: all 47 jsonl leads cited (47/47, none missing or
  extra) — so RETURN "Ruled out: 32" is the 10th recorded RETURN
  miscount (actual ruled out: 45; the report covers all 47). One
  report fix by synthesis: the title line was missing "p4" in the
  pass list. p5:191 "keeps running" half resolved cross-file by
  synthesis (agent_core/workers/manager.py:545–557 — unload =
  local state removal + client-side pool.disconnect; the timeout
  error itself concedes "its process may still be running");
  "attachments survive" remains cannot_tell (the remote frida
  worker's disconnect cleanup — outside the audit tree);
  p5:86/105/108/125 remain cannot_tell (empirical/external).
  State files updated (findings.md Status 21→22 + citation-base
  HEAD 66c69a7→2758190 + Q3 row + Ruled-out bullet +
  Not-yet-covered 32→30 with the dropped "pare/arcticbase.py
  complete" line restored + checklist; established_context.md;
  this entry). Gate: pytest --collect-only -q = 670. Commit:
  audit docs only (findings.md, notes.md, established_context.md,
  scripts_smoke_networked_frida.1.verified.md); the 4 untracked
  leftovers stay untracked; out/ stays gitignored. Tally: 22 of
  52 closed; fully adjudicated files now 12 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1;
  scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero;
  scripts/smoke_networked_frida.py Q3). Next dispatch 23/52:
  pare/capture_store.py (43 leads: p2:3 + p3:11 + p4:11 + p5:18
  — HAS p3 leads; include the p3 schema in the brief).
- 2026-11-20: dispatch 23/52 closed — pare/capture_store.py (43
  leads: p2:3 + p3:11 + p4:11 + p5:18, single task 1/1; p1 =
  {"none": true}). One foreground reviewer-egpu.
  Carry-BY-REFERENCE deviation again: the brief instructs the
  reviewer to read
  docs/audit/qwen/verified/established_context.md in full and
  verify wc -l = 1767 before adjudicating (user-approved deviation
  since dispatch 22; 1767 verified exactly at dispatch). egpu slot
  check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded_on=["egpu"],
  Qwen3.8-27B on main; gemma-4-26b-a4b-it-q4_k_m RE-APPEARED in the
  model list with loaded_on=[] (dispatch 22 had recorded it as gone
  from the list entirely) — recurrence recorded, no impact
  (reviewer-egpu is pinned to the loaded Qwen3.6). Pre-dispatch
  mechanical quote check over all 43 kept leads: 43/43 hits, 0
  mismatches (script at
  /tmp/opencode/pare-audit/quote_check_capture23.py; 1 offset WARN
  on the repeated `except Exception:` line is a matcher
  false-positive — the line genuinely repeats at :70 and :134).
  Rejects characterized pre-dispatch: p1 = {"none": true}; p4 99
  fragments = 11 exact dups of kept p4 leads (all 11); p5 288
  fragments = 32 objects = 18 exact dups + 14 gate failures, all
  the known line-split docstring artifact class (spans at source
  :7, :43, :110–119; claim families covered by kept leads) — no
  lost leads; recover_fragments.py appended 0, the canonical kept
  set stays 43. Subagent RETURN: Confirmed: none; "Ruled out: 39"
  = 11th recorded RETURN miscount (the report covers all 43; its
  own formula 3+11+11+14+2+9 does not even sum to 39); p5 verdicts
  16/0/2 matched the mechanical measurement over the kept jsonl
  exactly (no verdict miscount). Write DENIED — 9th denied of the
  audit (9 denied vs 4 non-denied): report returned in the final
  message and persisted by synthesis after spot-checks to
  docs/audit/qwen/verified/pare_capture_store.1.verified.md
  (p5 Ruled-out labels normalized to row indices, 6 duplicate lines
  merged, and two blemishes corrected: the p4:64 reason wrongly
  claimed the :66 try guards the :64 open, and the Notes line
  overclaimed a consistent p4 kind over-label — kinds are mostly
  accurate here, the only stretch being p4:87). Synthesis
  re-adjudication (own reads: all 136 lines of capture_store.py +
  agent_core/capture/store.py :65–115/:140–155/:185–215 +
  agent.py:380–390/:468–485/:505–512; spot-checks p2-A:134,
  p4:125, p5:4, p5:9, p5:14 — all hold; 0 CONFIRMEDs to
  re-adjudicate; no flips): all 43 ruled out — 0 findings.
  Highlights: the 136-line manager is synchronous except
  write_async (no awaits in any p3 region); the :64
  CaptureStore.open sits OUTSIDE the :66 try (which covers only
  gitignore/lock), so a failure raises loudly with nothing opened
  — nothing leaks; :124–125 = enqueue (store.py:192) +
  await-commit (store.get, store.py:211), failure propagates to
  _pane_activity_worker's except Exception → counter +
  logger.exception (agent.py:472–483); close_all (p2-A:134) is
  called only from ashutdown's finally (agent.py:383–386) and the
  flock releases at process exit. The two p5 cannot_tells resolved
  TRUE cross-file via agent_core/capture/store.py: p5:4 (per-store
  writer thread + own sqlite connection — store.py:70–80/:78/:111)
  and p5:9 (0o700 dir / 0o600 db — store.py:88–94). The
  docstring's 1.11.0-era cites (store.py:191–208/:210–214) drift
  ~1 line in installed 1.13.0 (write :192, get :211;
  call_soon_threadsafe :147/:149) — substance intact, not a
  finding. State files updated (findings.md Status 22→23 +
  citation-base HEAD 2758190→dd2e293 + Ruled-out bullet +
  Not-yet-covered 30→29 + checklist; established_context.md — now
  1871 lines, so the NEXT dispatch's brief must verify the new
  wc -l; this entry). Gate: pytest --collect-only -q = 670.
  Commit: audit docs only (findings.md, notes.md,
  established_context.md, pare_capture_store.1.verified.md); the 4
  untracked leftovers stay untracked; out/ stays gitignored.
  Tally: 23 of 52 closed; fully adjudicated files now 13
  (pare/agent.py A1; pare/tui/app.py zero;
  pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1;
  scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero;
  scripts/smoke_networked_frida.py Q3; pare/capture_store.py
  zero). Next dispatch 24/52: pare/handback.py (43 leads: p2:2 +
  p5:41, single task).
- 2026-11-21: dispatch 24/52 closed — pare/handback.py (43
  leads: p2:2 + p5:41, single task 1/1; p1/p3/p4 = {"none":
  true}). One foreground reviewer-egpu. Carry-BY-REFERENCE
  deviation again: the brief instructs the reviewer to read
  docs/audit/qwen/verified/established_context.md in full and
  verify wc -l = 1871 before adjudicating (user-approved
  deviation since dispatch 22; 1871 verified exactly at
  dispatch). egpu slot check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL
  loaded_on=["egpu"], Qwen3.8-27B on main; gemma-4-26b-a4b-it-
  q4_k_m present with loaded_on=[] (5th recorded slot deviation;
  no impact — reviewer-egpu is pinned to the loaded Qwen3.6).
  Pre-dispatch mechanical quote check over all 43 kept leads:
  43/43 hits, 0 mismatches (script at
  /tmp/opencode/pare-audit/quote_check_handback24.py; 1 offset
  WARN on the p2-A line-122 claim — first match :108 — the
  except line genuinely repeats at :108 and :122 at different
  indents; matcher false-positive, same class as dispatch 23).
  Rejects characterized pre-dispatch: p1–p4 empty (0 bytes);
  p5 414 not_json fragments → 46 reconstructed objects = 41
  exact dups + 5 gate failures, all quote_mismatch with verdict
  "consistent" (evidence cites :146/:155/:160), all five citing
  source :141–145 — the NOTE comment inside candidate_classes
  (framework-noise filtering belongs at the downstream
  near_duplicate >=2 gate; a lone framework class never arms;
  keep the dumb extractor; grep MainActivity must still yield
  MainActivity) — the known line-split artifact class; families
  covered by kept rows 34 and 35–37; no lost leads;
  recover_fragments.py appended 0 (idempotent — the canonical
  kept set stays 41). Subagent RETURN: Confirmed: none; "Ruled
  out: 9" = 12th recorded RETURN miscount (the report's
  Ruled-out section listed only 9 of 43: p2-A:108, p2-A:122,
  and p5 rows 6/11/12/13/27/28 plus a mislabeled row 4 — its
  "p5:5" was a source-line cite, and its description of that
  row was inaccurate); p5 verdicts seen 27/0/7 (sums to 34, not
  41 — verdict miscount; canonical mechanical measurement over
  the kept jsonl: 34/0/7). Write DENIED — 10th denied of the
  audit (10 denied vs 4 non-denied): report returned in the
  final message and persisted by synthesis after spot-checks to
  docs/audit/qwen/verified/pare_handback.1.verified.md (Ruled-
  out section extended from 9 to all 43 leads; p5 labels
  normalized to 1-based row indices; verdict counts corrected
  to the mechanical 34/0/7). Synthesis re-adjudication (own
  reads: all 201 lines of handback.py + both kept jsonls +
  agent_core/workers/tool_factory.py:55–78 +
  test_step4_operator_surface.py:115–164 + agent.py:795–819 +
  test_handback.py in full; spot-checks p5:2, p5:14–16, p5:23,
  p5:30, p5:34, p5:38–41 — all hold; 0 CONFIRMEDs to
  re-adjudicate; no flips): all 43 ruled out — 0 findings.
  Highlights: both p2-A excepts (:108/:122) are the intentional
  JSON-parser boundary of _rows_from (an unparseable grep result
  or capture body → no candidate classes — disambiguation simply
  does not arm; no state mutated, nothing user-visible lost).
  All 7 mechanical cannot_tell resolved as consistent/TRUE
  cross-file: p5:4 (whole-row L...; scan — mechanism :135–136 +
  test_handback.py:7–30: the variant is found from the
  const-class token in `insn`, not the class column); p5:6
  (POLL_TOOLS spin-guard exemption — agent.py:809 `tc.name not
  in POLL_TOOLS and guard.tripped(...)`, consecutive-failure
  reset on any success :796–800, pinned at
  test_step4_operator_surface.py:119–124); p5:11–13 (the
  _FAILURE_MARKERS family — tool_factory.py:71–72
  `f"{prefixed} call failed: {exc}"` and :73–74 isError →
  `f"{prefixed} returned an error: {_stringify_result(result)}"`
  — exact format matches to the comment at handback.py:34–42;
  the pin test exists at test_step4_operator_surface.py:132–157
  exactly as claimed — a real DynamicTool via make_tool_class
  against a _FailingPool raising ConnectionError, asserting
  is_worker_failure catches its output); p5:27–28 (the gemma
  grep forms — tests/test_handback.py:33–48 is the "smoke test
  1" live regression whose docstring records the same
  observation and whose test iterates exactly the four forms the
  docstring enumerates). State files updated (findings.md
  Status 23→24 + citation-base HEAD dd2e293→26d4d00 (verified:
  the only commit since is 26d4d00, dispatch-23 audit docs) +
  Ruled-out bullet + Not-yet-covered 29→28 + checklist;
  established_context.md — now 1981 lines, so the NEXT
  dispatch's brief must verify the new wc -l; this entry).
  Gate: pytest --collect-only -q = 670. Commit: audit docs only
  (findings.md, notes.md, established_context.md,
  pare_handback.1.verified.md); the 4 untracked leftovers stay
  untracked; out/ stays gitignored. Tally: 24 of 52 closed;
  fully adjudicated files now 14 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1;
  scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero;
  scripts/smoke_networked_frida.py Q3; pare/capture_store.py
  zero; pare/handback.py zero). Next dispatch 25/52:
  pare/tui/sources/mcp_console.py (41 leads: p1:3 + p2:5 +
  p3:19 + p4:11 + p5:3 — HAS p3 AND p4 leads; include both
  schemas in the brief); re-check the egpu slot first.
- 2026-11-21: dispatch 25/52 closed — pare/tui/sources/
  mcp_console.py (41 leads: p1:3 + p2:5 + p3:19 + p4:11 + p5:3,
  single task 1/1). One foreground reviewer-egpu (session
  ses_e01149bc2ffe7cpzJqEmwganQF). Carry-BY-REFERENCE deviation
  again: the brief instructs the reviewer to read
  docs/audit/qwen/verified/established_context.md in full and
  verify wc -l = 1981 before adjudicating (user-approved
  deviation since dispatch 22; 1981 verified exactly at
  dispatch). egpu slot check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL
  loaded_on=["egpu"] ✓; gemma-4-26b-a4b-it-q4_k_m present with
  loaded_on=[] (6th recorded slot deviation; no impact —
  reviewer-egpu is pinned to the loaded Qwen3.6; proceeded per
  dispatch-19 precedent). Pre-dispatch mechanical quote check
  over all 41 kept leads: 41/41 hits, 0 mismatches (script at
  /tmp/opencode/pare-audit/quote_check_mcp_console25.py; 6 offset
  WARNs, all matcher false-positives on repeated lines). Rejects
  characterized pre-dispatch
  (/tmp/opencode/pare-audit/char_p5_fail25.py): p1–p4 empty (0
  bytes); p5 180 not_json fragments → 19 objects = 3 exact dups +
  16 gate failures, all genuine multi-line docstring/comment
  quotes (src :7/:14/:17/:20/:22/:42/:51/:70/:73/:110/:129/:138/
  :157/:159/:193/:236); no lost leads. Subagent RETURN:
  Confirmed: 1 (F1, filed [Q][Low]); "Ruled out: 30" = 13th
  recorded RETURN miscount (the report's Ruled-out section
  actually covers 40 = 2+5+19+11+3; confirmed 1 + ruled out 40 =
  41 = the full lead count); p5 verdicts 3/0/0 over the kept
  jsonl — clean, no verdict miscount. Write DENIED — 11th denied
  of the audit (11 denied vs 4 non-denied): report returned in
  the final message and persisted by synthesis, with
  re-adjudication, to
  docs/audit/qwen/verified/pare_tui_sources_mcp_console.1.
  verified.md. Synthesis re-adjudication (own ranged reads:
  mcp_console.py in full (262 lines) + app.py:120–158 & :452–470
  + agent_core/workers/client.py:54–95 +
  tests/test_tui_mcp_console.py; spot-checks 8 ruled-out leads —
  all hold, no flips): F1 CONFIRMED but category CORRECTED
  [Q]→[A], filed as A3 (Low): `_own()`'s factory call :132 sits
  OUTSIDE the `try` that opens at :133, so a factory raise never
  sets `_connect_error` and never reaches either `_ready.set()`
  (:143/:146) → `start()`'s unbounded `await self._ready.wait()`
  (:121) never completes → the pane's on_mount → attach() (:196,
  self-start per :189–194) → start() hangs permanently and
  silently (the failed owner task stays referenced via
  `self._owner` :118, so asyncio never emits "exception was never
  retrieved", and `_own` has no logger call on the path). Why [A]
  not [Q]: a permanent, silent, non-self-healing hang of a
  long-lived async lifecycle task is A-class availability (the
  same "defensive gap, not live misbehavior" class as A1/A2),
  unlike the loud/self-limiting Q1/Q3. Reachability (established
  in established_context.md): NOT reachable via the shipped path
  (app.py:456–463 constructs only when `hardware_endpoint`
  (app.py:120–158) is non-None — empty env value and non-string/
  empty YAML endpoint both resolve to None → FakeConsoleSource;
  and `MCPClient.__init__` (client.py:60–79) raises ValueError
  only on a falsy endpoint or endpoint+command, neither possible
  through that construction); reachable via the public API
  (`McpConsoleSource(endpoint="").start()`) and the documented
  `client_factory` test seam (:83, :88–92). State files updated
  (findings.md Status 24→25 + mcp_console sentence + citation-
  base HEAD 26d4d00→12a3918 (verified: the only commit since is
  12a3918, dispatch-24 audit docs) + A3 row + Ruled-out bullet +
  Not-yet-covered 28→27 + checklist line marked [x];
  established_context.md dispatch-25 block appended — now 2114
  lines, so the NEXT dispatch's brief must verify the new wc -l;
  this entry). Gate: pytest --collect-only -q = 670. Commit:
  audit docs only (findings.md, notes.md, established_context.md,
  pare_tui_sources_mcp_console.1.verified.md); the 4 untracked
  leftovers stay untracked; out/ stays gitignored. Tally: 25 of
  52 closed; fully adjudicated files now 15 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1;
  scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero;
  scripts/smoke_networked_frida.py Q3; pare/capture_store.py
  zero; pare/handback.py zero; pare/tui/sources/mcp_console.py
  A3). Next dispatch 26/52: pare/commands/worker.py (40 leads:
  p2(1)+p5(39)); re-check the egpu slot first.
- 2026-11-21: dispatch 26/52 closed — pare/commands/worker.py
  (40 leads: p2:1 + p5:39, single task 1/1; p1/p3/p4 =
  {"none": true}). One foreground reviewer-egpu (session
  ses_e00ae2ed6ffeB4CAw5arJP6tUa). Carry-BY-REFERENCE deviation
  again: the brief instructs the reviewer to read
  docs/audit/qwen/verified/established_context.md in full and
  verify wc -l = 2114 before adjudicating (user-approved
  deviation since dispatch 22; 2114 verified exactly at
  dispatch). egpu slot check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL
  loaded on egpu (used); Qwen3.8-27B-UD-Q6_K on main; gemma
  unloaded — 7th recorded slot deviation; proceeded per the
  dispatch-19 precedent (no impact — reviewer-egpu is pinned to
  the loaded Qwen3.6). Pre-dispatch mechanical quote check over
  all 40 kept leads: 40/40 hits, 0 mismatches, 0 offset WARNs
  (script at /tmp/opencode/pare-audit/quote_check_worker26.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment). Rejects characterized pre-dispatch
  (/tmp/opencode/pare-audit/char_p5_fail26.py): p1–p4 empty
  (0 rows); p5 441 not_json fragments → 49 objects = 39 exact
  dups of kept leads + 10 gate failures + 0 unparsed (3 unique
  docstring/comment sentences — the module-docstring reprocess
  claim ×6, evidence at :133/:140/:149/:202/:217/:238; the
  "only the disconnect's own outcome is conditional" sentence
  at :212; the "Claiming 'client disconnected' on a
  disconnect_timeout would contradict the very warning printed
  right after it" sentence at :213 ×2); all sit adjacent to
  kept cite spans → no lost leads; bonus: the rejected :213
  sentence's claim resolves TRUE cross-file (the warning is
  manager.py:555–557, "its process may still be running").
  Citation base: findings.md 12a3918→6ae3c0a (verified: the
  only commit since is 6ae3c0a, the dispatch-25 audit docs;
  0 commits touch pare/ bench/ scripts/ since 050751e).
  Subagent RETURN: Confirmed: 1 (F1, filed [W][Low]); "Ruled
  out: 40" = 14th recorded RETURN miscount (the actual split
  is 1 confirmed + 39 ruled out; having left p5:21
  cannot_tell, it reported only 1 confirmed vs the final 2 —
  F2/W3 is a synthesis resolution, not a subagent filing);
  coverage gap: the RETURN's ruled-out p5 list omitted p5:18
  (synthesis ruled it — manager.py:582–583, :545–546); the
  RETURN's cannot_tell list swapped the row-13 ↔ row-16 labels
  (both sit in the :106–111 comment block; normalized to the
  jsonl row indices). Write DENIED — 12th denied write of the
  audit (12 denied vs 4 non-denied): report returned in the
  final message and persisted by synthesis, with
  re-adjudication, to
  docs/audit/qwen/verified/pare_commands_worker.1.verified.md.
  Synthesis re-adjudication (own ranged reads — full re-read of
  worker.py, all 264 lines, so every p2/p5 in-file cite
  verified; manager.py:103–115/:280–300/:368–376/:395–420/
  :492–530/:534–568/:570–597; client_pool.py:290–305/:415–426;
  risk_pool.py:300–315; mcp/client/stdio/__init__.py:105–140;
  agent_core/workers/client.py:150–170 (the PARE worker client —
  NOT agent_core/mcp/client.py, which does not exist);
  agent_core/daemon.py:55–85; agent_core/runtime.py:25–60;
  pare/commands/health.py:30–42; pare/commands/_frida.py:25–40;
  pare/agent.py:180–250; tests/test_worker_command.py:170–195;
  workers.yaml:55–102; char measurements re-run at persistence
  time — all rulings hold, no flips): F1 (p5:17) CONFIRMED,
  filed W2 (Low): worker.py:135–137 "the worker is gone from
  status() afterwards" is false — status() (manager.py:283–298)
  iterates _registry.all() (:285) and sets transport=
  spec.transport (:290); _unload_locked (:534–568) pops only
  _executor (:545), _pool (:546), _loaded (:547), _reachable
  (:549) — never _registry — so the unloaded worker is still
  listed (loaded=False, tool_count=0, transport set) and
  _transport_of (:190–196) would return the identical value
  post-unload; the resolve-before-unload ordering is redundant,
  not required — only the stated rationale is wrong; the
  adjacent reload-branch comment :142–145 IS accurate (reload
  :570–597 holds one lock :582, unloads first :583, "unload
  half failed:" prefix :585, tool_count default 0 :111); same
  class as W1. W3 (p5:21, synthesis filing — the RETURN left it
  cannot_tell): the :169–171 "well over 100 chars on its own"
  is contradicted by measurement — for the exact named case (a
  stale command: path, spec 8.4) the production last_error is
  the raw str(FileNotFoundError) (chain: mcp stdio spawn
  :124–130 → except OSError raw re-raise :131–137 →
  agent_core/workers/client.py:162–169 raw re-raise →
  client_pool _own raw store :298–299, connect raw raise exc
  :426 → risk_pool :307–311 pure delegate → manager FNE catch
  :403–405 → _fail verbatim :515 → status() :295); measured:
  93 (static, workers.yaml:79) / 91 (mitm, :97) / 92 (frida,
  :57 — commented out) for the current paths; 91/89/90 for
  spec 8.4's original paths — all under 100; the class-prefixed
  form (+18) = 109–111 exists only via two unreachable paths
  (BaseException rollback :370–374; non-FNE describe_failure
  :406–417); the 114-char prefixed fixture
  (tests/test_worker_command.py:184–186) does not occur in
  production; the footer design is unaffected (clipped cell
  ~22 chars; the footer :176–180 remains the only un-clipped
  occurrence) — [W][Low], quantitative rationale only.
  cannot_tell resolutions: p5:13 TRUE (base.py:21 ClassVar;
  runtime.py:32–38 hasattr, :55–58; agent.py:183–192);
  p5:14 TRUE (agent.py:192, :244–246); p5:15 TRUE
  (daemon.py:62–79); p5:16 TRUE (health.py:36–38,
  _frida.py:31–32); p5:19 TRUE (manager.py:584–587 + :111);
  p5:21 → W3. Dispatch-15 established worker.py rulings
  (:154/:160; the :165/:168–175 clipping mechanism; the
  :176–180 footer) NOT re-litigated — W3 targets only the
  quantitative sub-claim at :169–171. Final tallies: 40 leads
  = 2 findings (p5:17→W2, p5:21→W3) + 38 ruled out (p2:1 +
  p5:37); p5 mechanical: consistent=34 / cannot_tell=5 (rows
  14, 15, 16, 19, 21) / contradicted=0. State files updated
  (findings.md Status 25→26 + worker.py sentence +
  FULLY-adjudicated line + citation base 12a3918→6ae3c0a +
  W2/W3 rows + Ruled-out bullet + Not-yet-covered 27→26 +
  checklist line marked [x]; established_context.md
  dispatch-26 block appended — now 2255 lines, so the NEXT
  dispatch's brief must verify the new wc -l; this entry).
  Gate: pytest --collect-only -q = 670. Commit: audit docs
  only (findings.md, notes.md, established_context.md,
  pare_commands_worker.1.verified.md); the 4 untracked
  leftovers stay untracked; out/ stays gitignored. Tally: 26
  of 52 closed; fully adjudicated files now 16 (pare/agent.py
  A1; pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1;
  scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero;
  scripts/smoke_networked_frida.py Q3; pare/capture_store.py
  zero; pare/handback.py zero; pare/tui/sources/mcp_console.py
  A3; pare/commands/worker.py W2+W3). Next dispatch 27/52:
  pare/tui/widgets/transcript.py (36 leads: p2(1)+p3(24)+
  p5(11) — HAS p3 leads; include the p3 schema in the brief);
  re-check the egpu slot first.
- 2026-11-21: dispatch 27/52 closed — pare/tui/widgets/transcript.py
  (36 leads: p2:1 + p3:24 + p5:11, single task 1/1; p1/p4 =
  {"none": true}). One foreground reviewer-egpu (session
  ses_dffcafc77ffeZMFBkyxaQvd6I8). Carry-BY-REFERENCE deviation
  again: the brief instructs the reviewer to read
  docs/audit/qwen/verified/established_context.md in full and
  verify wc -l = 2255 before adjudicating (user-approved
  deviation since dispatch 22; 2255 verified exactly at dispatch
  and confirmed in the RETURN). egpu slot check: Qwen3.6-35B-
  A3B-UD-IQ4_NL_XL loaded on egpu (used); Qwen3.8-27B-UD-Q6_K on
  main; gemma-4-26b-a4b-it-q4_k_m unloaded — 8th recorded slot
  deviation; proceeded per the dispatch-19 precedent (no impact —
  reviewer-egpu is pinned to the loaded Qwen3.6). Pre-dispatch
  mechanical quote check over all 36 kept leads: 36/36 hits, 0
  mismatches, 4 offset WARNs (script at
  /tmp/opencode/pare-audit/quote_check_transcript27.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment) — p3 rows 4/5/8/9 (claimed :102/:110/:127/:128):
  the matcher hit earlier duplicate lines (`self.live = ""` :88;
  `self._command_turn = False` :89 ×2; `self._acc.reset()` :109)
  — all benign, the claimed lines verified correct. Rejects
  characterized pre-dispatch
  (/tmp/opencode/pare-audit/char_rejects27.py): p2 9 not_json
  fragments → 1 object = exact dup of the kept p2 lead; p5 126
  not_json fragments → 14 objects = 11 exact dups of kept leads +
  3 gate failures (all [consistent]: the L80 "Every non-stream
  message first commits the current `live` text." sentence, the
  L82 "The dedup rule is TurnAccumulator's, unchanged: ..."
  sentence, the L151 "every entry renders to at least one line"
  sentence) + 0 unparsed; all 3 sit in docstrings that carry kept
  leads (the :76–84 TurnRenderer docstring and the :147–153
  HISTORY_LIMIT docstring) → no lost leads; bonus: the rejected
  L151 claim resolves TRUE — textual's _rich_log.py:255–257
  appends Strip.blank(render_width) when a render yields no
  lines, so every entry does occupy at least one line. Citation
  base: findings.md 6ae3c0a→5002ae9 (verified: `git log
  050751e..HEAD -- pare bench scripts` is empty — the tree is
  code-identical; 5002ae9 is the dispatch-26 audit-docs close).
  Subagent RETURN: Report written: no (write DENIED — 13th
  denied write of the audit, 13 denied vs 4 non-denied);
  established_context.md wc -l: 2255; Confirmed: 0 findings;
  "Ruled out: 26 leads (1 p2-A + 22 p3 + 2 p5 cannot_tell)" =
  15th recorded RETURN miscount (actual 36 = 1+24+11; its own
  parenthetical sums to 25, not even 26); "p5 verdicts seen:
  consistent=7 contradicted=0 cannot_tell=2" vs measured 9
  consistent (jsonl; its own Notes list 9 consistent spot-
  checks); its p3 group-1 Leads: line omits :188/:201 though the
  prose covers them ("18 non-constructor" vs actual 20); the 9
  p5 consistent leads sit in its Notes rather than ruled-out
  lines. Report returned in the final message and persisted by
  synthesis, with re-adjudication, to
  docs/audit/qwen/verified/pare_tui_widgets_transcript.1.
  verified.md. Synthesis re-adjudication (own ranged reads —
  full re-read of transcript.py, all 242 lines, so every in-file
  cite verified; grep -c "async def|await" = 0; pare/tui/app.py
  :375–385 (the `self._turn = TurnRenderer()` construction
  :380), :828–848 (end_turn :833 on DaemonDisconnected, feed
  :845 in _append_transcript) + all self._turn. sites (:733
  flush, :810 mark_command_turn, :833, :845); textual/widgets/
  _rich_log.py:175–270 (write/render :252–262, blank-line append
  :255–257, strips extend :262, max_lines trim :263–267) +
  :301–320 (render_line/_render_line, crop_extend :317); p5
  kept-jsonl verdicts re-counted — all rulings hold, no flips):
  p2-A:236 ruled out — the finally: body is only
  self._rewrapping = False (:237); a finally does not catch or
  swallow, the exception propagates, and the flag is cleared on
  every path (the row's catches: "Exception" is a mislabel of a
  finally — cosmetic). p3 24/24 ruled out — the file has ZERO
  async def/await (verified by count), every write is a
  synchronous method on Textual's single event loop; all rows
  locks_held: none + awaits_between_read_and_write: none
  (accurate); the 4 constructor writes (:173–176) are init-only;
  :125's out is a local, not widget state. p5 11/11 ruled out —
  mechanical consistent=9 (lines 30/51/59/79/81/141/145/147/148)
  / cannot_tell=2 (lines 37, 136) / contradicted=0; the 9
  consistent spot-checked TRUE; both cannot_tells resolved
  TRUE: :37 "reset() is called between turns" — the call sites
  are IN this file (TurnRenderer.end_turn :109,
  TurnRenderer.feed :127 — the is_turn_end branch) plus
  app.py:380 (fresh TurnRenderer per session), app.py:833
  (end_turn() on DaemonDisconnected), app.py:845 (feed() per
  daemon message via _append_transcript) — the subagent's
  "cannot verify the call site from this file alone" is an
  underclaim; :136 "RichLog never revisits earlier lines" —
  verified against installed textual: write() (_rich_log.py:175)
  renders each content once at the width it then has
  (:252–262, storing Strips) and _render_line (:309–320) only
  crop_extend's the stored strip (:317) + cache — never
  re-renders. Final tallies: 36 leads = 0 findings + 36 ruled
  out (p2:1 + p3:24 + p5:11). State files updated (findings.md
  Status 26→27 + transcript.py sentence + FULLY-adjudicated line
  + citation base 6ae3c0a→5002ae9 + Not-yet-covered 26→25 +
  checklist line marked [x]; established_context.md
  dispatch-27 block appended — now 2359 lines, so the NEXT
  dispatch's brief must verify the new wc -l; this entry).
  Gate: pytest --collect-only -q = 670. Commit: audit docs
  only (findings.md, notes.md, established_context.md,
  pare_tui_widgets_transcript.1.verified.md); the 4 untracked
  leftovers stay untracked; out/ stays gitignored. Tally: 27 of
  52 closed; fully adjudicated files now 17 (pare/agent.py A1;
  pare/tui/app.py zero; pare/tui/panes/uart.py A2;
  pare/tui/daemon_lifecycle.py zero;
  scripts/smoke_worker_commands.py Q1;
  scripts/live_worker_lifecycle.py zero; bench/status_server.py
  Q2; pare/tui/panes/base.py zero; pare/commands/health.py W1;
  pare/project_slug.py zero; pare/arcticbase.py zero;
  scripts/smoke_networked_frida.py Q3; pare/capture_store.py
  zero; pare/handback.py zero; pare/tui/sources/mcp_console.py
  A3; pare/commands/worker.py W2+W3;
  pare/tui/widgets/transcript.py zero). Next dispatch 28/52:
  pare/heartbeat.py (31 leads: p2(2)+p3(5)+p4(2)+p5(22) — HAS
  p3 AND p4 leads; include both schemas in the brief);
  re-check the egpu slot first.
 - 2026-11-23: dispatch 28/52 closed — pare/heartbeat.py
   (31 leads: p2:2 + p3:5 + p4:2 + p5:22, single task 1/1; p1 =
   {"none": true}). Date rollover: dispatch + subagent +
   synthesis re-adjudication 2026-11-22; closeout + commit
   2026-11-23. One foreground reviewer-egpu (session
   ses_dfa7427e3ffe6KYNbHiQ5zBueI). Carry-BY-REFERENCE
   deviation again: the brief instructs the reviewer to read
   docs/audit/qwen/verified/established_context.md in full and
   verify wc -l = 2359 before adjudicating (user-approved
   deviation since dispatch 22; 2359 verified exactly at dispatch
   and confirmed in the RETURN). egpu slot check: Qwen3.6-35B-
   A3B-UD-IQ4_NL_XL loaded on egpu (used); Qwen3.8-27B-UD-Q6_K on
   main; gemma-4-26b-a4b-it-q4_k_m unloaded — 9th recorded slot
   deviation; proceeded per the dispatch-19 precedent (no impact —
   reviewer-egpu is pinned to the loaded Qwen3.6). Pre-dispatch
   mechanical quote check over all 31 kept leads: 31/31 hits, 0
   mismatches, 1 offset WARN (script at
   /tmp/opencode/pare-audit/quote_check_heartbeat28.py,
   whitespace-normalized exact-line or up-to-7-line span
   containment) — p3:3 (claimed :84 `self._ensured = False`):
   the matcher hit the identical line at :54 (the __init__
   initialization) first — benign, the claimed line verified
   correct. Rejects characterized pre-dispatch by SYNTHESIS
   (/tmp/opencode/pare-audit/char_rejects28.py — the subagent
   reported the rejects file "not accessible"): 2 rows, both
   quote_mismatch, 0 dups, 0 unparsed; both off-by-one
   caller-side rows — rej1 claimed :24 (the text is at :25,
   "loop (`asyncio.to_thread`) -- a blocking urllib call…"),
   rej2 claimed :25 (text at :26, "stall every channel…") —
   the claimed source text is in heartbeat.py's OWN module
   docstring; both claims TRUE (the to_thread wrap at
   agent.py:313–315; the blocking urllib client per the
   adjudicated arcticbase.py urlopen :94); the families are
   covered by kept rows p5:12/p5:2/p5:20 → no lost leads.
   Citation base: findings.md 5002ae9→5eed579 (verified: `git
   log 050751e..HEAD -- pare bench scripts` is empty — the tree
   is code-identical; 5eed579 is the dispatch-27 audit-docs
   close). Subagent RETURN: Report written: no (write DENIED —
   14th denied write of the audit, 14 denied vs 4 non-denied);
   established_context.md wc -l: 2359; Confirmed: 0 findings (as
   filed — p5:21 was resolved "consistent" by the subagent; see
   the flip below); "Ruled out: 31 leads (report has reasons)"
   counts all 31 including p5:21; "p5 verdicts seen:
   consistent=18 contradicted=0 cannot_tell=4" = the
   subagent's ADJUDICATED tallies, not raw (raw measured 14
   consistent / 8 cannot_tell / 0 contradicted — the 4
   non-consistencies = 3 cross-file resolutions + 1 → W4; not a
   miscount). Report returned in the final message and persisted
   by synthesis, with re-adjudication, to docs/audit/qwen/
   verified/pare_heartbeat.1.verified.md. Synthesis
   re-adjudication (own ranged reads — full re-read of
   heartbeat.py, all 88 lines, so every in-file cite verified;
   grep -c "async def|await" = 0; pare/agent.py:262–331
   (_sweep_loop :287–296 — the CancelledError re-raise :290–291
   and the catch-all :292–295; _sweep_and_beat :298–320 —
   probe_all :305, CancelledError :306–307, the sweep-failure
   beat-skip :308–310, the to_thread beat :313–315, the
   belt-and-braces except :316–319; the client construction
   :263–265); pare/commands/health.py:102–117
   (_heartbeat_line — the sole reader of last_error/last_beat_at,
   :106/:114) + the consumer grep (the other last_error hits in
   worker.py/base.py/statusbar.py are unrelated classes); spec
   doc 2026-09-06-arcticbase-artifacts-design.md :420–484 (the
   server-side storage/audit/size claims); p5 kept-jsonl
   verdicts re-counted 14/8/0): all rulings hold EXCEPT ONE
   flip — p5:21 (line 61, the :60–62 rationale) → W4 [W][Low].
   The "never raises" property is TRUE (enforced in-file by the
   :73–85 try), but the rationale — "an exception here would
   take worker liveness down with it" — is FALSE at HEAD: beat
   runs via asyncio.to_thread (agent.py:313–315) inside the
   belt-and-braces `except Exception` (agent.py:316–319, "a bug
   there cannot stop worker probing") under the `_sweep_loop`
   catch-all (agent.py:292–295, "sweep/heartbeat failed;
   continuing"); only `CancelledError` stops the loop. The
   subagent resolved p5:21 "consistent" citing agent.py:316–319
   — the very catches that falsify the rationale (its own p5:19
   line cites the same belt-and-braces correctly as
   corroborating the property); synthesis re-adjudicated
   CONTRADICTED — the FIRST synthesis-side flip INTO a finding
   (the two prior synthesis-side flips, app.py :684 and
   daemon_lifecycle close_fds, moved leads OUT of findings; W3
   was filed from a lead the subagent had left cannot_tell).
   p5:2/p5:3/p5:20 resolved consistent cross-file (agent.py:305–
   315); p5:6/p5:8/p5:9/p5:16 remain genuinely cannot_tell
   (ArcticBase server-side per spec :430–432/:477; the Pi status
   page 100.97.133.126 — none host-checkable). Final tallies: 31
   leads = 1 finding (W4) + 30 ruled out (p2:2 + p3:5 + p4:2 +
   p5:21). REPAIR (this close): the dispatch-27 transcript
   Ruled-out bullet was missing from findings.md (the closeout
   dropped it) — added this close, before the heartbeat bullet,
   in dispatch order. State files updated (findings.md Status
   27→28 + heartbeat.py status paragraph + FULLY-adjudicated
   line + citation base 5002ae9→5eed579 + W4 row + the two
   Ruled-out bullets (transcript repair + heartbeat) +
   Not-yet-covered 25→24 + heartbeat in the complete-files list
   + Inventory quality kind-mislabels #8 (appended here from the
   arcticbase dispatch's checklist) + #9–#10 + checklist line
   marked [x]; established_context.md dispatch-28 block
   appended — now 2511 lines, so the NEXT dispatch's brief must
   verify the new wc -l; this entry). Gate: pytest --collect-
   only -q = 670. Commit: audit docs only (findings.md,
   notes.md, established_context.md, pare_heartbeat.1.
   verified.md); the 4 untracked leftovers stay untracked; out/
   stays gitignored. Tally: 28 of 52 closed; fully adjudicated
   files now 18 (pare/agent.py A1; pare/tui/app.py zero;
   pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.py
   zero; scripts/smoke_worker_commands.py Q1;
   scripts/live_worker_lifecycle.py zero; bench/
   status_server.py Q2; pare/tui/panes/base.py zero;
   pare/commands/health.py W1; pare/project_slug.py zero;
   pare/arcticbase.py zero; scripts/smoke_networked_frida.py
   Q3; pare/capture_store.py zero; pare/handback.py zero;
   pare/tui/sources/mcp_console.py A3; pare/commands/worker.py
   W2+W3; pare/tui/widgets/transcript.py zero;
   pare/heartbeat.py W4). Next dispatch 29/52:
   pare/repeat_guard.py (31 leads: p2(1)+p3(8)+p5(22) — HAS p3
   leads; include the p3 schema in the brief); its p1/p4 out/
   files EXIST (glob-confirmed) — verify their `{"none": true}`
   contents at pre-dispatch; re-check the egpu slot first.
 - 2026-11-23: dispatch 29/52 closed — pare/repeat_guard.py
   (31 leads: p2:1 + p3:8 + p5:22, single task 1/1; p1 and p4
   = {"none": true}, verified pre-dispatch). No date rollover:
   brief 15:41 + quote check 15:38 + dispatch + subagent +
   synthesis re-adjudication + closeout + commit all 2026-11-23.
   One foreground reviewer-egpu (session
   ses_df6ed3718ffepLINBrm4gk8UzP). Carry-BY-REFERENCE deviation
   again: the brief instructs the reviewer to read
   docs/audit/qwen/verified/established_context.md in full and
   verify wc -l = 2511 before adjudicating (user-approved
   deviation since dispatch 22; 2511 verified exactly at dispatch
   and confirmed in the RETURN). egpu slot check: Qwen3.6-35B-
   A3B-UD-IQ4_NL_XL loaded on egpu (used); Qwen3.8-27B-UD-Q6_K
   on main; gemma-4-26b-a4b-it-q4_k_m unloaded — 10th recorded
   slot deviation; proceeded per the dispatch-19 precedent (no
   impact — reviewer-egpu is pinned to the loaded Qwen3.6).
   Pre-dispatch mechanical quote check over all 31 kept leads:
   31/31 hits, 0 mismatches, 0 offset WARNs (script at
   /tmp/opencode/pare-audit/quote_check_repeat_guard29.py,
   whitespace-normalized exact-line or up-to-7-line span
   containment). Rejects: all 5 rejects files for this file are
   0 bytes — nothing to characterize. Citation base: findings.md
   5eed579→732b397 (verified: `git log 050751e..HEAD -- pare
   bench scripts` is empty — the tree is code-identical; 732b397
   is the dispatch-28 audit-docs close). Subagent RETURN: Report
   written: no (write DENIED — 15th denied write of the audit, 15
   denied vs 4 non-denied); established_context.md wc -l: 2511;
   Confirmed: 0 findings; "Ruled out: 31 leads" exact (all 31);
   "p5 verdicts seen: consistent=19 contradicted=0 cannot_tell=2"
   = the 16th recorded RETURN miscount (raw measured 20
   consistent / 2 cannot_tell / 0 contradicted over the kept
   jsonl — the report's own consistent-row list carries 20 rows:
   rows 1–16, 18–21 consistent; rows 17, 22 cannot_tell; a plain
   count slip, no lead changed class — contrast dispatch 28,
   where the ADJUDICATED tallies were explicitly not a
   miscount). The report was re-sent verbatim on session resume
   (background continuation of the subagent session) and
   persisted by synthesis — not reconstructed — with the
   synthesis header note + augmented per-line p5 rulings +
   verbatim subagent source-verification section, to
   docs/audit/qwen/verified/pare_repeat_guard.1.verified.md.
   Synthesis re-adjudication (own ranged reads — full re-read of
   repeat_guard.py, all 135 lines, so every in-file cite
   verified; grep -c "async def|await" = 0; pare/agent.py:595–
   660 (guard construction :602; the trigger-1 comments :644–660)
   + :795–870 (the trigger-1 chain :809–816: guard.tripped →
   guard.entry → spin_question → _settle_and_handback → return;
   guard.blocked :817); repo-wide RepeatGuard/_seen/_Entry grep —
   the sole external consumer of entry() is agent.py:811, zero
   _seen/_Entry access outside repeat_guard.py in pare/, tests/,
   bench/, scripts/; the test subclass
   tests/test_publish_artifact_descriptor.py:466 respects the
   public API; p5 kept-jsonl verdicts re-counted 20/2/0): all
   rulings hold, NO flips — the 20 consistent claims verified
   TRUE; p2:37 the repr fallback is deliberate, not a swallow
   (json.dumps default=str :36 + repr :38 always a stable str
   key); all 8 p3 writes synchronous (fresh guard per turn at
   agent.py:602; no await between read and write). Both p5
   cannot_tells resolved consistent cross-file: p5:107 (line 107,
   the tripped() docstring "used to escalate a confirmed spin to
   the operator") — the escalation chain is the established
   trigger-1 call site (agent.py:809–816); p5:121 (line 121, the
   entry() docstring "callers outside this module should use this
   instead of reaching into _seen/_Entry") — entry()'s sole
   external consumer is agent.py:811 (the operator-handback
   question builder, exactly the documented purpose); the
   "should" is prescriptive for future callers and the verifiable
   kernel (read-only accessor :122–123, sole external consumer,
   no in-repo private access) is TRUE. Final tallies: 31 leads =
   0 findings + 31 ruled out (p2:1 + p3:8 + p5:22). State files
   updated (findings.md Status 28→29 + repeat_guard.py status
   paragraph + FULLY-adjudicated line + citation base
   5eed579→732b397 + the Ruled-out bullet + Not-yet-covered
   24→23 + repeat_guard.py in the complete-files list + checklist
   line marked [x]; established_context.md dispatch-29 block
   appended — now 2593 lines, so the NEXT dispatch's brief must
   verify the new wc -l; this entry). Gate: pytest --collect-
   only -q = 670. Commit: audit docs only (findings.md, notes.md,
   established_context.md, pare_repeat_guard.1.verified.md); the
   4 untracked leftovers stay untracked; out/ stays gitignored.
   Tally: 29 of 52 closed; fully adjudicated files now 19 (pare/
   agent.py A1; pare/tui/app.py zero; pare/tui/panes/uart.py A2;
   pare/tui/daemon_lifecycle.py zero; scripts/
   smoke_worker_commands.py Q1; scripts/live_worker_lifecycle.py
   zero; bench/status_server.py Q2; pare/tui/panes/base.py zero;
   pare/commands/health.py W1; pare/project_slug.py zero;
   pare/arcticbase.py zero; scripts/smoke_networked_frida.py Q3;
   pare/capture_store.py zero; pare/handback.py zero;
   pare/tui/sources/mcp_console.py A3; pare/commands/worker.py
   W2+W3; pare/tui/widgets/transcript.py zero; pare/heartbeat.py
   W4; pare/repeat_guard.py zero). Next dispatch 30/52:
   pare/commands/mitm.py (30 leads: p2(9)+p4(4)+p5(17) — HAS p4
   leads; include the p4 schema in the brief; no p3); re-check
   the egpu slot first.
  - 2026-11-23: dispatch 30/52 closed — pare/commands/mitm.py
    (30 leads: p2:9 + p4:4 + p5:17, single task 1/1; p1 and p3
    = {"none": true}, verified pre-dispatch). No date
    rollover: brief 19:37 + quote check 19:32 + dispatch +
    subagent + synthesis re-adjudication + closeout + commit
    all 2026-11-23. One foreground reviewer-egpu (session
    ses_df60c948cffe0Qo5NjNQLrLaTP). Carry-BY-REFERENCE
    deviation again: the brief instructs the reviewer to read
    docs/audit/qwen/verified/established_context.md in full
    and verify wc -l = 2593 before adjudicating (user-approved
    deviation since dispatch 22; 2593 verified exactly at
    dispatch and confirmed in the RETURN). egpu slot check:
    Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu (used);
    Qwen3.8-27B-UD-Q6_K on main; gemma-4-26b-a4b-it-q4_k_m
    unloaded — 11th recorded slot deviation; proceeded per
    the dispatch-19 precedent (no impact — reviewer-egpu is
    pinned to the loaded Qwen3.6). Pre-dispatch mechanical
    quote check over all 30 kept leads: 30/30 hits, 0
    mismatches, 0 offset WARNs (script at
    /tmp/opencode/pare-audit/quote_check_mitm30.py,
    whitespace-normalized exact-line or up-to-7-line span
    containment). Rejects characterized pre-dispatch: the p5
    rejects file is 153 not_json field-per-line fragments → 17
    objects, all EXACT duplicates of kept leads (0 gate
    failures, 0 appended — canonical recover_fragments.py
    run, idempotent); p1–p4 rejects 0 bytes. Citation base:
    findings.md 732b397→36065d1 (verified: `git log
    050751e..HEAD -- pare bench scripts` is empty — the tree
    is code-identical; 36065d1 is the dispatch-29 audit-docs
    close). FIRST recorded stale-brief-source-description
    deviation: the brief's "Source under audit" paragraph
    described the pre-base function-based version (module
    functions up()/down()/status()/unavailable()/mitm(args),
    subprocess.Popen, proc.communicate(timeout=2/5), `except
    OSError: return`, `except ImportError: return "pare-mitm
    daemon not installed — pip install pare[mitm]"`) that does
    not exist at HEAD; the actual file is the class-based
    `Mitm(Command)` with _launch_daemon (:21–35) /
    _result_text (:38–42) and asyncio.create_subprocess_exec —
    the version since eb9a860/e9edf9f/1ed65c7, all pre-audit-
    base 050751e (tree code-identical since; git log confirms
    the last mitm.py commits predate the base). The stale text
    was the narrative paragraph only — the 30 leads' own
    quotes (the canonical input) all matched the actual file
    (30/30 at the dispatch-time quote check), and the
    subagent — per the brief's ground rule to verify itself
    with ranged reads — read the file in full, flagged the
    mismatch in its RETURN (its F1 [W][Low]), and adjudicated
    against the file, not the description. Subagent RETURN:
    Report written: no (write DENIED — 16th denied write of
    the audit, 16 denied vs 4 non-denied);
    established_context.md wc -l: 2593 (verified pre-
    dispatch); Confirmed: 0 findings; "Ruled out: 18 leads"
    (actual 30 closed) = the 17th recorded RETURN miscount
    (plain count slip — the report's own per-lead rulings
    cover all 30 — 13 p2/p4 HOLDS rulings + 17 p5 rulings —
    no lead changed class); "p5 verdicts seen: consistent=16
    contradicted=0 cannot_tell=1" — EXACT against raw (no p5
    miscount this dispatch). Synthesis re-adjudication (own
    ranged reads — full re-read of mitm.py, all 88 lines, so
    every in-file cite verified and all 30 lead quotes re-
    checked; pare/commands/_frida.py in full (the
    unavailable() contract :20–32 — advisory, getattr-guarded,
    enforcement in RiskAwareToolPool.call_tool); risk_pool.py:
    454–533 (call_tool — refusals return error-shaped results
    :518–523); agent_core/commands/registry.py:44–51 +
    pare/agent.py:557–564 (the unguarded command exception
    flow — both unguarded: the framework's standard error
    path, no in-file cleanup step to skip);
    tests/test_mitm_commands.py:13–96 (the _Pool fake
    isError=False; test_up_invokes_launcher :51–61 mocks
    _launch_daemon to a canned "mitm daemon up (proxy :8080,
    ui :8081, control :8788)" and asserts only "daemon up");
    p5 kept-jsonl verdicts re-counted 16/1/0): all subagent
    rulings hold, NO flips — 29 ruled out + 1 cannot_tell.
    The single cannot_tell (p5:24, row 5 — line 24, the
    docstring claim "The `up` subcommand prints the mitmweb
    UI URL on its own line") is NOT resolvable in-repo: the
    external pare-mitm-daemon binary is not in this repo
    (_NOT_FOUND :12–14 points at `pip install -e
    ~/Projects/pare-mitm-mcp`) and the test suite mocks
    _launch_daemon (the mock's "ui :8081" is the test's own
    string, not the daemon's) — closed, not a finding. The
    subagent's five proposed findings re-adjudicated: F1 [W]
    [Low] "Dispatch description does not match actual source
    code" = the stale-brief deviation above (no code finding,
    no findings-table entry); F2 [Q][Low] "Dead
    FileNotFoundError in except clause at mitm.py:64" ruled
    out — unreachable (the only spawn is _launch_daemon
    :28–33, which converts FNE→DaemonNotFound at :32–33;
    communicate() :34 does not spawn) — defensive redundancy,
    both arms yield the same correct message, no trigger/
    consequence/skipped step, not the Q1/Q2 gap class; F3 [Q]
    [Low] "Unverifiable claim about external daemon behavior
    at mitm.py:24" = the p5:24 cannot_tell (not a finding);
    F4 [Q][Low] "p4 leads at lines 72–73 mislabeled as
    'unknown' kind" + F5 [Q][Low] "p2-B:82 lead mislabeled as
    p2 B (await)" = inventory lead-label artifacts, not code
    defects — recorded in findings.md Inventory quality (p2
    part-B synchronous-call mislabel instance #1 — :82; p4
    kind "unknown" instances #11–#13 — :72 lazy in-repo
    import / :73 local guard call / :77 MCP tool call). Final
    tallies: 30 leads = 0 findings + 29 ruled out + 1
    cannot_tell (p2:9 + p4:4 + p5:17). State files updated
    (findings.md Status 29→30 + mitm.py status paragraph +
    FULLY-adjudicated line + citation base 732b397→36065d1 +
    the Ruled-out bullet + Not-yet-covered 23→22 + mitm.py in
    the complete-files list + Inventory quality p2 part-B
    sync-call mislabel instance #1 + p4 kind "unknown"
    instances #11–#13 + checklist line marked [x];
    established_context.md dispatch-30 block appended — now
    2782 lines, so the NEXT dispatch's brief must verify the
    new wc -l; this entry). Gate: pytest --collect-only -q =
    670. Commit: audit docs only (findings.md, notes.md,
    established_context.md, pare_commands_mitm.1.verified.md);
    the 4 untracked leftovers stay untracked; out/ stays
    gitignored. Tally: 30 of 52 closed; fully adjudicated
    files now 20 (pare/agent.py A1; pare/tui/app.py zero;
    pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.py
    zero; scripts/smoke_worker_commands.py Q1;
    scripts/live_worker_lifecycle.py zero; bench/
    status_server.py Q2; pare/tui/panes/base.py zero;
    pare/commands/health.py W1; pare/project_slug.py zero;
    pare/arcticbase.py zero; scripts/smoke_networked_frida.py
    Q3; pare/capture_store.py zero; pare/handback.py zero;
    pare/tui/sources/mcp_console.py A3; pare/commands/
    worker.py W2+W3; pare/tui/widgets/transcript.py zero;
    pare/heartbeat.py W4; pare/repeat_guard.py zero;
    pare/commands/mitm.py zero). Next dispatch 31/52:
    pare/tui/session.py (30 leads: p2(5)+p3(4)+p4(5)+p5(16) —
    HAS p3 AND p4 leads; include BOTH the p3 and p4 schemas
    in the brief); re-check the egpu slot first.
  - 2026-11-23: dispatch 31/52 closed — pare/tui/session.py
    (30 leads: p2(5)+p3(4)+p4(5)+p5(16), single task 1/1;
    p1 = {"none": true}, verified pre-dispatch). No date
    rollover: quote check 21:30 + brief/dispatch 21:37 +
    subagent + synthesis re-adjudication + closeout + commit
    all 2026-11-23. One foreground reviewer-egpu (session
    ses_df5a865d5ffeVAjTnT89IbXDU8). Carry-BY-REFERENCE
    deviation again: the brief instructs the reviewer to read
    docs/audit/qwen/verified/established_context.md in full
    and verify wc -l = 2782 before adjudicating (user-
    approved deviation since dispatch 22; 2782 verified
    exactly at dispatch and confirmed in the RETURN). egpu
    slot check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu
    (used); Qwen3.8-27B-UD-Q6_K on main; gemma-4-26b-a4b-
    it-q4_k_m unloaded — 12th recorded slot deviation;
    proceeded per the dispatch-19 precedent (no impact —
    reviewer-egpu is pinned to the loaded Qwen3.6).
    Pre-dispatch mechanical quote check over all 30 kept
    leads: 30/30 hits, 0 mismatches, 3 benign span NOTEs
    (p5:8/36/123 — the quotes span the wrap boundary and
    match only as up-to-7-line spans, exact after
    normalization; script at
    /tmp/opencode/pare-audit/quote_check_session31.py,
    whitespace-normalized exact-line or up-to-7-line span
    containment). Rejects characterized pre-dispatch: the
    p5 rejects file is 198 not_json field-per-line
    fragments → 22 objects = 16 EXACT duplicates of kept
    leads + 6 gate failures (the line-split docstring
    artifact class, dispatches 14/16 — fails at lines
    4/49/50/113/121/139; family (a) raising-subscriber
    lines 49/50 (class docstring :50–51) + 139 (_dispatch
    docstring :138–140) — consistent: the inner try/except
    :142–147 catches-logs-continues so a raising subscriber
    never reaches _read_loop's :131–134; family (b) sync
    fan-out line 113 (subscribe docstring :113–114, class
    :48–51) — consistent: no await between :127 decode and
    :128 dispatch + single-threaded event loop + list()
    copy :141 → synchronous in-order fan-out; line 4 = the
    p5:4 family, line 121 = the p5:36 family — no lost
    leads, no new leads — canonical recover_fragments.py
    run, idempotent); p1–p4 rejects 0 bytes. Citation base:
    findings.md 36065d1→3c300b2 (verified: `git log
    050751e..HEAD -- pare bench scripts` is empty — the
    tree is code-identical; 3c300b2 is the dispatch-30
    audit-docs close). Subagent RETURN: Report written: no
    (write DENIED — 17th denied write of the audit, 17
    denied vs 4 non-denied); established_context.md wc -l:
    2782 (verified pre-dispatch); "Confirmed: 1 finding —
    [W][Low] p5:4/6/8/105 'cannot_tell' claims resolved as
    consistent after following agent_core chain —
    session.py:4,6,8,105"; "Ruled out: 29 leads (report has
    reasons)" (actual 30 closed) = the 18th recorded RETURN
    miscount (the report's Ruled-out section holds 26
    bullets + the F1 block's 4 cannot_tell resolutions =
    all 30; "29" matches neither — plain count slip, no
    lead changed class); "p5 verdicts seen: consistent=16
    contradicted=0 cannot_tell=0" = the subagent's
    ADJUDICATED tally, not raw (raw 12/4/0 — the 4
    cannot_tells at lines 4/6/8/105 resolved consistent;
    disclosed in the subagent's own Notes — not a miscount,
    dispatch-28 heartbeat precedent; contrast dispatch-29
    repeat_guard, where the report's own consistent-row list
    contradicted its tally); "Quote/schema mismatches:
    none"; "Unverifiable: none". Synthesis re-adjudication
    (own ranged reads — full re-read of session.py, all 147
    lines, so every in-file cite verified and all 30 lead
    quotes re-checked; agent_core/client.py in full, 153
    lines (agent_core 1.13.0 is an INSTALLED package, NOT in
    the repo — .venv/lib/python3.12/site-packages/agent_
    core/client.py — ctor :31–35 zero-I/O, connect :37–44,
    send :51–55 write-only, receive :57–69 ("Does NOT hold
    _read_lock" docstring :60–62, lock-free loop :65–69),
    close :71–80 idempotent, chat/command/command_stream
    :82–153 with `async with self._read_lock` :93/:116/
    :139 and readlines :99/:124/:147); repo-wide grep for
    DaemonConnection in pare/tui (session.py the sole code
    owner — app.py:438/:815 are comments); both dispatch
    scripts re-run (quote check 30/30 + 3 span NOTEs;
    rejects 198 → 22 = 16 EXACT + 6 gate fails + 0 new);
    p5 kept-jsonl verdicts re-counted 12/4/0): all
    subagent rulings hold, NO flips — 30 ruled out (26
    direct + 4 p5 cannot_tells resolved consistent cross-
    file via agent_core/client.py — the module docstring's
    DaemonConnection claims at lines 4/6/8/105: the
    docstring is ACCURATE). The RETURN's single "Confirmed"
    ([W][Low] over p5:4/6/8/105) re-adjudicated as the
    cannot_tell-resolution block mislabeled as a finding —
    the W1–W4 class requires an in-repo comment
    affirmatively asserting PRESENT in-repo behavior,
    falsified by a direct read; none exists — reclassified
    non-finding, no findings-table entry. Final tallies: 30
    leads = 0 findings + 30 ruled out (p2:5 + p3:4 + p4:5 +
    p5:16). State files updated (findings.md Status
    30→31 + session.py status paragraph + FULLY-
    adjudicated line + citation base 36065d1→3c300b2 +
    the Ruled-out bullet + Not-yet-covered 22→21 +
    session.py in the complete-files list + Inventory
    quality p2 part-B create_task mislabel instance #2 +
    p4 kind "db"/target "computed" over-labels instances
    #14–#18 + checklist line marked [x];
    established_context.md dispatch-31 block appended — now
    2896 lines, so the NEXT dispatch's brief must verify
    the new wc -l; this entry). Gate: pytest --collect-only
    -q = 670. Commit: audit docs only (findings.md,
    notes.md, established_context.md,
    pare_tui_session.1.verified.md); the 4 untracked
    leftovers stay untracked; out/ stays gitignored. Tally:
    31 of 52 closed; fully adjudicated files now 21
    (pare/agent.py A1; pare/tui/app.py zero; pare/tui/
    panes/uart.py A2; pare/tui/daemon_lifecycle.py zero;
    scripts/smoke_worker_commands.py Q1; scripts/
    live_worker_lifecycle.py zero; bench/status_server.py
    Q2; pare/tui/panes/base.py zero; pare/commands/
    health.py W1; pare/project_slug.py zero;
    pare/arcticbase.py zero; scripts/smoke_networked_frida.
    py Q3; pare/capture_store.py zero; pare/handback.py
    zero; pare/tui/sources/mcp_console.py A3;
    pare/commands/worker.py W2+W3; pare/tui/widgets/
    transcript.py zero; pare/heartbeat.py W4;
    pare/repeat_guard.py zero; pare/commands/mitm.py zero;
    pare/tui/session.py zero). Next dispatch 32/52:
    pare/tools/read_vault_doc.py (26 leads: p2(2)+p4(1)+
    p5(23) — HAS p4 leads (p1 and p3 are {"none": true}) —
    include the p4 schema in the brief); re-check the egpu
    slot first.
  - 2026-11-24: dispatch 32/52 closed — pare/tools/
    read_vault_doc.py (26 leads: p2:2 + p4:1 + p5:23, single
    task 1/1; p1 and p3 = {"none": true}, verified pre-
    dispatch). Date rolled over from dispatch 31's
    2026-11-23 (dispatch 32 ran 2026-11-24). One foreground
    reviewer-egpu (session ses_df4ebd099ffemj788cnyCsWt3q).
    Carry-BY-REFERENCE deviation again: the brief instructs
    the reviewer to read
    docs/audit/qwen/verified/established_context.md in full
    and verify wc -l = 2896 before adjudicating (user-
    approved deviation since dispatch 22; 2896 verified
    exactly at dispatch and confirmed in the RETURN). egpu
    slot check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu
    (P40, GPU1 UUID GPU-09ce5b4b-6459-e93f-404a-e972e7eb078c
    = SLOT_EGPU_DEVICE — matches); Qwen3.8-27B-UD-Q6_K on
    main; gemma-4-26b-a4b-it-q4_k_m unloaded — 13th recorded
    slot deviation; proceeded per the dispatch-19 precedent
    (no impact — reviewer-egpu is pinned to the loaded
    Qwen3.6). METHOD NOTE: the re-check ran via direct
    llama-server queries (egpu :8084, main :8081) instead of
    the manager /v1/models (:11434) — the manager token file
    /etc/llama/manager-token.env is 640 root:_llama-mgr,
    unreadable as `edible` (its not-world-readable state
    itself satisfies the S drift check). Pre-dispatch
    mechanical quote check over all 26 kept leads: 26/26
    hits, 0 mismatches, 1 benign span NOTE (p5:30 — the
    quote is fully contained on line 30, missing the line's
    leading `"`; script at
    /tmp/opencode/pare-audit/quote_check_read_vault_doc32.py).
    Rejects characterized pre-dispatch: the p5 rejects file
    is 1881 bytes / 6 well-formed quote_mismatch objects —
    a NEW sub-flavor vs the not_json fragment class (well-
    formed OBJECTS, not fragments): wrap spans (line 6
    spans the :5→:6 module-docstring wrap; five line-23
    rows span the :22→:23 `description` string wrap) —
    every quote a true substring once the adjacent string
    literals are dequoted/joined (verified mechanically);
    all verdict "consistent"; not a verification gap, no
    lost leads, no new leads; p1–p4 rejects 0 bytes.
    Citation base: 65db492 = dispatch-31 closeout (audit
    docs only); 3c300b2 = dispatch-30 closeout = current
    citation base; git log 050751e..HEAD --oneline -- pare
    bench scripts = 0 commits (tree code-identical);
    closeout moves the citation base 3c300b2→65db492.
    Subagent RETURN: write DENIED — 18th denied write of
    the audit (18 denied vs 4 non-denied); full report
    returned in the RETURN. "Ruled out: 26 leads" EXACT (no
    RETURN miscount this dispatch — contrast dispatch 31's
    18th recorded miscount); "p5 verdict tallies (RAW
    mechanical tallies over the kept jsonl): consistent=23,
    contradicted=0, cannot_tell=0" EXACT against raw (no p5
    miscount); "Quote/schema mismatches: none";
    "Unverifiable: none". Synthesis re-adjudication (own
    ranged reads — full re-read of read_vault_doc.py, all 61
    lines, so every in-file cite verified and all 26 lead
    quotes re-checked; agent_core/tools/base.py:1-40 (the
    Tool contract :28-30); agent_core/tools/executor.py:
    100-144 (the catch-all :130-131, CancelledError re-
    raised :128-129); agent_core/retrieval.py:55-79
    (get_document :57-72 — httpx GET :66-68, timeout 30.0
    at :30, ValueError :64-65 on path-traversal doc_id,
    404→FileNotFoundError :69-70, returns dict with keys id,
    name, collection, summary, content, metadata :60);
    agent_core/runtime.py:107-109 (agent.retrieval =
    RetrievalClient(...)) — all in
    .venv/lib/python3.12/site-packages/agent_core/; agent_
    core 1.13.0 is an INSTALLED package, NOT in the repo):
    spot-checked ruled-out leads p5:41 (both branches),
    p5:53, p5:58, p2-A:47, p2-A:50, p4:46 — all subagent
    rulings hold, NO flips. p4:46: kind "http" is GENUINE
    (RetrievalClient.get_document is an httpx GET); the
    over-label is `target: "computed"` (the "computed" value
    is the doc_id at :41; the effect is the retrieval-
    service call) — instance #19 of the p4 over-label
    family (#14–#18 were dispatch 31). Final tallies: 26
    leads = 0 findings + 26 ruled out (p2:2 + p4:1 + p5:23).
    State files updated (findings.md Status 31→32 +
    read_vault_doc.py status paragraph + FULLY-adjudicated
    line + citation base 3c300b2→65db492 + the Ruled-out
    bullet + Not-yet-covered 21→20 + read_vault_doc.py in
    the complete-files list + Inventory quality p4 over-
    label instance #19 + checklist line marked [x];
    established_context.md dispatch-32 block appended — now
    2992 lines, so the NEXT dispatch's brief must verify
    the new wc -l; this entry). Gate: pytest --collect-only
    -q = 670. Commit: audit docs only (findings.md,
    notes.md, established_context.md,
    pare_tools_read_vault_doc.1.verified.md); the 4
    untracked leftovers stay untracked; out/ stays
    gitignored. Tally: 32 of 52 closed; fully adjudicated
    files now 22 (pare/agent.py A1; pare/tui/app.py zero;
    pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.py
    zero; scripts/smoke_worker_commands.py Q1; scripts/
    live_worker_lifecycle.py zero; bench/status_server.py
    Q2; pare/tui/panes/base.py zero; pare/commands/
    health.py W1; pare/project_slug.py zero;
    pare/arcticbase.py zero; scripts/smoke_networked_frida.
    py Q3; pare/capture_store.py zero; pare/handback.py
    zero; pare/tui/sources/mcp_console.py A3;
    pare/commands/worker.py W2+W3; pare/tui/widgets/
    transcript.py zero; pare/heartbeat.py W4;
    pare/repeat_guard.py zero; pare/commands/mitm.py zero;
    pare/tui/session.py zero; pare/tools/read_vault_doc.py
    zero). Next dispatch 33/52: scripts/
    check_arcticbase_md_escaping.py (24 leads: p2(2)+p3(5)+
    p5(17) — HAS p3 leads; include the p3 schema in the
    brief); re-check the egpu slot first.
  - 2026-11-24: dispatch 33/52 closed — scripts/
    check_arcticbase_md_escaping.py (24 leads: p2:2 + p3:5
    + p5:17, single task 1/1; p1 and p4 = {"none": true},
    verified pre-dispatch; +1 recovered p3 rejects
    fragment adjudicated as a 25th lead). One foreground
    reviewer-egpu (session ses_df4a933d6ffe1wzr1NVTOcb8pC).
    Carry-BY-REFERENCE deviation again: the brief instructs
    the reviewer to read
    docs/audit/qwen/verified/established_context.md in full
    and verify wc -l = 2992 before adjudicating (user-
    approved deviation since dispatch 22; 2992 verified
    exactly at dispatch and confirmed in the RETURN). egpu
    slot check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu
    (P40); Qwen3.8-27B-UD-Q6_K on main; gemma-4-26b-a4b-it-
    q4_k_m unloaded — 14th recorded slot deviation;
    proceeded per the dispatch-19 precedent (no impact —
    reviewer-egpu is pinned to the loaded Qwen3.6). METHOD
    NOTE: the re-check ran via direct llama-server queries
    (egpu :8084, main :8081) instead of the manager
    /v1/models (:11434) — the manager token file
    /etc/llama/manager-token.env is 640 root:_llama-mgr,
    unreadable as `edible` (its not-world-readable state
    itself satisfies the S drift check). NEW GRANT: the
    brief granted the sibling ArcticBase checkout at
    /mnt/secondary/projects/ArcticBase (HEAD bbf9a7e)
    READ-ONLY, ranged reads only, SOLELY to resolve the 8
    cannot_tell_from_this_file p5 claims — first dispatch
    of the audit to use it; ArcticBase is a consumed
    dependency, never modified. Pre-dispatch quote check
    24/24 hits, 0 mismatches, 2 benign span NOTEs
    (p5:12/p5:13 — the line-68 quote omits one `"` of the
    `"""` triple-quote delimiter; fully contained on line
    68; scratch /tmp/opencode/pare-audit/
    quote_check_arcticbase33.py), + 1 known off_by_one
    (p5 lead 2 evidence_line 146 — evidence_quote "raise
    SystemExit(main())" sits on line 147; line 146 is
    `if __name__`). Rejects characterization (pre-
    dispatch, mechanical): the p5 rejects file is 153
    not_json field-per-line fragments that reassemble 1:1
    FULL-TUPLE-IDENTICAL with the 17 kept leads — a
    degenerate-format run recovered 2026-11-15 (this pass
    is one of the 29 zero-byte p5 passes); no gap, no
    lost leads, no new leads. The p3 rejects file is 1
    fragment (cap-truncated, all fields recoverable) =
    the audit's ONLY true lost lead — the line-79
    handle_starttag append — recovered into the brief as
    the 25th lead, cited "p3:79 (recovered)", quote
    verified against source line 79; p1/p2/p4 rejects 0
    bytes. Citation base: 2ea5d9c (the docs-only
    dispatch-32 closeout commit; 0 commits touch pare/
    bench/ scripts/ since 050751e, so tree code-
    identical); the live citation base moves
    65db492→2ea5d9c with this closeout. Subagent RETURN:
    write DENIED — 19th denied write of the audit (19
    denied vs 4 non-denied); the full report was returned
    in the RETURN; "Ruled out: 25 leads" EXACT (no RETURN
    miscount this dispatch); "p5 verdicts seen (raw
    tallies over kept jsonl): consistent=9, contradicted=
    0, cannot_tell_from_this_file=8" EXACT against the
    kept jsonl; "Quote/schema mismatches: none";
    "Unverifiable: none"; all 8 cannot_tells resolved
    consistent cross-file (ArcticBase bbf9a7e: render.py
    :21-33 `_make_md` + pyproject.toml:13 +
    MdViewer.svelte:32). Synthesis re-adjudication (the
    report never landed on disk — write denied): FULL
    RE-READ of the 147-line source (all in-file cites
    verified) + own ranged reads into ArcticBase
    (render.py:18-40 — the :21-33 `_make_md` is an exact
    mirror of PARE's build_renderer :42-60, the tasklists
    fallback `except Exception: pass` at :30-32 makes the
    docstring's "swallows the ImportError" accurate since
    ImportError ⊂ Exception; MdViewer.svelte:20-45 — the
    :32 iframe has no `sandbox` attribute; backend/
    pyproject.toml:1-25 — :13 `mdit-py-plugins>=0.4`) —
    spot-checks p2-A:38, p2-A:53, p5:5, p5:9, p5:15,
    p5:16, p3:79 (recovered) all hold; NO subagent ruling
    was flipped. Report persisted by synthesis to
    docs/audit/qwen/verified/
    scripts_check_arcticbase_md_escaping.1.verified.md.
    State updates: findings.md (tally 33 of 52; Status
    entry; FULLY-adjudicated paragraph — 23rd file;
    citation base 65db492→2ea5d9c; Ruled-out bullet; Not-
    yet-covered 19 of 52; checklist ticked);
    established_context.md dispatch-33 block appended —
    now 3107 lines, so the NEXT dispatch's brief must
    verify the new wc -l; this entry). Gate: pytest --
    collect-only -q = 670. Commit: audit docs only
    (findings.md, notes.md, established_context.md,
    scripts_check_arcticbase_md_escaping.1.verified.md);
    the 4 untracked leftovers stay untracked; out/ stays
    gitignored. Tally: 33 of 52 closed; fully adjudicated
    files now 23 (pare/agent.py A1; pare/tui/app.py zero;
    pare/tui/panes/uart.py A2; pare/tui/daemon_lifecycle.
    py zero; scripts/smoke_worker_commands.py Q1; scripts/
    live_worker_lifecycle.py zero; bench/status_server.py
    Q2; pare/tui/panes/base.py zero; pare/commands/
    health.py W1; pare/project_slug.py zero;
    pare/arcticbase.py zero; scripts/smoke_networked_frida.
    py Q3; pare/capture_store.py zero; pare/handback.py
    zero; pare/tui/sources/mcp_console.py A3;
    pare/commands/worker.py W2+W3; pare/tui/widgets/
    transcript.py zero; pare/heartbeat.py W4;
    pare/repeat_guard.py zero; pare/commands/mitm.py zero;
    pare/tui/session.py zero; pare/tools/read_vault_doc.py
    zero; scripts/check_arcticbase_md_escaping.py zero).
    Next dispatch 34/52: pare/tui/prefs.py (22 leads:
    p2(8)+p3(1)+p4(9)+p5(4) — HAS p3 leads; include the
    p3 schema in the brief); re-check the egpu slot
    first.
  - 2026-11-24: dispatch 34/52 closed — pare/tui/
    prefs.py (22 leads: p2:8 + p3:1 + p4:9 + p5:4,
    single task 1/1; p1 = {"none": true} (15 bytes),
    verified pre-dispatch). One foreground
    reviewer-egpu (session
    ses_df439b698ffeNjWyO5qMla3ppE). Carry-BY-REFERENCE
    deviation again: the brief instructs the reviewer
    to read docs/audit/qwen/verified/
    established_context.md in full and verify wc -l =
    3107 before adjudicating (user-approved deviation
    since dispatch 22; 3107 verified exactly at
    dispatch and confirmed in the RETURN). egpu slot
    check: Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu
    (P40); Qwen3.8-27B-UD-Q6_K on main;
    gemma-4-26b-a4b-it-q4_k_m unloaded — 15th recorded
    slot deviation; proceeded per the dispatch-19
    precedent (no impact — reviewer-egpu is pinned to
    the loaded Qwen3.6). METHOD NOTE: the re-check ran
    via direct llama-server queries (egpu :8084, main
    :8081) instead of the manager /v1/models (:11434) —
    the manager token file /etc/llama/manager-token.env
    is 640 root:_llama-mgr, unreadable as `edible`
    (its not-world-readable state itself satisfies the
    S drift check). NO ArcticBase grant (no
    cannot_tell_from_this_file p5 claims this
    dispatch). Pre-dispatch quote check 22/22 hits, 0
    mismatches, 0 NOTEs (+ 4/4 p5 evidence hits;
    scratch /tmp/opencode/pare-audit/
    quote_check_prefs34.py). Rejects characterization
    (pre-dispatch, mechanical): the p4 rejects file is
    4798 bytes / 81 not_json field-per-line fragments
    that reassemble 1:1 STREAM-ORDER-IDENTICAL (except
    the gate-stamped `file` field) with the 9 kept
    leads — a degenerate-format run recovered
    2026-11-15; no gap, no lost leads, no new leads.
    The p5 rejects file is 6549 bytes / 90 not_json
    fragments that reassemble to 10 objects: the 4
    kept leads (1:1 except `file`) plus 6 wrap-span
    extras — p5:5 (spans :3→:6), p5:6 (spans :5→:6),
    p5:23 (spans :23→:24), p5:31 (spans :31→:32),
    p5:55 (spans :55→:56), p5:69 (spans :68→:69) —
    each quote a true substring once the adjacent
    string literals are dequoted/joined (verified
    mechanically), all verdict "consistent"; not a
    verification gap, no lost leads, no new leads;
    left untouched for the step-8 manual p5-rejects
    review (dispatch-32 precedent). p1/p2/p3 rejects 0
    bytes. Citation base: 53a63f8 (the docs-only
    dispatch-33 closeout commit; 0 commits touch
    pare/ bench/ scripts/ since 050751e, so tree code-
    identical); the live citation base moves
    2ea5d9c→53a63f8 with this closeout. Subagent
    RETURN: write DENIED — 20th denied write of the
    audit (20 denied vs 4 non-denied); the full report
    was returned in the RETURN; "Ruled out: 21 leads"
    / "All 21 leads are ruled out" = 19th recorded
    RETURN miscount (the body covers all 22 — the 4
    p5 consistent claims were parked in the
    subagent's Notes and moved into Ruled-out per house
    style); "p5 verdicts seen (raw tallies over kept
    jsonl): consistent=4, contradicted=0,
    cannot_tell=0" EXACT against the kept jsonl;
    "Quote/schema mismatches: none"; "Unverifiable:
    none". Synthesis re-adjudication (the report never
    landed on disk — write denied): FULL RE-READ of
    the 90-line source (all in-file cites verified;
    grep for await/async def/create_task/asyncio = 0,
    backing the p2-B:1/p2-C:1 mislabel rulings) —
    spot-checks p2-A:35, p2-A:81, p2-A:84, p2-A:87,
    p2-B:1, p2-C:1, p3:72, p4:25, p4:77, p5:32, p5:68,
    p5:70 all hold; NO subagent ruling was flipped.
    p4:25 `kind: "env_read"` = instance #20 of the p4
    over-label family (#19 was dispatch 32's
    read_vault_doc p4:46; this file never reads
    os.environ). p5:70 nuance judged not a W finding:
    `data` is {} or json.loads output, so always
    JSON-serializable — no reachable non-OSError path
    out of the inner `except BaseException` (:81); the
    W class requires an in-repo comment falsified by a
    direct read. Report persisted by synthesis to
    docs/audit/qwen/verified/pare_tui_prefs.1.verified.md.
    State updates: findings.md (tally 34 of 52;
    Status entry; FULLY-adjudicated paragraph — 24th
    file; citation base 2ea5d9c→53a63f8; Ruled-out
    bullet; Not-yet-covered 18 of 52; checklist
    ticked); established_context.md dispatch-34 block
    appended — now 3224 lines, so the NEXT dispatch's
    brief must verify the new wc -l; this entry).
    Gate: pytest --collect-only -q = 670. Commit:
    audit docs only (findings.md, notes.md,
    established_context.md, pare_tui_prefs.1.verified.
    md); the 4 untracked leftovers stay untracked;
    out/ stays gitignored. Tally: 34 of 52 closed;
    fully adjudicated files now 24 (pare/agent.py A1;
    pare/tui/app.py zero; pare/tui/panes/uart.py A2;
    pare/tui/daemon_lifecycle.py zero;
    scripts/smoke_worker_commands.py Q1;
    scripts/live_worker_lifecycle.py zero;
    bench/status_server.py Q2; pare/tui/panes/base.py
    zero; pare/commands/health.py W1;
    pare/project_slug.py zero; pare/arcticbase.py zero;
    scripts/smoke_networked_frida.py Q3;
    pare/capture_store.py zero; pare/handback.py zero;
    pare/tui/sources/mcp_console.py A3;
    pare/commands/worker.py W2+W3; pare/tui/widgets/
    transcript.py zero; pare/heartbeat.py W4;
    pare/repeat_guard.py zero; pare/commands/mitm.py
    zero; pare/tui/session.py zero;
    pare/tools/read_vault_doc.py zero;
    scripts/check_arcticbase_md_escaping.py zero;
    pare/tui/prefs.py zero). Next dispatch 35/52:
    pare/tui/sources/fake_console.py (22 leads:
    p3(17)+p5(5) — HAS p3 leads; include the p3 schema
    in the brief); re-check the egpu slot first; the
    brief must verify the NEW established_context.md
    wc -l.
  - 2026-11-24: dispatch 35/52 closed — pare/tui/
    sources/fake_console.py (22 leads: p3:17 +
    p5:5, single task 1/1; p1/p2/p4 = {"none":
    true} (15 bytes each), verified pre-dispatch).
    One foreground reviewer-egpu (session
    ses_df3d7939dffe7Z676qG4TnYeKi). Carry-BY-
    REFERENCE deviation again: the brief instructs
    the reviewer to read
    docs/audit/qwen/verified/
    established_context.md in full and verify
    wc -l = 3224 before adjudicating (user-approved
    deviation since dispatch 22; 3224 verified
    exactly at dispatch and confirmed in the
    RETURN). egpu slot check:
    Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on egpu
    (P40); Qwen3.8-27B-UD-Q6_K on main;
    gemma-4-26b-a4b-it-q4_k_m unloaded — 16th
    recorded slot deviation; proceeded per the
    dispatch-19 precedent (no impact — reviewer-
    egpu is pinned to the loaded Qwen3.6). METHOD
    NOTE: the re-check ran via direct llama-server
    queries (egpu :8084, main :8081) instead of
    the manager /v1/models (:11434) — the manager
    token file /etc/llama/manager-token.env is 640
    root:_llama-mgr, unreadable as `edible` (its
    not-world-readable state itself satisfies the
    S drift check). NO ArcticBase grant needed:
    the single cannot_tell (p5:50) references
    pare_hardware_mcp/ringbuffer.py, absent from
    the repo, the venv, and the ArcticBase
    checkout (confirmed by find) — stands as
    cannot_tell. Pre-dispatch quote check 22/22
    hits, 0 mismatches, 0 NOTEs (+ 4/4 p5 evidence
    hits; scratch /tmp/opencode/pare-audit/
    quote_check_fake_console35.py). Rejects
    characterization (pre-dispatch, mechanical):
    the p5 rejects file is 7913 bytes / 108
    not_json line-fragments that reassemble to 12
    objects = the 5 kept leads (1:1 except
    `file`) + 7 extras — six `dropped`-bullet
    sub-claims (rejects line attribution :16 ×3
    and :17 ×3, over source docstring :15–:18:
    pure function of (cursor, oldest_retained);
    recomputed on every read; does not drain to
    zero after being reported; the counted bytes
    are excluded from data; they fell off the front
    of the ring buffer; they were never returned) +
    one class-docstring claim (rejects line :30,
    the class docstring at :29–:30: read() reports
    the scripting conditions the way
    console_read would; its raw quote line carries
    an unescaped `"""`, the only object that does
    not strictly re-parse); 11 consistent + 1
    cannot_tell; not a verification gap, no lost
    leads, no new leads; deferred to the step-8
    manual p5-rejects review (dispatch-32
    precedent). p1/p2/p3/p4 rejects 0 bytes.
    Citation base: d417ea4 (the docs-only
    dispatch-34 closeout commit; 0 commits touch
    pare/ bench/ scripts/ since 050751e, so tree
    code-identical); the live citation base moves
    53a63f8→d417ea4 with this closeout. Subagent
    RETURN: write DENIED — 21st denied write of
    the audit (21 denied vs 4 non-denied); the
    full report was returned in the RETURN; "Ruled
    out: 17 leads" = 20th recorded RETURN miscount
    (the body covers all 22 — the 5 p5 entries
    were parked in the subagent's Notes and moved
    into Ruled-out per house style); "p5 verdicts
    seen (raw tallies over kept jsonl):
    consistent=4, contradicted=0, cannot_tell=1"
    EXACT against the kept jsonl; "Quote/schema
    mismatches: none"; "Unverifiable: none".
    Synthesis re-adjudication (the report never
    landed on disk — write denied): FULL RE-READ
    of the 108-line source (all in-file cites
    verified; grep for await|asyncio|Lock|thread|
    Thread = 0, backing the sync-only-TUI p3
    ruling — the four `async def` bodies at
    :73/:76/:79/:85 are fully synchronous) —
    spot-checks p3:44, p3:52, p3:81, p3:87,
    p5:19, p5:20, p5:47, p5:49, p5:50 all hold;
    NO subagent ruling was flipped. p5:20 nuance
    judged not a W finding: the inclusive end of
    the :98 filter is next_cursor, the read's
    terminal cursor — the interval it traversed —
    so a gap recorded exactly at the terminal
    cursor is reported by that read; that matches
    the docstring. p5:50 cannot_tell confirmed:
    the cross-file referent
    (pare_hardware_mcp/ringbuffer.py:173-182,
    cited in-tree at :12-13; no lead cites
    :12-13) is absent from the repo, the venv, and
    the ArcticBase checkout (confirmatory find
    returned nothing); the :52 clamp implements
    the stated constraint; no contradiction.
    Report persisted by synthesis to
    docs/audit/qwen/verified/
    pare_tui_sources_fake_console.1.verified.md.
    State updates: findings.md (tally 35 of 52;
    Status entry; FULLY-adjudicated paragraph —
    25th file; citation base 53a63f8→d417ea4;
    Ruled-out bullet; Not-yet-covered 17 of 52;
    checklist ticked); established_context.md
    dispatch-35 block appended — now 3365 lines,
    so the NEXT dispatch's brief must verify the
    new wc -l; this entry). Gate: pytest
    --collect-only -q = 670. Commit: audit docs
    only (findings.md, notes.md,
    established_context.md,
    pare_tui_sources_fake_console.1.verified.md);
    the 4 untracked leftovers stay untracked;
    out/ stays gitignored. Tally: 35 of 52 closed;
    fully adjudicated files now 25 (pare/agent.py
    A1; pare/tui/app.py zero;
    pare/tui/panes/uart.py A2;
    pare/tui/daemon_lifecycle.py zero;
    scripts/smoke_worker_commands.py Q1;
    scripts/live_worker_lifecycle.py zero;
    bench/status_server.py Q2;
    pare/tui/panes/base.py zero;
    pare/commands/health.py W1;
    pare/project_slug.py zero; pare/arcticbase.py
    zero; scripts/smoke_networked_frida.py Q3;
    pare/capture_store.py zero; pare/handback.py
    zero; pare/tui/sources/mcp_console.py A3;
    pare/commands/worker.py W2+W3;
    pare/tui/widgets/transcript.py zero;
    pare/heartbeat.py W4; pare/repeat_guard.py
    zero; pare/commands/mitm.py zero;
    pare/tui/session.py zero;
    pare/tools/read_vault_doc.py zero;
    scripts/check_arcticbase_md_escaping.py zero;
    pare/tui/prefs.py zero;
    pare/tui/sources/fake_console.py zero). Next
    dispatch 36/52: pare/tools/static_analyze.py
    (21 leads: p2(1)+p4(2)+p5(18) — HAS p4 leads;
    include the p4 schema in the brief); re-check
    the egpu slot first; the brief must verify the
    NEW established_context.md wc -l.
  - 2026-11-24: dispatch 36/52 closed —
    pare/tools/static_analyze.py (21 leads:
    p2(1)+p4(2)+p5(18), single task 1/1; p1/p3 =
    {"none": true} (15 bytes each), verified
    pre-dispatch). Zero findings, all 21 ruled
    out. PROVENANCE (corrected 2026-11-24 on the
    operator's account, replacing "the reviewer
    run and adjudication were completed in the
    prior session" — that was inferred from the
    artifacts being coherent, not told): the
    dispatch-36 SESSION WAS STOPPED by the
    operator while it was still running. It had
    already written findings.md, the verified
    report and the established_context.md
    dispatch-36 block; it never wrote the ledger
    entry or committed. The adjudication content
    it left behind was then verified COMPLETE and
    correct independently before the commit: all
    21 leads are adjudicated in the report (p2:48,
    p4:45, p4:47 + 18 p5 entries, both :23 rows
    included, matching the kept jsonl row-for-row,
    6 cannot_tell at p5:5/24/25/26/27/36), and
    every cross-file citation re-checks against
    the real tree — /mnt/secondary/apk-re-agents
    HEAD 794844b as recorded, pipeline.py present,
    AGENT_NAMES at :26-30 (the subagent's ":36"
    cite imprecise as the block already notes),
    job_dir findings at :60, the /work translate
    at :135. A stopped session is therefore NOT
    assumed to have produced partial adjudication
    here; it was measured. RE-VERIFIED
    MECHANICALLY before committing, from the kept
    jsonl and the tree rather than from the
    report: leads 21 (p2:1 + p4:2 + p5:18; p1/p3
    none); p5 raw tallies consistent=12
    contradicted=0 cannot_tell=6 (EXACT vs both
    the report and the RETURN); quote check 21/21
    hits, 0 mismatches; p5 rejects 12065 bytes /
    171 not_json fragments as recorded; full
    58-line source re-read, every ruling
    re-checked; no ruling flipped. Load-bearing
    cross-file cites re-verified against the
    INSTALLED agent_core 1.13.0, not memory:
    executor.py:130-131 is the catch-all
    (`except Exception as exc:` / `return f"Error
    in {name}: {exc}"`); base.py:28-30 carries
    the "Unhandled exceptions are caught by the
    executor and converted" contract;
    _validate_requires (executor.py:66-73) tests
    `hasattr` ONLY, so the default None
    apk_re_agents_client passes registration and
    the failure lands on :47 (AttributeError) →
    executor catch-all, exactly as the p4:45
    ruling states; the two RuntimeError raises
    are _http.py:81 (state == "failed") and :85
    (deadline) — the two docstring-declared modes
    the :48 `except RuntimeError` guards.
    Citation base re-checked: `git log --oneline
    050751e..HEAD -- pare/ bench/ scripts/`
    returns nothing, so the cited tree is
    code-identical. Gate: pytest --collect-only
    -q = 670.
    SLOT CHECK — METHOD CORRECTED: the manager
    /v1/models (:11434) IS queryable as `edible`
    with the user token copy
    ~/.config/llama/manager-token (the same file
    opencode's own provider config reads). The
    METHOD NOTEs from dispatches 33-36 that call
    the token unreadable refer to
    /etc/llama/manager-token.env (640
    root:_llama-mgr); the direct llama-server
    fallback (:8084/:8081) is NOT needed from
    here on. Measured via the manager:
    Qwen3.6-35B-A3B-UD-IQ4_NL_XL
    loaded_on=["egpu"], Qwen3.8-27B-UD-Q6_K on
    main, gemma-4-26b-a4b-it-q4_k_m unloaded.
    SLOT EXPECTATION RE-SPECIFIED (stop the
    clock): the "egpu slot free" phrasing had
    produced a recorded "deviation" on 17
    consecutive dispatches while step 2's own
    text in this file already states the
    requirement is a LOADED, IDLE model. The
    check is now: the reviewer model is resident
    on egpu and no request is in flight. No
    further deviation notes unless that fails.
    HANDOVER (operator decision, 2026-11-24):
    from this dispatch on the orchestrating
    Claude session launches the reviewer itself
    (`opencode run --agent reviewer-egpu -m
    local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`,
    foreground, one file at a time) and closes
    the dispatch out, instead of the operator
    couriering briefs and RETURNs. The
    adjudicate-then-persist gate is UNCHANGED
    and structural, not a prompt convention:
    reviewer-egpu's agent config
    (~/.config/opencode/agents/reviewer-egpu.md)
    denies `edit` outside .superpowers/sdd/*, and
    `--auto` auto-approves only permissions that
    are not explicitly denied — so the reviewer
    still cannot write into docs/audit/ and its
    report still arrives in the RETURN for
    re-adjudication. That gate is what has caught
    the RETURN miscounts (21 recorded) and the
    synthesis-side flips, so it stays. Escalate
    to the operator on: any CONFIRMED finding,
    any synthesis-side flip, any grant outside
    the repo, any product-code change.
    State updates: findings.md (tally 36 of 52;
    Status entry; FULLY-adjudicated paragraph —
    26th file; Ruled-out bullet; Not-yet-covered
    16 of 52; checklist ticked);
    established_context.md dispatch-36 block
    appended — now 3565 lines, so the NEXT
    dispatch's brief must verify that wc -l; this
    entry. Commit: audit docs only (findings.md,
    notes.md, established_context.md,
    pare_tools_static_analyze.1.verified.md); the
    4 untracked leftovers stay untracked; out/
    stays gitignored. Tally: 36 of 52 closed;
    fully adjudicated files now 26
    (+ pare/tools/static_analyze.py zero). Next
    dispatch 37/52: pare/tools/_http.py (20
    leads: p1(5)+p4(3)+p5(12) — HAS p1 leads;
    include the p1 schema in the brief).
  - 2026-11-24: dispatch 37/52 closed —
    pare/tools/_http.py (21 leads: 20 kept
    p1(5)+p4(3)+p5(12) + 1 RECOVERED pre-dispatch
    from the p1 rejects file; p2/p3 = {"none":
    true} (15 bytes each), verified pre-dispatch).
    Zero findings, all 21 ruled out. FIRST
    dispatch launched by the orchestrating session
    itself under the 2026-11-24 handover:
    `opencode run --agent reviewer-egpu -m
    local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL --auto`,
    foreground, one request in flight. The
    structural write gate HELD under --auto as
    predicted: `✗ Write
    docs/audit/qwen/verified/
    pare_tools__http.1.verified.md failed /
    Permission denied: edit` — 23rd denied write;
    the reviewer returned the full report in its
    RETURN and synthesis persisted it after
    re-adjudication. (`--auto` auto-approves only
    permissions that are not EXPLICITLY denied,
    and reviewer-egpu's agent config denies edit
    outside .superpowers/sdd/* — so automating the
    launch did not weaken the gate. Confirmed by
    observation, not by assumption.)
    RECOVERED LEAD (new practice): the p1 rejects
    file held exactly one row, reason
    quote_mismatch — a real `await asyncio.sleep(
    poll_interval_s)` lead cited at :88 when the
    statement is at :89. The gate was RIGHT to
    reject an unverifiable citation; the lead was
    sound, so it went into the brief as p1-rec:89
    with the corrected span rather than being
    deferred to the step-8 review. This file's
    dispatch therefore covered 21 leads, not 20.
    TWO RETURN CORRECTIONS, both recorded classes:
    (1) p5 tally reported consistent=10
    cannot_tell=2 against a MEASURED consistent=11
    contradicted=0 cannot_tell=1 — p5:33 is
    `consistent` in the jsonl and the RETURN's own
    Ruled-out line rules it out AS consistent,
    contradicting its own Notes; 22nd recorded
    RETURN miscount. (2) "Ruled out: 21" covered
    20 in the body, p5:26 parked in Notes only —
    moved to Ruled-out per house style. No
    subagent ruling flipped.
    SYNTHESIS RESOLVED WHAT THE RETURN SKIPPED:
    the brief asked explicitly for the
    httpx.AsyncClient LIFECYCLE behind p4:37 and
    the RETURN answered only "zero-I/O
    construction". Measured: the client is built
    ONCE per daemon process at
    pare/agent.py:171-172 (not per call) and
    `close()` (_http.py:39-40) has NO caller
    anywhere in pare/ (grep). One unclosed
    connection pool per process, released at
    process exit, behind
    enable_apk_re_agents=False (pare/config.py:37)
    — no accumulation, no operator-visible effect,
    so recorded as an observation BELOW the
    finding bar, not a Q finding. A later dispatch
    finding a per-CALL construction site would be
    new.
    Pre-dispatch mechanical checks: quote check
    20/20 kept leads, 0 mismatches; p5 evidence
    11/11 of the 11 cited; p5 rejects 7804 bytes /
    108 not_json line-fragments reassemble to
    exactly the 12 kept leads, 1:1, zero extras,
    zero unparsed tail — no lost leads;
    p2/p3/p4 rejects 0 bytes. Citation base
    050751e→b349c25, tree code-identical
    (`git log --oneline 050751e..HEAD -- pare/
    bench/ scripts/` returns nothing).
    SLOT CHECK via the manager (the corrected
    method, dispatch-36): Qwen3.6-35B-A3B-UD-
    IQ4_NL_XL loaded_on=["egpu"] home_slot=egpu,
    Qwen3.8-27B-UD-Q6_K on main, gemma unloaded.
    Resident and idle = the requirement; under the
    re-specified check this is NOT a deviation, so
    the 17-dispatch run of deviation notes ends
    here.
    NEW FINDING ABOUT THE INVENTORY ITSELF —
    REFLOWED-QUOTE REJECTS ARE NOT MARGINAL IN THE
    TAIL. Measured across all 14 remaining files
    (scratch census, grouped by each row's own
    file field; quote hits 100% and evidence hits
    100% on every kept set, and every file
    reconciles with the findings.md checklist
    exactly — 101 kept leads over the 14): several
    files' rejects reassemble to objects that are
    NOT in the kept set, because the model quoted
    a docstring SENTENCE the source wraps across
    lines and the single-line gate cannot validate
    it. pare/tui/widgets/approval.py keeps 1 of 11
    claims and pare/tui/sources/base.py keeps 1 of
    10; pare/config.py 2 of 8, pare/cli.py 1 of 5
    (3 of its extras are the same claim emitted
    three times), pare/tools/publish_finding.py 9
    of 11, pare/tui/widgets/statusbar.py 11 of 13
    (+859 unparsed tail chars), pare/commands/
    _frida.py 15 of 16. The deferral to the step-8
    manual p5-rejects review (dispatch-32
    precedent) was proportionate at a few
    fragments against 40+ kept leads; at 1-of-11
    it is not, and approval.py's unverified claims
    are the SECURITY-shaped ones (critical never
    offers approve-once; justification required;
    Escape must deny; clip_args on
    attacker-influenced bytes) — exactly the
    step-7 X-surface walk targets. ACTION:
    docs/audit/qwen/reflow.py committed this
    dispatch — it reassembles a rejects file and
    maps each extra to the minimal source span
    whose whitespace-normalized join contains the
    quote, so the lead is dispatchable as
    p5-rec:<start>-<end>. Smoke-tested:
    approval.py 9 of 10 resolved (1 genuinely
    unresolvable), sources/base.py 9 of 9.
    Dispatches 38+ carry these in the brief; the
    step-8 manual review still owns anything
    reflow.py cannot resolve. Tooling lives in the
    repo, not /tmp (round-1 lesson).
    Gate: pytest --collect-only -q = 670.
    State updates: findings.md (tally 37 of 52;
    Status per-file paragraph; FULLY-adjudicated
    sentence — 27th file; Ruled-out entry;
    Not-yet-covered 15 of 52; checklist ticked);
    established_context.md dispatch-37 block
    appended — now 3633 lines, so the NEXT
    dispatch's brief must verify that wc -l; this
    entry. Commit: audit docs + the one new audit
    tool (findings.md, notes.md,
    established_context.md,
    pare_tools__http.1.verified.md, reflow.py); the
    4 untracked leftovers stay untracked; out/
    stays gitignored. Tally: 37 of 52 closed;
    fully adjudicated files now 27
    (+ pare/tools/_http.py zero). Next dispatch
    38/52: pare/tools/publish_finding.py (17 kept
    leads: p2(2)+p4(6)+p5(9) — HAS p2 and p4
    leads; include both schemas — plus 2
    reflow-resolved p5-rec leads from the rejects,
    run reflow.py for the spans).
  - 2026-11-24: dispatch 38/52 closed —
    pare/tools/publish_finding.py (19 leads: 17
    kept p2(2)+p4(6)+p5(9) + 2 RECOVERED
    pre-dispatch from the p5 rejects via
    docs/audit/qwen/reflow.py; p1/p3 = {"none":
    true} (15 bytes each), verified pre-dispatch).
    Zero findings, all 19 ruled out. Second
    self-launched dispatch; 24th denied write, so
    the structural gate held again under --auto
    and the report came back in the RETURN.
    FIRST DISPATCH TO CARRY REFLOW-RESOLVED LEADS.
    p5-rec:38-39 (the quote spans two adjacent
    string literals inside `description`) and
    p5-rec:83-85 (the quote spans a multi-line `#`
    comment) were both adjudicated consistent and
    TRUE. Neither would have been verified under
    the old practice — both were sitting in the
    rejects file as not_json fragments.
    COUNTS CLEAN — the first dispatch since 32
    with NO RETURN miscount: "Ruled out: 19"
    matches the body (2+1+2+1+2+9+2) and the p5
    tally consistent=9 contradicted=0
    cannot_tell=0 is EXACT against the kept jsonl.
    established_context.md wc -l 3633 confirmed in
    the RETURN as the brief required.
    TWO SYNTHESIS CORRECTIONS, neither changing a
    ruling: (1) the RETURN's Notes enumerate FOUR
    ArcticBaseError subclasses (NotConfigured,
    Unreachable, PublishFailed, UnpublishableKind)
    when there are FIVE — ContentTooLarge
    (pare/arcticbase.py:61) omitted. All five
    subclass ArcticBaseError so p2:82 stands, but
    the slip is worth recording because the
    reviewer was adjudicating the :83-85 comment
    that says "five candidates" and its own list
    contradicted the claim under test; same class
    as dispatch 36's imprecise :36 AGENT_NAMES
    cite. The comment is TRUE: five subclasses,
    five candidates. (2) "failure returns JSON
    error, finding not lost" overstates the code.
    The brief asked what happens to a finding that
    fails to publish; measured, it is REPORTED
    (with the failing class named via
    type(exc).__name__, :86), not retried and not
    spooled — no queue, no second attempt, and the
    markdown exists only in the conversation that
    produced it. That is the documented posture
    (pare/config.py:44-48), not a defect, so no
    finding; but "not lost" is the wrong word for
    "reported" and the established-context block
    now says so.
    Synthesis verified the two hierarchies the
    handlers rest on, rather than taking the
    RETURN's word: ProjectSlugError
    (project_slug.py:45) over NoProjectError (:49)
    and InvalidStoredSlugError (:53);
    ArcticBaseError (arcticbase.py:45) over all
    five subclasses (:49/:53/:57/:61/:65), with
    transport errors wrapped into Unreachable at
    arcticbase.py:100. Also recorded: p4 4-of-6
    kind over-label (:65/:68/:69 local computation
    and the marker-file read, :78 zero-network
    construction; the only real effects are
    :80/:81, both inside the :82 handler).
    Pre-dispatch mechanical checks: quote check
    17/17 kept leads, 0 mismatches; p5 evidence
    9/9 of the 9 cited; the p5 rejects file (99
    not_json line-fragments) reassembles to the 9
    kept leads + the 2 recovered leads above and
    nothing else; p1/p2/p3/p4 rejects 0 bytes.
    Citation base 050751e→28ef2db, tree
    code-identical. Slot check via the manager:
    Qwen3.6-35B-A3B-UD-IQ4_NL_XL
    loaded_on=["egpu"], Qwen3.8-27B-UD-Q6_K on
    main, gemma unloaded — resident and idle, not
    a deviation under the re-specified check.
    Gate: pytest --collect-only -q = 670.
    State updates: findings.md (tally 38 of 52;
    Status per-file paragraph; FULLY-adjudicated
    sentence — 28th file; Ruled-out entry;
    Not-yet-covered 14 of 52; checklist ticked);
    established_context.md dispatch-38 block
    appended — now 3695 lines, so the NEXT
    dispatch's brief must verify that wc -l; this
    entry. Commit: audit docs only (findings.md,
    notes.md, established_context.md,
    pare_tools_publish_finding.1.verified.md); the
    4 untracked leftovers stay untracked; out/
    stays gitignored. Tally: 38 of 52 closed;
    fully adjudicated files now 28
    (+ pare/tools/publish_finding.py zero). Next
    dispatch 39/52: pare/commands/_frida.py (16
    kept leads: p2(1)+p5(15) — plus 1
    reflow-resolved p5-rec lead, run reflow.py for
    the span).

  - 2026-11-24: dispatch 39/52 closed —
    pare/commands/_frida.py (17 leads: 16 kept
    p2(1)+p5(15) + 1 RECOVERED pre-dispatch from
    the p5 rejects via reflow.py; p1/p3/p4 =
    {"none": true} (15 bytes each), verified
    pre-dispatch). Zero findings, all 17 ruled
    out — AFTER THE AUDIT'S THIRD SYNTHESIS-SIDE
    FLIP. 25th denied write; third self-launched
    dispatch.
    THE FLIP: the subagent filed F1 [W][Low]
    "Docstring misstates where unavailability
    enforcement occurs" against _frida.py:23,
    arguing that "enforcement stays in
    RiskAwareToolPool.call_tool" is false because
    the unavailability check happens locally at
    :45-47 and the pool never calls
    `unavailable()`. Flipped to ruled out on
    three grounds, in order of decisiveness:
    (1) THE CLAIM UNDER TEST WAS THE INVENTORY'S
    PARAPHRASE. The lead's quote is "Advisory
    only — enforcement stays in
    RiskAwareToolPool.call_tool. Its value"; the
    lead's `claim` field reads "Enforcement OF
    THE UNAVAILABILITY STATUS stays in
    RiskAwareToolPool.call_tool". The p5 pass
    inserted a narrowing qualifier the docstring
    does not contain, and the subagent
    adjudicated the paraphrase rather than the
    quote. Recorded as a NEW ARTIFACT CLASS, p5
    PARAPHRASE DRIFT, in findings.md Inventory
    quality — the `claim` field is the pass's
    reading of the quote and may be narrower than
    it; adjudicate the QUOTE.
    (2) THE SENTENCE IS INHERITED VERBATIM.
    `unavailable()` (:20-32) is a thin wrapper
    over mgr.unavailable_reason(worker) (:32),
    and agent_core's
    WorkerManager.unavailable_reason docstring
    opens with the SAME sentence: "Advisory only
    — enforcement stays at
    RiskAwareToolPool.call_tool". PARE did not
    invent the claim; it carried the upstream
    contract line onto its wrapper.
    (3) IT IS TRUE ON THE PLAIN READING, verified
    end to end: `unavailable()` returns a string
    or None and enforces nothing; `call` uses it
    only to short-circuit before the prompt
    (:45-47), exactly as the next docstring
    sentence says; and the pool is what enforces
    — gate at risk_pool.py:504, operator approval
    at :511-521, and the hard failure for a
    specless worker at
    client_pool._ensure_connected (`raise KeyError
    (f"no worker named {worker!r} in this
    pool")`). Remove `unavailable()` and the call
    is still gated and still fails.
    CROSS-FILE RESOLUTION 8 OF 8 — the best rate
    of any dispatch so far (all 8 cannot_tell
    claims resolved: p5:4/:6/:23/:25/:26/:39/
    :41/:42). Synthesis re-verified every
    agent_core cite the subagent used rather than
    inheriting it (risk.py:63-64,
    risk_pool.py:454/:504/:511/:536-541,
    manager.py unavailable_reason,
    capture/layer.py:62-70,
    client_pool._ensure_connected) and EXTENDED
    two of them: p5:26's second half (the
    subagent verified only the approval-prompt
    half and not "then fails with KeyError" — the
    docstring is accurate down to the exception
    type), and layer.py:67-68 for the
    never-stub-an-error case.
    capture=False SEMANTICS SETTLED (both halves
    of the :41-43 claim, which the brief asked to
    be verified separately): the capture layer
    writes the record UNCONDITIONALLY before any
    substitution decision (capture/layer.py:
    62-66) and the pool passes
    `substitute=capture` (risk_pool.py:539), so
    layer.py:69-70 returns the real payload.
    capture=False disables SUBSTITUTION, never
    STORAGE. Recorded in established context.
    RETURN COUNTING ISSUE, NEW SUB-CLASS (23rd
    recorded): the "p5 verdicts seen" line
    reported the subagent's OWN
    post-adjudication reclassification
    (consistent=15 contradicted=1 cannot_tell=0)
    instead of the inventory's raw tally, which
    is consistent=7 contradicted=0
    cannot_tell=8. The field exists so a later
    reader can separate the pass's verdicts from
    the reviewer's; both numbers are now in the
    report.
    Pre-dispatch mechanical checks: quote check
    16/16 kept leads, 0 mismatches; p5 evidence
    7/7 of the 7 cited; the p5 rejects file (144
    not_json line-fragments) reassembles to the
    15 kept leads + the 1 recovered lead and
    nothing else; p1/p2/p3/p4 rejects 0 bytes.
    Citation base 050751e→1e4bb0c, tree
    code-identical. Slot check via the manager:
    Qwen3.6 resident on egpu, Qwen3.8-27B on
    main, gemma unloaded — resident and idle.
    Brief built by docs/audit/qwen/mkbrief.py
    (committed 1e4bb0c), which derives every
    count, the {"none": true} sizes, the
    established_context.md line count and the
    reflow spans from measurement instead of
    transcription.
    Gate: pytest --collect-only -q = 670.
    State updates: findings.md (tally 39 of 52;
    Status per-file paragraph; FULLY-adjudicated
    sentence — 29th file; Ruled-out entry; the
    new p5-paraphrase-drift class under Inventory
    quality; Not-yet-covered 13 of 52; checklist
    ticked); established_context.md dispatch-39
    block appended — now 3759 lines, so the NEXT
    dispatch's brief must verify that wc -l; this
    entry. Commit: audit docs only (findings.md,
    notes.md, established_context.md,
    pare_commands__frida.1.verified.md); the 4
    untracked leftovers stay untracked; out/
    stays gitignored. Tally: 39 of 52 closed;
    fully adjudicated files now 29
    (+ pare/commands/_frida.py zero). Next
    dispatch 40/52: pare/tui/widgets/statusbar.py
    (16 kept leads: p3(4)+p5(12) — HAS p3 leads;
    include the p3 schema — plus 2
    reflow-resolved p5-rec leads and ONE
    unreassembled rejects tail (859 chars) to
    characterize pre-dispatch).

  - 2026-11-24: dispatch 40/52 closed —
    pare/tui/widgets/statusbar.py (20 leads: 16
    kept p3(4)+p5(12) + 3 RECOVERED via
    reflow.py + 1 HAND-TRANSCRIBED; p1/p2/p4 =
    {"none": true} (15 bytes each)). Zero
    findings, all 20 ruled out. 26th denied
    write; fourth self-launched dispatch.
    MEASURED PRE-DISPATCH AND PUT IN THE BRIEF:
    the file has ZERO `await`, ZERO `async def`
    and ZERO `try:` — which is WHY p1/p2/p4 are
    empty, and which means no p3 lead here can be
    a lost-update-across-an-await. Stating that in
    the brief turned four p3 leads from "judge the
    concurrency" into "say why each assignment is
    safe", and the reviewer did exactly that.
    A REASSEMBLER BUG OF MINE, FOUND AND FIXED
    THIS DISPATCH (commit 3c2a76e). While
    characterizing this file's 859-character
    "unreassembled tail" I found it was not a
    tail at all: it was THREE more complete
    objects concatenated without separators. The
    old reflow.reassemble() accumulated fragments
    and tried to parse the buffer as ONE object,
    so a single malformed object poisoned the
    buffer and every object behind it was
    silently swallowed. The malformed one here is
    at rejects position :92 — the model quoted a
    docstring line INCLUDING its closing triple
    quote, producing an unterminated JSON string.
    Of the three hidden objects: :97 was a
    duplicate of kept p5:97 (correctly excluded),
    :99 became p5-rec:100 (a real lead that was
    invisible), and :92 is unparseable by any
    tool, so it went into the brief
    HAND-TRANSCRIBED as p5-hand:92 with its span
    verified (the quote is line 92 verbatim).
    reassemble() now takes objects off the buffer
    with raw_decode and resyncs past a poisoned
    prefix; 13 objects became 15.
    INVENTORY-WIDE CONSEQUENCE — NEW OPEN ITEM.
    The fixed reader was swept across every
    rejects file in out/
    (docs/audit/qwen/sweep_rejects.py, committed
    this dispatch; RUN IT rather than citing a
    number here, the count moves as files are
    adjudicated). At the time of writing it
    reports recoverable extras in 23 pass files
    and a residue of fragments that still cannot
    be parsed, CONCENTRATED IN FILES CLOSED
    BEFORE DISPATCH 38 (capture_store,
    tui/panes/base, tui/sources/mcp_console,
    handback, tui/prefs, tui/session,
    commands/worker, tui/widgets/transcript,
    scripts/live_worker_lifecycle,
    scripts/smoke_networked_frida). This is NOT
    newly lost data: those dispatches did
    reconstruct their fragments and classified
    them as gate failures deferred to the step-8
    manual p5-rejects review. What is new is (a)
    they are now RESOLVABLE to citable spans by
    reflow.py, and (b) they are countable. DECISION
    (operator informed, reversible): the closed
    files are NOT re-opened now — re-opening ten
    of them would break the descending-lead-count
    order and blow the round cap for no gain,
    since step 8 can process the whole set in one
    pass with the same tool. Dispatches from 38 on
    carry their own resolvable rejects, so the
    two remaining files that consist almost
    entirely of them (tui/widgets/approval.py,
    1 kept of 11; tui/sources/base.py, 1 of 10)
    will get them in their own dispatches.
    LABEL QUALIFIED IN findings.md: "FULLY
    adjudicated" now has an explicit definition in
    the Status section — it asserts that every
    KEPT lead was adjudicated, plus (from
    dispatch 38) the reject leads reflow.py can
    resolve; it does NOT assert that a file's
    rejected-but-real claims are all adjudicated.
    30 files carry the label and it should not be
    read as more than it is.
    RULINGS: p3:53/:54 are `__init__`
    assignments, unreachable by any reader until
    construction returns; p3:67 writes
    `_daemon_state` only AFTER validating against
    `_DAEMON_LABELS` and raising ValueError
    otherwise (:61-67), so a rejected value leaves
    the prior state intact; p3:76 delegates to
    that setter. p5 12/12 consistent and TRUE.
    p5-rec:10 was the inventory's ONLY cannot_tell
    for this file and resolved TRUE against the
    tests: they assert `failed != healthy`
    (tests/test_tui_app_integration.py:85),
    `up_text != down_text` / `!= failed_text` /
    `down_text != failed_text` (:99-101) and
    `fake_text != live_text` (:281) — difference,
    never an exact rendered string, per the
    "assert the difference" rule quoted at
    statusbar.py:9-10. RECORDED AS CORRECT, not as
    a gap: a relationship assertion survives a
    legitimate label change where a magic string
    breaks on it. Step 4 should not file it as
    missing coverage.
    COUNTS CLEAN (second dispatch running):
    "Ruled out: 20" matches the body (4+12+3+1)
    and the p5 raw tally consistent=12
    contradicted=0 cannot_tell=0 is EXACT against
    the kept jsonl. One RETURN field slip, no
    ruling affected: "Quote/schema mismatches:
    none (no rejects file exists for this
    target)" — the answer is right, the
    parenthetical is false; that rejects file is
    where this dispatch's four recovered leads
    came from, as the brief said. The subagent
    also noted its own header notation
    (p3(4)+p5(12)+rec(3)=19) omits the
    hand-transcribed lead — fair, and this
    report's header counts all four groups.
    Synthesis re-verified every cross-file cite
    rather than inheriting it:
    tests/test_tui_app_integration.py:79/:83/:85/
    :99-101/:281, pare/tui/panes/base.py:79-81,
    and the validate-then-write order at
    statusbar.py:61-67. All check out; no ruling
    flipped. Pre-dispatch mechanical checks: quote
    check 16/16 kept leads, 0 mismatches; p5
    evidence 12/12 of the 12 cited. Citation base
    050751e→3c2a76e, tree code-identical. Slot via
    the manager: Qwen3.6 resident on egpu,
    Qwen3.8-27B on main, gemma unloaded.
    Gate: pytest --collect-only -q = 670.
    State updates: findings.md (tally 40 of 52;
    Status per-file paragraph; FULLY-adjudicated
    sentence — 30th file; the label definition;
    Ruled-out entry; Not-yet-covered 12 of 52;
    checklist ticked); established_context.md
    dispatch-40 block appended — now 3817 lines,
    so the NEXT dispatch's brief must verify that
    wc -l; this entry. Commit: audit docs only
    (findings.md, notes.md,
    established_context.md,
    pare_tui_widgets_statusbar.1.verified.md); the
    4 untracked leftovers stay untracked; out/
    stays gitignored. Tally: 40 of 52 closed;
    fully adjudicated files now 30
    (+ pare/tui/widgets/statusbar.py zero). Next
    dispatch 41/52: pare/commands/snapshot.py (14
    kept leads, p5(14) only — no reflow extras for
    this file; run mkbrief.py and sweep_rejects.py
    to confirm before dispatch).

  - 2026-11-25: dispatch 41/52 closed —
    pare/commands/snapshot.py (20 leads: 14 kept p5 +
    6 HAND-TRANSCRIBED p4). **Q4 [Q][Medium] filed by
    SYNTHESIS; the subagent ruled all 20 out and did
    not reach it.** First finding since dispatch 28
    and the audit's first non-Low. 27th denied write;
    fifth self-launched dispatch.
    Q4: snapshot.py:64 does
    `infer_rows(json.loads(row["body"]))` unguarded,
    but agent_core/capture/layer.py DELIBERATELY
    STORES NON-JSON BODIES — :55 `stringify_result`
    only concatenates text blocks, :56-59 guards its
    own parse with `except (ValueError, TypeError,
    RecursionError): value = text  # opaque blob`,
    and :64 stores `body=text` raw. PROVEN by running
    it: `Snapshot()._render({"body": "ERROR: device
    not found", ...})` raises JSONDecodeError; the
    same call with a JSON body renders fine. Caught by
    the daemon (daemon.py:159-174) so no crash and no
    data loss, but the "complete, deterministic"
    viewer (:22) fails for exactly the capture class
    the store supports, and error results are stored
    unstubbed (layer.py:67-68) so that class is
    routine. No test instantiates Snapshot.
    **THE FINDING EXISTS BECAUSE OF THE p4 GAP-FILL.**
    p4 was `{"none": true}` for a file making six
    capture-store calls; its taxonomy covers them
    (it emits "kind":"db" for capture_store.py,
    uart.py, session.py), so this is UNDER-DETECTION
    on an indirectly-bound receiver — `store =
    getattr(ctx.agent, "capture_store", None)` at :25
    means no call site names a literal I/O object.
    Synthesis hand-transcribed the six calls into the
    brief (all quotes verified verbatim); Q4 sits one
    step downstream of them. Without that, this file
    would have closed FULLY adjudicated with a Medium
    defect in it. New standing rule, in findings.md
    Inventory quality: an empty p4 file is not
    evidence that a file performs no I/O.
    **SECOND DEFECT, IN THE AUDIT'S OWN MACHINERY.**
    established_context.md's Confirmed findings
    section held only A1, A2 and W1 — 3 of 10 — while
    every brief told the reviewer not to re-file what
    it records. A3, Q1, Q2, Q3, W2, W3 and W4 were
    filed into findings.md between dispatches 15 and
    28 and never appended there. Exposure, stated
    plainly: for ~26 dispatches a re-filing would have
    had to be caught by synthesis rather than
    prevented. None occurred — weak evidence, not
    none, since per-file scoping rarely puts another
    file's finding in view and synthesis
    re-adjudicates every RETURN anyway. REPAIRED: all
    seven appended with anchors re-verified against
    the tree, plus Q4 — the section now holds 11.
    STRUCTURAL FIX so it cannot recur: the reviewer
    now reads carry_context.md, GENERATED from the
    archive by docs/audit/qwen/mkcarry.py, so the
    findings section can no longer drift from its
    source by hand. Run mkcarry.py in every closeout.
    CARRY CONTEXT BOUNDED (commit 8f7f380, this
    dispatch's other half). The archive grew ~60 lines
    per dispatch and every dispatch re-read all of it:
    3817 lines by dispatch 40, i.e. quadratic total
    reading, 2.3x dispatch 21's preamble to adjudicate
    a file 20x smaller. carry_context.md is derived —
    seeds, confirmed findings, reusable cross-file
    facts, and a one-line index per closed file
    pointing at its verified report — and deliberately
    carries NO lead counts (they rot; findings.md is
    the tally's home). It measured 308 lines at
    dispatch 41 and the RETURN confirmed that number,
    so the bounded carry demonstrably works. Index
    verified: 30 entries resolving to all 42 reports
    on disk, no orphans. The archive is unchanged and
    retained.
    COUNTS CLEAN: 20 accounted for; p5 raw tally
    10/0/4 EXACT; the RETURN gave the raw tally with
    its four resolutions listed separately — the
    dispatch-39 class did not recur. Brief defect, no
    effect: mkbrief.py computed the RETURN spec from
    the pass files alone, so it said "all 14" while
    the appended section said 20; the subagent
    correctly followed 20. mkbrief needs a
    hand-transcribed-leads argument — OPEN.
    Gate: pytest --collect-only -q = 670.
    State updates: findings.md (tally 41 of 52; Q4;
    prose; FULLY-adjudicated sentence — 31st file; two
    new Inventory quality entries; Ruled-out entry;
    Not-yet-covered 11 of 52; checklist);
    established_context.md (Confirmed section repaired
    to 11, dispatch-41 block appended);
    carry_context.md regenerated; this entry. Tally:
    41 of 52 closed; 31 files fully adjudicated; 11
    confirmed findings. Next dispatch 42/52:
    pare/tui/sanitize.py (10 kept leads) — and CHECK
    ITS p4 BY HAND before trusting `{"none": true}`.

  - 2026-11-25: dispatch 42/52 closed —
    pare/tui/sanitize.py (10 kept p5 leads).
    **X1 [X][High], X2 [X][Low], X3 [X][Low] filed —
    THE AUDIT'S FIRST HIGH AND ITS FIRST X-CLASS
    FINDINGS.** 28th denied write; sixth self-launched
    dispatch. Weighted heavier than a widget dispatch
    on purpose: this file is the TUI's security
    sanitiser and `clip_args` output is what an
    operator reads when approving a high/critical tool
    call.
    THE ESCAPE DEFENCE ITSELF HOLDS — measured before
    dispatch: ESC (\x1b), C1 CSI (\x9b) and DEL are
    all stripped by :15. No escape-sequence bypass
    exists and none was filed. All three findings are
    about what the regex does NOT cover.
    X1: `clip_args` (:34) does not escape `[`/`]`, and
    pare/tui/widgets/approval.py:99 renders its output
    in a `Static`, which defaults to `markup=True`
    (verified from the installed Textual 8.2.8
    signature). MEASURED: `clip_args({"cmd":
    "[conceal]rm -rf /[/conceal] ls"})` renders to
    `cmd=\x1b[8mrm -rf /\x1b[0m ls` — SGR 8 is the
    terminal's own conceal attribute, so the dangerous
    part of an attacker-controlled argument is
    INVISIBLE, theme-independently, and the operator
    reads `cmd= ls`. `[black on black]` also works but
    is theme-dependent; `[link=http://evil]` yields a
    live hyperlink. THE BYPASS SHAPE IS THE LESSON AND
    IS NOW IN THE CARRY CONTEXT: the module strips ESC
    from its INPUT, but the markup it passes through
    makes the RENDERER emit the escape. A byte filter
    cannot defend a sink that parses its output as a
    language. The project already knows the defence
    and applied it to the LESS sensitive surface —
    `markup=False` occurs EXACTLY ONCE in all of
    pare/ (app.py:403, the transcript), which is why
    the other clip_args consumer, transcript.py:56, is
    NOT exposed, while the approval modal's three
    `Static(` calls all take the default. No test
    covers it; tests/test_tui_approval.py:291-310 is
    VACUOUS for it (asserts `rendered ==
    clip_args(args)`, true by construction, and its
    ESC/BEL payload leaves `[31m`, not a valid Rich
    tag). Fix is the operator's call: escape markup
    inside clip_args (one place, all consumers,
    matches the function's stated job) or markup=False
    at approval.py:99 (matches app.py:403).
    X2: `_UNSAFE` preserves \n and clip_args reuses
    it, so a value `"ok\ndeclared=low effective=low"`
    forges a second rendered line imitating the
    modal's tier line (approval.py:91-94) — the very
    chrome that communicates risk. LOW, and the
    reasoning is recorded: the real tier Static is
    ABOVE the args Static, is not attacker-controlled,
    and cannot be concealed via X1 because it is a
    different widget — so the forgery adds a
    contradictory line, not a replacement. The \n/\t
    exemption is justified at :12-14 for for_display;
    the defect is clip_args INHERITING an exemption
    only for_display needs. The CLI it claims to
    mirror strips \n (cli.py:31).
    X3: U+202A-U+202E and U+2066-U+2069 are above the
    \x9f ceiling and survive both functions
    (Trojan-Source, CVE-2021-42574). Low — the bytes
    reaching the tool are correct, only the display
    misleads.
    SUBAGENT PERFORMANCE, both halves recorded. It
    found X1 and X3 INDEPENDENTLY and scoped X1
    correctly by reaching app.py:403's markup=False on
    its own — that scoping was its own work and it is
    right. It also stated the vacuous-test point more
    precisely than the brief did. Against that: (a) it
    LEFT Q-A UNANSWERED — the brief posed three
    numbered questions and its report, Notes and
    RETURN address only two, so X2 is synthesis's own;
    recurrence of the dispatch-37 unanswered-question
    class, and the lesson is that numbered brief
    questions need a numbered answer block in the
    RETURN. (b) 24TH COUNTING ISSUE, the dispatch-39
    sub-class recurring THROUGH AN EXPLICIT
    INSTRUCTION: the RETURN reports `p5 verdicts seen:
    consistent=10 contradicted=0 cannot_tell=0` where
    the raw tally, measured pre-dispatch AND QUOTED IN
    THE BRIEF, is 9/0/1. Mitigated — its Notes
    disclose the change ("lead 10 was originally
    cannot_tell") so nothing was concealed and no
    ruling is wrong — but the field is still wrong,
    and an explicit instruction did not prevent it.
    SYNTHESIS SEVERITY CORRECTION, FIRST UPWARD ONE OF
    THE AUDIT: the subagent filed X1 at [X][Medium] on
    the hyperlink and colour vectors, which is a fair
    read of what it tested. Synthesis measured SGR-8
    concealment, which it had not, and raised it to
    HIGH: concealment of the argument text defeats
    informed operator consent, which is the gate's
    entire purpose. Also corrected X3's garbled
    illustration (it wrote `gnp.exe/tmp/`; RLO
    reverses what FOLLOWS, so `/tmp/`+RLO+`gnp.exe`
    displays as `/tmp/exe.png` — an .exe reading as a
    .png).
    CROSS-FILE CONSEQUENCE FOR STEP 8: transcript.py
    closed at dispatch 27 and is NOT implicated — but
    only because of a keyword argument in app.py. A
    sink that parses its input as a language is a
    CROSS-FILE property that no per-file dispatch of
    either file surfaces. Step 8 must sweep for
    `Static(`/`RichLog(` without markup=False
    directly, rather than inferring safety from
    per-file closure.
    Gate: pytest --collect-only -q = 670.
    State updates: findings.md (tally 42 of 52; the
    three findings; prose; FULLY-adjudicated sentence
    — 32nd file; Ruled-out entry; Not-yet-covered 10
    of 52; checklist); established_context.md
    (Confirmed section now 14, dispatch-42 block with
    4 reusable facts); carry_context.md regenerated
    (494 lines vs a 4035-line archive — still
    bounded); this entry. Tally: 42 of 52 closed; 32
    files fully adjudicated; 14 confirmed findings
    (1 High, 1 Medium, 12 Low). Next dispatch 43/52:
    pare/commands/frida_views.py (8 kept leads) —
    hand-check its p4 before trusting {"none": true},
    and check any Rich/Textual sink it feeds.

## Inventory quality

- 3 cap failures at 16k (2 p5 + p6 full); p5 re-runs clean at 32k; p6 split
  into p6a/p6b/p6c subsets at 32k (see run log).
- p6a_code degenerated into 1650 field-per-line fragments → recovered 185
  objects (179 keep + 6 summary) via recover_p6.py (0 gate failures; the
  script then lived at /tmp/opencode/recover_p6.py and was rescued to
  docs/audit/qwen/recover_p6.py on 2026-11-15 — /tmp is not durable).
  CORRECTED 2026-11-15 (was: "p5 reject files contain NO not_json
  fragments (checked)"): that was a generalization from the two passes
  sampled, which were the two re-run at 32k. Measured: 38 other passes
  held 5,871 not_json fragments — the 37 that finished 0-byte (29
  p5_claims, 6 p4_external_effects, 2 p2_exceptions_tasks; 5,870 of the
  fragments) plus p3_state_writes__scripts_check_arcticbase_md_escaping
  (kept rows + 1 fragment). All 37 were recovered 2026-11-15 via
  recover_fragments.py (+481 rows, re-gated through the patched
  check_object). The 103/96 rejects of the two clean p5 passes are all
  quote_mismatch on multi-line docstring quotes (single-line substring
  gate can't match them) — review those rejects by hand at synthesis, they
  may hold real leads (PAL's promote_synthesis class).
- GATE LOOPHOLE — CLOSED 2026-11-15: `check_object` returned "summary" for
  ANY parsed JSON lacking line/quote, so bare JSON strings (and lists)
  passed as kept rows (39 in p6a, lost in the cleanup incident — see run
  log); bare scalars containing "line"/"quote" crashed the run outright
  (AttributeError/TypeError — run() caught only Incomplete, so one bad
  fragment would have killed every remaining pass). check_object now
  rejects non-dicts (reason "not_object"); 8 tests in docs/audit/qwen/
  test_run_inventory.py. Residual, deliberately unfixed: a DICT with a
  non-string "quote" (AttributeError at obj["quote"].strip()) or an
  unhashable "file" (TypeError at sources.get) still crashes — neither
  shape appears in the 7,768 reject rows, and patching them post-hoc would
  perturb the recovered census; recorded here for wave 2/3. Companion fix
  same day: run() no longer unlinks {name}.* before success (previously a
  cap failure or crash destroyed a prior good output; the stale
  p6_config_surface.FAILED was this bug's fossil) — invariants I1/I2/I3
  tested (I3: no pass name is a dotless prefix of another — confirmed
  pairwise over all 213 names and against real Path.glob behavior).
- Evidence citations are UNVALIDATED by the gate (it checks the main quote
  only; evidence_line/evidence_quote are carried but never checked). The 481
  recovered rows' MAIN quotes re-verified OK in round 1 (the gate checks
  those); the figure below is about the UNCHECKED evidence citations, at FULL
  scope, stopped at the command (2026-11-15) — do not re-record a literal
  here, it rots on the next recovery:
  `.venv/bin/python docs/audit/qwen/evcheck.py docs/audit/qwen/out`
  Predicate: row parses to a dict, evidence_line is an int, evidence_quote is
  a non-empty str, file names a readable file. Inaccurate iff the quote is not
  on its cited line. Result: 961 rows carry a checkable evidence citation, of
  which 14 are inaccurate (1.5% of cited rows), split into two classes that
  need different handling at synthesis: 10 off_by_one (the quote sits on an
  adjacent line — the lead is probably sound, the cite is shifted; fix the
  line number) and 4 nowhere (the quote is on neither the cited nor an
  adjacent line — paraphrase / quote-style normalization, or possibly
  invented evidence; check these by hand). The 4 nowhere:
  p5_claims__pare_commands_mitm ×2 (evidence_line 35; b'' vs actual b""),
  p5_claims__pare_tui_app (evidence_line 404; mangled
  `with VerticalScroll(id="live-scroll":`), p5_claims__pare_tui_sources_mcp_
  console (evidence_line 77; a multi-line `def __init__(` signature folded
  onto one line). CORRECTED 2026-11-15 (was: "342 rows carry a checkable
  evidence citation, of which 4 (3 distinct cites, all p5; 1.2%) are
  inaccurate"): that figure was measured on the 481 RECOVERED rows only and
  written up as an inventory-wide rate — a subset generalization. The 10 the
  recovered-sweep missed cluster in passes that never fragmented and so were
  never recovered: p5_claims__pare_agent (6: evidence_line 164, 120 ×2, 544
  ×3), p5_claims__pare_tui_app (1: 506), p5_claims__pare_commands_health
  (1: 134), p5_claims__bench_status_server (1: 361),
  p5_claims__scripts_check_arcticbase_md_escaping (1: 146).
  CORRECTED 2026-11-15 (synthesis; was: "pare_tui_app (2: 506, 404)"): the
  404 row is the NOWHERE row (already listed above) — the old breakdown
  double-listed it and dropped scripts_check_arcticbase_md_escaping; the
  two errors cancelled in the total of 10, so only the breakdown was wrong.
  Verified against evcheck's row-level output (command above). If evidence
  cites get quoted downstream, validate them the way main quotes are
  validated.
- p6 summaries are partial by product design of the degenerate runs;
  `derive_summaries.py` (or a hand roll-up from occurrence rows) rebuilds
  per-key rollups at synthesis. p6c is authoritative for pare/config.py.
- STANDING RULE (waves 2 and 3): any coverage, accuracy or completeness
  figure recorded in this ledger must state its denominator and the command
  that produced it. A figure measured on a subset is labelled with that
  subset and never written as a property of the inventory. Both ledger
  errors found so far are this one failure: the p5 `not_json` check sampled
  the two re-run-at-32k passes and generalized to all passes; the
  evidence-citation sweep sampled the 481 recovered rows and generalized to
  the whole inventory. Both times the sample was the convenient set, and
  both times the write-up dropped the scope. The rule is worth more than
  either corrected number.

## Synthesis steps (for the fresh session)

1. Inventory complete check: no `.FAILED` files (re-run any that failed,
   p6 subsets at 32k cap if it is p6). Record repo HEAD + `git status` and
   the live daemon's start time vs HEAD here.
   Mechanical quote check of kept leads (scratch script, as in PAL step 1).
   - DONE 2026-11-15 (synthesis session, resumed after fix round 2):
     - HEAD `050751e` on main; git status: clean except the 4 known inert
       untracked files (closed in Scope). Live daemon pid 1560 started
       Thu Nov 12 20:30:53 2026; since that start NO commit touches
       pare/ bench/ scripts/ (`git log --since='2026-11-12 20:30:53' --
       pare/ bench/ scripts/` is empty) and the working tree is clean in
       them, so the live process still runs code identical to HEAD (the 8
       post-start commits are all audit docs/tooling: 24fd0ee, ea9daa5,
       01f1a83, e742b73, f70b60a, ddb53f8, 23b5ad5, 050751e).
     - No .FAILED files remain (only the renamed fossil
       p6_config_surface.FAILED-superseded, see Run log).
     - Census (cite the command, not the numbers):
       `.venv/bin/python docs/audit/qwen/census.py docs/audit/qwen/out`
       (run 2026-11-15): outputs=213 rows=2273 leads=2184 none=89
       EMPTY_outputs=0; reject_rows=7768 (not_json 7521, quote_mismatch
       247).
     - Mechanical main-quote check (scratch
       /tmp/opencode/pare-audit/quote_check.py, run from the repo root):
       2165 rows carry a checkable main citation (dict + int line + str
       quote + readable file) and ALL 2165 have the quote on the exact
       cited line — 0 adjacent-line drift, 0 absent, 0 schema problems.
       Denominator: 2184 leads minus 19 p6 summary rows (no main citation
       by design); the 89 none rows carry none. PARE's analog of PAL's
       1333/1341 — cleaner: the only citation artifacts in the whole
       inventory are the 4 evidence quotes hand-checked below.
     - The 4 "nowhere" evidence rows HAND-CHECKED against source (the
       dangerous class): ALL GENUINE, zero invented evidence; every one is
       a quote-style/corruption artifact sitting exactly on its cited line:
       - p5_claims__pare_commands_mitm ×2 (main lines 22 and 24, both
         citing evidence_line 35): cited `(out or b'').decode().strip()`;
         actual pare/commands/mitm.py:35 reads `(out or b"").decode()
         .strip()` — the b"" single-quote-normalized, nothing else differs.
       - p5_claims__pare_tui_app (main line 281, evidence_line 404): cited
         `with VerticalScroll(id="live-scroll":` missing the closing paren;
         actual pare/tui/app.py:404 `with VerticalScroll(id="live-scroll"):`.
       - p5_claims__pare_tui_sources_mcp_console (main line 61,
         evidence_line 77): the multi-line `def __init__(` signature
         (pare/tui/sources/mcp_console.py:77-84) folded onto one line.
       Same class as PAL's 8 (citation artifacts, claims unaffected). If
       findings.md quotes any of these, quote the ACTUAL source line, not
       the row's evidence_quote.
     - Off-by-10 breakdown corrected in Inventory quality (404 was the
       nowhere row; scripts_check_arcticbase_md_escaping 146 was missing —
       see the CORRECTED note there).
     - Established-context seeds (brief_template.md requirement) verified
       against the tree; canonical accumulating list:
       docs/audit/qwen/verified/established_context.md.
     - egpu slot at dispatch start (manager /v1/models, 2026-11-15): the
       inventory model is resident and idle — Qwen3.6-35B-A3B-UD-IQ4_NL_XL
       loaded_on=["egpu"]; the orchestrating session runs on the main slot.
     - Dispatch list (step 2): 41 source files for reviewer-egpu
       verification (2165 cited leads = 1970 per-file p1–p5 leads across
       the 41 files + 195 cited p6 rows; the 8 p6-surface files go to the
       analytical p6 pass, not subagents). Split rule (>~70 leads):
       pare/agent.py 340→5, pare/tui/app.py 254→4,
       pare/tui/panes/uart.py 208→3, pare/tui/daemon_lifecycle.py 142→2,
       scripts/smoke_worker_commands.py 77→2; remaining 36 files unsplit →
       52 dispatches total. Order: descending lead count, agent.py first
       (it carries the step-3 walk targets).
     - DISPATCH-LIST CORRECTION (re-derived this session from out/, grouped
       by each row's file field — /tmp/opencode/pare-audit/file_counts2.py):
       the earlier transcript of this list DROPPED
       scripts/live_worker_lifecycle.py (71 leads — 6th file, 17th
       dispatch) and transcribed pare/config.py's 5 leads (p4(3)+p5(2)) as
       15. The findings.md checklist (measured from out/) is canonical.
2. Per-file verification: dispatch `reviewer-egpu` one source file at a time,
   foreground, never while another model request is in flight. Slot state
   (corrected 2026-11-15): the inventory run is done, so no inventory
   request is in flight, and the egpu model stays RESIDENT (Qwen3.6-35B-A3B-
   UD-IQ4_NL_XL loaded_on=["egpu"], manager query 2026-11-15) — which is
   what reviewer-egpu needs: a loaded, idle model, not an empty slot.
   Template: `docs/audit/brief_template.md` (adapted from PAL's; fill the
   ESTABLISHED CONTEXT as adjudications accumulate). Split rule: one file per
   dispatch, split when >~70 leads. Re-adjudicate confirmed findings with own
   ranged reads; spot-check ~3–6 ruled-out leads per file.
   PARE-specific established-context candidates to seed (verify first):
   - daemon (agent_core) spawns one task per message; handler exceptions are
     caught in the agent_core daemon's `_run_handler`; SPAWNED tasks are not
     covered by that catch (same pattern as PAL A1/A4 — verify against the
     installed agent_core 1.13.0, not memory).
   - `RiskAwareToolPool` gates high/critical only; `critical` never
     session-approves (risk_pool.py in the venv — cite lines).
   - capture store: `resolve_capture_db` walk-up stops before $HOME;
     `CaptureStoreManager` advisory lock; "Store != Substitute".
   - workers.yaml is the trust anchor: WorkerSpec extra="forbid" → unknown key
     aborts the whole file (test_workers_yaml_format_comment.py pins the
     comment block).
3. Ordering walks (state writer/reader, as slot-state was in
   inference-server / the proposal flow in PAL):
   - `pare/agent.py` handle_chat round loop × RiskAwareToolPool approval flow
     (approval event wait, critical-tier path, unbounded wait sites).
   - worker load/unload → tool registration/deregistration → prompt prefix
     change (commands/worker.py + agent register_tools).
   - capture store: manager open/lock + walk-up resolution
     (capture_store.py + agent_core capture).
   - TUI daemon auto-spawn vs connect (tui/daemon_lifecycle.py).
4. Tests section: run the suite in the repo venv
   (`/mnt/secondary/projects/PARE/.venv/bin/python -m pytest`). Collection
   count is STOPPED — cite the command, not a literal that rots: at audit
   start a bare `pytest` collected 655 (testpaths was ["tests"]); this round
   added docs/audit/qwen to testpaths so the gate's regression tests
   (docs/audit/qwen/test_run_inventory.py) are in the suite instead of
   silently never running — the file held 12 tests at that point, which is
   why collection moved by +12, and this round added 3 more (it now holds
   15). Re-run `pytest --collect-only -q` to read the current number; do not
   re-record a magic number here. Coverage with branches; note the 4 `*_live`
   test files (arcticbase_client, health_arcticbase, heartbeat,
   publish_finding) that hit real services and whether they ran.
5. Drift checks:
   - repo `deploy/systemd/pare-daemon.service` vs installed user unit
     (byte-compare; the manager-token drop-in is host-only — documented in
     the unit? if not, D finding) + drop-in env file existence/permissions
     (token file — S, check it is not world-readable).
   - live daemon environment (`/proc/<pid>/environ`) vs unit + code
     expectations (PARE_* keys from pare/config.py; PARE_ARCTICBASE_URL
     tailnet-pinned; manager token present).
   - agent_core pin (pyproject v1.13.0) vs venv install (1.13.0 at start).
   - workers.yaml pins vs worker contracts (test_risk_overrides_coverage.py
     semantics; hardware section forward-declared/unchecked — known gap).
   - bench units (`bench/systemd/`) live on the Pi (100.97.133.126) — NOT
     host-checkable from here; "Not yet covered" unless a networked check is
     added.
6. Docs vs code: README.md, WORKERS.md, ARCHITECTURE.md, QUICKSTART.md,
   DEPLOY.md, docs/tui-quickstart.md, docs/frida-quickstart.md,
   docs/mitm-quickstart.md, bench/*.md, deploy/arcticbase/README.md,
   .env.example vs pare/config.py, the workers.yaml header comment vs
   WorkerSpec (already pinned by test, spot-check).
7. X (security) surface to walk deliberately: UART write pane
   (tui/panes/uart.py writes bytes to a physical device), mitm
   traffic-mutation tools (inject_request critical; delete_rule/clear_rules
   mutate at low — is that right?), artifact drive sentinel + artifact_root
   lexical validation, polkit poweroff rule, capture-store path resolution
   ($HOME boundary), audit-log dir location/permissions.
8. Write `docs/audit/findings.md` in the PAL format (Status header, A/O/Q/D/
   S/W/X/I tables, Ruled out, Inventory quality, Tests, Not yet covered,
   Checklist). Commit.
9. Out of scope here: fix rounds (PAL's fix_brief pattern + mutation
   testing), wave 2 (worker repos), wave 3 (agent_core), apk_re_agents
   removal (operator cleanup call).

## Fix rounds log

- 2026-11-15 — audit-tooling repair round (wave 1, post-inventory; scope:
  audit tooling + ledger, no product code). run_inventory.py: two
  defects fixed with TDD (docs/audit/qwen/test_run_inventory.py, 12
  tests — check_object non-dict guard; run() success-before-cleanup).
  37 empty passes recovered via recover_fragments.py (+481 rows, all
  re-gated; hand-check 9/10 sane, 1 evidence off-by-one recorded).
  census.py committed (counts stopped — cite the command). Ledger
  corrected, six items: false p5 generalization + standing invariant
  (no 0-byte .jsonl); count labelling slip (1,703 leads vs 1,792 rows);
  .env.example D-candidate (8 undocumented keys, 2 load-bearing); daemon
  provenance closed; 4 untracked leftovers inert, closed; egpu claim
  corrected (requests-in-flight vs model-resident). Product-side
  observations were RECORDED (D-candidate, inventory-quality notes), not
  fixed. No findings.md changes this round. Suite state: full repo-venv
  run this round = 65 failed / 583 passed / 7 skipped — 63 ×
  textual.pilot.WaitForScreenTimeout (TUI async tests: app never drains
  pending events within the 30 s pilot window) + 2 × missing external
  `pare_frida_mcp` contract package in the venv (not in-repo). All 65
  pre-existing: this round touched only docs/audit/ (pare/ and tests/
  byte-identical to HEAD; docs/audit/qwen imports from no test), and the
  venv's agent_core moved 1.10→1.13 on 2026-11-07, after the last TUI
  test change (2026-10-27). NOT fixed (out of scope) — open item for a
  later round / wave 2.

  **CORRECTED 2026-11-26 — THE CAUSE ABOVE IS WRONG.** agent_core is
  irrelevant. 62 of the 65 failures were ONE environmental cause: the test
  suite resolves the UART pane's endpoint from the real `workers.yaml:116`
  and blocks on the unreachable bench Pi. `env PARE_WORKERS_YAML_PATH=/dev/null
  .venv/bin/python -m pytest -q` gives **3 failed / 660 passed / 7 skipped in
  71.84s**. Filed as Q9; full working in `findings.md`'s Tests section and
  `qwen/verified/step4_test_baseline.1.verified.md`. Proof that the dependency
  bump is not implicated: a bare Textual 8.2.8 app enters `run_test()` in 0.01s
  in this same venv.

## 2026-11-27 — FIX PHASE: the five High X-findings

**First phase of this audit to change product code.** Three rounds, one commit
each: `f801c16` X7, `ec03c4b` X6+X5, `70d751f` X4+X1. The partition was the
register's, not a convenience — X6's row states that X4 is a different sink
needing its own fix, and the two turned out to need different remedies on
different axes. Full working in `qwen/verified/fix-phase.1.verified.md`.

Every regression test was verified FAILING pre-fix, and each round carries one
test for the case the fix must KEEP, which passes before and after — so no
round can be satisfied by blanking its sink.

**Suite, and a correction to the recipe recorded above.** The entry above gives
`PARE_WORKERS_YAML_PATH=/dev/null`. Use an ABSENT PATH and leave
`PARE_TUI_HARDWARE_ENDPOINT` UNSET — that is the suite's own recipe
(`tests/test_tui_approval.py:123-124`). Pointing
`PARE_TUI_HARDWARE_ENDPOINT` at a harmless-looking dead port is WORSE than
leaving the bench unreachable: `hardware_endpoint` (`app.py:142-144`) takes any
non-empty value as the operator's explicit choice, so a dead one makes
`McpConsoleSource.start` wait on `self._ready` forever (A3). Measured this
session: that mistake turned a 75-second suite into a 15-minute timeout, and
because the run was piped through `tail -30` the SIGTERM left ZERO diagnostic
output — both halves of this repo's own "never filter diagnostic output before
you have read it once" rule, in one command.

With the correct environment: 2 failed, 670+ passed. Both failures are
pre-existing `ModuleNotFoundError: No module named 'pare_frida_mcp'` in
`tests/test_risk_overrides_coverage.py`, whose `_WORKERS_YAML` is a HARDCODED
path, so no env var affects them. Confirmed pre-existing by stashing the fix
and re-running: the same two and nothing else.
`test_pane_poller_keeps_making_progress_while_modal_is_open` is LOAD-sensitive
— it failed only in runs made while an `opencode` dispatch was active, and
passed 3/3 in isolation, in the unloaded post-fix run, and in the pre-fix
baseline. Isolation measured first, per rule 10.

**Two sinks found during the phase, measured, NOT fixed, escalated to the
owner** — both falsify the SINK INVENTORY's "No other Rich/Textual display sink
exists in `pare/`", which is now struck in `findings.md`: the in-progress reply
`Markdown(id="live-reply")` (`app.py:465`), fed raw from `self._turn.live`
(`:846`); and `StatusBar` (`widgets/statusbar.py:28`), a `Static` SUBCLASS that
a `Static(` grep cannot see, which additionally has a LIVE non-security defect
— `[fake cursor=0]` parses as a markup tag and is CONSUMED, so pane health and
the `fake` safety marker never reach the operator's screen.

**One dispatch:** FIX-1-2, `reviewer-egpu`, 1126s, exit 0. It could not break
either invariant. Four of its six findings refuted, one refuted on its premise
(it invented `Text.meta`), one re-framed; its one new fact was the `_HOST_RE`
citation, now on X7's row. Its two [High] findings were both "there is no
regression test", about tests the brief had deliberately withheld — new rule 53.

## 2026-11-27 — FIX PHASE round 4: the two escalated sinks, on the owner's go-ahead

`b95ddb8`. `StatusBar` (both axes) and the in-progress reply `Markdown`
(byte axis only). Re-measured both from scratch before touching them, and
both re-measurements changed the picture:

- The StatusBar defect was WORSE than the register had it. Not just the
  `fake` marker: `[fake cursor=0]` AND `[ok cursor=12]` are valid markup
  and both consumed, while `[FAIL:timeout cursor=3]` is unparseable and
  survives. Pane health and cursor were absent in both NORMAL states and
  present only on failure.
- The live reply is NARROWER than the register had it. One axis, not two —
  Textual's `Markdown` renders `[link=...]`, `[bold red]` and `[dim]`
  literally, so `markup=False` there would answer an axis never open.
  Measuring per sink rather than inferring from the base class is what
  stopped a wrong fix from shipping.

**One dispatch:** fix4, `reviewer-egpu`, 825s, exit 0. It broke neither
invariant and independently confirmed all three measurements the fix rests
on, including the negative one about `Markdown` not parsing markup. Both its
findings REFUTED on one arithmetic error: it claimed `\r` is unfiltered
because "the gap between `\x08` and `\x0b` ... includes `\x0d`". `\x0d` is
13, inside `\x0b-\x1f`. Measured filtered. Its F2 ("no test would catch
removing `\r`") is false independently of that premise —
`tests/test_tui_sanitize.py:11` is exactly that test.

**Rule 53 CORRECTED, not confirmed.** The fix4 brief explicitly forbade
coverage findings, in the words rule 53 prescribed, and the reviewer filed
one anyway — having read both test files by name. A prohibition in the brief
does not prevent the finding, it only makes it cheap to dismiss. Do not
count a prohibition as a control.

**Two of my own claims retracted by measurement in this round**, both before
they shipped: that a per-chunk filter "would be defeated by an escape
straddling a chunk boundary" (false — every `_UNSAFE` member is a single
character, and per-chunk is byte-identical to accumulated), and that a long
`last_error` pushes the daemon state off the status row (false — it is
composed first and always survives; it is the TAIL that is lost). The second
became X9 [Low].

**X9 filed**, and the way it was found is the lesson: the fix4 brief asked
whether either sink had a length/layout attack rather than a byte attack,
the reviewer silently did not answer, and I noticed only while writing down
the unanswered question. A long confident report reads as having covered the
brief. Unanswered brief questions need a checklist.
