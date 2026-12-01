# Verified: pare_config p4(3)+p5(2)+rec(6) = 11 leads (task 1/1)

Strongest RETURN of the synthesis so far: it resolved both of the file's
`cannot_tell` leads by following the chain, correctly classified all three p4
leads as misclassifications, and found a defence layer synthesis had missed.
Synthesis corrected its one finding's severity on a live measurement.

## D1 [D][Low] `model` default pins a literal that must match external state, and has already rotted once

`pare/config.py:30` defaults `model` to `"Qwen3.6-35B-A3B-UD-IQ4_NL_XL"`, a value
that must agree with whatever the inference manager has loaded on the re slot.
The comment at :24-29 records that this literal ALREADY went stale once
(gemma-4-26b-a4b -> Qwen3.6-35B-A3B on 2026-10-04). This is the rotting-literal
class: a default that is correct today only because external state happens to
match it.
SEVERITY IS LOW, NOT the subagent's MEDIUM. Its Medium rested on the claim that
the mismatch is "loud but not self-diagnosing (the error does not name the
expected vs actual model)". Synthesis DISPROVED that by querying the live
manager with a deliberately not-loaded id:
  POST /v1/chat/completions {"model":"gemma-4-26b-a4b-it-q4_k_m"} -> HTTP 409
  {"error":{"type":"model_not_loaded","message":"model '...' not loaded on any
   slot (loaded: main='Qwen3.8-27B-UD-Q6_K', egpu='Qwen3.6-35B-A3B-UD-IQ4_NL_XL');
   POST /swap to load it, or request the model that is already loaded"}}
The 409 names the requested model, EVERY loaded model per slot, and the remedy.
So the failure is loud AND fully self-diagnosing, on the first request, and
`PARE_MODEL` overrides the default without a code change (measured in dispatch
45 prep). What remains is a maintenance liability, not a reachable defect.
Fix shape (per the stop-the-clock principle): derive the value from the manager
or drop the default, rather than correcting the literal to today's value.
Leads: none — synthesis and subagent both reached it from brief Q-B, no lead
flagged it.

## Ruled out

p4:32 — not an effect: a plain string DEFAULT VALUE (`str =
  "http://127.0.0.1:8000"`). Nothing in this file contacts that URL; it is used
  only by `ApkReAgentsClient` (agent.py:172), built only when
  `enable_apk_re_agents` is true. p4 mislabeled `kind=http`.
p4:40 — not an external effect worth filing: `Path.home()` resolves via the HOME
  env var, and runs at dataclass INSTANTIATION (agent_core/config.py:110
  `config_cls(**kwargs)`), not import. p4 mislabeled `kind=fs_query`. NOTE: the
  subagent asserted it "does NOT touch the filesystem" while itself naming the
  `pwd` fallback one clause earlier — the claim holds only when HOME is set; the
  pwd path consults the passwd database. The conclusion (not a filesystem query
  as cited) stands, the absolute phrasing does not.
p4:53 — a real effect with the correct kind (`env_read`), but DELEGATED: the
  read happens inside `_load_base_config` (agent_core/config.py:95-97), not at
  this line. Correctly adjudicated; not a defect.
p5:3 — "All settings read from PARE_* env vars": CONSISTENT. `load_config`
  iterates `fields(config_cls)`, so all 23 fields (7 local + 16 inherited) are
  covered. Independently measured by synthesis in prep.
p5:29 — "model overridable via PARE_MODEL": `cannot_tell_from_this_file`
  RESOLVED to CONSISTENT by following the chain, as the brief required.
  Independently measured by synthesis: PARE_MODEL=SENTINEL-MODEL-ID is honoured.
p5-rec:20-21, :33-36, :34-36, :44-47 — resolved from `cannot_tell` to
  consistent against the real consumers; see Notes.
p5-rec:24-26 — remains `cannot_tell` from the repo: the manager's 409 behaviour
  is external. Synthesis CLOSED this out-of-repo gap by measurement (see D1), so
  it need not stay open.
p5-rec:45-47 — consistent: the empty default genuinely publishes nothing.

## Notes

carry_context.md lines measured: 661 — CORRECT.

Q-A: answered and CORRECT on all three. Two of the three p4 leads are not
  effects at all; the third is real but delegated. This makes p4's record on
  this file 0 for 3, the first measured p4 OVER-detection run, and the
  counterpart to the p4 UNDER-detections of dispatches 41 and 43. CARRY: p4
  errs in BOTH directions — it misses effects whose receiver is not named
  literally at the call site, and it reports URL-shaped and path-shaped DATA as
  effects.
Q-B: answered. See D1, severity corrected downward on a live probe.
Q-C: answered, CORRECT, and BETTER THAN SYNTHESIS'S OWN PREP. Synthesis had
  established one defence — the registration gate at agent.py:231, which only
  appends `PublishFinding` when `arcticbase_url` is truthy, making
  publish_finding.py:78's unguarded client construction unreachable. The
  subagent found a SECOND, INDEPENDENT layer synthesis had missed:
  `ArcticBaseClient._api` (pare/arcticbase.py:78-85) itself raises
  `NotConfigured` when `self._base` is empty, with a comment making the same
  argument config.py:44-47 makes ("A default that is wrong for every deployment
  but one publishes findings into a void that looks like success"). So the
  empty-default claim is defended twice over. Credit to the subagent. (Its
  phrase "which is caught at :82" is garbled — :78-85 is the raise site, not a
  catch — but the mechanism it identified is real.)

SUBAGENT ERRORS (2):
1. SEVERITY INFLATION on its only finding, resting on an unverified premise
   about the manager's error text. Disproved by one live request. The premise
   was also in tension with its own p5-rec:24-26 ruling, where it correctly
   said the manager's 409 behaviour is "external to this repo" and unverifiable
   — it then relied on a specific claim about that same behaviour to set
   severity.
2. COUNTING: the brief's recovered-lead block states the observed verdicts as
   consistent=2, cannot_tell=4 (20-21 and 45-47 consistent; 24-26, 33-36,
   34-36, 44-47 cannot_tell). Its RETURN reports "Recovered p5 verdicts:
   consistent=5 contradicted=0 cannot_tell=1" — its POST-ADJUDICATION tally
   (it resolved three cannot_tells, 2+3=5 and 4-3=1). 27th counting issue, and
   the dispatch-42 sub-class recurring. PARTIAL MITIGATION: for the KEPT leads
   it disclosed the same transformation explicitly ("p5:29 resolved to
   consistent via agent_core/config.py:93-105"), so the omission is confined to
   the recovered block. Lead ACCOUNTING was exactly right: 11 of 11.

NOT a subagent error: the `p5-rec:20-21` style labels are line RANGES emitted by
mkbrief.py in the brief itself, not citations the subagent invented. Two of them
overlap (33-36 / 34-36 and 44-47 / 45-47). Synthesis checked this before
attributing it. mkbrief's recovered-lead labelling is worth tightening for the
remaining dispatches; recorded under inventory quality rather than filed.
