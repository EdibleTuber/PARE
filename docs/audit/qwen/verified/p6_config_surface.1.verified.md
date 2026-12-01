# Verified: the p6 analytical pass (config surface) — dispatch 52

- Repo: PARE, branch `main`, HEAD `b75f283`. Reviewer: `reviewer` /
  `local/Qwen3.8-27B-UD-Q6_K` (main slot), 575-line RETURN, exit 0.
- `carry_context.md` measured 1048 — correct at dispatch time.
- The final dispatch of step 2. It closes D2 and opens the S class.

## Outcome

Five findings, all accepted on substance. One severity raised by synthesis.

| ref | finding | class | severity |
|---|---|---|---|
| D2 | `.env.example` documents 15 of 23 live keys; the 2 load-bearing ones are undocumented | D | Low |
| S1 | the manager token reaches the daemon only via a host-only drop-in not in the repo | S | Low |
| D3 | `.env.example:5` ships the superseded BaseConfig model default | D | Low |
| D4 | `.env.example:7` calls the vault "read-only"; five managers write to it | D | Low |
| S2 | **the documented `.env` path is dead — nothing reads `.env`** | S | **Medium** |

S2 was filed `[S][Low]`; synthesis raised it to Medium. Reasons below.

## S2 — the configuration step in QUICKSTART cannot work

Verified independently, every link:

- **No loader exists.** A repo-wide grep over `*.py`, `*.toml`, `*.cfg`,
  `*.service` and `*.sh` for `dotenv|load_env|read_env|\.env\b` returns **zero**
  hits outside `docs/audit/`.
- **`python-dotenv 1.2.4` IS installed** — but only as a transitive dependency of
  `pydantic_settings`, `mcp`, `uvicorn` and `magika`. Nothing in PARE or in
  installed `agent_core` imports it (`grep -rl dotenv agent_core/` → no match).
  Its presence in the venv is not evidence of use, and would mislead anyone who
  checked only that.
- **The loader reads only the process environment.**
  `agent_core/config.py:93-95`: `for f in fields(config_cls): env_name = f"{prefix}{f.name.upper()}"` /
  `if env_name not in os.environ: continue`.
- **QUICKSTART instructs the dead path.** `QUICKSTART.md:56-58` is
  `cp .env.example .env` / `$EDITOR .env`, under a section titled "## 3. Configure".
  `:61-67` gives a "Minimum to set" table naming `PARE_INFERENCE_URL`,
  `PARE_MODEL` and `PARE_COLLECTION_ID`.
- **Nothing between §3 and §4 exports it.** §4 (`:77-82`) is
  `source .venv/bin/activate` then `python -m pare`. No `set -a`, no `source .env`,
  no `--env-file`.
- **Nothing logs the effective config.** The only startup log on this path is
  `agent_core/daemon.py:76` `logger.info("agent %s listening on %s", ...)` — which is
  exactly the success line `QUICKSTART.md:84` tells the operator to expect.

So an operator who follows the documented steps exactly creates `.env`, fills in the
three "minimum" keys, starts the daemon, sees the promised success line, and is
running on `pare/config.py` defaults with no signal that their configuration was
ignored.

**Why Medium rather than Low.** Two of the three minimum keys fail loudly per request
(a wrong `PARE_INFERENCE_URL` gives connection refused; a wrong `PARE_MODEL` makes the
manager answer 409, as `pare/config.py:25-26` states). But `PARE_COLLECTION_ID`
fails **silently** — RAG returns nothing and reads as "the vault has no answer." More
importantly this finding subsumes D2's framing: the problem is not that 8 of 23 keys
are undocumented, it is that **the 15 documented ones are inert too.** An operator has
no supported way to configure PARE except systemd `Environment=` lines or exporting by
hand, and neither is documented in QUICKSTART §3.

Not High: no security impact, no data loss, and the live deployment is unaffected
because its unit supplies the one key that matters there.

## THE INTERACTION — S2 currently masks D3 and D4, and the fix order is forced

The reviewer filed these as five independent findings. They are not independent.

`.env.example` is never read, so D3 (wrong model value) and D4 (vault comment plus a
`PARE_VAULT_PATH` pointing at `/home/edible/pal-vault-prod`) have **no effect today**.
The moment anyone "fixes" S2 by adding a dotenv loader, both become live in the same
commit:

- D3 would switch PARE to `Qwen3.5-35B-A3B-Q4_K_M`, the superseded default, against a
  slot loaded with `Qwen3.6-35B-A3B-UD-IQ4_NL_XL` → 409 per request (loud).
- D4 would re-root `ProfileManager`, `WisdomManager`, `LearningManager`,
  `AllowlistManager` and `ChannelStore` (`agent_core/runtime.py:90-102`) at
  `/home/edible/pal-vault-prod`. **Measured: that path does not exist**, and PARE's
  live vault is the BaseConfig default `/home/edible/vault` (the installed unit sets
  no `PARE_VAULT_PATH`). Whether the managers create it or raise is NOT VERIFIED —
  agent_core's manager constructors were not read.

**Fix order, stated so it cannot be got wrong: correct `.env.example`'s CONTENTS
before wiring any loader, or resolve S2 by deleting the documented path instead of
implementing it.** Adding a loader first turns two dormant documentation defects into
live behaviour change in one step.

## D3 is the rotting-literal class with a third mechanism

W7 was a wrong mechanism with an intra-repo citation. W8 and W9 were line numbers
broken by a change in another repo. D3 is neither: it is a **value** that was correct
until a subclass shadowed the field it mirrored.

Archaeology verified by synthesis (the reviewer's claim, re-run):
`git show 41f8fa8:pare/config.py` at `41f8fa8` (2026-05-16, "chore(systemd): document
operator edits + finalize .env.example") shows `PAREConfig` carrying **only**
`apk_re_agents_url`. There was no `model` field, so the effective default came from
`BaseConfig` — and `agent_core/config.py:31` is `model: str = "Qwen3.5-35B-A3B-Q4_K_M"`
to this day. `.env.example:5` matched the effective default exactly when written.

PARE later added its own `model` at `pare/config.py:30`
(`"Qwen3.6-35B-A3B-UD-IQ4_NL_XL"`, with `:24-29` recording the 2026-10-04 slot move),
which shadows the parent. `.env.example:5` was never revisited.

**Correction to synthesis's own earlier reading.** During the dispatch-52 brief
preparation synthesis noted `agent_core/config.py:44` (`batch_model`) as the "third
site" carrying the older string. That is a coincidental reuse of the same model name.
The load-bearing site is `agent_core/config.py:31` (`model`) — the field PARE shadows —
and it is what makes D3 a shadowing defect rather than an arbitrary stale string.

## Q-A — the inverse check paid off, and synthesis found it understated

The brief asked whether "one default" meant "one site" or "p6 found one site",
applying the p4 lesson to p6. The reviewer answered 15 of 16 with one exception and
found it: **`PARE_PROJECT_MARKER` has two live sites** — `agent_core/config.py:46`
(`project_marker: str | None = None`) and `pare/config.py:42`
(`project_marker: str | None = ".pare"`) — and p6a's summary row reports only
`["None"]`. Effective value is `".pare"`, pinned by
`tests/test_agent_capture_wiring.py:17` `assert PAREConfig().project_marker == ".pare"`.
All verified.

Synthesis then re-measured the whole summary set and the under-detection is **seven
keys, not one**.

### Synthesis's own measurement was wrong first, and the error is instructive

Synthesis reported 17 summary rows to the session before this dispatch. **There are
23.** The method was `reflow.reassemble`'s `other` bucket plus a trailing-comma
repair — and that method structurally cannot see the 6 rows whose `defaults_differ`
is `[]`, because an empty list has no trailing comma, so those rows never land in
`other`. The recovery instrument silently dropped exactly the subset that the repair
was not needed for, and that subset was the most interesting one. Fourth broken-ruler
instance of this audit, after `mkbrief.py`, `sweep_rejects.py` and X6's citations.

Correct reconstruction (group the `not_json` fragments by `summary_key`, strip
trailing commas, `json.JSONDecoder().raw_decode`): **23 of 23 parse.**

| verdict | count | keys |
|---|---|---|
| single default | 16 | INFERENCE_URL, SOCKET_PATH, HISTORY_DEPTH, VAULT_PATH, COLLECTION_ID, USERNAME, SEARXNG_URL, FETCH_MAX_BYTES, FETCH_TIMEOUT, MAX_RESPONSE_TOKENS, BATCH_ENABLED, BATCH_INFERENCE_URL, BATCH_MODEL, SCRATCHPAD_MAX_BYTES, APK_RE_AGENTS_URL, **PROJECT_MARKER (wrong — misses `.pare`)** |
| two defaults | 1 | **MODEL** → D3 |
| `defaults_differ: []` | 6 | CONTEXT_WINDOW_TOKENS, MANAGER_TOKEN, ARCTICBASE_URL, ENABLE_APK_RE_AGENTS, WORKERS_YAML_PATH, AUDIT_DIR |

**All six "no default" rows are wrong.** Every one of those keys has a default in
source, confirmed by dataclass introspection and by line: `context_window_tokens: int = 32768`
(`agent_core/config.py:34`), `manager_token` (`:47`), `enable_apk_re_agents: bool = False`
(`pare/config.py:37`), `workers_yaml_path: str = "workers.yaml"` (`:38`), `audit_dir`
(`:39-41`), `arcticbase_url: str = ""` (`:48`).

So p6a's summary rows are wrong for **7 of 23 keys** — six false "no default" plus one
missed shadow. The reviewer reported the six as "accepted empty" without checking them
against source; synthesis checked and they are all false.

### p6a instrument defect — two of five summary fields are universally empty

`defined_in` and `referenced_in` are `[]` in **all 23** rows. They carry no information
in any row of the pass, so any analysis resting on them is resting on nothing. Q-A's
answer therefore stands on source reads, not on p6a's own fields — which the reviewer
stated, correctly.

## p6c's 7 `quote_mismatch` rows — correctly rejected, the first null result of that class

All 7 cite `pare/config.py:52` with the text of `:53`. `:52` is the docstring
(`"""Load PARE config from PARE_* environment variables."""`) and `:53` is
`return _load_base_config(PAREConfig, agent_name="pare")`. Off by one, so the citation
gate was right to reject them. Verified row by row.

This is the **first time the `quote_mismatch` class has produced nothing**, and it is
worth recording for the 222-lead recovery sub-audit: the class is not uniformly
substantive. W7 came from a recovered lead and 9 of d50's 10 were recovered, but these
7 are genuine extractor errors. Expected yield is somewhere below 100%.

## Also verified for the drift table

- **Installed unit vs repo unit: byte-identical** (`diff -u` exit 0). Null result.
- **`deploy/systemd/pare-daemon.service` supplies two env lines only** — `:32`
  `Environment=PARE_ARCTICBASE_URL=http://100.82.222.92:2929` and `:34`
  `Environment=PYTHONUNBUFFERED=1`. No token. Confirms S1.
- **Token file `/home/edible/.config/llama/token.env` is mode 0600**, three keys
  (`MANAGER_TOKEN`, `PAL_MANAGER_TOKEN`, `PARE_MANAGER_TOKEN`). Correct. Null result.
  Values not read and not recorded.
- **`.env.example` has 15 keys; `PAREConfig` has 23 fields.** Nothing in
  `.env.example` is absent from the dataclass, so the drift is one-directional. The 8
  undocumented: `PARE_ARCTICBASE_URL`, `PARE_AUDIT_DIR`, `PARE_CONTEXT_WINDOW_TOKENS`,
  `PARE_ENABLE_APK_RE_AGENTS`, `PARE_MANAGER_TOKEN`, `PARE_PROJECT_MARKER`,
  `PARE_SOCKET_PATH`, `PARE_WORKERS_YAML_PATH`.
- **`p6a_code.rejects.jsonl`'s 1650 lines reassemble to an exact set-match for the 185
  accepted rows** (0 only-in-rejects, 0 only-in-accepted). Pure duplicate — but see
  the correction above: the 23 summary rows live in that same file and are NOT
  duplicates, so "the rejects file is noise" was too strong as first stated.
