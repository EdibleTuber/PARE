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
  residue from prior fix rounds — same class as PAL's untracked searxng units;
  record whether they are still load-bearing before the findings are written).
- **Deploy is in-place.** The daemon runs from the repo tree:
  user unit `/home/edible/.config/systemd/user/pare-daemon.service`
  (`WorkingDirectory=/mnt/secondary/projects/PARE`,
  `ExecStart=.../.venv/bin/python -m pare`), with a HOST-ONLY drop-in
  `pare-daemon.service.d/manager-token.conf`
  (`EnvironmentFile=/home/edible/.config/llama/token.env`) that is not in the
  repo — D-candidate. Repo-vs-deployed-tree drift therefore reduces to
  unit/drop-in + live process environment.
- Live daemon at audit start: pid 1560, started before this audit.
  **Check its start time vs HEAD at synthesis**: if it predates recent
  commits, the live process is not `959f247`.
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
    quoted. No dups.
  - p6c rejects all off-by-one line cites, correctly rejected.
- DE-DUP NOTE for synthesis: pare/config.py rows exist in BOTH p6a_code
  (3 rows) and p6c_gapfill (7 rows, superset, different quote styling).
  Treat p6c as authoritative for pare/config.py.
- INVENTORY COMPLETE. Final verified state (426 .jsonl files = 213 data +
  213 rejects):
  - per-file: 210 outputs present; 89 none-rows; 1489 kept leads
  - p6: p6a_code 185 (recovered) + p6b_units_deploy 15 + p6c_gapfill 14
    = 214 rows
  - grand total: 1703 rows
  - egpu slot is now FREE.
- p5 reject check: p5_claims__pare_agent and p5_claims__pare_tui_app have NO
  not_json rejects — all 103/96 rejects are quote_mismatch (multi-line
  docstring quotes failing the single-line substring gate). Manual review
  class at synthesis (rejects files are the evidence).

## Inventory quality

- 3 cap failures at 16k (2 p5 + p6 full); p5 re-runs clean at 32k; p6 split
  into p6a/p6b/p6c subsets at 32k (see run log).
- p6a_code degenerated into 1650 field-per-line fragments → recovered 185
  objects (179 keep + 6 summary) via `/tmp/opencode/recover_p6.py` (0 gate
  failures). p5 reject files contain NO not_json fragments (checked) — the
  103/96 p5 rejects are all quote_mismatch on multi-line docstring quotes
  (single-line substring gate can't match them) — review those rejects by
  hand at synthesis, they may hold real leads (PAL's promote_synthesis class).
- GATE LOOPHOLE found: `check_object` returns "summary" for ANY parsed JSON
  lacking line/quote, so bare JSON strings pass as kept rows (39 in p6a,
  lost in cleanup — see run log). Consider patching run_inventory.check_object
  to reject non-dicts if wave 2/3 reuse the runner.
- p6 summaries are partial by product design of the degenerate runs;
  `derive_summaries.py` (or a hand roll-up from occurrence rows) rebuilds
  per-key rollups at synthesis. p6c is authoritative for pare/config.py.

## Synthesis steps (for the fresh session)

1. Inventory complete check: no `.FAILED` files (re-run any that failed,
   p6 subsets at 32k cap if it is p6). Record repo HEAD + `git status` and
   the live daemon's start time vs HEAD here.
   Mechanical quote check of kept leads (scratch script, as in PAL step 1).
2. Per-file verification: dispatch `reviewer-egpu` one source file at a time,
   foreground, never while another model request is in flight (egpu slot is
   busy with nothing else during synthesis — the inventory is done by then).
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
   (`/mnt/secondary/projects/PARE/.venv/bin/python -m pytest`) — 655 tests
   collected at audit start; coverage with branches; note the 4 `*_live`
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

(none yet)
