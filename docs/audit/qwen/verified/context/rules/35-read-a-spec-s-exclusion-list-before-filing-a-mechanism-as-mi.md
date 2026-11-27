# REUSABLE — read a spec's exclusion list before filing a mechanism as missing


A spec that asserts a mechanism in one section and disclaims it in another will
send you hunting for something that was never meant to exist. The disclaimer is
usually the more authoritative of the two, because exclusion lists are written
deliberately and restatements drift. So before filing "specified and not built",
find the section that DEFINES the mechanism and read its limits paragraph.

**Measured instance (apk_re_agents step, 2026-11-26).** Walking the
apk_re_agents trust boundary turned up
`specs/2026-05-12-pare-v1-design.md:395`: "Taint propagation (§4.5/§4.10)
raises the tier of any subsequent tool call whose args derive from these
fields." `grep -rniE taint` over `pare/` and the whole installed `agent_core/`
returns **zero hits**, and §4.9 lists `taint_propagation` as an audit-entry
field that `AuditEntry` does not have. That is three signals pointing at an
X8-class finding — a specified security mechanism entirely unbuilt — and it was
being drafted as one.

§4.10.1's closing sentence reversed it: "No HMAC, no side-index, no substring
matching, **no taint propagation**, no guardrail model." The exclusion is
explicit and reasoned, calibrated to the §1 benign threat model. The code is
right; `:395` and `:236` are the drift. The finding inverted from "a mechanism
is missing" to "the spec contradicts itself, and `:395` cites as its authority
the very section that denies it" — which became W21.

**The habit.** When a spec sentence asserts a mechanism, do two things before
filing its absence: follow the cross-reference it gives (`:395` cites
§4.5/§4.10 — read them), and grep the spec for its own negations ("no ", "not
", "does not", "out of scope", "deferred", "sufficient for"). A design document
states what it declines as carefully as what it requires, and the decline is
where the calibration lives.

**Corollary, and it is the same shape as rule 30 from the other direction.**
Rule 30 says check that a documented rationale addresses YOUR gap. This says
check that a documented ASSERTION is not contradicted by its own authority.
Both failures come from reading one sentence of a spec and treating it as the
spec's position.

**Facts for later steps (apk_re_agents).** `StaticAnalyze` is one of PARE's
three declarative tools and is NOT registered on the audited host
(`enable_apk_re_agents` False; the live daemon sets only `PARE_ARCTICBASE_URL`
and `PARE_MANAGER_TOKEN`). **Declarative tools bypass the risk gate and the
audit log entirely**: `ToolExecutor.run` (`agent_core/tools/executor.py:122-131`)
is `await tool.run(arguments, ctx)` with no pool, while worker tools are gated
inside `_DynamicTool.run` -> `RiskAwareToolPool.call_tool`. So no `AuditEntry`
is ever written for `static_analyze`, `publish_finding` or `read_vault_doc`.
**OPEN LEAD — CLOSED 2026-11-27, NO NEW FINDING. The spec DOES account for
it, and the gap is in the spec rather than in the implementation.**
`publish_finding` MUTATES an external system (ArcticBase) and is therefore an
ungated, unaudited write — whether the ArcticBase artifacts spec documents that
was NOT checked. Worth a step of its own.

**The check, finally run.** Four measurements settle it:

1. **The bypass is real and is W24's, already filed.** `ToolExecutor.run`
   (`agent_core/tools/executor.py:122-127`) is a lookup then
   `return await tool.run(arguments, ctx)` — no pool, no gate, no audit. A
   WORKER tool reaches the gate only because the factory-generated `run` calls
   it: `agent_core/workers/tool_factory.py:70`
   `result = await pool.call_tool(worker.name, tool_name, args, ctx=ctx)`. A
   declarative tool's `run` is PARE's own code. `register_tools`
   (`pare/agent.py:220-236`) says so in its first line: "Declarative tools
   only."
2. **§4.9's audit-entry schema CANNOT be populated for a declarative tool, so
   it never specified one.** `specs/2026-05-12-pare-v1-design.md:233-241`
   requires `request_id` ("the MCP request ID"),
   `worker_contract_version`, `mcp_protocol_version`, `worker`,
   `declared_tier`, `effective_tier`, `override_reason`,
   `taint_propagation`. A declarative tool has no MCP request, no worker and
   **no tier at all** — verified: neither `agent_core/tools/base.py` nor
   `pare/tools/publish_finding.py` declares any risk or approval attribute.
   "Per-tool" in §4.9 therefore means "per worker-tool" by construction.
3. **§4.10's trust boundary is scoped to worker output, not to tools.**
   `:245`: "**Worker outputs** are treated as untrusted-but-not-adversarial
   content ... Five enforcement points". Nothing there reaches a declarative
   tool.
4. **The artifacts spec names this exact state and ACCEPTS it.**
   `specs/2026-09-06-arcticbase-artifacts-design.md:399-400`: "**Two audit
   logs, unreconciled.** ArcticBase's `audit.jsonl` and PARE's dispatch rows
   are separate records, and nothing joins them. **Acceptable while one person
   operates both.**" It is carried as a known issue at `:614` (§7) and the
   retention table at `:479` scopes PARE's rows to "one row per dispatch" of
   the pool. Rule 19 applies squarely: a documented accepted risk is not a
   finding.

**So the implementation does what the specs describe, and no finding is filed.**
What the specs did not anticipate is a DECLARATIVE tool performing an external
mutating write — §4.9's schema presumes every audited dispatch is an MCP worker
dispatch, and `publish_finding` is neither audited nor expected to be. That is
a spec gap, not an implementation defect, and it is recorded here rather than
filed because every consequence of it is either documented and accepted (4) or
argued the other way by W24 itself (gating a publish tool would be perverse,
since publishing is its whole purpose).

**AND IT CORRECTS ONE CLAUSE OF W24, which is why this closure matters.** W24's
body reads "its external writes produce no `AuditEntry` at all ... There is no
gate to stop it and **no trail of what it published**." The first half is
right. The last clause is too strong: the artifacts spec states ArcticBase
keeps its own `audit.jsonl`, so a trail plausibly exists on the far side of the
write — PARE simply cannot join it. **Not verified from this repo**, because
ArcticBase is a separate system and only its client (`pare/arcticbase.py`)
lives here; the claim rests on the spec's own sentence. W24's finding is
unchanged — the defect is the docstring's false description of the chain — and
its row now says "no trail in PARE's audit log" with this caveat attached. `AuditEntry` has 16 fields; the four
specified-and-absent ones are `mcp_protocol_version`, `findings_ref`,
`session_id`, `session_epoch` (`args_redacted` is W17; `taint_propagation` is
W21). `_http.py` builds URLs from configuration only — the model's `apk_path`
reaches the JSON body and nothing else.
