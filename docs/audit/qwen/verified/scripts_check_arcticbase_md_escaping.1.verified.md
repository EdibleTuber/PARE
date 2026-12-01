# Verified: scripts_check_arcticbase_md_escaping p2(2)+p3(5)+p5(17) (task 1/1)

(p1 and p4 for this file are `{"none": true}` — zero leads. The p3
rejects file held one cap-truncated fragment; synthesis reassembled
its fields and adjudged it the audit's only true lost lead — the
line-79 handle_starttag append — and the subagent adjudicated it as a
25th lead, cited "p3:79 (recovered)". The p5 rejects file held 153
not_json field-per-line fragments; synthesis reassembled them and
found a 1:1 full-tuple-identical duplicate of the 17 kept leads (a
degenerate-format run recovered 2026-11-15; this pass is one of the
29 zero-byte p5 passes) — no gap, no lost leads.
Synthesis-persisted after re-adjudication: the subagent's write
tool was DENIED — 19th denied write of the audit (19 denied vs
4 non-denied) — and it returned the full report in RETURN; this
file records that adjudication, re-verified by synthesis's own
full re-read of the 147-line source (all in-file cites) plus
ranged reads into the sibling ArcticBase checkout at HEAD bbf9a7e
(READ-ONLY, first dispatch granted it): backend/src/arctic_base/api/
render.py:18-40 (the `_make_md` fallback at :21-33 mirrors
build_renderer :42-60; tasklists `except Exception: pass` at :30-32
— the script docstring's "swallows the ImportError" is accurate
since ImportError ⊂ Exception), frontend/src/lib/themed/
MdViewer.svelte:20-45 (:32 iframe has no `sandbox` attribute),
backend/pyproject.toml:1-25 (:13 `mdit-py-plugins>=0.4`). ArcticBase
is consumed, not modified. No subagent ruling was flipped.
Spot-checks re-adjudicated: p2-A:38, p2-A:53, p5:5, p5:9, p5:15,
p5:16, p3:79 (recovered); p5 raw tally consistent=9 contradicted=0
cannot_tell=8 matches the RETURN exactly, and all 8 cannot_tell
claims resolved consistent cross-file.)

## Ruled out

p2-A:38 — sys.exit with message in a check script is correct behavior for missing dependencies.
p2-A:53 — sys.exit with message in a check script is correct behavior for missing dependencies.
p3:72 — Constructor __init__ assignment of local instance attribute; no concurrency in this sync script.
p3:76 — Single-threaded synchronous use; no concurrent readers or async interleaving.
p3:79 (recovered) — Single-threaded synchronous use; no concurrent readers or async interleaving.
p3:83 — Single-threaded synchronous use; no concurrent readers or async interleaving.
p3:118 — Local variable in synchronous main function; no concurrency or cross-path reads.
p3:125 — Local list appended in synchronous main loop; no concurrent access.
p5:5 — ArcticBase render.py:30 catches Exception and passes (falls back); claim is about ArcticBase, not PARE code.
p5:6 — ArcticBase render.py:30-32 confirms fallback to default rendering without plugin; claim is about ArcticBase.
p5:7 — The script purpose is drift detection; claim is about what happens if drift occurs, not a contradiction.
p5:9 — ArcticBase backend/pyproject.toml:13 confirms mdit-py-plugins is a declared dependency; claim is about ArcticBase.
p5:10 — ArcticBase render.py:27-29 confirms render.py loads tasklists_plugin; claim is about ArcticBase.
p5:11 — ArcticBase render.py:30-32 confirms fallback without plugin; claim is about ArcticBase.
p5:15 — ArcticBase MdViewer.svelte:32 confirms iframe has no sandbox attribute; claim is about ArcticBase.
p5:16 — ArcticBase MdViewer.svelte:32 + render.py:97-137 confirm iframe executes scripts; claim is about ArcticBase.
p5:1 — Consistent: main() returns 1 on leaks (line 140), raised as SystemExit via line 147.
p5:2 — Consistent: same claim as p5:1; evidence_line 146 is known off_by_one (quote "raise SystemExit(main())" is on line 147).
p5:3 — Consistent: auditor.feed(rendered) (line 123) uses HTMLParser to parse real tags and attributes.
p5:4 — Consistent: sys.exit( at line 54 fires when tasklists_plugin import fails.
p5:8 — Consistent: FAIL output (line 132) is the script's purpose — detecting drift from ArcticBase's renderer config.
p5:12 — Consistent: class checks dangerous tags (line 75), on* handlers (line 78), and scheme prefixes (lines 80-83).
p5:13 — Consistent: same class behavior as p5:12; quote omits one `"` of the `"""` triple-quote delimiter (benign span).
p5:14 — Consistent: docstring (lines 4-10) explains D5 assumption; PASS output (line 142) confirms the check.
p5:17 — Consistent: if auditor.findings (line 124) is falsy, script prints PASS (line 142) and returns 0.

## Notes

- p2 verdicts: both handlers catch ImportError (not bare/broad Exception) and call sys.exit with a descriptive message. For a check script whose purpose is to fail loudly, sys.exit is correct behavior — not error swallowing.
- p3 verdicts: the file has no asyncio, no threading, no multiprocessing, no file I/O, no network. All state writes are in single-threaded synchronous code paths. Constructor assignments (p3:72) and local variable initializations (p3:118) are ruled out by definition.
- p5 verdicts seen (raw tallies over kept jsonl): consistent=9, contradicted=0, cannot_tell_from_this_file=8.
- p5 final dispositions after cross-file resolution (ArcticBase checkout HEAD bbf9a7e): all 8 cannot_tell claims verified consistent — p5:5,6,9,10,11 resolved via render.py:21-33 and backend/pyproject.toml:13; p5:15,16 resolved via MdViewer.svelte:32; p5:7 is a forward-looking claim about drift detection purpose.
- Known schema artifacts: p5:2 evidence_line 146 is off_by_one (evidence_quote "raise SystemExit(main())" sits on line 147, line 146 is `if __name__`). p5:12 and p5:13 quote on line 68 omits one `"` of the `"""` triple-quote delimiter (benign span, fully contained on line 68).
- p3:79 (recovered) was reconstructed from a cap-truncated rejects fragment; quote verified against source line 79.
