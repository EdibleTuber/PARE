# Verified: pare_commands_snapshot p5(14)+p4-hand(6) (task 1/1)

(Synthesis-persisted after re-adjudication — the subagent's write tool was
 DENIED, 27th denied write. 20 leads = 14 kept p5 + 6 HAND-TRANSCRIBED p4.
 p1/p2/p3/p4 pass files are all `{"none": true}` (15 bytes each), but FOR p4
 THAT IS AN INVENTORY GAP, NOT AN EMPTY FILE — see Notes. The subagent ruled
 all 20 leads out; SYNTHESIS FILED Q4 [Q][Medium] against snapshot.py:64, a
 line no lead pointed at directly and which only came into scope because the
 hand-transcribed p4 leads put the store reads' RESULT on the table. First
 confirmed finding since dispatch 28, and the audit's first non-Low.
 COUNTS CLEAN: "Ruled out: 20" accounts for all 20, and the p5 raw tally
 consistent=10 contradicted=0 cannot_tell=4 is EXACT against the kept jsonl —
 the subagent reported the RAW tally and its own resolutions separately, which
 is the dispatch-39 error class NOT recurring. carry_context.md measured at
 308 lines in the RETURN, confirming the bounded carry file was read.
 Pre-dispatch mechanical checks: quote check 14/14 kept leads, 0 mismatches;
 p5 evidence 14/14; all 6 hand-transcribed quotes verified verbatim.
 Citation base f532ab2.)

## F1 [Q][Medium] `/snapshot` cannot display a capture whose body is not JSON

`_render` parses the stored body with no guard — `rows =
infer_rows(json.loads(row["body"]))` (pare/commands/snapshot.py:64) — but the
capture layer deliberately stores NON-JSON bodies. `stringify_result`
(agent_core/capture/layer.py:55, defined :23-28) only concatenates the MCP
result's text blocks; it does not produce JSON. layer.py:56-59 then guards its
OWN parse — `try: value = json.loads(text) except (ValueError, TypeError,
RecursionError): value = text  # opaque blob / error text -> degenerate row` —
and stores `body=text` (:64), the raw text. `store.get` returns that string
unchanged (agent_core/capture/store.py:211-223). So the viewer asserts a
contract the writer explicitly declines to guarantee.

PROVEN, not inferred: `Snapshot()._render({"body": "ERROR: device not found",
"tool": "frida_list", "ref": "c-0001"})` raises `JSONDecodeError: Expecting
value: line 1 column 1 (char 0)`; the identical call with a JSON body renders
its table correctly.

Consequence is bounded but user-facing: the exception leaves the generator and
`_run_handler` (agent_core/daemon.py:159-174) catches it and sends
`ErrorMessage("JSONDecodeError: ...")`, so there is no crash and no data loss —
the body is intact in the store and `/snapshot list` still lists the capture.
But the command whose `description` promises a "complete, deterministic" view
(snapshot.py:22) fails for exactly the capture class the storage layer went out
of its way to support, and error results are stored and never stubbed
(layer.py:67-68), so those bodies are plain text and the affected class is
routine rather than exotic. The fix is to mirror layer.py's own guard at :64.
No test exercises this file — no test in tests/ instantiates `Snapshot`.

MEDIUM rather than Low, deliberately: every prior finding in this audit is a
defensive gap (A1, A2, A3), a wrong comment (W1-W4) or a narrow path (Q1-Q3).
This is live misbehavior on an ordinary operator action.
Leads: none directly — reached from p4-hand:45/:48/:58, whose `store.get`
results flow into `_render`.

## Ruled out

p5:3 — :25 reads `ctx.agent.capture_store`; claim matches.
p5:6, p5:7 — `split(" ", 1)` at :30 with a leading space yields `["", rest]`; :32 takes the rest. Verified by language semantics and :29's own comment.
p5:8 — `store.recent(limit=20)` at :36 caps the catalog at 20.
p5:9 — :43 emits "nothing captured yet — run an enumerate tool first".
p5:10 — :52 emits "no capture matches '{sub}' — try /snapshot list".
p5:11, p5:12 — :54 `if len(hits) > 1` defines ambiguity as >1 hit; :55-56 list every hit.
p5:13 — :62-63 returns "capture read failed" for a None row.
p5:14 — :68 header carries `len(rows)`. (Note: with a query, that is the FILTERED count, which is what the header means.)
p5:1 — RESOLVED consistent/TRUE (inventory said cannot_tell): "the LLM is never in this path". The command reads the store and yields ResponseMessage; the daemon iterates the generator and writes the yielded messages to the socket (agent_core/daemon.py:161-164). No model call on this path.
p5:2 — RESOLVED consistent/TRUE: "captures are written to the project store at the wire layer". The write is `await store.write(CaptureRecord(...))` at agent_core/capture/layer.py:62-66, inside `maybe_substitute`, i.e. at the tool-call boundary, and it happens BEFORE any substitution decision (:67 isError, :69 budget, :71-74 stub). This file performs no writes at all.
p5:4 — RESOLVED consistent/TRUE: "complete". `row["body"]` is the full stored text (layer.py:64 stores `body=text`), not the truncated substitute the model may have been handed (:71-74). The view is complete in the sense claimed.
p5:5 — RESOLVED consistent/TRUE, with a narrower reading recorded: "deterministic" means the RENDERING is deterministic, not model-generated — `_render` is a pure function of `row` and `query`, and `_snapshot_render.py` (38 lines) imports nothing but `annotations` and has no I/O, randomness or clock. It does NOT mean a bare `/snapshot` is stable over time: that path renders `store.recent(limit=1)` (:41), which changes as captures arrive. Recorded so the point is not re-litigated.
p4-hand:36 — `store.recent(limit=20)` :36, read-only; a read failure surfaces to the operator via daemon.py:159-174.
p4-hand:41 — `store.recent(limit=1)` :41, read-only; empty result guarded at :42.
p4-hand:45 — `await store.get(recent[0]["ref"])` :45, read-only; None row guarded in `_render` :62. (The body-parse defect downstream is F1, not a property of this read.)
p4-hand:48 — `await store.get(sub)` :48, read-only; None explicitly handled at :49.
p4-hand:50 — `store.search(text=sub, limit=5)` :50, read-only; empty result handled at :51.
p4-hand:58 — `await store.get(hits[0]["ref"])` :58, read-only; None row guarded in `_render` :62.

## Notes

- **p4 WAS A MEASURED INVENTORY GAP, AND IT IS WHAT FOUND F1.** The p4 pass
  emitted `{"none": true}` for a file performing six capture-store calls. Its
  taxonomy covers them — it emits `"kind": "db"` leads for
  pare/capture_store.py, pare/tui/panes/uart.py and pare/tui/session.py. NEW
  UNDER-DETECTION CLASS: the receiver is bound indirectly at :25
  (`store = getattr(ctx.agent, "capture_store", None)`), so no call site names
  a literal I/O object. Synthesis hand-transcribed the six calls into the
  brief; the subagent independently reached the same diagnosis of the cause.
  F1 lives one step downstream of those reads, so without the gap-filling this
  file would have been closed "FULLY adjudicated" with a Medium defect in it.
- The subagent ruled all 20 leads out and did NOT reach F1. It read
  layer.py:45-74 twice and quoted "STORING is unconditional" to resolve p5:4,
  but did not carry that fact one step further to :64's unguarded parse. No
  ruling of its own was flipped — F1 is additive, not a reversal.
- Its RETURN reported the p5 RAW tally (10/0/4) and listed its four
  resolutions separately, exactly as the brief required. The dispatch-39
  counting class did not recur.
- Brief defect, no effect on the outcome: mkbrief.py generated the RETURN spec
  from the pass files alone, so it said "N must account for all 14" while the
  hand-appended section said 20. The subagent correctly followed 20. mkbrief
  needs a hand-transcribed-leads argument so the generated count cannot
  disagree with the brief it is generating.
- One of the subagent's greps returned 0 matches because its pattern was
  malformed (an unescaped embedded quote); it recovered by reading the file
  whole. Recorded because a silent 0-match grep is a way for a reviewer to
  conclude "not present" from a broken tool call.
