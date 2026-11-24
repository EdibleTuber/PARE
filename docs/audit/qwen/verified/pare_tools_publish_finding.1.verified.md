# Verified: pare_tools_publish_finding p2(2)+p4(6)+p5(9)+p5-rec(2) (task 1/1)

(p1/p3 for this file are `{"none": true}` (15 bytes each) — zero leads,
 verified pre-dispatch. Synthesis-persisted after re-adjudication: the
 subagent's write tool was DENIED — 24th denied write of the audit — and it
 returned the full report in its RETURN.
 19 leads = the 17 kept jsonl leads + 2 RECOVERED pre-dispatch from the p5
 rejects file via docs/audit/qwen/reflow.py (reflowed-quote class: the quote is
 a sentence the source wraps across lines, so the single-line citation gate
 could not validate it — p5-rec:38-39 spans two adjacent string literals in
 `description`, p5-rec:83-85 spans a multi-line `#` comment; both resolutions
 re-verified to carry their quote and both land within 2 lines of the model's
 own citation).
 COUNTS CLEAN THIS DISPATCH — the first with no RETURN miscount since dispatch
 32: "Ruled out: 19" matches the body (2+1+2+1+2+9+2), and the p5 tally
 consistent=9 contradicted=0 cannot_tell=0 is EXACT against the kept jsonl.
 established_context.md wc -l 3633 confirmed in the RETURN as the brief
 required. Pre-dispatch mechanical checks: quote check 17/17 kept leads, 0
 mismatches; p5 evidence 9/9 of the 9 cited; p5 rejects 99 not_json
 line-fragments reassembling to the 9 kept leads + the 2 recovered leads above,
 nothing else. Citation base 050751e→28ef2db, tree code-identical
 (`git log --oneline 050751e..HEAD -- pare/ bench/ scripts/` returns nothing).
 TWO SYNTHESIS CORRECTIONS, neither changing a ruling — see Notes: the
 RETURN's ArcticBaseError enumeration is incomplete (four of five subclasses),
 and its "finding not lost" wording overstates what the code does. No subagent
 ruling was flipped. No W findings.)

## Ruled out

p2:70 — `except (ProjectSlugError, OSError, UnicodeDecodeError)` converts the slug-read failure into `_err(str(exc))` (:76); the operator sees `{"status": "error", "reason": ...}` rather than a traceback through the tool loop. Hierarchy verified: `NoProjectError` and `InvalidStoredSlugError` both subclass `ProjectSlugError` (pare/project_slug.py:45/:49/:53), so no slug-layer exception escapes this handler.
p2:82 — `except ArcticBaseError` converts the publish failure into `_err(f"{type(exc).__name__}: {exc}")` (:86), which names WHICH failure class occurred — the point of the :83-85 comment. Hierarchy verified: all FIVE subclasses are caught (NotConfigured :49, Unreachable :53, PublishFailed :57, ContentTooLarge :61, UnpublishableKind :65, in pare/arcticbase.py). Transport errors are wrapped before they get here (`raise Unreachable(...) from e`, arcticbase.py:100), and any unwrapped escape would still reach the executor catch-all (executor.py:130-131, dispatch-36 mechanism) and surface. No silent loss.
p4:65 — `cwd = getattr(ctx, "cwd", None) or str(Path.cwd())` is local computation; `Path.cwd()` is a process-state read, not an external effect.
p4:68,69 — `resolve_project_slug(...)` reads the marker file; every failure mode it can raise is caught at :70 (verified hierarchy above, plus OSError and UnicodeDecodeError for non-UTF-8 bytes / unreadable marker — the cases the :71-75 comment names). Failure returns JSON, not a traceback.
p4:78 — `ArcticBaseClient(config.arcticbase_url)` is object construction; no network call is made here.
p4:80,81 — `ensure_workbench` (:80) and `publish_report` (:81) are the file's real external effects (HTTP to ArcticBase) and both are inside the try whose handler is :82. A failure is REPORTED, naming the failure class; it is not retried and not queued — see Notes for the precise characterization. Consistent with the documented posture that an unconfigured workbench publishes nothing rather than guessing a default (pare/config.py:44-48). Ruled out.
p5:59 — consistent, TRUE: the blank-title check at :59 returns `_err` at :60.
p5:61 — consistent, TRUE: the blank-markdown check at :61 returns `_err` at :62.
p5:70 — consistent, TRUE: the except block at :70 returns `_err(str(exc))` at :76.
p5:82 — consistent, TRUE: the except block at :82 returns `_err(f"{type(exc).__name__}: {exc}")` at :86.
p5:89 — consistent, TRUE: the success path returns `json.dumps({...})` at :89-94.
p5:90 — consistent, TRUE: `"status": "ok"` at :90.
p5:91 — consistent, TRUE: `"slug": slug` at :91.
p5:92 — consistent, TRUE: `"object_id": oid` at :92.
p5:93 — consistent, TRUE: `"url": f"{base}/wb/{slug}"` at :93, with `base` the rstripped configured URL (:88).
p5-rec:38-39 — consistent, TRUE: the `description` claim "Returns JSON: {status, slug, object_id, url}" is delivered in full by :89-94; all four keys present on the success path. (Recovered lead; the quote spans two adjacent string literals, which is why the gate rejected the citation.)
p5-rec:83-85 — consistent, TRUE: "Reported, never raised" — the :82 handler returns `_err(...)` and nothing re-raises, so no ArcticBase exception reaches the caller. The same comment's "§10 says the operator has five candidates to choose between" is ALSO true: pare/arcticbase.py defines exactly five ArcticBaseError subclasses, and `type(exc).__name__` in the returned reason is what tells the operator which one. (Recovered lead; the quote spans a multi-line `#` comment.)

## Notes

- CORRECTION to the RETURN (ruling unaffected): its Notes enumerate the
  ArcticBaseError subclasses as "NotConfigured, Unreachable, PublishFailed,
  UnpublishableKind" — FOUR. There are FIVE: `ContentTooLarge`
  (pare/arcticbase.py:61) is missing. All five subclass ArcticBaseError, so the
  p2:82 ruling stands unchanged. Worth recording because the reviewer was at
  that moment adjudicating the :83-85 comment that says "five candidates", and
  its own enumeration contradicted the claim it was checking. Same class as
  dispatch 36's imprecise `:36` AGENT_NAMES cite: content right, enumeration
  loose.
- CORRECTION to the RETURN's wording (ruling unaffected): "failure returns JSON
  error, finding not lost" overstates it. The brief asked what happens to a
  finding that fails to publish. Measured: it is REPORTED, not retried and not
  persisted — there is no queue, no spool, no second attempt; the markdown
  exists only in the conversation that produced it. That is the documented
  posture rather than a defect (pare/config.py:44-48: an unconfigured workbench
  publishes nothing rather than defaulting to localhost), and the reason string
  names the failure class so the operator knows which of the five candidates
  fired. Not a finding; "not lost" is simply the wrong word for "reported".
- p4 kind over-label, 4 of 6 (the standing class): :65/:68/:69 labelled
  `fs_query` are local computation and a marker-file read; :78 labelled `http`
  is zero-network object construction. The only real HTTP effects are :80/:81.
- p5 verdict counts measured over the kept jsonl: consistent=9, contradicted=0,
  cannot_tell=0 — EXACT against the RETURN. Recovered leads: consistent=2.
- Zero cannot_tell in this file, so no cross-file promotion was needed.
