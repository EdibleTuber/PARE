# Verified: step 7b-ii — the mitm risk tiers

- Repo: PARE, `main`, HEAD `fcb5955`. Worker: `pare-mitm-mcp` HEAD `93411ec`.
  agent_core 1.13.0 (installed; `importlib.metadata`).
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 199-line RETURN,
  exit 0, **421 seconds**, under `dispatch.sh`'s watchdog.
- Read-receipt: reviewer reported `INDEX.md` `wc -l = 104` — **correct**. It opened the
  six in-scope files, `registry.py`, `types.py`, the build record and the quickstart,
  and nothing from `context/` beyond `INDEX.md` and `seeds.md`.
- Reviewer outcome: **zero findings, a clean result argued from source**, with a
  per-tool resolution table and fifteen claims reported as checked-and-correct.
- Synthesis outcome: **the security result is CONFIRMED and now MEASURED**, one of the
  reviewer's `MATCHES` rows is **REFUTED**, and three findings came out of the
  re-adjudication: **W13**, **W14**, **W15**.

## The question the step was scoped to, and its answer

Does mitm's `risk_default: low` give the same protection the hardware floor gives, or
none?

**None, by arithmetic.** The floor ratchet is

```python
if (floor_high is not None
        and _TIER_ORDER.get(floor_high, -1) > _TIER_ORDER.get(declared, -1)):
    declared = floor_high
```

(`agent_core/workers/risk_pool.py:345-350`), and `low` is rank 0
(`risk_pool.py:44`). The comparison is therefore unsatisfiable for every declared
tier. mitm has **no counterpart** to the ratchet step 7b-i confirmed for hardware
(`risk_default: high`, `workers.yaml:133`), and the `risk_overrides` pins carry the
entire load.

**The pins hold.** Measured against the real `WorkerRegistry.load(workers.yaml)`,
`RiskGate(overrides=reg.risk_overrides())` and `resolve_declared_tier` — not reasoned
out — for all eleven tools under three worker behaviours:

| tool | contract | advertises contract | advertises nothing | advertises `low` |
|---|---|---|---|---|
| `inject_request` | critical | critical **GATED** | critical **GATED** | critical **GATED** |
| `add_blocking_rule` | high | high **GATED** | high **GATED** | high **GATED** |
| `add_modification_rule` | high | high **GATED** | high **GATED** | high **GATED** |
| `replay_flow` | high | high **GATED** | high **GATED** | high **GATED** |
| the other seven | low | low | low | low |

For contrast, measured in the same run: an unpinned hypothetical mitm tool advertising
nothing resolves `low`; the same tool on `hardware` resolves `high`.

**This is the documented design, not an oversight**, so it is not a finding. Spec
`docs/superpowers/specs/2026-09-04-dynamic-worker-loading-design.md:829-844` (§8.8)
named this exposure in its purest form — "a mitm reload against a build that advertises
nothing drops request injection from `critical` to `low` and it auto-executes" — and
recommended pins; `054d970` added them. `docs/mitm-quickstart.md:44-48` states the
resulting posture accurately: the pins mean "their gating holds even if a worker build
under-reports its tiers." Verified true by the measurement above.

Two further layers verified, neither of which is the floor:

- `_tier_highwater[(worker, tool)]` (`risk_pool.py:178`), fed from `list_tools`
  (`:419-421`) and **not** cleared when `_tool_tiers` is (`:278-281` — "`_tier_highwater`
  is deliberately NOT cleared"), so a tool once discovered at `critical` cannot be
  reloaded down inside the process. Per-process, so lost on a daemon restart.
- `kind` defaults to `internal` (`agent_core/workers/types.py:84`). Worth knowing before
  anyone adds `kind:` to this entry: as `external_mcp`, `resolve_declared_tier` returns
  `(floor, "floor")` at `risk.py:67-68`, per-tool wire tiers are not honored at all, and
  every mitm tool would resolve `low` with the pins as the only gate.

`mitm_delete_rule` / `mitm_clear_rules` being unpinned at `low` is a **recorded operator
decision**, stated with its reasoning in
`docs/superpowers/2026-09-05-dynamic-workers-build-record.md` under "Open decisions
deliberately left to the operator", and repeated accurately at `workers.yaml:91` and
`docs/mitm-quickstart.md:42-48`. Rule 19: not a finding.

## The operator path, closed further than the reviewer closed it

The reviewer established that `/mitm up` / `/mitm down` spawn `pare-mitm-daemon` outside
the gate (`pare/commands/mitm.py:29-31`) and that this "does NOT reach any mitm tool".
That leaves the question open — it says the subprocess touches no tool, not that nothing
untrusted can reach the subprocess. Synthesis closed it: `Command`s are not
model-callable. The model's tool list is `ToolExecutor.schemas()`
(`agent_core/tools/executor.py:133-146`, called at `pare/agent.py:597`), holding worker
tools plus the declarative tools registered at `pare/agent.py:220-236` (`StaticAnalyze`,
`PublishFinding`); commands arrive as `CommandMessage` from the client
(`agent_core/daemon.py:123`). The one gated call on the operator path is `mitm.py:77`
`call_tool("mitm", "capture_health", {}, ctx=ctx)`, which resolves `low` and runs
ungated — correct for a reachability probe.

`/mitm up`'s relayed output (`mitm.py:68`) carries the mitmweb UI URL and its auth token
to the terminal unsanitised, but that is the filed **X6** class and `findings.md:985`
already lists `mitm.py:68/:79/:88` among its upstream sites. Not re-filed.

## W13 [W][Low] — the comment enumerates twelve tools against the eleven in its own sentence

`workers.yaml:85-91` says "ELEVEN tools" and then enumerates 5 + 1 + 2 + 3 + 1 = **12**,
8 of them low. The contract has **11 — 7 low, 3 high, 1 critical**
(`pare-mitm-mcp/src/pare_mitm_mcp/contract.py:32-79`, counted mechanically). There are
four reads, not five; `list_rules` is counted twice.

**Wrong when written** — a new mechanism for this class. W8, W9 and W11 are all "exact
when written, then the cited file moved underneath it". `d7a7f75` (Sep 5 2026), subject
*"correct the mitm worker's tool count and risk profile"*, wrote this sentence while the
contract had carried 11 tools / 7 low since `711fed3` (Aug 23 2026) — verified by
re-counting `TOOL_SPECS` at `711fed3` and `7c9bb6f`. The correct wording was written 17
hours later and is still in the repo: `docs/mitm-quickstart.md:18-19`, "Four read the
capture, `list_rules` reads the rule set" (`9a59641`).

**This is the refuted reviewer row.** It marked the statement `MATCHES` and listed five
tools as the evidence, `list_rules` among them — evidence for a five-tool claim against a
sentence that names six. The generalisable rule, now in the archive: a `MATCHES` whose
evidence list has a different cardinality from the claim is unadjudicated.

## W14 [W][Low] — three of mitm's four pins sit under the hardware heading

`workers.yaml:191-193` says "these four mutate or forge traffic" and exactly one pin
follows (`:194`). The other three are at `:220-222`, past the whole hardware block, under
`:196` `# --- hardware (pare-hardware-mcp), FORWARD-DECLARED ---`, whose body (`:197-202`)
says "these pins are reported as unchecked rather than failing" because `_CONTRACT_MODULES`
has no entry. False for them: `tests/test_risk_overrides_coverage.py:36` is
`"mitm": "pare_mitm_mcp.contract"`, so in any checkout that followed the install step the
same file prescribes (`:93-94`), those three are hard-checked.

Behaviourally inert — `fnmatch` does not read the file's layout, and the measurement above
shows all four pins firing. The consequence is the pruning hazard **W12** named: the pin
list is what the coverage test reconciles tool names against, and three live pins filed
beneath "FORWARD-DECLARED … contract package is not installed" are what a maintainer
tidying forward declarations deletes. Cause named from the diffs: `054d970` added all four
contiguous; `2e7b894` inserted the hardware block between them.

The reviewer cited `:194`, `:220`, `:221`, `:222` correctly and did not remark on the split.

## W15 [W][Low] — the install command handed to the operator points at a path that does not exist

`pare/commands/mitm.py:12-14`, yielded verbatim at `:65` on the `FileNotFoundError` path
(`:32-33` → `:64-66`): "install the worker into this venv: `pip install -e
~/Projects/pare-mitm-mcp`". `workers.yaml:94` carries the same string. `ls
/home/edible/Projects` → No such file or directory; the worker repos are at
`/mnt/secondary/projects/pare-*-mcp`.

The mechanism is the sharp part: `af2e082` migrated the three **machine-read** `command:`
paths in `workers.yaml` off `/home/edible/Projects/` and left the two **human-read**
`~/Projects/...` hints in the same file (`:75`, `:94`). The migration fixed what a program
reads and skipped what a person reads.

Census, so a later dispatch does not file ten rows off one grep: **10 live sites in scope**
— `pare/commands/mitm.py:14`, `workers.yaml:75`/`:94`, `tests/test_handback_schema.py:39`,
and `docs/mitm-quickstart.md:57,76,98,113,207,313`. **67 out of scope** in
`docs/superpowers/` dated plans and specs, per the W11 ruling.

Found **adjacent to the surface, not on it**, and filed for what it says about this audit's
method: dispatch 30 declared `pare/commands/mitm.py` complete at zero findings while
quoting this exact string twice (`findings.md:2231`, `established_context.md:3749`) as the
reason a claim was "not resolvable in-repo". A path quoted to explain why something is out
of scope is still a claim about the world.

## The reviewer's own record

Fifteen claims reported checked-and-correct; synthesis re-verified each and found no
second error of substance. Two slips not to inherit: its Q1 arithmetic cites tier ranks
"9≤9" and "12≤12" where `_TIER_ORDER` is `{"low": 0, "medium": 1, "high": 2,
"critical": 3}` (`risk_pool.py:44`) — invented numbers, right conclusions, and its table's
verdicts match the measurement exactly; and its `risk.py:77` citation for the no-tier
return is off by one (`:77` computes `source`, `:78` returns).

It did what the brief asked: a clean result argued from source, with coverage reported
rather than a finding reached for. The SETTLED block held — nothing from W11, W12, Q9,
X1/X4 or the delete_rule/clear_rules decision was re-filed. Second dispatch in a row where
the useful residue came from re-adjudicating a clean result rather than from the report.
