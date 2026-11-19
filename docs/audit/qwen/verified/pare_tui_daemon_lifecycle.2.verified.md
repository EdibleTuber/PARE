# Verified: pare_tui_daemon_lifecycle p5 (task 2/2)

Persisted by synthesis after spot-checks (subagent write denied, expected).
Synthesis adjudication changes vs the subagent RETURN:
- F1 (p5:65, the close_fds-default "doc gap") FLIPPED to ruled out — the
  claim is TRUE of the runtime: the venv Python 3.12.3
  `subprocess.Popen.__init__` signature carries an explicit
  `close_fds=True` default (verified in-venv), `popen_kwargs`
  (:415–421) does not set it, and `_default_spawn` (:183–186) passes
  `**popen_kwargs` straight to `subprocess.Popen`. There is no docs-vs-code
  drift today; the subagent's rationale was speculative future drift
  ("if Python's default ever changed") — not a W finding. Second
  synthesis-side flip of this audit (first: app.py :684 broad except).
- The subagent's RETURN verdict counts (72 consistent / 4 cannot_tell) do
  NOT match the input: mechanically measured over the 76 jsonl lines the
  input carries consistent=70, cannot_tell_from_this_file=6,
  contradicted=0. The subagent re-classified p5:51 and p5:65 (both
  cannot_tell in the input). Measured counts are canonical (standing count
  rule; 6th recorded miscount instance).

## Ruled out

p5:1 — Module stdlib-only claim verified: imports at :54–65 are all stdlib.
p5:2 — Public functions block: detect_or_spawn has no async/await; reap has none.
p5:3 — Probe success → attached: :275–276 `_probe(...)` then `return _attached()`.
p5:4 — FileNotFoundError → continue: :277–278 `except FileNotFoundError: pass`.
p5:5 — ConnectionRefusedError ≠ stale: :279–280 checks `_not_a_socket()` before deciding.
p5:6 — Refused + listed in /proc/net/unix → starting: :282–283 `listed = _bound_in_kernel(...); if listed is not False:` → _wait_for_starting_daemon.
p5:7 — Starting daemon → poll, no spawn/unlink: :284 `return _wait_for_starting_daemon(...)`.
p5:8 — Starting poll returns attached/failed: :160 `_attached()`, :168–171 `_failed(...)`.
p5:9 — PermissionError/non-socket/other → failed: :287–290 catches PermissionError and OSError, returns `_failed()`.
p5:10 — No spawn on those errors: same as p5:9, returns before reaching lock.
p5:11 — Non-blocking flock: :316 `fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)`.
p5:12 — Lock held → poll up to startup_timeout: :317–320 `except BlockingIOError: return _wait_for_concurrent_spawn(...)`.
p5:13 — Concurrent spawn returns attached/failed: :343 `_attached()`, :345 `_failed("concurrent spawn timed out")`.
p5:14 — Re-probe under lock → attached: :364–365 `_probe(...)` then `return _attached()`.
p5:15 — Unlink only under lock with fresh refusal: :368–381, unlink at :381 only after ConnectionRefusedError, _not_a_socket=False, _bound_in_kernel=False.
p5:16 — Temp log + start_new_session=True: :398 `open(temp_log, "w")`, :419 `"start_new_session": True`.
p5:17 — PARE_SOCKET_PATH env var: :414 `env["PARE_SOCKET_PATH"] = str(socket_path)`.
p5:18 — Temp log renamed to daemon-<pid>.log, PIPE fallback: :445 `os.rename(temp_log, final_log)`, :417 `"stdout": log_fh if log_fh is not None else subprocess.PIPE`.
p5:19 — PIPE fallback returns first 4KB in error: :417 PIPE fallback, :73 `_PIPE_TAIL_BYTES = 4096`, :463–464 `_read_pipe_head(child.stdout)` in failure path.
p5:20 — Poll readiness → spawned/failed: :453–458 `_probe_ok` → "spawned", :460–467 `child.poll()` → "failed".
p5:21 — Child exits → failed with code: :464–465 `f"exited during startup, code {code}..."`.
p5:22 — Timeout → SIGTERM/SIGKILL + failed message: :473 `_terminate_child(child)`, :477–479 `f"did not accept a connection within..."`.
p5:23 — Flock released + fd closed every path: :331 `fcntl.flock(lock_fd, fcntl.LOCK_UN)`, :333 `os.close(lock_fd)`, both in finally (runs on all return paths).
p5:24 — reap only for owned PID: :522–523 `with _owned_lock: child = _owned.get(pid)`.
p5:25 — Other PID → not_owned: :525 `return "not_owned"`.
p5:26 — Owned PID → SIGTERM then SIGKILL: :529 `_signal_group(pid, signal.SIGTERM)`, :532 `_signal_group(pid, signal.SIGKILL)`.
p5:27 — SIGKILL after sigterm_timeout, give up after sigkill_timeout: :530 `if _wait_exited(child, sigterm_timeout)`, :533 `if _wait_exited(child, sigkill_timeout)` → "abandoned" :535 (synthesis spot-check).
p5:28–32 — killpg safety: :192 `if pgid == pid and pgid != os.getpgrp():`, else :195 `os.kill(pid, sig)`, returns False on :196–197 ProcessLookupError/PermissionError.
p5:33 — _probe calls connect() once: :111 `sock.connect(str(socket_path))`, closes in finally.
p5:34 — _not_a_socket returns True for non-socket: :121 `return not stat.S_ISSOCK(os.lstat(socket_path).st_mode)`.
p5:35 — cannot_tell in input; OS-level connect semantics, not decidable from this file.
p5:36 — Refusal alone ≠ unlink: :373 `if _not_a_socket(socket_path):` gates the unlink.
p5:37–38 — _bound_in_kernel reads /proc/net/unix, 7-column split: :145 `parts = line.split(None, 7)`, `len(parts) == 8` :146 keeps the path verbatim (synthesis spot-check).
p5:39 — cannot_tell in input; abstract-socket @name behavior is Linux kernel behavior.
p5:40 — Dead daemon not listed: :148 `return False` (not found in /proc/net/unix).
p5:41 — bind()-before-listen() is listed: :147 `return True`.
p5:42 — Returns None if file unreadable: :143 `return None`.
p5:43 — None → fail closed (no unlink): :283 `if listed is not False:` — None is not False, goes to _wait_for_starting_daemon.
p5:44–45 — _wait_for_starting_daemon never spawns/unlinks, waits: :157–172, polls until deadline.
p5:46–47 — _signal_group killpg with pgid check, returns False on gone: :192–197.
p5:48–49 — _read_pipe_head non-blocking read: :207 `os.set_blocking(fd, False)`, :214 `except BlockingIOError` (synthesis spot-check).
p5:50 — _drain_forever keeps pipe from filling: :230 `while pipe.read(65536):` in daemon thread.
p5:51 — cannot_tell in input; claim "a full pipe would block the daemon's writes" is true POSIX pipe behavior, nothing in the file contradicts it.
p5:52 — detect_or_spawn is blocking: :262 docstring, no async/await in function body.
p5:53 — spawn_cwd=None inherits caller cwd: :422–423 only sets `cwd` if not None.
p5:54 — Lock file path: :303–304 `lock_parent = Path(lock_dir) if lock_dir is not None else socket_path.parent; lock_path = lock_parent / _LOCK_NAME`, `_LOCK_NAME = "pare-spawn.lock"` :75 (synthesis spot-check).
p5:55 — _wait_for_concurrent_spawn never reaps/spawns: :342–343 only polls and returns attached/failed.
p5:56 — _spawn_locked assumes caller holds lock: :359 docstring.
p5:57–58 — Re-probe under lock for concurrent finish: :364–365.
p5:59–61 — Stale = socket + not listed in kernel: :373–376 re-checks both conditions.
p5:62 — cannot_tell in input; lock-less systemd starter is a system-level fact (consistent with the adjudicated p4 ruling on the :368–384 preconditions).
p5:63 — Temp log with PIPE fallback: :398 `open(temp_log, "w")`, :399–400 fallback to None.
p5:64 — Lock fd non-inheritable: :310 `os.open(...)` default is non-inheritable, documented at :410–412.
p5:65 — FLIPPED by synthesis to ruled out: the close_fds=True claim is TRUE of the runtime — venv Python 3.12.3 `Popen.__init__` signature shows `close_fds=True` as the explicit default; :415–421 does not set it; `_default_spawn` :186 passes `**popen_kwargs` to Popen. No docs-vs-code drift today; the subagent's F1 (speculative future drift) is not a finding.
p5:66 — cannot_tell in input; wedge reasoning is system-level (true given the lock file: a holder blocks the LOCK_EX|LOCK_NB at :316 → wait, not spawn).
p5:67 — Poll for readiness: :452 `while True:` loop.
p5:68 — Timeout kills child: :473 `_terminate_child(child)`.
p5:69 — _terminate_child terminates child: :485 `_signal_group(child.pid, signal.SIGTERM)`.
p5:70 — _wait_exited waits for exit within timeout: :499–505 deadline loop with `child.poll()`.
p5:71 — reap is blocking, SIGTERM→SIGKILL: :529, :532.
p5:72 — Never raises for stale PID: :525 `return "not_owned"`, :527 `return "exited_clean"`.
p5:73–76 — reap signals only owned PIDs: :522–525 guards with `_owned.get(pid)`, returns "not_owned" for all others.

## Notes

- p5 verdicts MEASURED mechanically over the 76 input lines (canonical):
  consistent=70, cannot_tell_from_this_file=6 (p5:35, 39, 51, 62, 65, 66),
  contradicted=0. The subagent's RETURN (72/4/0) mis-classified p5:51 and
  p5:65; see header.
- The 6 cannot_tell leads are legitimate: OS-level / system-level behaviors
  (connect-to-regular-file semantics :118, abstract socket @name :131, full
  pipe blocks writer :227, lock-less systemd starter :372, close_fds stdlib
  default :411 — resolved TRUE by synthesis in the p5:65 ruling —, lock
  wedge :412). None contradicts the file; none is a finding.
- Rejects artifact (per the task brief, recorded, not a gap): the 693
  not_json fragments in
  `p5_claims__pare_tui_daemon_lifecycle.rejects.jsonl` (multi-line JSON
  emission + line-based gate) reconstruct to EXACTLY the 76 kept objects
  PLUS one malformed object lost to line-split recovery — source line 264,
  claim "The spawn_cmd parameter defaults to [`\"pare-daemon\"`]." (unescaped
  quotes broke the JSON; verdict was "consistent"). Verified TRUE against
  the source: :258 `spawn_cmd: list[str] | None = None`, :270
  `cmd = list(spawn_cmd) if spawn_cmd is not None else ["pare-daemon"]`.
  Not a lead, not a finding, not a verification gap.
- Quote check (synthesis, mechanical over all 76 input lines, whitespace-
  normalized, single-line plus up-to-7-line span containment): 0 mismatches.
- Synthesis re-adjudication: 1 subagent CONFIRMED (F1) → flipped to ruled
  out (second synthesis-side flip of this audit); spot-checks (own ranged
  reads, all rulings hold): p5:27 reap escalation (:508–539), p5:11 flock
  (:309–322), p5:19 pipe tail (:201–222, :73), p5:37/38 split (:126–148),
  p5:54 lock path (:299–304, :75), p5:23 finally release (:323–333), p5:64/
  65 lock fd (:309–312, :410–421, :183–186, in-venv Popen signature).
