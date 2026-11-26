# Verified: the apk_re_agents X/W check

- Repo: PARE, `main`, HEAD `986e9fd`. Installed agent_core 1.13.0.
- Reviewer: `reviewer-egpu` / `local/Qwen3.6-35B-A3B-UD-IQ4_NL_XL`, 306-line RETURN,
  exit 0, **525 seconds**.
- Read-receipt: `INDEX.md` `wc -l = 135` — **correct**.
- Reviewer outcome: five findings — three Low, one Medium, one High — of which it
  correctly labelled two as existing findings at new sites.
- Synthesis outcome: **three refuted, two confirmed-and-subsumed, zero filed as
  written. W21 [Low]** filed instead, found by synthesis while tracing the boundary.
  The commented worker block, the other half of the pending item, is closed with no
  finding.

## Reachability was measured before the dispatch, and it changes how everything reads

`PAREConfig.enable_apk_re_agents` is **False**, and the live daemon sets only two
`PARE_*` keys, neither of them this one. So `StaticAnalyze` is **not registered on the
audited host** and the entire surface is LATENT. That went into the brief as a
measured fact rather than a question, and the reviewer stamped every finding LATENT
accordingly — the right outcome, and cheaper than letting it guess.

## The outbound direction is clean, and structurally so

`static_analyze.py:44` takes `args["apk_path"]` with no validation, which is exactly
the kind of thing this axis exists to find. It is fine, and the reason is worth
recording: `_http.py` puts that value in a JSON **body** (`:46`
`json={"apk_path": apk_path}`) and builds every URL from configuration alone (`:45`
`f"{self.base_url}/jobs"`, `:53` `f"{self.base_url}/jobs/{job_id}"`). **The model's
value cannot reach the URL, the method, or a header.** All 89 lines read.

## The three refutations

**F1 — refuted as reasoned, observation kept.** It argued the tier lives in
`workers.yaml`, "which the reviewer cannot see in this repo." `workers.yaml` is in
this repo, at the root. More to the point, `static_analyze` is a **declarative** tool
(`agent.py:221`, "Declarative tools only"), so `workers.yaml` has no bearing on it.

Its underlying observation is true and better than its framing: `StaticAnalyze`
(`:17-41`) has no tier field, and **declarative tools never reach the risk pool at
all** — `ToolExecutor.run` (`agent_core/tools/executor.py:122-131`) is
`await tool.run(arguments, ctx)` with no pool, no gate, no audit row, while worker
tools are gated inside `_DynamicTool.run`. So `static_analyze.py:3`'s "Risk tier:
low." names a classification this tool does not carry.

Not filed, and the reasoning matters: `low` means ungated, which is what an untiered
declarative tool already gets, so the docstring is false about the mechanism and right
about the outcome. §4.10's enforcement point 3 scopes HITL gates to
operator-destructive operations, and submitting an APK for analysis is not one.
Neither sibling declarative tool makes a tier claim, so it is a one-off rather than a
pattern worth a row.

**F2 — refuted.** The description does say "Path must be reachable by the
apk_re_agents coordinator's shared volume" (`:27-29`), so the quote was partial but
the claim was fair. It is still not a finding: **no validation is possible.** The
shared volume is the service's filesystem, not PARE's, so reachability is a
service-side fact — which the brief put out of scope, and correctly. The sentence is
an instruction to the model, not a promise of a check.

**F3 — refuted.** "`apk_re_agents_url` has no scheme or host validation." Configuration
is trusted input by definition; an operator who points it at a hostile host is
attacking themselves. S3 already carries exactly this reasoning for
`PARE_SOCKET_PATH`, and it is the same answer.

## The two it got right about itself

F4 and F5 trace the tool's result to `conv.add_tool_result` (`agent.py:787`, `:818`)
and from there to the TUI chokepoint (**X6**) and the model's context without
`wrap_untrusted` (**X8**). Both are correct, and **the reviewer labelled them itself**
— "Per the settled rules, this is X6 at a new site, not a new finding. Reported for
completeness." That is the second dispatch running to apply that instruction
unprompted. No rows added: X6 covers everything reaching that sink and X8 covers every
unwrapped result, so these are consequences at a latent new site.

## W21 — the spec sent me hunting for a mechanism it had already declined

Tracing the boundary turned up `specs/2026-05-12-pare-v1-design.md:395`, in the
apk_re_agents section: "Taint propagation (§4.5/§4.10) raises the tier of any
subsequent tool call whose args derive from these fields. Structured fields ... are
not tainted; free-form fields are."

`grep -rniE taint` over `pare/` and the whole installed `agent_core/` returns **zero
hits**. §4.9 (`:236`) lists `taint_propagation` as an audit-entry field, and
`AuditEntry` has no such field. Three signals, all pointing at an X8-class
specified-and-not-built finding. **I was drafting it as one.**

§4.10.1's closing sentence reversed it: "No HMAC, no side-index, no substring
matching, **no taint propagation**, no guardrail model." Explicit, reasoned, and
calibrated to the §1 benign threat model. The code is right. `:395` and `:236` are the
drift — and `:395` cites §4.5/§4.10 as its authority, which is the section that denies
it.

So the finding inverted: not a missing mechanism, but a spec that contradicts itself
about a security control, where a reader who reaches §5.4 or §4.9 first concludes a
tier-escalation protects apk findings. That is now rule 35, and the demonstrated
consequence is this audit's own detour.

**The field comparison that came with it.** `AuditEntry` has 16 fields; §4.9 names six
it lacks. One (`args_redacted`) is already W17. One (`taint_propagation`) is the
contradiction. The remaining four — `mcp_protocol_version`, `findings_ref`,
`session_id`, `session_epoch` — are specified without qualification and simply absent.
**Credit where the spec was followed, which makes those four worse rather than
better:** `:241` marks `recipe_id` and `parent_call_id` "slots reserved for v1.x
recipes; nullable in v1", and both ARE present. Where the spec was explicit about
deferring, the field exists.

**Why 7c-iii missed it:** that step's Q3 asked what one audit row HOLDS and where each
value originates — answerable entirely from `AuditEntry`. It never compared that set
against the spec's. Field provenance and field completeness are different axes over
one type. Rule 29, fourth instance.

## The commented block — no finding, and it says so itself

`workers.yaml:143` heads it "apk_re_agents (Streamable HTTP) — **disabled until
services run + discovery hardened**." Explicitly not-yet-live, so rule 19.

Recorded because the pending item asked: it lists **8** workers on ports 9000-9007,
with `code_analyzer` alone at `risk_default: medium`, while `static_analyze.py:24-26`
enumerates **6** analysers — the same set minus `unpacker` and `mobsf_analyzer`. Not
filed: the lists serve different purposes, `static_analyze.py:56` iterates whatever
keys the service actually returns rather than the enumerated list, and **which list
matches reality cannot be settled from this host.** `apk_re_agents` is not on this
disk, and the spec's own tracking pointer (`:398`,
`~/Projects/apk_re_agents/docs/pare-integration-direction.md`) sits under the
`~/Projects` tree W15 measured absent. Said plainly rather than guessed.

## Open lead, deliberately not filed

**Declarative tools bypass the risk gate AND the audit log entirely**, so no
`AuditEntry` is written for `static_analyze`, `publish_finding` or `read_vault_doc`.
For `static_analyze` that is harmless — it is a read-shaped submission. But
**`publish_finding` MUTATES an external system** (ArcticBase), which makes it an
ungated, unaudited write. Whether the ArcticBase artifacts spec documents that was
NOT checked here, because it is a different surface and this brief was scoped to one.
It deserves a step of its own and is recorded in `established_context.md` as a lead
rather than filed on a hunch.

## Not claimed

What the apk_re_agents service does with the path it receives, or whether its
response shape matches either enumeration — it is not on this disk and the brief
ruled speculation about it out. Whether `PARE_ENABLE_APK_RE_AGENTS` is set on any
other host.
