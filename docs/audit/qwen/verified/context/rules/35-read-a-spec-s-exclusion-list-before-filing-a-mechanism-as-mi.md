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
**OPEN LEAD, deliberately not filed here because it is outside this surface:**
`publish_finding` MUTATES an external system (ArcticBase) and is therefore an
ungated, unaudited write — whether the ArcticBase artifacts spec documents that
was NOT checked. Worth a step of its own. `AuditEntry` has 16 fields; the four
specified-and-absent ones are `mcp_protocol_version`, `findings_ref`,
`session_id`, `session_epoch` (`args_redacted` is W17; `taint_propagation` is
W21). `_http.py` builds URLs from configuration only — the model's `apk_path`
reaches the JSON body and nothing else.
