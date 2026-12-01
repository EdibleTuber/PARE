# Verified: pare_handback p2+p5 (task 1/1)

_Persisted by synthesis after spot-checks — the subagent's write was
denied (10th denial); content is the subagent's returned report with
the Ruled-out section extended from 9 of 43 leads to all 43 (p5 labels
normalized to 1-based jsonl row indices — the subagent's "p5:5" was a
source-line cite for row 4) and the verdict counts corrected to the
mechanically measured 34/0/7 (see Notes)._

## Confirmed findings

None.

## Ruled out

p2-A:108 — try :106 wraps `json.loads(result)`; the except returns [].
Intentional, not swallowed: json.loads raises TypeError on non-str
input (a None result) and ValueError (JSONDecodeError is a subclass) on
malformed JSON; `_rows_from`'s contract is "rows or none", so an
unparseable grep result simply means no candidate classes —
disambiguation does not arm, no state is mutated, and nothing
user-visible is lost (a non-JSON result cannot reference a class). The
caller (`candidate_classes` :134) treats [] as "no candidates".

p2-A:122 — try :118 wraps the inner `json.loads(rec["body"])` on the
capture body; identical reasoning: an unparseable capture body → no
rows → no candidates. Correct by contract; the stub path is
test-exercised (tests/test_handback.py:81–86).

p5:1–3 (src :1/:3/:4, module) — consistent: the file is pure helpers —
imports are only json/os/re (:8–10), no agent_core/worker code, and the
only await is the caller-injected `capture_store.get` (:116); candidate
classes are parsed from a grep result (:105–111) or its capture body
(:112–123), scanning L...; tokens across the whole row
(`_LTOKEN.findall(blob)`, blob = whole row, :135–136).

p5:4 (src :5) — consistent (upgraded from cannot_tell by synthesis): a
variant is found whether it is the enclosing class or a referenced
type — the whole-row blob scan (:135–136) finds L...; tokens wherever
they occur in a row. Test-corroborated: the fixture rows
(test_handback.py:7–14) carry the class column = the MyActivity
dispatcher and the variants as const-class type tokens in `insn`;
`test_candidate_classes_from_referenced_type_not_class_column`
(:23–30) asserts the variants are found from the referenced type while
MyActivity is not a candidate.

p5:5 (src :21) — consistent: POLL_FAILURE_LIMIT = 3 (:20) is the
consecutive-FAILED-polls count before handing back; consecutive by
design — the counter resets on any success (pare/agent.py:796–800).

p5:6 (src :23) — consistent (upgraded from cannot_tell by synthesis):
POLL_TOOLS is exempted from the chat loop's spin guard —
pare/agent.py:809 `if tc.name not in POLL_TOOLS and
guard.tripped(tc.name, tc.arguments):` gates the spin trip on the
exemption; corroborated by test_step4_operator_surface.py:119–124
(docstring: "POLL_TOOLS are exempt from the spin guard because empty
polls are normal and may repeat all turn").

p5:7–10 (src :24/:25/:29/:30, POLL_FAILURE_LIMIT docstring) —
consistent: an empty-but-successful poll is not a failure
(`if not result: return False`, :52–55); a poll that keeps ERRORING
means the link is degraded or the worker is gone
(poll_failure_question :72); three rather than one because a single
failed poll is routine on a network and three consecutive failures
with nothing succeeding in between is a pattern, not a blip
(:20; agent.py:797–799).

p5:11 (src :36) — consistent (upgraded from cannot_tell by
synthesis): agent_core/workers/tool_factory.py:71–72 `except
Exception as exc: return f"{prefixed} call failed: {exc}"` — exact
format-string match. The comment says "transport/protocol error" while
the code catches ANY Exception from `pool.call_tool` — broader than the
comment's words, but the pinning test exercises the ConnectionError
(transport) path, so the claim holds for the transport/protocol
failure mode.

p5:12 (src :37) — consistent (upgraded from cannot_tell by
synthesis): tool_factory.py:73–74 `if getattr(result, "isError",
False): return f"{prefixed} returned an error:
{_stringify_result(result)}"` — exact match to the comment's shape
when the worker sets isError.

p5:13 (src :40) — consistent (upgraded from cannot_tell by
synthesis): tests/test_step4_operator_surface.py:132–157
`test_the_failure_markers_still_match_what_agent_core_actually_emits`
builds a REAL DynamicTool via `make_tool_class(spec, {...},
_FailingPool())` against a failing pool (`_FailingPool.call_tool`
raises ConnectionError, :144–147) and asserts `is_worker_failure(out)`
(:155–157) — the pinning test exists exactly as the comment claims, at
exactly the cited range.

p5:14–18 (src :47/:49/:50/:53/:54, is_worker_failure) — consistent:
:52–56 — falsy result → False (:55), else `any(marker in result for
marker in _FAILURE_MARKERS)`; an empty string is a poll that returned
nothing, not one that failed (:53–55 — "Treating it as failure would
hand back on the normal case"; the normal case is pinned by
test_step4_operator_surface.py:119–124, `is_worker_failure("") is
False`); N failed polls mean the operator should look at the link
(poll_failure_question is the handback text, :59–77).

p5:19–22 (src :60/:62/:63/:64, poll_failure_question) — consistent:
:66–77 — names the worker (`tool.split("_", 1)[0]` :66), says "I've
stopped polling" (not retrying, :70), and gives the diagnostic
commands `/worker list` and `/worker reload {worker}` (:74–75) —
checking whether the worker's host is still answering, not retrying
the poll.

p5:23–24 (src :81 ×2, normalize_class) — consistent: :85–86 strips L
and ; and replaces / with . — `Lsg/vp/Foo$Bar;` → `sg.vp.Foo$Bar` ($
preserved); dotted input fails the L…;/ guard and passes through
unchanged (:87). Test-corroborated: test_handback.py:18–20.

p5:25–26 (src :95/:96, _pattern_stem) — consistent: :101–102 strips,
rstrips ";", takes the last /- and last .-component — the bare
class-name portion; used at :146 `if stem in _simple_name(dotted)` so
a qualified pattern compares against a class simple name.

p5:27–28 (src :97/:98) — consistent (upgraded from cannot_tell by
synthesis): gemma greps in bare or fully-qualified smali/dotted forms
— the model-behavior half is a runtime observation, but the repo
records it: tests/test_handback.py:33–48
`test_candidate_classes_matches_qualified_smali_pattern` is the
"Live regression (smoke test 1)" test whose docstring says "gemma
greps the FULLY-QUALIFIED pattern `Lsg/.../OMTG_DATAST_001_SQLite`,
not the bare name", and the test iterates exactly the four forms the
docstring enumerates (:43–46: bare, smali-qualified no trailing ;,
smali-qualified with ;, dotted-qualified).

p5:29–30 (src :99/:100) — consistent: without the stem, the pattern
would be compared whole and a qualified form could never be a
substring of a simple name — the rsplit chain at :102 is precisely
what makes qualified forms comparable; "disambiguation silently
didn't fire (smoke test 1)" is corroborated by the same test docstring
(test_handback.py:34–36).

p5:31–34 (src :128/:129/:132/:138, candidate_classes) — consistent:
returns a set of distinct dotted names (:130/:147–148); scans L...;
tokens across each row (:136); an empty pattern returns the empty set
before the scan (:132–133 — "empty pattern must not match
everything"); pure "contains" extraction `stem in _simple_name(dotted)`
(:146). The NOTE at :138–145 (the brief's self-contradiction, ruled
"dumb extractor") is test-corroborated: test_handback.py:65–78 (a
lone framework class IS returned — extraction is dumb; an exact-name
app class is kept) + :103–110 (near_duplicate rejects the lone
framework class and shared short prefixes — the downstream >=2 gate
the NOTE points to).

p5:35–37 (src :156/:157/:158, near_duplicate) — consistent:
:159–165 — needs >=2 distinct simple names (:160), a shared prefix
that contains the pattern stem (:162–163), and the stem must be
>=60% of every simple name (:165) — the User* guard is
test-corroborated (test_handback.py:94–96).

p5:38–41 (src :184/:185/:186/:187, _format_candidate_list) —
consistent: :188–197 — backtick-lists candidate simple names sorted;
annotates `X$Y` as "(inner class of X)" only when X is also a
candidate (:193–194); siblings get no annotation (:195–196).
Test-corroborated: test_handback.py:121–134.

## Notes

- p5 verdicts seen by subagent: consistent=27 contradicted=0
  cannot_tell=7 (sums to 34, not 41 — verdict miscount). Mechanical
  measurement over the kept jsonl (canonical): consistent=34,
  contradicted=0, cannot_tell=7.
- The subagent's Ruled-out section listed only 9 of 43 leads, and its
  p5 labels mixed row indices and source lines: its "p5:5" is a
  source-line cite for jsonl row 4 (src :5), and the description
  attached there (make_tool_class._run output) is inaccurate — row 4's
  claim is about the whole-row scan, not make_tool_class._run; its
  other six labels (6/11/12/13/27/28) are row indices and match the
  cannot_tell rows. Synthesis normalized all p5 labels to 1-based
  jsonl row indices and extended the section to all 43 leads (groups
  above); the subagent's seven cannot_tell rulings were all
  re-adjudicated by synthesis and resolved as consistent/TRUE with
  cross-file evidence — no lead was flipped to a finding.
- p5 rejects (p5_claims__pare_handback.rejects.jsonl): 414 not_json
  fragments → 46 reconstructed objects = 41 exact dups of kept rows +
  5 gate failures, all quote_mismatch with verdict "consistent"
  (evidence cites :146/:155/:160) — the known line-split artifact
  class, all five citing source :141–145 (the NOTE comment inside
  candidate_classes: framework-noise filtering is NOT
  candidate_classes's job / it belongs at the downstream near_duplicate
  >=2 gate / a lone framework class (1 candidate) never arms
  disambiguation / keeping a dumb extractor avoids silently dropping
  exact-name app searches / `grep MainActivity` must still yield the
  MainActivity class). Not lost leads: the families are covered by
  kept row 34 (src :138, pure contains extraction) and rows 35–37
  (near_duplicate docstring), and are test-corroborated by
  test_handback.py:65–78 + :103–110. recover_fragments.py appended 0 —
  the canonical set stays 41. p1–p4 reject files empty (0 bytes).
- Cross-file resolutions (synthesis, own ranged reads): (a)
  agent_core/workers/tool_factory.py:68–75 — the synthesized worker
  tool's _run: :71–72 `except Exception as exc: return f"{prefixed}
  call failed: {exc}"`, :73–74 isError → `f"{prefixed} returned an
  error: {_stringify_result(result)}"` — both marker strings match the
  handback.py:34–42 comment exactly; (b) tests/test_step4_operator_
  surface.py:132–157 — the pinning test the comment claims exists, at
  exactly the cited range; (c) pare/agent.py:809 — the spin-guard
  exemption (`tc.name not in POLL_TOOLS and guard.tripped(...)`), with
  the consecutive-failure reset on any success at :796–800; (d)
  tests/test_handback.py — :33–48 pins the four gemma grep-pattern
  forms (the docstring at handback.py:97–98) as the smoke-test-1 live
  regression; :7–30 corroborates the whole-row scan (variant found
  from the referenced type, not the class column); :65–110
  corroborate the dumb-extractor NOTE and the downstream
  near_duplicate >=2 gate.
- Spot-checks (synthesis, own ranged reads of handback.py +
  test_handback.py): p5:2 (no agent_core import — only json/os/re
  :8–10), p5:14–16 (is_worker_failure :52–56), p5:23
  (normalize_class :85–87), p5:30 (smoke-test-1 reference), p5:34
  (pure contains :146), p5:38–41 (backtick list :188–197) — all hold;
  no flips among the 34 mechanical consistent.
- Quote check (synthesis, pre-dispatch, mechanical): 43/43 found, 0
  mismatches (1 offset WARN — the p2-A line-122 claim's first match is
  :108: the except line genuinely repeats at :108 and :122 at
  different indents; matcher false-positive, same class as dispatch
  23).
- Persistence: the subagent's write was denied (10th denial — 10
  denied vs 4 non-denied); synthesis re-adjudicated (0 CONFIRMEDs to
  re-adjudicate; all 7 cannot_tells resolved with cross-file
  evidence; 6 spot-check groups) and extended the Ruled-out section
  to all 43 leads before persisting.
