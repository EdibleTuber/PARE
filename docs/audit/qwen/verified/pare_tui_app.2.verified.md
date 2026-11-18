# Verified: pare_tui_app p4+p5 (task 2/4)

(persisted by synthesis after spot-checks — subagent write denied, expected)

## Ruled out

### p4 (all 12 leads)

p4:77 — fs_query (is_file + os.access), falls through to PATH lookup, no consequence.
p4:109 — env_read (dict.get), returns None on absence, no consequence.
p4:112 — fs_query (Path.is_file), falls through to error return, no consequence.
p4:142 — env_read (dict.get), returns None on absence, no consequence.
p4:146 — env_read (dict.get), returns None on absence, no consequence.
p4:149 — file_read (yaml.safe_load + path.read_text), guarded by except (OSError, yaml.YAMLError) at :150 → return None.
p4:176 — subprocess (systemctl --user is-enabled), guarded by try/except FileNotFoundError/OSError/SubprocessError at :174–187 (timeout=5; TimeoutExpired is a SubprocessError subclass).
p4:207 — delegates to _systemd_unit_enabled(:168) which handles all subprocess exceptions internally.
p4:456 — delegates to hardware_endpoint(:120) which performs the env_reads/file_read internally.
p4:590 — delegates to resolve_spawn_cwd(:90) which performs the env_read/fs_query internally.
p4:647 — `spawn_cmd=_daemon_command()` is a kwarg of `functools.partial(detect_or_spawn, ...)` (:643–649); the subprocess happens inside the helper, and the future's await is guarded (`try:` :654 → `except Exception` :656 → log + transcript + return False).
p4:936 — delegates to launch_policy(:191) which performs the env_read/subprocess internally.

### p5 (all 36 leads — rows 1–36; verdicts as labeled per lead: consistent=23, cannot_tell=13, contradicted=0)

p5:46 — consistent: :48 returns datetime.now().strftime("tui-%Y%m%d-%H%M%S"), fresh each call.
p5:47 — cannot_tell: mirrors pare/cli.py claim requires reading external file (that file is its own dispatch).
p5:51 — consistent: :851 defines action_cycle_layout, :857 cycles _layout_index through LAYOUT_CLASSES.
p5:52 — cannot_tell: Input binding claims are about Textual 8.2.8's built-in Input bindings (library source, not this file).
p5:53 — cannot_tell: App binding claims are about Textual's built-in App bindings (ctrl+p palette, ctrl+q/ctrl+c; library source, not this file).
p5:57 — consistent: :857 cycles _layout_index through LAYOUT_CLASSES tuple.
p5:58 — consistent: :59 LAYOUT_CLASSES[0] = "" (empty string, default).
p5:71 — consistent: :76–79 checks sibling Path(sys.executable).parent / "pare-daemon" then falls back to bare name.
p5:84 — consistent: :590–591 checks where.error is not None and connects without spawning.
p5:93 — consistent: function body at :109–117 determines cwd via env var or repo root.
p5:95 — cannot_tell: daemon's workers_yaml_path loading is pare/config.py internals (separate dispatch).
p5:101 — consistent: :109–110 returns SpawnCwd(cwd=None, error=None) when PARE_WORKERS_YAML_PATH is set.
p5:102 — consistent: :112–113 returns SpawnCwd(cwd=root, error=None) when workers.yaml found at repo root.
p5:103 — consistent: :114–117 returns SpawnCwd(cwd=None, error="workers.yaml not found...") when neither condition met.
p5:105 — cannot_tell: daemon's cwd fallback claim cites pare/capture_store.py / pare/tools/publish_finding.py (other files).
p5:106 — cannot_tell: TUI cwd-stamping claim cites pare/tui/session.py / panes/uart.py (other files).
p5:123 — consistent: function resolves endpoint via env var first, then workers.yaml, then None.
p5:125 — consistent: :143–144 returns endpoint immediately when PARE_TUI_HARDWARE_ENDPOINT is set and non-empty.
p5:126 — consistent: :143 `if endpoint:` is falsy for empty string, treating it as unset.
p5:127 — consistent: :148–157 reads workers.yaml hardware entry as second priority.
p5:130 — consistent: :462–464 in _build_uart_pane uses FakeConsoleSource() and fake=True when endpoint is None.
p5:131 — cannot_tell: status bar "fake" wording is in the status bar widget (pare/tui/widgets/statusbar.py).
p5:132 — cannot_tell: "never read as live hardware" requires verifying downstream uses of the fake flag (other files).
p5:136 — consistent: :150–151 catches OSError and yaml.YAMLError, returning None.
p5:137 — consistent: :152–153 returns None for non-dict data; :154–157 returns None for missing/non-string endpoint.
p5:138 — cannot_tell: daemon's WorkerRegistry.load validation is agent_core internals.
p5:139 — cannot_tell: WorkerRegistry.load aborts claim requires reading agent_core source.
p5:140 — cannot_tell: "pane must not take app down" is a design claim; the try/except at :148–151 implements it.
p5:162 — consistent: :936–943 in main() constructs PareTUI with policy.auto_spawn/systemd_managed.
p5:169 — consistent: :175–182 runs systemctl, :188 returns proc.returncode == 0.
p5:173 — consistent: :187 returns None when OSError/SubprocessError occurs (FileNotFoundError → :184 returns False, matching its "definite False" doc).
p5:194 — consistent: function returns LaunchPolicy(auto_spawn=…, systemd_managed=…) based on conditions (:207–212).
p5:196 — consistent: :208–209 returns auto_spawn=False, systemd_managed=True when enabled (systemd manages).
p5:197 — cannot_tell: agent_core socket unlink/rebind is an agent_core internal.
p5:198 — cannot_tell: systemd restart orphaning claim requires understanding systemd lifecycle (operator design).
p5:199 — consistent: :210 checks `env.get("PARE_TUI_NO_AUTO_SPAWN") == "1"` (or unknown systemctl → fail closed) and returns auto_spawn=False.

## Notes

- **p5 verdict counts over the 36 in-scope rows (measured mechanically over the input lines): consistent=23, contradicted=0, cannot_tell=13.** The subagent's RETURN/Notes aggregate (17/19) was a miscount; its per-lead labels in the Ruled-out section match the measured 23/13. Measured counts are canonical (standing count rule).
- **p4 kind-mislabel, instance #3 of the class:** p4:647 labels a `functools.partial` kwarg line as `subprocess` — the subprocess spawn happens inside the `detect_or_spawn` helper, imported from **pare/tui/daemon_lifecycle.py** (app.py:32: `from pare.tui.daemon_lifecycle import detect_or_spawn, reap`), and the future's await at :655 is `asyncio.shield`-ed inside `try:`/`except Exception` (:654–660). Judge the quote, not the kind. (Synthesis correction: the subagent's notes attributed the helper to agent_core; the import at :32 places it in pare/tui/daemon_lifecycle — that file is itself an open dispatch, so the helper's own leads will be adjudicated there.)
- **p5 within-file boundary:** the 13 cannot_tell leads are cross-file or external claims (agent_core WorkerRegistry.load / socket handling, Textual 8.2.8 built-in bindings, pare/cli.py, pare/config.py, pare/capture_store.py, publish_finding.py, session.py, statusbar.py, operator/systemd design) — none is a false contradiction; no chain-following was required (contradicted=0).
- **p5 rejects file:** docs/audit/qwen/out/p5_claims__pare_tui_app.rejects.jsonl exists with 96 rows, all quote_mismatch (multi-line docstring quotes rejected by the single-line substring gate; no not_json rows). Not a verification gap in the kept leads; its manual review is the separate synthesis class recorded in findings.md "Not yet covered".
- **Synthesis spot-checks (own ranged reads, all rulings hold):** p4:647 + :627–675 (partial/kwarg, shielded await guarded :654–660; import :32 provenance), p4:176 + p5:169/173 (:168–188), p4:149 + p5:136/137 (:148–157), p5:84 (:589–600), p5:130 (:456–464), p5:46/51/57/58 (:45–59, :851–860), p5:162 + p4:936 (:934–944), p5:101–103/194–199 (:90–117, :191–212).
- **No confirmed findings. All 48 leads (12 p4 + 36 p5) ruled out.**
