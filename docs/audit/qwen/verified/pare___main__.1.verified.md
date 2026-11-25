# Verified: pare___main__ p4(1) = 1 lead (task 1/1)

Second dispatch on the MAIN slot (Qwen3.8-27B-UD-Q6_K, dense). Second
consecutive dispatch with ZERO reviewer errors: every file:line it cited was
checked against the repo and the host, and all of them hold verbatim —
including three claims about installed state (the console-script shim, the
systemd unit's `Restart=always`/`RestartSec=5`, the drop-in holding no
ExecStart override) that it could have asserted from shape and did not.
It also corrected synthesis: `PareAgent.__init__` spans :113-148, not the
:113-122 synthesis had been carrying.

## Findings: NONE

`pare/__main__.py` is 13 lines of wiring and closes clean. The single p4 lead
is ruled out on substance below, and the lead's own label defect is recorded as
inventory context rather than filed — see Notes.

## Ruled out

p4:9 — effect is real but mislabeled; code-side substance holds, fail-fast is
deliberate.

The lead reads `{"line": 9, "kind": "subprocess", "target": "unknown",
"failure_handled_here": "no"}` against `    run_daemon(PareAgent(),
config_cls=PAREConfig)` (quote matches :9 verbatim, 4-space indent included).

An effect at :9 is real, so p4 was right to fire. `run_daemon`
(`agent_core/runtime.py:74-123`) contains no subprocess call: it reads env via
`load_config` (:86-88), wires eleven framework managers (:89-115), calls
`agent.setup()` (:117) — whose first config use is
`WorkerRegistry.load(self.config.workers_yaml_path)` (`pare/agent.py:175`) —
attaches registries (:119), then `asyncio.run(daemon.serve())` (:122-123).
`Daemon.serve` (`agent_core/daemon.py:49-82`) is where the effect lands:
`socket_path.parent.mkdir(parents=True, exist_ok=True)` (:52), then
`await asyncio.start_unix_server(..., start_serving=False)` (:62-67), then
`await self.agent.astartup()` (:69), then `server.serve_forever()` (:78-79).
The principal effect is binding and serving a long-lived UNIX socket.

`failure_handled_here: "no"` is ACCURATE and appropriate, not a gap. Boot is
deliberately fail-fast (`runtime.py:37` "Misconfiguration still fails fast at
boot, before any user message"), an astartup exception is caught and the daemon
serves degraded (`daemon.py:70-75`), and the installed unit respawns a boot
crash (`Restart=always`, `RestartSec=5`).

`kind: "subprocess"` is wrong for what :9 itself does, but subprocess spawning
IS a real downstream consequence: `astartup` reaches
`self.worker_manager.load_autoload()` (`pare/agent.py:246`), and `workers.yaml`
autoloads two stdio workers — `static` (`:78-83`, `transport: stdio`,
`autoload: true`) and `mitm` (`:96-101`, same). So the label is the right
shape two hops too late, not pure noise.

## Notes

**Q-A (does the p4 `kind` list express the real effect?) — NO, and the scope
text is the root, not just the enum.** The enum at
`docs/audit/qwen/prompts/p4_external_effects.md:11` is
`file_read|file_write|fs_query|subprocess|http|db|env_read|system_info` — no
socket, ipc or daemon member. But the pass's include-list at `:4-7` ("file
open/read/write/rename/unlink/glob, `Path` operations that touch the disk,
subprocess or shell commands, `sudo`, `systemctl`, HTTP requests, database
calls, environment variable reads, reading GPU or system info") never asks for
socket operations either. p4 was never instructed to report a socket bind, so
the closest kind it could pick for a daemon start was `subprocess`. The true
partials available to it were `env_read` (config), `file_read` (workers.yaml)
and `fs_query`/`file_write` (socket dir and file).

**This is p4's FOURTH distinct error class, and it is NOT filed as a product
finding.** The three already established are: under-detection when the
receiver is not named literally at the call site (d41 `getattr(ctx.agent,
"capture_store", None)`; d43 module-level `_frida.call`), over-detection of
URL-shaped and path-shaped DATA as effects (d45, `config.py` scored 0 for 3),
and now scope omission — a whole effect category absent from the pass
instructions. The subagent filed this as `F1 [D][Low]`; synthesis REFUTES the
classification while accepting the substance in full. D-class is config/docs
drift in the PRODUCT (D1 is `pare/config.py`'s model-name rot); this is a
defect in the audit's own instrument. d41, d43 and d45 all recorded p4
labelling errors as inventory context with no finding ID, and filing this one
would both inflate the product count and break that precedent. The synthesis
brief invited the ID by calling it "a finding about the inventory" — loose
wording of the same class as d47's self-contradicting lead count, and the
reviewer was right to follow the brief.

**Q-B (construction before configuration) — SAFE, not an ordering defect.**
`PareAgent.__init__` (`pare/agent.py:113-148`) calls `super().__init__()`
(:114), which sets only `self.last_usage: dict[str, "Usage"] = {}`
(`agent_core/agent.py:97-100`) — no config, no loop, no managers. The only
nontrivial construction is `asyncio.Queue(maxsize=256)` (:120-121), and
:115-119 documents exactly why that is safe: "asyncio.Queue() does not require
a running loop to construct (it binds lazily on first await), so this is safe
from a bare PareAgent() built outside an event loop". The rest is
`_pane_activity_task = None` (:122) and two counters (:147-148). `__init__`
never reads `self.config`; the base class states the contract — "Framework
attributes (populated by run_daemon before setup)" (`agent_core/agent.py:65-67`)
— and `run_daemon` honours it by assigning `agent.config = config` at
`runtime.py:89`, before `agent.setup()` at :117.

**Q-C (does any launch path bypass `main()`?) — NO.** Three daemon entry paths,
all converging on `pare/__main__.py:8`: (1) `pyproject.toml:19`
`pare-daemon = "pare.__main__:main"`, and the installed shim
`.venv/bin/pare-daemon` reads `from pare.__main__ import main` /
`sys.exit(main())`; (2) the installed unit
`~/.config/systemd/user/pare-daemon.service:25`
`ExecStart=/mnt/secondary/projects/PARE/.venv/bin/python -m pare`, whose only
drop-in is `manager-token.conf` and carries no ExecStart override — identical to
repo `deploy/systemd/pare-daemon.service:25`; (3) the TUI's opt-in auto-spawn
lane Popens the `pare-daemon` script, so it re-enters the same `main()`.
`pare/cli.py:main` is a socket CLIENT (no `run_daemon`), and `pare/tui/app.py`
contains no `run_daemon`. The :1 docstring "Entry point: python -m pare" is
TRUE.

**Cross-repo observation, OUT OF SCOPE, not filed.** `agent_core/daemon.py:71-72`
justifies catching astartup exceptions by naming "systemd's Restart=on-failure",
but both the installed and the repo unit set `Restart=always` (`:35`) with
`RestartSec=5` (`:36`). The comment's conclusion is unaffected and in fact
conservative — `always` respawns on clean exit too, so the mitigation is more
necessary, not less — but the policy it names is not the one in use. agent_core
is a dependency read from `.venv` and only its `config.py` is in this audit's
file set, so this belongs to the agent_core follow-up list, not to PARE's
findings.

**Unverifiable (carried from the subagent, both accepted):** (1) the mcp
library's own stdio-spawn call was not read; the downstream subprocess claim
rests on agent_core's comments plus the verified `workers.yaml` autoload
entries. (2) The four framework-manager constructors
(ProfileManager/WisdomManager/LearningManager/AllowlistManager) were not read
for construction-time I/O, so the startup-effects list covers the serve and
astartup paths only.

**p5 verdicts seen:** none — this file has no p5 leads.
**carry_context.md:** subagent measured 752 lines; matches synthesis.
